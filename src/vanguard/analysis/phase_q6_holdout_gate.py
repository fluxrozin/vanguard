"""Phase Q6: 封印窓 BT · DSR/PBSR · G-Q6 採用ゲート."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.capital_constraint_simulator import simulate_capital_constrained_tickets
from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY
from vanguard.analysis.layer1_t6_q2_calibration import (
    Q2_OOF_EXPORT_COLUMNS,
    apply_q2_c8_calibration_external,
    load_q2_calibration_pool,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_q3_execution_layer import Q2_ADOPTED_METHOD, resolve_q2_c8_window_paths
from vanguard.analysis.phase_q5_capital_constraint import Q5_BASELINE_RULES
from vanguard.analysis.pro_preset_quint_backtest_review import (
    build_pro_quint_backtest_review_artifact,
    run_pro_quint_backtest_review,
)
from vanguard.analysis.selection_bias_metrics import compute_selection_bias_metrics
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import PRO_PRESET_SLOTS, collect_unified_quad_run

logger = structlog.get_logger()

SEALED_WINDOW_KEY = "sealed_2026Q1"
SEALED_START = "2026-01-01"
SEALED_END = "2026-03-31"
T6_HOLDOUT_OOF = Path("artifacts/baseline_t6_native/i5/oof_predictions_eval_2026H1.csv")
HOLDOUT_OOF_OUT = (
    Path("artifacts/baseline_q2_calibrated") / Q2_ADOPTED_METHOD / f"oof_predictions_{SEALED_WINDOW_KEY}.csv"
)

DEFAULT_JSON = Path("artifacts/monitoring/phase_q_q6_holdout_gate_20260604.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_q_q6_holdout_gate_20260604.md")
DEFAULT_HOLDOUT_BT_JSON = Path(f"artifacts/monitoring/phase_q_q6_pro_quint_bt_{Q2_ADOPTED_METHOD}_20260604.json")
Q5_ARTIFACT_JSON = Path("artifacts/monitoring/phase_q_q5_capital_constraint_20260604.json")

G6_COMBINED_ROI_MIN = 1.0
G6_SUBWINDOW_ROI_MIN = 0.90
G6_DSR_MIN = 0.50
PRESET_KEY_STANDARD = "standard"


class PhaseQ6Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    sealed_period: dict[str, str]
    holdout_oof_path: str
    holdout_race_count: int
    eval_bt_refresh: dict[str, object]
    holdout_bt: dict[str, object]
    monthly_roi: list[dict[str, object]]
    holdout_capital_constraint: list[dict[str, object]]
    selection_bias_eval: dict[str, object]
    q5_bankruptcy_precheck: dict[str, object]
    g_q6: dict[str, object]
    proceed: bool
    notes: list[str]


def load_sealed_holdout_raw_oof(
    *,
    source_path: Path = T6_HOLDOUT_OOF,
    start: str = SEALED_START,
    end: str = SEALED_END,
) -> pd.DataFrame:
    """t6_native 2026H1 OOF から封印 Q1 行のみ抽出する."""
    if not source_path.is_file():
        msg = f"holdout OOF が無い: {source_path}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(source_path)
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    filtered = frame[(frame["race_date"] >= start_ts) & (frame["race_date"] <= end_ts)].copy()
    if "odds" not in filtered.columns and "pre_race_odds_t6" in filtered.columns:
        filtered["odds"] = pd.to_numeric(filtered["pre_race_odds_t6"], errors="coerce")
    if "popularity" not in filtered.columns and "pre_race_popularity_t6" in filtered.columns:
        filtered["popularity"] = pd.to_numeric(filtered["pre_race_popularity_t6"], errors="coerce")
    if "pre_race_odds_t6" not in filtered.columns and "odds" in filtered.columns:
        filtered["pre_race_odds_t6"] = pd.to_numeric(filtered["odds"], errors="coerce")
    if "pre_race_popularity_t6" not in filtered.columns and "popularity" in filtered.columns:
        filtered["pre_race_popularity_t6"] = pd.to_numeric(filtered["popularity"], errors="coerce")
    return filtered


def build_c8_calibrated_holdout_oof(
    *,
    output_path: Path = HOLDOUT_OOF_OUT,
    source_path: Path = T6_HOLDOUT_OOF,
) -> tuple[Path, int]:
    """c8 fit=eval 窓 · holdout=2026 Q1 校正 OOF を書き出す."""
    raw = load_sealed_holdout_raw_oof(source_path=source_path)
    race_count = int(raw["race_id"].nunique())
    fit_pool = load_q2_calibration_pool()
    calibrated = apply_q2_c8_calibration_external(raw, fit_pool=fit_pool)
    out = raw.copy()
    out["pred_proba"] = calibrated
    output_path.parent.mkdir(parents=True, exist_ok=True)
    export_cols = [c for c in Q2_OOF_EXPORT_COLUMNS if c in out.columns]
    out.loc[:, export_cols].to_csv(output_path, index=False)
    return output_path, race_count


def resolve_q6_holdout_window_paths(*, holdout_path: Path | None = None) -> dict[str, Path]:
    """封印窓専用 window_to_path (eval 窓 CSV を流用しない)."""
    path = holdout_path or HOLDOUT_OOF_OUT
    if not path.is_file():
        build_c8_calibrated_holdout_oof(output_path=path)
    return {SEALED_WINDOW_KEY: path}


def _preset_metrics(artifact: dict[str, object], key: str) -> dict[str, object]:
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == key:
            return block
    return {}


def _daily_profits_by_preset(purchased_by_key: dict[str, pd.DataFrame]) -> dict[str, pd.Series]:
    out: dict[str, pd.Series] = {}
    for key, frame in purchased_by_key.items():
        if frame.empty or "race_date" not in frame.columns or "profit" not in frame.columns:
            continue
        daily = frame.groupby("race_date", observed=True)["profit"].sum().sort_index()
        out[key] = pd.to_numeric(daily, errors="coerce").fillna(0.0)
    return out


def _monthly_roi_rows(purchased_by_key: dict[str, pd.DataFrame]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for slot in PRO_PRESET_SLOTS:
        frame = purchased_by_key.get(slot.key)
        if frame is None or frame.empty:
            continue
        work = frame.copy()
        work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
        work["_month"] = work["race_date"].dt.to_period("M").astype(str)
        stake = pd.to_numeric(work.get("bet_amount"), errors="coerce").fillna(0.0)
        profit = pd.to_numeric(work["profit"], errors="coerce").fillna(0.0)
        work["_stake"] = stake
        work["_profit"] = profit
        for month, grp in work.groupby("_month", observed=True):
            total_stake = float(grp["_stake"].sum())
            total_profit = float(grp["_profit"].sum())
            roi = (total_stake + total_profit) / total_stake if total_stake > 0.0 else None
            rows.append(
                {
                    "preset_key": slot.key,
                    "preset_label": slot.label,
                    "month": str(month),
                    "roi": roi,
                    "roi_pct": float(roi) * 100.0 if roi is not None else None,
                }
            )
    return rows


def _load_q5_bankruptcy_summary() -> dict[str, object]:
    if not Q5_ARTIFACT_JSON.is_file():
        return {"available": False, "any_bankrupt": None, "g_q6_precheck_no_bankruptcy": None}
    artifact = json.loads(Q5_ARTIFACT_JSON.read_text(encoding="utf-8"))
    return as_dict(artifact.get("bankruptcy_summary")) | {"available": True}


def evaluate_g_q6(
    *,
    holdout_artifact: dict[str, object],
    monthly_roi: list[dict[str, object]],
    holdout_capital: list[dict[str, object]],
    q5_summary: dict[str, object],
    selection_bias: dict[str, object],
) -> dict[str, object]:
    """G-Q6 採用ゲート (封印窓 ROI · 月別 · Q5 破綻 · DSR)."""
    lt = as_dict(holdout_artifact.get("longterm"))
    preset_rows = as_list(lt.get("presets"))

    combined_ok = True
    combined_details: list[dict[str, object]] = []
    for row in preset_rows:
        block = as_dict(row)
        key = str(block.get("key", ""))
        roi = as_float(block.get("roi"))
        ok = roi is not None and roi >= G6_COMBINED_ROI_MIN
        combined_ok = combined_ok and ok
        combined_details.append(
            {"key": key, "roi": roi, "roi_pct": roi * 100.0 if roi is not None else None, "pass": ok}
        )

    monthly_ok = True
    monthly_failures: list[dict[str, object]] = []
    for row in monthly_roi:
        block = as_dict(row)
        roi = as_float(block.get("roi"))
        if roi is None:
            continue
        if roi < G6_SUBWINDOW_ROI_MIN:
            monthly_ok = False
            monthly_failures.append(block)

    q5_no_bankrupt = q5_summary.get("g_q6_precheck_no_bankruptcy") is True
    holdout_bankrupt_any = any(as_dict(r).get("bankrupt") is True for r in holdout_capital)

    bias = as_dict(selection_bias)
    dsr = as_float(bias.get("deflated_sharpe_ratio"), default=0.0)
    dsr_ok = dsr >= G6_DSR_MIN
    pbo_warning = bias.get("pbo_warning") is True

    std = _preset_metrics(holdout_artifact, PRESET_KEY_STANDARD)
    std_roi = as_float(std.get("roi"))

    mandatory = combined_ok and monthly_ok and q5_no_bankrupt and not holdout_bankrupt_any
    verdict = "PASS" if mandatory else "NG"
    proceed = verdict == "PASS" and dsr_ok and not pbo_warning

    return {
        "verdict": verdict,
        "proceed": proceed,
        "checks": {
            "holdout_all_presets_combined_roi_gte_100pct": combined_ok,
            "holdout_monthly_roi_gte_90pct": monthly_ok,
            "q5_eval_no_bankruptcy": q5_no_bankrupt,
            "holdout_capital_no_bankruptcy": not holdout_bankrupt_any,
            "dsr_gte_threshold": dsr_ok,
            "pbo_below_warning": not pbo_warning,
        },
        "metrics": {
            "standard_holdout_roi_pct": std_roi * 100.0 if std_roi is not None else None,
            "deflated_sharpe_ratio": dsr,
            "pbo_cscv": bias.get("pbo_cscv"),
            "combined_preset_details": combined_details,
            "monthly_failures": monthly_failures,
        },
        "thresholds": {
            "combined_roi_min": G6_COMBINED_ROI_MIN,
            "subwindow_roi_min": G6_SUBWINDOW_ROI_MIN,
            "dsr_min": G6_DSR_MIN,
            "pbo_warning_at": 0.50,
        },
    }


def _run_holdout_bt(*, window_paths: dict[str, Path], output_path: Path) -> dict[str, object]:
    supplements = resolve_settlement_supplements(
        window_to_path=window_paths,
        settlement_dir=DEFAULT_SETTLEMENT_DIR / "q6_holdout",
        export_missing=True,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    artifact = build_pro_quint_backtest_review_artifact(
        window_to_path=window_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=cfg,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return cast(dict[str, object], artifact)


def build_phase_q6_artifact(
    *,
    skip_eval_refresh: bool = False,
    skip_review_regen: bool = False,
) -> PhaseQ6Artifact:
    """Q6 artifact: 封印窓 BT · DSR · G-Q6."""
    holdout_path, race_count = build_c8_calibrated_holdout_oof()
    holdout_windows = resolve_q6_holdout_window_paths(holdout_path=holdout_path)

    eval_refresh: dict[str, object] = {"skipped": True}
    if not skip_eval_refresh:
        eval_paths = resolve_q2_c8_window_paths()
        if not skip_review_regen:
            supplements = resolve_settlement_supplements(
                window_to_path=eval_paths,
                settlement_dir=DEFAULT_SETTLEMENT_DIR / "q2_calibrated",
                export_missing=False,
            )
            cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
            _enriched, json_path, review_path, evidence_path = run_pro_quint_backtest_review(
                window_to_path=eval_paths,
                params_toml=DEFAULT_PARAMS_TOML,
                settlement_supplements=supplements,
                config=cfg,
            )
            eval_refresh = {
                "skipped": False,
                "json_path": str(json_path),
                "review_md": str(review_path),
                "evidence_md": str(evidence_path),
            }
        else:
            eval_refresh = {"skipped": False, "review_regen_skipped": True}

    holdout_artifact = _run_holdout_bt(window_paths=holdout_windows, output_path=DEFAULT_HOLDOUT_BT_JSON)

    supplements_h = resolve_settlement_supplements(
        window_to_path=holdout_windows,
        settlement_dir=DEFAULT_SETTLEMENT_DIR / "q6_holdout",
        export_missing=False,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    run = collect_unified_quad_run(
        window_to_path=holdout_windows,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements_h,
        config=cfg,
        slots=PRO_PRESET_SLOTS,
    )
    monthly_roi = _monthly_roi_rows(run.purchased_frames)
    holdout_capital: list[dict[str, object]] = []
    for slot in PRO_PRESET_SLOTS:
        tickets = run.purchased_frames.get(slot.key)
        if tickets is None:
            continue
        constrained = simulate_capital_constrained_tickets(tickets, rules=Q5_BASELINE_RULES)
        holdout_capital.append({"key": slot.key, "label": slot.label, "constrained": constrained})

    eval_paths = resolve_q2_c8_window_paths()
    eval_supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=DEFAULT_SETTLEMENT_DIR / "q2_calibrated",
        export_missing=False,
    )
    eval_run = collect_unified_quad_run(
        window_to_path=eval_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=eval_supplements,
        config=cfg,
        slots=PRO_PRESET_SLOTS,
    )
    eval_daily = _daily_profits_by_preset(eval_run.purchased_frames)
    selection_bias = compute_selection_bias_metrics(
        eval_daily,
        n_trials=len(PRO_PRESET_SLOTS),
        initial_capital=float(INITIAL_CAPITAL_JPY),
    )

    q5_summary = _load_q5_bankruptcy_summary()
    g_q6 = evaluate_g_q6(
        holdout_artifact=holdout_artifact,
        monthly_roi=monthly_roi,
        holdout_capital=holdout_capital,
        q5_summary=q5_summary,
        selection_bias=cast(dict[str, object], selection_bias),
    )

    return cast(
        PhaseQ6Artifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": "phase_q6_holdout_gate",
            "sealed_period": {"start": SEALED_START, "end": SEALED_END, "window_key": SEALED_WINDOW_KEY},
            "holdout_oof_path": str(holdout_path),
            "holdout_race_count": race_count,
            "eval_bt_refresh": eval_refresh,
            "holdout_bt": {"output_path": str(DEFAULT_HOLDOUT_BT_JSON), "artifact": holdout_artifact},
            "monthly_roi": monthly_roi,
            "holdout_capital_constraint": holdout_capital,
            "selection_bias_eval": selection_bias,
            "q5_bankruptcy_precheck": q5_summary,
            "g_q6": g_q6,
            "proceed": g_q6.get("proceed") is True,
            "notes": [
                "L1=c8 fit on eval · holdout=2026 Q1 sealed (858 races)",
                "eval 窓 CSV を holdout に流用していない",
                "Q5 破綻 precheck は eval 窓 Q5 artifact を参照",
            ],
        },
    )


def render_phase_q6_markdown(artifact: PhaseQ6Artifact) -> str:
    """Phase Q6 evidence Markdown."""
    sealed = as_dict(artifact.get("sealed_period"))
    g_q6 = as_dict(artifact.get("g_q6"))
    checks = as_dict(g_q6.get("checks"))
    metrics = as_dict(g_q6.get("metrics"))
    bias = as_dict(artifact.get("selection_bias_eval"))
    q5 = as_dict(artifact.get("q5_bankruptcy_precheck"))

    lines = [
        "# Phase Q Q6 — 封印窓 BT · G-Q6",
        "",
        f"- generated_at: `{artifact.get('generated_at')}`",
        f"- sealed: `{sealed.get('start')}` — `{sealed.get('end')}` ({sealed.get('window_key')})",
        f"- holdout races: **{artifact.get('holdout_race_count')}**",
        f"- holdout OOF: `{artifact.get('holdout_oof_path')}`",
        "",
        "## 1. G-Q6 判定",
        "",
        f"- verdict: **{g_q6.get('verdict')}**",
        f"- proceed: **{artifact.get('proceed')}**",
        "",
        "| チェック | 結果 |",
        "| --- | --- |",
        f"| 全系合算 ROI ≥ 100% | {checks.get('holdout_all_presets_combined_roi_gte_100pct')} |",
        f"| 月別 ROI ≥ 90% (片窓なし) | {checks.get('holdout_monthly_roi_gte_90pct')} |",
        f"| Q5 eval 破綻なし | {checks.get('q5_eval_no_bankruptcy')} |",
        f"| holdout 資金制約破綻なし | {checks.get('holdout_capital_no_bankruptcy')} |",
        f"| DSR ≥ {G6_DSR_MIN} | {checks.get('dsr_gte_threshold')} ({bias.get('deflated_sharpe_ratio')}) |",
        f"| PBO 警告なし (<50%) | {checks.get('pbo_below_warning')} (PBO={bias.get('pbo_cscv')}) |",
        "",
        f"- 標準 holdout ROI: **{metrics.get('standard_holdout_roi_pct')}%**",
        "",
        "## 2. 五束 holdout 合算 ROI",
        "",
        "| プリセット | ROI | pass |",
        "| --- | ---: | --- |",
    ]
    for row in as_list(metrics.get("combined_preset_details")):
        block = as_dict(row)
        lines.append(
            f"| {block.get('key')} | {block.get('roi_pct'):.2f}% | {block.get('pass')} |"
            if isinstance(block.get("roi_pct"), (int, float))
            else f"| {block.get('key')} | — | {block.get('pass')} |"
        )

    lines.extend(["", "## 3. 月別 ROI (封印窓)", "", "| プリセット | 月 | ROI |", "| --- | --- | ---: |"])
    for row in artifact.get("monthly_roi") or []:
        block = as_dict(row)
        pct = block.get("roi_pct")
        pct_str = f"{float(pct):.2f}%" if isinstance(pct, (int, float)) else "—"
        lines.append(f"| {block.get('preset_label')} | {block.get('month')} | {pct_str} |")

    lines.extend(
        [
            "",
            "## 4. 選択バイアス (eval 窓 · 指南書 §6.4)",
            "",
            f"- best_preset (Sharpe): `{bias.get('best_preset_key')}`",
            f"- DSR: **{bias.get('deflated_sharpe_ratio')}**",
            f"- PBO (CSCV): **{bias.get('pbo_cscv')}**",
            "",
            "## 5. Q5 破綻 precheck (eval 窓)",
            "",
            f"- any_bankrupt: **{q5.get('any_bankrupt')}**",
            f"- g_q6_precheck_no_bankruptcy: **{q5.get('g_q6_precheck_no_bankruptcy')}**",
            "",
            "## 6. 再現",
            "",
            "```bash",
            "uv run task analysis:run-phase-q6-holdout-batch",
            "uv run task analysis:build-pro-preset-quint-backtest-review",
            "```",
        ]
    )
    for note in artifact.get("notes") or []:
        lines.append(f"- {note}")
    return "\n".join(lines) + "\n"


def run_phase_q6_holdout_batch(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    skip_eval_refresh: bool = False,
) -> PhaseQ6Artifact:
    """Q6 バッチ: 封印窓 BT · G-Q6 evidence."""
    artifact = build_phase_q6_artifact(skip_eval_refresh=skip_eval_refresh)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_phase_q6_markdown(artifact), encoding="utf-8")
    g_q6 = as_dict(artifact.get("g_q6"))
    logger.info(
        "phase_q6_batch_complete",
        verdict=g_q6.get("verdict"),
        proceed=artifact.get("proceed"),
        json=str(json_path),
    )
    return artifact
