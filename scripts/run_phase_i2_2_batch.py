"""Phase I2-2: Layer1 WF OOF + multi comparison + 4 preset 参考 BT."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vanguard.analysis.layer1_t6_i2_comparison import (
    DEFAULT_MULTI_JSON,
    DEFAULT_MULTI_MD,
    build_layer1_t6_i2_multi_comparison_artifact,
    render_layer1_t6_i2_multi_comparison_markdown,
    save_layer1_t6_i2_multi_comparison_artifact,
)
from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH_I2_2,
    DEFAULT_T6_NATIVE_BASELINE_ROOT,
    default_t6_native_oof_window_paths,
    freeze_t6_native_baseline_i2_2,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import (
    build_unified_longterm_artifact,
    save_unified_longterm_artifact,
)

DEFAULT_UNIFIED_JSON = Path("artifacts/monitoring/standard_v3_unified_quad_t6_native_i2_2_20260603.json")
DEFAULT_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "t6_native_i2_2"


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase I2-2 t6-native バッチ")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_T6_NATIVE_BASELINE_ROOT / "i2_2")
    parser.add_argument("--multi-json", type=Path, default=DEFAULT_MULTI_JSON)
    parser.add_argument("--multi-md", type=Path, default=DEFAULT_MULTI_MD)
    parser.add_argument("--unified-json", type=Path, default=DEFAULT_UNIFIED_JSON)
    parser.add_argument("--skip-freeze", action="store_true")
    parser.add_argument("--force-wf-rerun", action="store_true")
    parser.add_argument("--skip-comparison", action="store_true")
    parser.add_argument("--skip-unified", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()

    if not args.skip_freeze:
        freeze_t6_native_baseline_i2_2(
            output_root=args.output_root,
            force_wf_rerun=args.force_wf_rerun,
            manifest_path=DEFAULT_MANIFEST_PATH_I2_2,
        )

    window_to_path = default_t6_native_oof_window_paths(mode="i2_2")
    for path in window_to_path.values():
        if not path.is_file():
            msg = f"t6-native I2-2 OOF 未生成: {path}"
            print(msg, file=sys.stderr)  # noqa: T201
            raise SystemExit(1)

    if not args.skip_comparison:
        artifact = build_layer1_t6_i2_multi_comparison_artifact()
        save_layer1_t6_i2_multi_comparison_artifact(artifact, args.multi_json)
        md = render_layer1_t6_i2_multi_comparison_markdown(artifact)
        args.multi_md.parent.mkdir(parents=True, exist_ok=True)
        args.multi_md.write_text(md, encoding="utf-8")
        judgment = artifact.get("judgment", {})
        print(f"wrote {args.multi_json}")  # noqa: T201
        print(f"wrote {args.multi_md}")  # noqa: T201
        if isinstance(judgment, dict):
            print(f"recommendation={judgment.get('recommendation')}")  # noqa: T201

    if not args.skip_unified:
        supplements = resolve_settlement_supplements(
            window_to_path=window_to_path,
            settlement_dir=DEFAULT_SETTLEMENT_SUBDIR,
            export_missing=True,
        )
        cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
        artifact = build_unified_longterm_artifact(
            window_to_path=window_to_path,
            params_toml=DEFAULT_PARAMS_TOML,
            settlement_supplements=supplements,
            config=cfg,
            note=(
                "t6-native I2-2 参考 BT。Layer1 pred_proba (i2_2 stage) + pre_race_odds_t6。"
                "戦略パラメータ調整なし。Layer1 改善の BT 波及確認用。"
            ),
        )
        save_unified_longterm_artifact(artifact, args.unified_json)
        print(f"wrote {args.unified_json}")  # noqa: T201

    print("Phase I2-2 batch completed")  # noqa: T201


if __name__ == "__main__":
    main()
