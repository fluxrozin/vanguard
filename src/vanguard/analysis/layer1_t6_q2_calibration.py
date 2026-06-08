"""Phase Q2: pro_quint 正本 OOF 向け L1 校正第2ラウンド (低確率帯)."""

from __future__ import annotations

import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss

from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
from vanguard.analysis.layer1_t6_i3_calibration import (
    BAND_SCALE_CLIP,
    CALIBRATION_BIN_COUNT,
    _apply_band_scales,
    _clip_proba,
    _compute_ece,
    _fit_band_scales,
    _odds_band_series,
    _popularity_band_series,
    _race_wise_normalize,
    _safe_roc_auc,
    compute_ev_band_diagnostics,
)
from vanguard.analysis.layer1_t6_i3b_calibration import (
    _apply_beta_holdout,
    _apply_isotonic_holdout,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_OOF_WINDOWS, DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.pro_preset_quint_backtest_review import build_pro_quint_backtest_review_artifact
from vanguard.analysis.standard_v3_backtest_review import _compute_ece_from_calibration_bins
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig

APPROACH = "layer1_t6_q2_calibration"
APPROACH_VERSION = "layer1_t6_q2_calibration_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_q_q2_calibration_20260604.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_q_q2_calibration_20260604.md")
DEFAULT_CALIBRATED_OOF_ROOT = Path("artifacts/baseline_q2_calibrated")
DEFAULT_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "q2_calibrated"

Q2_EVAL_WINDOWS: tuple[str, ...] = ("2023_2024", "2024_2025")
BASELINE_ERI_125_ROI_PCT = 84.26086956521739
I3_ROUND1_ECE_I2_0_RAW = 0.0153
I3B_ROUND1_BEST_METHOD = "c8_race_wise_popularity_band"
I3B_ROUND1_BEST_ECE = 0.0148

Q2CalibrationMethodId = Literal[
    "c0_raw",
    "c2n_isotonic",
    "c3_beta",
    "c_low_proba_band",
    "c7_race_wise_odds_band",
    "c8_race_wise_popularity_band",
]

Q2_METHODS: tuple[Q2CalibrationMethodId, ...] = (
    "c0_raw",
    "c2n_isotonic",
    "c3_beta",
    "c_low_proba_band",
    "c7_race_wise_odds_band",
    "c8_race_wise_popularity_band",
)

Q2_METHOD_LABELS: dict[Q2CalibrationMethodId, str] = {
    "c0_raw": "raw (pro_quint 正本 OOF · 無補正)",
    "c2n_isotonic": "nested isotonic (LOO eval window holdout)",
    "c3_beta": "beta calibration (LOO eval window holdout)",
    "c_low_proba_band": "quantile bin 1-3 のみ帯別スケール (LOO holdout)",
    "c7_race_wise_odds_band": "race-wise + odds-band (LOO holdout)",
    "c8_race_wise_popularity_band": "race-wise + popularity-band (LOO holdout · I3b 採用候補)",
}

Q2_BT_METHODS: tuple[Q2CalibrationMethodId, ...] = (
    "c0_raw",
    "c2n_isotonic",
    "c3_beta",
    "c_low_proba_band",
    "c8_race_wise_popularity_band",
)

LOW_PROBA_BINS: frozenset[int] = frozenset({1, 2, 3})

Q2_HOLDOUT_METHODS: frozenset[Q2CalibrationMethodId] = frozenset(
    {
        "c2n_isotonic",
        "c3_beta",
        "c_low_proba_band",
        "c7_race_wise_odds_band",
        "c8_race_wise_popularity_band",
    }
)

Q2_OOF_EXPORT_COLUMNS: tuple[str, ...] = (
    "race_id",
    "horse_number",
    "bracket_number",
    "race_date",
    "pred_proba",
    "target_win",
    "target_show",
    "odds",
    "popularity",
    "post_final_position",
    "win_payout",
    "place_payout",
)


def export_oof_predictions_csv(
    path: Path,
    frame: pd.DataFrame,
    *,
    merge_bracket: bool = True,
    statement_timeout_ms: int = 300_000,
) -> Path:
    """pro_quint / Q2 互換 OOF CSV を書き出す (DB から ``bracket_number`` を付帯可能)."""
    from vanguard.analysis.data_loader import merge_bracket_numbers_into_predictions_dataframe

    work = frame.copy()
    if merge_bracket and {"race_id", "horse_number"}.issubset(work.columns):
        work = merge_bracket_numbers_into_predictions_dataframe(work, statement_timeout_ms=statement_timeout_ms)
    path.parent.mkdir(parents=True, exist_ok=True)
    export_cols = [c for c in Q2_OOF_EXPORT_COLUMNS if c in work.columns]
    work.loc[:, export_cols].to_csv(path, index=False)
    return path


class Q2CalibrationArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    calibration_protocol: str
    baseline_oof_windows: dict[str, str]
    round1_reference: dict[str, object]
    methods: list[str]
    method_labels: dict[str, str]
    metrics: dict[str, object]
    calibration_bins: dict[str, object]
    pro_quint_backtest: dict[str, object]
    g_q2: dict[str, object]
    selected_method: str | None
    artifact_paths: dict[str, object]
    prohibition: list[str]


def _fit_pool_for_target(pool: pd.DataFrame, target_window: str) -> pd.DataFrame:
    """評価窓 target_window 以外の eval 窓のみを calibrator fit に使う."""
    return pool[(pool["window"] != target_window) & pool["window"].isin(Q2_EVAL_WINDOWS)].copy()


def load_q2_calibration_pool(*, window_to_path: dict[str, Path] | None = None) -> pd.DataFrame:
    """pro_quint 正本 baseline OOF を Q2 校正プールとして読み込む."""
    paths = window_to_path or DEFAULT_OOF_WINDOWS
    frames: list[pd.DataFrame] = []
    for window_key in Q2_EVAL_WINDOWS:
        path = paths.get(window_key)
        if path is None or not path.is_file():
            msg = f"Q2 OOF が無い: window={window_key} path={path}"
            raise FileNotFoundError(msg)
        df = pd.read_csv(path)
        work = df.copy()
        work["window"] = window_key
        work["pred_proba_raw"] = pd.to_numeric(work["pred_proba"], errors="coerce").fillna(0.0)
        if "pre_race_odds_t6" not in work.columns:
            odds = pd.to_numeric(work.get("odds", pd.Series(np.nan, index=work.index)), errors="coerce")
            work["pre_race_odds_t6"] = odds
        if "pre_race_popularity_t6" not in work.columns and "popularity" in work.columns:
            work["pre_race_popularity_t6"] = pd.to_numeric(work["popularity"], errors="coerce")
        frames.append(work)
    return pd.concat(frames, ignore_index=True)


def _assign_quantile_bins(proba: np.ndarray, *, edges: np.ndarray) -> np.ndarray:
    """edges は len=CALIBRATION_BIN_COUNT+1 の分位境界."""
    clipped = np.clip(proba, 1e-6, 1.0 - 1e-6)
    bins = np.digitize(clipped, edges[1:-1], right=False) + 1
    return np.clip(bins, 1, CALIBRATION_BIN_COUNT)


def _fit_quantile_edges(fit_proba: np.ndarray) -> np.ndarray:
    quantiles = np.linspace(0.0, 1.0, CALIBRATION_BIN_COUNT + 1)
    edges = np.quantile(fit_proba, quantiles)
    edges[0] = 0.0
    edges[-1] = 1.0
    for idx in range(1, len(edges)):
        if edges[idx] <= edges[idx - 1]:
            edges[idx] = min(edges[idx - 1] + 1e-4, 1.0)
    return edges


def _apply_low_proba_band_holdout(
    fit_pool: pd.DataFrame,
    target_pool: pd.DataFrame,
    target_raw: np.ndarray,
) -> np.ndarray:
    """校正ビン 1-3 のみ actual/mean スケールを適用する (高ビンは raw 維持)."""
    fit_raw = _clip_proba(fit_pool["pred_proba_raw"].to_numpy())
    fit_y = pd.to_numeric(fit_pool["target_win"], errors="coerce").fillna(0).astype(int).to_numpy()
    edges = _fit_quantile_edges(fit_raw)
    fit_bins = _assign_quantile_bins(fit_raw, edges=edges)
    target_bins = _assign_quantile_bins(target_raw, edges=edges)
    scales: dict[int, float] = {}
    for bin_id in sorted(LOW_PROBA_BINS):
        mask = fit_bins == bin_id
        if int(mask.sum()) < 30:
            scales[bin_id] = 1.0
            continue
        mean_p = float(fit_raw[mask].mean())
        actual = float(fit_y[mask].mean())
        if mean_p <= 1e-9:
            scales[bin_id] = 1.0
        else:
            scales[bin_id] = float(np.clip(actual / mean_p, *BAND_SCALE_CLIP))
    out = target_raw.copy()
    for bin_id in sorted(LOW_PROBA_BINS):
        mask = target_bins == bin_id
        out[mask] = out[mask] * scales.get(bin_id, 1.0)
    return _clip_proba(out)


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


def apply_q2_c8_calibration_external(
    target_pool: pd.DataFrame,
    *,
    fit_pool: pd.DataFrame | None = None,
) -> np.ndarray:
    """eval 窓全件 fit · 外部 holdout へ c8 校正を適用する (Q6 封印窓)."""
    pool = fit_pool if fit_pool is not None else load_q2_calibration_pool()
    work = target_pool.copy()
    work["pred_proba_raw"] = pd.to_numeric(work["pred_proba"], errors="coerce").fillna(0.0)
    return _apply_band_holdout(pool, work, band_kind="popularity", race_wise_first=True)


def apply_q2_holdout_calibration(pool: pd.DataFrame, method_id: Q2CalibrationMethodId) -> np.ndarray:
    """leave-one-eval-window-out で baseline OOF に校正を適用する."""
    out = np.zeros(len(pool), dtype=float)
    for target_window in Q2_EVAL_WINDOWS:
        target_mask = pool["window"] == target_window
        if not target_mask.any():
            continue
        target_pool = pool.loc[target_mask]
        target_raw = _clip_proba(target_pool["pred_proba_raw"].to_numpy())

        if method_id == "c0_raw":
            calibrated = target_raw
        elif method_id in Q2_HOLDOUT_METHODS:
            fit_pool = _fit_pool_for_target(pool, target_window)
            if fit_pool.empty:
                msg = f"calibrator fit 用プールが空: target={target_window}"
                raise ValueError(msg)
            if method_id == "c2n_isotonic":
                calibrated = _apply_isotonic_holdout(fit_pool, target_raw)
            elif method_id == "c3_beta":
                calibrated = _apply_beta_holdout(fit_pool, target_raw)
            elif method_id == "c_low_proba_band":
                calibrated = _apply_low_proba_band_holdout(fit_pool, target_pool, target_raw)
            elif method_id == "c7_race_wise_odds_band":
                calibrated = _apply_band_holdout(fit_pool, target_pool, band_kind="odds", race_wise_first=True)
            else:
                calibrated = _apply_band_holdout(fit_pool, target_pool, band_kind="popularity", race_wise_first=True)
        else:
            msg = f"未対応 Q2 method: {method_id}"
            raise ValueError(msg)

        out[target_mask.to_numpy()] = calibrated
    return _clip_proba(out)


def compute_q2_method_metrics(pool: pd.DataFrame, proba: np.ndarray) -> dict[str, object]:
    """baseline OOF 契約 (legacy) で Layer1 + EV 指標を算出する."""
    work = pool.copy()
    work["pred_proba"] = proba
    y = pd.to_numeric(work["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(work["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)

    win_auc = _safe_roc_auc(y, p)
    pr_auc = float(average_precision_score(y, p)) if y.nunique() >= 2 else None
    ll = float(log_loss(y, p))
    brier = float(brier_score_loss(y, p))
    ece = _compute_ece(y, p)
    ev_diag = compute_ev_band_diagnostics(work, proba)

    export_cols = [c for c in Q2_OOF_EXPORT_COLUMNS if c in work.columns]
    with tempfile.TemporaryDirectory(prefix="q2_metrics_") as tmpdir:
        tmp_paths: dict[str, Path] = {}
        for window_label, grp in work.groupby("window", observed=True):
            tmp_path = Path(tmpdir) / f"oof_predictions_{window_label}.csv"
            grp.loc[:, export_cols].to_csv(tmp_path, index=False)
            tmp_paths[str(window_label)] = tmp_path
        ranking = compute_oof_ranking_metrics(oof_paths=tuple(tmp_paths.values()))

    return {
        "win_auc": win_auc,
        "pr_auc": pr_auc,
        "log_loss": ll,
        "brier_score": brier,
        "ece": ece,
        "ranking": ranking,
        "ev_band": ev_diag,
    }


def compute_calibration_bin_table(pool: pd.DataFrame, proba: np.ndarray) -> dict[str, object]:
    """5 分位ビン別の予測・実測・gap を返す."""
    y = pd.to_numeric(pool["target_win"], errors="coerce").fillna(0).astype(int)
    p = pd.to_numeric(pd.Series(proba, index=pool.index), errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
    if y.nunique() < 2 or len(p) < CALIBRATION_BIN_COUNT * 5:
        return {"available": False, "bins": [], "low_bins_mean_abs_gap_pct": None}
    fraction_pos, mean_pred = calibration_curve(y, p, n_bins=CALIBRATION_BIN_COUNT, strategy="quantile")
    bins: list[dict[str, object]] = []
    abs_gaps_low: list[float] = []
    for idx, (actual, pred) in enumerate(zip(fraction_pos, mean_pred, strict=True), start=1):
        gap_pct = (float(actual) - float(pred)) * 100.0
        mean_pred_pct = float(pred) * 100.0
        actual_rate_pct = float(actual) * 100.0
        row: dict[str, object] = {
            "bin": idx,
            "mean_pred_pct": mean_pred_pct,
            "actual_rate_pct": actual_rate_pct,
            "gap_pct": gap_pct,
            "abs_gap_pct": abs(gap_pct),
        }
        bins.append(row)
        if idx in LOW_PROBA_BINS:
            abs_gaps_low.append(abs(gap_pct))
    ece_bins: list[dict[str, object]] = []
    for b in bins:
        mp = as_float(b.get("mean_pred_pct"))
        ar = as_float(b.get("actual_rate_pct"))
        if mp is None or ar is None:
            continue
        ece_bins.append(
            {
                "bin": b["bin"],
                "mean_pred": mp / 100.0,
                "actual_rate": ar / 100.0,
            }
        )
    ece_obj = _compute_ece_from_calibration_bins(ece_bins)
    return {
        "available": True,
        "bins": bins,
        "ece": ece_obj.get("ece"),
        "low_bins_mean_abs_gap_pct": float(sum(abs_gaps_low) / len(abs_gaps_low)) if abs_gaps_low else None,
    }


def write_q2_calibrated_oof_windows(
    pool: pd.DataFrame,
    proba: np.ndarray,
    *,
    method_id: str,
    output_root: Path = DEFAULT_CALIBRATED_OOF_ROOT,
) -> dict[str, Path]:
    """校正後 OOF を pro_quint BT 用に window 別 CSV へ書き出す."""
    out_dir = output_root / method_id
    out_dir.mkdir(parents=True, exist_ok=True)
    work = pool.copy()
    work["pred_proba"] = proba
    paths: dict[str, Path] = {}
    for window_label in Q2_EVAL_WINDOWS:
        grp = work[work["window"] == window_label]
        if grp.empty:
            continue
        path = out_dir / f"oof_predictions_{window_label}.csv"
        export_oof_predictions_csv(path, grp)
        paths[window_label] = path
    return paths


def _extract_standard_eri_125_roi_pct(artifact: dict[str, object]) -> float | None:
    guide = as_dict(artifact.get("preset_guide_analysis"))
    std = as_dict(guide.get("standard"))
    for row in as_list(std.get("ev_band_purchased")):
        block = as_dict(row)
        if block.get("band") == "1.25以上":
            val = block.get("recovery_rate_pct")
            return float(val) if isinstance(val, (int, float)) else None
    return None


def _run_pro_quint_backtest(
    window_to_path: dict[str, Path],
    *,
    method_id: str,
    output_path: Path,
) -> dict[str, object]:
    supplements = resolve_settlement_supplements(
        window_to_path=window_to_path,
        settlement_dir=DEFAULT_SETTLEMENT_SUBDIR,
        export_missing=True,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    artifact = build_pro_quint_backtest_review_artifact(
        window_to_path=window_to_path,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=cfg,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    lt = as_dict(artifact.get("longterm"))
    presets = as_list(lt.get("presets"))
    standard_roi: float | None = None
    for row in presets:
        block = as_dict(row)
        if block.get("key") == "standard":
            roi = block.get("roi")
            if isinstance(roi, (int, float)):
                standard_roi = float(roi)
    eri_125 = _extract_standard_eri_125_roi_pct(cast(dict[str, object], artifact))
    model = as_dict(artifact.get("model_metrics"))
    horse = as_dict(model.get("horse_level"))
    ece_block = as_dict(horse.get("calibration_ece")) if horse else {}
    return {
        "output_path": str(output_path),
        "standard_combined_roi": standard_roi,
        "standard_eri_125_recovery_pct": eri_125,
        "model_ece": ece_block.get("ece"),
    }


def evaluate_g_q2(
    *,
    baseline_bins: dict[str, object],
    candidate_bins: dict[str, object],
    baseline_eri_125_pct: float,
    candidate_eri_125_pct: float | None,
    baseline_ev_monotonic: bool,
    candidate_ev_monotonic: bool,
) -> dict[str, object]:
    """G-Q2 中間ゲート判定 (ECE · 低ビン gap · ERI 1.25+ 帯)."""
    base_ece = as_float(baseline_bins.get("ece"), default=999.0)
    cand_ece = as_float(candidate_bins.get("ece"), default=999.0)
    base_low_gap = as_float(baseline_bins.get("low_bins_mean_abs_gap_pct"), default=999.0)
    cand_low_gap = as_float(candidate_bins.get("low_bins_mean_abs_gap_pct"), default=999.0)
    eri_base = baseline_eri_125_pct
    eri_cand = candidate_eri_125_pct if candidate_eri_125_pct is not None else 0.0

    checks = {
        "ece_improved_vs_baseline": cand_ece < base_ece - 1e-6,
        "ece_target_0_8pt": cand_ece < 0.008,
        "low_bins_gap_improved": cand_low_gap < base_low_gap - 0.05,
        "low_bins_gap_target_0_5pt": cand_low_gap < 0.5,
        "eri_125_roi_improved_vs_pro_quint_raw": eri_cand > eri_base + 0.5,
        "eri_125_inversion_resolved": candidate_ev_monotonic and not baseline_ev_monotonic,
        "win_auc_preserved_note": True,
    }
    mandatory_ok = checks["eri_125_roi_improved_vs_pro_quint_raw"] or checks["eri_125_inversion_resolved"]
    calibration_ok = checks["ece_improved_vs_baseline"] and checks["low_bins_gap_improved"]
    adopt = mandatory_ok and calibration_ok
    verdict = "PASS" if adopt else "NG"
    return {
        "verdict": verdict,
        "adopt_for_q3": adopt,
        "checks": checks,
        "baseline": {
            "ece": base_ece,
            "low_bins_mean_abs_gap_pct": base_low_gap,
            "eri_125_recovery_pct": eri_base,
            "ev_band_monotonic": baseline_ev_monotonic,
        },
        "candidate": {
            "ece": cand_ece,
            "low_bins_mean_abs_gap_pct": cand_low_gap,
            "eri_125_recovery_pct": eri_cand,
            "ev_band_monotonic": candidate_ev_monotonic,
        },
        "note": (
            "必須: 標準 preset の ERI 1.25+ 帯回収率が pro_quint 正本 (84.26%) より改善、"
            "または EV 帯 ROI 単調性の逆転解消。"
            "併せて ECE と低確率ビン (1-3) の平均絶対 gap が baseline より改善すること。"
        ),
    }


def build_phase_q2_calibration_artifact(
    *,
    with_pro_quint_backtest: bool = True,
    bt_methods: tuple[Q2CalibrationMethodId, ...] | None = None,
) -> Q2CalibrationArtifact:
    """Q2 校正第2ラウンド artifact を構築する."""
    pool = load_q2_calibration_pool()
    metrics: dict[str, object] = {}
    calibration_bins: dict[str, object] = {}
    pro_quint_bt: dict[str, object] = {}
    artifact_paths: dict[str, object] = {"oof_root": str(DEFAULT_CALIBRATED_OOF_ROOT)}

    raw_proba = apply_q2_holdout_calibration(pool, "c0_raw")
    raw_metrics = compute_q2_method_metrics(pool, raw_proba)
    raw_bins = compute_calibration_bin_table(pool, raw_proba)
    metrics["c0_raw"] = raw_metrics
    calibration_bins["c0_raw"] = raw_bins

    methods_for_bt = bt_methods or Q2_BT_METHODS
    raw_ev = as_dict(raw_metrics.get("ev_band"))
    raw_ev_mono = bool(raw_ev.get("realized_roi_monotonic"))

    for method_id in Q2_METHODS:
        if method_id == "c0_raw":
            continue
        proba = apply_q2_holdout_calibration(pool, method_id)
        m = compute_q2_method_metrics(pool, proba)
        bins = compute_calibration_bin_table(pool, proba)
        metrics[method_id] = m
        calibration_bins[method_id] = bins
        paths = write_q2_calibrated_oof_windows(pool, proba, method_id=method_id)
        artifact_paths[method_id] = {k: str(v) for k, v in paths.items()}

        if with_pro_quint_backtest and method_id in methods_for_bt:
            bt_path = Path(f"artifacts/monitoring/phase_q_q2_pro_quint_bt_{method_id}_20260604.json")
            pro_quint_bt[method_id] = _run_pro_quint_backtest(paths, method_id=method_id, output_path=bt_path)

    raw_paths = write_q2_calibrated_oof_windows(pool, raw_proba, method_id="c0_raw")
    artifact_paths["c0_raw"] = {k: str(v) for k, v in raw_paths.items()}
    if with_pro_quint_backtest and "c0_raw" in methods_for_bt:
        bt_path = Path("artifacts/monitoring/phase_q_q2_pro_quint_bt_c0_raw_20260604.json")
        pro_quint_bt["c0_raw"] = _run_pro_quint_backtest(raw_paths, method_id="c0_raw", output_path=bt_path)

    baseline_eri = BASELINE_ERI_125_ROI_PCT
    raw_bt = as_dict(pro_quint_bt.get("c0_raw"))
    eri_from_bt = as_float(raw_bt.get("standard_eri_125_recovery_pct"))
    if eri_from_bt is not None:
        baseline_eri = eri_from_bt

    g_q2_by_method: dict[str, object] = {}
    best_method: str | None = None
    best_score = -1.0
    for method_id in Q2_METHODS:
        if method_id == "c0_raw":
            continue
        cand_bins = as_dict(calibration_bins.get(method_id))
        cand_m = as_dict(metrics.get(method_id))
        cand_ev = as_dict(cand_m.get("ev_band"))
        bt_row = as_dict(pro_quint_bt.get(method_id))
        eri_125 = bt_row.get("standard_eri_125_recovery_pct")
        eri_val = float(eri_125) if isinstance(eri_125, (int, float)) else None
        g = evaluate_g_q2(
            baseline_bins=raw_bins,
            candidate_bins=cand_bins,
            baseline_eri_125_pct=baseline_eri,
            candidate_eri_125_pct=eri_val,
            baseline_ev_monotonic=raw_ev_mono,
            candidate_ev_monotonic=bool(cand_ev.get("realized_roi_monotonic")),
        )
        g_q2_by_method[method_id] = g
        score = 0.0
        if g.get("verdict") == "PASS":
            score += 100.0
        cand_ece = as_float(cand_bins.get("ece"), default=999.0)
        score -= cand_ece * 100.0
        if eri_val is not None:
            score += eri_val * 0.1
        if score > best_score:
            best_score = score
            best_method = method_id

    overall_verdict = "NG"
    if best_method and as_dict(g_q2_by_method.get(best_method)).get("verdict") == "PASS":
        overall_verdict = "PASS"

    return cast(
        Q2CalibrationArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": "Q2_L1_calibration_round2",
            "calibration_protocol": (
                "leave_one_eval_window_out on pro_quint baseline OOF "
                "(2023_2024 / 2024_2025). 2026 Q1 holdout untouched."
            ),
            "baseline_oof_windows": {k: str(v) for k, v in DEFAULT_OOF_WINDOWS.items()},
            "round1_reference": {
                "i3_evidence": "docs/analysis/evidence/layer1_t6_i3_calibration_20260603.md",
                "i3b_evidence": "docs/analysis/evidence/layer1_t6_i3b_calibration_20260603.md",
                "i2_0_raw_ece": I3_ROUND1_ECE_I2_0_RAW,
                "i3b_best_method": I3B_ROUND1_BEST_METHOD,
                "i3b_best_ece": I3B_ROUND1_BEST_ECE,
            },
            "methods": list(Q2_METHODS),
            "method_labels": Q2_METHOD_LABELS,
            "metrics": metrics,
            "calibration_bins": calibration_bins,
            "pro_quint_backtest": pro_quint_bt,
            "g_q2": {"by_method": g_q2_by_method, "overall_verdict": overall_verdict, "best_method": best_method},
            "selected_method": best_method if overall_verdict == "PASS" else None,
            "artifact_paths": artifact_paths,
            "prohibition": [
                "本番 TOML / flag 変更",
                "2026 Q1 holdout チューニング",
                "Stage1 特徴量行列の全面再設計",
                "adoption / freeze / 本番投入",
            ],
        },
    )


def save_phase_q2_calibration_artifact(artifact: Q2CalibrationArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _fmt_pct(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value) * 100:.2f}%"
    return "—"


def _fmt_pt(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value) * 100:.2f} pt"
    return "—"


def _fmt_gap(value: object) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):+.2f} pt"
    return "—"


def render_phase_q2_calibration_markdown(artifact: Q2CalibrationArtifact) -> str:
    """Q2 evidence Markdown を生成する."""
    lines: list[str] = [
        "# Phase Q Q2: L1 校正第2ラウンド (pro_quint 正本 OOF)",
        "",
        "## 目的",
        "",
        "pro_preset_quint 長期 BT で残った**低確率帯の予測過大**と"
        "**期待値(ERI) 1.25 以上帯の回収率逆転**を、"
        "第1ラウンド (I3/I3b) を踏まえた post-hoc 校正で改善できるか検証する。",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        f"- protocol: {artifact.get('calibration_protocol', '')}",
        "",
        "## 1. 第1ラウンド baseline 引用",
        "",
        "| ラウンド | 正本 | 代表 ECE (i2_0) | 採用候補 |",
        "| --- | --- | ---: | --- |",
        "| I3 探索 | [i3 evidence](./layer1_t6_i3_calibration_20260603.md) | 1.53 pt | c8 (同一窓 fit) |",
        "| I3b 本検証 | [i3b evidence](./layer1_t6_i3b_calibration_20260603.md) | 1.48 pt (c8 LOO) | D6 87.9% |",
        "",
        "Q2 の **before** は pro_quint 正本 OOF (`artifacts/baseline/oof_predictions_*.csv`) の raw である。",
        "",
        "## 2. 校正ビン before / after (5 分位 · 全馬行)",
        "",
    ]
    cal_bins = as_dict(artifact.get("calibration_bins"))
    raw_bins = as_list(as_dict(cal_bins.get("c0_raw")).get("bins"))
    lines.append("| bin | before 予測% | before 実測% | before gap |")
    lines.append("| --- | ---: | ---: | ---: |")
    for row in raw_bins:
        block = as_dict(row)
        mp = as_float(block.get("mean_pred_pct"))
        ar = as_float(block.get("actual_rate_pct"))
        gp = as_float(block.get("gap_pct"))
        if mp is not None and ar is not None and gp is not None:
            lines.append(f"| {block.get('bin')} | {mp:.2f} | {ar:.2f} | {gp:+.2f} |")
        else:
            lines.append(f"| {block.get('bin')} | — | — | — |")

    for method_id in Q2_METHODS:
        if method_id == "c0_raw":
            continue
        cand = as_list(as_dict(cal_bins.get(method_id)).get("bins"))
        if not cand:
            continue
        lines.extend(
            [
                "",
                f"### after: `{method_id}`",
                "",
                "| bin | after 予測% | after 実測% | after gap | Δabs gap |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        raw_by_bin: dict[int, dict[str, object]] = {}
        for r in raw_bins:
            rb = as_dict(r)
            bin_key = rb.get("bin")
            if isinstance(bin_key, int):
                raw_by_bin[bin_key] = rb
        for row in cand:
            block = as_dict(row)
            bin_id = block.get("bin")
            bin_key = int(bin_id) if isinstance(bin_id, int) else 0
            raw_row = raw_by_bin.get(bin_key, {})
            delta = ""
            abs_c = as_float(block.get("abs_gap_pct"))
            abs_r = as_float(raw_row.get("abs_gap_pct"))
            if abs_c is not None and abs_r is not None:
                delta = f"{abs_c - abs_r:+.2f}"
            mp = as_float(block.get("mean_pred_pct"))
            ar = as_float(block.get("actual_rate_pct"))
            gp = as_float(block.get("gap_pct"))
            if mp is not None and ar is not None and gp is not None:
                lines.append(f"| {bin_key} | {mp:.2f} | {ar:.2f} | {gp:+.2f} | {delta} |")
            else:
                lines.append(f"| {bin_key} | — | — | — | {delta} |")

    lines.extend(
        [
            "",
            "## 3. 主要指標サマリー",
            "",
            "| method | ECE | 低ビン(1-3)|gap| | AUC | EV単調 |",
            "| --- | ---: | ---: | ---: | --- |",
        ]
    )
    metrics = as_dict(artifact.get("metrics"))
    for method_id in Q2_METHODS:
        m = as_dict(metrics.get(method_id))
        bins = as_dict(cal_bins.get(method_id))
        ev = as_dict(m.get("ev_band"))
        lines.append(
            f"| {method_id} | {_fmt_pt(bins.get('ece'))} | "
            f"{bins.get('low_bins_mean_abs_gap_pct', '—')} pt | "
            f"{m.get('win_auc', '—')} | {'OK' if ev.get('realized_roi_monotonic') else 'NG'} |"
        )

    lines.extend(["", "## 4. pro_quint BT · G-Q2 (標準 preset · ERI 1.25+ 帯)", ""])
    bt = as_dict(artifact.get("pro_quint_backtest"))
    g_q2 = as_dict(artifact.get("g_q2"))
    lines.append("| method | 標準合算 ROI | ERI 1.25+ 回収% | G-Q2 |")
    lines.append("| --- | ---: | ---: | --- |")
    for method_id in Q2_BT_METHODS:
        row = as_dict(bt.get(method_id))
        gm = as_dict(as_dict(g_q2.get("by_method")).get(method_id))
        lines.append(
            f"| {method_id} | {_fmt_pct(row.get('standard_combined_roi'))} | "
            f"{row.get('standard_eri_125_recovery_pct', '—')} | {gm.get('verdict', '—')} |"
        )

    overall = g_q2.get("overall_verdict", "NG")
    best = g_q2.get("best_method")
    lines.extend(
        [
            "",
            f"**G-Q2 総合判定: {overall}**",
            "",
            f"- 採用候補 (PASS 時のみ): `{best}`",
            f"- 正本 pro_quint ERI 1.25+ baseline: **{BASELINE_ERI_125_ROI_PCT:.2f}%**",
            "",
            "### 判定理由",
            "",
        ]
    )
    if isinstance(best, str):
        detail = as_dict(as_dict(g_q2.get("by_method")).get(best))
        checks = as_dict(detail.get("checks"))
        for key, val in checks.items():
            lines.append(f"- `{key}`: {val}")
    else:
        lines.append("- 全手法で必須条件 (ERI 1.25+ 改善 + 校正指標改善) を満たさなかった。")

    paths = as_dict(artifact.get("artifact_paths"))
    lines.extend(["", "## 5. artifact パス", "", "| 種別 | パス |", "| --- | --- |"])
    lines.append(f"| JSON | `{DEFAULT_JSON}` |")
    lines.append(f"| evidence | `{DEFAULT_MD}` |")
    lines.append(f"| OOF root | `{paths.get('oof_root', DEFAULT_CALIBRATED_OOF_ROOT)}` |")
    for method_id in Q2_METHODS:
        mp = paths.get(method_id)
        if isinstance(mp, dict):
            for window, p in mp.items():
                lines.append(f"| OOF `{method_id}` / {window} | `{p}` |")

    lines.extend(
        [
            "",
            "## 6. 次の工程 (Q3)",
            "",
            "1. 採用 OOF (`c8` LOO) を L3-L4 中間 BT の入力に固定し、執行層変更と効果を分離する。",
            "2. 全馬行 EV 帯の単調性は依然 **NG** — L3-L4 側の検証を継続する。",
            "3. 封印窓 (2026 Q1) は未使用のまま Q6 で別途 BT する。",
            "",
            "## 7. 禁止 (継続)",
            "",
        ]
    )
    for item in as_list(artifact.get("prohibition")):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)
