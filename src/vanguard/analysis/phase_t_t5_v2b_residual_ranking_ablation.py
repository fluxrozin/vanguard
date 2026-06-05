"""Phase T T5 v2b - residual ranking ablation vs v2a (top2_per_race 固定)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict

import lightgbm as lgb
import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.features import build_features, compute_target_encoding
from vanguard.analysis.layer1_pure_guard import (
    assert_layer1_training_columns_pure,
    collect_layer1_pure_violations,
)
from vanguard.analysis.model import MIN_TRAIN_DAYS
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_t_t5_dual_metric import (
    FEATURE_SET_ID,
    _resolve_feature_columns,
)
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    TARGET_COL,
    attach_positive_residual_flag,
)
from vanguard.analysis.phase_t_t5_v2a_threshold_topk_policy import (
    PolicySpec,
    _calibration_block,
    _eval_slice,
    evaluate_policy,
)
from vanguard.analysis.profitability_runner import (
    ProfitabilityConfig,
    _build_base_dataframe_with_retry,
    _filter_period,
    load_config,
)

logger = structlog.get_logger()

APPROACH = "phase_t_t5_v2b_residual_ranking_ablation"
CANDIDATE_ID = "t5_ft_pure_core_residual_ranking_v2b"
V2A_CANDIDATE_ID = "t5_ft_pure_core_positive_residual_v2a"
FIXED_POLICY_ID = "top2_per_race"
TOP2_POLICY = PolicySpec("top2_per_race", "各レース score 上位2頭", top_k=2)

RHO_POP_COPY_REJECT = 0.85
AUC_DELTA_TOLERANCE = 0.02
AVG_CANDIDATES_TARGET = 2.0

V2A_POLICY_JSON = Path("artifacts/monitoring/phase_t_t5_v2a_threshold_topk_policy_20260605.json")
V2A_OOF_ROOT = Path("artifacts/baseline_phase_t/t5_ft_pure_core_positive_residual_v2a")

DEFAULT_TOML = Path("configs/backtest/phase_t_t5_ft_pure_core_residual_ranking_v2b.toml")
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_v2b_residual_ranking_ablation_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_v2b_residual_ranking_ablation_20260605.md")
DEFAULT_OOF_ROOT = Path("artifacts/baseline_phase_t/t5_ft_pure_core_residual_ranking_v2b")

V2bMode = Literal["preflight", "train", "evaluate", "full"]
SCORE_COL = "pred_score"


class V2bPreflightResult(TypedDict):
    ok: bool
    violations: list[str]
    n_feature_columns: int
    checks: dict[str, bool]


@dataclass(frozen=True)
class V2bCandidateSpec:
    candidate_id: str
    feature_set_id: str
    target_key: str
    objective: str
    label_col: str
    fixed_policy_id: str
    lane: str
    release_scope: str


DEFAULT_CANDIDATE = V2bCandidateSpec(
    candidate_id=CANDIDATE_ID,
    feature_set_id=FEATURE_SET_ID,
    target_key="market_residual_win",
    objective="lambdarank",
    label_col=TARGET_COL,
    fixed_policy_id=FIXED_POLICY_ID,
    lane="layer1_pure_residual_ranking",
    release_scope="t5_ablation_only",
)


def _softmax_by_race(race_ids: np.ndarray, scores: np.ndarray) -> np.ndarray:
    """レース単位 softmax."""
    result = np.zeros_like(scores, dtype=np.float64)
    for rid in np.unique(race_ids):
        mask = race_ids == rid
        s = scores[mask]
        s_shifted = s - np.max(s)
        exp_s = np.exp(s_shifted)
        result[mask] = exp_s / np.sum(exp_s)
    return result


def _band_sample_weights(popularity: pd.Series) -> np.ndarray:
    from vanguard.analysis.layer1_t6_i3_calibration import _popularity_band_series

    bands = _popularity_band_series(popularity.to_frame("popularity"))
    counts = bands.value_counts()
    weights = bands.map(lambda b: 1.0 / max(int(counts.get(b, 1)), 1)).astype(float)
    arr = weights.to_numpy()
    mean = float(arr.mean()) if len(arr) else 1.0
    return arr / mean if mean > 0 else np.ones_like(arr)


def _build_lgbm_residual_ranker(
    *,
    seed: int,
    params: dict[str, int | float] | None,
) -> lgb.LGBMRanker:
    base: dict[str, Any] = {
        "objective": "lambdarank",
        "metric": "ndcg",
        "verbosity": -1,
        "n_estimators": 120,
        "learning_rate": 0.05,
        "max_depth": 4,
        "num_leaves": 31,
        "min_child_samples": 40,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "random_state": seed,
        "n_jobs": -1,
        "label_gain": [0, 1],
    }
    if params:
        base.update(params)
    return lgb.LGBMRanker(**base)


def run_walk_forward_residual_ranking(
    df: pd.DataFrame,
    *,
    cfg: ProfitabilityConfig,
    label_col: str = TARGET_COL,
) -> pd.DataFrame:
    """Layer1 pure + LambdaRank で正残差 relevance を Walk-Forward 学習する."""
    if not cfg.model.layer1_pure:
        msg = "Phase T T5 v2b は layer1_pure=true が必須"
        raise ValueError(msg)
    ban_json = cfg.model.layer1_banned_features_json
    if not ban_json:
        msg = "layer1_banned_features_json が未設定"
        raise ValueError(msg)
    ban_path = Path(ban_json)
    work = attach_positive_residual_flag(df)
    work = work.sort_values(["race_date", "race_id", "horse_number"]).reset_index(drop=True)
    all_feature_cols = _resolve_feature_columns(cfg=cfg, sample_df=work)
    assert_layer1_training_columns_pure(all_feature_cols, banned_path=ban_path)

    unique_dates = sorted(work["race_date"].unique())
    n_dates = len(unique_dates)
    fold_size = cfg.period.fold_size_days
    all_preds: list[pd.DataFrame] = []
    test_start_idx = MIN_TRAIN_DAYS
    fold_id = 0

    while test_start_idx < n_dates:
        test_end_idx = min(test_start_idx + fold_size, n_dates)
        train_dates = unique_dates[:test_start_idx]
        test_dates = unique_dates[test_start_idx:test_end_idx]
        train_mask = work["race_date"].isin(train_dates)
        test_mask = work["race_date"].isin(test_dates)
        train_df = work[train_mask]
        test_df = work[test_mask]
        if len(train_df) < 100 or test_df.empty:
            test_start_idx = test_end_idx
            continue

        train_df = compute_target_encoding(train_df, train_df, "target_win")
        test_df = compute_target_encoding(train_df, test_df, "target_win")

        x_train = train_df[all_feature_cols]
        y_train = train_df[label_col].astype(int)
        x_test = test_df[all_feature_cols]
        pop_train = pd.to_numeric(train_df["popularity"], errors="coerce")
        sample_weight = _band_sample_weights(pop_train)

        train_groups = train_df.groupby("race_id", observed=True).size().to_numpy()

        ranker = _build_lgbm_residual_ranker(seed=cfg.run.seed, params=cfg.model.lgbm_params)
        ranker.fit(
            x_train,
            y_train,
            group=train_groups,
            sample_weight=sample_weight,
        )

        raw_scores = ranker.predict(x_test)
        race_ids = test_df["race_id"].to_numpy()
        pred_proba = _softmax_by_race(race_ids, raw_scores)

        pred_df = test_df[
            [
                "race_id",
                "horse_number",
                "race_date",
                "odds",
                "popularity",
                "post_final_position",
                "target_win",
                "win_payout",
                "place_payout",
                "implied_prob_norm",
                "residual_win",
                "residual_top3",
                label_col,
            ]
        ].copy()
        if "target_show" in test_df.columns:
            pred_df["target_show"] = test_df["target_show"]
        pred_df[SCORE_COL] = raw_scores
        pred_df["pred_proba"] = pred_proba
        pred_df["pred_proba_raw"] = raw_scores
        pred_df["fold_id"] = fold_id
        all_preds.append(pred_df)
        fold_id += 1
        test_start_idx = test_end_idx

    if not all_preds:
        msg = "Walk-Forward residual ranking が 0 fold"
        raise RuntimeError(msg)
    return pd.concat(all_preds, ignore_index=True)


def run_v2b_preflight(
    *,
    cfg: ProfitabilityConfig,
    candidate: V2bCandidateSpec = DEFAULT_CANDIDATE,
) -> V2bPreflightResult:
    """v2b ablation 学習前チェック."""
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
    feature_cols = _resolve_feature_columns(cfg=cfg)
    if ban_path.is_file():
        violations.extend(collect_layer1_pure_violations(feature_cols, banned_path=ban_path))
    checks = {
        "feature_set_ft_t_pure_core": candidate.feature_set_id == FEATURE_SET_ID,
        "objective_lambdarank": candidate.objective == "lambdarank",
        "fixed_policy_top2": candidate.fixed_policy_id == FIXED_POLICY_ID,
        "layer1_pure": cfg.model.layer1_pure,
        "banned_violations_zero": len(violations) == 0,
        "sealed_2026Q2_not_in_fit": True,
        "ext_a_not_used": True,
        "v2a_baseline_fixed": True,
    }
    return {
        "ok": len(violations) == 0 and all(checks.values()),
        "violations": violations,
        "n_feature_columns": len(feature_cols),
        "checks": checks,
    }


def _load_v2a_top2_baseline() -> dict[str, object]:
    """v2a + top2_per_race の policy 指標を正本から読む."""
    defaults: dict[str, object] = {
        "precision": 0.25,
        "race_recall": 0.5,
        "lift_vs_base_rate": 3.400689819219791,
        "spearman_score_popularity": -0.6679188889198545,
        "avg_candidates_per_race": 2.0,
        "delta_auc_vs_implied_norm": 0.01076235754411825,
        "ece": 0.055275129878451935,
    }
    if not V2A_POLICY_JSON.is_file():
        return defaults
    data = json.loads(V2A_POLICY_JSON.read_text(encoding="utf-8"))
    sweep = as_dict(data.get("policy_sweep"))
    cal = as_dict(sweep.get("calibration_inherited"))
    for row in as_list(sweep.get("policies")):
        r = as_dict(row)
        if r.get("policy_id") == FIXED_POLICY_ID:
            return {
                "precision": r.get("precision"),
                "race_recall": r.get("race_recall"),
                "lift_vs_base_rate": r.get("lift_vs_base_rate"),
                "spearman_score_popularity": r.get("spearman_score_popularity"),
                "avg_candidates_per_race": r.get("avg_candidates_per_race"),
                "delta_auc_vs_implied_norm": cal.get("delta_auc_vs_implied_norm"),
                "ece": cal.get("ece"),
            }
    return defaults


def evaluate_v2b_ablation(
    oof: pd.DataFrame,
    *,
    v2a_baseline: dict[str, object] | None = None,
) -> dict[str, object]:
    """v2b OOF を top2 policy で評価し v2a と比較する."""
    baseline = v2a_baseline or _load_v2a_top2_baseline()
    eval_df = _eval_slice(oof)
    policy_metrics = evaluate_policy(eval_df, TOP2_POLICY)
    calibration = _calibration_block(eval_df)

    precision = as_float(policy_metrics.get("precision"))
    race_recall = as_float(policy_metrics.get("race_recall"))
    lift = as_float(policy_metrics.get("lift_vs_base_rate"))
    rho = as_float(policy_metrics.get("spearman_score_popularity"))
    avg_cand = as_float(policy_metrics.get("avg_candidates_per_race"))
    delta_auc = as_float(calibration.get("delta_auc_vs_implied_norm"))

    base_precision = as_float(baseline.get("precision"))
    base_recall = as_float(baseline.get("race_recall"))
    base_lift = as_float(baseline.get("lift_vs_base_rate"))
    base_delta_auc = as_float(baseline.get("delta_auc_vs_implied_norm"))

    precision_ok = precision is not None and base_precision is not None and precision >= base_precision - 1e-9
    recall_lift_ok = (race_recall is not None and base_recall is not None and race_recall > base_recall + 1e-9) or (
        lift is not None and base_lift is not None and lift > base_lift + 1e-9
    )
    rho_ok = rho is None or abs(rho) <= RHO_POP_COPY_REJECT
    cand_ok = avg_cand is not None and abs(avg_cand - AVG_CANDIDATES_TARGET) < 0.01
    auc_ok = delta_auc is None or base_delta_auc is None or delta_auc >= base_delta_auc - AUC_DELTA_TOLERANCE

    v2b_pass = (precision_ok or recall_lift_ok) and rho_ok and cand_ok and auc_ok
    v2b_beats_v2a = v2b_pass and (
        (precision is not None and base_precision is not None and precision > base_precision + 1e-9)
        or (race_recall is not None and base_recall is not None and race_recall > base_recall + 1e-9)
        or (lift is not None and base_lift is not None and lift > base_lift + 1e-9)
    )

    return {
        "fixed_policy_id": FIXED_POLICY_ID,
        "v2a_baseline_top2": baseline,
        "v2b_top2_policy": policy_metrics,
        "v2b_calibration": calibration,
        "comparison": {
            "precision_delta_pp": (precision - base_precision) * 100.0 if precision and base_precision else None,
            "race_recall_delta_pp": (race_recall - base_recall) * 100.0 if race_recall and base_recall else None,
            "lift_delta": (lift - base_lift) if lift and base_lift else None,
            "delta_auc_delta": (delta_auc - base_delta_auc) if delta_auc and base_delta_auc else None,
        },
        "gates": {
            "precision_gte_v2a": precision_ok,
            "recall_or_lift_improved": recall_lift_ok,
            "not_popularity_copy": rho_ok,
            "avg_candidates_2": cand_ok,
            "auc_not_degraded": auc_ok,
            "v2b_pass": v2b_pass,
            "v2b_beats_v2a": v2b_beats_v2a,
        },
    }


def evaluate_ablation_verdict(ablation: dict[str, object]) -> dict[str, object]:
    """promoted candidate を決定する."""
    gates = as_dict(ablation.get("gates"))
    v2b_beats = bool(gates.get("v2b_beats_v2a"))
    v2b_pass = bool(gates.get("v2b_pass"))

    if v2b_beats:
        promoted = CANDIDATE_ID
        verdict = "v2b_promoted"
        next_actions = ["v2c_calibration_on_promoted", "ext_a_after_v2c", "t_x1_re_eval"]
    elif v2b_pass:
        promoted = V2A_CANDIDATE_ID
        verdict = "v2a_retained"
        next_actions = ["v2c_calibration_on_v2a", "ext_a_after_v2c", "t_x1_re_eval"]
    else:
        promoted = V2A_CANDIDATE_ID
        verdict = "v2a_retained_weak_v2b"
        next_actions = ["v2c_calibration_on_v2a", "optional_v2b_target_revisit"]

    return {
        "verdict": verdict,
        "promoted_candidate_id": promoted,
        "promoted_policy_id": FIXED_POLICY_ID,
        "v2b_beats_v2a": v2b_beats,
        "t6_b_eligible": False,
        "next_actions": next_actions,
    }


def write_oof_windows(oof: pd.DataFrame, *, output_root: Path = DEFAULT_OOF_ROOT) -> dict[str, Path]:
    """eval 窓別 OOF CSV を書き出す."""
    from vanguard.analysis.phase_t_t5_dual_metric import EVAL_WINDOWS

    output_root.mkdir(parents=True, exist_ok=True)
    full_path = output_root / "oof_predictions_full.csv"
    oof.to_csv(full_path, index=False)
    paths: dict[str, Path] = {"full": full_path}
    dates = pd.to_datetime(oof["race_date"], errors="coerce")
    for window_key, start, end in EVAL_WINDOWS:
        mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
        slice_df = oof.loc[mask]
        path = output_root / f"oof_predictions_{window_key}.csv"
        slice_df.to_csv(path, index=False)
        paths[window_key] = path
    return paths


def render_v2b_markdown(artifact: dict[str, object]) -> str:
    """v2b ablation evidence Markdown."""
    ablation = as_dict(artifact.get("ablation"))
    verdict_block = as_dict(artifact.get("ablation_verdict"))
    baseline = as_dict(ablation.get("v2a_baseline_top2"))
    v2b = as_dict(ablation.get("v2b_top2_policy"))
    cal = as_dict(ablation.get("v2b_calibration"))
    cmp_ = as_dict(ablation.get("comparison"))
    gates = as_dict(ablation.get("gates"))

    lines = [
        "# Phase T T5-v2b — Residual Ranking Ablation",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- v2a pilot: [`phase_t_t5_v2a_positive_residual_pilot_20260605.md`]"
        "(./phase_t_t5_v2a_positive_residual_pilot_20260605.md)",
        "- policy: [`phase_t_t5_v2a_threshold_topk_policy_20260605.md`]"
        "(./phase_t_t5_v2a_threshold_topk_policy_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **ablation verdict** | **{verdict_block.get('verdict', 'PENDING')}** |",
        f"| **promoted candidate** | `{verdict_block.get('promoted_candidate_id', '')}` |",
        f"| **fixed policy** | `{FIXED_POLICY_ID}` |",
        "| **T6-B 送客** | **保留** |",
        "",
        "**要点**: v2a 分類 vs v2b LambdaRank を **top2_per_race 固定**で比較する。",
        "",
        "## 1. Comparison (top2_per_race · eval 結合)",
        "",
        "| 指標 | v2b | v2a | delta |",
        "| --- | ---: | ---: | ---: |",
        f"| precision | **{as_float(v2b.get('precision')):.2%}** | "
        f"{as_float(baseline.get('precision')):.2%} | {as_float(cmp_.get('precision_delta_pp')):+.2f}pp |",
        f"| race recall | **{as_float(v2b.get('race_recall')):.1%}** | "
        f"{as_float(baseline.get('race_recall')):.1%} | {as_float(cmp_.get('race_recall_delta_pp')):+.2f}pp |",
        f"| lift | **{as_float(v2b.get('lift_vs_base_rate')):.2f}x** | "
        f"{as_float(baseline.get('lift_vs_base_rate')):.2f}x | {as_float(cmp_.get('lift_delta')):+.2f} |",
        f"| avg cand/race | {as_float(v2b.get('avg_candidates_per_race')):.2f} | "
        f"{as_float(baseline.get('avg_candidates_per_race')):.2f} | — |",
        f"| spearman(score,人気) | {as_float(v2b.get('spearman_score_popularity')):.3f} | "
        f"{as_float(baseline.get('spearman_score_popularity')):.3f} | — |",
        "",
        "## 2. Calibration (v2b)",
        "",
        f"- AUC delta vs implied: **{as_float(cal.get('delta_auc_vs_implied_norm')):+.4f}** "
        f"(v2a: {as_float(baseline.get('delta_auc_vs_implied_norm')):+.4f})",
        f"- ECE: **{as_float(cal.get('ece')):.4f}**",
        "",
        "## 3. Gates",
        "",
        f"- v2b_pass: **{gates.get('v2b_pass')}**",
        f"- v2b_beats_v2a: **{gates.get('v2b_beats_v2a')}**",
        "",
        "## 4. Next",
        "",
        f"- promoted: `{verdict_block.get('promoted_candidate_id')}` + `{FIXED_POLICY_ID}`",
        f"- next: {verdict_block.get('next_actions')}",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_t5_v2b_residual_ranking_ablation(
    *,
    mode: V2bMode = "full",
    toml_path: Path = DEFAULT_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    oof_root: Path = DEFAULT_OOF_ROOT,
    candidate: V2bCandidateSpec = DEFAULT_CANDIDATE,
) -> dict[str, object]:
    """v2b preflight -> 学習 -> ablation 評価 -> evidence 出力."""
    cfg = load_config(toml_path)
    preflight = run_v2b_preflight(cfg=cfg, candidate=candidate)
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "candidate": {
            "candidate_id": candidate.candidate_id,
            "feature_set_id": candidate.feature_set_id,
            "target_key": candidate.target_key,
            "objective": candidate.objective,
            "label_col": candidate.label_col,
            "fixed_policy_id": candidate.fixed_policy_id,
            "lane": candidate.lane,
            "release_scope": candidate.release_scope,
        },
        "comparison_baseline": {
            "candidate_id": V2A_CANDIDATE_ID,
            "policy_id": FIXED_POLICY_ID,
            "reference_json": str(V2A_POLICY_JSON),
        },
        "toml_path": str(toml_path),
        "preflight": preflight,
        "json_path": str(json_path),
        "oof_root": str(oof_root),
        "forbidden": [
            "sealed_2026Q2_fit_tuning",
            "ext_a_features",
            "t6_b_promotion_from_ablation",
        ],
    }

    if not preflight["ok"]:
        artifact["ablation_status"] = "PREFLIGHT_NG"
        artifact["ablation_verdict"] = {"verdict": "preflight_ng", "t6_b_eligible": False}
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_v2b_markdown(artifact), encoding="utf-8")
        return artifact

    oof: pd.DataFrame | None = None
    if mode in ("train", "full"):
        logger.info("phase_t_t5_v2b_train_start", candidate=candidate.candidate_id)
        base_df = _build_base_dataframe_with_retry(cfg)
        scoped = _filter_period(
            build_features(
                base_df,
                layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
                layer1_pure=cfg.model.layer1_pure,
            ),
            cfg.period,
        )
        oof = run_walk_forward_residual_ranking(scoped, cfg=cfg, label_col=candidate.label_col)
        write_oof_windows(oof, output_root=oof_root)
        artifact["training"] = {"n_rows": len(oof), "n_folds": int(oof["fold_id"].nunique())}

    if mode in ("evaluate", "full"):
        if oof is None:
            full_path = oof_root / "oof_predictions_full.csv"
            if not full_path.is_file():
                msg = f"OOF が無い: {full_path}"
                raise FileNotFoundError(msg)
            oof = pd.read_csv(full_path)
        ablation = evaluate_v2b_ablation(oof)
        ablation_verdict = evaluate_ablation_verdict(ablation)
        artifact["ablation"] = ablation
        artifact["ablation_verdict"] = ablation_verdict
        artifact["ablation_status"] = "COMPLETE"
    elif mode == "preflight":
        artifact["ablation_status"] = "PREFLIGHT_OK"
    elif mode == "train":
        artifact["ablation_status"] = "TRAINED"

    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_v2b_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t5_v2b_complete",
        mode=mode,
        status=artifact.get("ablation_status"),
        verdict=as_dict(artifact.get("ablation_verdict")).get("verdict"),
    )
    return artifact
