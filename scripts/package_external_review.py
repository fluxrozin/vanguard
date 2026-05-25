"""外部レビュー用 zip を Git 追跡ファイルから生成する."""

from __future__ import annotations

import argparse
import subprocess
import sys
import zipfile
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import structlog

logger = structlog.get_logger()

ALWAYS_INCLUDE_PREFIXES: tuple[str, ...] = (".cursor/",)
ALWAYS_INCLUDE_FILES: tuple[str, ...] = (".cursorrules",)
SLIM_EXCLUDE_PREFIXES: tuple[str, ...] = ("artifacts/",)
FORBIDDEN_EXACT: tuple[str, ...] = (".env",)
FORBIDDEN_SUFFIXES: tuple[str, ...] = (
    ".pem",
    "_secret.json",
    "credentials.json",
)
FORBIDDEN_PREFIXES: tuple[str, ...] = (
    "id_rsa",
    "var/predictions/",
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="外部レビュー用 zip を Git 追跡ファイルから生成する")
    parser.add_argument(
        "--profile",
        choices=("slim", "full"),
        default="slim",
        help="slim: artifacts/ を除外。full: Git 追跡ファイルをすべて含める",
    )
    parser.add_argument(
        "--ref",
        default="HEAD",
        help="アーカイブ対象の Git ref (default: HEAD)",
    )
    parser.add_argument(
        "--output-path",
        default="",
        help="出力 zip パス。未指定時は dist/vanguard-review-<profile>-<sha>.zip",
    )
    return parser.parse_args()


def _run_git(args: Sequence[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _resolve_short_sha(ref: str) -> str:
    return _run_git(["rev-parse", "--short", ref]).strip()


def _list_tracked_paths(ref: str) -> list[str]:
    output = _run_git(["ls-tree", "-r", "--name-only", ref])
    return [line for line in output.splitlines() if line]


def _is_forbidden(path: str) -> bool:
    if path in FORBIDDEN_EXACT:
        return True
    if any(path.startswith(prefix) for prefix in FORBIDDEN_PREFIXES):
        return True
    return any(path.endswith(suffix) for suffix in FORBIDDEN_SUFFIXES)


def _collect_paths(profile: str, tracked_paths: Sequence[str]) -> list[str]:
    if profile == "full":
        selected = list(tracked_paths)
    else:
        selected = [
            path for path in tracked_paths if not any(path.startswith(prefix) for prefix in SLIM_EXCLUDE_PREFIXES)
        ]

    selected_set = set(selected)
    missing_required: list[str] = []
    for required_file in ALWAYS_INCLUDE_FILES:
        if required_file not in selected_set:
            missing_required.append(required_file)
    for required_prefix in ALWAYS_INCLUDE_PREFIXES:
        if not any(path.startswith(required_prefix) for path in selected_set):
            missing_required.append(f"{required_prefix}*")

    if missing_required:
        missing = ", ".join(missing_required)
        msg = f"必須パスが Git 追跡に存在しない: {missing}"
        raise RuntimeError(msg)

    forbidden = sorted(path for path in selected if _is_forbidden(path))
    if forbidden:
        joined = ", ".join(forbidden)
        msg = f"禁止パスがアーカイブ対象に含まれている: {joined}"
        raise RuntimeError(msg)

    return sorted(selected)


def _default_output_path(profile: str, short_sha: str) -> Path:
    timestamp = datetime.now(tz=UTC).strftime("%Y%m%d")
    return Path("dist") / f"vanguard-review-{profile}-{short_sha}-{timestamp}.zip"


def _create_archive(ref: str, output_path: Path, paths: Sequence[str]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        output_path.unlink()

    command = ["git", "archive", "--format=zip", f"--output={output_path}", ref, "--", *paths]
    subprocess.run(command, check=True)


def _verify_archive(output_path: Path) -> None:
    with zipfile.ZipFile(output_path) as archive:
        names = set(archive.namelist())

    missing_required: list[str] = []
    if ".cursorrules" not in names:
        missing_required.append(".cursorrules")
    if not any(name.startswith(".cursor/") for name in names):
        missing_required.append(".cursor/*")

    forbidden_in_zip = sorted(name for name in names if _is_forbidden(name.rstrip("/")))
    if forbidden_in_zip:
        joined = ", ".join(forbidden_in_zip)
        msg = f"zip に禁止パスが含まれている: {joined}"
        raise RuntimeError(msg)

    if missing_required:
        missing = ", ".join(missing_required)
        msg = f"zip に必須パスが含まれていない: {missing}"
        raise RuntimeError(msg)


def main() -> None:
    args = _parse_args()
    short_sha = _resolve_short_sha(args.ref)
    tracked_paths = _list_tracked_paths(args.ref)
    paths = _collect_paths(args.profile, tracked_paths)

    output_path = Path(args.output_path) if args.output_path else _default_output_path(args.profile, short_sha)
    _create_archive(args.ref, output_path, paths)
    _verify_archive(output_path)

    logger.info(
        "外部レビュー用 zip を生成",
        profile=args.profile,
        ref=args.ref,
        path_count=len(paths),
        output_path=str(output_path),
    )


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        logger.error("外部レビュー用 zip の生成に失敗", error=str(exc))
        sys.exit(1)
