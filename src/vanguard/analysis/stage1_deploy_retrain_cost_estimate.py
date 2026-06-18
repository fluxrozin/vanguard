"""deploy Stage1 モデル期間別再学習のコスト見積."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()

DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_retrain_cost_estimate")
DEFAULT_RESCORE_CSV = Path("artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv")

# 実測・文献ベースの前提 (2026-06-14 時点)
SPIKE_RACES = 100
SPIKE_ROWS = 1374
SPIKE_WALL_CLOCK_SEC = 180.0  # deploy spike 100 レース + 乖離監査の保守見積
PERF_RACES = 4961
FULL_HISTORY_RACES = 9999
WF_FOLDS = 16
FPA009_AUDIT_WALL_CLOCK_SEC = 480.0  # v3 MILP 再監査実測 (~8 分)


@dataclass(frozen=True, slots=True)
class CostScenario:
    """再学習シナリオ 1 件."""

    key: str
    label: str
    steps: tuple[str, ...]
    wall_clock_hours: float
    human_touch_hours: float
    db_read_intensive: bool
    requires_new_oof: bool
    notes: str


def _sec_per_race_from_spike() -> float:
    return SPIKE_WALL_CLOCK_SEC / float(SPIKE_RACES)


def _estimate_rescore_hours(*, n_races: int) -> float:
    return _sec_per_race_from_spike() * float(n_races) / 3600.0


def build_retrain_cost_scenarios() -> tuple[CostScenario, ...]:
    """期間別再学習の代表シナリオを返す."""
    rescore_perf_h = _estimate_rescore_hours(n_races=PERF_RACES)
    rescore_full_h = _estimate_rescore_hours(n_races=FULL_HISTORY_RACES)
    wf_train_fold_h = 2.5  # Layer1 pure 1 fold 学習の保守見積 (smoke 比 10-20x)
    wf_total_h = wf_train_fold_h * WF_FOLDS
    calib_h = 0.05  # v3 校正 fit (~3 分実測)
    audit_h = FPA009_AUDIT_WALL_CLOCK_SEC / 3600.0

    return (
        CostScenario(
            key="rescore_only_perf",
            label="現行モデルで性能期間のみ再スコア",
            steps=("predict_race 4961 レース", "v3 校正 fit", "FPA 再監査"),
            wall_clock_hours=round(rescore_perf_h + calib_h + audit_h, 2),
            human_touch_hours=0.5,
            db_read_intensive=True,
            requires_new_oof=False,
            notes="モデル再学習なし。DB 到達必須。",
        ),
        CostScenario(
            key="rescore_only_full_history",
            label="現行モデルで全履歴再スコア",
            steps=("predict_race 9999 レース", "校正 CSV 更新"),
            wall_clock_hours=round(rescore_full_h, 2),
            human_touch_hours=0.25,
            db_read_intensive=True,
            requires_new_oof=False,
            notes="監査 CSV 母集団更新のみ。",
        ),
        CostScenario(
            key="wf_retrain_rescore_audit",
            label="Walk-Forward 全 fold 再学習 + deploy 再スコア + 監査",
            steps=(
                f"Layer1 WF {WF_FOLDS} fold 再学習",
                "OOF/deploy CSV 再生成",
                "v3 校正 + FPA 再監査",
            ),
            wall_clock_hours=round(wf_total_h + rescore_full_h + calib_h + audit_h, 2),
            human_touch_hours=4.0,
            db_read_intensive=True,
            requires_new_oof=True,
            notes="L3 本格。GPU/CPU · 特徴量 I/O が支配的。",
        ),
        CostScenario(
            key="pre2025_retrain_single_fold",
            label="pre-2025 単一窓再学習 + 性能期間 rescore (試算)",
            steps=("単一 train 窓 fit", f"rescore {PERF_RACES} レース", "校正 + 監査"),
            wall_clock_hours=round(wf_train_fold_h + rescore_perf_h + calib_h + audit_h, 2),
            human_touch_hours=2.0,
            db_read_intensive=True,
            requires_new_oof=True,
            notes="全 fold より軽いカウンターファクト。リーク設計要レビュー。",
        ),
        CostScenario(
            key="l4_wf_shift_rescore_audit",
            label="L4 WF シフト対応再学習 + deploy 再スコア + 枠別校正 A/B + 監査",
            steps=(
                f"Layer1 WF {WF_FOLDS} fold (2025 を検証に含む)",
                "OOF/deploy CSV 再生成 · 70 列整合ゲート",
                "枠別 isotonic A/B + Decision 配線評価",
                f"rescore {PERF_RACES} レース · FPA 再監査",
            ),
            wall_clock_hours=round(wf_total_h + rescore_perf_h + calib_h * 3 + audit_h, 2),
            human_touch_hours=6.0,
            db_read_intensive=True,
            requires_new_oof=True,
            notes="FPA011 単窓禁止。Phase 1 合議後の本格 L3 レーン。",
        ),
    )


def _scenario_to_dict(scenario: CostScenario) -> dict[str, Any]:
    return {
        "key": scenario.key,
        "label": scenario.label,
        "steps": list(scenario.steps),
        "wall_clock_hours": scenario.wall_clock_hours,
        "human_touch_hours": scenario.human_touch_hours,
        "db_read_intensive": scenario.db_read_intensive,
        "requires_new_oof": scenario.requires_new_oof,
        "notes": scenario.notes,
    }


def run_deploy_retrain_cost_estimate(
    *,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    rescore_csv: Path = DEFAULT_RESCORE_CSV,
) -> dict[str, Any]:
    """コスト見積 JSON を生成する."""
    scenarios = build_retrain_cost_scenarios()
    assumptions = {
        "spike_races": SPIKE_RACES,
        "spike_wall_clock_sec": SPIKE_WALL_CLOCK_SEC,
        "sec_per_race_est": _sec_per_race_from_spike(),
        "perf_races": PERF_RACES,
        "full_history_races": FULL_HISTORY_RACES,
        "wf_folds": WF_FOLDS,
        "fpa009_audit_sec": FPA009_AUDIT_WALL_CLOCK_SEC,
        "rescore_csv": str(rescore_csv),
    }
    recommended = next((s for s in scenarios if s.key == "pre2025_retrain_single_fold"), scenarios[0])

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "assumptions": assumptions,
        "scenarios": [_scenario_to_dict(s) for s in scenarios],
        "conclusions": {
            "cheapest_next_experiment": "rescore_only_perf",
            "l3_full_lane": "wf_retrain_rescore_audit",
            "recommended_counterfactual": recommended.key,
            "recommended_wall_clock_hours": recommended.wall_clock_hours,
            "recommended_human_touch_hours": recommended.human_touch_hours,
            "note": ("校正のみ (v3) は ~0.5h。L3 単一窓試算 ~4h。全 WF 再学習は ~45h+ 規模。"),
        },
    }

    output_root.mkdir(parents=True, exist_ok=True)
    json_path = output_root / "stage1_deploy_retrain_cost_estimate.json"
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    logger.info("deploy_retrain_cost_estimate_complete", json_path=str(json_path))
    artifact["json_path"] = str(json_path)
    return artifact
