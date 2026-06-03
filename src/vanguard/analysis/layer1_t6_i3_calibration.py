"""Phase I3: t6-native Layer1 post-hoc calibration 比較 (I2-0 / I2-2 OOF)."""

from __future__ import annotations

import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score

from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
from vanguard.analysis.layer1_t6_i2_comparison import I2_STAGE_TO_MODE
from vanguard.analysis.object_coercion import as_dict
from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH_FULL,
    DEFAULT_MANIFEST_PATH_I2_2,
    default_t6_native_oof_window_paths,
)
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN, PRE_RACE_POPULARITY_T6_COLUMN
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.standard_v3_audit_collect import assign_ev_band
from vanguard.analysis.standard_v3_backtest_review import (
    _compute_ece_from_calibration_bins,
    compute_race_wise_auc_metrics,
)
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import (
    build_unified_longterm_artifact,
    save_unified_longterm_artifact,
)

APPROACH = "layer1_t6_i3_calibration"
APPROACH_VERSION = "layer1_t6_i3_calibration_v1"

DEFAULT_JSON = Path("artifacts/monitoring/layer1_t6_i3_calibration_20260603.json")
DEFAULT_MD = Path("docs/analysis/evidence/layer1_t6_i3_calibration_20260603.md")
DEFAULT_CALIBRATED_OOF_ROOT = Path("artifacts/baseline_t6_native/i3_calibrated")
DEFAULT_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "t6_native_i3"
DEFAULT_BT_JSON = Path("artifacts/monitoring/layer1_t6_i3_calibration_bt_20260603.json")

I3OofSource = Literal["i2_0", "i2_2"]
I3CalibrationMethodId = Literal[
    "c0_raw",
    "c1_platt",
    "c2_isotonic",
    "c3_beta",
    "c4_race_wise",
    "c5_odds_band",
    "c6_popularity_band",
    "c7_race_wise_odds_band",
    "c8_race_wise_popularity_band",
]

I3_OOF_SOURCES: tuple[I3OofSource, ...] = ("i2_0", "i2_2")
I3_CALIBRATION_METHODS: tuple[I3CalibrationMethodId, ...] = (
    "c0_raw",
    "c1_platt",
    "c2_isotonic",
    "c3_beta",
    "c4_race_wise",
    "c5_odds_band",
    "c6_popularity_band",
    "c7_race_wise_odds_band",
    "c8_race_wise_popularity_band",
)

I3_METHOD_LABELS: dict[I3CalibrationMethodId, str] = {
    "c0_raw": "raw (無補正)",
    "c1_platt": "Platt (WF fold 内)",
    "c2_isotonic": "isotonic (post-hoc)",
    "c3_beta": "beta calibration (post-hoc)",
    "c4_race_wise": "race-wise sum normalization",
    "c5_odds_band": "odds-band calibration",
    "c6_popularity_band": "popularity-band calibration",
    "c7_race_wise_odds_band": "race-wise + odds-band",
    "c8_race_wise_popularity_band": "race-wise + popularity-band",
}

I3_SOURCE_MANIFEST: dict[I3OofSource, Path] = {
    "i2_0": DEFAULT_MANIFEST_PATH_FULL,
    "i2_2": DEFAULT_MANIFEST_PATH_I2_2,
}

I3_SOURCE_LABELS: dict[I3OofSource, str] = {
    "i2_0": "I2-0 t6 Layer1 baseline",
    "i2_2": "I2-2 AUC/PR-AUC微改善版",
}

POPULARITY_BANDS: tuple[tuple[str, int, int | None], ...] = (
    ("1", 1, 1),
    ("2-3", 2, 3),
    ("4-6", 4, 6),
    ("7-9", 7, 9),
    ("10+", 10, None),
)

EV_BAND_ORDER: tuple[str, ...] = ("0.80未満", "0.80-1.00", "1.00-1.10", "1.10-1.25", "1.25以上")
DEFAULT_SLIPPAGE = 0.03
CALIBRATION_BIN_COUNT = 5
BAND_SCALE_CLIP = (0.5, 2.0)


class I3CalibrationComparisonArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    oof_sources: list[str]
    methods: list[str]
    results: dict[str, object]
    ranking_by_source: dict[str, object]
    judgment: dict[str, object]
    backtest: dict[str, object]
    prohibition: list[str]


def _load_manifest(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"manifest が dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _wf_run_dir_by_window(manifest_path: Path) -> dict[str, Path]:
    doc = _load_manifest(manifest_path)
    windows = doc.get("windows")
    if not isinstance(windows, list):
        msg = f"manifest windows が無い: {manifest_path}"
        raise ValueError(msg)
    out: dict[str, Path] = {}
    for row in windows:
        if not isinstance(row, dict):
            continue
        row_dict = as_dict(row)
        key = str(row_dict.get("window_key", ""))
        run_dir = row_dict.get("wf_run_dir")
        if key and isinstance(run_dir, str):
            out[key] = Path(run_dir)
    return out


def _assign_popularity_band(popularity: float) -> str:
    if not np.isfinite(popularity) or popularity <= 0:
        return "不明"
    pop = int(popularity)
    for label, lo, hi in POPULARITY_BANDS:
        if hi is None and pop >= lo:
            return label
        if hi is not None and lo <= pop <= hi:
            return label
    return "10+"


def _logit(p: np.ndarray) -> np.ndarray:
    clipped = np.clip(p, 1e-6, 1.0 - 1e-6)
    return np.log(clipped / (1.0 - clipped))


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _clip_proba(p: pd.Series | np.ndarray) -> np.ndarray:
    arr = np.asarray(p, dtype=float)
    return np.clip(arr, 1e-6, 1.0 - 1e-6)


def load_i3_calibration_pool(*, source: I3OofSource) -> pd.DataFrame:
    """I3 比較用 OOF プール (t6 契約列 + pred_proba_raw / pred_proba) を構築する."""
    mode = I2_STAGE_TO_MODE[source]
    manifest = I3_SOURCE_MANIFEST[source]
    if not manifest.is_file():
        msg = f"I3 source manifest が無い: {manifest}"
        raise FileNotFoundError(msg)
    window_paths = default_t6_native_oof_window_paths(mode=mode)
    wf_runs = _wf_run_dir_by_window(manifest)
    frames: list[pd.DataFrame] = []
    for window_key, oof_path in window_paths.items():
        if not oof_path.is_file():
            msg = f"OOF が無い: {oof_path}"
            raise FileNotFoundError(msg)
        run_dir = wf_runs.get(window_key)
        if run_dir is None or not (run_dir / "predictions.csv").is_file():
            msg = f"WF predictions が無い: window={window_key} run={run_dir}"
            raise FileNotFoundError(msg)
        oof = pd.read_csv(oof_path)
        wf = pd.read_csv(run_dir / "predictions.csv")
        merge_cols = ["race_id", "horse_number", "pred_proba_raw", "pred_proba"]
        merged = oof.merge(wf[merge_cols], on=["race_id", "horse_number"], how="left", suffixes=("", "_wf"))
        if merged["pred_proba_raw"].isna().any():
            msg = f"pred_proba_raw 欠損: source={source} window={window_key}"
            raise ValueError(msg)
        merged["window"] = window_key
        merged["oof_source"] = source
        frames.append(merged)
    pool = pd.concat(frames, ignore_index=True)
    pool["pred_proba_raw"] = pd.to_numeric(pool["pred_proba_raw"], errors="coerce").fillna(0.0)
    pool["pred_proba_platt"] = pd.to_numeric(pool["pred_proba"], errors="coerce").fillna(0.0)
    return pool


def _race_wise_normalize(proba: np.ndarray, race_ids: pd.Series) -> np.ndarray:
    out = proba.copy()
    frame = pd.DataFrame({"race_id": race_ids.values, "p": out})
    sums = frame.groupby("race_id", observed=True)["p"].transform("sum")
    valid = sums > 0
    out[valid.to_numpy()] = (frame.loc[valid, "p"] / sums[valid]).to_numpy()
    return _clip_proba(out)


def _fit_band_scales(
    proba: np.ndarray,
    bands: pd.Series,
    y: np.ndarray,
    *,
    min_count: int = 50,
) -> dict[str, float]:
    scales: dict[str, float] = {}
    for band in bands.dropna().unique():
        mask = bands == band
        if int(mask.sum()) < min_count:
            scales[str(band)] = 1.0
            continue
        mean_p = float(proba[mask.to_numpy()].mean())
        actual = float(y[mask.to_numpy()].mean())
        if mean_p <= 1e-9:
            scales[str(band)] = 1.0
        else:
            scales[str(band)] = float(np.clip(actual / mean_p, *BAND_SCALE_CLIP))
    return scales


def _apply_band_scales(proba: np.ndarray, bands: pd.Series, scales: dict[str, float]) -> np.ndarray:
    multiplier = bands.astype(str).map(scales).fillna(1.0).to_numpy(dtype=float)
    return _clip_proba(proba * multiplier)


def _odds_band_series(pool: pd.DataFrame) -> pd.Series:
    odds = pd.to_numeric(pool[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    return odds.map(lambda v: _assign_odds_band(float(v)) if pd.notna(v) and float(v) > 0 else "不明")


def _popularity_band_series(pool: pd.DataFrame) -> pd.Series:
    pop_col = PRE_RACE_POPULARITY_T6_COLUMN if PRE_RACE_POPULARITY_T6_COLUMN in pool.columns else "popularity"
    pop = pd.to_numeric(pool[pop_col], errors="coerce")
    return pop.map(lambda v: _assign_popularity_band(float(v)) if pd.notna(v) else "不明")


def apply_i3_calibration(pool: pd.DataFrame, method_id: I3CalibrationMethodId) -> np.ndarray:
    """I3 calibration 手法を OOF プールへ適用し、校正後確率を返す."""
    raw = _clip_proba(pool["pred_proba_raw"].to_numpy())
    y = pd.to_numeric(pool["target_win"], errors="coerce").fillna(0).astype(int).to_numpy()
    race_ids = pool["race_id"]

    if method_id == "c0_raw":
        return raw
    if method_id == "c1_platt":
        return _clip_proba(pool["pred_proba_platt"].to_numpy())

    if method_id == "c2_isotonic":
        iso = IsotonicRegression(out_of_bounds="clip")
        iso.fit(raw, y)
        return _clip_proba(iso.predict(raw))

    if method_id == "c3_beta":
        logit = _logit(raw).reshape(-1, 1)
        lr = LogisticRegression(max_iter=1000)
        lr.fit(logit, y)
        return _clip_proba(_sigmoid(lr.decision_function(logit)))

    if method_id == "c4_race_wise":
        return _race_wise_normalize(raw, race_ids)

    odds_bands = _odds_band_series(pool)
    pop_bands = _popularity_band_series(pool)

    if method_id == "c5_odds_band":
        scales = _fit_band_scales(raw, odds_bands, y)
        return _apply_band_scales(raw, odds_bands, scales)

    if method_id == "c6_popularity_band":
        scales = _fit_band_scales(raw, pop_bands, y)
        return _apply_band_scales(raw, pop_bands, scales)

    if method_id == "c7_race_wise_odds_band":
        normed = _race_wise_normalize(raw, race_ids)
        scales = _fit_band_scales(normed, odds_bands, y)
        return _apply_band_scales(normed, odds_bands, scales)

    if method_id == "c8_race_wise_popularity_band":
        normed = _race_wise_normalize(raw, race_ids)
        scales = _fit_band_scales(normed, pop_bands, y)
        return _apply_band_scales(normed, pop_bands, scales)

    msg = f"未対応 calibration method: {method_id}"
    raise ValueError(msg)


def _safe_roc_auc(y: pd.Series, p: pd.Series) -> float | None:
    if y.nunique() < 2:
        return None
    return float(roc_auc_score(y, p))


def _compute_ece(y: pd.Series, p: pd.Series) -> float | None:
    if y.nunique() < 2 or len(p) < CALIBRATION_BIN_COUNT * 5:
        return None
    fraction_pos, mean_pred = calibration_curve(y, p, n_bins=CALIBRATION_BIN_COUNT, strategy="quantile")
    bins = [
        {"bin": idx, "mean_pred": float(pred), "actual_rate": float(actual)}
        for idx, (actual, pred) in enumerate(zip(fraction_pos, mean_pred, strict=True), start=1)
    ]
    ece_obj = _compute_ece_from_calibration_bins(cast(list[dict[str, object]], bins))
    val = ece_obj.get("ece")
    return float(val) if isinstance(val, (int, float)) else None


def compute_ev_band_diagnostics(
    pool: pd.DataFrame,
    proba: np.ndarray,
    *,
    purchase_odds: pd.Series | np.ndarray | None = None,
) -> dict[str, object]:
    """EV 帯別 ROI と predicted EV vs realized ROI 単調性を算出する."""
    if purchase_odds is None:
        odds = pd.to_numeric(pool[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    else:
        odds = pd.to_numeric(purchase_odds, errors="coerce")
        if isinstance(purchase_odds, pd.Series):
            odds = odds.reindex(pool.index)
    y = pd.to_numeric(pool["target_win"], errors="coerce").fillna(0).astype(int)
    payout = pd.to_numeric(pool.get("win_payout", pd.Series(0, index=pool.index)), errors="coerce").fillna(0.0)
    valid = odds > 0
    if not valid.any():
        return {"available": False, "reason": "no_valid_odds"}

    eri = proba[valid.to_numpy()] * odds[valid].to_numpy() * (1.0 - DEFAULT_SLIPPAGE)
    ev = eri - 1.0
    bands = pd.Series([assign_ev_band(float(v)) for v in eri], index=pool.index[valid])
    work = pd.DataFrame(
        {
            "eri": eri,
            "ev": ev,
            "ev_band": bands.values,
            "target_win": y[valid].to_numpy(),
            "win_payout": payout[valid].to_numpy(),
        }
    )
    stake = 100.0
    rows: list[dict[str, object]] = []
    realized_by_band: dict[str, float] = {}
    predicted_by_band: dict[str, float] = {}
    for band in EV_BAND_ORDER:
        grp = work[work["ev_band"] == band]
        if grp.empty:
            continue
        n = len(grp)
        total_stake = stake * n
        total_return = float(grp.loc[grp["target_win"] == 1, "win_payout"].sum())
        roi = total_return / total_stake if total_stake > 0 else 0.0
        rows.append(
            {
                "ev_band": band,
                "n_rows": n,
                "mean_eri": float(grp["eri"].mean()),
                "mean_ev": float(grp["ev"].mean()),
                "realized_roi": roi,
                "win_rate": float(grp["target_win"].mean()),
            }
        )
        realized_by_band[band] = roi
        predicted_by_band[band] = float(grp["ev"].mean())

    order = [b for b in EV_BAND_ORDER if b in realized_by_band]
    inversions = 0
    pairs = 0
    for i in range(len(order) - 1):
        left, right = order[i], order[i + 1]
        pairs += 1
        if realized_by_band[right] < realized_by_band[left]:
            inversions += 1
    pred_inversions = 0
    for i in range(len(order) - 1):
        left, right = order[i], order[i + 1]
        if predicted_by_band[right] < predicted_by_band[left]:
            pred_inversions += 1

    return {
        "available": True,
        "by_ev_band": rows,
        "realized_roi_monotonic": inversions == 0,
        "realized_roi_inversions": inversions,
        "realized_roi_pairs": pairs,
        "predicted_ev_monotonic": pred_inversions == 0,
        "predicted_ev_inversions": pred_inversions,
    }


def compute_i3_method_metrics(pool: pd.DataFrame, proba: np.ndarray) -> dict[str, object]:
    """単一 calibration 手法の Layer1 + EV 指標を算出する."""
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

    with tempfile.TemporaryDirectory(prefix="i3_metrics_") as tmpdir:
        tmp_paths: dict[str, Path] = {}
        for window_label, grp in work.groupby("window", observed=True):
            tmp_path = Path(tmpdir) / f"oof_predictions_{window_label}.csv"
            grp.to_csv(tmp_path, index=False)
            tmp_paths[str(window_label)] = tmp_path
        ranking = compute_oof_ranking_metrics(oof_paths=tuple(tmp_paths.values()))
        race_wise = compute_race_wise_auc_metrics(window_to_path=tmp_paths)

    return {
        "win_auc": win_auc,
        "pr_auc": pr_auc,
        "log_loss": ll,
        "brier_score": brier,
        "ece": ece,
        "ranking": ranking,
        "race_wise_auc": race_wise,
        "ev_band": ev_diag,
    }


def write_calibrated_oof_windows(
    pool: pd.DataFrame,
    proba: np.ndarray,
    *,
    source: I3OofSource,
    method_id: I3CalibrationMethodId,
    output_root: Path = DEFAULT_CALIBRATED_OOF_ROOT,
) -> dict[str, Path]:
    """calibration 適用後 OOF を window 別 CSV に書き出す (BT 用)."""
    out_dir = output_root / source / method_id
    out_dir.mkdir(parents=True, exist_ok=True)
    work = pool.copy()
    work["pred_proba"] = proba
    paths: dict[str, Path] = {}
    for window_label, grp in work.groupby("window", observed=True):
        key = str(window_label)
        path = out_dir / f"oof_predictions_{key}.csv"
        grp.drop(columns=["pred_proba_raw", "pred_proba_platt", "oof_source"], errors="ignore").to_csv(
            path, index=False
        )
        paths[key] = path
    return paths


def _score_method(metrics: dict[str, object]) -> float:
    rank_dict = as_dict(metrics.get("ranking"))
    ev_dict = as_dict(metrics.get("ev_band"))
    ndcg = rank_dict.get("ndcg_at_3_mean")
    top1 = rank_dict.get("top1_win_rate")
    ece = metrics.get("ece")
    score = 0.0
    if isinstance(ndcg, (int, float)):
        score += float(ndcg) * 100.0
    if isinstance(top1, (int, float)):
        score += float(top1) * 50.0
    if isinstance(ece, (int, float)):
        score -= float(ece) * 20.0
    if ev_dict.get("realized_roi_monotonic"):
        score += 5.0
    return score


def _run_reference_backtest(
    window_to_path: dict[str, Path],
    *,
    note: str,
    output_path: Path,
) -> dict[str, object]:
    supplements = resolve_settlement_supplements(
        window_to_path=window_to_path,
        settlement_dir=DEFAULT_SETTLEMENT_SUBDIR,
        export_missing=True,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    artifact = build_unified_longterm_artifact(
        window_to_path=window_to_path,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=cfg,
        note=note,
    )
    save_unified_longterm_artifact(artifact, output_path)
    presets = artifact.get("presets")
    summary: dict[str, object] = {"output_path": str(output_path)}
    if isinstance(presets, list):
        for row in presets:
            if not isinstance(row, dict):
                continue
            key = row.get("key")
            if isinstance(key, str):
                summary[key] = {
                    "roi": row.get("roi"),
                    "purchase_rate": row.get("purchase_rate"),
                    "total_profit": row.get("total_profit"),
                }
    return summary


def build_layer1_t6_i3_calibration_artifact(
    *,
    with_backtest: bool = False,
    bt_methods: tuple[I3CalibrationMethodId, ...] | None = None,
) -> I3CalibrationComparisonArtifact:
    """I3 calibration 全組合せ (I2-0 / I2-2 x C0-C8) の比較 artifact を構築する."""
    results: dict[str, object] = {}
    ranking_by_source: dict[str, object] = {}
    backtest: dict[str, object] = {}

    for source in I3_OOF_SOURCES:
        pool = load_i3_calibration_pool(source=source)
        source_results: dict[str, object] = {}
        scored: list[tuple[str, float, dict[str, object]]] = []
        for method_id in I3_CALIBRATION_METHODS:
            proba = apply_i3_calibration(pool, method_id)
            metrics = compute_i3_method_metrics(pool, proba)
            source_results[method_id] = {
                "label": I3_METHOD_LABELS[method_id],
                "metrics": metrics,
            }
            scored.append((method_id, _score_method(metrics), metrics))

        scored.sort(key=lambda item: item[1], reverse=True)
        ranking_by_source[source] = [
            {"method_id": mid, "score": score, "win_auc": m.get("win_auc"), "ece": m.get("ece")}
            for mid, score, m in scored
        ]
        results[source] = source_results

        if with_backtest:
            methods_for_bt = bt_methods or I3_CALIBRATION_METHODS
            source_bt: dict[str, object] = {}
            for method_id in methods_for_bt:
                proba = apply_i3_calibration(pool, method_id)
                paths = write_calibrated_oof_windows(pool, proba, source=source, method_id=method_id)
                bt_path = DEFAULT_BT_JSON.with_name(f"layer1_t6_i3_calibration_bt_{source}_{method_id}_20260603.json")
                source_bt[method_id] = _run_reference_backtest(
                    paths,
                    note=(f"I3 calibration BT source={source} method={method_id}。戦略パラメータ調整なし。"),
                    output_path=bt_path,
                )
            backtest[source] = source_bt

    i2_0_rank = ranking_by_source.get("i2_0")
    best_i2_0 = i2_0_rank[0] if isinstance(i2_0_rank, list) and i2_0_rank else None
    best_method = as_dict(best_i2_0).get("method_id") if isinstance(best_i2_0, dict) else None

    judgment: dict[str, object] = {
        "i2_3_skipped": True,
        "recommended_next": "i3_calibration_complete_then_branch",
        "best_method_i2_0": best_method,
        "proceed_i4_if_i3_fails": True,
        "note": (
            "I2-3 は見送り。I3 で ECE 改善かつ NDCG/Top1 大きく悪化しない手法を選ぶ。"
            "改善しなければ I4 (odds drift / EV 再スケール) へ。"
        ),
    }

    return cast(
        I3CalibrationComparisonArtifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": APPROACH,
            "approach_version": APPROACH_VERSION,
            "phase": "I3_calibration",
            "oof_sources": list(I3_OOF_SOURCES),
            "methods": list(I3_CALIBRATION_METHODS),
            "method_labels": I3_METHOD_LABELS,
            "source_labels": I3_SOURCE_LABELS,
            "results": results,
            "ranking_by_source": ranking_by_source,
            "judgment": judgment,
            "backtest": backtest,
            "prohibition": [
                "D6_t6 gate 再チューニング",
                "EV 帯閾値再探索",
                "券種調整",
                "adoption / freeze / shadow run / 本番投入",
            ],
        },
    )


def save_layer1_t6_i3_calibration_artifact(artifact: I3CalibrationComparisonArtifact, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def _preset_roi(block: dict[str, object], key: str) -> str:
    preset = block.get(key)
    if isinstance(preset, dict):
        return _fmt_pct(as_dict(preset).get("roi"))
    return "—"


def render_layer1_t6_i3_calibration_markdown(artifact: I3CalibrationComparisonArtifact) -> str:
    lines: list[str] = [
        "# Layer1 I3: calibration comparison",
        "",
        f"- generated_at: `{artifact.get('generated_at', '')}`",
        "- I2-3: **見送り**",
        "- 対象 OOF: I2-0 (baseline), I2-2 (AUC/PR微改善)",
        "",
    ]
    for source in I3_OOF_SOURCES:
        labels = artifact.get("source_labels")
        label = labels.get(source, source) if isinstance(labels, dict) else source
        lines.extend([f"## {source}: {label}", ""])
        lines.append("| method | AUC | PR-AUC | Log Loss | Brier | ECE | NDCG@3 | Top1 | EV単調 |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
        results = artifact.get("results")
        src = results.get(source) if isinstance(results, dict) else None
        if not isinstance(src, dict):
            continue
        src_map = cast(dict[str, object], src)
        for method_id in I3_CALIBRATION_METHODS:
            block = src_map.get(method_id)
            if not isinstance(block, dict):
                continue
            block_dict = as_dict(block)
            metrics_obj = block_dict.get("metrics")
            if not isinstance(metrics_obj, dict):
                continue
            metrics = as_dict(metrics_obj)
            rank = as_dict(metrics.get("ranking"))
            ev_dict = as_dict(metrics.get("ev_band"))
            mono = "OK" if ev_dict.get("realized_roi_monotonic") else "NG"
            lines.append(
                f"| {method_id} | {_fmt(metrics.get('win_auc'))} | {_fmt(metrics.get('pr_auc'))} | "
                f"{_fmt(metrics.get('log_loss'))} | {_fmt(metrics.get('brier_score'))} | "
                f"{_fmt(metrics.get('ece'))} | {_fmt(rank.get('ndcg_at_3_mean'))} | "
                f"{_fmt_pct(rank.get('top1_win_rate'))} | {mono} |"
            )
        lines.append("")

    lines.extend(["## 判定", ""])
    judgment = artifact.get("judgment")
    if isinstance(judgment, dict):
        lines.append(f"- I2-3: 見送り (`i2_3_skipped={judgment.get('i2_3_skipped')}`)")
        lines.append(f"- I2-0 ベスト手法 (composite): `{judgment.get('best_method_i2_0')}`")
        lines.append(f"- 注記: {judgment.get('note', '')}")

    bt = artifact.get("backtest")
    if isinstance(bt, dict) and bt:
        lines.extend(["", "## 4 preset BT 参考値 (D6 ROI)", ""])
        lines.append("| source | method | standard | v3 | D3 | D6 |")
        lines.append("| --- | --- | ---: | ---: | ---: | ---: |")
        for source in I3_OOF_SOURCES:
            src_bt = bt.get(source)
            if not isinstance(src_bt, dict):
                continue
            for method_id, block in src_bt.items():
                if not isinstance(block, dict):
                    continue
                lines.append(
                    f"| {source} | {method_id} | {_preset_roi(as_dict(block), 'standard')} | "
                    f"{_preset_roi(as_dict(block), 'candidate_standard_v3')} | "
                    f"{_preset_roi(as_dict(block), 'v31_d3')} | {_preset_roi(as_dict(block), 'v31_d6')} |"
                )

    lines.extend(["", "## 禁止 (継続)", ""])
    for item in artifact.get("prohibition", []) if isinstance(artifact.get("prohibition"), list) else []:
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
