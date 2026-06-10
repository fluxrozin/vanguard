"""Phase T U4 中穴候補プール再構築 (サニティ検証)."""

from __future__ import annotations

import json
from pathlib import Path

import structlog

from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u4_mid_range_candidate_pool import (
    collect_true_candidate_pool_rows,
    evaluate_candidate_pool_sanity,
)
from vanguard.analysis.phase_t_u4_mid_range_design import (
    WINDOWS,
    collect_preset_purchased_keys,
    load_oof_for_window,
    write_eval_set_oof_window,
)
from vanguard.analysis.phase_t_u4_v2c_oof_extension import _to_json_safe

logger = structlog.get_logger()

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_u4_mid_range_pool_rebuild_20260610.json")


def main() -> None:
    design_window = WINDOWS["design_material"]
    design_oof = load_oof_for_window(design_window, oof_path=V2C_CALIBRATED_OOF)
    n_oof_races = int(design_oof["race_id"].nunique())

    tmp_design = Path("artifacts/baseline_phase_t/u4_mid_range_pool_rebuild")
    design_paths = write_eval_set_oof_window(design_oof, output_root=tmp_design, eval_key="design_material")
    design_supplements = resolve_settlement_supplements(
        window_to_path=design_paths,
        settlement_dir=Path("artifacts/settlement_supplements/u4_mid_range_pool_rebuild"),
        export_missing=True,
    )
    supplement_path = design_supplements.get("design_material")
    supplement_rows = None
    if supplement_path is not None and supplement_path.is_file():
        from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv

        supplement_rows = load_payout_supplement_csv(supplement_path)

    pool = collect_true_candidate_pool_rows(
        design_oof,
        params_toml=str(DEFAULT_PARAMS_TOML),
        settlement_supplement_rows=supplement_rows,
        primary_band_only=False,
    )

    preset_keys_raw = collect_preset_purchased_keys(
        window_to_path=design_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        window_key="design_material",
    )
    preset_union: set[str] = set()
    for keys in preset_keys_raw.values():
        preset_union |= keys

    sanity = evaluate_candidate_pool_sanity(
        pool,
        n_oof_races=n_oof_races,
        preset_union_keys=preset_union,
    )

    artifact = {
        "experiment_id": "phase_t_u4_mid_range_pool_rebuild",
        "n_oof_races": n_oof_races,
        "pool_n_rows": len(pool),
        "pool_n_primary_rows": int(pool.loc[pool["in_primary_band"]].shape[0]) if not pool.empty else 0,
        "sanity": sanity,
    }
    DEFAULT_JSON.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_JSON.write_text(json.dumps(_to_json_safe(artifact), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    logger.info(
        "phase_t_u4_mid_range_pool_rebuild_complete",
        passed=sanity["passed"],
        n_rows=len(pool),
        failures=sanity["failures"],
    )


if __name__ == "__main__":
    main()
