"""P17 Stage 4: 旧 single_race_opt 混入統計の読み取り専用スナップショットを作成する."""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = REPO_ROOT / "artifacts" / "monitoring" / "mvp_weekly"


def snapshot_legacy_stats(*, yyyymmdd: str, source: Path, dest_root: Path) -> Path:
    """`mvp_weekly` の JSON を `legacy_single_race/<yyyymmdd>/` にコピーする."""
    if not source.is_dir():
        msg = f"ソースディレクトリが存在しない: {source}"
        raise FileNotFoundError(msg)
    dest = dest_root / yyyymmdd
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    copied = 0
    for path in sorted(source.rglob("*.json")):
        rel = path.relative_to(source)
        if rel.parts and rel.parts[0] in {"shadow_comparison", "slices"}:
            continue
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied += 1
    readme = dest / "README.md"
    readme.write_text(
        f"# legacy single_race 統計スナップショット ({yyyymmdd})\n\n"
        f"P17 Stage 4 リリース時点の `artifacts/monitoring/mvp_weekly/` を読み取り専用で保存した。\n"
        f"再生成: `uv run python scripts/snapshot_legacy_single_race_stats.py --yyyymmdd {yyyymmdd}`\n",
        encoding="utf-8",
    )
    return dest


def main() -> None:
    parser = argparse.ArgumentParser(description="旧 mvp_weekly 統計の legacy スナップショット")
    parser.add_argument(
        "--yyyymmdd",
        default=date.today().strftime("%Y%m%d"),
        help="スナップショット日付ディレクトリ名 (既定: 本日)",
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=SOURCE_DIR,
        help="コピー元 mvp_weekly ディレクトリ",
    )
    parser.add_argument(
        "--dest-root",
        type=Path,
        default=REPO_ROOT / "artifacts" / "legacy_single_race",
        help="コピー先ルート",
    )
    args = parser.parse_args()
    dest = snapshot_legacy_stats(yyyymmdd=args.yyyymmdd, source=args.source, dest_root=args.dest_root)
    sys.stdout.write(f"{dest}\n")


if __name__ == "__main__":
    main()
