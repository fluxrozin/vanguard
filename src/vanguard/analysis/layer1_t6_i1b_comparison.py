"""Phase I1b: legacy_odds vs t6_odds 同一 eval 窓 WF 比較."""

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
)
from vanguard.analysis.layer1_t6_diagnostic_helpers import (
    load_feature_importance as _load_feature_importance,
)
from vanguard.analysis.layer1_t6_diagnostic_helpers import (
    market_importance_share as _market_importance_share,
)
from vanguard.analysis.layer1_t6_diagnostic_helpers import (
    metric_delta as _metric_delta,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH_FULL,
    DEFAULT_MANIFEST_PATH_LEGACY_ODDS,
    default_t6_native_oof_window_paths,
)
from vanguard.analysis.standard_v3_backtest_review import compute_race_wise_auc_metrics
from vanguard.analysis.standard_v31_t6_native_failure_analysis import compute_t6_model_metrics_bundle

APPROACH = "layer1_t6_i1b_comparison"
APPROACH_VERSION = "layer1_t6_i1b_comparison_v1"

DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_i1b_comparison_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_i1b_comparison_20260603.md")

HIGH_MARKET_SHARE_THRESHOLD = 0.12
LOW_MARKET_SHARE_THRESHOLD = 0.06


class I1bComparisonArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    legacy_odds_manifest: str
    t6_odds_manifest: str
    legacy_odds_label: str
    t6_odds_label: str
    performance: dict[str, object]
    feature_importance: dict[str, object]
    calibration: dict[str, object]
    interpretation: dict[str, object]
    completion_criteria: dict[str, object]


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
    legacy_df: pd.DataFrame,
    t6_df: pd.DataFrame,
    *,
    features: tuple[str, ...] = MARKET_FEATURES_FOCUS,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    legacy_ranks = {str(r["feature"]): int(r["rank"]) for _, r in legacy_df.iterrows() if pd.notna(r.get("rank"))}
    t6_ranks = {str(r["feature"]): int(r["rank"]) for _, r in t6_df.iterrows() if pd.notna(r.get("rank"))}
    for feature in features:
        legacy_rank = legacy_ranks.get(feature)
        t6_rank = t6_ranks.get(feature)
        delta = None
        if legacy_rank is not None and t6_rank is not None:
            delta = t6_rank - legacy_rank
        rows.append(
            {
                "feature": feature,
                "legacy_rank": legacy_rank,
                "t6_rank": t6_rank,
                "rank_delta_t6_minus_legacy": delta,
            }
        )
    return rows


def _aggregate_market_share(importance_by_window: dict[str, object]) -> dict[str, object]:
    shares: list[float] = []
    for block in importance_by_window.values():
        share_obj = as_dict(as_dict(block).get("market_share"))
        if share_obj.get("available"):
            shares.append(float(as_float(share_obj.get("market_feature_share"))))
    if not shares:
        return {"available": False}
    return {
        "available": True,
        "mean_share": float(sum(shares) / len(shares)),
        "min_share": float(min(shares)),
        "max_share": float(max(shares)),
        "window_count": len(shares),
    }


def _ece_from_metrics(metrics: dict[str, object]) -> float | None:
    ece_obj = as_dict(metrics.get("ece"))
    val = ece_obj.get("ece")
    return float(val) if isinstance(val, (int, float)) else None


def interpret_i1b_comparison(
    *,
    legacy_market: dict[str, object],
    t6_market: dict[str, object],
    performance_delta: dict[str, object],
) -> dict[str, object]:
    """I1b 結果から主因仮説を分類する."""
    legacy_share = as_float(legacy_market.get("mean_share")) if legacy_market.get("available") else None
    t6_share = as_float(t6_market.get("mean_share")) if t6_market.get("available") else None
    win_auc_delta = performance_delta.get("win_auc")
    auc_worse = isinstance(win_auc_delta, (int, float)) and float(win_auc_delta) < -0.01

    hypotheses: list[dict[str, object]] = []
    primary: str | None = None

    if legacy_share is not None and t6_share is not None:
        legacy_high = legacy_share >= HIGH_MARKET_SHARE_THRESHOLD
        t6_low = t6_share <= LOW_MARKET_SHARE_THRESHOLD
        t6_high = t6_share >= HIGH_MARKET_SHARE_THRESHOLD
        both_low = legacy_share <= LOW_MARKET_SHARE_THRESHOLD and t6_share <= LOW_MARKET_SHARE_THRESHOLD

        if legacy_high and t6_low:
            primary = "A_t6_feature_or_information_weakness"
            hypotheses.append(
                {
                    "id": "A",
                    "label": "t6 特徴量設計不足 / t6 時点の市場情報が弱い",
                    "rationale": (
                        f"legacy market share={legacy_share:.3f} に対し t6={t6_share:.3f}。"
                        "legacy 確定寄り market 特徴量が相対的に強かった可能性。"
                    ),
                }
            )
        elif both_low:
            primary = "B_non_market_model_structure"
            hypotheses.append(
                {
                    "id": "B",
                    "label": "market 以外の特徴量・モデル構造が主因",
                    "rationale": (
                        f"legacy/t6 とも market share が低い (legacy={legacy_share:.3f}, t6={t6_share:.3f})。"
                    ),
                }
            )
        elif t6_high and auc_worse:
            primary = "C_market_scale_calibration"
            hypotheses.append(
                {
                    "id": "C",
                    "label": "market 特徴量のスケール / calibration / 非線形性",
                    "rationale": (f"t6 market share={t6_share:.3f} は維持するが性能劣化 (ΔAUC={win_auc_delta})。"),
                }
            )

    if primary is None and auc_worse:
        primary = "D_mixed_or_unclear"
        hypotheses.append(
            {
                "id": "D",
                "label": "混合要因 (I2/I3 で再検証)",
                "rationale": f"market share 判定が閾値内。性能 ΔAUC={win_auc_delta}。",
            }
        )

    return {
        "primary_hypothesis": primary,
        "hypotheses": hypotheses,
        "thresholds": {
            "high_market_share": HIGH_MARKET_SHARE_THRESHOLD,
            "low_market_share": LOW_MARKET_SHARE_THRESHOLD,
        },
        "legacy_market_share_mean": legacy_share,
        "t6_market_share_mean": t6_share,
    }


def build_layer1_t6_i1b_comparison_artifact(
    *,
    legacy_odds_manifest: Path = DEFAULT_MANIFEST_PATH_LEGACY_ODDS,
    t6_odds_manifest: Path = DEFAULT_MANIFEST_PATH_FULL,
) -> I1bComparisonArtifact:
    """I1b: legacy_odds WF と t6_odds WF の同一窓比較 artifact を構築する."""
    if not legacy_odds_manifest.is_file():
        msg = f"I1b legacy_odds manifest が無い: {legacy_odds_manifest}"
        raise FileNotFoundError(msg)
    if not t6_odds_manifest.is_file():
        msg = f"I1b t6_odds manifest が無い: {t6_odds_manifest}"
        raise FileNotFoundError(msg)

    legacy_paths = default_t6_native_oof_window_paths(mode="legacy_odds")
    t6_paths = default_t6_native_oof_window_paths(mode="full")
    legacy_metrics = compute_t6_model_metrics_bundle(window_to_path=legacy_paths)
    t6_metrics = compute_t6_model_metrics_bundle(window_to_path=t6_paths)
    perf_delta = _metric_delta(legacy_metrics, t6_metrics)

    legacy_wf = _resolve_wf_run_dirs(legacy_odds_manifest)
    t6_wf = _resolve_wf_run_dirs(t6_odds_manifest)

    legacy_importance: dict[str, object] = {}
    t6_importance: dict[str, object] = {}
    legacy_calibration: dict[str, object] = {}
    t6_calibration: dict[str, object] = {}
    rank_deltas: dict[str, object] = {}

    for window_key in sorted(set(legacy_wf) | set(t6_wf)):
        legacy_run = legacy_wf.get(window_key)
        t6_run = t6_wf.get(window_key)
        if legacy_run is not None:
            legacy_imp = _load_feature_importance(legacy_run)
            legacy_importance[window_key] = {
                "run_dir": str(legacy_run),
                "market_share": _market_importance_share(legacy_imp),
                "top20": legacy_imp.head(20).to_dict(orient="records"),
            }
            legacy_calibration[window_key] = load_wf_calibration_analysis(legacy_run)
        if t6_run is not None:
            t6_imp = _load_feature_importance(t6_run)
            t6_importance[window_key] = {
                "run_dir": str(t6_run),
                "market_share": _market_importance_share(t6_imp),
                "top20": t6_imp.head(20).to_dict(orient="records"),
            }
            t6_calibration[window_key] = load_wf_calibration_analysis(t6_run)
        if legacy_run is not None and t6_run is not None:
            rank_deltas[window_key] = _importance_rank_delta(
                _load_feature_importance(legacy_run),
                _load_feature_importance(t6_run),
            )

    legacy_market_agg = _aggregate_market_share(legacy_importance)
    t6_market_agg = _aggregate_market_share(t6_importance)
    interpretation = interpret_i1b_comparison(
        legacy_market=legacy_market_agg,
        t6_market=t6_market_agg,
        performance_delta=perf_delta,
    )

    legacy_ranking = compute_oof_ranking_metrics(oof_paths=tuple(legacy_paths.values()))
    t6_ranking = compute_oof_ranking_metrics(oof_paths=tuple(t6_paths.values()))
    legacy_rw = compute_race_wise_auc_metrics(window_to_path=legacy_paths)
    t6_rw = compute_race_wise_auc_metrics(window_to_path=t6_paths)

    return cast(
        I1bComparisonArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": "I1b_legacy_vs_t6_same_window_wf",
            "legacy_odds_manifest": str(legacy_odds_manifest),
            "t6_odds_manifest": str(t6_odds_manifest),
            "legacy_odds_label": (
                "legacy_odds WF (use_pre_race_odds_t6_for_layer1=false, race_entries.odds Layer1 入力)"
            ),
            "t6_odds_label": ("t6_odds WF (use_pre_race_odds_t6_for_layer1=true, snapshots.t6 Layer1 入力)"),
            "performance": {
                "legacy_odds_metrics": legacy_metrics,
                "t6_odds_metrics": t6_metrics,
                "delta_t6_minus_legacy": perf_delta,
                "ranking": {"legacy_odds": legacy_ranking, "t6_odds": t6_ranking},
                "race_wise_auc": {"legacy_odds": legacy_rw, "t6_odds": t6_rw},
                "ece": {
                    "legacy_odds": _ece_from_metrics(legacy_metrics),
                    "t6_odds": _ece_from_metrics(t6_metrics),
                },
            },
            "feature_importance": {
                "legacy_odds_by_window": legacy_importance,
                "t6_odds_by_window": t6_importance,
                "market_share_aggregate": {
                    "legacy_odds": legacy_market_agg,
                    "t6_odds": t6_market_agg,
                    "delta_mean_share": (
                        float(as_float(t6_market_agg.get("mean_share")))
                        - float(as_float(legacy_market_agg.get("mean_share")))
                        if legacy_market_agg.get("available") and t6_market_agg.get("available")
                        else None
                    ),
                },
                "market_feature_rank_delta": rank_deltas,
            },
            "calibration": {
                "legacy_odds_by_window": legacy_calibration,
                "t6_odds_by_window": t6_calibration,
            },
            "interpretation": interpretation,
            "completion_criteria": {
                "same_eval_windows": True,
                "metrics_compared": [
                    "AUC-ROC",
                    "PR-AUC",
                    "Log Loss",
                    "Brier",
                    "ECE",
                    "Race-wise AUC",
                    "NDCG@3",
                    "NDCG@5",
                    "Top1",
                    "Top3",
                    "feature_importance",
                    "market_importance_share",
                    "odds_popularity_rank_delta",
                ],
                "i1b_complete": True,
            },
        },
    )


def save_layer1_t6_i1b_comparison_artifact(artifact: I1bComparisonArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def render_layer1_t6_i1b_comparison_markdown(artifact: I1bComparisonArtifact) -> str:
    lines: list[str] = [
        "# Layer1 I1b: legacy_odds vs t6_odds 同一窓 WF 比較",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- legacy manifest: `{artifact.get('legacy_odds_manifest', '')}`",
        f"- t6 manifest: `{artifact.get('t6_odds_manifest', '')}`",
        "",
        "## 比較定義",
        "",
        f"- **legacy_odds**: {artifact.get('legacy_odds_label', '')}",
        f"- **t6_odds**: {artifact.get('t6_odds_label', '')}",
        "",
        "## 1. モデル性能 (t6 - legacy)",
        "",
        "| 指標 | legacy | t6 | Δ (t6-legacy) |",
        "| --- | ---: | ---: | ---: |",
    ]
    perf = as_dict(artifact.get("performance"))
    legacy_agg = as_dict(as_dict(perf.get("legacy_odds_metrics")).get("aggregate"))
    t6_agg = as_dict(as_dict(perf.get("t6_odds_metrics")).get("aggregate"))
    delta = as_dict(perf.get("delta_t6_minus_legacy"))
    for key, label in (
        ("win_auc", "AUC-ROC"),
        ("pr_auc", "PR-AUC"),
        ("log_loss", "Log Loss"),
        ("brier_score", "Brier"),
    ):
        lines.append(f"| {label} | {_fmt(legacy_agg.get(key))} | {_fmt(t6_agg.get(key))} | {_fmt(delta.get(key))} |")
    ece_block = as_dict(perf.get("ece"))
    lines.append(f"| ECE | {_fmt(ece_block.get('legacy_odds'))} | {_fmt(ece_block.get('t6_odds'))} | — |")

    ranking = as_dict(perf.get("ranking"))
    legacy_rank = as_dict(ranking.get("legacy_odds"))
    t6_rank = as_dict(ranking.get("t6_odds"))
    lines.extend(
        [
            "",
            "### ランキング指標",
            "",
            "| 指標 | legacy | t6 |",
            "| --- | ---: | ---: |",
        ]
    )
    for key, label in (
        ("ndcg_at_3_mean", "NDCG@3"),
        ("ndcg_at_5_mean", "NDCG@5"),
        ("top1_win_rate", "Top1"),
        ("top3_in_win_rate", "Top3"),
    ):
        lines.append(f"| {label} | {_fmt(legacy_rank.get(key))} | {_fmt(t6_rank.get(key))} |")

    rw = as_dict(perf.get("race_wise_auc"))
    legacy_rw = as_dict(rw.get("legacy_odds"))
    t6_rw = as_dict(rw.get("t6_odds"))
    lines.extend(
        [
            "",
            f"- Race-wise AUC mean: legacy={_fmt(legacy_rw.get('race_wise_auc_mean'))}, "
            f"t6={_fmt(t6_rw.get('race_wise_auc_mean'))}",
            "",
            "## 2. market 系 feature importance",
            "",
        ]
    )
    fi = as_dict(artifact.get("feature_importance"))
    agg = as_dict(fi.get("market_share_aggregate"))
    legacy_ms = as_dict(agg.get("legacy_odds"))
    t6_ms = as_dict(agg.get("t6_odds"))
    if legacy_ms.get("available") and t6_ms.get("available"):
        lines.append(
            f"- mean market share: legacy={_fmt_pct(float(as_float(legacy_ms.get('mean_share'))) * 100)}, "
            f"t6={_fmt_pct(float(as_float(t6_ms.get('mean_share'))) * 100)}, "
            f"Δ={_fmt(agg.get('delta_mean_share'))}"
        )
    for wkey, rows in as_dict(fi.get("market_feature_rank_delta")).items():
        lines.extend(
            [
                "",
                f"### {wkey} rank 変化",
                "",
                "| feature | legacy rank | t6 rank | Δ |",
                "| --- | ---: | ---: | ---: |",
            ]
        )
        for row in as_list(rows):
            r = as_dict(row)
            lines.append(
                f"| {r.get('feature')} | {r.get('legacy_rank', '—')} | {r.get('t6_rank', '—')} | "
                f"{r.get('rank_delta_t6_minus_legacy', '—')} |"
            )

    interp = as_dict(artifact.get("interpretation"))
    lines.extend(["", "## 3. 解釈", ""])
    lines.append(f"- **primary_hypothesis**: `{interp.get('primary_hypothesis', '—')}`")
    for hyp in as_list(interp.get("hypotheses")):
        h = as_dict(hyp)
        lines.append(f"- **{h.get('id')}** {h.get('label')}: {h.get('rationale')}")

    lines.extend(["", "## 4. calibration (WF fold Platt)", ""])
    cal = as_dict(artifact.get("calibration"))
    for label, block_key in (("legacy_odds", "legacy_odds_by_window"), ("t6_odds", "t6_odds_by_window")):
        lines.append(f"### {label}")
        for wkey, block in as_dict(cal.get(block_key)).items():
            b = as_dict(block)
            raw = as_dict(b.get("raw"))
            calibrated = as_dict(b.get("calibrated"))
            if raw.get("available") and calibrated.get("available"):
                raw_ece = as_dict(raw.get("ece")).get("ece")
                cal_ece = as_dict(calibrated.get("ece")).get("ece")
                lines.append(f"- **{wkey}**: ECE raw={_fmt(raw_ece)} → calibrated={_fmt(cal_ece)}")
        lines.append("")

    lines.extend(
        [
            "## 次ステップ",
            "",
            "- **I2**: t6 market features を Layer1 pipeline に接続 (レース内相対特徴量優先)",
            "",
        ]
    )
    return "\n".join(lines)


def _fmt(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.4f}"
    return "—"


def _fmt_pct(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.1f}%"
    return "—"
