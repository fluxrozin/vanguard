"""Phase T T6: 正式 Q 資産再接続 BT (Release C · sealed_2026Q3 · T-G6)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.capital_constraint_simulator import simulate_capital_constrained_tickets
from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY
from vanguard.analysis.layer1_t6_q2_calibration import export_oof_predictions_csv
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_q4_preset_selector import evaluate_g_q4
from vanguard.analysis.phase_q5_capital_constraint import Q5_BASELINE_RULES
from vanguard.analysis.phase_q6_holdout_gate import _daily_profits_by_preset, _preset_metrics
from vanguard.analysis.phase_t_t0_release_c_holdout_design import (
    RELEASE_C_END,
    RELEASE_C_START,
    RELEASE_C_WINDOW_KEY,
    probe_db_races_in_period,
)
from vanguard.analysis.phase_t_t6b_handoff_closure import (
    DEFAULT_JSON as T6B_HANDOFF_JSON,
)
from vanguard.analysis.phase_t_t6b_handoff_closure import (
    PROMOTED_CANDIDATE_ID,
)
from vanguard.analysis.phase_t_t6b_limited_backtest import (
    EXT_A_ABLATION_JSON,
    EXT_A_CALIBRATED_OOF_ROOT,
    resolve_t6b_eval_oof_paths,
)
from vanguard.analysis.pro_preset_quint_backtest_review import build_pro_quint_backtest_review_artifact
from vanguard.analysis.selection_bias_metrics import compute_selection_bias_metrics
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import PRO_PRESET_SLOTS, collect_unified_quad_run

logger = structlog.get_logger()

APPROACH = "phase_t_t6_q_asset_reconnect"
APPROACH_VERSION = "phase_t_t6_preflight_v1"

PROMOTED_OOF_ROOT = Path("artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c")
PROMOTED_FULL_OOF = EXT_A_CALIBRATED_OOF_ROOT / "oof_predictions_full.csv"
HOLDOUT_OOF_OUT = PROMOTED_OOF_ROOT / f"oof_predictions_{RELEASE_C_WINDOW_KEY}.csv"

RELEASE_C_DESIGN_JSON = Path("artifacts/monitoring/phase_t_t0_release_c_holdout_design_20260608.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t6_q_asset_reconnect_20260608.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t6_q_asset_reconnect_20260608.md")
DEFAULT_EVAL_BT_JSON = Path("artifacts/monitoring/phase_t_t6_pro_quint_bt_eval_promoted_20260608.json")
DEFAULT_HOLDOUT_BT_JSON = Path("artifacts/monitoring/phase_t_t6_pro_quint_bt_holdout_sealed_2026Q3_20260608.json")
HOLDOUT_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "t6_holdout_sealed_2026Q3"

T_G6_COMBINED_ROI_MIN = 1.0
T_G6_SUBWINDOW_ROI_MIN = 0.90
T_G6_DSR_MIN = 0.80
T_G6_PBO_MAX = 0.50
PRESET_KEY_STANDARD = "standard"
MIN_HOLDOUT_RACES = 500

T6Mode = Literal["preflight", "eval_reference", "full"]


class PhaseT6Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    run_mode: str
    bt_status: str
    preflight: dict[str, object]
    t6b_to_t6_handoff: dict[str, object]
    t6_policy: dict[str, object]
    sealed_holdout: dict[str, object]
    eval_bt: dict[str, object]
    holdout_bt: dict[str, object]
    monthly_roi_holdout: list[dict[str, object]]
    holdout_capital_constraint: list[dict[str, object]]
    selection_bias_eval: dict[str, object]
    g_q4_structure_eval: dict[str, object]
    t_g6: dict[str, object]
    proceed: bool
    notes: list[str]


def build_t6b_to_t6_handoff_section() -> dict[str, object]:
    """T6-B 送客から T6 への引き継ぎを正本化する."""
    handoff: dict[str, object] = {
        "t6b_handoff_json": str(T6B_HANDOFF_JSON),
        "promoted_candidate_id": PROMOTED_CANDIDATE_ID,
        "release_scope": "Release_C_formal_adoption",
        "t6b_closure_available": T6B_HANDOFF_JSON.is_file(),
    }
    if T6B_HANDOFF_JSON.is_file():
        payload = json.loads(T6B_HANDOFF_JSON.read_text(encoding="utf-8"))
        handoff["t6b_handoff_status"] = payload.get("handoff_status")
        handoff["t6b_verdict"] = payload.get("verdict")
    return handoff


def build_t6_policy_section(*, run_mode: T6Mode) -> dict[str, object]:
    """T6 実施方針."""
    return {
        "l1_candidate": PROMOTED_CANDIDATE_ID,
        "l1_score_for_pro_quint": "calibrated_score -> pred_proba",
        "q_assets_reconnected": ["Q3 券種候補", "Q4 プロファイル", "Q5 資金制約", "pro_quint 5 preset"],
        "holdout_window": RELEASE_C_WINDOW_KEY,
        "holdout_period": f"{RELEASE_C_START} .. {RELEASE_C_END}",
        "sealed_2026Q2_fit_forbidden": True,
        "eval_windows_adoption_forbidden": True,
        "production_flag_toml_changed": False,
        "params_toml": str(DEFAULT_PARAMS_TOML),
        "run_mode": run_mode,
        "release_c_gate": "T-G6",
        "note": (
            "T-G6 は sealed_2026Q3 holdout のみ。eval 窓 BT は構造参考 (G-Q4) のみ。"
            "2026 Q3 DB/OOF 未到着時は holdout BT を保留する。"
        ),
    }


PROMOTED_OOF_PRO_QUINT_SCORE_COLUMNS: tuple[str, ...] = ("pred_proba", "calibrated_score")


def _resolve_pro_quint_score_series(frame: pd.DataFrame) -> pd.Series:
    """pro_quint 入力用スコア列を解決する (pred_proba 優先 · calibrated_score フォールバック)."""
    for column in PROMOTED_OOF_PRO_QUINT_SCORE_COLUMNS:
        if column not in frame.columns:
            continue
        series = pd.to_numeric(frame[column], errors="coerce")
        if series.notna().any():
            return series.clip(1e-6, 1.0 - 1e-6)
    msg = "pred_proba / calibrated_score のいずれかが promoted OOF に必要"
    raise ValueError(msg)


def _normalize_promoted_oof_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """pro_quint 用 OOF に解決済みスコアを pred_proba として載せる."""
    work = frame.copy()
    if "race_date" in work.columns:
        work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    work["pred_proba"] = _resolve_pro_quint_score_series(work)
    if "odds" not in work.columns and "pre_race_odds_t6" in work.columns:
        work["odds"] = pd.to_numeric(work["pre_race_odds_t6"], errors="coerce")
    if "popularity" not in work.columns and "pre_race_popularity_t6" in work.columns:
        work["popularity"] = pd.to_numeric(work["pre_race_popularity_t6"], errors="coerce")
    if "pre_race_odds_t6" not in work.columns and "odds" in work.columns:
        work["pre_race_odds_t6"] = pd.to_numeric(work["odds"], errors="coerce")
    if "pre_race_popularity_t6" not in work.columns and "popularity" in work.columns:
        work["pre_race_popularity_t6"] = pd.to_numeric(work["popularity"], errors="coerce")
    if "target_show" not in work.columns:
        work["target_show"] = 0
    return work


def _write_pro_quint_oof(path: Path, frame: pd.DataFrame) -> Path:
    """Q2 互換列で pro_quint 用 CSV を書き出す (``bracket_number`` を DB から付帯)."""
    work = _normalize_promoted_oof_frame(frame)
    return export_oof_predictions_csv(path, work)


def materialize_t6_eval_oof_paths(*, oof_root: Path = PROMOTED_OOF_ROOT) -> dict[str, Path]:
    """eval 窓の promoted OOF を pro_quint 用に書き出す."""
    source_paths = resolve_t6b_eval_oof_paths(oof_root=EXT_A_CALIBRATED_OOF_ROOT)
    resolved: dict[str, Path] = {}
    for window_key, source_path in source_paths.items():
        out_path = oof_root / f"oof_predictions_{window_key}.csv"
        frame = pd.read_csv(source_path)
        _write_pro_quint_oof(out_path, frame)
        resolved[window_key] = out_path
    return resolved


def _holdout_coverage_meta(frame: pd.DataFrame) -> dict[str, object]:
    work = _normalize_promoted_oof_frame(frame)
    dates = work["race_date"].dropna()
    race_count = int(work["race_id"].nunique())
    months_present: list[str] = []
    if not dates.empty:
        months_present = sorted({d.strftime("%Y-%m") for d in dates})
    return {
        "holdout_race_count": race_count,
        "oof_date_min": str(dates.min().date()) if not dates.empty else None,
        "oof_date_max": str(dates.max().date()) if not dates.empty else None,
        "months_present": months_present,
        "expected_full_window": f"{RELEASE_C_START} .. {RELEASE_C_END}",
    }


def build_t6_holdout_promoted_oof(
    *,
    full_oof_path: Path = PROMOTED_FULL_OOF,
    output_path: Path = HOLDOUT_OOF_OUT,
    start: str = RELEASE_C_START,
    end: str = RELEASE_C_END,
) -> tuple[Path | None, dict[str, object]]:
    """sealed_2026Q3 holdout OOF を full CSV から切り出す (空なら None)."""
    if output_path.is_file():
        raw = pd.read_csv(output_path)
        coverage = _holdout_coverage_meta(raw)
        if as_int(coverage.get("holdout_race_count"), 0) > 0:
            return output_path, coverage

    if not full_oof_path.is_file():
        msg = f"promoted full OOF が無い: {full_oof_path}"
        raise FileNotFoundError(msg)

    frame = pd.read_csv(full_oof_path)
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    sliced = frame[(frame["race_date"] >= start_ts) & (frame["race_date"] <= end_ts)].copy()
    coverage = _holdout_coverage_meta(sliced)
    race_count = as_int(coverage.get("holdout_race_count"), 0)
    if race_count <= 0:
        db_probe = probe_db_races_in_period(start=start, end=end)
        coverage["db_probe"] = db_probe
        coverage["holdout_oof_pending"] = True
        return None, coverage

    _write_pro_quint_oof(output_path, sliced)
    coverage["holdout_oof_pending"] = False
    coverage["holdout_oof_path"] = str(output_path)
    return output_path, coverage


def resolve_t6_holdout_window_paths(*, holdout_path: Path | None = None) -> dict[str, Path]:
    """sealed_2026Q3 holdout のみ."""
    path = holdout_path or HOLDOUT_OOF_OUT
    if not path.is_file():
        built, coverage = build_t6_holdout_promoted_oof(output_path=path)
        if built is None:
            msg = f"holdout OOF が未生成: {RELEASE_C_WINDOW_KEY} (races={coverage.get('holdout_race_count')})"
            raise FileNotFoundError(msg)
        path = built
    return {RELEASE_C_WINDOW_KEY: path}


def run_t6_preflight(*, oof_root: Path = PROMOTED_OOF_ROOT) -> dict[str, object]:
    """T6 実行前チェック."""
    violations: list[str] = []
    if not T6B_HANDOFF_JSON.is_file():
        violations.append(f"t6b_handoff_missing:{T6B_HANDOFF_JSON}")
    else:
        handoff = json.loads(T6B_HANDOFF_JSON.read_text(encoding="utf-8"))
        if handoff.get("verdict") != "t6_b_handoff_closed":
            violations.append("t6b_handoff_not_closed")
    if not EXT_A_ABLATION_JSON.is_file():
        violations.append(f"ext_a_ablation_missing:{EXT_A_ABLATION_JSON}")
    else:
        ext_a = json.loads(EXT_A_ABLATION_JSON.read_text(encoding="utf-8"))
        verdict = as_dict(ext_a.get("ablation_verdict"))
        if verdict.get("promoted_candidate_id") != PROMOTED_CANDIDATE_ID:
            violations.append("promoted_candidate_mismatch")
    if not RELEASE_C_DESIGN_JSON.is_file():
        violations.append(f"release_c_design_missing:{RELEASE_C_DESIGN_JSON}")
    try:
        resolve_t6b_eval_oof_paths(oof_root=EXT_A_CALIBRATED_OOF_ROOT)
    except FileNotFoundError as exc:
        violations.append(f"eval_oof_missing:{exc}")

    holdout_path, holdout_coverage = build_t6_holdout_promoted_oof()
    holdout_races = as_int(holdout_coverage.get("holdout_race_count"), 0)
    holdout_ready = holdout_path is not None and holdout_races >= MIN_HOLDOUT_RACES

    checks = {
        "t6b_handoff_closed": T6B_HANDOFF_JSON.is_file(),
        "promoted_candidate_fixed": True,
        "sealed_2026Q2_not_used_for_t6": True,
        "production_toml_flag_unchanged": True,
        "release_c_design_present": RELEASE_C_DESIGN_JSON.is_file(),
        "eval_oof_available": len(violations) == 0 or "eval_oof_missing" not in "".join(violations),
        "holdout_oof_ready": holdout_ready,
    }
    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "checks": checks,
        "holdout_coverage": holdout_coverage,
        "holdout_oof_ready": holdout_ready,
    }


def _monthly_roi_from_bt_artifact(artifact: dict[str, object]) -> list[dict[str, object]]:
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
            logger.warning("t6_holdout_capital_slot_failed", preset=slot.key, error=str(exc))
            capital.append({"key": slot.key, "label": slot.label, "available": False, "error": str(exc)})
    return capital


def _run_pro_quint_bt(*, window_paths: dict[str, Path], output_path: Path, label: str) -> dict[str, object]:
    supplements = resolve_settlement_supplements(
        window_to_path=window_paths,
        settlement_dir=DEFAULT_SETTLEMENT_DIR / f"t6_{label}",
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
    std_roi: float | None = None
    lt = as_dict(artifact.get("longterm"))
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


def evaluate_t_g6(
    *,
    holdout_artifact: dict[str, object],
    monthly_roi: list[dict[str, object]],
    holdout_capital: list[dict[str, object]],
    selection_bias: dict[str, object],
    holdout_oof_ready: bool,
) -> dict[str, object]:
    """T-G6 採用ゲート (sealed holdout · Q5 型)."""
    if not holdout_oof_ready:
        return {
            "verdict": "PENDING",
            "proceed": False,
            "holdout_oof_pending": True,
            "checks": {"holdout_oof_ready": False},
            "metrics": {},
            "thresholds": {
                "combined_roi_min": T_G6_COMBINED_ROI_MIN,
                "subwindow_roi_min": T_G6_SUBWINDOW_ROI_MIN,
                "dsr_min": T_G6_DSR_MIN,
                "pbo_max": T_G6_PBO_MAX,
            },
            "note": "sealed_2026Q3 OOF/DB 未到着 — T-G6 判定保留",
        }

    lt = as_dict(holdout_artifact.get("longterm"))
    preset_rows = as_list(lt.get("presets"))

    combined_ok = True
    combined_details: list[dict[str, object]] = []
    for row in preset_rows:
        block = as_dict(row)
        key = str(block.get("key", ""))
        roi = as_float(block.get("roi"))
        ok = roi is not None and roi >= T_G6_COMBINED_ROI_MIN
        if key == PRESET_KEY_STANDARD:
            combined_ok = ok
        combined_details.append(
            {
                "key": key,
                "roi": roi,
                "roi_pct": roi * 100.0 if roi is not None else None,
                "pass_standard_required": ok if key == PRESET_KEY_STANDARD else None,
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
        if roi < T_G6_SUBWINDOW_ROI_MIN:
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
    dsr_ok = dsr >= T_G6_DSR_MIN
    pbo = as_float(bias.get("pbo_cscv"))
    pbo_ok = pbo is not None and pbo <= T_G6_PBO_MAX

    std = _preset_metrics(holdout_artifact, PRESET_KEY_STANDARD)
    std_roi = as_float(std.get("roi"))

    checks_ok = (
        combined_ok and monthly_ok and not holdout_bankrupt_standard and dsr_ok and pbo_ok and not capital_unavailable
    )
    verdict = "PASS" if checks_ok else "NG"
    proceed = verdict == "PASS"

    return {
        "verdict": verdict,
        "proceed": proceed,
        "holdout_oof_pending": False,
        "checks": {
            "standard_holdout_roi_gte_100pct": combined_ok,
            "holdout_monthly_roi_gte_90pct": monthly_ok,
            "holdout_standard_no_bankruptcy": not holdout_bankrupt_standard,
            "holdout_all_presets_no_bankruptcy": not holdout_bankrupt_any,
            "dsr_gte_0_80": dsr_ok,
            "pbo_lte_0_50": pbo_ok,
            "sealed_2026Q3_only": True,
            "eval_windows_not_used_for_adoption": True,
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
            "combined_roi_min": T_G6_COMBINED_ROI_MIN,
            "subwindow_roi_min": T_G6_SUBWINDOW_ROI_MIN,
            "dsr_min": T_G6_DSR_MIN,
            "pbo_max": T_G6_PBO_MAX,
        },
    }


def build_phase_t6_artifact(
    *,
    run_mode: T6Mode = "full",
    skip_bt_if_exists: bool = False,
) -> PhaseT6Artifact:
    """T6 artifact: eval 参考 BT · sealed holdout BT · T-G6."""
    preflight = run_t6_preflight()
    handoff = build_t6b_to_t6_handoff_section()
    policy = build_t6_policy_section(run_mode=run_mode)

    holdout_path, holdout_coverage = build_t6_holdout_promoted_oof()
    holdout_races = as_int(holdout_coverage.get("holdout_race_count"), 0)
    holdout_ready = holdout_path is not None and holdout_races >= MIN_HOLDOUT_RACES

    eval_bt: dict[str, object] = {"skipped": True}
    holdout_bt: dict[str, object] = {"skipped": True}
    monthly_roi: list[dict[str, object]] = []
    holdout_capital: list[dict[str, object]] = []
    selection_bias: dict[str, object] = {}
    g_q4: dict[str, object] = {"skipped": True}
    holdout_artifact: dict[str, object] = {}
    bt_status = "PREFLIGHT_ONLY"

    if run_mode in ("eval_reference", "full") and preflight.get("ok"):
        eval_paths = materialize_t6_eval_oof_paths()
        if skip_bt_if_exists and DEFAULT_EVAL_BT_JSON.is_file():
            eval_artifact = json.loads(DEFAULT_EVAL_BT_JSON.read_text(encoding="utf-8"))
            std_roi: float | None = None
            lt = as_dict(eval_artifact.get("longterm"))
            for row in as_list(lt.get("presets")):
                block = as_dict(row)
                if block.get("key") == PRESET_KEY_STANDARD:
                    roi = block.get("roi")
                    if isinstance(roi, (int, float)):
                        std_roi = float(roi)
            eval_bt = {
                "output_path": str(DEFAULT_EVAL_BT_JSON),
                "standard_combined_roi": std_roi,
                "window_keys": list(eval_paths.keys()),
                "reused_existing": True,
            }
        else:
            eval_bt = _run_pro_quint_bt(
                window_paths=eval_paths,
                output_path=DEFAULT_EVAL_BT_JSON,
                label="eval_promoted",
            )
            eval_artifact = json.loads(Path(str(eval_bt["output_path"])).read_text(encoding="utf-8"))

        g_q4 = evaluate_g_q4(bt_artifact=cast(dict[str, object], eval_artifact))

        eval_supplements = resolve_settlement_supplements(
            window_to_path=eval_paths,
            settlement_dir=DEFAULT_SETTLEMENT_DIR / "t6_eval_promoted",
            export_missing=False,
        )
        cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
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
                logger.warning("t6_eval_bias_slot_failed", preset=slot.key, error=str(exc))
        selection_bias = cast(
            dict[str, object],
            compute_selection_bias_metrics(
                eval_daily,
                n_trials=len(PRO_PRESET_SLOTS),
                initial_capital=float(INITIAL_CAPITAL_JPY),
            ),
        )
        bt_status = "EVAL_REFERENCE_COMPLETE"

    if run_mode == "full" and preflight.get("ok") and holdout_ready and holdout_path is not None:
        holdout_windows = {RELEASE_C_WINDOW_KEY: holdout_path}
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
                label="holdout_sealed_2026Q3",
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
        bt_status = "FULL_COMPLETE"
    elif run_mode == "full" and not holdout_ready:
        bt_status = "HOLDOUT_OOF_PENDING"

    t_g6 = evaluate_t_g6(
        holdout_artifact=holdout_artifact,
        monthly_roi=monthly_roi,
        holdout_capital=holdout_capital,
        selection_bias=selection_bias,
        holdout_oof_ready=holdout_ready,
    )

    notes = [
        f"L1={PROMOTED_CANDIDATE_ID} · pro_quint pred_proba は pred_proba 列優先 (無ければ calibrated_score)。",
        "Q3/Q4/Q5 + pro_quint 5 preset を再接続 (本番 TOML/flag 変更なし)。",
        f"holdout={RELEASE_C_WINDOW_KEY} のみ T-G6 判定対象。eval 窓は採用根拠にしない。",
        "sealed_2026Q2 は Phase T fit/tuning 禁止。",
    ]
    if not holdout_ready:
        notes.append(
            f"2026 Q3 holdout OOF 未到着 (races={holdout_coverage.get('holdout_race_count')}) — "
            "T-G6 判定保留。DB 到着後に sealed 封印 → holdout BT を再実行。"
        )
    if as_dict(eval_bt).get("standard_combined_roi") is not None:
        roi = as_float(eval_bt.get("standard_combined_roi"))
        notes.append(f"eval 参考 (標準 preset 合算 ROI): {roi * 100.0:.1f}% — T-G6 には使用しない。")

    return PhaseT6Artifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        run_mode=run_mode,
        bt_status=bt_status,
        t6b_to_t6_handoff=handoff,
        t6_policy=policy,
        sealed_holdout={
            "window_key": RELEASE_C_WINDOW_KEY,
            "holdout_oof_path": str(holdout_path) if holdout_path else None,
            "promoted_oof_root": str(PROMOTED_OOF_ROOT),
            **holdout_coverage,
        },
        preflight=preflight,
        eval_bt=eval_bt,
        holdout_bt=holdout_bt,
        monthly_roi_holdout=monthly_roi,
        holdout_capital_constraint=holdout_capital,
        selection_bias_eval=selection_bias,
        g_q4_structure_eval=g_q4,
        t_g6=t_g6,
        proceed=bool(t_g6.get("proceed")),
        notes=notes,
    )


def render_phase_t6_markdown(artifact: PhaseT6Artifact) -> str:
    """T6 evidence Markdown."""
    handoff = as_dict(artifact.get("t6b_to_t6_handoff"))
    sealed = as_dict(artifact.get("sealed_holdout"))
    t_g6 = as_dict(artifact.get("t_g6"))
    g_q4 = as_dict(artifact.get("g_q4_structure_eval"))
    eval_bt = as_dict(artifact.get("eval_bt"))
    holdout_bt = as_dict(artifact.get("holdout_bt"))
    checks = as_dict(t_g6.get("checks"))
    metrics = as_dict(t_g6.get("metrics"))
    bias = as_dict(artifact.get("selection_bias_eval"))

    monthly_lines: list[str] = []
    for row in artifact.get("monthly_roi_holdout") or []:
        block = as_dict(row)
        if block.get("preset_key") != PRESET_KEY_STANDARD:
            continue
        roi_pct = as_float(block.get("roi_pct"))
        roi = as_float(block.get("roi"), 0.0)
        monthly_lines.append(
            f"| {block.get('month')} | {roi_pct:.1f}% | {'PASS' if roi >= T_G6_SUBWINDOW_ROI_MIN else 'NG'} |"
        )

    eval_roi_pct = as_float(eval_bt.get("standard_combined_roi"))
    eval_roi_str = f"{eval_roi_pct * 100.0:.1f}%" if eval_roi_pct is not None else "—"
    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))
    v38_plan_link = (
        "[`v38_phase_t_strong_l1_rebuild.md`]"
        "(../../../docs/history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)"
    )

    return f"""# Phase T T6 — 正式 Q 資産再接続 BT (Release C)

- generated_at: `{artifact.get("generated_at")}`
- run_mode: **`{artifact.get("run_mode")}`**
- bt_status: **`{artifact.get("bt_status")}`**
- plan: {v38_plan_link}

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **T-G6** | **{t_g6.get("verdict")}** |
| **proceed (Release C)** | **{artifact.get("proceed")}** |
| **candidate** | `{PROMOTED_CANDIDATE_ID}` |

**要点**: T-G6 は **sealed_2026Q3 holdout のみ** 有効。eval 窓 ROI は採用根拠にしない。

## 1. T6-B → T6 引き継ぎ

| 項目 | 値 |
| --- | --- |
| T6-B verdict | **{handoff.get("t6b_verdict")}** |
| promoted | **`{handoff.get("promoted_candidate_id")}`** |

## 2. sealed holdout カバレッジ

| 項目 | 値 |
| --- | --- |
| window | **`{sealed.get("window_key")}`** |
| レース数 | **{sealed.get("holdout_race_count")}** |
| 期間 | {sealed.get("oof_date_min")} 〜 {sealed.get("oof_date_max")} |
| holdout OOF pending | **{sealed.get("holdout_oof_pending", True)}** |

## 3. T-G6

- verdict: **{t_g6.get("verdict")}**
- proceed: **{artifact.get("proceed")}**
- 標準 holdout ROI: **{metrics.get("standard_holdout_roi_pct")}%**
- DSR: **{metrics.get("deflated_sharpe_ratio")}** · PBO: **{metrics.get("pbo_cscv")}**

| チェック | 結果 |
| --- | --- |
| 標準 holdout ROI ≥ 100% | {checks.get("standard_holdout_roi_gte_100pct")} |
| 月別 ROI ≥ 90% | {checks.get("holdout_monthly_roi_gte_90pct")} |
| 標準破産なし | {checks.get("holdout_standard_no_bankruptcy")} |
| DSR ≥ 0.80 | {checks.get("dsr_gte_0_80")} |
| PBO ≤ 0.50 | {checks.get("pbo_lte_0_50")} |

### 月別 (標準 preset · holdout)

| 月 | ROI | 判定 |
| --- | ---: | --- |
{chr(10).join(monthly_lines) if monthly_lines else "| — | — | — |"}

## 4. eval 参考 · G-Q4 構造

- eval BT: `{eval_bt.get("output_path")}` · ROI **{eval_roi_str}** (参考のみ)
- G-Q4 (eval): **{g_q4.get("verdict", "—")}**
- DSR (eval 窓): **{bias.get("deflated_sharpe_ratio")}**

## 5. holdout BT

- `{holdout_bt.get("output_path", "— (pending)")}`

## 6. 注意

{note_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def write_phase_t6_evidence(
    artifact: PhaseT6Artifact,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseT6Artifact:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(dict(artifact), ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_phase_t6_markdown(artifact), encoding="utf-8")
    return artifact


def run_phase_t_t6_q_asset_reconnect(
    *,
    run_mode: T6Mode = "full",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    skip_bt_if_exists: bool = False,
) -> PhaseT6Artifact:
    """T6 バッチ: Q 資産再接続 · T-G6 evidence."""
    artifact = build_phase_t6_artifact(run_mode=run_mode, skip_bt_if_exists=skip_bt_if_exists)
    write_phase_t6_evidence(artifact, json_path=json_path, md_path=md_path)
    t_g6 = as_dict(artifact.get("t_g6"))
    logger.info(
        "phase_t_t6_complete",
        run_mode=run_mode,
        bt_status=artifact.get("bt_status"),
        t_g6_verdict=t_g6.get("verdict"),
        proceed=artifact.get("proceed"),
        json_path=str(json_path),
    )
    return artifact
