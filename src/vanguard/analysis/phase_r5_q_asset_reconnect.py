"""Phase R5: Phase Q 資産再接続 BT (c8_baseline 温存 · sealed_2026Q2 R-G5)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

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
from vanguard.analysis.phase_q3_execution_layer import EVAL_WINDOWS, Q2_ADOPTED_METHOD
from vanguard.analysis.phase_q4_preset_selector import evaluate_g_q4
from vanguard.analysis.phase_q5_capital_constraint import Q5_BASELINE_RULES
from vanguard.analysis.phase_q6_holdout_gate import _daily_profits_by_preset, _preset_metrics
from vanguard.analysis.phase_r0_new_holdout_seal import (
    HOLDOUT_OOF_SLICE_OUT,
    SEALED_END,
    SEALED_START,
    SEALED_WINDOW_KEY,
)
from vanguard.analysis.phase_r4_l1_rebuild import R4_METHODS
from vanguard.analysis.pro_preset_quint_backtest_review import build_pro_quint_backtest_review_artifact
from vanguard.analysis.selection_bias_metrics import compute_selection_bias_metrics
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import PRO_PRESET_SLOTS, collect_unified_quad_run

logger = structlog.get_logger()

APPROACH = "phase_r5_q_asset_reconnect"
APPROACH_VERSION = "phase_r5_precheck_v1"

# R4 NG → Q2 採用 c8 を温存。R4 新候補 (c9/c10/c11) は使用しない。
R5_L1_METHOD = "c8_baseline"
R5_L1_Q2_EQUIVALENT = Q2_ADOPTED_METHOD  # c8_race_wise_popularity_band
R4_REJECTED_METHODS: tuple[str, ...] = tuple(m for m in R4_METHODS if m != "c8_baseline")

R4_C8_OOF_ROOT = Path("artifacts/baseline_r4_calibrated/c8_baseline")
HOLDOUT_C8_OOF_OUT = R4_C8_OOF_ROOT / f"oof_predictions_{SEALED_WINDOW_KEY}.csv"

DEFAULT_JSON = Path("artifacts/monitoring/phase_r_r5_q_asset_reconnect_precheck_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_r_r5_q_asset_reconnect_precheck_20260605.md")
DEFAULT_EVAL_BT_JSON = Path("artifacts/monitoring/phase_r_r5_pro_quint_bt_eval_c8_baseline_20260605.json")
DEFAULT_HOLDOUT_BT_JSON = Path("artifacts/monitoring/phase_r_r5_pro_quint_bt_holdout_sealed_2026Q2_20260605.json")
HOLDOUT_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "r5_holdout_sealed_2026Q2"

G5_COMBINED_ROI_MIN = 1.0
G5_SUBWINDOW_ROI_MIN = 0.90
G5_DSR_MIN = 0.80
G5_PBO_MAX = 0.50
PRESET_KEY_STANDARD = "standard"

R5RunMode = Literal["precheck", "final"]


class PhaseR5Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    run_mode: str
    r4_to_r5_handoff: dict[str, object]
    r5_policy: dict[str, object]
    sealed_holdout: dict[str, object]
    eval_bt: dict[str, object]
    holdout_bt: dict[str, object]
    monthly_roi_holdout: list[dict[str, object]]
    holdout_capital_constraint: list[dict[str, object]]
    selection_bias_eval: dict[str, object]
    g_q4_structure_eval: dict[str, object]
    g_r5: dict[str, object]
    proceed: bool
    proceed_provisional: bool
    formal_proceed: bool
    notes: list[str]


def build_r4_to_r5_handoff_section() -> dict[str, object]:
    """R4 NG · c8 温存 · R4 新候補棄却を正本化."""
    return {
        "r4_overall_verdict": "NG",
        "r4_best_method": None,
        "r4_baseline_adopted": R5_L1_METHOD,
        "r4_baseline_q2_equivalent": R5_L1_Q2_EQUIVALENT,
        "r4_rejected_methods": list(R4_REJECTED_METHODS),
        "r4_rejection_reason": (
            "G-R4 NG — eval ECE/低ビン改善と ERI 1.25+ 非悪化を c8 baseline で同時に満たす候補なし。"
            "c11 eval ROI 109.5% は validation ROI 採用禁止 (R-G4) のため棄却。"
        ),
        "r5_uses_r4_new_calibration": False,
        "r5_l1_oof_root": str(R4_C8_OOF_ROOT),
    }


def build_r5_policy_section(*, run_mode: R5RunMode) -> dict[str, object]:
    """R5 実施方針."""
    return {
        "l1_calibration": f"{R5_L1_METHOD} ({R5_L1_Q2_EQUIVALENT})",
        "q_assets_reconnected": ["Q2 c8", "Q3 券種候補 (L3)", "Q4 プロファイル", "Q5 資金制約ルール"],
        "r4_new_candidates_used": False,
        "holdout_window": SEALED_WINDOW_KEY,
        "holdout_period": f"{SEALED_START} .. {SEALED_END}",
        "diagnostic_q1_used_for_adoption": False,
        "production_flag_toml_changed": False,
        "params_toml": DEFAULT_PARAMS_TOML,
        "run_mode": run_mode,
        "precheck_note": (
            "sealed_2026Q2 は 2026-04〜05 の 600 レースのみ利用可能 · 6 月 OOF pending。"
            "precheck の proceed は provisional。正式 R-G5 GO/NO-GO は R5-final (暦 Q2 全体 OOF 到着後)。"
        ),
    }


def resolve_r5_eval_window_paths() -> dict[str, Path]:
    """R4 c8_baseline eval OOF (R4 新候補は使わない)."""
    resolved: dict[str, Path] = {}
    for window in EVAL_WINDOWS:
        path = R4_C8_OOF_ROOT / f"oof_predictions_{window}.csv"
        if path.is_file():
            resolved[window] = path
    if not resolved:
        msg = f"R5 eval OOF が無い: {R4_C8_OOF_ROOT}"
        raise FileNotFoundError(msg)
    return resolved


def _normalize_holdout_raw(frame: pd.DataFrame) -> pd.DataFrame:
    work = frame.copy()
    if "race_date" in work.columns:
        work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    if "odds" not in work.columns and "pre_race_odds_t6" in work.columns:
        work["odds"] = pd.to_numeric(work["pre_race_odds_t6"], errors="coerce")
    if "popularity" not in work.columns and "pre_race_popularity_t6" in work.columns:
        work["popularity"] = pd.to_numeric(work["pre_race_popularity_t6"], errors="coerce")
    if "pre_race_odds_t6" not in work.columns and "odds" in work.columns:
        work["pre_race_odds_t6"] = pd.to_numeric(work["odds"], errors="coerce")
    if "pre_race_popularity_t6" not in work.columns and "popularity" in work.columns:
        work["pre_race_popularity_t6"] = pd.to_numeric(work["popularity"], errors="coerce")
    return work


def _holdout_coverage_meta(frame: pd.DataFrame) -> dict[str, object]:
    work = _normalize_holdout_raw(frame)
    dates = work["race_date"].dropna()
    race_count = int(work["race_id"].nunique())
    months_present: list[str] = []
    june_pending = True
    if not dates.empty:
        months_present = sorted({d.strftime("%Y-%m") for d in dates})
        june_pending = not any(m.startswith("2026-06") for m in months_present)
    return {
        "holdout_race_count": race_count,
        "oof_date_min": str(dates.min().date()) if not dates.empty else None,
        "oof_date_max": str(dates.max().date()) if not dates.empty else None,
        "months_present": months_present,
        "june_oof_pending": june_pending,
        "expected_full_window": f"{SEALED_START} .. {SEALED_END}",
    }


def build_r5_holdout_c8_oof(
    *,
    source_path: Path = HOLDOUT_OOF_SLICE_OUT,
    output_path: Path = HOLDOUT_C8_OOF_OUT,
) -> tuple[Path, dict[str, object]]:
    """sealed_2026Q2 raw OOF に c8 校正 (fit=eval 窓のみ) を適用."""
    if not source_path.is_file():
        msg = f"holdout raw OOF が無い: {source_path}"
        raise FileNotFoundError(msg)
    raw = _normalize_holdout_raw(pd.read_csv(source_path))
    coverage = _holdout_coverage_meta(raw)
    fit_pool = load_q2_calibration_pool()
    calibrated = apply_q2_c8_calibration_external(raw, fit_pool=fit_pool)
    out = raw.copy()
    out["pred_proba"] = calibrated
    output_path.parent.mkdir(parents=True, exist_ok=True)
    export_cols = [c for c in Q2_OOF_EXPORT_COLUMNS if c in out.columns]
    out.loc[:, export_cols].to_csv(output_path, index=False)
    return output_path, coverage


def resolve_r5_holdout_window_paths(*, holdout_path: Path | None = None) -> dict[str, Path]:
    """sealed_2026Q2 holdout のみ (2026 Q1 不使用)."""
    path = holdout_path or HOLDOUT_C8_OOF_OUT
    if not path.is_file():
        build_r5_holdout_c8_oof(output_path=path)
    return {SEALED_WINDOW_KEY: path}


def _monthly_roi_from_bt_artifact(artifact: dict[str, object]) -> list[dict[str, object]]:
    """pro_quint BT artifact の preset monthly から holdout 月別 ROI を抽出."""
    rows: list[dict[str, object]] = []
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        key = str(block.get("key", ""))
        label = str(block.get("label", ""))
        for month_row in as_list(block.get("monthly")):
            mb = as_dict(month_row)
            roi = as_float(mb.get("roi"), default=-1.0)
            rows.append(
                {
                    "preset_key": key,
                    "preset_label": label,
                    "month": mb.get("month"),
                    "roi": roi if roi >= 0 else None,
                    "roi_pct": roi * 100.0 if roi >= 0 else None,
                }
            )
    return rows


def _collect_holdout_capital_constraint(
    *,
    holdout_windows: dict[str, Path],
    supplements: dict[str, Path],
    cfg: LongtermRunConfig,
) -> list[dict[str, object]]:
    """holdout 購入票に Q5 baseline 資金制約をプリセット単位で適用."""
    capital: list[dict[str, object]] = []
    for slot in PRO_PRESET_SLOTS:
        try:
            run = collect_unified_quad_run(
                window_to_path=holdout_windows,
                params_toml=DEFAULT_PARAMS_TOML,
                settlement_supplements=supplements,
                config=cfg,
                slots=[slot],
            )
            tickets = run.purchased_frames.get(slot.key)
            if tickets is None or tickets.empty:
                capital.append(
                    {"key": slot.key, "label": slot.label, "available": False, "reason": "no_purchased_tickets"}
                )
                continue
            constrained = simulate_capital_constrained_tickets(tickets, rules=Q5_BASELINE_RULES)
            capital.append(
                {
                    "key": slot.key,
                    "label": slot.label,
                    "available": True,
                    "constrained": constrained,
                    "bankrupt": bool(constrained.get("bankrupt")),
                }
            )
        except ValueError as exc:
            logger.warning("holdout_capital_slot_failed", preset=slot.key, error=str(exc))
            capital.append({"key": slot.key, "label": slot.label, "available": False, "error": str(exc)})
    return capital


def _run_pro_quint_bt(*, window_paths: dict[str, Path], output_path: Path, label: str) -> dict[str, object]:
    supplements = resolve_settlement_supplements(
        window_to_path=window_paths,
        settlement_dir=DEFAULT_SETTLEMENT_DIR / f"r5_{label}",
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
    lt = as_dict(artifact.get("longterm"))
    std_roi: float | None = None
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == PRESET_KEY_STANDARD:
            roi = block.get("roi")
            if isinstance(roi, (int, float)):
                std_roi = float(roi)
    return {
        "output_path": str(output_path),
        "standard_combined_roi": std_roi,
        "window_keys": list(window_paths.keys()),
    }


def evaluate_g_r5(
    *,
    holdout_artifact: dict[str, object],
    monthly_roi: list[dict[str, object]],
    holdout_capital: list[dict[str, object]],
    selection_bias: dict[str, object],
    run_mode: R5RunMode,
    june_oof_pending: bool,
) -> dict[str, object]:
    """R-G5 採用ゲート (sealed holdout · Q5 型 precheck)."""
    lt = as_dict(holdout_artifact.get("longterm"))
    preset_rows = as_list(lt.get("presets"))

    combined_ok = True
    combined_details: list[dict[str, object]] = []
    for row in preset_rows:
        block = as_dict(row)
        key = str(block.get("key", ""))
        roi = as_float(block.get("roi"))
        ok = roi is not None and roi >= G5_COMBINED_ROI_MIN
        if key == PRESET_KEY_STANDARD:
            combined_ok = ok
        combined_details.append(
            {
                "key": key,
                "roi": roi,
                "roi_pct": roi * 100.0 if roi is not None else None,
                "pass_standard_required": ok if key == PRESET_KEY_STANDARD else None,
                "pass_all_presets": ok,
            }
        )

    monthly_ok = True
    monthly_failures: list[dict[str, object]] = []
    for row in monthly_roi:
        block = as_dict(row)
        if block.get("preset_key") != PRESET_KEY_STANDARD:
            continue
        roi = as_float(block.get("roi"))
        if roi is None:
            continue
        if roi < G5_SUBWINDOW_ROI_MIN:
            monthly_ok = False
            monthly_failures.append(block)

    standard_capital = next((as_dict(r) for r in holdout_capital if as_dict(r).get("key") == PRESET_KEY_STANDARD), {})
    capital_unavailable = not standard_capital.get("available", False)
    if standard_capital.get("available"):
        holdout_bankrupt_standard = bool(as_dict(standard_capital.get("constrained")).get("bankrupt"))
    else:
        holdout_bankrupt_standard = True
    holdout_bankrupt_any = any(as_dict(r).get("bankrupt") is True for r in holdout_capital)

    bias = as_dict(selection_bias)
    dsr = as_float(bias.get("deflated_sharpe_ratio"), default=0.0)
    dsr_ok = dsr >= G5_DSR_MIN
    pbo = as_float(bias.get("pbo_cscv"))
    pbo_ok = pbo is not None and pbo <= G5_PBO_MAX

    std = _preset_metrics(holdout_artifact, PRESET_KEY_STANDARD)
    std_roi = as_float(std.get("roi"))

    checks_ok = (
        combined_ok and monthly_ok and not holdout_bankrupt_standard and dsr_ok and pbo_ok and not capital_unavailable
    )
    verdict = "PASS" if checks_ok else "NG"

    formal_proceed = checks_ok and run_mode == "final" and not june_oof_pending
    proceed_provisional = checks_ok and run_mode == "precheck"
    proceed = formal_proceed

    return {
        "verdict": verdict,
        "proceed": proceed,
        "proceed_provisional": proceed_provisional,
        "formal_proceed": formal_proceed,
        "run_mode": run_mode,
        "june_oof_pending": june_oof_pending,
        "checks": {
            "standard_holdout_roi_gte_100pct": combined_ok,
            "holdout_monthly_roi_gte_90pct": monthly_ok,
            "holdout_standard_no_bankruptcy": not holdout_bankrupt_standard,
            "holdout_all_presets_no_bankruptcy": not holdout_bankrupt_any,
            "dsr_gte_0_80": dsr_ok,
            "pbo_lte_0_50": pbo_ok,
            "sealed_2026Q2_only": True,
            "diagnostic_q1_excluded": True,
            "holdout_capital_data_complete": not capital_unavailable,
        },
        "metrics": {
            "standard_holdout_roi_pct": std_roi * 100.0 if std_roi is not None else None,
            "deflated_sharpe_ratio": dsr,
            "pbo_cscv": pbo,
            "combined_preset_details": combined_details,
            "monthly_failures": monthly_failures,
            "holdout_bankrupt_any": holdout_bankrupt_any,
        },
        "thresholds": {
            "combined_roi_min": G5_COMBINED_ROI_MIN,
            "subwindow_roi_min": G5_SUBWINDOW_ROI_MIN,
            "dsr_min": G5_DSR_MIN,
            "pbo_max": G5_PBO_MAX,
        },
        "note": (
            "precheck では proceed=False · proceed_provisional のみ参考。"
            "正式 GO/NO-GO は run_mode=final かつ 6 月 OOF 到着後の R5-final で判定。"
        ),
    }


def build_phase_r5_artifact(*, run_mode: R5RunMode = "precheck", skip_bt_if_exists: bool = False) -> PhaseR5Artifact:
    """R5 artifact: eval 再現 · sealed holdout BT · R-G5 precheck."""
    eval_paths = resolve_r5_eval_window_paths()
    holdout_path, coverage = build_r5_holdout_c8_oof()
    holdout_windows = resolve_r5_holdout_window_paths(holdout_path=holdout_path)
    june_pending = bool(coverage.get("june_oof_pending"))

    if skip_bt_if_exists and DEFAULT_EVAL_BT_JSON.is_file():
        eval_artifact = json.loads(DEFAULT_EVAL_BT_JSON.read_text(encoding="utf-8"))
        lt = as_dict(eval_artifact.get("longterm"))
        std_roi: float | None = None
        for row in as_list(lt.get("presets")):
            block = as_dict(row)
            if block.get("key") == PRESET_KEY_STANDARD:
                roi = block.get("roi")
                if isinstance(roi, (int, float)):
                    std_roi = float(roi)
        eval_bt: dict[str, object] = {
            "output_path": str(DEFAULT_EVAL_BT_JSON),
            "standard_combined_roi": std_roi,
            "window_keys": list(eval_paths.keys()),
            "reused_existing": True,
        }
    else:
        eval_bt = _run_pro_quint_bt(
            window_paths=eval_paths,
            output_path=DEFAULT_EVAL_BT_JSON,
            label="eval_c8_baseline",
        )
        eval_artifact = json.loads(Path(str(eval_bt["output_path"])).read_text(encoding="utf-8"))

    g_q4 = evaluate_g_q4(bt_artifact=cast(dict[str, object], eval_artifact))

    if skip_bt_if_exists and DEFAULT_HOLDOUT_BT_JSON.is_file():
        holdout_artifact = json.loads(DEFAULT_HOLDOUT_BT_JSON.read_text(encoding="utf-8"))
        lt_h = as_dict(holdout_artifact.get("longterm"))
        std_roi_h: float | None = None
        for row in as_list(lt_h.get("presets")):
            block = as_dict(row)
            if block.get("key") == PRESET_KEY_STANDARD:
                roi = block.get("roi")
                if isinstance(roi, (int, float)):
                    std_roi_h = float(roi)
        holdout_bt = {
            "output_path": str(DEFAULT_HOLDOUT_BT_JSON),
            "standard_combined_roi": std_roi_h,
            "window_keys": list(holdout_windows.keys()),
            "reused_existing": True,
        }
    else:
        holdout_bt = _run_pro_quint_bt(
            window_paths=holdout_windows,
            output_path=DEFAULT_HOLDOUT_BT_JSON,
            label="holdout_sealed_2026Q2",
        )
        holdout_artifact = json.loads(Path(str(holdout_bt["output_path"])).read_text(encoding="utf-8"))
    monthly_roi = _monthly_roi_from_bt_artifact(cast(dict[str, object], holdout_artifact))

    supplements_h = resolve_settlement_supplements(
        window_to_path=holdout_windows,
        settlement_dir=HOLDOUT_SETTLEMENT_SUBDIR,
        export_missing=False,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    holdout_capital = _collect_holdout_capital_constraint(
        holdout_windows=holdout_windows,
        supplements=supplements_h,
        cfg=cfg,
    )

    eval_supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=DEFAULT_SETTLEMENT_DIR / "r5_eval_c8_baseline",
        export_missing=False,
    )
    eval_daily: dict[str, pd.Series] = {}
    for slot in PRO_PRESET_SLOTS:
        try:
            eval_run = collect_unified_quad_run(
                window_to_path=eval_paths,
                params_toml=DEFAULT_PARAMS_TOML,
                settlement_supplements=eval_supplements,
                config=cfg,
                slots=[slot],
            )
            eval_daily.update(_daily_profits_by_preset(eval_run.purchased_frames))
        except ValueError as exc:
            logger.warning("eval_bias_slot_failed", preset=slot.key, error=str(exc))
    selection_bias = compute_selection_bias_metrics(
        eval_daily,
        n_trials=len(PRO_PRESET_SLOTS),
        initial_capital=float(INITIAL_CAPITAL_JPY),
    )

    g_r5 = evaluate_g_r5(
        holdout_artifact=cast(dict[str, object], holdout_artifact),
        monthly_roi=monthly_roi,
        holdout_capital=holdout_capital,
        selection_bias=cast(dict[str, object], selection_bias),
        run_mode=run_mode,
        june_oof_pending=june_pending,
    )

    notes = [
        "R4 新校正候補 (c9/c10/c11) は使用しない — c8_baseline 温存。",
        f"R4 handoff: G-R4 NG · baseline={R5_L1_Q2_EQUIVALENT}。",
        "Q2 c8 + Q4 profile + Q5 capital constraint を pro_quint に再接続 (本番 TOML/flag 変更なし)。",
        "2026 Q1 (sealed_2026Q1) は採用判定に使用しない。",
        f"holdout: {SEALED_WINDOW_KEY} · {coverage.get('holdout_race_count')} races · "
        f"months={coverage.get('months_present')}。",
    ]
    if june_pending:
        notes.append("6 月 OOF pending — 本 run は R5-precheck · 正式 R-G5 は R5-final 待ち。")
    if g_r5.get("proceed_provisional"):
        notes.append("precheck 暫定条件を満たす — 6 月 OOF 到着後に R5-final を再実行。")
    else:
        notes.append("precheck 暫定条件未達 — holdout 改善または 6 月分待ち。")

    return PhaseR5Artifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        run_mode=run_mode,
        r4_to_r5_handoff=build_r4_to_r5_handoff_section(),
        r5_policy=build_r5_policy_section(run_mode=run_mode),
        sealed_holdout={
            "window_key": SEALED_WINDOW_KEY,
            "holdout_c8_oof_path": str(holdout_path),
            "raw_oof_slice": str(HOLDOUT_OOF_SLICE_OUT),
            **coverage,
        },
        eval_bt=cast(dict[str, object], eval_bt),
        holdout_bt=cast(dict[str, object], holdout_bt),
        monthly_roi_holdout=monthly_roi,
        holdout_capital_constraint=holdout_capital,
        selection_bias_eval=cast(dict[str, object], selection_bias),
        g_q4_structure_eval=g_q4,
        g_r5=g_r5,
        proceed=bool(g_r5.get("proceed")),
        proceed_provisional=bool(g_r5.get("proceed_provisional")),
        formal_proceed=bool(g_r5.get("formal_proceed")),
        notes=notes,
    )


def render_phase_r5_markdown(artifact: PhaseR5Artifact) -> str:
    """R5 evidence Markdown."""
    handoff = as_dict(artifact.get("r4_to_r5_handoff"))
    sealed = as_dict(artifact.get("sealed_holdout"))
    g_r5 = as_dict(artifact.get("g_r5"))
    g_q4 = as_dict(artifact.get("g_q4_structure_eval"))
    eval_bt = as_dict(artifact.get("eval_bt"))
    holdout_bt = as_dict(artifact.get("holdout_bt"))
    checks = as_dict(g_r5.get("checks"))
    metrics = as_dict(g_r5.get("metrics"))

    monthly_lines: list[str] = []
    for row in artifact.get("monthly_roi_holdout") or []:
        block = as_dict(row)
        if block.get("preset_key") != PRESET_KEY_STANDARD:
            continue
        monthly_lines.append(
            f"| {block.get('month')} | {as_float(block.get('roi_pct')):.1f}% | "
            f"{'PASS' if as_float(block.get('roi'), 0) >= G5_SUBWINDOW_ROI_MIN else 'NG'} |"
        )

    eval_roi_pct = as_float(eval_bt.get("standard_combined_roi")) * 100.0
    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))

    return f"""# Phase R R5 — Q 資産再接続 BT (precheck)

- generated_at: `{artifact.get("generated_at")}`
- run_mode: **`{artifact.get("run_mode")}`**
- plan: [`v37_phase_r_l1_pipeline_rebuild.md`](../../../work/plan/v37_phase_r_l1_pipeline_rebuild.md)

## 1. R4 → R5 引き継ぎ

| 項目 | 値 |
| --- | --- |
| R4 overall | **{handoff.get("r4_overall_verdict")}** |
| R4 best_method | **{handoff.get("r4_best_method") or "なし (c8 温存)"}** |
| R5 L1 正本 | **`{handoff.get("r4_baseline_adopted")}`** (= Q2 `{handoff.get("r4_baseline_q2_equivalent")}`) |
| R4 新候補使用 | **{handoff.get("r5_uses_r4_new_calibration")}** |

棄却候補: {", ".join(f"`{m}`" for m in cast(list[str], handoff.get("r4_rejected_methods", [])))}

## 2. R5 方針

- L1: **c8_baseline 温存** (R4 新候補は使わない)
- 再接続: Q2 c8 · Q3 券種 · Q4 プロファイル · Q5 資金制約
- holdout: **`{SEALED_WINDOW_KEY}`** のみ · 2026 Q1 は採用判定に使わない
- 本番 flag / TOML: **変更なし**

## 3. sealed holdout カバレッジ (precheck)

| 項目 | 値 |
| --- | --- |
| レース数 | **{sealed.get("holdout_race_count")}** |
| 期間 | {sealed.get("oof_date_min")} 〜 {sealed.get("oof_date_max")} |
| 月 | {sealed.get("months_present")} |
| 6 月 OOF | **{"pending" if sealed.get("june_oof_pending") else "到着済"}** |

## 4. R-G5 precheck

- verdict: **{g_r5.get("verdict")}**
- proceed (正式): **{artifact.get("proceed")}**
- proceed_provisional: **{artifact.get("proceed_provisional")}**
- 標準 holdout ROI: **{metrics.get("standard_holdout_roi_pct")}%**
- DSR: **{metrics.get("deflated_sharpe_ratio")}** · PBO: **{metrics.get("pbo_cscv")}**

| チェック | 結果 |
| --- | --- |
| 標準 holdout ROI ≥ 100% | {checks.get("standard_holdout_roi_gte_100pct")} |
| 月別 ROI ≥ 90% | {checks.get("holdout_monthly_roi_gte_90pct")} |
| 標準破産なし | {checks.get("holdout_standard_no_bankruptcy")} |
| DSR ≥ 0.80 | {checks.get("dsr_gte_0_80")} |
| PBO ≤ 0.50 | {checks.get("pbo_lte_0_50")} |

### 月別 (標準 preset)

| 月 | ROI | 判定 |
| --- | ---: | --- |
{chr(10).join(monthly_lines) if monthly_lines else "| — | — | — |"}

## 5. eval 参考 · G-Q4 構造

- eval BT (c8_baseline): `{eval_bt.get("output_path")}` · ROI **{eval_roi_pct:.1f}%**
- G-Q4 構造ゲート (eval): **{g_q4.get("verdict")}** — 分散復活は G-Q4 + 見送り逆転解消が両方必要

## 6. holdout BT

- `{holdout_bt.get("output_path")}`

## 7. 注意

{note_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def write_phase_r5_evidence(
    artifact: PhaseR5Artifact,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseR5Artifact:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(dict(artifact), ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_phase_r5_markdown(artifact), encoding="utf-8")
    return artifact


def run_phase_r5_q_asset_reconnect(
    *,
    run_mode: R5RunMode = "precheck",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    skip_bt_if_exists: bool = False,
    allow_june_pending: bool = False,
) -> PhaseR5Artifact:
    """R5 バッチ (precheck 既定)."""
    if run_mode == "final":
        json_path = Path(str(json_path).replace("precheck", "final"))
        md_path = Path(str(md_path).replace("precheck", "final"))
        from vanguard.analysis.phase_r5_final_readiness import preflight_r5_final

        preflight = preflight_r5_final()
        if not preflight.get("can_run_final") and not allow_june_pending:
            msg = "R5-final は 6 月 OOF 到着まで実行できない (june_oof_pending=True)"
            raise RuntimeError(msg)
    artifact = build_phase_r5_artifact(run_mode=run_mode, skip_bt_if_exists=skip_bt_if_exists)
    write_phase_r5_evidence(artifact, json_path=json_path, md_path=md_path)
    g_r5 = as_dict(artifact.get("g_r5"))
    logger.info(
        "phase_r5_complete",
        run_mode=run_mode,
        verdict=g_r5.get("verdict"),
        proceed_provisional=g_r5.get("proceed_provisional"),
        json_path=str(json_path),
    )
    return artifact
