"""Phase I1: Layer1 t6 モデル診断 (legacy vs t6 Layer1)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog
from sklearn.metrics import roc_auc_score

from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
from vanguard.analysis.layer1_feature_manifest_audit import (
    ODDS_MARKET_FEATURE_NAMES,
    build_layer1_window_manifest,
)
from vanguard.analysis.layer1_t6_calibration import load_wf_calibration_analysis
from vanguard.analysis.layer1_t6_diagnostic_helpers import (
    load_feature_importance as _load_feature_importance,
)
from vanguard.analysis.layer1_t6_diagnostic_helpers import (
    market_importance_share as _market_importance_share,
)
from vanguard.analysis.layer1_t6_diagnostic_helpers import (
    metric_delta as _metric_delta,
)
from vanguard.analysis.layer1_t6_market_features import (
    LEGACY_MARKET_FEATURE_NAMES,
    T6_MARKET_FEATURE_SPECS,
    T6_NATIVE_MARKET_FEATURE_NAMES,
    summarize_t6_odds_scale,
)
from vanguard.analysis.layer1_t6_odds_drift import analyze_odds_drift
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH_FULL,
    DEFAULT_MANIFEST_PATH_LEGACY_ODDS,
    DEFAULT_T6_NATIVE_WF_CONFIGS,
    default_t6_native_oof_window_paths,
)
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _load_oof_predictions
from vanguard.analysis.standard_v3_backtest_review import compute_race_wise_auc_metrics
from vanguard.analysis.standard_v31_t6_native_failure_analysis import compute_t6_model_metrics_bundle

logger = structlog.get_logger()

APPROACH = "layer1_t6_model_diagnostic"
APPROACH_VERSION = "layer1_t6_model_diagnostic_v1"

DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_model_diagnostic_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_model_diagnostic_20260603.md")
DEFAULT_FAILURE_JSON = Path("artifacts/monitoring/standard_v31_t6_native_failure_analysis_20260603.json")


class Layer1DiagnosticArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    phase_h_reference: str
    prohibition: list[str]
    i0_verdict: str
    model_comparison: dict[str, object]
    feature_importance: dict[str, object]
    pred_distribution: dict[str, object]
    band_accuracy: dict[str, object]
    calibration: dict[str, object]
    odds_scale: dict[str, object]
    odds_drift: dict[str, object]
    i2_feature_specs: list[dict[str, object]]
    i2_native_feature_names: list[str]
    i1b_comparison: dict[str, object]
    next_steps: dict[str, object]


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _pred_distribution_summary(df: pd.DataFrame, *, proba_col: str = "pred_proba") -> dict[str, object]:
    p = pd.to_numeric(df[proba_col], errors="coerce").dropna()
    if p.empty:
        return {"available": False}
    return {
        "available": True,
        "n_rows": len(p),
        "mean": float(p.mean()),
        "median": float(p.median()),
        "p10": float(p.quantile(0.10)),
        "p90": float(p.quantile(0.90)),
        "share_above_0_15": float((p >= 0.15).mean()),
        "share_above_0_25": float((p >= 0.25).mean()),
    }


def _merged_legacy_t6_pred_delta(
    *,
    g1_paths: dict[str, Path],
    g2_paths: dict[str, Path],
) -> dict[str, object]:
    frames: list[pd.DataFrame] = []
    for window_key in g1_paths:
        g1_path = g1_paths[window_key]
        g2_path = g2_paths.get(window_key)
        if g2_path is None or not g2_path.is_file() or not g1_path.is_file():
            continue
        g1 = _load_oof_predictions(g1_path)[["race_id", "horse_number", "pred_proba"]].rename(
            columns={"pred_proba": "pred_proba_legacy"}
        )
        g2 = _load_oof_predictions(g2_path)[["race_id", "horse_number", "pred_proba"]].rename(
            columns={"pred_proba": "pred_proba_t6"}
        )
        merged = g1.merge(g2, on=["race_id", "horse_number"], how="inner")
        merged["window"] = window_key
        merged["delta_t6_minus_legacy"] = merged["pred_proba_t6"] - merged["pred_proba_legacy"]
        frames.append(merged)
    if not frames:
        return {"available": False}
    pool = pd.concat(frames, ignore_index=True)
    return {
        "available": True,
        "n_rows": len(pool),
        "mean_delta": float(pool["delta_t6_minus_legacy"].mean()),
        "median_delta": float(pool["delta_t6_minus_legacy"].median()),
        "legacy_distribution": _pred_distribution_summary(pool, proba_col="pred_proba_legacy"),
        "t6_distribution": _pred_distribution_summary(pool, proba_col="pred_proba_t6"),
        "by_window": [
            {
                "window": str(wkey),
                "mean_delta": float(grp["delta_t6_minus_legacy"].mean()),
                "n_rows": len(grp),
            }
            for wkey, grp in pool.groupby("window", observed=True)
        ],
    }


def _band_accuracy(oof: pd.DataFrame, *, label: str) -> dict[str, object]:
    work = oof.copy()
    work["target_win"] = pd.to_numeric(work["target_win"], errors="coerce").fillna(0).astype(int)
    work["pred_proba"] = pd.to_numeric(work["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    odds_col = PRE_RACE_ODDS_T6_COLUMN if PRE_RACE_ODDS_T6_COLUMN in work.columns else "_purchase_odds"
    if odds_col not in work.columns and "odds" in work.columns:
        odds_col = "odds"
    if odds_col not in work.columns:
        return {"available": False, "label": label}
    work["odds_val"] = pd.to_numeric(work[odds_col], errors="coerce")
    work = work[work["odds_val"] > 0]
    work["odds_band"] = work["odds_val"].map(lambda v: _assign_odds_band(float(v)))
    odds_rows: list[dict[str, object]] = []
    for band, grp in work.groupby("odds_band", observed=True):
        y = grp["target_win"]
        p = grp["pred_proba"]
        auc = float(roc_auc_score(y, p)) if y.nunique() >= 2 else None
        odds_rows.append(
            {
                "band": str(band),
                "n_rows": len(grp),
                "win_rate": float(y.mean()),
                "mean_pred": float(p.mean()),
                "calibration_gap": float(y.mean() - p.mean()),
                "auc": auc,
            }
        )
    pop_rows: list[dict[str, object]] = []
    pop_col = "pre_race_popularity_t6" if "pre_race_popularity_t6" in work.columns else "popularity"
    if pop_col in work.columns:
        work["pop_band"] = pd.cut(
            pd.to_numeric(work[pop_col], errors="coerce"),
            bins=[0, 3, 6, 9, 18],
            labels=["1-3", "4-6", "7-9", "10+"],
            include_lowest=True,
        ).astype(str)
        for band, grp in work.groupby("pop_band", observed=True):
            y = grp["target_win"]
            p = grp["pred_proba"]
            auc = float(roc_auc_score(y, p)) if y.nunique() >= 2 else None
            pop_rows.append(
                {
                    "band": str(band),
                    "n_rows": len(grp),
                    "win_rate": float(y.mean()),
                    "mean_pred": float(p.mean()),
                    "calibration_gap": float(y.mean() - p.mean()),
                    "auc": auc,
                }
            )
    return {
        "available": True,
        "label": label,
        "by_odds_band": odds_rows,
        "by_popularity_band": pop_rows,
    }


def _resolve_wf_run_dirs(manifest_path: Path = DEFAULT_MANIFEST_PATH_FULL) -> dict[str, Path]:
    doc = _load_json(manifest_path)
    out: dict[str, Path] = {}
    for row in as_list(doc.get("windows")):
        item = as_dict(row)
        key = str(item.get("window_key", ""))
        run_dir = item.get("wf_run_dir")
        if key and isinstance(run_dir, str):
            out[key] = Path(run_dir)
    return out


def _load_t6_oof_pool(window_to_path: dict[str, Path]) -> pd.DataFrame:
    frames = [_load_oof_predictions(p) for p in window_to_path.values() if p.is_file()]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def build_layer1_t6_model_diagnostic_artifact(
    *,
    failure_analysis_json: Path = DEFAULT_FAILURE_JSON,
    full_manifest_json: Path = DEFAULT_MANIFEST_PATH_FULL,
    legacy_odds_manifest_json: Path = DEFAULT_MANIFEST_PATH_LEGACY_ODDS,
    include_i1b: bool = True,
) -> Layer1DiagnosticArtifact:
    """Phase I1 診断 artifact を構築する."""
    g1_paths = default_t6_native_oof_window_paths(mode="short")
    g2_paths = default_t6_native_oof_window_paths(mode="full")
    wf_dirs = _resolve_wf_run_dirs(full_manifest_json)

    g1_metrics = compute_t6_model_metrics_bundle(window_to_path=g1_paths)
    g2_metrics = compute_t6_model_metrics_bundle(window_to_path=g2_paths)
    g1_ranking = compute_oof_ranking_metrics(oof_paths=tuple(g1_paths.values()))
    g2_ranking = compute_oof_ranking_metrics(oof_paths=tuple(g2_paths.values()))
    g1_rw = compute_race_wise_auc_metrics(window_to_path=g1_paths)
    g2_rw = compute_race_wise_auc_metrics(window_to_path=g2_paths)

    importance_blocks: dict[str, object] = {}
    calibration_blocks: dict[str, object] = {}
    for window_key, run_dir in wf_dirs.items():
        imp = _load_feature_importance(run_dir)
        importance_blocks[window_key] = {
            "run_dir": str(run_dir),
            "market_share": _market_importance_share(imp),
            "top20": imp.head(20).to_dict(orient="records"),
        }
        calibration_blocks[window_key] = load_wf_calibration_analysis(run_dir)

    oof_pool = _load_t6_oof_pool(g2_paths)
    odds_scale = summarize_t6_odds_scale(oof_pool) if not oof_pool.empty else {"available": False}
    odds_drift = analyze_odds_drift(oof_pool) if not oof_pool.empty else {"available": False}
    pred_delta = _merged_legacy_t6_pred_delta(g1_paths=g1_paths, g2_paths=g2_paths)

    t6_manifests = [
        build_layer1_window_manifest(window=k, config_path=v) for k, v in DEFAULT_T6_NATIVE_WF_CONFIGS.items()
    ]

    i1b_block: dict[str, object] = {"available": False, "reason": "manifest_missing"}
    next_steps = {
        "I1b": "legacy_odds 同一窓 WF を実行し feature importance delta を確定",
        "I2": "build_t6_market_features を Layer1 feature pipeline に接続",
        "I3": "race-wise / odds-band calibration を WF 後段に追加",
        "I4": "expected_settlement_odds を EV 試算候補として検証 (BT 禁止)",
        "I5": "再設計 Layer1 OOF 凍結後に 4 preset 再 BT",
    }
    if include_i1b and legacy_odds_manifest_json.is_file():
        from vanguard.analysis.layer1_t6_i1b_comparison import build_layer1_t6_i1b_comparison_artifact

        i1b_artifact = build_layer1_t6_i1b_comparison_artifact(
            legacy_odds_manifest=legacy_odds_manifest_json,
            t6_odds_manifest=full_manifest_json,
        )
        i1b_block = {"available": True, "artifact": i1b_artifact}
        next_steps = {
            "I1b": "完了 — legacy_odds vs t6_odds 同一窓 WF 比較確定",
            "I2": "build_t6_market_features を Layer1 feature pipeline に接続 (レース内相対優先)",
            "I3": "Platt 以外含む calibration 候補を横並び比較",
            "I4": "expected_settlement_odds を EV 診断候補として検証 (BT 禁止)",
            "I5": "再設計 Layer1 OOF 凍結後に 4 preset 再 BT",
        }

    return cast(
        Layer1DiagnosticArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": "I1_layer1_t6_model_diagnostic",
            "phase_h_reference": str(failure_analysis_json),
            "prohibition": [
                "D6_t6 gate 再チューニング",
                "EV 帯閾値再探索",
                "券種調整",
                "adoption / freeze / shadow run / 本番投入",
            ],
            "i0_verdict": "D6_t6 再設計は保留。Layer1 t6 モデル再設計 (Phase I) を優先する。",
            "model_comparison": {
                "g1_short_label": "legacy pred_proba + t6 purchase odds (G1-short OOF)",
                "g2_full_label": "Layer1 t6-native WF pred_proba (G2-full OOF)",
                "g1_metrics": g1_metrics,
                "g2_metrics": g2_metrics,
                "delta": _metric_delta(g1_metrics, g2_metrics),
                "ranking": {"g1_short": g1_ranking, "g2_full": g2_ranking},
                "race_wise_auc": {"g1_short": g1_rw, "g2_full": g2_rw},
                "pred_proba_delta": pred_delta,
            },
            "feature_importance": {
                "legacy_note": (
                    "G1-short pred_proba は legacy WF 複数ソース結合。"
                    "I1b (legacy_odds 同一窓 WF) が利用可能な場合は i1b_comparison を正本とする。"
                ),
                "t6_by_window": importance_blocks,
                "legacy_market_features": list(LEGACY_MARKET_FEATURE_NAMES),
                "market_features_in_manifest": sorted(ODDS_MARKET_FEATURE_NAMES),
            },
            "pred_distribution": pred_delta,
            "band_accuracy": {
                "g1_short": _band_accuracy(_load_t6_oof_pool(g1_paths), label="G1-short"),
                "g2_full": _band_accuracy(oof_pool, label="G2-full"),
            },
            "calibration": {
                "wf_by_window": calibration_blocks,
                "pipeline_target": [
                    "raw pred_proba",
                    "race-wise calibration",
                    "odds-band calibration",
                    "EV calibration",
                    "strategy BT",
                ],
            },
            "odds_scale": odds_scale,
            "odds_drift": odds_drift,
            "layer1_manifest": t6_manifests,
            "i2_feature_specs": list(T6_MARKET_FEATURE_SPECS),
            "i2_native_feature_names": list(T6_NATIVE_MARKET_FEATURE_NAMES),
            "i1b_comparison": i1b_block,
            "next_steps": next_steps,
        },
    )


def save_layer1_t6_model_diagnostic_artifact(artifact: Layer1DiagnosticArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def render_layer1_t6_model_diagnostic_markdown(artifact: Layer1DiagnosticArtifact) -> str:
    lines: list[str] = [
        "# Layer1 t6 モデル診断 (Phase I1)",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- approach: `{artifact.get('approach', '')}` / `{artifact.get('approach_version', '')}`",
        f"- Phase H 参照: `{artifact.get('phase_h_reference', '')}`",
        "",
        "## I0 判定",
        "",
        str(artifact.get("i0_verdict", "")),
        "",
        "## 1. legacy vs t6 モデル性能",
        "",
    ]
    mc = as_dict(artifact.get("model_comparison"))
    delta = as_dict(mc.get("delta"))
    lines.append("| 指標 | G1→G2 Δ |")
    lines.append("| --- | ---: |")
    for key, label in (
        ("win_auc", "AUC-ROC"),
        ("pr_auc", "PR-AUC"),
        ("log_loss", "Log Loss"),
        ("brier_score", "Brier"),
    ):
        lines.append(f"| {label} | {_fmt(delta.get(key))} |")

    pred_delta = as_dict(mc.get("pred_proba_delta"))
    if pred_delta.get("available"):
        lines.extend(
            [
                "",
                f"- pred_proba Δ (t6 - legacy): mean={_fmt(pred_delta.get('mean_delta'))}, "
                f"median={_fmt(pred_delta.get('median_delta'))}, n={pred_delta.get('n_rows')}",
            ]
        )

    lines.extend(["", "## 2. 特徴量重要度 (t6 eval WF)", ""])
    fi = as_dict(artifact.get("feature_importance"))
    lines.append(str(fi.get("legacy_note", "")))
    i1b = as_dict(artifact.get("i1b_comparison"))
    if i1b.get("available"):
        i1b_art = as_dict(i1b.get("artifact"))
        interp = as_dict(i1b_art.get("interpretation"))
        ms_agg = as_dict(as_dict(i1b_art.get("feature_importance")).get("market_share_aggregate"))
        legacy_ms = as_dict(ms_agg.get("legacy_odds"))
        t6_ms = as_dict(ms_agg.get("t6_odds"))
        lines.extend(
            [
                "",
                "### I1b legacy_odds vs t6_odds (同一窓 WF)",
                "",
                f"- primary_hypothesis: `{interp.get('primary_hypothesis', '—')}`",
            ]
        )
        if legacy_ms.get("available") and t6_ms.get("available"):
            lines.append(
                "- mean market importance share: "
                f"legacy={_fmt_pct(float(as_float(legacy_ms.get('mean_share'))) * 100)}, "
                f"t6={_fmt_pct(float(as_float(t6_ms.get('mean_share'))) * 100)}, "
                f"Δ={_fmt(ms_agg.get('delta_mean_share'))}"
            )
        perf = as_dict(i1b_art.get("performance"))
        delta = as_dict(perf.get("delta_t6_minus_legacy"))
        lines.append(
            f"- 性能 Δ (t6-legacy): AUC={_fmt(delta.get('win_auc'))}, "
            f"PR-AUC={_fmt(delta.get('pr_auc'))}, LogLoss={_fmt(delta.get('log_loss'))}"
        )
    for wkey, block in as_dict(fi.get("t6_by_window")).items():
        b = as_dict(block)
        share = as_dict(b.get("market_share"))
        if share.get("available"):
            pct = as_float(share.get("market_feature_share")) * 100.0
            lines.append(f"- **{wkey}**: market 系 importance シェア {_fmt_pct(pct)}")

    lines.extend(["", "## 3. t6 odds スケール", ""])
    scale = as_dict(artifact.get("odds_scale"))
    if scale.get("available"):
        lines.append(f"- median t6 odds: {_fmt(scale.get('median'))}")
        settle = as_dict(scale.get("settlement_over_t6"))
        if settle:
            lines.append(f"- settlement/t6 median: {_fmt(settle.get('median'))}")

    lines.extend(["", "## 4. calibration (WF predictions)", ""])
    for wkey, block in as_dict(as_dict(artifact.get("calibration")).get("wf_by_window")).items():
        b = as_dict(block)
        raw = as_dict(b.get("raw"))
        calib = as_dict(b.get("calibrated"))
        if raw.get("available") and calib.get("available"):
            raw_ece = as_dict(raw.get("ece")).get("ece")
            cal_ece = as_dict(calib.get("ece")).get("ece")
            lines.append(f"- **{wkey}**: ECE raw={_fmt(raw_ece)} → calibrated={_fmt(cal_ece)}")

    lines.extend(["", "## 5. odds drift 回帰 (I4)", ""])
    reg = as_dict(as_dict(artifact.get("odds_drift")).get("global_regression"))
    if reg.get("available"):
        lines.append(
            f"- log(settle) ~ log(t6): slope={_fmt(reg.get('slope'))}, median_ratio={_fmt(reg.get('median_ratio'))}"
        )

    lines.extend(["", "## 6. オッズ帯別精度 (G2-full)", ""])
    g2_ba = as_dict(as_dict(artifact.get("band_accuracy")).get("g2_full"))
    lines.append("| 帯 | n | win_rate | mean_pred | gap | AUC |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for row in as_list(g2_ba.get("by_odds_band")):
        r = as_dict(row)
        wr = as_float(r.get("win_rate")) * 100.0
        lines.append(
            f"| {r.get('band')} | {r.get('n_rows')} | {_fmt_pct(wr)} | "
            f"{_fmt(r.get('mean_pred'))} | {_fmt(r.get('calibration_gap'))} | {_fmt(r.get('auc'))} |"
        )

    lines.extend(["", "## I2 再設計候補 (抜粋)", ""])
    for spec in as_list(artifact.get("i2_feature_specs"))[:8]:
        s = as_dict(spec)
        lines.append(f"- `{s.get('name')}`: {s.get('description')}")

    lines.extend(["", "## 次ステップ", ""])
    for key, action in as_dict(artifact.get("next_steps")).items():
        lines.append(f"- **{key}**: {action}")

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
