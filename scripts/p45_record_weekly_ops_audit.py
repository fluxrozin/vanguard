#!/usr/bin/env python3
"""P4-5: `check_weekly_operation_status` を実行し、週次運用監査スナップショットを JSON に保存する.

`overall_ok` が false でも `--no-fail-on-check` で終了コード 0 とする (証跡取得優先)。
正本の progress は `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` の
`[operations].weekly_progress_path` に合わせる。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import structlog

logger = structlog.get_logger()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument(
        "--progress-path",
        type=Path,
        default=Path("artifacts/monitoring/mvp_weekly/progress.json"),
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=Path("docs/analysis/evidence/p45_weekly_ops_audit_snapshot.json"),
    )
    parser.add_argument(
        "--week-label",
        default=None,
        help="未指定時は canonical 週の最新",
    )
    args = parser.parse_args()
    root = args.repo_root.resolve()
    out = root / args.output_json
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        str(root / "scripts/check_weekly_operation_status.py"),
        "--progress-path",
        str(root / args.progress_path),
        "--output-json",
        str(out),
        "--no-fail-on-check",
    ]
    if args.week_label:
        cmd.extend(["--week-label", args.week_label])

    logger.info("週次運用監査スナップショット", cmd=" ".join(cmd))
    subprocess.run(cmd, cwd=root, check=True)
    logger.info("出力完了", path=str(out))


if __name__ == "__main__":
    main()
