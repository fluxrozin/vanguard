"""外部レビュー用 zip を Git 追跡ファイルから生成する."""

from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
import tomllib
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import structlog

logger = structlog.get_logger()

REPO_ROOT = Path(__file__).resolve().parents[1]
PROFILES_PATH = REPO_ROOT / "configs" / "review_package_profiles.toml"
PROMPT_FILE = "docs/prompts/vanguard_comprehensive_review_prompts.md"

FORBIDDEN_EXACT: frozenset[str] = frozenset({".env"})
FORBIDDEN_SUFFIXES: tuple[str, ...] = (
    ".pem",
    "_secret.json",
    "credentials.json",
)
FORBIDDEN_PREFIXES: tuple[str, ...] = (
    "id_rsa",
    "var/predictions/",
)

PUBLIC_PROFILES: tuple[str, ...] = ("standard", "code", "docs", "phase", "perf", "ux")
ALL_PROFILES: tuple[str, ...] = (*PUBLIC_PROFILES, "slim", "raw-git", "full")


@dataclass(frozen=True)
class ProfileConfig:
    """review_package_profiles.toml の 1 プロファイル定義."""

    name: str
    description: str
    purpose: str
    prompt_section: str
    include_all_tracked: bool = False
    include_prefixes: tuple[str, ...] = ()
    include_files: frozenset[str] = frozenset()
    exclude_prefixes: tuple[str, ...] = ()
    exclude_files: frozenset[str] = frozenset()
    exclude_globs: tuple[str, ...] = ()
    artifact_include_prefixes: tuple[str, ...] = ()
    artifact_allowed_extensions: frozenset[str] = frozenset()
    artifact_max_file_bytes: int | None = None
    require_cursor_rules: bool = True
    deprecated: bool = False


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="外部レビュー用 zip を Git 追跡ファイルから生成する")
    parser.add_argument(
        "--profile",
        choices=ALL_PROFILES,
        default="standard",
        help="レビュー用途別プロファイル (default: standard)",
    )
    parser.add_argument(
        "--ref",
        default="HEAD",
        help="アーカイブ対象の Git ref (default: HEAD)",
    )
    parser.add_argument(
        "--output-path",
        default="",
        help="出力 zip パス。未指定時は dist/vanguard-review-<profile>-<sha>-<date>.zip",
    )
    parser.add_argument(
        "--profiles-path",
        default=str(PROFILES_PATH),
        help="プロファイル定義 TOML のパス",
    )
    return parser.parse_args()


def _run_git(args: Sequence[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        check=True,
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )
    return result.stdout


def _resolve_short_sha(ref: str) -> str:
    return _run_git(["rev-parse", "--short", ref]).strip()


def _resolve_full_sha(ref: str) -> str:
    return _run_git(["rev-parse", ref]).strip()


def _list_tracked_paths(ref: str) -> list[str]:
    output = _run_git(["ls-tree", "-r", "--name-only", ref])
    return [line for line in output.splitlines() if line]


def _git_object_size(ref: str, path: str) -> int:
    try:
        output = _run_git(["cat-file", "-s", f"{ref}:{path}"])
        return int(output.strip())
    except subprocess.CalledProcessError:
        return 0


def _load_profiles(path: Path) -> dict[str, ProfileConfig]:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    profile_sections = raw.get("profile")
    if not isinstance(profile_sections, dict):
        msg = f"プロファイル定義 [profile.*] が {path} に存在しない"
        raise RuntimeError(msg)

    profiles: dict[str, ProfileConfig] = {}
    for name, section in profile_sections.items():
        if not isinstance(section, dict):
            continue
        profiles[name] = ProfileConfig(
            name=name,
            description=str(section["description"]),
            purpose=str(section["purpose"]),
            prompt_section=str(section["prompt_section"]),
            include_all_tracked=bool(section.get("include_all_tracked", False)),
            include_prefixes=tuple(section.get("include_prefixes", [])),
            include_files=frozenset(section.get("include_files", [])),
            exclude_prefixes=tuple(section.get("exclude_prefixes", [])),
            exclude_files=frozenset(section.get("exclude_files", [])),
            exclude_globs=tuple(section.get("exclude_globs", [])),
            artifact_include_prefixes=tuple(section.get("artifact_include_prefixes", [])),
            artifact_allowed_extensions=frozenset(section.get("artifact_allowed_extensions", [])),
            artifact_max_file_bytes=section.get("artifact_max_file_bytes"),
            require_cursor_rules=bool(section.get("require_cursor_rules", True)),
            deprecated=bool(section.get("deprecated", False)),
        )
    if "standard" not in profiles:
        msg = f"必須プロファイル standard が {path} に存在しない"
        raise RuntimeError(msg)
    return profiles


def _is_forbidden(path: str) -> bool:
    if path in FORBIDDEN_EXACT:
        return True
    if any(path.startswith(prefix) for prefix in FORBIDDEN_PREFIXES):
        return True
    return any(path.endswith(suffix) for suffix in FORBIDDEN_SUFFIXES)


def _matches_prefix(path: str, prefix: str) -> bool:
    normalized = prefix if prefix.endswith("/") else f"{prefix}/"
    return path == prefix.rstrip("/") or path.startswith(normalized)


def _matches_glob(path: str, pattern: str) -> bool:
    if pattern.startswith("**/"):
        suffix = pattern[3:]
        if suffix.startswith("*"):
            return fnmatch.fnmatch(path, f"*{suffix[1:]}")
        return path.endswith(suffix)
    return fnmatch.fnmatch(path, pattern)


def _is_excluded(path: str, profile: ProfileConfig) -> bool:
    if path in profile.exclude_files:
        return True
    if any(_matches_prefix(path, prefix) for prefix in profile.exclude_prefixes):
        return True
    return any(_matches_glob(path, pattern) for pattern in profile.exclude_globs)


def _is_under_artifact_prefixes(path: str, prefixes: tuple[str, ...]) -> bool:
    return any(_matches_prefix(path, prefix) for prefix in prefixes)


def _passes_artifact_filter(path: str, profile: ProfileConfig, ref: str, size_cache: dict[str, int]) -> bool:
    if not profile.artifact_include_prefixes:
        return True
    if not _is_under_artifact_prefixes(path, profile.artifact_include_prefixes):
        return True

    suffix = Path(path).suffix
    if profile.artifact_allowed_extensions and suffix not in profile.artifact_allowed_extensions:
        return False

    if profile.artifact_max_file_bytes is None:
        return True

    if path not in size_cache:
        size_cache[path] = _git_object_size(ref, path)
    return size_cache[path] <= profile.artifact_max_file_bytes


def _should_include(path: str, profile: ProfileConfig, ref: str, size_cache: dict[str, int]) -> bool:
    if _is_forbidden(path):
        return False

    if path in profile.include_files:
        return _passes_artifact_filter(path, profile, ref, size_cache)

    if _is_excluded(path, profile):
        return False

    if profile.include_all_tracked:
        return _passes_artifact_filter(path, profile, ref, size_cache)

    if any(_matches_prefix(path, prefix) for prefix in profile.include_prefixes):
        return _passes_artifact_filter(path, profile, ref, size_cache)

    return False


def _collect_paths(profile: ProfileConfig, tracked_paths: Sequence[str], ref: str) -> list[str]:
    size_cache: dict[str, int] = {}
    selected = [path for path in tracked_paths if _should_include(path, profile, ref, size_cache)]

    if profile.require_cursor_rules:
        selected_set = set(selected)
        missing_required: list[str] = []
        if ".cursorrules" not in selected_set:
            missing_required.append(".cursorrules")
        if not any(path.startswith(".cursor/") for path in selected_set):
            missing_required.append(".cursor/*")
        if missing_required:
            missing = ", ".join(missing_required)
            msg = f"必須パスがプロファイル {profile.name} に含まれない: {missing}"
            raise RuntimeError(msg)

    forbidden = sorted(path for path in selected if _is_forbidden(path))
    if forbidden:
        joined = ", ".join(forbidden)
        msg = f"禁止パスがアーカイブ対象に含まれている: {joined}"
        raise RuntimeError(msg)

    return sorted(selected)


def _working_tree_overlay_paths(
    profile: ProfileConfig,
    tracked_paths: Sequence[str],
    selected_git_paths: Sequence[str],
) -> list[str]:
    """Git 未追跡だが include_files に明示されたパスを作業ツリーから zip へ足す."""
    tracked_set = set(tracked_paths)
    selected_set = set(selected_git_paths)
    overlay: list[str] = []
    candidates = set(profile.include_files)
    candidates.add(PROMPT_FILE)
    for path in sorted(candidates):
        if path in selected_set:
            continue
        if path in tracked_set:
            continue
        if (REPO_ROOT / path).is_file():
            overlay.append(path)
    if PROMPT_FILE not in selected_set and PROMPT_FILE not in overlay:
        msg = (
            f"プロンプト正本が zip に含められない: {PROMPT_FILE}。"
            "git add してコミットするか、作業ツリーにファイルを置くこと。"
        )
        raise RuntimeError(msg)
    return overlay


def _append_working_tree_files(output_path: Path, paths: Sequence[str]) -> None:
    with zipfile.ZipFile(output_path, "a", compression=zipfile.ZIP_DEFLATED) as archive:
        for rel_path in paths:
            full_path = REPO_ROOT / rel_path
            if not full_path.is_file():
                msg = f"作業ツリー overlay 対象が存在しない: {rel_path}"
                raise RuntimeError(msg)
            archive.write(full_path, arcname=rel_path)


def _default_output_path(profile: str, short_sha: str) -> Path:
    timestamp = datetime.now(tz=UTC).strftime("%Y%m%d")
    return REPO_ROOT / "dist" / f"vanguard-review-{profile}-{short_sha}-{timestamp}.zip"


def _build_manifest(
    profile: ProfileConfig,
    *,
    ref: str,
    short_sha: str,
    full_sha: str,
    path_count: int,
    working_tree_overlay: Sequence[str] = (),
) -> dict[str, object]:
    limitations = (
        "Git 追跡ファイルのスナップショットのみ。"
        "未コミット変更・.env・巨大 artifact CSV/DB は含まれない。"
        "本番 DB 再現・大規模バックテスト再実行は不可。"
    )
    if working_tree_overlay:
        overlay_list = ", ".join(working_tree_overlay)
        limitations += f" Git 未追跡の include_files を作業ツリーから追加: {overlay_list}。"
    return {
        "profile": profile.name,
        "description": profile.description,
        "purpose": profile.purpose,
        "prompt_section": profile.prompt_section,
        "prompt_file": PROMPT_FILE,
        "prompt_canonical_file": PROMPT_FILE,
        "git_ref": short_sha,
        "git_ref_full": full_sha,
        "path_count": path_count,
        "working_tree_overlay": list(working_tree_overlay),
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "limitations": limitations,
    }


def _create_archive(ref: str, output_path: Path, paths: Sequence[str]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        output_path.unlink()

    command = ["git", "archive", "--format=zip", f"--output={output_path}", ref, "--", *paths]
    subprocess.run(command, check=True, cwd=REPO_ROOT)


def _append_manifest(output_path: Path, manifest: dict[str, object]) -> None:
    payload = json.dumps(manifest, ensure_ascii=False, indent=2)
    with zipfile.ZipFile(output_path, "a", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("REVIEW_PACKAGE.json", payload)


def _verify_archive(output_path: Path, profile: ProfileConfig) -> None:
    with zipfile.ZipFile(output_path) as archive:
        names = set(archive.namelist())

    if profile.require_cursor_rules:
        missing_required: list[str] = []
        if ".cursorrules" not in names:
            missing_required.append(".cursorrules")
        if not any(name.startswith(".cursor/") for name in names):
            missing_required.append(".cursor/*")
        if missing_required:
            missing = ", ".join(missing_required)
            msg = f"zip に必須パスが含まれていない: {missing}"
            raise RuntimeError(msg)

    if "REVIEW_PACKAGE.json" not in names:
        msg = "zip に REVIEW_PACKAGE.json が含まれていない"
        raise RuntimeError(msg)

    if PROMPT_FILE not in names:
        msg = f"zip にプロンプト正本が含まれていない: {PROMPT_FILE}"
        raise RuntimeError(msg)

    forbidden_in_zip = sorted(name for name in names if _is_forbidden(name.rstrip("/")))
    if forbidden_in_zip:
        joined = ", ".join(forbidden_in_zip)
        msg = f"zip に禁止パスが含まれている: {joined}"
        raise RuntimeError(msg)


def main() -> None:
    args = _parse_args()
    profiles = _load_profiles(Path(args.profiles_path))
    if args.profile not in profiles:
        msg = f"未知のプロファイル: {args.profile}"
        raise RuntimeError(msg)

    profile = profiles[args.profile]
    if profile.deprecated:
        logger.warning(
            "非推奨プロファイルを使用",
            profile=profile.name,
            hint="standard / code / docs / phase / perf / ux のいずれかを推奨",
        )

    short_sha = _resolve_short_sha(args.ref)
    full_sha = _resolve_full_sha(args.ref)
    tracked_paths = _list_tracked_paths(args.ref)
    paths = _collect_paths(profile, tracked_paths, args.ref)
    overlay = _working_tree_overlay_paths(profile, tracked_paths, paths)

    output_path = Path(args.output_path) if args.output_path else _default_output_path(profile.name, short_sha)
    if not output_path.is_absolute():
        output_path = REPO_ROOT / output_path

    path_count = len(paths) + len(overlay)
    manifest = _build_manifest(
        profile,
        ref=args.ref,
        short_sha=short_sha,
        full_sha=full_sha,
        path_count=path_count,
        working_tree_overlay=overlay,
    )
    _create_archive(args.ref, output_path, paths)
    if overlay:
        logger.warning(
            "Git 未追跡の include_files を作業ツリーから zip に追加",
            paths=overlay,
        )
        _append_working_tree_files(output_path, overlay)
    _append_manifest(output_path, manifest)
    _verify_archive(output_path, profile)

    logger.info(
        "外部レビュー用 zip を生成",
        profile=profile.name,
        ref=args.ref,
        path_count=len(paths),
        output_path=str(output_path),
    )


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError, OSError, ValueError) as exc:
        logger.error("外部レビュー用 zip の生成に失敗", error=str(exc))
        sys.exit(1)
