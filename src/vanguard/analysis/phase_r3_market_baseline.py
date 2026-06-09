"""Phase R3: 市場オッズ baseline vs モデル (pro_quint 標準)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.edges import baseline_popularity_roi
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_q3_execution_layer import resolve_q2_c8_window_paths
from vanguard.analysis.phase_q6_holdout_gate import HOLDOUT_OOF_OUT, SEALED_WINDOW_KEY

logger = structlog.get_logger()

STAKE_PER_RACE_JPY = 3000
PRESET_KEY_STANDARD = "standard"

DEFAULT_PRO_QUINT_JSON = Path("artifacts/monitoring/pro_preset_quint_longterm_20260604.json")
DEFAULT_Q6_GATE_JSON = Path("artifacts/monitoring/phase_q_q6_holdout_gate_20260604.json")
DEFAULT_R2_JSON = Path("artifacts/monitoring/phase_r_r2_holdout_failure_decomposition_20260605.json")
DEFAULT_JSON = Path("artifacts/monitoring/phase_r_r3_market_baseline_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_r_r3_market_baseline_20260605.md")

BASELINE_DEFINITIONS: dict[str, str] = {
    "fav1_win": "1番人気単勝 · レースあたり固定 3000 円",
    "implied_top1_win": "レース内 implied prob (1/odds 正規化) 1位の単勝 · 3000 円/レース",
    "implied_top3_win": "implied prob 上位3頭に均等配分 (1000 円 x 3) · 単勝",
}


class PhaseR3Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    baseline_definitions: dict[str, str]
    stake_per_race_jpy: int
    windows: list[dict[str, object]]
    model_vs_baseline: list[dict[str, object]]
    band_comparison_diagnostic_q1: list[dict[str, object]]
    underperforming_bands: list[dict[str, object]]
    g_r3: dict[str, object]
    notes: list[str]


def load_oof(path: Path) -> pd.DataFrame:
    """OOF CSV を読み込み必須列を整える."""
    if not path.is_file():
        msg = f"OOF が無い: {path}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(path)
    for col in ("race_id", "horse_number", "odds", "popularity", "target_win", "win_payout"):
        if col not in frame.columns:
            msg = f"OOF に {col} 列が必要: {path}"
            raise ValueError(msg)
    frame["race_id"] = frame["race_id"].astype(str).str.strip()
    frame["odds"] = pd.to_numeric(frame["odds"], errors="coerce")
    frame["popularity"] = pd.to_numeric(frame["popularity"], errors="coerce")
    frame["target_win"] = pd.to_numeric(frame["target_win"], errors="coerce").fillna(0).astype(int)
    frame["win_payout"] = pd.to_numeric(frame["win_payout"], errors="coerce").fillna(0.0)
    return frame


def attach_implied_prob(frame: pd.DataFrame) -> pd.DataFrame:
    """レース内正規化 implied probability を付与する."""
    out = frame.copy()
    odds = out["odds"].clip(lower=1.01)
    raw = 1.0 / odds
    out["implied_prob"] = raw.groupby(out["race_id"], sort=False).transform(lambda s: s / s.sum())
    return out


def _pick_fav1(frame: pd.DataFrame) -> pd.DataFrame:
    idx = frame.groupby("race_id", sort=False)["popularity"].idxmin()
    return frame.loc[idx].copy()


def _pick_implied_top1(frame: pd.DataFrame) -> pd.DataFrame:
    idx = frame.groupby("race_id", sort=False)["implied_prob"].idxmax()
    return frame.loc[idx].copy()


def _pick_implied_top3(frame: pd.DataFrame) -> pd.DataFrame:
    ranked = frame.sort_values(["race_id", "implied_prob"], ascending=[True, False], kind="mergesort")
    return ranked.groupby("race_id", sort=False, as_index=False).head(3).copy()


def _roi_from_picks(picks: pd.DataFrame, *, stake_per_bet: float) -> dict[str, object]:
    if picks.empty:
        return {
            "n_bets": 0,
            "n_races": 0,
            "total_bet": 0.0,
            "total_return": 0.0,
            "roi": 0.0,
            "roi_pct": 0.0,
            "hit_rate": 0.0,
        }
    n_bets = len(picks)
    n_races = int(picks["race_id"].nunique())
    total_bet = float(n_bets * stake_per_bet)
    hit_mask = picks["target_win"] == 1
    total_return = float((picks.loc[hit_mask, "win_payout"] * (stake_per_bet / 100.0)).sum())
    roi = total_return / total_bet if total_bet > 0 else 0.0
    return {
        "n_bets": n_bets,
        "n_races": n_races,
        "total_bet": total_bet,
        "total_return": total_return,
        "total_profit": total_return - total_bet,
        "roi": roi,
        "roi_pct": roi * 100.0,
        "hit_rate": float(hit_mask.mean()) if n_bets else 0.0,
    }


def compute_market_baselines(oof: pd.DataFrame) -> dict[str, dict[str, object]]:
    """3 種類の市場 baseline ROI を算出する."""
    frame = attach_implied_prob(oof)
    fav1 = _pick_fav1(frame)
    top1 = _pick_implied_top1(frame)
    top3 = _pick_implied_top3(frame)
    third = STAKE_PER_RACE_JPY / 3.0
    return {
        "fav1_win": _roi_from_picks(fav1, stake_per_bet=float(STAKE_PER_RACE_JPY)),
        "implied_top1_win": _roi_from_picks(top1, stake_per_bet=float(STAKE_PER_RACE_JPY)),
        "implied_top3_win": _roi_from_picks(top3, stake_per_bet=third),
    }


def resolve_r3_window_paths() -> dict[str, Path]:
    """R3 対象窓: eval c8 + 診断 Q1."""
    paths = dict(resolve_q2_c8_window_paths())
    if not HOLDOUT_OOF_OUT.is_file():
        msg = f"診断 Q1 OOF が無い: {HOLDOUT_OOF_OUT}"
        raise FileNotFoundError(msg)
    paths[SEALED_WINDOW_KEY] = HOLDOUT_OOF_OUT
    return paths


def _longterm_root(artifact: dict[str, object]) -> dict[str, object]:
    """pro_quint artifact の longterm ブロック (有無両対応)."""
    nested = as_dict(artifact.get("longterm"))
    return nested if nested else artifact


def _standard_roi_from_longterm(artifact: dict[str, object], *, window_key: str | None = None) -> float | None:
    lt = _longterm_root(artifact)
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") != PRESET_KEY_STANDARD:
            continue
        if window_key is None:
            return as_float(block.get("roi"))
        by_window = as_dict(block.get("by_window"))
        window_block = as_dict(by_window.get(window_key))
        if window_block:
            return as_float(window_block.get("roi"))
    return None


def _standard_roi_from_q6(q6_json: Path) -> float | None:
    if not q6_json.is_file():
        return None
    payload = json.loads(q6_json.read_text(encoding="utf-8"))
    holdout = as_dict(payload.get("holdout_bt"))
    artifact = as_dict(holdout.get("artifact"))
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == PRESET_KEY_STANDARD:
            return as_float(block.get("roi"))
    return None


def build_model_vs_baseline_rows(
    *,
    window_paths: dict[str, Path],
    pro_quint_json: Path,
    q6_json: Path,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """窓別 baseline と pro_quint 標準 ROI の差分表."""
    pro_quint = json.loads(pro_quint_json.read_text(encoding="utf-8")) if pro_quint_json.is_file() else {}
    window_rows: list[dict[str, object]] = []
    comparison_rows: list[dict[str, object]] = []

    for window_key, oof_path in window_paths.items():
        baselines = compute_market_baselines(load_oof(oof_path))
        if window_key == SEALED_WINDOW_KEY:
            model_roi = _standard_roi_from_q6(q6_json)
            role = "diagnostic_only"
        else:
            model_roi = _standard_roi_from_longterm(pro_quint, window_key=window_key)
            role = "eval"
        row: dict[str, object] = {
            "window_key": window_key,
            "oof_path": str(oof_path),
            "role": role,
            "oof_race_count": int(load_oof(oof_path)["race_id"].nunique()),
            "baselines": baselines,
            "model_standard_roi": model_roi,
            "model_standard_roi_pct": model_roi * 100.0 if model_roi is not None else None,
        }
        window_rows.append(row)

        if model_roi is None:
            continue
        for baseline_key, metrics in baselines.items():
            baseline_roi = as_float(metrics.get("roi"))
            if baseline_roi is None:
                continue
            comparison_rows.append(
                {
                    "window_key": window_key,
                    "role": role,
                    "baseline_key": baseline_key,
                    "baseline_label": BASELINE_DEFINITIONS[baseline_key],
                    "baseline_roi_pct": baseline_roi * 100.0,
                    "model_roi_pct": model_roi * 100.0,
                    "delta_model_minus_baseline_pct": (model_roi - baseline_roi) * 100.0,
                    "model_beats_baseline": model_roi > baseline_roi,
                }
            )
    return window_rows, comparison_rows


def build_band_comparison_diagnostic_q1(
    *,
    oof_path: Path = HOLDOUT_OOF_OUT,
    r2_json: Path = DEFAULT_R2_JSON,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """診断 Q1: 人気帯別 model vs 市場 (単勝・人気別) ROI."""
    oof = load_oof(oof_path)
    market_table = baseline_popularity_roi(oof)
    market_by_pop = {int(row["popularity"]): float(row["win_roi"]) for _, row in market_table.iterrows()}

    model_by_band: dict[str, float] = {}
    if r2_json.is_file():
        r2 = json.loads(r2_json.read_text(encoding="utf-8"))
        decomp = as_dict(r2.get("decomposition"))
        for row in as_list(decomp.get("popularity_band_standard")):
            block = as_dict(row)
            band = str(block.get("band") or block.get("popularity_band") or "")
            recovery = as_float(block.get("recovery_rate_pct"))
            if band and recovery is not None:
                model_by_band[band] = recovery / 100.0

    band_map = {
        "1": [1],
        "2-3": [2, 3],
        "4-6": [4, 5, 6],
        "7-9": [7, 8, 9],
        "10+": list(range(10, 19)),
    }

    rows: list[dict[str, object]] = []
    underperform: list[dict[str, object]] = []
    for band_label, pops in band_map.items():
        market_parts = [market_by_pop[p] for p in pops if p in market_by_pop]
        if not market_parts:
            continue
        market_roi = float(np.mean(market_parts))
        model_roi = model_by_band.get(band_label)
        delta = None
        beats = None
        if model_roi is not None:
            delta = (model_roi - market_roi) * 100.0
            beats = model_roi > market_roi
            if not beats:
                underperform.append(
                    {
                        "popularity_band": band_label,
                        "model_roi_pct": model_roi * 100.0,
                        "market_win_roi_pct": market_roi * 100.0,
                        "delta_model_minus_market_pct": delta,
                        "note": "pro_quint 標準購入回収が人気別市場単勝 baseline を下回る",
                    }
                )
        rows.append(
            {
                "popularity_band": band_label,
                "market_win_roi_pct": market_roi * 100.0,
                "model_purchase_roi_pct": model_roi * 100.0 if model_roi is not None else None,
                "delta_model_minus_market_pct": delta,
                "model_beats_market": beats,
            }
        )
    return rows, underperform


def evaluate_g_r3(
    *,
    comparison_rows: list[dict[str, object]],
    band_rows: list[dict[str, object]],
) -> dict[str, object]:
    """G-R3: baseline 定義固定 · モデル vs market 差分表."""
    has_comparison = len(comparison_rows) >= 3
    has_eval = any(r.get("role") == "eval" for r in comparison_rows)
    has_diagnostic = any(r.get("role") == "diagnostic_only" for r in comparison_rows)
    has_bands = len(band_rows) >= 3
    passed = has_comparison and has_eval and has_diagnostic and has_bands
    return {
        "verdict": "PASS" if passed else "NG",
        "checks": {
            "baseline_definitions_fixed": True,
            "model_vs_baseline_table": has_comparison,
            "eval_windows_present": has_eval,
            "diagnostic_q1_present": has_diagnostic,
            "band_comparison_present": has_bands,
        },
    }


def build_phase_r3_artifact(
    *,
    pro_quint_json: Path = DEFAULT_PRO_QUINT_JSON,
    q6_json: Path = DEFAULT_Q6_GATE_JSON,
    r2_json: Path = DEFAULT_R2_JSON,
) -> PhaseR3Artifact:
    """R3 artifact を構築する."""
    window_paths = resolve_r3_window_paths()
    window_rows, comparison_rows = build_model_vs_baseline_rows(
        window_paths=window_paths,
        pro_quint_json=pro_quint_json,
        q6_json=q6_json,
    )
    band_rows, underperform = build_band_comparison_diagnostic_q1(r2_json=r2_json)
    g_r3 = evaluate_g_r3(comparison_rows=comparison_rows, band_rows=band_rows)

    notes = [
        "baseline は単勝固定 · レース 3000 円 (pro_quint race_budget 整合)。",
        "sealed_2026Q1 は診断専用 · 採用 GO/NO-GO 不可。",
        "pro_quint 標準は複合券種 · baseline は単勝のみのため直接比較は参考値。",
    ]
    if underperform:
        bands = ", ".join(str(u.get("popularity_band")) for u in underperform)
        notes.append(f"診断 Q1 で model < market の人気帯: {bands}")

    return PhaseR3Artifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach="phase_r3_market_baseline",
        baseline_definitions=BASELINE_DEFINITIONS,
        stake_per_race_jpy=STAKE_PER_RACE_JPY,
        windows=window_rows,
        model_vs_baseline=comparison_rows,
        band_comparison_diagnostic_q1=band_rows,
        underperforming_bands=underperform,
        g_r3=g_r3,
        notes=notes,
    )


def render_phase_r3_markdown(artifact: PhaseR3Artifact) -> str:
    """R3 evidence Markdown."""
    definitions = artifact.get("baseline_definitions", {})
    comparison = artifact.get("model_vs_baseline", [])
    bands = artifact.get("band_comparison_diagnostic_q1", [])
    underperform = artifact.get("underperforming_bands", [])
    g_r3 = as_dict(artifact.get("g_r3"))

    def_lines = "\n".join(f"| `{k}` | {v} |" for k, v in definitions.items())
    cmp_lines = "\n".join(
        f"| {r.get('window_key')} | {r.get('baseline_key')} | {r.get('baseline_roi_pct'):.2f}% "
        f"| {r.get('model_roi_pct'):.2f}% | {r.get('delta_model_minus_baseline_pct'):+.2f}pt "
        f"| {'Yes' if r.get('model_beats_baseline') else 'No'} |"
        for r in comparison
        if r.get("baseline_roi_pct") is not None and r.get("model_roi_pct") is not None
    )
    band_lines = "\n".join(
        f"| {r.get('popularity_band')} | {r.get('market_win_roi_pct'):.2f}% "
        f"| {r.get('model_purchase_roi_pct') if r.get('model_purchase_roi_pct') is not None else 'N/A'} "
        f"| {r.get('delta_model_minus_market_pct') if r.get('delta_model_minus_market_pct') is not None else 'N/A'} |"
        for r in bands
    )
    under_lines = (
        "\n".join(
            f"- **{u.get('popularity_band')}**: model {u.get('model_roi_pct'):.1f}% vs market "
            f"{u.get('market_win_roi_pct'):.1f}% ({u.get('delta_model_minus_market_pct'):+.1f}pt)"
            for u in underperform
        )
        if underperform
        else "- (なし)"
    )
    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))

    lines = [
        "# Phase R R3 — 市場オッズ baseline",
        "",
        f"- generated_at: `{artifact.get('generated_at')}`",
        "- plan: [`v37_phase_r_l1_pipeline_rebuild.md`]"
        "(../../../docs/history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)",
        "- R2: [`phase_r_r2_holdout_failure_decomposition_20260605.md`]"
        "(./phase_r_r2_holdout_failure_decomposition_20260605.md)",
        "",
        "## 1. G-R3 判定",
        "",
        f"- verdict: **{g_r3.get('verdict')}**",
        "",
        "## 2. Baseline 定義 (固定)",
        "",
        "| key | 定義 |",
        "| --- | --- |",
        def_lines,
        "",
        f"- stake_per_race_jpy: **{artifact.get('stake_per_race_jpy')}**",
        "",
        "## 3. モデル vs baseline (pro_quint 標準)",
        "",
        "| 窓 | baseline | baseline ROI | model ROI | delta | model > baseline |",
        "| --- | --- | ---: | ---: | ---: | --- |",
        cmp_lines,
        "",
        "## 4. 人気帯比較 (診断 Q1 · sealed_2026Q1)",
        "",
        "| 人気帯 | 市場単勝 ROI | model 購入 ROI | delta |",
        "| --- | ---: | ---: | ---: |",
        band_lines,
        "",
        "## 5. model が market を上回れない帯",
        "",
        under_lines,
        "",
        "## 6. 注意",
        "",
        note_lines,
        "",
        f"JSON 正本: `{DEFAULT_JSON}`",
        "",
    ]
    return "\n".join(lines)


def write_phase_r3_evidence(
    artifact: PhaseR3Artifact,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseR3Artifact:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_phase_r3_markdown(artifact), encoding="utf-8")
    return artifact


def run_phase_r3_market_baseline(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    pro_quint_json: Path = DEFAULT_PRO_QUINT_JSON,
    q6_json: Path = DEFAULT_Q6_GATE_JSON,
    r2_json: Path = DEFAULT_R2_JSON,
) -> PhaseR3Artifact:
    """R3 バッチ."""
    artifact = build_phase_r3_artifact(pro_quint_json=pro_quint_json, q6_json=q6_json, r2_json=r2_json)
    write_phase_r3_evidence(artifact, json_path=json_path, md_path=md_path)
    g_r3 = as_dict(artifact.get("g_r3"))
    logger.info(
        "phase_r3_complete",
        verdict=g_r3.get("verdict"),
        json_path=str(json_path),
        n_comparisons=len(cast(list[object], artifact.get("model_vs_baseline", []))),
    )
    return artifact
