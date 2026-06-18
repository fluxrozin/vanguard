"""Stage1 L4 — Decision v0_2 パイロット（OOF v3 起点）."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.decision_contract import LABEL_REALIZED_PROFIT_UNITS
from vanguard.analysis.decision_dataset import build_decision_dataset_from_predictions
from vanguard.analysis.decision_train import (
    _group_train_test_indices,
    _race_id_group_series,
    train_decision_lgbm,
)
from vanguard.analysis.five_presets_performance_audit import (
    PERFORMANCE_TEST_END,
    PERFORMANCE_TEST_START,
)
from vanguard.analysis.stage1_deploy_remediation import DEFAULT_CALIBRATED_V3_OOF

logger = structlog.get_logger()

EXPERIMENT_ID = "stage1_l4_decision_pilot"
APPROACH_VERSION = "l4_decision_v0_2_oof_v3_v1"
TARGET_PRESET = "focus"

DEFAULT_OOF_PATH = DEFAULT_CALIBRATED_V3_OOF
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_l4_decision_pilot")
DEFAULT_JSON = DEFAULT_OUTPUT_ROOT / "stage1_l4_decision_pilot_20260615.json"
DEFAULT_MD = Path("docs/analysis/evidence/stage1_l4_decision_pilot_20260615.md")


class L4DecisionPilotArtifact(TypedDict, total=False):
    generated_at: str
    experiment_id: str
    approach_version: str
    status: str
    target_preset: str
    oof_path: str
    audit_window: dict[str, str]
    decision_rows: int
    train_metrics: dict[str, Any]
    test_flat_bet_roi_pct: dict[str, float | None]
    notes: list[str]
    json_path: str
    md_path: str


def _filter_audit_window(frame: pd.DataFrame) -> pd.DataFrame:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    mask = (dates >= pd.Timestamp(PERFORMANCE_TEST_START)) & (dates <= pd.Timestamp(PERFORMANCE_TEST_END))
    return frame.loc[mask].copy()


def _oof_to_predictions(frame: pd.DataFrame) -> pd.DataFrame:
    """v3 校正 OOF を predictions.csv 互換に変換する."""
    work = frame.copy()
    if "pred_proba_deploy_calibrated" in work.columns:
        work["pred_proba"] = pd.to_numeric(work["pred_proba_deploy_calibrated"], errors="coerce")
    elif "pred_proba_calibrated" in work.columns:
        work["pred_proba"] = pd.to_numeric(work["pred_proba_calibrated"], errors="coerce")
    else:
        work["pred_proba"] = pd.to_numeric(work["pred_proba"], errors="coerce")
    return work


def _flat_bet_roi_pct(rows: pd.DataFrame, stake_jpy: float = 100.0) -> float | None:
    if rows.empty:
        return None
    profit = pd.to_numeric(rows.get(LABEL_REALIZED_PROFIT_UNITS), errors="coerce").fillna(0.0)
    stake = stake_jpy * len(rows)
    if stake <= 0:
        return None
    return float(profit.sum() / stake * 100.0)


def _evaluate_test_roi(
    decision_df: pd.DataFrame,
    test_idx: list[int],
    *,
    stake_jpy: float = 100.0,
) -> dict[str, float | None]:
    """テスト行でのフラット買い ROI を baseline / decision 閾値で比較する."""
    test = decision_df.iloc[test_idx].copy()
    ev = pd.to_numeric(test.get("expected_value"), errors="coerce")
    baseline = test.loc[ev > 1.0]
    label = pd.to_numeric(test.get(LABEL_REALIZED_PROFIT_UNITS), errors="coerce").fillna(0.0)
    baseline_roi = _flat_bet_roi_pct(baseline, stake_jpy=stake_jpy)
    positive_label = test.loc[label > 0]
    return {
        "baseline_ev_gt_1_roi_pct": baseline_roi,
        "all_rows_roi_pct": _flat_bet_roi_pct(test, stake_jpy=stake_jpy),
        "positive_label_rows_roi_pct": _flat_bet_roi_pct(positive_label, stake_jpy=stake_jpy),
        "baseline_ev_gt_1_n": float(len(baseline)),
        "test_n": float(len(test)),
    }


def render_decision_pilot_markdown(artifact: L4DecisionPilotArtifact) -> str:
    roi = artifact.get("test_flat_bet_roi_pct", {})
    train = artifact.get("train_metrics", {})
    lines = [
        "# Stage1 L4 — Decision v0_2 パイロット — 2026-06-15",
        "",
        "## 要点",
        "",
        "- **目的**: v3 校正 OOF から Decision v0_2 を学習し、テスト分割でフラット買い ROI を参考比較する。",
        "- **対象枠**: 利益最大（執行層パイロットの先行検証）— **MILP 未配線** · 行単位の参考値。",
        f"- **学習 status**: {train.get('status', '—')}",
        "",
        "## テスト分割フラット買い ROI（参考）",
        "",
        "| 方式 | ROI % | 行数 |",
        "| --- | ---: | ---: |",
        f"| EV>1.0 baseline | {roi.get('baseline_ev_gt_1_roi_pct', '—')} | {roi.get('baseline_ev_gt_1_n', '—')} |",
        f"| 全テスト行 | {roi.get('all_rows_roi_pct', '—')} | {roi.get('test_n', '—')} |",
        "",
        f"JSON: `{artifact.get('json_path', DEFAULT_JSON)}`",
    ]
    return "\n".join(lines)


def run_l4_decision_pilot(
    *,
    oof_path: Path = DEFAULT_OOF_PATH,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    random_state: int = 42,
) -> L4DecisionPilotArtifact:
    """L4 Decision v0_2 パイロットを実行する."""
    if not oof_path.is_file():
        msg = f"OOF が無い: {oof_path}"
        raise FileNotFoundError(msg)

    raw = pd.read_csv(oof_path)
    scoped = _filter_audit_window(raw)
    predictions = _oof_to_predictions(scoped)
    decision_df = build_decision_dataset_from_predictions(
        predictions,
        include_v0_2_extras=True,
    )
    if decision_df.empty:
        msg = "Decision データセットが空"
        raise ValueError(msg)

    train_result = train_decision_lgbm(
        decision_df,
        test_size=0.25,
        random_state=random_state,
        split_mode="group_race_id",
        feature_set="v0_2",
        model_output_path=output_root / "decision_lgbm_v0_2.pkl",
    )

    test_roi: dict[str, float | None] = {}
    if train_result.get("status") == "ok":
        profit = pd.to_numeric(decision_df[LABEL_REALIZED_PROFIT_UNITS], errors="coerce")
        y = (profit > 0.0).astype(int)
        groups = _race_id_group_series(decision_df).to_numpy()
        _, test_idx, _ = _group_train_test_indices(groups, y, test_size=0.25, random_state=random_state)
        test_roi = _evaluate_test_roi(decision_df, list(test_idx))

    notes = [
        "Decision スコアの MILP 配線は Phase 1 — 本パイロットは行単位 ROI 参考のみ。",
        "本番 TOML 自動反映禁止。",
    ]
    if train_result.get("status") != "ok":
        notes.append(f"学習未完了: {train_result.get('reason', 'unknown')}")

    artifact = cast(
        L4DecisionPilotArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "experiment_id": EXPERIMENT_ID,
            "approach_version": APPROACH_VERSION,
            "status": "pilot_complete" if train_result.get("status") == "ok" else "pilot_partial",
            "target_preset": TARGET_PRESET,
            "oof_path": str(oof_path),
            "audit_window": {
                "start": PERFORMANCE_TEST_START,
                "end": PERFORMANCE_TEST_END,
            },
            "decision_rows": len(decision_df),
            "train_metrics": train_result,
            "test_flat_bet_roi_pct": test_roi,
            "notes": notes,
        },
    )

    output_root.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_decision_pilot_markdown(artifact), encoding="utf-8")
    artifact["json_path"] = str(json_path)
    artifact["md_path"] = str(md_path)
    logger.info("l4_decision_pilot_complete", json_path=str(json_path), status=artifact["status"])
    return artifact
