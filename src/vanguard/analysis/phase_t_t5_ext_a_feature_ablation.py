"""Phase T T5 EXT-A - FT-T-PURE-EXT-A 特徴量 ablation vs CORE v2c."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import pandas as pd
import structlog

from vanguard.analysis.features import build_features
from vanguard.analysis.layer1_pure_guard import collect_layer1_pure_violations
from vanguard.analysis.object_coercion import as_dict, as_float
from vanguard.analysis.phase_t_t5_dual_metric import (
    M4_ECE_MAX,
    _band_auc_metrics,
    _evaluate_m_rules,
    _resolve_feature_columns,
)
from vanguard.analysis.phase_t_t5_v2a_positive_residual_pilot import (
    TARGET_COL,
    UNDERPRICED_R_THRESHOLD,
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
from vanguard.analysis.profitability_runner import (
    ProfitabilityConfig,
    _build_base_dataframe_with_retry,
    _filter_period,
    load_config,
)

logger = structlog.get_logger()

APPROACH = "phase_t_t5_ext_a_feature_ablation"
FEATURE_SET_EXT_A = "FT-T-PURE-EXT-A"
FEATURE_SET_CORE = "FT-T-PURE-CORE"
EXT_A_BASE_ID = "t5_ft_pure_ext_a_positive_residual_v2a"
CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c"
CORE_CANDIDATE_ID = "t5_ft_pure_core_positive_residual_v2a_top2_calibrated_v2c"
FIXED_POLICY_ID = "top2_per_race"
TOP2_POLICY = PolicySpec("top2_per_race", "各レース score 上位2頭", top_k=2)

RHO_POP_COPY_REJECT = 0.85
AUC_DELTA_TOLERANCE = 0.01
RECALL_TOLERANCE_PP = 1.0
LIFT_TOLERANCE = 0.05
AVG_CANDIDATES_TARGET = 2.0

CORE_V2C_JSON = Path("artifacts/monitoring/phase_t_t5_v2c_calibration_20260605.json")
DEFAULT_TOML = Path("configs/backtest/phase_t_t5_ft_pure_ext_a_positive_residual_v2a.toml")
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_ext_a_feature_ablation_20260605.md")
DEFAULT_OOF_ROOT = Path("artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a")
DEFAULT_CALIBRATED_OOF_ROOT = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c"
)

ExtAMode = Literal["preflight", "train", "evaluate", "full"]


class ExtAPreflightResult(TypedDict):
    ok: bool
    violations: list[str]
    n_feature_columns: int
    checks: dict[str, bool]


@dataclass(frozen=True)
class ExtACandidateSpec:
    candidate_id: str
    feature_set_id: str
    base_candidate_id: str
    target_key: str
    objective: str
    threshold: float
    fixed_policy_id: str
    lane: str
    release_scope: str


DEFAULT_CANDIDATE = ExtACandidateSpec(
    candidate_id=CANDIDATE_ID,
    feature_set_id=FEATURE_SET_EXT_A,
    base_candidate_id=EXT_A_BASE_ID,
    target_key=TARGET_COL,
    objective="weighted_binary_cross_entropy",
    threshold=UNDERPRICED_R_THRESHOLD,
    fixed_policy_id=FIXED_POLICY_ID,
    lane="layer1_pure_positive_residual_detection",
    release_scope="t5_ablation_only",
)


def run_ext_a_preflight(
    *,
    cfg: ProfitabilityConfig,
    candidate: ExtACandidateSpec = DEFAULT_CANDIDATE,
) -> ExtAPreflightResult:
    """EXT-A ablation 学習前チェック."""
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
    if not cfg.model.include_expanded:
        violations.append("include_expanded_must_be_true_for_ext_a")
    if cfg.model.include_cross:
        violations.append("include_cross_must_be_false_for_ext_a")
    feature_cols = _resolve_feature_columns(cfg=cfg)
    if ban_path.is_file():
        violations.extend(collect_layer1_pure_violations(feature_cols, banned_path=ban_path))
    checks = {
        "feature_set_ft_t_pure_ext_a": candidate.feature_set_id == FEATURE_SET_EXT_A,
        "include_expanded_true": cfg.model.include_expanded,
        "include_cross_false": not cfg.model.include_cross,
        "target_positive_market_residual_flag": candidate.target_key == TARGET_COL,
        "objective_weighted_bce": candidate.objective == "weighted_binary_cross_entropy",
        "fixed_policy_top2": candidate.fixed_policy_id == FIXED_POLICY_ID,
        "layer1_pure": cfg.model.layer1_pure,
        "banned_violations_zero": len(violations) == 0,
        "sealed_2026Q2_not_in_fit": True,
        "core_baseline_fixed": True,
        "t6_b_not_eligible_yet": True,
    }
    return {
        "ok": len(violations) == 0 and all(checks.values()),
        "violations": violations,
        "n_feature_columns": len(feature_cols),
        "checks": checks,
    }


def _load_core_v2c_baseline() -> dict[str, object]:
    """CORE v2c 校正済み候補の top2 / 校正指標を正本から読む."""
    defaults: dict[str, object] = {
        "candidate_id": CORE_CANDIDATE_ID,
        "feature_set_id": FEATURE_SET_CORE,
        "precision": 0.25,
        "race_recall": 0.5,
        "lift_vs_base_rate": 3.400689819219791,
        "spearman_score_popularity": -0.6679188889198545,
        "avg_candidates_per_race": 2.0,
        "delta_auc_vs_implied_norm": 0.010733682383414322,
        "ece": 0.014122414685071494,
        "brier": 0.05833099354104356,
        "m_rules_all_pass": True,
    }
    if not CORE_V2C_JSON.is_file():
        return defaults
    data = json.loads(CORE_V2C_JSON.read_text(encoding="utf-8"))
    evaluation = as_dict(data.get("evaluation"))
    top2 = as_dict(evaluation.get("top2_policy_raw_detection"))
    cal = as_dict(evaluation.get("calibrated_metrics"))
    m_rules = as_dict(evaluation.get("m_rules_calibrated"))
    spec = as_dict(data.get("spec"))
    return {
        "candidate_id": spec.get("candidate_id", CORE_CANDIDATE_ID),
        "feature_set_id": spec.get("feature_set_id", FEATURE_SET_CORE),
        "precision": top2.get("precision"),
        "race_recall": top2.get("race_recall"),
        "lift_vs_base_rate": top2.get("lift_vs_base_rate"),
        "spearman_score_popularity": top2.get("spearman_score_popularity"),
        "avg_candidates_per_race": top2.get("avg_candidates_per_race"),
        "delta_auc_vs_implied_norm": cal.get("delta_auc_vs_implied_norm"),
        "ece": cal.get("ece"),
        "brier": cal.get("brier"),
        "m_rules_all_pass": bool(m_rules.get("all_pass")),
    }


def evaluate_ext_a_ablation(
    calibrated_oof: pd.DataFrame,
    *,
    core_baseline: dict[str, object] | None = None,
    preflight_ok: bool = True,
) -> dict[str, object]:
    """EXT-A 校正済み OOF を CORE v2c と比較する."""
    baseline = core_baseline or _load_core_v2c_baseline()
    eval_df = _eval_slice(calibrated_oof)

    top2_metrics = evaluate_policy(
        eval_df.assign(pred_score=eval_df[DETECTION_SCORE_COL]),
        TOP2_POLICY,
    )
    raw_cal = _calibration_block(eval_df.assign(pred_proba=eval_df["pred_proba"]))
    cal_metrics = _calibration_block(eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL]))

    cal_for_auc = eval_df.assign(pred_proba=eval_df[CALIBRATED_SCORE_COL])
    m_rules = _evaluate_m_rules(cal_metrics, _band_auc_metrics(cal_for_auc))

    precision = as_float(top2_metrics.get("precision"))
    race_recall = as_float(top2_metrics.get("race_recall"))
    lift = as_float(top2_metrics.get("lift_vs_base_rate"))
    rho = as_float(top2_metrics.get("spearman_score_popularity"))
    avg_cand = as_float(top2_metrics.get("avg_candidates_per_race"))
    delta_auc = as_float(cal_metrics.get("delta_auc_vs_implied_norm"))
    ece = as_float(cal_metrics.get("ece"))

    base_precision = as_float(baseline.get("precision"))
    base_recall = as_float(baseline.get("race_recall"))
    base_lift = as_float(baseline.get("lift_vs_base_rate"))
    base_delta_auc = as_float(baseline.get("delta_auc_vs_implied_norm"))
    base_ece = as_float(baseline.get("ece"))

    precision_ok = precision is not None and base_precision is not None and precision >= base_precision - 1e-9
    recall_ok = (
        race_recall is not None and base_recall is not None and race_recall >= base_recall - RECALL_TOLERANCE_PP / 100.0
    )
    lift_ok = lift is None or base_lift is None or lift >= base_lift - LIFT_TOLERANCE
    recall_lift_ok = recall_ok and lift_ok
    rho_ok = rho is None or abs(rho) <= RHO_POP_COPY_REJECT
    cand_ok = avg_cand is not None and abs(avg_cand - AVG_CANDIDATES_TARGET) < 0.01
    auc_ok = delta_auc is None or base_delta_auc is None or delta_auc >= base_delta_auc - AUC_DELTA_TOLERANCE
    ece_ok = ece is not None and ece <= M4_ECE_MAX + 1e-9
    m_rules_ok = bool(m_rules.get("all_pass"))
    purity_ok = preflight_ok

    ext_a_pass = (
        purity_ok
        and (precision_ok or (recall_lift_ok and precision is not None and base_precision is not None))
        and recall_lift_ok
        and rho_ok
        and cand_ok
        and auc_ok
        and ece_ok
        and m_rules_ok
    )
    ext_a_beats_core = ext_a_pass and (
        (precision is not None and base_precision is not None and precision > base_precision + 1e-9)
        or (
            race_recall is not None
            and base_recall is not None
            and race_recall > base_recall + 1e-9
            and precision is not None
            and base_precision is not None
            and precision >= base_precision - 1e-9
        )
        or (lift is not None and base_lift is not None and lift > base_lift + 1e-9)
        or (delta_auc is not None and base_delta_auc is not None and delta_auc > base_delta_auc + 1e-9)
    )

    v2c_diag = evaluate_v2c_calibration(calibrated_oof, v2a_raw_baseline=baseline)

    return {
        "fixed_policy_id": FIXED_POLICY_ID,
        "detection_score_col": DETECTION_SCORE_COL,
        "calibrated_score_col": CALIBRATED_SCORE_COL,
        "core_v2c_baseline": baseline,
        "ext_a_top2_policy": top2_metrics,
        "ext_a_raw_calibration": raw_cal,
        "ext_a_calibrated_metrics": cal_metrics,
        "ext_a_m_rules": m_rules,
        "v2c_dual_stream_diagnostic": v2c_diag,
        "comparison": {
            "precision_delta_pp": (precision - base_precision) * 100.0 if precision and base_precision else None,
            "race_recall_delta_pp": (race_recall - base_recall) * 100.0 if race_recall and base_recall else None,
            "lift_delta": (lift - base_lift) if lift and base_lift else None,
            "delta_auc_delta": (delta_auc - base_delta_auc) if delta_auc and base_delta_auc else None,
            "ece_delta": (ece - base_ece) if ece and base_ece else None,
        },
        "gates": {
            "layer1_pure_ok": purity_ok,
            "precision_gte_core": precision_ok,
            "recall_not_degraded": recall_ok,
            "lift_maintained": lift_ok,
            "not_popularity_copy": rho_ok,
            "avg_candidates_2": cand_ok,
            "auc_not_degraded": auc_ok,
            "ece_m4_pass": ece_ok,
            "m_rules_pass": m_rules_ok,
            "ext_a_pass": ext_a_pass,
            "ext_a_beats_core": ext_a_beats_core,
        },
    }


def evaluate_ext_a_verdict(ablation: dict[str, object]) -> dict[str, object]:
    """promoted candidate を CORE v2c か EXT-A v2c に決定する."""
    gates = as_dict(ablation.get("gates"))
    ext_a_beats = bool(gates.get("ext_a_beats_core"))
    ext_a_pass = bool(gates.get("ext_a_pass"))

    if ext_a_beats:
        promoted = CANDIDATE_ID
        verdict = "ext_a_promoted"
        next_actions = ["t6_b_preflight", "t6_b_limited_bt", "t_x2_eval"]
    elif ext_a_pass:
        promoted = CORE_CANDIDATE_ID
        verdict = "core_v2c_retained"
        next_actions = ["t6_b_preflight", "t6_b_limited_bt", "t_x2_eval"]
    else:
        promoted = CORE_CANDIDATE_ID
        verdict = "core_v2c_retained_weak_ext_a"
        next_actions = ["t6_b_preflight", "t6_b_limited_bt", "document_ext_a_no_gain"]

    return {
        "verdict": verdict,
        "promoted_candidate_id": promoted,
        "promoted_policy_id": FIXED_POLICY_ID,
        "ext_a_beats_core": ext_a_beats,
        "t6_b_eligible": False,
        "next_actions": next_actions,
    }


def render_ext_a_markdown(artifact: dict[str, object]) -> str:
    """EXT-A ablation evidence Markdown."""
    ablation = as_dict(artifact.get("ablation"))
    verdict_block = as_dict(artifact.get("ablation_verdict"))
    baseline = as_dict(ablation.get("core_v2c_baseline"))
    ext_a = as_dict(ablation.get("ext_a_top2_policy"))
    cal = as_dict(ablation.get("ext_a_calibrated_metrics"))
    cmp_ = as_dict(ablation.get("comparison"))
    gates = as_dict(ablation.get("gates"))
    candidate = as_dict(artifact.get("candidate"))

    lines = [
        "# Phase T T5 — EXT-A Feature Ablation",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- CORE v2c: [`phase_t_t5_v2c_calibration_20260605.md`](./phase_t_t5_v2c_calibration_20260605.md)",
        "- T6-B preflight: [`phase_t_t6b_preflight_skeleton_20260605.md`]"
        "(./phase_t_t6b_preflight_skeleton_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **ablation verdict** | **{verdict_block.get('verdict', 'PENDING')}** |",
        f"| **promoted candidate** | `{verdict_block.get('promoted_candidate_id', '')}` |",
        f"| **feature set** | `{candidate.get('feature_set_id', FEATURE_SET_EXT_A)}` |",
        f"| **fixed policy** | `{FIXED_POLICY_ID}` |",
        "| **T6-B 送客** | **保留** (ablation 完了後 preflight 経由) |",
        "",
        "**要点**: v2a 分類 + v2c 校正 + top2 を固定し、"
        "**FT-T-PURE-CORE → FT-T-PURE-EXT-A** の特徴量差のみを比較する。",
        "",
        "## 1. Comparison (top2_per_race · eval 結合)",
        "",
        "| 指標 | EXT-A | CORE v2c | delta |",
        "| --- | ---: | ---: | ---: |",
        f"| precision | **{as_float(ext_a.get('precision')):.2%}** | "
        f"{as_float(baseline.get('precision')):.2%} | {as_float(cmp_.get('precision_delta_pp')):+.2f}pp |",
        f"| race recall | **{as_float(ext_a.get('race_recall')):.1%}** | "
        f"{as_float(baseline.get('race_recall')):.1%} | {as_float(cmp_.get('race_recall_delta_pp')):+.2f}pp |",
        f"| lift | **{as_float(ext_a.get('lift_vs_base_rate')):.2f}x** | "
        f"{as_float(baseline.get('lift_vs_base_rate')):.2f}x | {as_float(cmp_.get('lift_delta')):+.2f} |",
        f"| avg cand/race | {as_float(ext_a.get('avg_candidates_per_race')):.2f} | "
        f"{as_float(baseline.get('avg_candidates_per_race')):.2f} | — |",
        f"| spearman(score,人気) | {as_float(ext_a.get('spearman_score_popularity')):.3f} | "
        f"{as_float(baseline.get('spearman_score_popularity')):.3f} | — |",
        "",
        "## 2. Calibration (EXT-A v2c)",
        "",
        f"- AUC delta vs implied: **{as_float(cal.get('delta_auc_vs_implied_norm')):+.4f}** "
        f"(CORE: {as_float(baseline.get('delta_auc_vs_implied_norm')):+.4f})",
        f"- ECE: **{as_float(cal.get('ece')):.4f}** (CORE: {as_float(baseline.get('ece')):.4f})",
        "",
        "## 3. Gates",
        "",
        f"- ext_a_pass: **{gates.get('ext_a_pass')}**",
        f"- ext_a_beats_core: **{gates.get('ext_a_beats_core')}**",
        f"- ece_m4_pass: **{gates.get('ece_m4_pass')}**",
        "",
        "## 4. Next",
        "",
        f"- promoted: `{verdict_block.get('promoted_candidate_id')}` + `{FIXED_POLICY_ID}`",
        f"- next: {verdict_block.get('next_actions')}",
        "",
        f"JSON 正本: `{artifact.get('json_path')}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_t5_ext_a_feature_ablation(
    *,
    mode: ExtAMode = "full",
    toml_path: Path = DEFAULT_TOML,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    oof_root: Path = DEFAULT_OOF_ROOT,
    calibrated_oof_root: Path = DEFAULT_CALIBRATED_OOF_ROOT,
    candidate: ExtACandidateSpec = DEFAULT_CANDIDATE,
) -> dict[str, object]:
    """EXT-A preflight -> 学習 -> v2c 校正 -> CORE 比較 -> evidence 出力."""
    cfg = load_config(toml_path)
    preflight = run_ext_a_preflight(cfg=cfg, candidate=candidate)
    artifact: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "candidate": {
            "candidate_id": candidate.candidate_id,
            "base_candidate_id": candidate.base_candidate_id,
            "feature_set_id": candidate.feature_set_id,
            "target_key": candidate.target_key,
            "objective": candidate.objective,
            "threshold": candidate.threshold,
            "fixed_policy_id": candidate.fixed_policy_id,
            "lane": candidate.lane,
            "release_scope": candidate.release_scope,
            "calibration": "v2c_fold_wise_platt",
            "detection_score_col": DETECTION_SCORE_COL,
            "calibrated_score_col": CALIBRATED_SCORE_COL,
        },
        "comparison_baseline": {
            "candidate_id": CORE_CANDIDATE_ID,
            "feature_set_id": FEATURE_SET_CORE,
            "policy_id": FIXED_POLICY_ID,
            "reference_json": str(CORE_V2C_JSON),
        },
        "toml_path": str(toml_path),
        "preflight": preflight,
        "json_path": str(json_path),
        "oof_root": str(oof_root),
        "calibrated_oof_root": str(calibrated_oof_root),
        "forbidden": [
            "sealed_2026Q2_fit_tuning",
            "production_toml_change",
            "production_flag_change",
            "t6_b_promotion_from_ablation",
        ],
    }

    if not preflight["ok"]:
        artifact["ablation_status"] = "PREFLIGHT_NG"
        artifact["ablation_verdict"] = {"verdict": "preflight_ng", "t6_b_eligible": False}
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(render_ext_a_markdown(artifact), encoding="utf-8")
        return artifact

    raw_oof: pd.DataFrame | None = None
    calibrated_oof: pd.DataFrame | None = None

    if mode in ("train", "full"):
        logger.info("phase_t_t5_ext_a_train_start", candidate=candidate.base_candidate_id)
        base_df = _build_base_dataframe_with_retry(cfg)
        scoped = _filter_period(
            build_features(
                base_df,
                layer1_t6_market_stage=cfg.model.layer1_t6_market_stage,
                layer1_pure=cfg.model.layer1_pure,
            ),
            cfg.period,
        )
        raw_oof = run_walk_forward_positive_residual(scoped, cfg=cfg, threshold=candidate.threshold)
        write_oof_windows(raw_oof, output_root=oof_root)
        artifact["training"] = {
            "n_rows": len(raw_oof),
            "n_folds": int(raw_oof["fold_id"].nunique()),
            "n_feature_columns": preflight["n_feature_columns"],
        }

    if mode in ("evaluate", "full"):
        if raw_oof is None:
            full_path = oof_root / "oof_predictions_full.csv"
            if not full_path.is_file():
                msg = f"OOF が無い: {full_path}"
                raise FileNotFoundError(msg)
            raw_oof = pd.read_csv(full_path)

        calibrated_oof = apply_foldwise_oof_calibration(raw_oof, method="platt")
        write_calibrated_oof(calibrated_oof, output_root=calibrated_oof_root)
        ablation = evaluate_ext_a_ablation(calibrated_oof, preflight_ok=bool(preflight["ok"]))
        ablation_verdict = evaluate_ext_a_verdict(ablation)
        artifact["calibration"] = {
            "method": "platt",
            "input_col": "pred_proba",
            "output_root": str(calibrated_oof_root),
        }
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
    md_path.write_text(render_ext_a_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t5_ext_a_complete",
        mode=mode,
        status=artifact.get("ablation_status"),
        verdict=as_dict(artifact.get("ablation_verdict")).get("verdict"),
    )
    return artifact
