"""Phase Q2: L1 校正第2ラウンドバッチ (pro_quint 正本 OOF)."""

from __future__ import annotations

import argparse
from pathlib import Path

from vanguard.analysis.layer1_t6_q2_calibration import (
    DEFAULT_JSON,
    DEFAULT_MD,
    Q2_BT_METHODS,
    build_phase_q2_calibration_artifact,
    render_phase_q2_calibration_markdown,
    save_phase_q2_calibration_artifact,
)
from vanguard.analysis.object_coercion import as_dict


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase Q2 L1 校正第2ラウンド")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-path", type=Path, default=DEFAULT_MD)
    parser.add_argument("--skip-pro-quint-bt", action="store_true", help="G-Q2 用 pro_quint BT を省略")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    artifact = build_phase_q2_calibration_artifact(
        with_pro_quint_backtest=not args.skip_pro_quint_bt,
        bt_methods=Q2_BT_METHODS,
    )
    save_phase_q2_calibration_artifact(artifact, args.json_path)
    md = render_phase_q2_calibration_markdown(artifact)
    args.md_path.parent.mkdir(parents=True, exist_ok=True)
    args.md_path.write_text(md, encoding="utf-8")
    g = as_dict(artifact.get("g_q2"))
    print(f"wrote {args.json_path}")  # noqa: T201
    print(f"wrote {args.md_path}")  # noqa: T201
    print(f"G-Q2 overall={g.get('overall_verdict')} best={g.get('best_method')}")  # noqa: T201
    print("Phase Q2 calibration batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
