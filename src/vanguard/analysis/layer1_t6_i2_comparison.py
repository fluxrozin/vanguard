"""Phase I2: t6 market feature stage 比較 (I2-0 baseline vs I2-N)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd

from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
from vanguard.analysis.layer1_t6_calibration import load_wf_calibration_analysis
from vanguard.analysis.layer1_t6_diagnostic_helpers import (
    MARKET_FEATURES_FOCUS,
    load_feature_importance,
    market_importance_share,
    metric_delta,
)
from vanguard.analysis.layer1_t6_market_features import (
    I2_RACE_RELATIVE_COLUMNS,
    I2_STAGE_LABELS,
    Layer1T6MarketStage,
    extra_columns_for_stage,
)
from vanguard.analysis.layer1_t6_model_diagnostic import _band_accuracy
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH_FULL,
    DEFAULT_MANIFEST_PATH_I2_1,
    DEFAULT_MANIFEST_PATH_I2_2,
    default_t6_native_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _load_oof_predictions
from vanguard.analysis.standard_v3_backtest_review import compute_race_wise_auc_metrics
from vanguard.analysis.standard_v31_t6_native_failure_analysis import compute_t6_model_metrics_bundle

APPROACH = "layer1_t6_i2_comparison"
APPROACH_VERSION = "layer1_t6_i2_comparison_v1"

DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_i2_i2_1_vs_i2_0_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_i2_i2_1_vs_i2_0_20260603.md")
DEFAULT_MULTI_JSON = Path("artifacts/monitoring/layer1_t6_i2_multi_20260603.json")
DEFAULT_MULTI_MD = Path("docs/analysis/evidence/layer1_t6_i2_multi_20260603.md")

I2_STAGE_TO_MODE: dict[Layer1T6MarketStage, str] = {
    "i2_0": "full",
    "i2_1": "i2_1",
    "i2_2": "i2_2",
    "i2_3": "i2_3",
    "i2_4": "i2_4",
}

I2_STAGE_TO_MANIFEST: dict[Layer1T6MarketStage, Path] = {
    "i2_0": DEFAULT_MANIFEST_PATH_FULL,
    "i2_1": DEFAULT_MANIFEST_PATH_I2_1,
    "i2_2": DEFAULT_MANIFEST_PATH_I2_2,
}


class I2MultiComparisonArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    stages: list[str]
    stage_labels: dict[str, str]
    stage_manifests: dict[str, str]
    performance_by_stage: dict[str, object]
    deltas_vs_baseline: dict[str, object]
    feature_importance: dict[str, object]
    calibration: dict[str, object]
    band_accuracy: dict[str, object]
    judgment: dict[str, object]
    prohibition: list[str]


class I2ComparisonArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    baseline_stage: str
    candidate_stage: str
    baseline_label: str
    candidate_label: str
    baseline_manifest: str
    candidate_manifest: str
    added_features: list[str]
    performance: dict[str, object]
    feature_importance: dict[str, object]
    calibration: dict[str, object]
    band_accuracy: dict[str, object]
    prohibition: list[str]


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _resolve_wf_run_dirs(manifest_path: Path) -> dict[str, Path]:
    doc = _load_json(manifest_path)
    out: dict[str, Path] = {}
    for row in as_list(doc.get("windows")):
        item = as_dict(row)
        key = str(item.get("window_key", ""))
        run_dir = item.get("wf_run_dir")
        if key and isinstance(run_dir, str):
            out[key] = Path(run_dir)
    return out


def _importance_rank_delta(
    baseline_run: Path,
    candidate_run: Path,
    *,
    features: tuple[str, ...],
) -> list[dict[str, object]]:
    left = load_feature_importance(baseline_run)
    right = load_feature_importance(candidate_run)
    legacy_ranks = {str(r["feature"]): int(r["rank"]) for _, r in left.iterrows() if pd.notna(r.get("rank"))}
    candidate_ranks = {str(r["feature"]): int(r["rank"]) for _, r in right.iterrows() if pd.notna(r.get("rank"))}
    rows: list[dict[str, object]] = []
    for feature in features:
        b_rank = legacy_ranks.get(feature)
        c_rank = candidate_ranks.get(feature)
        delta = c_rank - b_rank if b_rank is not None and c_rank is not None else None
        rows.append(
            {
                "feature": feature,
                "baseline_rank": b_rank,
                "candidate_rank": c_rank,
                "rank_delta_candidate_minus_baseline": delta,
            }
        )
    return rows


def _ece_from_metrics(metrics: dict[str, object]) -> float | None:
    ece_obj = as_dict(metrics.get("ece"))
    val = ece_obj.get("ece")
    return float(val) if isinstance(val, (int, float)) else None


def build_layer1_t6_i2_comparison_artifact(
    *,
    baseline_stage: Layer1T6MarketStage = "i2_0",
    candidate_stage: Layer1T6MarketStage = "i2_1",
    baseline_manifest: Path = DEFAULT_MANIFEST_PATH_FULL,
    candidate_manifest: Path = DEFAULT_MANIFEST_PATH_I2_1,
    baseline_mode: str = "full",
    candidate_mode: str = "i2_1",
) -> I2ComparisonArtifact:
    """I2 baseline vs candidate の Layer1 性能・importance 比較 artifact を構築する."""
    if not baseline_manifest.is_file():
        msg = f"I2 baseline manifest が無い: {baseline_manifest}"
        raise FileNotFoundError(msg)
    if not candidate_manifest.is_file():
        msg = f"I2 candidate manifest が無い: {candidate_manifest}"
        raise FileNotFoundError(msg)

    baseline_paths = default_t6_native_oof_window_paths(mode=baseline_mode)
    candidate_paths = default_t6_native_oof_window_paths(mode=candidate_mode)
    baseline_metrics = compute_t6_model_metrics_bundle(window_to_path=baseline_paths)
    candidate_metrics = compute_t6_model_metrics_bundle(window_to_path=candidate_paths)
    perf_delta = metric_delta(baseline_metrics, candidate_metrics)

    baseline_wf = _resolve_wf_run_dirs(baseline_manifest)
    candidate_wf = _resolve_wf_run_dirs(candidate_manifest)

    baseline_importance: dict[str, object] = {}
    candidate_importance: dict[str, object] = {}
    baseline_calibration: dict[str, object] = {}
    candidate_calibration: dict[str, object] = {}
    rank_deltas: dict[str, object] = {}

    focus_features = MARKET_FEATURES_FOCUS + extra_columns_for_stage(candidate_stage)
    for window_key in sorted(set(baseline_wf) | set(candidate_wf)):
        b_run = baseline_wf.get(window_key)
        c_run = candidate_wf.get(window_key)
        if b_run is not None:
            b_imp = load_feature_importance(b_run)
            baseline_importance[window_key] = {
                "run_dir": str(b_run),
                "market_share": market_importance_share(b_imp),
                "top20": b_imp.head(20).to_dict(orient="records"),
            }
            baseline_calibration[window_key] = load_wf_calibration_analysis(b_run)
        if c_run is not None:
            c_imp = load_feature_importance(c_run)
            candidate_importance[window_key] = {
                "run_dir": str(c_run),
                "market_share": market_importance_share(c_imp),
                "added_feature_importance": [
                    row
                    for row in c_imp.to_dict(orient="records")
                    if str(row.get("feature")) in extra_columns_for_stage(candidate_stage)
                ],
                "top20": c_imp.head(20).to_dict(orient="records"),
            }
            candidate_calibration[window_key] = load_wf_calibration_analysis(c_run)
        if b_run is not None and c_run is not None:
            rank_deltas[window_key] = _importance_rank_delta(b_run, c_run, features=focus_features)

    baseline_pool = _load_oof_pool(baseline_paths)
    candidate_pool = _load_oof_pool(candidate_paths)

    return cast(
        I2ComparisonArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": f"I2_{candidate_stage}_vs_{baseline_stage}",
            "baseline_stage": baseline_stage,
            "candidate_stage": candidate_stage,
            "baseline_label": I2_STAGE_LABELS[baseline_stage],
            "candidate_label": I2_STAGE_LABELS[candidate_stage],
            "baseline_manifest": str(baseline_manifest),
            "candidate_manifest": str(candidate_manifest),
            "added_features": list(extra_columns_for_stage(candidate_stage)),
            "performance": {
                "baseline_metrics": baseline_metrics,
                "candidate_metrics": candidate_metrics,
                "delta_candidate_minus_baseline": perf_delta,
                "ranking": {
                    "baseline": compute_oof_ranking_metrics(oof_paths=tuple(baseline_paths.values())),
                    "candidate": compute_oof_ranking_metrics(oof_paths=tuple(candidate_paths.values())),
                },
                "race_wise_auc": {
                    "baseline": compute_race_wise_auc_metrics(window_to_path=baseline_paths),
                    "candidate": compute_race_wise_auc_metrics(window_to_path=candidate_paths),
                },
                "ece": {
                    "baseline": _ece_from_metrics(baseline_metrics),
                    "candidate": _ece_from_metrics(candidate_metrics),
                },
            },
            "feature_importance": {
                "baseline_by_window": baseline_importance,
                "candidate_by_window": candidate_importance,
                "rank_delta": rank_deltas,
                "race_relative_columns": list(I2_RACE_RELATIVE_COLUMNS),
            },
            "calibration": {
                "baseline_by_window": baseline_calibration,
                "candidate_by_window": candidate_calibration,
            },
            "band_accuracy": {
                "baseline": _band_accuracy(baseline_pool, label=f"I2-{baseline_stage}"),
                "candidate": _band_accuracy(candidate_pool, label=f"I2-{candidate_stage}"),
            },
            "prohibition": [
                "D6_t6 gate 再チューニング",
                "EV 帯閾値再探索",
                "券種調整",
                "adoption / freeze / shadow run / 本番投入",
            ],
        },
    )


def _load_oof_pool(window_to_path: dict[str, Path]) -> pd.DataFrame:
    frames = [_load_oof_predictions(p) for p in window_to_path.values() if p.is_file()]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def save_layer1_t6_i2_comparison_artifact(artifact: I2ComparisonArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def render_layer1_t6_i2_comparison_markdown(artifact: I2ComparisonArtifact) -> str:
    lines: list[str] = [
        f"# Layer1 I2: {artifact.get('candidate_stage')} vs {artifact.get('baseline_stage')}",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- baseline: {artifact.get('baseline_label', '')}",
        f"- candidate: {artifact.get('candidate_label', '')}",
        f"- added features: `{', '.join(str(x) for x in as_list(artifact.get('added_features')))}`",
        "",
        "## 1. モデル性能 (candidate - baseline)",
        "",
        "| 指標 | baseline | candidate | Δ |",
        "| --- | ---: | ---: | ---: |",
    ]
    perf = as_dict(artifact.get("performance"))
    b_agg = as_dict(as_dict(perf.get("baseline_metrics")).get("aggregate"))
    c_agg = as_dict(as_dict(perf.get("candidate_metrics")).get("aggregate"))
    delta = as_dict(perf.get("delta_candidate_minus_baseline"))
    for key, label in (
        ("win_auc", "AUC-ROC"),
        ("pr_auc", "PR-AUC"),
        ("log_loss", "Log Loss"),
        ("brier_score", "Brier"),
    ):
        lines.append(f"| {label} | {_fmt(b_agg.get(key))} | {_fmt(c_agg.get(key))} | {_fmt(delta.get(key))} |")
    ece = as_dict(perf.get("ece"))
    lines.append(f"| ECE | {_fmt(ece.get('baseline'))} | {_fmt(ece.get('candidate'))} | — |")

    ranking = as_dict(perf.get("ranking"))
    b_rank = as_dict(ranking.get("baseline"))
    c_rank = as_dict(ranking.get("candidate"))
    lines.extend(["", "### ランキング", "", "| 指標 | baseline | candidate |", "| --- | ---: | ---: |"])
    for key, label in (
        ("ndcg_at_3_mean", "NDCG@3"),
        ("ndcg_at_5_mean", "NDCG@5"),
        ("top1_win_rate", "Top1"),
        ("top3_in_win_rate", "Top3"),
    ):
        lines.append(f"| {label} | {_fmt(b_rank.get(key))} | {_fmt(c_rank.get(key))} |")

    rw = as_dict(perf.get("race_wise_auc"))
    lines.extend(
        [
            "",
            f"- Race-wise AUC: baseline={_fmt(as_dict(rw.get('baseline')).get('race_wise_auc_mean'))}, "
            f"candidate={_fmt(as_dict(rw.get('candidate')).get('race_wise_auc_mean'))}",
            "",
            "## 2. 追加 feature importance (candidate)",
            "",
        ]
    )
    for wkey, block in as_dict(as_dict(artifact.get("feature_importance")).get("candidate_by_window")).items():
        b = as_dict(block)
        lines.append(f"### {wkey}")
        for row in as_list(b.get("added_feature_importance")):
            r = as_dict(row)
            lines.append(f"- `{r.get('feature')}`: importance={_fmt(r.get('importance'))}, rank={r.get('rank')}")

    lines.extend(["", "## 3. calibration (WF Platt)", ""])
    cal = as_dict(artifact.get("calibration"))
    for label, key in (("baseline", "baseline_by_window"), ("candidate", "candidate_by_window")):
        lines.append(f"### {label}")
        for wkey, block in as_dict(cal.get(key)).items():
            b = as_dict(block)
            raw = as_dict(b.get("raw"))
            calib = as_dict(b.get("calibrated"))
            if raw.get("available") and calib.get("available"):
                raw_ece = as_dict(raw.get("ece")).get("ece")
                cal_ece = as_dict(calib.get("ece")).get("ece")
                lines.append(f"- **{wkey}**: ECE raw={_fmt(raw_ece)} -> calibrated={_fmt(cal_ece)}")
        lines.append("")

    lines.extend(["", "## 4. odds 帯別 calibration (candidate)", ""])
    c_ba = as_dict(as_dict(artifact.get("band_accuracy")).get("candidate"))
    lines.append("| 帯 | n | win_rate | mean_pred | gap | AUC |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for row in as_list(c_ba.get("by_odds_band")):
        r = as_dict(row)
        wr = as_float(r.get("win_rate")) * 100.0
        lines.append(
            f"| {r.get('band')} | {r.get('n_rows')} | {_fmt_pct(wr)} | "
            f"{_fmt(r.get('mean_pred'))} | {_fmt(r.get('calibration_gap'))} | {_fmt(r.get('auc'))} |"
        )

    lines.extend(["", "## 禁止 (継続)", ""])
    for item in as_list(artifact.get("prohibition")):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def _fmt(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.4f}"
    return "—"


def _fmt_pct(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.1f}%"
    return "—"


def _stage_performance_block(
    stage: Layer1T6MarketStage,
    *,
    manifest_path: Path,
) -> dict[str, object]:
    mode = I2_STAGE_TO_MODE[stage]
    paths = default_t6_native_oof_window_paths(mode=mode)
    metrics = compute_t6_model_metrics_bundle(window_to_path=paths)
    agg = as_dict(metrics.get("aggregate"))
    ranking = compute_oof_ranking_metrics(oof_paths=tuple(paths.values()))
    race_wise = compute_race_wise_auc_metrics(window_to_path=paths)
    wf_runs = _resolve_wf_run_dirs(manifest_path)

    importance_by_window: dict[str, object] = {}
    calibration_by_window: dict[str, object] = {}
    for window_key, run_dir in wf_runs.items():
        imp = load_feature_importance(run_dir)
        importance_by_window[window_key] = {
            "run_dir": str(run_dir),
            "market_share": market_importance_share(imp),
            "stage_feature_importance": [
                row
                for row in imp.to_dict(orient="records")
                if str(row.get("feature")) in extra_columns_for_stage(stage)
            ],
            "top20": imp.head(20).to_dict(orient="records"),
        }
        calibration_by_window[window_key] = load_wf_calibration_analysis(run_dir)

    pool = _load_oof_pool(paths)
    return {
        "metrics": metrics,
        "aggregate": agg,
        "ranking": ranking,
        "race_wise_auc": race_wise,
        "ece_platt": _ece_from_metrics(metrics),
        "market_importance_share": _market_share_from_manifest(manifest_path, wf_runs),
        "importance_by_window": importance_by_window,
        "calibration_by_window": calibration_by_window,
        "band_accuracy": _band_accuracy(pool, label=f"I2-{stage}"),
    }


def _market_share_from_manifest(manifest_path: Path, wf_runs: dict[str, Path]) -> float | None:
    shares: list[float] = []
    for run_dir in wf_runs.values():
        imp = load_feature_importance(run_dir)
        share_obj = market_importance_share(imp)
        if isinstance(share_obj, dict) and share_obj.get("available"):
            val = share_obj.get("market_feature_share")
            if isinstance(val, (int, float)):
                shares.append(float(val))
    return float(sum(shares) / len(shares)) if shares else None


def _judge_i2_2_vs_prior(
    *,
    baseline_agg: dict[str, object],
    i2_1_agg: dict[str, object],
    i2_2_agg: dict[str, object],
    baseline_rank: dict[str, object],
    i2_1_rank: dict[str, object],
    i2_2_rank: dict[str, object],
    delta_i2_2_vs_i2_0: dict[str, object],
) -> dict[str, object]:
    auc_delta = as_float(delta_i2_2_vs_i2_0.get("win_auc"))
    pr_delta = as_float(delta_i2_2_vs_i2_0.get("pr_auc"))
    ll_delta = as_float(delta_i2_2_vs_i2_0.get("log_loss"))
    ndcg_b = as_float(baseline_rank.get("ndcg_at_3_mean"))
    ndcg_1 = as_float(i2_1_rank.get("ndcg_at_3_mean"))
    ndcg_2 = as_float(i2_2_rank.get("ndcg_at_3_mean"))
    top1_b = as_float(baseline_rank.get("top1_win_rate"))
    top1_2 = as_float(i2_2_rank.get("top1_win_rate"))

    clear_improvement = (
        auc_delta >= 0.003 and pr_delta >= 0.0 and ndcg_2 >= ndcg_b and top1_2 >= top1_b and ll_delta <= 0.001
    )
    recommendation = "proceed_i2_3" if clear_improvement else "proceed_i3_calibration"
    return {
        "auc_delta_i2_2_vs_i2_0": auc_delta,
        "pr_auc_delta_i2_2_vs_i2_0": pr_delta,
        "log_loss_delta_i2_2_vs_i2_0": ll_delta,
        "ndcg_at_3_baseline": ndcg_b,
        "ndcg_at_3_i2_1": ndcg_1,
        "ndcg_at_3_i2_2": ndcg_2,
        "top1_baseline": top1_b,
        "top1_i2_2": top1_2,
        "clear_improvement_for_i2_3": clear_improvement,
        "recommendation": recommendation,
    }


def build_layer1_t6_i2_multi_comparison_artifact(
    *,
    stages: tuple[Layer1T6MarketStage, ...] = ("i2_0", "i2_1", "i2_2"),
) -> I2MultiComparisonArtifact:
    """I2 複数 stage (I2-0/1/2) の Layer1 性能比較 artifact を構築する."""
    baseline_stage: Layer1T6MarketStage = "i2_0"
    performance_by_stage: dict[str, object] = {}
    deltas_vs_baseline: dict[str, object] = {}
    feature_importance: dict[str, object] = {}
    calibration: dict[str, object] = {}
    band_accuracy: dict[str, object] = {}
    stage_manifests: dict[str, str] = {}

    baseline_block: dict[str, object] | None = None
    i2_1_block: dict[str, object] | None = None
    i2_2_block: dict[str, object] | None = None

    for stage in stages:
        manifest = I2_STAGE_TO_MANIFEST.get(stage)
        if manifest is None or not manifest.is_file():
            msg = f"I2 stage manifest が無い: stage={stage} path={manifest}"
            raise FileNotFoundError(msg)
        stage_manifests[stage] = str(manifest)
        block = _stage_performance_block(stage, manifest_path=manifest)
        performance_by_stage[stage] = block
        feature_importance[stage] = block.get("importance_by_window")
        calibration[stage] = block.get("calibration_by_window")
        band_accuracy[stage] = block.get("band_accuracy")
        if stage == baseline_stage:
            baseline_block = block
        elif stage == "i2_1":
            i2_1_block = block
        elif stage == "i2_2":
            i2_2_block = block
        if stage != baseline_stage and baseline_block is not None:
            deltas_vs_baseline[stage] = metric_delta(
                as_dict(baseline_block.get("metrics")),
                as_dict(block.get("metrics")),
            )

    judgment: dict[str, object] = {}
    if baseline_block is not None and i2_1_block is not None and i2_2_block is not None:
        judgment = _judge_i2_2_vs_prior(
            baseline_agg=as_dict(baseline_block.get("aggregate")),
            i2_1_agg=as_dict(i2_1_block.get("aggregate")),
            i2_2_agg=as_dict(i2_2_block.get("aggregate")),
            baseline_rank=as_dict(baseline_block.get("ranking")),
            i2_1_rank=as_dict(i2_1_block.get("ranking")),
            i2_2_rank=as_dict(i2_2_block.get("ranking")),
            delta_i2_2_vs_i2_0=as_dict(deltas_vs_baseline.get("i2_2")),
        )

    return cast(
        I2MultiComparisonArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": "I2_multi",
            "stages": list(stages),
            "stage_labels": {stage: I2_STAGE_LABELS[stage] for stage in stages},
            "stage_manifests": stage_manifests,
            "performance_by_stage": performance_by_stage,
            "deltas_vs_baseline": deltas_vs_baseline,
            "feature_importance": feature_importance,
            "calibration": calibration,
            "band_accuracy": band_accuracy,
            "judgment": judgment,
            "prohibition": [
                "D6_t6 gate 再チューニング",
                "EV 帯閾値再探索",
                "券種調整",
                "adoption / freeze / shadow run / 本番投入",
            ],
        },
    )


def save_layer1_t6_i2_multi_comparison_artifact(artifact: I2MultiComparisonArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def render_layer1_t6_i2_multi_comparison_markdown(artifact: I2MultiComparisonArtifact) -> str:
    stages = [str(s) for s in as_list(artifact.get("stages"))]
    labels = as_dict(artifact.get("stage_labels"))
    perf = as_dict(artifact.get("performance_by_stage"))
    deltas = as_dict(artifact.get("deltas_vs_baseline"))
    judgment = as_dict(artifact.get("judgment"))

    lines: list[str] = [
        "# Layer1 I2: multi-stage comparison (I2-0 / I2-1 / I2-2)",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
    ]
    for stage in stages:
        lines.append(f"- {stage}: {labels.get(stage, '')}")
    lines.extend(["", "## 1. モデル性能", ""])

    header = "| 指標 | " + " | ".join(stages) + " |"
    sep = "| --- | " + " | ".join(["---:"] * len(stages)) + " |"
    lines.extend([header, sep])

    metric_rows = (
        ("win_auc", "AUC-ROC"),
        ("pr_auc", "PR-AUC"),
        ("log_loss", "Log Loss"),
        ("brier_score", "Brier"),
    )
    for key, label in metric_rows:
        vals = []
        for stage in stages:
            block = as_dict(perf.get(stage))
            agg = as_dict(block.get("aggregate"))
            vals.append(_fmt(agg.get(key)))
        lines.append(f"| {label} | " + " | ".join(vals) + " |")

    ece_vals = []
    for stage in stages:
        block = as_dict(perf.get(stage))
        ece_vals.append(_fmt(block.get("ece_platt")))
    lines.append("| ECE (Platt) | " + " | ".join(ece_vals) + " |")

    lines.extend(["", "### ランキング", ""])
    lines.extend([header, sep])
    for key, label in (
        ("ndcg_at_3_mean", "NDCG@3"),
        ("ndcg_at_5_mean", "NDCG@5"),
        ("top1_win_rate", "Top1"),
        ("top3_in_win_rate", "Top3"),
    ):
        vals = []
        for stage in stages:
            block = as_dict(perf.get(stage))
            rank = as_dict(block.get("ranking"))
            vals.append(_fmt(rank.get(key)))
        lines.append(f"| {label} | " + " | ".join(vals) + " |")

    lines.extend(["", "### Race-wise AUC / market importance share", ""])
    for stage in stages:
        block = as_dict(perf.get(stage))
        rw = as_dict(block.get("race_wise_auc"))
        share = block.get("market_importance_share")
        lines.append(f"- **{stage}**: race_wise_auc={_fmt(rw.get('race_wise_auc_mean'))}, market_share={_fmt(share)}")

    lines.extend(["", "## 2. Δ vs I2-0 (baseline)", ""])
    lines.append("| stage | AUC Δ | PR-AUC Δ | Log Loss Δ | Brier Δ |")
    lines.append("| --- | ---: | ---: | ---: | ---: |")
    for stage in stages:
        if stage == "i2_0":
            continue
        d = as_dict(deltas.get(stage))
        lines.append(
            f"| {stage} | {_fmt(d.get('win_auc'))} | {_fmt(d.get('pr_auc'))} | "
            f"{_fmt(d.get('log_loss'))} | {_fmt(d.get('brier_score'))} |"
        )

    lines.extend(["", "## 3. calibration (raw / Platt)", ""])
    cal = as_dict(artifact.get("calibration"))
    for stage in stages:
        lines.append(f"### {stage}")
        for wkey, block in as_dict(cal.get(stage)).items():
            b = as_dict(block)
            raw = as_dict(b.get("raw"))
            calib = as_dict(b.get("calibrated"))
            if raw.get("available") and calib.get("available"):
                raw_ece = as_dict(raw.get("ece")).get("ece")
                cal_ece = as_dict(calib.get("ece")).get("ece")
                lines.append(f"- **{wkey}**: ECE raw={_fmt(raw_ece)} -> calibrated={_fmt(cal_ece)}")
        lines.append("")

    lines.extend(["", "## 4. I2-2 追加 feature importance", ""])
    fi = as_dict(as_dict(artifact.get("feature_importance")).get("i2_2"))
    for wkey, block in fi.items():
        b = as_dict(block)
        lines.append(f"### {wkey}")
        for row in as_list(b.get("stage_feature_importance")):
            r = as_dict(row)
            lines.append(f"- `{r.get('feature')}`: importance={_fmt(r.get('importance'))}, rank={r.get('rank')}")

    lines.extend(["", "## 5. odds 帯別 calibration (I2-2)", ""])
    ba = as_dict(as_dict(artifact.get("band_accuracy")).get("i2_2"))
    lines.append("| 帯 | n | win_rate | mean_pred | gap | AUC |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for row in as_list(ba.get("by_odds_band")):
        r = as_dict(row)
        wr = as_float(r.get("win_rate")) * 100.0
        lines.append(
            f"| {r.get('band')} | {r.get('n_rows')} | {_fmt_pct(wr)} | "
            f"{_fmt(r.get('mean_pred'))} | {_fmt(r.get('calibration_gap'))} | {_fmt(r.get('auc'))} |"
        )

    lines.extend(["", "## 6. 判定 (I2-2)", ""])
    rec = judgment.get("recommendation")
    if rec == "proceed_i2_3":
        lines.append("- **推奨**: I2-3 へ進む (AUC/PR-AUC/NDCG/Top1 が同時改善)")
    else:
        lines.append("- **推奨**: I3 calibration へ進む (I2-2 は限定改善)")
    lines.append(f"- AUC Δ (I2-2 vs I2-0): {_fmt(judgment.get('auc_delta_i2_2_vs_i2_0'))}")
    lines.append(f"- PR-AUC Δ (I2-2 vs I2-0): {_fmt(judgment.get('pr_auc_delta_i2_2_vs_i2_0'))}")
    lines.append(
        f"- NDCG@3: I2-0={_fmt(judgment.get('ndcg_at_3_baseline'))}, "
        f"I2-1={_fmt(judgment.get('ndcg_at_3_i2_1'))}, I2-2={_fmt(judgment.get('ndcg_at_3_i2_2'))}"
    )

    lines.extend(["", "## 禁止 (継続)", ""])
    for item in as_list(artifact.get("prohibition")):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)
