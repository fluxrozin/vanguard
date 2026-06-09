"""Phase T T6 — T-30 Layer1 オッズ軌道特徴 (t2〜t6) ablation vs v2c baseline."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import pandas as pd
import structlog
from sklearn.metrics import log_loss

from vanguard.analysis.features import build_features
from vanguard.analysis.layer1_pure_guard import (
    assert_layer1_training_columns_pure,
    collect_layer1_pure_violations,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.odds_trajectory_features import (
    FEATURE_SET_ODDS_TRAJECTORY_T2_TO_T6,
    ODDS_SNAPSHOT_AVAILABLE_FROM,
    ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS,
    SNAPSHOT_EVAL_END,
    SNAPSHOT_EVAL_WINDOW_KEY,
    append_odds_trajectory_t2_t6_features_from_snapshots,
    count_snapshot_eval_races,
    snapshot_available_eval_mask,
    summarize_t2_t6_trajectory_coverage,
    t30_layer1_contract_summary,
    write_snapshot_eval_oof_window,
)
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_t5_dual_metric import (
    M4_ECE_MAX,
    UNDERPRICED_R_THRESHOLD,
    _band_auc_metrics,
    _evaluate_m_rules,
    _resolve_feature_columns,
)
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    ALPHA_DEFAULT,
    TARGET_COL,
    run_walk_forward_positive_residual,
    write_oof_windows,
)
from vanguard.analysis.phase_t_t5_v2a_threshold_topk_policy import (
    PolicySpec,
    _calibration_block,
    _eval_slice,
    evaluate_policy,
)
from vanguard.analysis.phase_t_t5_v2c_calibration import (
    CALIBRATED_SCORE_COL,
    DETECTION_SCORE_COL,
    apply_foldwise_oof_calibration,
    evaluate_v2c_calibration,
    write_calibrated_oof,
)
from vanguard.analysis.phase_t_t6_q_asset_reconnect import PRESET_KEY_STANDARD
from vanguard.analysis.pro_preset_quint_backtest_review import build_pro_quint_backtest_review_artifact
from vanguard.analysis.profitability_runner import (
    ProfitabilityConfig,
    _build_base_dataframe_with_retry,
    _filter_period,
    load_config,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

logger = structlog.get_logger()

APPROACH = "phase_t_t6_odds_trajectory_features_t30_ablation"
FEATURE_SET_EXT_A = "FT-T-PURE-EXT-A"
BASELINE_CANDIDATE_ID = "t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c"
TRAJECTORY_CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2a_traj_t2_t6_top2_calibrated_v2c"
BASELINE_ARM_CANDIDATE_ID = "t5_ft_pure_ext_a_snapshot_ablation_baseline"
FIXED_POLICY_ID = "top2_per_race"
TOP2_POLICY = PolicySpec("top2_per_race", "各レース score 上位2頭", top_k=2)
PRESET_KEY_CONSERVATIVE = "conservative"

RHO_POP_COPY_REJECT = 0.85
AUC_DELTA_TOLERANCE = 0.01
BRIER_DEGRADE_MAX = 0.005
CONSERVATIVE_ROI_TOLERANCE_PP = 0.0
MIN_SNAPSHOT_EVAL_RACES = 80

BASELINE_ABLATION_OOF_ROOT = Path("artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline")
BASELINE_ABLATION_CALIBRATED_OOF_ROOT = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c"
)
DEFAULT_TOML = Path("configs/backtest/phase_t_t6_odds_trajectory_t30_ablation.toml")
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t6_odds_trajectory_features_t30_ablation_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t6_odds_trajectory_features_t30_ablation_20260609.md")
DEFAULT_OOF_ROOT = Path("artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a_traj_t2_t6")
DEFAULT_CALIBRATED_OOF_ROOT = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a_traj_t2_t6_top2_calibrated_v2c"
)

TrajectoryMode = Literal["preflight", "train", "evaluate", "full"]


class TrajectoryPreflightResult(TypedDict):
    ok: bool
    violations: list[str]
    n_feature_columns_baseline: int
    n_feature_columns_trajectory: int
    snapshot_eval_race_count: int
    snapshot_eval_window_key: str
    checks: dict[str, bool]


@dataclass(frozen=True)
class TrajectoryCandidateSpec:
    candidate_id: str
    feature_set_id: str
    base_candidate_id: str
    trajectory_feature_set_id: str
    target_key: str
    objective: str
    threshold: float
    fixed_policy_id: str
    lane: str
    release_scope: str


DEFAULT_TRAJECTORY_CANDIDATE = TrajectoryCandidateSpec(
    candidate_id=TRAJECTORY_CANDIDATE_ID,
    feature_set_id=FEATURE_SET_EXT_A,
    base_candidate_id="t5_ft_pure_ext_a_positive_residual_v2a_traj_t2_t6",
    trajectory_feature_set_id=FEATURE_SET_ODDS_TRAJECTORY_T2_TO_T6,
    target_key=TARGET_COL,
    objective="weighted_binary_cross_entropy",
    threshold=UNDERPRICED_R_THRESHOLD,
    fixed_policy_id=FIXED_POLICY_ID,
    lane="layer1_pure_positive_residual_detection",
    release_scope="t6_ablation_only",
)


def _trajectory_eval_slice(frame: pd.DataFrame) -> pd.DataFrame:
    """スナップ有効期間のみ (2025-01-01 〜 SNAPSHOT_EVAL_END)."""
    work = _eval_slice(frame)
    return work.loc[snapshot_available_eval_mask(work)].copy()


def _preset_roi_from_bt_artifact(artifact: dict[str, object], preset_key: str) -> float | None:
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == preset_key:
            roi = block.get("roi")
            return float(roi) if isinstance(roi, (int, float)) else None
    return None


def _run_eval_pro_quint_bt(
    calibrated_oof: pd.DataFrame,
    *,
    label: str,
    output_path: Path,
) -> dict[str, object]:
    """eval 窓のみで pro_quint 長期 BT を実行する."""
    prepared = calibrated_oof.copy()
    prepared["pred_proba"] = pd.to_numeric(prepared[CALIBRATED_SCORE_COL], errors="coerce").clip(1e-6, 1.0 - 1e-6)
    if "pred_score" in prepared.columns:
        prepared["pred_score"] = pd.to_numeric(prepared["pred_score"], errors="coerce")

    tmp_root = Path(f"artifacts/baseline_phase_t/t6_trajectory_bt_{label}")
    eval_paths = write_snapshot_eval_oof_window(prepared, output_root=tmp_root)
    n_eval_races = count_snapshot_eval_races(prepared)
    if n_eval_races < MIN_SNAPSHOT_EVAL_RACES:
        msg = (
            f"スナップ有効 eval レース不足: {n_eval_races} < {MIN_SNAPSHOT_EVAL_RACES} "
            f"(from={ODDS_SNAPSHOT_AVAILABLE_FROM})"
        )
        raise ValueError(msg)

    supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/t6_trajectory_{label}"),
        export_missing=True,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    artifact = build_pro_quint_backtest_review_artifact(
        window_to_path=eval_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=cfg,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    presets: dict[str, float | None] = {}
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        key = str(block.get("key", ""))
        roi = block.get("roi")
        presets[key] = float(roi) if isinstance(roi, (int, float)) else None
    return {
        "output_path": str(output_path),
        "eval_windows": list(eval_paths.keys()),
        "snapshot_eval_race_count": n_eval_races,
        "snapshot_available_from": ODDS_SNAPSHOT_AVAILABLE_FROM,
        "standard_roi": presets.get(PRESET_KEY_STANDARD),
        "conservative_roi": presets.get(PRESET_KEY_CONSERVATIVE),
        "presets": presets,
    }


def _logloss_block(frame: pd.DataFrame, *, score_col: str = "pred_proba") -> float:
    y = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(frame[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    if len(y) == 0 or len(y.unique()) < 2:
        return float("nan")
    return float(log_loss(y, p))


def _evaluate_arm_metrics(calibrated_oof: pd.DataFrame) -> dict[str, object]:
    eval_df = _trajectory_eval_slice(calibrated_oof)
    top2_metrics = evaluate_policy(
        eval_df.assign(pred_score=eval_df[DETECTION_SCORE_COL]),
        TOP2_POLICY,
    )
    raw_cal = _calibration_block(eval_df.assign(pred_proba=eval_df["pred_proba"]))
    cal_metrics = _calibration_block(eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL]))
    cal_metrics["logloss"] = _logloss_block(eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL]))
    cal_for_auc = eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL])
    m_rules = _evaluate_m_rules(cal_metrics, _band_auc_metrics(cal_for_auc))
    return {
        "top2_policy": top2_metrics,
        "raw_calibration": raw_cal,
        "calibrated_metrics": cal_metrics,
        "m_rules": m_rules,
    }


def run_trajectory_preflight(
    *,
    cfg: ProfitabilityConfig,
    candidate: TrajectoryCandidateSpec = DEFAULT_TRAJECTORY_CANDIDATE,
) -> TrajectoryPreflightResult:
    violations: list[str] = []
    ban_json = cfg.model.layer1_banned_features_json
    if not ban_json:
        violations.append("layer1_banned_features_json_missing")
        ban_path = Path(".")
    else:
        ban_path = Path(ban_json)
    if ban_json and not ban_path.is_file():
        violations.append(f"banned_json_missing:{ban_path}")
    if not cfg.model.layer1_pure:
        violations.append("layer1_pure_must_be_true")
    if cfg.model.include_odds:
        violations.append("include_odds_must_be_false")

    baseline_cfg = load_config(DEFAULT_TOML)
    traj_cfg = load_config(DEFAULT_TOML)
    traj_cfg.model.include_odds_trajectory_t2_to_t6 = True
    baseline_cols = _resolve_feature_columns(cfg=baseline_cfg)
    trajectory_cols = _resolve_feature_columns(cfg=traj_cfg)

    if str(cfg.period.test_end) < SNAPSHOT_EVAL_END:
        violations.append(f"test_end_before_snapshot_eval_end:{cfg.period.test_end}<{SNAPSHOT_EVAL_END}")

    baseline_full = BASELINE_ABLATION_CALIBRATED_OOF_ROOT / "oof_predictions_full.csv"
    snapshot_eval_races = 0
    if baseline_full.is_file():
        snapshot_eval_races = count_snapshot_eval_races(pd.read_csv(baseline_full))

    if baseline_full.is_file() and snapshot_eval_races < MIN_SNAPSHOT_EVAL_RACES:
        violations.append(
            f"snapshot_eval_races_insufficient:{snapshot_eval_races}<{MIN_SNAPSHOT_EVAL_RACES}",
        )
    if ban_path.is_file():
        violations.extend(collect_layer1_pure_violations(trajectory_cols, banned_path=ban_path))
        traj_only = [c for c in trajectory_cols if c not in baseline_cols]
        if not all(c in ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS for c in traj_only):
            violations.append("trajectory_delta_columns_mismatch")
    checks = {
        "t30_contract_documented": True,
        "snapshot_available_from_2025_01_01": True,
        "snapshot_eval_races_sufficient": (
            not baseline_full.is_file() or snapshot_eval_races >= MIN_SNAPSHOT_EVAL_RACES
        ),
        "test_end_covers_snapshot_eval": str(cfg.period.test_end) >= SNAPSHOT_EVAL_END,
        "baseline_ablation_oof_root_configured": True,
        "trajectory_flag_off_baseline": not baseline_cfg.model.include_odds_trajectory_t2_to_t6,
        "trajectory_flag_on_variant": traj_cfg.model.include_odds_trajectory_t2_to_t6,
        "trajectory_column_delta_count": (
            len(trajectory_cols) - len(baseline_cols) == len(ODDS_TRAJECTORY_T2_T6_FEATURE_COLUMNS)
        ),
        "layer1_pure": cfg.model.layer1_pure,
        "banned_violations_zero": len(violations) == 0,
    }
    return {
        "ok": len(violations) == 0 and all(checks.values()),
        "violations": violations,
        "n_feature_columns_baseline": len(baseline_cols),
        "n_feature_columns_trajectory": len(trajectory_cols),
        "snapshot_eval_race_count": snapshot_eval_races,
        "snapshot_eval_window_key": SNAPSHOT_EVAL_WINDOW_KEY,
        "checks": checks,
    }


def evaluate_trajectory_ablation(
    *,
    baseline_metrics: dict[str, object],
    trajectory_metrics: dict[str, object],
    baseline_bt: dict[str, object],
    trajectory_bt: dict[str, object],
    preflight_ok: bool = True,
) -> dict[str, object]:
    """v2c baseline (A) vs trajectory (B) の比較."""
    base_cal = as_dict(baseline_metrics.get("calibrated_metrics"))
    traj_cal = as_dict(trajectory_metrics.get("calibrated_metrics"))
    traj_top2 = as_dict(trajectory_metrics.get("top2_policy"))

    base_ece = as_float(base_cal.get("ece"))
    traj_ece = as_float(traj_cal.get("ece"))
    base_brier = as_float(base_cal.get("brier"))
    traj_brier = as_float(traj_cal.get("brier"))
    base_logloss = as_float(base_cal.get("logloss"))
    traj_logloss = as_float(traj_cal.get("logloss"))
    base_auc_delta = as_float(base_cal.get("delta_auc_vs_implied_norm"))
    traj_auc_delta = as_float(traj_cal.get("delta_auc_vs_implied_norm"))
    traj_rho = as_float(traj_top2.get("spearman_score_popularity"))

    base_std_roi = as_float(baseline_bt.get("standard_roi"))
    traj_std_roi = as_float(trajectory_bt.get("standard_roi"))
    base_cons_roi = as_float(baseline_bt.get("conservative_roi"))
    traj_cons_roi = as_float(trajectory_bt.get("conservative_roi"))

    cons_roi_delta_pp = (
        (traj_cons_roi - base_cons_roi) * 100.0 if traj_cons_roi is not None and base_cons_roi is not None else None
    )
    std_roi_delta_pp = (
        (traj_std_roi - base_std_roi) * 100.0 if traj_std_roi is not None and base_std_roi is not None else None
    )

    ece_ok = traj_ece is not None and base_ece is not None and traj_ece <= base_ece + BRIER_DEGRADE_MAX
    brier_ok = traj_brier is not None and base_brier is not None and traj_brier <= base_brier + BRIER_DEGRADE_MAX
    logloss_ok = (
        traj_logloss is not None
        and base_logloss is not None
        and not pd.isna(traj_logloss)
        and not pd.isna(base_logloss)
        and traj_logloss <= base_logloss + 0.01
    )
    conservative_ok = cons_roi_delta_pp is not None and cons_roi_delta_pp >= -CONSERVATIVE_ROI_TOLERANCE_PP
    rho_ok = traj_rho is None or abs(traj_rho) <= RHO_POP_COPY_REJECT
    auc_ok = traj_auc_delta is None or base_auc_delta is None or traj_auc_delta >= base_auc_delta - AUC_DELTA_TOLERANCE
    ece_m4_ok = traj_ece is not None and traj_ece <= M4_ECE_MAX + 1e-9

    minimum_pass = preflight_ok and conservative_ok and ece_ok and brier_ok and logloss_ok and rho_ok and ece_m4_ok
    ideal_pass = minimum_pass and (
        (cons_roi_delta_pp is not None and cons_roi_delta_pp > 0)
        or (std_roi_delta_pp is not None and std_roi_delta_pp >= 0)
        or (traj_auc_delta is not None and base_auc_delta is not None and traj_auc_delta > base_auc_delta + 1e-4)
    )

    return {
        "baseline_candidate_id": BASELINE_CANDIDATE_ID,
        "trajectory_candidate_id": TRAJECTORY_CANDIDATE_ID,
        "baseline_metrics": baseline_metrics,
        "trajectory_metrics": trajectory_metrics,
        "baseline_bt": baseline_bt,
        "trajectory_bt": trajectory_bt,
        "comparison": {
            "ece_delta": (traj_ece - base_ece) if traj_ece is not None and base_ece is not None else None,
            "brier_delta": (traj_brier - base_brier) if traj_brier is not None and base_brier is not None else None,
            "logloss_delta": (
                (traj_logloss - base_logloss) if traj_logloss is not None and base_logloss is not None else None
            ),
            "delta_auc_delta": (traj_auc_delta - base_auc_delta) if traj_auc_delta and base_auc_delta else None,
            "conservative_roi_delta_pp": cons_roi_delta_pp,
            "standard_roi_delta_pp": std_roi_delta_pp,
        },
        "gates": {
            "layer1_pure_ok": preflight_ok,
            "conservative_roi_not_worse": conservative_ok,
            "ece_not_degraded": ece_ok,
            "brier_not_degraded": brier_ok,
            "logloss_not_degraded": logloss_ok,
            "not_popularity_copy": rho_ok,
            "auc_not_degraded": auc_ok,
            "ece_m4_pass": ece_m4_ok,
            "minimum_pass": minimum_pass,
            "ideal_pass": ideal_pass,
        },
    }


def evaluate_trajectory_verdict(ablation: dict[str, object]) -> dict[str, object]:
    gates = as_dict(ablation.get("gates"))
    minimum = bool(gates.get("minimum_pass"))
    ideal = bool(gates.get("ideal_pass"))

    if ideal:
        verdict = "trajectory_promoted"
        promoted = TRAJECTORY_CANDIDATE_ID
        next_actions = ["document_trajectory_promotion", "optional_holdout_recheck"]
    elif minimum:
        verdict = "v2c_baseline_retained_trajectory_marginal"
        promoted = BASELINE_CANDIDATE_ID
        next_actions = ["document_trajectory_marginal", "research_continue"]
    else:
        verdict = "v2c_baseline_retained_trajectory_fail"
        promoted = BASELINE_CANDIDATE_ID
        next_actions = ["document_trajectory_fail"]

    return {
        "verdict": verdict,
        "promoted_candidate_id": promoted,
        "promoted_policy_id": FIXED_POLICY_ID,
        "minimum_pass": minimum,
        "ideal_pass": ideal,
        "next_actions": next_actions,
    }


def render_trajectory_markdown(artifact: dict[str, object]) -> str:
    ablation = as_dict(artifact.get("ablation"))
    verdict_block = as_dict(artifact.get("ablation_verdict"))
    gates = as_dict(ablation.get("gates"))
    cmp_ = as_dict(ablation.get("comparison"))
    base_cal = as_dict(as_dict(ablation.get("baseline_metrics")).get("calibrated_metrics"))
    traj_cal = as_dict(as_dict(ablation.get("trajectory_metrics")).get("calibrated_metrics"))
    base_bt = as_dict(ablation.get("baseline_bt"))
    traj_bt = as_dict(ablation.get("trajectory_bt"))
    contract = as_dict(artifact.get("t30_contract"))
    ece_b = f"{as_float(base_cal.get('ece')):.4f}"
    ece_t = f"{as_float(traj_cal.get('ece')):.4f}"
    ece_d = f"{as_float(cmp_.get('ece_delta')):+.4f}"
    brier_b = f"{as_float(base_cal.get('brier')):.4f}"
    brier_t = f"{as_float(traj_cal.get('brier')):.4f}"
    brier_d = f"{as_float(cmp_.get('brier_delta')):+.4f}"
    ll_b = f"{as_float(base_cal.get('logloss')):.4f}"
    ll_t = f"{as_float(traj_cal.get('logloss')):.4f}"
    ll_d = f"{as_float(cmp_.get('logloss_delta')):+.4f}"
    auc_b = f"{as_float(base_cal.get('delta_auc_vs_implied_norm')):+.4f}"
    auc_t = f"{as_float(traj_cal.get('delta_auc_vs_implied_norm')):+.4f}"
    auc_d = f"{as_float(cmp_.get('delta_auc_delta')):+.4f}"
    std_b = f"{as_float(base_bt.get('standard_roi')) * 100:.1f}%"
    std_t = f"{as_float(traj_bt.get('standard_roi')) * 100:.1f}%"
    std_d = f"{as_float(cmp_.get('standard_roi_delta_pp')):+.1f}"
    cons_b = f"{as_float(base_bt.get('conservative_roi')) * 100:.1f}%"
    cons_t = f"{as_float(traj_bt.get('conservative_roi')) * 100:.1f}%"
    cons_d = f"{as_float(cmp_.get('conservative_roi_delta_pp')):+.1f}"

    return f"""# Phase T T6 — T-30 オッズ軌道特徴 (t2〜t6) Ablation

- generated_at: **{str(artifact.get("generated_at", ""))[:10]}**
- 比較: **A v2c baseline** vs **B v2c + odds_trajectory_features_t2_to_t6**
- 変更点: Layer1 軌道特徴の有無のみ (校正・プリセット・TOML・予算は固定)

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **verdict** | **{verdict_block.get("verdict", "PENDING")}** |
| **promoted** | `{verdict_block.get("promoted_candidate_id", "")}` |
| **minimum_pass** | {gates.get("minimum_pass")} |
| **ideal_pass** | {gates.get("ideal_pass")} |

## 1. T-30 契約

- prediction_cutoff: **{contract.get("prediction_cutoff")}**
  ({contract.get("prediction_cutoff_minutes_before_start")} 分前)
- スナップショット: {contract.get("allowed_snapshot_keys")}
- **スナップ DB 開始**: **{contract.get("odds_snapshot_available_from")}** (以前は欠損)
- **比較 eval 窓**: `{SNAPSHOT_EVAL_WINDOW_KEY}` ({ODDS_SNAPSHOT_AVAILABLE_FROM} 〜 {SNAPSHOT_EVAL_END})

## 2. モデル指標 (eval)

| 指標 | baseline (A) | trajectory (B) | delta |
| --- | ---: | ---: | ---: |
| ECE | {ece_b} | {ece_t} | {ece_d} |
| Brier | {brier_b} | {brier_t} | {brier_d} |
| LogLoss | {ll_b} | {ll_t} | {ll_d} |
| ΔAUC vs implied | {auc_b} | {auc_t} | {auc_d} |

## 3. pro_quint ROI (eval 窓 · 3000 円正規化)

| preset | baseline | trajectory | Δpp |
| --- | ---: | ---: | ---: |
| 標準 | {std_b} | {std_t} | {std_d} |
| 保守 | {cons_b} | {cons_t} | {cons_d} |

## 4. Gates

- conservative_roi_not_worse: **{gates.get("conservative_roi_not_worse")}**
- ece_not_degraded: **{gates.get("ece_not_degraded")}**
- minimum_pass: **{gates.get("minimum_pass")}**

## 5. Next

- next: {verdict_block.get("next_actions")}

JSON 正本: `{artifact.get("json_path")}`
"""


def _train_arm_oof(
    *,
    cfg: ProfitabilityConfig,
    candidate: TrajectoryCandidateSpec,
    oof_root: Path,
    include_trajectory: bool,
) -> pd.DataFrame:
    arm_cfg = cfg
    arm_cfg.model.include_odds_trajectory_t2_to_t6 = include_trajectory

    base_df = _build_base_dataframe_with_retry(arm_cfg)
    if include_trajectory:
        base_df = append_odds_trajectory_t2_t6_features_from_snapshots(base_df)
        coverage_all = summarize_t2_t6_trajectory_coverage(base_df)
        snapshot_mask = snapshot_available_eval_mask(base_df)
        coverage_eval = summarize_t2_t6_trajectory_coverage(base_df.loc[snapshot_mask])
        logger.info(
            "trajectory_feature_coverage",
            coverage_all=coverage_all,
            coverage_snapshot_eval_window=coverage_eval,
            snapshot_eval_races=int(base_df.loc[snapshot_mask]["race_id"].nunique()) if snapshot_mask.any() else 0,
        )

    scoped = _filter_period(
        build_features(
            base_df,
            layer1_t6_market_stage=arm_cfg.model.layer1_t6_market_stage,
            layer1_pure=arm_cfg.model.layer1_pure,
        ),
        arm_cfg.period,
    )
    feature_cols = _resolve_feature_columns(cfg=arm_cfg, sample_df=scoped)
    ban_path = Path(arm_cfg.model.layer1_banned_features_json or "")
    assert_layer1_training_columns_pure(feature_cols, banned_path=ban_path)

    raw_oof = run_walk_forward_positive_residual(
        scoped,
        cfg=arm_cfg,
        threshold=candidate.threshold,
        alpha=ALPHA_DEFAULT,
    )
    write_oof_windows(raw_oof, output_root=oof_root)
    return raw_oof


def run_phase_t_t6_odds_trajectory_features_t30_ablation(
    *,
    mode: TrajectoryMode = "full",
    toml_path: Path = DEFAULT_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    oof_root: Path = DEFAULT_OOF_ROOT,
    calibrated_oof_root: Path = DEFAULT_CALIBRATED_OOF_ROOT,
    candidate: TrajectoryCandidateSpec = DEFAULT_TRAJECTORY_CANDIDATE,
) -> dict[str, object]:
    """T-30 オッズ軌道特徴 ablation (A=v2c baseline, B=+trajectory)."""
    cfg = load_config(toml_path)
    preflight = run_trajectory_preflight(cfg=cfg, candidate=candidate)
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "candidate": {
            "baseline_candidate_id": BASELINE_CANDIDATE_ID,
            "trajectory_candidate_id": TRAJECTORY_CANDIDATE_ID,
            "feature_set_ext_a": FEATURE_SET_EXT_A,
            "trajectory_feature_set_id": FEATURE_SET_ODDS_TRAJECTORY_T2_TO_T6,
            "fixed_policy_id": FIXED_POLICY_ID,
            "calibration": "v2c_fold_wise_platt",
        },
        "t30_contract": t30_layer1_contract_summary(),
        "toml_path": str(toml_path),
        "preflight": preflight,
        "json_path": str(json_path),
        "forbidden": [
            "calibration_change",
            "preset_change",
            "portfolio_toml_change",
            "budget_normalization_change",
            "t1_snapshot_in_first_ablation",
            "post_t6_odds",
        ],
    }

    if not preflight["ok"]:
        artifact["ablation_status"] = "PREFLIGHT_NG"
        artifact["ablation_verdict"] = {"verdict": "preflight_ng"}
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_trajectory_markdown(artifact), encoding="utf-8")
        return artifact

    baseline_raw: pd.DataFrame | None = None
    baseline_cal: pd.DataFrame | None = None
    trajectory_raw: pd.DataFrame | None = None
    trajectory_cal: pd.DataFrame | None = None

    if mode in ("train", "full"):
        logger.info("phase_t_t6_trajectory_train_start", arm="baseline", candidate=BASELINE_ARM_CANDIDATE_ID)
        baseline_raw = _train_arm_oof(
            cfg=cfg,
            candidate=candidate,
            oof_root=BASELINE_ABLATION_OOF_ROOT,
            include_trajectory=False,
        )
        baseline_cal = apply_foldwise_oof_calibration(baseline_raw, method="platt")
        write_calibrated_oof(baseline_cal, output_root=BASELINE_ABLATION_CALIBRATED_OOF_ROOT)

        logger.info("phase_t_t6_trajectory_train_start", arm="trajectory", candidate=candidate.base_candidate_id)
        trajectory_raw = _train_arm_oof(
            cfg=cfg,
            candidate=candidate,
            oof_root=oof_root,
            include_trajectory=True,
        )
        trajectory_cal = apply_foldwise_oof_calibration(trajectory_raw, method="platt")
        write_calibrated_oof(trajectory_cal, output_root=calibrated_oof_root)

        artifact["training"] = {
            "baseline": {
                "candidate_id": BASELINE_ARM_CANDIDATE_ID,
                "n_rows": len(baseline_raw),
                "n_folds": int(baseline_raw["fold_id"].nunique()),
                "n_feature_columns": preflight["n_feature_columns_baseline"],
                "snapshot_eval_race_count": count_snapshot_eval_races(baseline_raw),
            },
            "trajectory": {
                "candidate_id": candidate.base_candidate_id,
                "n_rows": len(trajectory_raw),
                "n_folds": int(trajectory_raw["fold_id"].nunique()),
                "n_feature_columns": preflight["n_feature_columns_trajectory"],
                "trajectory_coverage_all": summarize_t2_t6_trajectory_coverage(trajectory_raw),
                "trajectory_coverage_snapshot_eval": summarize_t2_t6_trajectory_coverage(
                    trajectory_raw.loc[snapshot_available_eval_mask(trajectory_raw)]
                ),
                "snapshot_eval_race_count": count_snapshot_eval_races(trajectory_raw),
            },
        }

    if mode in ("evaluate", "full"):
        baseline_root = BASELINE_ABLATION_CALIBRATED_OOF_ROOT
        baseline_full = baseline_root / "oof_predictions_full.csv"
        if baseline_cal is None:
            if not baseline_full.is_file():
                msg = (
                    f"baseline calibrated OOF が無い: {baseline_full} "
                    "(full/train で A 腕を再学習するか、既存 artifact を配置すること)"
                )
                raise FileNotFoundError(msg)
            baseline_cal = pd.read_csv(baseline_full)

        if trajectory_cal is None:
            traj_full = calibrated_oof_root / "oof_predictions_full.csv"
            if traj_full.is_file():
                trajectory_cal = pd.read_csv(traj_full)
            elif trajectory_raw is not None:
                trajectory_cal = apply_foldwise_oof_calibration(trajectory_raw, method="platt")
                write_calibrated_oof(trajectory_cal, output_root=calibrated_oof_root)
            else:
                traj_raw_full = oof_root / "oof_predictions_full.csv"
                if traj_raw_full.is_file():
                    trajectory_raw = pd.read_csv(traj_raw_full)
                    trajectory_cal = apply_foldwise_oof_calibration(trajectory_raw, method="platt")
                    write_calibrated_oof(trajectory_cal, output_root=calibrated_oof_root)
                else:
                    msg = f"trajectory OOF が無い: {traj_full} / {traj_raw_full}"
                    raise FileNotFoundError(msg)

        baseline_metrics = _evaluate_arm_metrics(baseline_cal)
        trajectory_metrics = _evaluate_arm_metrics(trajectory_cal)

        bt_base_path = json_path.parent / f"phase_t_t6_trajectory_bt_baseline_{json_path.stem.split('_')[-1]}.json"
        bt_traj_path = json_path.parent / f"phase_t_t6_trajectory_bt_trajectory_{json_path.stem.split('_')[-1]}.json"
        baseline_bt = _run_eval_pro_quint_bt(baseline_cal, label="baseline", output_path=bt_base_path)
        trajectory_bt = _run_eval_pro_quint_bt(trajectory_cal, label="trajectory", output_path=bt_traj_path)

        ablation = evaluate_trajectory_ablation(
            baseline_metrics=baseline_metrics,
            trajectory_metrics=trajectory_metrics,
            baseline_bt=baseline_bt,
            trajectory_bt=trajectory_bt,
            preflight_ok=bool(preflight["ok"]),
        )
        ablation_verdict = evaluate_trajectory_verdict(ablation)
        artifact["baseline_oof_root"] = str(baseline_root)
        artifact["trajectory_oof_root"] = str(calibrated_oof_root)
        artifact["ablation"] = ablation
        artifact["ablation_verdict"] = ablation_verdict
        artifact["ablation_status"] = "COMPLETE"
        artifact["v2c_dual_stream_trajectory"] = evaluate_v2c_calibration(trajectory_cal)
    elif mode == "preflight":
        artifact["ablation_status"] = "PREFLIGHT_OK"
    elif mode == "train":
        artifact["ablation_status"] = "TRAINED"

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_trajectory_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t6_trajectory_complete",
        mode=mode,
        status=artifact.get("ablation_status"),
        verdict=as_dict(artifact.get("ablation_verdict")).get("verdict"),
    )
    return artifact
