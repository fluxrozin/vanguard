"""Phase T U0 — L1-1 / v2c / v2e baseline 三モデル同一期間フル比較."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog
from sklearn.metrics import brier_score_loss, log_loss

from vanguard.analysis.features import build_features
from vanguard.analysis.guide_backtest_metrics import _race_topk_rates
from vanguard.analysis.layer1_pure_guard import assert_layer1_training_columns_pure
from vanguard.analysis.layer1_t6_i3_calibration import (
    _compute_ece,
    _odds_band_series,
    _popularity_band_series,
    _safe_roc_auc,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.odds_trajectory_features import SNAPSHOT_EVAL_END
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN, PRE_RACE_POPULARITY_T6_COLUMN
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_t5_dual_metric import (
    FEATURE_SET_ID as CORE_FEATURE_SET_ID,
)
from vanguard.analysis.phase_t_t5_dual_metric import (
    UNDERPRICED_R_THRESHOLD,
    _resolve_feature_columns,
)
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    ALPHA_DEFAULT,
    run_walk_forward_positive_residual,
    write_oof_windows,
)
from vanguard.analysis.phase_t_t5_v2c_calibration import (
    CALIBRATED_SCORE_COL,
    apply_foldwise_oof_calibration,
    write_calibrated_oof,
)
from vanguard.analysis.phase_t_t5_v2d_show_top3_joint_target_ablation import (
    FEATURE_SET_EXT_A,
    run_walk_forward_show_top3_joint_residual,
)
from vanguard.analysis.phase_t_t5_v2e_low_prob_calibration_ablation import (
    _low_bin_mean_gap_pt,
    _quantile_bin_table,
)
from vanguard.analysis.pro_preset_quint_backtest_review import build_pro_quint_backtest_review_artifact
from vanguard.analysis.profitability_runner import (
    ProfitabilityConfig,
    _build_base_dataframe_with_retry,
    _filter_period,
    load_config,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

logger = structlog.get_logger()

EXPERIMENT_ID = "phase_t_u0_three_model_full_comparison_202501_202602"
APPROACH = EXPERIMENT_ID

FULL_START = "2025-01-01"
FULL_END = SNAPSHOT_EVAL_END
OVERLAP_LEGACY_END = "2025-02-23"

EXT_A_EXTENDED_TOML = Path("configs/backtest/phase_t_t6_odds_trajectory_t30_ablation.toml")
CORE_EXTENDED_TOML = Path("configs/backtest/phase_t_u0_core_snapshot_extended.toml")

DEFAULT_JSON = Path(f"artifacts/monitoring/{EXPERIMENT_ID}.json")
DEFAULT_MD = Path(f"docs/analysis/evidence/{EXPERIMENT_ID}.md")
DEFAULT_REVIEW_MD = Path("docs/review/pro_preset_quint_backtest_review_phase_t_u0_three_model_202501_202602.md")

PRESET_KEYS = ("standard", "conservative", "diversified", "aggressive", "gamble")
PRESET_LABELS = {
    "standard": "標準",
    "conservative": "保守",
    "diversified": "分散",
    "aggressive": "積極",
    "gamble": "勝負",
}

U0Mode = Literal["preflight", "train", "evaluate", "full", "report"]


@dataclass(frozen=True)
class EvaluationSetSpec:
    key: str
    start: str
    end: str
    purpose: str


EVAL_SET_FULL = EvaluationSetSpec(
    key="full_202501_202602",
    start=FULL_START,
    end=FULL_END,
    purpose="正本",
)
EVAL_SET_OVERLAP = EvaluationSetSpec(
    key="overlap_legacy_eval",
    start=FULL_START,
    end=OVERLAP_LEGACY_END,
    purpose="過去比較用",
)
EVAL_SETS = (EVAL_SET_FULL, EVAL_SET_OVERLAP)


@dataclass(frozen=True)
class ModelSpec:
    key: str
    label: str
    candidate_id: str
    feature_set_id: str
    calibration: str
    raw_oof_root: Path
    calibrated_oof_root: Path
    extended_toml: Path
    train_kind: Literal["core_positive_residual", "ext_a_positive_residual", "show_top3_joint", "skip"]


MODEL_SPECS: tuple[ModelSpec, ...] = (
    ModelSpec(
        key="L1-1",
        label="L1-1",
        candidate_id="t5_ft_pure_core_u0_snapshot_extended_top2_calibrated_v2c",
        feature_set_id=CORE_FEATURE_SET_ID,
        calibration="v2c_fold_wise_platt",
        raw_oof_root=Path("artifacts/baseline_phase_t/t5_ft_pure_core_u0_snapshot_extended"),
        calibrated_oof_root=Path("artifacts/baseline_phase_t/t5_ft_pure_core_u0_snapshot_extended_top2_calibrated_v2c"),
        extended_toml=CORE_EXTENDED_TOML,
        train_kind="core_positive_residual",
    ),
    ModelSpec(
        key="v2c_baseline",
        label="v2c baseline",
        candidate_id="t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c",
        feature_set_id=FEATURE_SET_EXT_A,
        calibration="v2c_fold_wise_platt",
        raw_oof_root=Path("artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline"),
        calibrated_oof_root=Path(
            "artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c"
        ),
        extended_toml=EXT_A_EXTENDED_TOML,
        train_kind="skip",
    ),
    ModelSpec(
        key="v2e_baseline",
        label="v2e baseline",
        candidate_id="t5_ft_pure_ext_a_positive_residual_v2d_show_top3_u0_snapshot_extended_top2_calibrated_v2c",
        feature_set_id=FEATURE_SET_EXT_A,
        calibration="v2c_fold_wise_platt",
        raw_oof_root=Path(
            "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_u0_snapshot_extended"
        ),
        calibrated_oof_root=Path(
            "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_u0_snapshot_extended_top2_calibrated_v2c"
        ),
        extended_toml=EXT_A_EXTENDED_TOML,
        train_kind="show_top3_joint",
    ),
)


class PopulationSummary(TypedDict):
    race_count: int
    horse_count: int
    start: str
    end: str
    race_id_hash: str


def _date_mask(frame: pd.DataFrame, start: str, end: str) -> pd.Series:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    return (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))


def _race_id_fingerprint(race_ids: pd.Series) -> str:
    ordered = sorted({str(r) for r in race_ids.dropna().unique()})
    return str(hash(tuple(ordered)))


def align_oof_to_race_ids(frame: pd.DataFrame, race_ids: set[str]) -> pd.DataFrame:
    return frame.loc[frame["race_id"].astype(str).isin(race_ids)].copy()


def intersect_population(
    oofs: dict[str, pd.DataFrame],
    eval_set: EvaluationSetSpec,
) -> tuple[dict[str, pd.DataFrame], PopulationSummary]:
    """日付範囲内で全モデル共通 race_id に揃える."""
    masked_sets: dict[str, set[str]] = {}
    for key, oof in oofs.items():
        subset = oof.loc[_date_mask(oof, eval_set.start, eval_set.end)]
        masked_sets[key] = {str(r) for r in subset["race_id"].dropna().unique()}

    common = set.intersection(*masked_sets.values())
    if not common:
        msg = f"共通 race_id が空: eval_set={eval_set.key}"
        raise ValueError(msg)

    aligned: dict[str, pd.DataFrame] = {}
    horse_count = 0
    for key, oof in oofs.items():
        aligned[key] = align_oof_to_race_ids(oof.loc[_date_mask(oof, eval_set.start, eval_set.end)], common)
        horse_count = max(horse_count, len(aligned[key]))

    summary: PopulationSummary = {
        "race_count": len(common),
        "horse_count": int(sum(len(aligned[k]) for k in aligned) / len(aligned)),
        "start": eval_set.start,
        "end": eval_set.end,
        "race_id_hash": _race_id_fingerprint(pd.Series(list(common))),
    }
    # horse_count per model should be same if aligned - use first model
    ref = aligned[next(iter(aligned))]
    summary["horse_count"] = len(ref)
    return aligned, summary


def _band_calibration_table(
    frame: pd.DataFrame,
    *,
    band_col: str,
    score_col: str = "pred_proba",
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    work = frame.copy()
    y_all = pd.to_numeric(work["target_win"], errors="coerce").fillna(0).astype(int)
    p_all = pd.to_numeric(work[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    for band, grp in work.groupby(band_col, observed=True):
        y = pd.to_numeric(grp["target_win"], errors="coerce").fillna(0).astype(int)
        p = pd.to_numeric(grp[score_col], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
        if len(y) < 10 or y.nunique() < 2:
            continue
        ece = _compute_ece(y, p)
        brier = float(brier_score_loss(y, p))
        rows.append(
            {
                "band": str(band),
                "n": len(y),
                "ece": ece,
                "brier": brier,
                "mean_pred": float(p.mean()),
                "actual_rate": float(y.mean()),
                "gap_pt": round((float(y.mean()) - float(p.mean())) * 100.0, 2),
            }
        )
    rows.append(
        {
            "band": "_all",
            "n": len(y_all),
            "ece": _compute_ece(y_all, p_all),
            "brier": float(brier_score_loss(y_all, p_all)),
            "mean_pred": float(p_all.mean()),
            "actual_rate": float(y_all.mean()),
            "gap_pt": round((float(y_all.mean()) - float(p_all.mean())) * 100.0, 2),
        }
    )
    return rows


def _ensure_market_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """オッズ帯・人気帯指標用に t6 契約列を補完する."""
    work = frame.copy()
    if PRE_RACE_ODDS_T6_COLUMN not in work.columns and "odds" in work.columns:
        work[PRE_RACE_ODDS_T6_COLUMN] = pd.to_numeric(work["odds"], errors="coerce")
    if PRE_RACE_POPULARITY_T6_COLUMN not in work.columns and "popularity" in work.columns:
        work[PRE_RACE_POPULARITY_T6_COLUMN] = pd.to_numeric(work["popularity"], errors="coerce")
    return work


def compute_model_metrics_bundle(frame: pd.DataFrame) -> dict[str, object]:
    """単一 eval 集合上のモデル指標."""
    work = _ensure_market_columns(frame)
    if CALIBRATED_SCORE_COL in work.columns:
        work["pred_proba"] = (
            pd.to_numeric(work[CALIBRATED_SCORE_COL], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
        )
    y = pd.to_numeric(work["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(work["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)

    race_sums = work.groupby("race_id", observed=True)["pred_proba"].sum()
    sum_mean = float(race_sums.mean()) if len(race_sums) else None
    sum_std = float(race_sums.std()) if len(race_sums) > 1 else None
    sum_q = {
        "p25": float(race_sums.quantile(0.25)) if len(race_sums) else None,
        "p50": float(race_sums.quantile(0.50)) if len(race_sums) else None,
        "p75": float(race_sums.quantile(0.75)) if len(race_sums) else None,
    }

    quantile_bins = _quantile_bin_table(work, score_col="pred_proba")
    low_prob_gap_pt = _low_bin_mean_gap_pt(quantile_bins)

    work["popularity_band"] = _popularity_band_series(work)
    work["odds_band"] = _odds_band_series(work)

    top1_hits = 0
    top2_hits = 0
    top3_hits = 0
    n_races_scored = 0
    for _, race_df in work.groupby("race_id", observed=True):
        if len(race_df) < 2:
            continue
        n_races_scored += 1
        rates = _race_topk_rates(race_df)
        top1_hits += int(rates["top1"])
        top2_hits += int(rates["top2"])
        top3_hits += int(rates["top3"])

    return {
        "race_count": int(work["race_id"].nunique()),
        "horse_count": len(work),
        "auc": _safe_roc_auc(y, p),
        "log_loss": float(log_loss(y, p)) if y.nunique() >= 2 else None,
        "brier": float(brier_score_loss(y, p)),
        "ece": _compute_ece(y, p),
        "low_prob_bin_gap_pt": low_prob_gap_pt,
        "quantile_calibration_bins": quantile_bins,
        "top1_win_rate": float(top1_hits / n_races_scored) if n_races_scored > 0 else None,
        "top2_in_win_rate": float(top2_hits / n_races_scored) if n_races_scored > 0 else None,
        "top3_in_win_rate": float(top3_hits / n_races_scored) if n_races_scored > 0 else None,
        "pred_proba_mean": float(p.mean()),
        "pred_proba_variance": float(p.var()),
        "race_pred_proba_sum_mean": sum_mean,
        "race_pred_proba_sum_std": sum_std,
        "race_pred_proba_sum_quantiles": sum_q,
        "popularity_band_calibration": _band_calibration_table(work, band_col="popularity_band"),
        "odds_band_calibration": _band_calibration_table(work, band_col="odds_band"),
    }


def prepare_pro_quint_oof(frame: pd.DataFrame, *, window_key: str) -> pd.DataFrame:
    out = frame.copy()
    out["pred_proba"] = pd.to_numeric(out[CALIBRATED_SCORE_COL], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    if "pred_score" in out.columns:
        out["pred_score"] = pd.to_numeric(out["pred_score"], errors="coerce")
    out["window"] = window_key
    return out


def write_eval_set_oof_window(oof: pd.DataFrame, *, output_root: Path, eval_key: str) -> dict[str, Path]:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / f"oof_predictions_{eval_key}.csv"
    oof.to_csv(path, index=False)
    return {eval_key: path}


def run_preset_backtest(
    oof: pd.DataFrame,
    *,
    model_key: str,
    eval_key: str,
    output_path: Path,
) -> dict[str, object]:
    tmp_root = Path(f"artifacts/baseline_phase_t/u0_bt_{model_key}_{eval_key}")
    eval_paths = write_eval_set_oof_window(oof, output_root=tmp_root, eval_key=eval_key)
    supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/u0_{model_key}_{eval_key}"),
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
    return cast(dict[str, object], artifact)


def _extract_preset_roi(artifact: dict[str, object], preset_key: str) -> float | None:
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == preset_key:
            roi = block.get("roi")
            return float(roi) if isinstance(roi, (int, float)) else None
    return None


def _extract_conservative_diagnostics(artifact: dict[str, object]) -> dict[str, object]:
    lt = as_dict(artifact.get("longterm"))
    preset_block: dict[str, object] = {}
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == "conservative":
            preset_block = block
            break
    guide = as_dict(as_dict(artifact.get("preset_guide_analysis")).get("conservative"))
    extended = as_dict(as_dict(artifact.get("preset_extended")).get("conservative"))
    return {
        "roi": preset_block.get("roi"),
        "total_profit_jpy": preset_block.get("total_profit"),
        "total_stake_jpy": preset_block.get("total_stake"),
        "total_return_jpy": preset_block.get("total_return"),
        "purchase_rate": preset_block.get("purchase_rate"),
        "mean_tickets_per_bet_race": preset_block.get("mean_tickets_per_bet_race"),
        "monthly_positive_rate": preset_block.get("monthly_positive_rate"),
        "max_drawdown": preset_block.get("max_drawdown"),
        "max_losing_streak_races": preset_block.get("max_losing_streak_races"),
        "n_bet_races": preset_block.get("n_bet_races"),
        "by_bet_type": preset_block.get("by_bet_type"),
        "monthly": preset_block.get("monthly"),
        "ev_band_purchased": guide.get("ev_band_purchased"),
        "odds_band_purchased": guide.get("odds_band_purchased"),
        "ev_band_skipped_executable": guide.get("ev_band_skipped_executable"),
        "risk_advanced": extended.get("risk_advanced"),
        "rolling_roi": extended.get("rolling_roi"),
    }


def _train_model(spec: ModelSpec, cfg: ProfitabilityConfig) -> pd.DataFrame:
    if spec.train_kind == "skip":
        msg = f"train_kind=skip for {spec.key}"
        raise RuntimeError(msg)

    base_df = _build_base_dataframe_with_retry(cfg)
    scoped = _filter_period(
        build_features(
            base_df,
            layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
            layer1_pure=cfg.model.layer1_pure,
        ),
        cfg.period,
    )
    feature_cols = _resolve_feature_columns(cfg=cfg, sample_df=scoped)
    ban_path = Path(cfg.model.layer1_banned_features_json or "")
    assert_layer1_training_columns_pure(feature_cols, banned_path=ban_path)

    if spec.train_kind == "core_positive_residual":
        raw = run_walk_forward_positive_residual(
            scoped,
            cfg=cfg,
            threshold=UNDERPRICED_R_THRESHOLD,
            alpha=ALPHA_DEFAULT,
        )
    elif spec.train_kind == "show_top3_joint":
        raw = run_walk_forward_show_top3_joint_residual(
            scoped,
            cfg=cfg,
            threshold=UNDERPRICED_R_THRESHOLD,
            score_weights=(0.50, 0.25, 0.25),
        )
    else:
        msg = f"未知 train_kind: {spec.train_kind}"
        raise ValueError(msg)

    write_oof_windows(raw, output_root=spec.raw_oof_root)
    return raw


def ensure_calibrated_oof(spec: ModelSpec, *, retrain: bool) -> pd.DataFrame:
    cal_path = spec.calibrated_oof_root / "oof_predictions_full.csv"
    if cal_path.is_file() and not retrain:
        return pd.read_csv(cal_path)

    cfg = load_config(spec.extended_toml)
    if retrain or not (spec.raw_oof_root / "oof_predictions_full.csv").is_file():
        logger.info("u0_train_start", model=spec.key, candidate=spec.candidate_id)
        raw = _train_model(spec, cfg)
    else:
        raw = pd.read_csv(spec.raw_oof_root / "oof_predictions_full.csv")

    calibrated = apply_foldwise_oof_calibration(raw, method="platt")
    write_calibrated_oof(calibrated, output_root=spec.calibrated_oof_root)
    return calibrated


def evaluate_decision(
    *,
    full_metrics: dict[str, object],
    full_preset_roi: dict[str, object],
    full_conservative: dict[str, object],
) -> dict[str, object]:
    """次フェーズ方針を決める."""

    def _roi(key: str, preset: str) -> float | None:
        block = as_dict(full_preset_roi.get(key))
        roi = block.get(preset)
        return float(roi) if isinstance(roi, (int, float)) else None

    std_rois = {k: _roi(k, "standard") for k in full_metrics}
    cons_rois = {k: _roi(k, "conservative") for k in full_metrics}
    eces = {str(k): as_float(as_dict(full_metrics.get(str(k))).get("ece")) for k in full_metrics}

    best_std = max(
        (k for k in std_rois if std_rois[k] is not None),
        key=lambda k: std_rois[k] or 0.0,
        default=None,
    )
    best_cons = max(
        (k for k in cons_rois if cons_rois[k] is not None),
        key=lambda k: cons_rois[k] or 0.0,
        default=None,
    )

    v2c_std = std_rois.get("v2c_baseline")
    v2c_cons = cons_rois.get("v2c_baseline")
    v2e_std = std_rois.get("v2e_baseline")
    l1_cons = cons_rois.get("L1-1")

    narrative: list[str] = []
    next_phase = "conservative_preset_redesign"

    if best_std == "v2c_baseline" and best_cons == "v2c_baseline":
        recommendation = "maintain_v2c_primary"
        narrative.append("v2c を本線維持。次は保守プリセット診断・再設計に進む。")
    elif best_std == "v2e_baseline" and (v2c_std is None or (v2e_std or 0) > (v2c_std or 0)):
        recommendation = "v2e_standard_research_only"
        narrative.append("v2e baseline は標準型と相性がよい研究L1候補として記録。")
        if best_cons != "v2e_baseline":
            narrative.append("保守や他プリセットが弱いため本線にはしない。")
    elif best_cons == "L1-1" and l1_cons is not None:
        recommendation = "l1_1_conservative_reference"
        narrative.append("L1-1 の確率分布・校正・EV発火を保守プリセット再設計の参考にする。")
    else:
        recommendation = "conservative_preset_redesign"
        narrative.append("保守プリセット設計そのものの問題と判断。")
        narrative.append("Layer1 改善より L3-L4 保守プリセット再設計に進む。")

    all_cons_weak = all((c or 0) < 1.0 for c in cons_rois.values() if c is not None)
    if all_cons_weak:
        next_phase = "conservative_preset_redesign"
        narrative.append("全モデルで保守回収率が 100% 未満。")

    maintain_v2c = recommendation == "maintain_v2c_primary" or (
        v2c_std is not None and v2c_cons is not None and best_std == "v2c_baseline"
    )

    return {
        "recommendation": recommendation,
        "maintain_v2c_primary": maintain_v2c,
        "best_standard_model": best_std,
        "best_conservative_model": best_cons,
        "standard_roi_by_model": std_rois,
        "conservative_roi_by_model": cons_rois,
        "ece_by_model": eces,
        "all_conservative_below_100pct": all_cons_weak,
        "next_phase": next_phase,
        "narrative": narrative,
    }


def render_comparison_markdown(artifact: dict[str, object]) -> str:
    from vanguard.analysis.phase_t_u0_three_model_full_report import render_u0_full_comparison_markdown

    return render_u0_full_comparison_markdown(artifact)


def run_phase_t_u0_three_model_full_comparison(
    *,
    mode: U0Mode = "full",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    review_md_path: Path = DEFAULT_REVIEW_MD,
    retrain: bool = False,
) -> dict[str, object]:
    """三モデル同一母集団比較を実行する."""
    artifact: dict[str, object] = {
        "experiment_id": EXPERIMENT_ID,
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "period": {"start": FULL_START, "end": FULL_END},
        "models": [spec.key for spec in MODEL_SPECS],
        "model_specs": [
            {
                "key": s.key,
                "label": s.label,
                "candidate_id": s.candidate_id,
                "feature_set_id": s.feature_set_id,
                "calibration": s.calibration,
                "calibrated_oof_root": str(s.calibrated_oof_root),
            }
            for s in MODEL_SPECS
        ],
        "json_path": str(json_path),
        "forbidden": [
            "odds_trajectory_features",
            "v2e_popularity_band_calibration",
            "preset_threshold_change",
            "preset_recalibration",
        ],
    }

    if mode in ("train", "full"):
        for spec in MODEL_SPECS:
            if spec.train_kind != "skip":
                ensure_calibrated_oof(spec, retrain=retrain or mode == "train")
    elif mode == "evaluate":
        pass

    calibrated_oofs: dict[str, pd.DataFrame] = {}
    for spec in MODEL_SPECS:
        cal_path = spec.calibrated_oof_root / "oof_predictions_full.csv"
        if not cal_path.is_file():
            if mode == "preflight":
                continue
            msg = f"calibrated OOF 無し: {cal_path}"
            raise FileNotFoundError(msg)
        calibrated_oofs[spec.key] = pd.read_csv(cal_path)

    if mode == "preflight":
        artifact["status"] = "PREFLIGHT_OK"
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return artifact

    if mode == "report":
        if not json_path.is_file():
            msg = f"比較 JSON が無い: {json_path}"
            raise FileNotFoundError(msg)
        artifact = json.loads(json_path.read_text(encoding="utf-8"))
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_comparison_markdown(artifact), encoding="utf-8")
        from vanguard.analysis.phase_t_u0_three_model_pro_quint_review import save_u0_three_model_pro_quint_review

        save_u0_three_model_pro_quint_review(artifact, review_path=review_md_path)
        artifact["report_regenerated_at"] = datetime.now(UTC).isoformat()
        artifact["review_md_path"] = str(review_md_path)
        return artifact

    evaluation_sets: dict[str, PopulationSummary] = {}
    model_metrics: dict[str, dict[str, object]] = {}
    preset_metrics: dict[str, dict[str, dict[str, float | None]]] = {}
    conservative_diagnostics: dict[str, dict[str, object]] = {}
    bt_artifacts: dict[str, str] = {}

    for eval_set in EVAL_SETS:
        aligned, pop_summary = intersect_population(calibrated_oofs, eval_set)
        evaluation_sets[eval_set.key] = pop_summary

        eval_model_metrics: dict[str, object] = {}
        eval_preset: dict[str, dict[str, float | None]] = {}
        eval_cons: dict[str, object] = {}

        for spec in MODEL_SPECS:
            slice_df = aligned[spec.key]
            prepared = prepare_pro_quint_oof(slice_df, window_key=eval_set.key)
            eval_model_metrics[spec.key] = compute_model_metrics_bundle(prepared)

            bt_path = json_path.parent / f"u0_bt_{spec.key}_{eval_set.key}.json"
            bt_art = run_preset_backtest(
                prepared,
                model_key=spec.key,
                eval_key=eval_set.key,
                output_path=bt_path,
            )
            bt_artifacts[f"{spec.key}_{eval_set.key}"] = str(bt_path)

            roi_map: dict[str, float | None] = {}
            for pk in PRESET_KEYS:
                roi_map[pk] = _extract_preset_roi(bt_art, pk)
            eval_preset[spec.key] = roi_map
            eval_cons[spec.key] = _extract_conservative_diagnostics(bt_art)

        model_metrics[eval_set.key] = eval_model_metrics
        preset_metrics[eval_set.key] = eval_preset
        conservative_diagnostics[eval_set.key] = eval_cons

    # full 集合で race_count 一致確認
    full_race_counts = {
        spec.key: as_dict(as_dict(model_metrics.get(EVAL_SET_FULL.key)).get(spec.key)).get("race_count")
        for spec in MODEL_SPECS
    }
    unique_counts = set(full_race_counts.values())
    race_id_alignment_verified = len(unique_counts) == 1

    decision = evaluate_decision(
        full_metrics=as_dict(model_metrics.get(EVAL_SET_FULL.key)),
        full_preset_roi=as_dict(preset_metrics.get(EVAL_SET_FULL.key)),
        full_conservative=as_dict(conservative_diagnostics.get(EVAL_SET_FULL.key)),
    )

    artifact.update(
        {
            "status": "COMPLETE",
            "evaluation_sets": evaluation_sets,
            "model_metrics": model_metrics,
            "preset_metrics": preset_metrics,
            "conservative_diagnostics": conservative_diagnostics,
            "bt_artifact_paths": bt_artifacts,
            "race_id_alignment_verified": race_id_alignment_verified,
            "full_race_counts_by_model": full_race_counts,
            "overlap_legacy_eval_is_reference_only": True,
            "decision": decision,
        }
    )

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_comparison_markdown(artifact), encoding="utf-8")
    from vanguard.analysis.phase_t_u0_three_model_pro_quint_review import save_u0_three_model_pro_quint_review

    save_u0_three_model_pro_quint_review(artifact, review_path=review_md_path)
    artifact["review_md_path"] = str(review_md_path)
    logger.info(
        "u0_three_model_comparison_complete",
        race_counts=full_race_counts,
        recommendation=decision.get("recommendation"),
    )
    return artifact
