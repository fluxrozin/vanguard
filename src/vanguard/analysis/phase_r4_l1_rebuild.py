"""Phase R4: L1 校正第3ラウンド · 特徴量監査 · lineage 固定."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.layer1_t6_i3_calibration import (
    BAND_SCALE_CLIP,
    _clip_proba,
    _race_wise_normalize,
)
from vanguard.analysis.layer1_t6_i3b_calibration import _apply_isotonic_holdout
from vanguard.analysis.layer1_t6_i5_preset_backtest import adopted_i5_pipeline_spec
from vanguard.analysis.layer1_t6_market_features import (
    DEFAULT_LAYER1_T6_MARKET_STAGE,
    T6_MARKET_FEATURE_SPECS,
    T6_NATIVE_MARKET_FEATURE_NAMES,
)
from vanguard.analysis.layer1_t6_q2_calibration import (
    Q2_EVAL_WINDOWS,
    _apply_band_holdout,
    _apply_low_proba_band_holdout,
    _fit_pool_for_target,
    _run_pro_quint_backtest,
    apply_q2_holdout_calibration,
    compute_calibration_bin_table,
    compute_q2_method_metrics,
    load_q2_calibration_pool,
    write_q2_calibrated_oof_windows,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_q3_execution_layer import Q2_ADOPTED_METHOD

logger = structlog.get_logger()

APPROACH = "phase_r4_l1_rebuild"
APPROACH_VERSION = "phase_r4_l1_rebuild_v1"

Q2_BASELINE_METHOD = Q2_ADOPTED_METHOD  # c8_race_wise_popularity_band

R4CalibrationMethodId = Literal[
    "c8_baseline",
    "c9_favorite1_band_scale",
    "c10_c8_isotonic_stack",
    "c11_low_proba_then_c8",
]

R4_METHODS: tuple[R4CalibrationMethodId, ...] = (
    "c8_baseline",
    "c9_favorite1_band_scale",
    "c10_c8_isotonic_stack",
    "c11_low_proba_then_c8",
)

R4_METHOD_LABELS: dict[R4CalibrationMethodId, str] = {
    "c8_baseline": "Q2 採用 c8 再現 (LOO eval · 第3ラウンド baseline)",
    "c9_favorite1_band_scale": "race-wise + 1番人気帯スケール (R2/R3 1番人気弱点対応)",
    "c10_c8_isotonic_stack": "c8 後 isotonic スタック (LOO holdout)",
    "c11_low_proba_then_c8": "低確率ビン帯別 + c8 人気帯 (LOO holdout)",
}

R4_BT_METHODS: tuple[R4CalibrationMethodId, ...] = (
    "c8_baseline",
    "c9_favorite1_band_scale",
    "c10_c8_isotonic_stack",
    "c11_low_proba_then_c8",
)

DEFAULT_CALIBRATED_OOF_ROOT = Path("artifacts/baseline_r4_calibrated")
DEFAULT_JSON = Path("artifacts/monitoring/phase_r_r4_l1_rebuild_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_r_r4_l1_rebuild_20260605.md")
DEFAULT_R1_JSON = Path("artifacts/monitoring/phase_r_r1_pipeline_audit_20260605.json")


class PhaseR4Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    lineage: dict[str, object]
    feature_audit: dict[str, object]
    r1_remediation: dict[str, object]
    calibration_round3: dict[str, object]
    metrics: dict[str, object]
    calibration_bins: dict[str, object]
    pro_quint_bt: dict[str, object]
    artifact_paths: dict[str, object]
    g_r4: dict[str, object]
    notes: list[str]


def _popularity_series(frame: pd.DataFrame) -> pd.Series:
    if "pre_race_popularity_t6" in frame.columns:
        return pd.to_numeric(frame["pre_race_popularity_t6"], errors="coerce")
    return pd.to_numeric(frame["popularity"], errors="coerce")


def _apply_favorite1_band_scale_holdout(
    fit_pool: pd.DataFrame,
    target_pool: pd.DataFrame,
    target_raw: np.ndarray,
) -> np.ndarray:
    """1番人気帯のみ actual/mean スケール (race-wise 正規化後)."""
    fit_raw = _clip_proba(fit_pool["pred_proba_raw"].to_numpy())
    fit_y = pd.to_numeric(fit_pool["target_win"], errors="coerce").fillna(0).astype(int).to_numpy()
    fit_proba = _race_wise_normalize(fit_raw, fit_pool["race_id"])
    target_proba = _race_wise_normalize(_clip_proba(target_raw), target_pool["race_id"])

    pop_fit = _popularity_series(fit_pool)
    pop_tgt = _popularity_series(target_pool)
    mask_fit = pop_fit == 1
    scale = 1.0
    if int(mask_fit.sum()) >= 30:
        mean_p = float(fit_proba[mask_fit.to_numpy()].mean())
        actual = float(fit_y[mask_fit.to_numpy()].mean())
        if mean_p > 1e-9:
            scale = float(np.clip(actual / mean_p, *BAND_SCALE_CLIP))

    out = target_proba.copy()
    mask_tgt = (pop_tgt == 1).to_numpy()
    out[mask_tgt] = out[mask_tgt] * scale
    return _clip_proba(out)


def _apply_c8_isotonic_stack_holdout(
    fit_pool: pd.DataFrame,
    target_pool: pd.DataFrame,
    target_raw: np.ndarray,
) -> np.ndarray:
    """c8 出力に対して isotonic 再校正."""
    fit_c8 = _apply_band_holdout(fit_pool, fit_pool, band_kind="popularity", race_wise_first=True)
    tgt_work = target_pool.copy()
    tgt_work["pred_proba_raw"] = target_raw
    target_c8 = _apply_band_holdout(fit_pool, tgt_work, band_kind="popularity", race_wise_first=True)
    fit_for_iso = fit_pool.copy()
    fit_for_iso["pred_proba_raw"] = fit_c8
    return _apply_isotonic_holdout(fit_for_iso, target_c8)


def _apply_low_proba_then_c8_holdout(
    fit_pool: pd.DataFrame,
    target_pool: pd.DataFrame,
    target_raw: np.ndarray,
) -> np.ndarray:
    """低確率ビン補正の後に c8 人気帯校正."""
    low_target = _apply_low_proba_band_holdout(fit_pool, target_pool, target_raw)
    tgt2 = target_pool.copy()
    tgt2["pred_proba_raw"] = low_target
    fit_low = _apply_low_proba_band_holdout(
        fit_pool,
        fit_pool,
        _clip_proba(fit_pool["pred_proba_raw"].to_numpy()),
    )
    fit2 = fit_pool.copy()
    fit2["pred_proba_raw"] = fit_low
    return _apply_band_holdout(fit2, tgt2, band_kind="popularity", race_wise_first=True)


def apply_r4_holdout_calibration(pool: pd.DataFrame, method_id: R4CalibrationMethodId) -> np.ndarray:
    """leave-one-eval-window-out で第3ラウンド校正を適用する."""
    if method_id == "c8_baseline":
        return apply_q2_holdout_calibration(pool, "c8_race_wise_popularity_band")

    out = np.zeros(len(pool), dtype=float)
    for target_window in Q2_EVAL_WINDOWS:
        target_mask = pool["window"] == target_window
        if not target_mask.any():
            continue
        target_pool = pool.loc[target_mask]
        target_raw = _clip_proba(target_pool["pred_proba_raw"].to_numpy())
        fit_pool = _fit_pool_for_target(pool, target_window)
        if fit_pool.empty:
            msg = f"calibrator fit 用プールが空: target={target_window}"
            raise ValueError(msg)

        if method_id == "c9_favorite1_band_scale":
            calibrated = _apply_favorite1_band_scale_holdout(fit_pool, target_pool, target_raw)
        elif method_id == "c10_c8_isotonic_stack":
            calibrated = _apply_c8_isotonic_stack_holdout(fit_pool, target_pool, target_raw)
        elif method_id == "c11_low_proba_then_c8":
            calibrated = _apply_low_proba_then_c8_holdout(fit_pool, target_pool, target_raw)
        else:
            msg = f"未対応 R4 method: {method_id}"
            raise ValueError(msg)

        out[target_mask.to_numpy()] = calibrated
    return _clip_proba(out)


def build_lineage_section() -> dict[str, object]:
    """I2/I3/Q2/c8 lineage を固定."""
    i5 = adopted_i5_pipeline_spec()
    return {
        "phase_i": {
            "i2_stage": DEFAULT_LAYER1_T6_MARKET_STAGE,
            "i3_calibration": "I3/I3b LOO race-wise + band",
            "i5_oof_source": i5.get("oof_source"),
            "i5_manifest": str(i5.get("manifest_path", "")),
        },
        "phase_q": {
            "q2_round": 2,
            "q2_adopted_method": Q2_BASELINE_METHOD,
            "q2_eval_windows": list(Q2_EVAL_WINDOWS),
        },
        "phase_r": {
            "r4_round": 3,
            "r4_baseline_method": "c8_baseline",
            "fit_windows": list(Q2_EVAL_WINDOWS),
            "holdout_fit_excluded": ["sealed_2026Q2", "sealed_2026Q1"],
        },
    }


def build_feature_audit_section() -> dict[str, object]:
    """t6-native 特徴量監査 (再計測は lineage 固定 · WF 本体は再実行しない)."""
    specs = [
        {
            "name": spec["name"],
            "phase": spec.get("phase"),
            "legacy_equivalent": spec.get("legacy_equivalent"),
            "description": spec.get("description"),
        }
        for spec in T6_MARKET_FEATURE_SPECS
    ]
    return {
        "market_stage": DEFAULT_LAYER1_T6_MARKET_STAGE,
        "t6_native_feature_count": len(T6_NATIVE_MARKET_FEATURE_NAMES),
        "t6_native_features": list(T6_NATIVE_MARKET_FEATURE_NAMES),
        "feature_specs": specs,
        "note": "WF 再学習は本 R4 スコープ外。I5 凍結 OOF 上で校正第3ラウンドのみ評価する。",
    }


def build_r1_remediation_section(*, r1_json: Path = DEFAULT_R1_JSON) -> dict[str, object]:
    """R1 waiver: eval fit から sealed holdout を除外."""
    remediation: dict[str, object] = {
        "waiver_id": "eval_2026H1_sealed_2026Q2_overlap",
        "action": "Q2/R4 calibrator fit は eval 2023_2024 + 2024_2025 のみ使用",
        "eval_2026H1_in_fit_pool": False,
        "sealed_2026Q1_in_fit_pool": False,
        "sealed_2026Q2_in_fit_pool": False,
        "r_g5_holdout_only": "sealed_2026Q2",
    }
    if r1_json.is_file():
        r1 = json.loads(r1_json.read_text(encoding="utf-8"))
        waivers = as_list(r1.get("waivers"))
        remediation["r1_waivers"] = waivers
    return remediation


def evaluate_g_r4(
    *,
    c8_bins: dict[str, object],
    candidate_bins: dict[str, object],
    c8_eri_125_pct: float,
    candidate_eri_125_pct: float | None,
    c8_ev_monotonic: bool,
    candidate_ev_monotonic: bool,
) -> dict[str, object]:
    """G-R4: eval 窓 ECE 改善 · ERI 逆転非悪化 (c8 baseline 比較)."""
    c8_ece = as_float(c8_bins.get("ece"), default=999.0)
    cand_ece = as_float(candidate_bins.get("ece"), default=999.0)
    c8_low = as_float(c8_bins.get("low_bins_mean_abs_gap_pct"), default=999.0)
    cand_low = as_float(candidate_bins.get("low_bins_mean_abs_gap_pct"), default=999.0)
    eri_c8 = c8_eri_125_pct
    eri_cand = candidate_eri_125_pct if candidate_eri_125_pct is not None else 0.0

    checks = {
        "ece_improved_vs_c8": cand_ece < c8_ece - 1e-6,
        "low_bins_gap_improved_vs_c8": cand_low < c8_low - 0.05,
        "eri_125_non_worse_vs_c8": eri_cand >= eri_c8 - 0.5,
        "ev_band_monotonic_preserved": candidate_ev_monotonic or not c8_ev_monotonic,
        "validation_roi_not_adoption_basis": True,
    }
    calibration_ok = checks["ece_improved_vs_c8"] and checks["low_bins_gap_improved_vs_c8"]
    eri_ok = checks["eri_125_non_worse_vs_c8"]
    adopt = calibration_ok and eri_ok
    return {
        "verdict": "PASS" if adopt else "NG",
        "adopt_for_r5": adopt,
        "checks": checks,
        "baseline_c8": {
            "ece": c8_ece,
            "low_bins_mean_abs_gap_pct": c8_low,
            "eri_125_recovery_pct": eri_c8,
            "ev_band_monotonic": c8_ev_monotonic,
        },
        "candidate": {
            "ece": cand_ece,
            "low_bins_mean_abs_gap_pct": cand_low,
            "eri_125_recovery_pct": eri_cand,
            "ev_band_monotonic": candidate_ev_monotonic,
        },
        "note": (
            "validation ROI 100% 超は採用根拠にならない。採用判断は sealed_2026Q2 holdout (R-G5) のみ。"
            "c8 (Q2 採用) を baseline とし ECE · 低ビン gap 改善と ERI 1.25+ 非悪化を要求する。"
        ),
    }


def build_phase_r4_artifact(
    *,
    with_pro_quint_backtest: bool = True,
    r1_json: Path = DEFAULT_R1_JSON,
) -> PhaseR4Artifact:
    """R4 artifact を構築する."""
    pool = load_q2_calibration_pool()
    metrics: dict[str, object] = {}
    calibration_bins: dict[str, object] = {}
    pro_quint_bt: dict[str, object] = {}
    artifact_paths: dict[str, object] = {"oof_root": str(DEFAULT_CALIBRATED_OOF_ROOT)}

    g_r4_by_method: dict[str, object] = {}
    best_method: str | None = None
    c8_bins: dict[str, object] = {}
    c8_eri = 0.0
    c8_ev_mono = False

    for method_id in R4_METHODS:
        proba = apply_r4_holdout_calibration(pool, method_id)
        m = compute_q2_method_metrics(pool, proba)
        bins = compute_calibration_bin_table(pool, proba)
        metrics[method_id] = m
        calibration_bins[method_id] = bins
        paths = write_q2_calibrated_oof_windows(
            pool,
            proba,
            method_id=method_id,
            output_root=DEFAULT_CALIBRATED_OOF_ROOT,
        )
        artifact_paths[method_id] = {k: str(v) for k, v in paths.items()}

        if with_pro_quint_backtest and method_id in R4_BT_METHODS:
            bt_path = Path(f"artifacts/monitoring/phase_r_r4_pro_quint_bt_{method_id}_20260605.json")
            pro_quint_bt[method_id] = _run_pro_quint_backtest(paths, method_id=method_id, output_path=bt_path)

        if method_id == "c8_baseline":
            c8_bins = bins
            bt = as_dict(pro_quint_bt.get(method_id))
            eri = as_float(bt.get("standard_eri_125_recovery_pct"))
            if eri is not None:
                c8_eri = eri
            ev = as_dict(m.get("ev_band"))
            c8_ev_mono = bool(ev.get("realized_roi_monotonic"))

    for method_id in R4_METHODS:
        if method_id == "c8_baseline":
            continue
        bt = as_dict(pro_quint_bt.get(method_id))
        eri = as_float(bt.get("standard_eri_125_recovery_pct"))
        ev = as_dict(as_dict(metrics.get(method_id)).get("ev_band"))
        g = evaluate_g_r4(
            c8_bins=c8_bins,
            candidate_bins=as_dict(calibration_bins.get(method_id)),
            c8_eri_125_pct=c8_eri,
            candidate_eri_125_pct=eri,
            c8_ev_monotonic=c8_ev_mono,
            candidate_ev_monotonic=bool(ev.get("realized_roi_monotonic")),
        )
        g_r4_by_method[method_id] = g
        if g.get("verdict") == "PASS" and best_method is None:
            best_method = method_id

    overall = "PASS" if best_method else "NG"
    notes = [
        "校正 fit は eval 2023_2024 + 2024_2025 のみ (R1 waiver remediation)。",
        "sealed_2026Q1/Q2 は fit に含めない。",
        "validation ROI 100% 超は採用根拠にならない (R-G4 明文化)。",
    ]
    if best_method:
        notes.append(f"R5 候補: {best_method} (G-R4 PASS · holdout 検証は R5/R-G5)")
    else:
        notes.append("G-R4 NG — R5 は c8_baseline 温存で再接続 BT")

    return PhaseR4Artifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        lineage=build_lineage_section(),
        feature_audit=build_feature_audit_section(),
        r1_remediation=build_r1_remediation_section(r1_json=r1_json),
        calibration_round3={
            "baseline": Q2_BASELINE_METHOD,
            "methods": {k: R4_METHOD_LABELS[k] for k in R4_METHODS},
            "eval_windows": list(Q2_EVAL_WINDOWS),
        },
        metrics=metrics,
        calibration_bins=calibration_bins,
        pro_quint_bt=pro_quint_bt,
        artifact_paths=artifact_paths,
        g_r4={
            "by_method": g_r4_by_method,
            "overall_verdict": overall,
            "best_method": best_method,
            "baseline_method": "c8_baseline",
        },
        notes=notes,
    )


def render_phase_r4_markdown(artifact: PhaseR4Artifact) -> str:
    """R4 evidence Markdown."""
    lineage = as_dict(artifact.get("lineage"))
    feat = as_dict(artifact.get("feature_audit"))
    g_r4 = as_dict(artifact.get("g_r4"))
    bins_all = as_dict(artifact.get("calibration_bins"))
    bt_all = as_dict(artifact.get("pro_quint_bt"))
    methods = as_dict(as_dict(artifact.get("calibration_round3")).get("methods"))

    def_lines = "\n".join(f"| `{k}` | {v} |" for k, v in methods.items())
    metric_lines: list[str] = []
    for method_id in R4_METHODS:
        b = as_dict(bins_all.get(method_id))
        bt = as_dict(bt_all.get(method_id))
        gm = as_dict(as_dict(g_r4.get("by_method")).get(method_id))
        verdict = gm.get("verdict", "baseline") if method_id != "c8_baseline" else "baseline"
        metric_lines.append(
            f"| {method_id} | {as_float(b.get('ece')):.4f} | "
            f"{as_float(b.get('low_bins_mean_abs_gap_pct')):.2f} | "
            f"{as_float(bt.get('standard_eri_125_recovery_pct')):.1f} | "
            f"{as_float(bt.get('standard_combined_roi')) * 100:.1f}% | {verdict} |"
        )

    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))
    v37_plan_link = (
        "[`v37_phase_r_l1_pipeline_rebuild.md`]"
        "(../../../docs/history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)"
    )

    return f"""# Phase R R4 — L1 校正第3ラウンド · 特徴量監査

- generated_at: `{artifact.get("generated_at")}`
- plan: {v37_plan_link}

## 1. G-R4 判定

- overall_verdict: **{g_r4.get("overall_verdict")}**
- best_method: **{g_r4.get("best_method") or "なし (c8 温存)"}**
- baseline: **c8_baseline** (Q2 `{Q2_BASELINE_METHOD}`)

## 2. Lineage

- I5 OOF: `{as_dict(lineage.get("phase_i")).get("i5_oof_source")}`
- Q2 採用: `{as_dict(lineage.get("phase_q")).get("q2_adopted_method")}`
- R4 fit 窓: eval のみ · holdout 除外

## 3. 特徴量監査

- market_stage: **{feat.get("market_stage")}**
- t6_native 列数: **{feat.get("t6_native_feature_count")}**

## 4. 校正第3候補

| method | 定義 |
| --- | --- |
{def_lines}

## 5. 指標 (eval 窓 LOO)

| method | ECE | low-bin gap pt | ERI 1.25+ % | eval ROI | G-R4 |
| --- | ---: | ---: | ---: | ---: | --- |
{chr(10).join(metric_lines)}

## 6. 注意

{note_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def write_phase_r4_evidence(
    artifact: PhaseR4Artifact,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseR4Artifact:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_phase_r4_markdown(artifact), encoding="utf-8")
    return artifact


def run_phase_r4_l1_rebuild(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    with_pro_quint_backtest: bool = True,
    r1_json: Path = DEFAULT_R1_JSON,
) -> PhaseR4Artifact:
    """R4 バッチ."""
    artifact = build_phase_r4_artifact(with_pro_quint_backtest=with_pro_quint_backtest, r1_json=r1_json)
    write_phase_r4_evidence(artifact, json_path=json_path, md_path=md_path)
    g_r4 = as_dict(artifact.get("g_r4"))
    logger.info(
        "phase_r4_complete",
        verdict=g_r4.get("overall_verdict"),
        best_method=g_r4.get("best_method"),
        json_path=str(json_path),
    )
    return artifact
