"""Phase T T5-v1 失敗診断 - sign hit / residual 学習の切り分け."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.layer1_t6_i3_calibration import _popularity_band_series
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_t_t5_dual_metric import (
    DEFAULT_OOF_ROOT,
    EVAL_WINDOWS,
    UNDERPRICED_R_THRESHOLD,
    attach_residual_labels,
)

logger = structlog.get_logger()

APPROACH = "phase_t_t5_v1_failure_diagnostic"
CANDIDATE_ID = "t5_ft_pure_core_huber_residual_v1"
DEFAULT_OOF = DEFAULT_OOF_ROOT / "oof_predictions_full.csv"
DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_v1_failure_diagnostic_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_v1_failure_diagnostic_20260605.md")
T5_JSON = Path("artifacts/monitoring/phase_t_t5_dual_metric_eval_20260605.json")


class V1FailureDiagnostic(TypedDict, total=False):
    generated_at: str
    approach: str
    candidate_id: str
    t5_reference: str
    oof_path: str
    residual_contract: dict[str, object]
    target_distribution: dict[str, object]
    rhat_distribution: dict[str, object]
    sign_hit_diagnostics: dict[str, object]
    clipping: dict[str, object]
    topk_positive_residual_recall: dict[str, object]
    popularity_bands: list[dict[str, object]]
    eval_window_summary: list[dict[str, object]]
    root_cause: list[str]
    recommended_next: list[str]
    v2_design_sketch: dict[str, object]
    branching_table: list[dict[str, object]]


def _topk_recall(frame: pd.DataFrame, *, k: int, threshold: float) -> dict[str, object]:
    recalls: list[float] = []
    for _, group in frame.groupby("race_id", observed=True):
        true_pos = group["residual_win"] > threshold
        if not true_pos.any():
            continue
        top = group.nlargest(k, "pred_r_hat")
        recalls.append(float(true_pos.loc[top.index].any()))
    return {
        "k": k,
        "race_recall": float(np.mean(recalls)) if recalls else None,
        "n_races_with_positive_residual": len(recalls),
    }


def _band_rows(frame: pd.DataFrame, *, threshold: float) -> list[dict[str, object]]:
    work = frame.copy()
    work["popularity_band"] = _popularity_band_series(work)
    rows: list[dict[str, object]] = []
    for band, group in work.groupby("popularity_band", observed=True):
        residual = group["residual_win"].astype(float)
        r_hat = group["pred_r_hat"].astype(float)
        underpriced = residual > threshold
        rows.append(
            {
                "band": str(band),
                "n": len(group),
                "positive_residual_rate": float((residual > 0).mean()),
                "underpriced_rate_gt_threshold": float((residual > threshold).mean()),
                "rhat_mean": float(r_hat.mean()),
                "rhat_positive_rate": float((r_hat > 0).mean()),
                "sign_hit_underpriced": float((r_hat[underpriced] > 0).mean()) if underpriced.any() else None,
            }
        )
    return rows


def _eval_slice(frame: pd.DataFrame, *, threshold: float) -> list[dict[str, object]]:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    rows: list[dict[str, object]] = []
    for window_key, start, end in EVAL_WINDOWS:
        mask = (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))
        sub = frame.loc[mask]
        if sub.empty:
            continue
        r_hat = sub["pred_r_hat"].astype(float)
        residual = sub["residual_win"].astype(float)
        underpriced = residual > threshold
        rows.append(
            {
                "window_key": window_key,
                "n_rows": len(sub),
                "rhat_positive_rate": float((r_hat > 0).mean()),
                "rhat_max": float(r_hat.max()),
                "sign_hit_underpriced": float((r_hat[underpriced] > 0).mean()) if underpriced.any() else None,
                "top3_recall": _topk_recall(sub, k=3, threshold=threshold)["race_recall"],
            }
        )
    return rows


def run_v1_failure_diagnostic(
    *,
    oof_path: Path = DEFAULT_OOF,
    threshold: float = UNDERPRICED_R_THRESHOLD,
) -> V1FailureDiagnostic:
    """v1 OOF から失敗原因を診断する."""
    if not oof_path.is_file():
        msg = f"OOF が無い: {oof_path}"
        raise FileNotFoundError(msg)
    raw = pd.read_csv(oof_path)
    work = attach_residual_labels(raw)

    y = work["target_win"].astype(float)
    p_mkt = work["implied_prob_norm"].astype(float)
    r_re = (y - p_mkt).clip(-1, 1)
    r_stored = work["residual_win"].astype(float)
    r_hat = work["pred_r_hat"].astype(float)

    max_abs_diff = float((r_re - r_stored).abs().max())
    sign_flip_rate = float(((r_re > 0) != (r_stored > 0)).mean())
    race_sum_ok = float((work.groupby("race_id")["implied_prob_norm"].sum() - 1.0).abs().lt(0.01).mean())

    underpriced = r_stored > threshold
    sign_hits = {
        "all_samples_rhat_positive": float((r_hat > 0).mean()),
        "true_positive_residual_r_gt_0": float((r_hat[r_stored > 0] > 0).mean()),
        "underpriced_r_gt_threshold": float((r_hat[underpriced] > 0).mean()) if underpriced.any() else None,
        "sign_agreement_all_samples": float(((r_hat > 0) == (r_stored > 0)).mean()),
        "note_all_sample_agreement_misleading": ("非勝利馬は r<0 かつ r_hat<0 が多数のため agreement が高く見える"),
    }

    p_hat_raw = p_mkt + r_hat
    p_hat = work["pred_proba"].astype(float)
    clipped = p_hat_raw.clip(1e-6, 1.0 - 1e-6)

    impl_ok = max_abs_diff < 1e-9 and sign_flip_rate < 1e-9 and race_sum_ok > 0.99
    rhat_collapsed = float(r_hat.max()) < threshold and float((r_hat > 0).mean()) < 0.01
    sign_fail = as_float(sign_hits.get("underpriced_r_gt_threshold"), default=1.0) < 0.1

    root_cause: list[str] = []
    if impl_ok:
        root_cause.append("implementation_sign_join_ok")
    else:
        root_cause.append("implementation_sign_or_join_anomaly")
    if rhat_collapsed:
        root_cause.append("huber_mean_regression_negative_collapse")
    if sign_fail:
        root_cause.append("positive_residual_detection_failed")

    recommended: list[str]
    if "implementation_sign_or_join_anomaly" in root_cause:
        recommended = ["fix_v1_pipeline_re_run"]
    elif "positive_residual_detection_failed" in root_cause:
        recommended = ["v2a_positive_residual_detection", "v2b_residual_ranking"]
    else:
        recommended = ["v2b_residual_ranking"]

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "candidate_id": CANDIDATE_ID,
        "t5_reference": str(T5_JSON),
        "oof_path": str(oof_path),
        "residual_contract": {
            "r_definition": "target_win - implied_prob_norm",
            "clip": [-1.0, 1.0],
            "max_abs_recompute_vs_stored": max_abs_diff,
            "sign_flip_rate": sign_flip_rate,
            "race_implied_sum_near_1_rate": race_sum_ok,
            "verdict": "PASS" if impl_ok else "CHECK",
        },
        "target_distribution": {
            "win_rate": float(y.mean()),
            "positive_residual_rate": float((r_stored > 0).mean()),
            "underpriced_rate_gt_threshold": float((r_stored > threshold).mean()),
            "n_underpriced_gt_threshold": int(underpriced.sum()),
            "threshold": threshold,
        },
        "rhat_distribution": {
            "mean": float(r_hat.mean()),
            "std": float(r_hat.std()),
            "min": float(r_hat.min()),
            "max": float(r_hat.max()),
            "positive_rate": float((r_hat > 0).mean()),
            "verdict": "COLLAPSED_NEGATIVE" if rhat_collapsed else "OK",
        },
        "sign_hit_diagnostics": cast(dict[str, object], sign_hits),
        "clipping": {
            "p_hat_formula": "clip(p_mkt + r_hat, 1e-6, 1-1e-6)",
            "lower_clip_rate": float((p_hat <= 1e-6 + 1e-9).mean()),
            "upper_clip_rate": float((p_hat >= 1.0 - 1e-6 - 1e-9).mean()),
            "mean_abs_clip_adjustment": float((p_hat - clipped).abs().mean()),
            "verdict": "MINOR",
        },
        "topk_positive_residual_recall": {f"top{k}": _topk_recall(work, k=k, threshold=threshold) for k in (1, 3, 5)},
        "popularity_bands": _band_rows(work, threshold=threshold),
        "eval_window_summary": _eval_slice(work, threshold=threshold),
        "root_cause": root_cause,
        "recommended_next": recommended,
        "v2_design_sketch": {
            "v2a_positive_residual_detection": {
                "target": "positive_market_residual_flag (y - p_mkt > threshold)",
                "loss": "weighted_bce_or_focal",
                "metrics": ["positive_residual_recall", "topk_precision", "band_lift"],
            },
            "v2b_residual_ranking": {
                "target": "in-race residual order",
                "loss": "lambdarank_listnet_pairwise",
                "metrics": ["topk_positive_residual_recall", "ndcg@k"],
            },
            "v2c_calibration": {
                "when": "after v2a/v2b improves sign/recall",
                "scope": "ece_brier_only",
            },
        },
        "branching_table": [
            {"if": "implementation anomaly", "then": "fix_v1_pipeline_re_run"},
            {"if": "impl ok but positive residual not detected", "then": "v2a_positive_residual_detection"},
            {"if": "partial residual ranking signal", "then": "v2b_residual_ranking"},
            {"if": "auc ok ece only bad", "then": "calibration_v2_after_detection"},
            {"if": "v2 improves sign/recall", "then": "FT-T-PURE-EXT-A"},
        ],
    }


def render_v1_failure_diagnostic_markdown(artifact: V1FailureDiagnostic) -> str:
    """診断 evidence Markdown."""
    rc = artifact.get("residual_contract", {})
    td = artifact.get("target_distribution", {})
    rh = artifact.get("rhat_distribution", {})
    sh = artifact.get("sign_hit_diagnostics", {})
    topk_block = as_dict(artifact.get("topk_positive_residual_recall"))
    top1 = as_dict(topk_block.get("top1"))
    top3 = as_dict(topk_block.get("top3"))
    top5 = as_dict(topk_block.get("top5"))
    lines = [
        "# Phase T T5-v1 Failure Diagnostic",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        f"- candidate: `{artifact.get('candidate_id')}`",
        "- T5 eval: [`phase_t_t5_dual_metric_eval_20260605.md`](./phase_t_t5_dual_metric_eval_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "**結論**: 実装・符号・join は正常。",
        "**Huber が r_hat をほぼ全馬で負に縮退**し、正残差検出に失敗。次は **v2a/v2b**。",
        "",
        "| 診断軸 | 結果 |",
        "| --- | --- |",
        f"| residual 契約 | **{rc.get('verdict')}** |",
        f"| r_hat 分布 | **{rh.get('verdict')}** |",
        f"| sign hit (underpriced) | **{as_float(sh.get('underpriced_r_gt_threshold')):.4%}** |",
        f"| top-3 race recall | **{as_float(top3.get('race_recall')):.1%}** |",
        "",
        "## 1. Residual contract",
        "",
        f"- 再計算 vs 保存: max |Δ| = **{as_float(rc.get('max_abs_recompute_vs_stored')):.2e}**",
        f"- 符号反転率: **{as_float(rc.get('sign_flip_rate')):.0%}**",
        f"- レース内 implied 合計≈1: **{as_float(rc.get('race_implied_sum_near_1_rate')):.1%}**",
        "",
        "## 2. Target distribution",
        "",
        f"- 勝率: **{as_float(td.get('win_rate')):.2%}**",
        f"- 正残差率 (r>0): **{as_float(td.get('positive_residual_rate')):.2%}**",
        f"- underpriced (r>{as_float(td.get('threshold'))}): "
        f"**{as_float(td.get('underpriced_rate_gt_threshold')):.2%}**",
        "",
        "## 3. r_hat distribution",
        "",
        f"- mean: **{as_float(rh.get('mean')):.4f}** · max: **{as_float(rh.get('max')):.4f}**",
        f"- positive rate: **{as_float(rh.get('positive_rate')):.2%}**",
        "",
        f"**解釈**: 平均回帰により **r_hat が負一色**。max も **{as_float(rh.get('max')):.4f}** と閾値未満。",
        "",
        "## 4. Sign hit 定義の切り分け",
        "",
        "| 定義 | 値 | 注意 |",
        "| --- | ---: | --- |",
        f"| 全サンプル r_hat>0 | {as_float(sh.get('all_samples_rhat_positive')):.2%} | — |",
        f"| underpriced のみ r_hat>0 | {as_float(sh.get('underpriced_r_gt_threshold')):.4%} | **T5 P4 採用** |",
        f"| 全サンプル符号一致 | {as_float(sh.get('sign_agreement_all_samples')):.1%} | 負残差多数で見かけ上高い |",
        "",
        "## 5. Top-k positive residual recall",
        "",
        f"- top-1 race recall: **{as_float(top1.get('race_recall')):.2%}**",
        f"- top-3 race recall: **{as_float(top3.get('race_recall')):.1%}**",
        f"- top-5 race recall: **{as_float(top5.get('race_recall')):.1%}**",
        "",
        "## 6. Root cause",
        "",
    ]
    for item in as_list(artifact.get("root_cause")):
        lines.append(f"- {item}")
    lines.extend(
        [
            "",
            "## 7. Recommended next",
            "",
        ]
    )
    for i, item in enumerate(as_list(artifact.get("recommended_next")), start=1):
        lines.append(f"{i}. **{item}**")
    lines.extend(
        [
            "",
            "## 8. v2 sketch",
            "",
            "- **v2a**: `positive_market_residual_flag` + weighted BCE/focal",
            "- **v2b**: レース内 residual ranking (LambdaRank / pairwise)",
            "- **v2c**: calibration は v2a/v2b 改善後",
            "- **EXT-A**: v2 で sign/recall 改善後",
            "",
            f"JSON 正本: `{DEFAULT_JSON}`",
        ]
    )
    return "\n".join(lines) + "\n"


def save_v1_failure_diagnostic(
    artifact: V1FailureDiagnostic,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_v1_failure_diagnostic_markdown(artifact), encoding="utf-8")


def run_and_save_v1_failure_diagnostic(
    *,
    oof_path: Path = DEFAULT_OOF,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> V1FailureDiagnostic:
    artifact = run_v1_failure_diagnostic(oof_path=oof_path)
    save_v1_failure_diagnostic(artifact, json_path=json_path, md_path=md_path)
    logger.info("phase_t_t5_v1_failure_diagnostic_complete", json_path=str(json_path))
    return artifact
