"""run_meta.json 用の再現性メタデータを組み立てる (M-16/M-17/M-18)."""

from __future__ import annotations

import hashlib
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from typing import Any

_REPRO_PACKAGE_NAMES = ("numpy", "pandas", "lightgbm", "pydantic", "scikit-learn")


def git_metadata(*, cwd: Path | None = None) -> dict[str, object]:
    """git SHA・ブランチ・dirty フラグを返す."""

    def _run(args: list[str]) -> str | None:
        try:
            result = subprocess.run(
                ["git", *args],
                check=True,
                capture_output=True,
                text=True,
                cwd=cwd or Path.cwd(),
            )
            return result.stdout.strip()
        except (subprocess.CalledProcessError, OSError):
            return None

    sha = _run(["rev-parse", "HEAD"])
    branch = _run(["rev-parse", "--abbrev-ref", "HEAD"])
    dirty = _run(["status", "--porcelain"])
    return {
        "git_sha": sha,
        "branch": branch,
        "dirty": bool(dirty),
    }


def sha256_file(path: Path) -> str | None:
    """ファイル内容の SHA-256 を返す (不存在時 None)."""
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def package_versions() -> dict[str, str]:
    """主要 Python 依存の版を返す."""
    out: dict[str, str] = {"python": sys.version.split()[0]}
    for name in _REPRO_PACKAGE_NAMES:
        try:
            out[name] = version(name)
        except Exception:
            out[name] = "unknown"
    return out


def build_run_reproducibility_meta(
    *,
    config_path: Path | None = None,
    config_dict: dict[str, Any] | None = None,
    run_dir: Path | None = None,
    banned_features_json: str | None = None,
    input_row_counts_by_period: dict[str, int] | None = None,
) -> dict[str, object]:
    """run_meta にマージする再現性ブロックを返す."""
    meta: dict[str, object] = {
        "reproducibility": git_metadata(),
        "package_versions": package_versions(),
    }
    if config_path is not None:
        meta["config_path"] = str(config_path.resolve())
        meta["config_sha256"] = sha256_file(config_path)
    if config_dict is not None:
        meta["config_snapshot"] = config_dict
    if run_dir is not None and config_path is not None and config_path.is_file():
        dest = run_dir / "config.toml.snapshot"
        dest.write_bytes(config_path.read_bytes())
        meta["config_snapshot_path"] = dest.name
    if banned_features_json:
        banned_path = Path(banned_features_json)
        meta["banned_json_path"] = str(banned_path)
        meta["banned_json_sha256"] = sha256_file(banned_path)
    if input_row_counts_by_period:
        meta["input_row_counts_by_period"] = input_row_counts_by_period
    return meta


def merge_run_meta(base: dict[str, object], reproducibility: dict[str, object]) -> dict[str, object]:
    """既存 run_meta に再現性メタを浅くマージする."""
    merged = dict(base)
    merged.update(reproducibility)
    return merged
