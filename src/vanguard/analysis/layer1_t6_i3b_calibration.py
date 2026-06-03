"""Phase I3b: calibration 本検証 (leave-one-window-out, リークなし)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from vanguard.analysis.layer1_t6_i3_calibration import (
    I3_SOURCE_LABELS,
    I3OofSource,
    _apply_band_scales,
    _clip_proba,
    _fit_band_scales,
    _logit,
    _odds_band_series,
    _popularity_band_series,
    _race_wise_normalize,
    _run_reference_backtest,
    _sigmoid,
    compute_i3_method_metrics,
    load_i3_calibration_pool,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list

APPROACH = "layer1_t6_i3b_calibration"
APPROACH_VERSION = "layer1_t6_i3b_calibration_v1"

DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_i3b_calibration_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_i3b_calibration_20260603.md")
DEFAULT_CALIBRATED_OOF_ROOT_I3B = Path("artifacts/baseline_t6_native/i3b_calibrated")

EVAL_WINDOWS: tuple[str, ...] = ("eval_2025H2", "eval_2026H1")
PRIMARY_OOF_SOURCE: I3OofSource = "i2_0"
REFERENCE_OOF_SOURCE: I3OofSource = "i2_2"
RAW_D6_ROI_BASELINE = 0.842

I3bCalibrationMethodId = Literal[
    "c0_raw",
    "c1_platt",
    "c2n_isotonic",
    "c3_beta",
    "c4_race_wise",
    "c7_race_wise_odds_band",
    "c8_race_wise_popularity_band",
]

I3B_METHODS: tuple[I3bCalibrationMethodId, ...] = (
    "c0_raw",
    "c1_platt",
    "c2n_isotonic",
    "c3_beta",
    "c4_race_wise",
    "c7_race_wise_odds_band",
    "c8_race_wise_popularity_band",
)

I3B_METHOD_LABELS: dict[I3bCalibrationMethodId, str] = {
    "c0_raw": "raw (暫定本命)",
    "c1_platt": "Platt (WF fold 内・廃止候補)",
    "c2n_isotonic": "nested isotonic (LOO window holdout)",
    "c3_beta": "beta calibration (LOO window holdout)",
    "c4_race_wise": "race-wise normalization",
    "c7_race_wise_odds_band": "race-wise + odds-band (LOO fit)",
    "c8_race_wise_popularity_band": "race-wise + popularity-band (LOO fit)",
}


class I3bCalibrationArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    calibration_protocol: str
    primary_source: str
    reference_source: str
    methods: list[str]
    method_labels: dict[str, str]
    results: dict[str, object]
    adoption: dict[str, object]
    backtest: dict[str, object]
    prohibition: list[str]


def _fit_pool_for_target(pool: pd.DataFrame, target_window: str) -> pd.DataFrame:
    """評価窓 target_window 以外の eval 窓のみを calibrator fit に使う."""
    return pool[(pool["window"] != target_window) & pool["window"].isin(EVAL_WINDOWS)].copy()


def _apply_isotonic_holdout(fit_pool: pd.DataFrame, target_raw: np.ndarray) -> np.ndarray:
    fit_raw = _clip_proba(fit_pool["pred_proba_raw"].to_numpy())
    fit_y = pd.to_numeric(fit_pool["target_win"], errors="coerce").fillna(0).astype(int).to_numpy()
    iso = IsotonicRegression(out_of_bounds="clip")
    iso.fit(fit_raw, fit_y)
    return _clip_proba(iso.predict(target_raw))


def _apply_beta_holdout(fit_pool: pd.DataFrame, target_raw: np.ndarray) -> np.ndarray:
    fit_raw = _clip_proba(fit_pool["pred_proba_raw"].to_numpy())
    fit_y = pd.to_numeric(fit_pool["target_win"], errors="coerce").fillna(0).astype(int).to_numpy()
    fit_logit = _logit(fit_raw).reshape(-1, 1)
    lr = LogisticRegression(max_iter=1000)
    lr.fit(fit_logit, fit_y)
    target_logit = _logit(target_raw).reshape(-1, 1)
    return _clip_proba(_sigmoid(lr.decision_function(target_logit)))


def _apply_band_holdout(
    fit_pool: pd.DataFrame,
    target_pool: pd.DataFrame,
    *,
    band_kind: Literal["odds", "popularity"],
    race_wise_first: bool,
) -> np.ndarray:
    fit_raw = _clip_proba(fit_pool["pred_proba_raw"].to_numpy())
    fit_y = pd.to_numeric(fit_pool["target_win"], errors="coerce").fillna(0).astype(int).to_numpy()
    target_raw = _clip_proba(target_pool["pred_proba_raw"].to_numpy())

    if race_wise_first:
        fit_proba = _race_wise_normalize(fit_raw, fit_pool["race_id"])
        target_proba = _race_wise_normalize(target_raw, target_pool["race_id"])
    else:
        fit_proba = fit_raw
        target_proba = target_raw

    if band_kind == "odds":
        fit_bands = _odds_band_series(fit_pool)
        target_bands = _odds_band_series(target_pool)
    else:
        fit_bands = _popularity_band_series(fit_pool)
        target_bands = _popularity_band_series(target_pool)

    scales = _fit_band_scales(fit_proba, fit_bands, fit_y)
    return _apply_band_scales(target_proba, target_bands, scales)


def write_i3b_calibrated_oof_windows(
    pool: pd.DataFrame,
    proba: np.ndarray,
    *,
    source: I3OofSource,
    method_id: str,
    output_root: Path = DEFAULT_CALIBRATED_OOF_ROOT_I3B,
) -> dict[str, Path]:
    """I3b calibration 適用後 OOF を window 別 CSV に書き出す (BT 用)."""
    out_dir = output_root / source / method_id
    out_dir.mkdir(parents=True, exist_ok=True)
    work = pool.copy()
    work["pred_proba"] = proba
    paths: dict[str, Path] = {}
    for window_label, grp in work.groupby("window", observed=True):
        key = str(window_label)
        path = out_dir / f"oof_predictions_{key}.csv"
        drop_cols = ["pred_proba_raw", "pred_proba_platt", "oof_source"]
        grp.drop(columns=drop_cols, errors="ignore").to_csv(path, index=False)
        paths[key] = path
    return paths


def apply_i3b_holdout_calibration(pool: pd.DataFrame, method_id: I3bCalibrationMethodId) -> np.ndarray:
    """leave-one-eval-window-out で calibration を適用する (fit に同一窓を使わない)."""
    out = np.zeros(len(pool), dtype=float)
    for target_window in EVAL_WINDOWS:
        target_mask = pool["window"] == target_window
        if not target_mask.any():
            continue
        target_pool = pool.loc[target_mask]
        target_raw = _clip_proba(target_pool["pred_proba_raw"].to_numpy())

        if method_id == "c0_raw":
            calibrated = target_raw
        elif method_id == "c1_platt":
            calibrated = _clip_proba(target_pool["pred_proba_platt"].to_numpy())
        elif method_id in ("c2n_isotonic", "c3_beta", "c7_race_wise_odds_band", "c8_race_wise_popularity_band"):
            fit_pool = _fit_pool_for_target(pool, target_window)
            if fit_pool.empty:
                msg = f"calibrator fit 用プールが空: target={target_window}"
                raise ValueError(msg)
            if method_id == "c2n_isotonic":
                calibrated = _apply_isotonic_holdout(fit_pool, target_raw)
            elif method_id == "c3_beta":
                calibrated = _apply_beta_holdout(fit_pool, target_raw)
            elif method_id == "c7_race_wise_odds_band":
                calibrated = _apply_band_holdout(fit_pool, target_pool, band_kind="odds", race_wise_first=True)
            else:
                calibrated = _apply_band_holdout(fit_pool, target_pool, band_kind="popularity", race_wise_first=True)
        elif method_id == "c4_race_wise":
            calibrated = _race_wise_normalize(target_raw, target_pool["race_id"])
        else:
            msg = f"未対応 I3b method: {method_id}"
            raise ValueError(msg)

        out[target_mask.to_numpy()] = calibrated
    return _clip_proba(out)


def _metric_block(metrics: dict[str, object]) -> dict[str, object]:
    ranking = as_dict(metrics.get("ranking"))
    ev = as_dict(metrics.get("ev_band"))
    return {
        "win_auc": metrics.get("win_auc"),
        "pr_auc": metrics.get("pr_auc"),
        "log_loss": metrics.get("log_loss"),
        "brier_score": metrics.get("brier_score"),
        "ece": metrics.get("ece"),
        "ndcg_at_3": ranking.get("ndcg_at_3_mean"),
        "top1_win_rate": ranking.get("top1_win_rate"),
        "top3_in_win_rate": ranking.get("top3_in_win_rate"),
        "ev_monotonic": ev.get("realized_roi_monotonic"),
    }


def _evaluate_adoption(
    *,
    raw_metrics: dict[str, object],
    candidate_metrics: dict[str, object],
    d6_roi: float | None,
    raw_d6_baseline: float = RAW_D6_ROI_BASELINE,
) -> dict[str, object]:
    raw = _metric_block(raw_metrics)
    cand = _metric_block(candidate_metrics)
    raw_ece = as_float(raw.get("ece"), default=999.0)
    cand_ece = as_float(cand.get("ece"), default=999.0)
    raw_ndcg = as_float(raw.get("ndcg_at_3"))
    cand_ndcg = as_float(cand.get("ndcg_at_3"))
    raw_top1 = as_float(raw.get("top1_win_rate"))
    cand_top1 = as_float(cand.get("top1_win_rate"))
    raw_ll = as_float(raw.get("log_loss"))
    cand_ll = as_float(cand.get("log_loss"))
    raw_brier = as_float(raw.get("brier_score"))
    cand_brier = as_float(cand.get("brier_score"))

    checks = {
        "ece_not_worse_than_raw": cand_ece <= raw_ece + 0.002,
        "log_loss_not_much_worse": cand_ll <= raw_ll + 0.005,
        "brier_not_much_worse": cand_brier <= raw_brier + 0.002,
        "ndcg_not_much_worse": cand_ndcg >= raw_ndcg - 0.003,
        "top1_not_much_worse": cand_top1 >= raw_top1 - 0.005,
        "d6_roi_beats_raw_baseline": d6_roi is not None and d6_roi > raw_d6_baseline,
        "ev_monotonic_improved": bool(cand.get("ev_monotonic")),
    }
    passed = sum(1 for v in checks.values() if v)
    return {
        "checks": checks,
        "checks_passed": passed,
        "checks_total": len(checks),
        "adopt_candidate": passed >= 5 and checks["d6_roi_beats_raw_baseline"],
        "d6_roi": d6_roi,
        "raw_d6_baseline": raw_d6_baseline,
    }


def build_layer1_t6_i3b_calibration_artifact(
    *,
    with_backtest: bool = True,
    primary_source: I3OofSource = PRIMARY_OOF_SOURCE,
    reference_source: I3OofSource = REFERENCE_OOF_SOURCE,
) -> I3bCalibrationArtifact:
    """I3b calibration 本検証 artifact を構築する."""
    results: dict[str, object] = {}
    backtest: dict[str, object] = {}
    adoption: dict[str, object] = {}

    for source in (primary_source, reference_source):
        pool = load_i3_calibration_pool(source=source)
        raw_proba = apply_i3b_holdout_calibration(pool, "c0_raw")
        raw_metrics = compute_i3_method_metrics(pool, raw_proba)
        source_results: dict[str, object] = {}
        source_bt: dict[str, object] = {}
        raw_d6_roi: float | None = None

        if with_backtest and source == primary_source:
            raw_paths = write_i3b_calibrated_oof_windows(pool, raw_proba, source=source, method_id="c0_raw")
            raw_bt_path = Path(f"artifacts/monitoring/layer1_t6_i3b_calibration_bt_{source}_c0_raw_20260603.json")
            raw_bt = _run_reference_backtest(
                raw_paths,
                note=f"I3b LOO calibration BT source={source} method=c0_raw",
                output_path=raw_bt_path,
            )
            source_bt["c0_raw"] = raw_bt
            d6_dict = as_dict(raw_bt.get("v31_d6"))
            roi_val = d6_dict.get("roi")
            if isinstance(roi_val, (int, float)):
                raw_d6_roi = float(roi_val)

        for method_id in I3B_METHODS:
            proba = apply_i3b_holdout_calibration(pool, method_id)
            metrics = compute_i3_method_metrics(pool, proba)
            block: dict[str, object] = {
                "label": I3B_METHOD_LABELS[method_id],
                "metrics": metrics,
                "fit_protocol": "leave_one_eval_window_out",
            }
            d6_roi = raw_d6_roi if method_id == "c0_raw" else None
            if with_backtest and source == primary_source and method_id != "c0_raw":
                paths = write_i3b_calibrated_oof_windows(pool, proba, source=source, method_id=method_id)
                bt_path = Path(f"artifacts/monitoring/layer1_t6_i3b_calibration_bt_{source}_{method_id}_20260603.json")
                bt_summary = _run_reference_backtest(
                    paths,
                    note=f"I3b LOO calibration BT source={source} method={method_id}",
                    output_path=bt_path,
                )
                source_bt[method_id] = bt_summary
                if method_id != "c0_raw":
                    d6_dict = as_dict(bt_summary.get("v31_d6"))
                    roi_val = d6_dict.get("roi")
                    if isinstance(roi_val, (int, float)):
                        d6_roi = float(roi_val)

            if source == primary_source and method_id != "c0_raw":
                baseline_roi = raw_d6_roi if raw_d6_roi is not None else RAW_D6_ROI_BASELINE
                block["adoption"] = _evaluate_adoption(
                    raw_metrics=raw_metrics,
                    candidate_metrics=metrics,
                    d6_roi=d6_roi,
                    raw_d6_baseline=baseline_roi,
                )
            source_results[method_id] = block

        if with_backtest and source == primary_source:
            backtest[source] = source_bt
        results[source] = source_results

    primary = as_dict(results.get(primary_source))
    adopt_rows: list[dict[str, object]] = []
    for method_id in I3B_METHODS:
        if method_id == "c0_raw":
            continue
        block = as_dict(primary.get(method_id))
        adopt = as_dict(block.get("adoption"))
        if adopt:
            adopt_rows.append(
                {
                    "method_id": method_id,
                    "adopt_candidate": adopt.get("adopt_candidate"),
                    "d6_roi": adopt.get("d6_roi"),
                    "checks_passed": adopt.get("checks_passed"),
                }
            )

    best = max(
        (row for row in adopt_rows if isinstance(row.get("d6_roi"), (int, float))),
        key=lambda row: float(row["d6_roi"]),  # type: ignore[arg-type]
        default=None,
    )
    judgment: dict[str, object] = {
        "platt_deprecation_candidate": True,
        "primary_oof_source": primary_source,
        "raw_d6_baseline": RAW_D6_ROI_BASELINE,
        "best_method_by_d6": best.get("method_id") if isinstance(best, dict) else None,
        "best_d6_roi": best.get("d6_roi") if isinstance(best, dict) else None,
        "proceed_i5_if_d6_near_100": False,
        "proceed_i4_if_d6_below_90pct": True,
        "note": (
            "I3b は leave-one-eval-window-out。同一窓 fit による isotonic 過学習を排除。"
            "D6>=90% 未達なら I4 (odds drift / EV 再スケール) へ。"
        ),
    }
    if isinstance(best, dict):
        d6_roi_val = best.get("d6_roi")
        if isinstance(d6_roi_val, (int, float)):
            roi = float(d6_roi_val)
            judgment["proceed_i5_if_d6_near_100"] = roi >= 0.95
            judgment["proceed_i4_if_d6_below_90pct"] = roi < 0.90

    adoption["primary"] = adopt_rows
    adoption["judgment"] = judgment

    return cast(
        I3bCalibrationArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": "I3b_calibration_validation",
            "calibration_protocol": (
                "leave_one_eval_window_out: fit on the other eval window only, apply to eval_2025H2 / eval_2026H1"
            ),
            "primary_source": primary_source,
            "reference_source": reference_source,
            "methods": list(I3B_METHODS),
            "method_labels": I3B_METHOD_LABELS,
            "results": results,
            "adoption": adoption,
            "backtest": backtest,
            "prohibition": [
                "D6_t6 gate 再チューニング",
                "EV 帯閾値再探索",
                "券種調整",
                "adoption / freeze / shadow run / 本番投入",
            ],
        },
    )


def save_layer1_t6_i3b_calibration_artifact(artifact: I3bCalibrationArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def render_layer1_t6_i3b_calibration_markdown(artifact: I3bCalibrationArtifact) -> str:
    lines: list[str] = [
        "# Layer1 I3b: calibration 本検証 (LOO window holdout)",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- protocol: {artifact.get('calibration_protocol', '')}",
        f"- primary: {I3_SOURCE_LABELS.get(PRIMARY_OOF_SOURCE, PRIMARY_OOF_SOURCE)}",
        "",
        "## 1. 主要指標 (primary: i2_0)",
        "",
        "| method | AUC | ECE | NDCG@3 | Top1 | EV単調 | D6 ROI | 採用候補 |",
        "| --- | ---: | ---: | ---: | ---: | --- | ---: | --- |",
    ]
    primary = as_dict(as_dict(artifact.get("results")).get(PRIMARY_OOF_SOURCE))
    bt_primary = as_dict(as_dict(artifact.get("backtest")).get(PRIMARY_OOF_SOURCE))
    for method_id in I3B_METHODS:
        block = as_dict(primary.get(method_id))
        metrics = as_dict(block.get("metrics"))
        ranking = as_dict(metrics.get("ranking"))
        ev = as_dict(metrics.get("ev_band"))
        adopt = as_dict(block.get("adoption"))
        bt = as_dict(bt_primary.get(method_id))
        d6 = as_dict(bt.get("v31_d6"))
        d6_roi = d6.get("roi")
        adopt_flag = adopt.get("adopt_candidate") if adopt else (method_id == "c0_raw")
        lines.append(
            f"| {method_id} | {_fmt(metrics.get('win_auc'))} | {_fmt(metrics.get('ece'))} | "
            f"{_fmt(ranking.get('ndcg_at_3_mean'))} | {_fmt_pct(ranking.get('top1_win_rate'))} | "
            f"{'OK' if ev.get('realized_roi_monotonic') else 'NG'} | {_fmt_pct(d6_roi)} | "
            f"{adopt_flag if method_id != 'c0_raw' else 'baseline'} |"
        )

    lines.extend(["", "## 2. 参考 (i2_2)", ""])
    lines.append("| method | ECE | NDCG@3 | Top1 |")
    lines.append("| --- | ---: | ---: | ---: |")
    ref = as_dict(as_dict(artifact.get("results")).get(REFERENCE_OOF_SOURCE))
    for method_id in I3B_METHODS:
        block = as_dict(ref.get(method_id))
        metrics = as_dict(block.get("metrics"))
        ranking = as_dict(metrics.get("ranking"))
        lines.append(
            f"| {method_id} | {_fmt(metrics.get('ece'))} | {_fmt(ranking.get('ndcg_at_3_mean'))} | "
            f"{_fmt_pct(ranking.get('top1_win_rate'))} |"
        )

    judgment = as_dict(as_dict(artifact.get("adoption")).get("judgment"))
    lines.extend(["", "## 3. 判定", ""])
    lines.append(f"- Platt 廃止候補: `{judgment.get('platt_deprecation_candidate')}`")
    lines.append(f"- raw D6 baseline: {_fmt_pct(judgment.get('raw_d6_baseline'))}")
    lines.append(f"- best method (D6): `{judgment.get('best_method_by_d6')}` ({_fmt_pct(judgment.get('best_d6_roi'))})")
    lines.append(f"- I5 へ (D6≈100%): `{judgment.get('proceed_i5_if_d6_near_100')}`")
    lines.append(f"- I4 へ (D6<90%): `{judgment.get('proceed_i4_if_d6_below_90pct')}`")
    lines.append(f"- 注記: {judgment.get('note', '')}")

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
        return f"{float(value) * 100.0:.1f}%"
    return "—"
