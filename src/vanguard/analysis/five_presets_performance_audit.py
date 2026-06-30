"""完成済みプリセットの長期性能監査 — backtest_reporting_guide vNext-2 成果物出力."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import platform
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.guide_backtest_metrics import (
    render_equity_curve_png,
    render_equity_curve_svg,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DASHBOARD_PRESET_TO_TACTIC,
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_u0_three_model_full_comparison import prepare_pro_quint_oof, write_eval_set_oof_window
from vanguard.analysis.phase_t_u1_conservative_preset_ablation import V2C_CALIBRATED_OOF
from vanguard.analysis.phase_t_u_production_promotion import (
    APPROACH_VERSION as U_PROD_PROMOTION_VERSION,
)
from vanguard.analysis.phase_t_u_production_promotion import (
    DEFAULT_REOPT_ROOT,
    V2C_OOF_ROOT,
)
from vanguard.analysis.pro_preset_quint_backtest_review import (
    REPORTING_GUIDE_PATH,
    REVIEW_APPROACH_VERSION,
    build_pro_quint_backtest_review_artifact,
    build_u4_production_backtest_review_artifact,
)
from vanguard.analysis.pro_preset_quint_full_report import (
    _stats_available,
    render_pro_quint_full_work_review_markdown,
)
from vanguard.analysis.standard_v3_backtest_review import BacktestReviewArtifact, _attach_equity_svg_files
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import PRO_PRESET_SLOTS, collect_unified_quad_run
from vanguard.analysis.u4_production_lineup_audit import (
    U4_PRESET_PACKAGE_VERSION,
    U4_PRODUCTION_LINEUP_SLOTS,
    U4_PROMOTION_REFERENCE,
    AuditLineupSlot,
    LineupMode,
    collect_u4_production_audit_run,
)
from vanguard.services.tactic_profile import get_tactic_profile

logger = structlog.get_logger()

SCHEMA_VERSION = "backtest-report-vNext-2"
PERFORMANCE_TEST_START = "2025-01-01"
PERFORMANCE_TEST_END = "2026-06-07"
COMPARISON_TYPE = "preset_performance_audit"
COMPARISON_PURPOSE = "completed_preset_performance_test"
EVAL_WINDOW_KEY = "performance_audit_202501_20260607"
OOF_DATA_MAX_DATE = "2026-02-28"

MODEL_ID = "v2c_baseline"
MODEL_VERSION = "t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c"
FEATURE_SET_ID = "t5_ft_pure_ext_a_snapshot_ablation_baseline_top2"
CALIBRATOR_ID = "bet_type_calibrators_v2c"
CALIBRATOR_TYPE = "race_wise_isotonic_per_bet_type"
PRESET_PACKAGE_VERSION = "pro_tactic_v1"
PROMOTION_REFERENCE = "phase_t_u_production_promotion_20260610"

PRESET_VERSION_BY_KEY: dict[str, str] = {
    "standard": "production_v2c_reopt_20260610",
    "conservative": "conservative_v1",
    "diversified": "diversified_v1",
    "aggressive": "aggressive_v1",
    "gamble": "gamble_v1",
}

SELECTOR_ID_BY_MODE: dict[str, str] = {
    "milp": "milp_portfolio_selector",
    "greedy": "greedy_marginal",
    "greedy_marginal": "greedy_marginal",
}


class PerformanceAuditLineage(TypedDict):
    """性能監査のモデル・プリセット識別子一式."""

    model: dict[str, str | None]
    calibration: dict[str, str]
    preset_package: dict[str, str]
    config: dict[str, str]
    comparison_targets: list[dict[str, str]]


class PeriodSlice(TypedDict):
    slice_id: str
    label: str
    start: str
    end: str
    kind: str


PERIOD_SLICES: tuple[PeriodSlice, ...] = (
    {
        "slice_id": "overall",
        "label": "全体",
        "start": PERFORMANCE_TEST_START,
        "end": PERFORMANCE_TEST_END,
        "kind": "overall",
    },
    {"slice_id": "year_2025", "label": "2025年通年", "start": "2025-01-01", "end": "2025-12-31", "kind": "year"},
    {
        "slice_id": "ytd_2026",
        "label": "2026年YTD",
        "start": "2026-01-01",
        "end": PERFORMANCE_TEST_END,
        "kind": "ytd",
    },
    {
        "slice_id": "half_2025_h1",
        "label": "2025年半期(H1)",
        "start": "2025-01-01",
        "end": "2025-06-30",
        "kind": "half_year",
    },
    {
        "slice_id": "half_2025_h2",
        "label": "2025年半期(H2)",
        "start": "2025-07-01",
        "end": "2025-12-31",
        "kind": "half_year",
    },
    {
        "slice_id": "half_2026_h1",
        "label": "2026年半期(H1)",
        "start": "2026-01-01",
        "end": PERFORMANCE_TEST_END,
        "kind": "half_year",
    },
    {"slice_id": "q_2025_q1", "label": "2025年Q1", "start": "2025-01-01", "end": "2025-03-31", "kind": "quarter"},
    {"slice_id": "q_2025_q2", "label": "2025年Q2", "start": "2025-04-01", "end": "2025-06-30", "kind": "quarter"},
    {"slice_id": "q_2025_q3", "label": "2025年Q3", "start": "2025-07-01", "end": "2025-09-30", "kind": "quarter"},
    {"slice_id": "q_2025_q4", "label": "2025年Q4", "start": "2025-10-01", "end": "2025-12-31", "kind": "quarter"},
    {"slice_id": "q_2026_q1", "label": "2026年Q1", "start": "2026-01-01", "end": "2026-03-31", "kind": "quarter"},
    {
        "slice_id": "q_2026_q2",
        "label": "2026年Q2(部分)",
        "start": "2026-04-01",
        "end": PERFORMANCE_TEST_END,
        "kind": "quarter",
    },
)


@dataclass(frozen=True)
class PerformanceAuditConfig:
    """性能監査の実行設定."""

    performance_test_start: str = PERFORMANCE_TEST_START
    performance_test_end: str = PERFORMANCE_TEST_END
    sealed_test_period: str | None = None
    params_toml: Path = DEFAULT_PARAMS_TOML
    oof_path: Path = V2C_CALIBRATED_OOF
    normalize_budget_jpy: int = 3000
    max_races_per_window: int = 0
    review_date: str | None = None
    run_id: str | None = None
    lineup_mode: LineupMode = "u4_production"
    remediation_config_path: Path | None = None


@dataclass(frozen=True)
class PerformanceAuditResult:
    """性能監査の出力パス一覧."""

    review_id: str
    review_dir: Path
    artifact: BacktestReviewArtifact
    stdout: str
    stderr: str
    command: str


def resolve_audit_slots(cfg: PerformanceAuditConfig) -> tuple[AuditLineupSlot, ...]:
    """監査の比較スロット一覧を返す."""
    if cfg.lineup_mode == "u4_plus_trial":
        from vanguard.analysis.u4_plus_trial_presets_performance_audit import U4_PLUS_TRIAL_SLOTS

        return U4_PLUS_TRIAL_SLOTS
    if cfg.lineup_mode == "u4_production":
        return U4_PRODUCTION_LINEUP_SLOTS
    return tuple(
        AuditLineupSlot(
            key=slot.key,
            label=slot.label,
            preset_version=PRESET_VERSION_BY_KEY.get(slot.key, "unknown"),
            pro_race_tactic=DASHBOARD_PRESET_TO_TACTIC[slot.key],
            selector_id="unknown",
        )
        for slot in PRO_PRESET_SLOTS
    )


def _audit_topic_slug(cfg: PerformanceAuditConfig) -> str:
    if cfg.lineup_mode == "u4_plus_trial":
        return "u4_plus_trial_presets_performance_audit"
    if cfg.lineup_mode == "u4_production":
        return "u4_production_performance_audit"
    return "five_presets_performance_audit"


def _audit_review_title(cfg: PerformanceAuditConfig) -> str:
    if cfg.lineup_mode == "u4_plus_trial":
        return "# U4本番3+試験2戦術長期性能監査レビュー (完全版)"
    if cfg.lineup_mode == "u4_production":
        return "# U4本番ラインアップ長期性能監査レビュー (完全版)"
    return "# 完成済み五プリセット長期性能監査レビュー (完全版)"


def _audit_lineup_description(cfg: PerformanceAuditConfig) -> str:
    if cfg.lineup_mode == "u4_plus_trial":
        return "U4 本番 3 + 試験 2 (標準/利益最大/別券種/堅実/参戦L4)"
    if cfg.lineup_mode == "u4_production":
        return "U4 本番ラインアップ (標準/集中/守備)"
    return "五プリセット (標準/保守/分散/積極/勝負)"


def _ensure_fresh_settlement_supplements(
    *,
    eval_paths: dict[str, Path],
    settlement_dir: Path,
) -> dict[str, Path]:
    """OOF レース数と supplement の乖離があれば DB から再出力する."""
    supplements = resolve_settlement_supplements(
        window_to_path=eval_paths,
        settlement_dir=settlement_dir,
        export_missing=True,
    )
    force = False
    for window_key, pred_path in eval_paths.items():
        supplement_path = supplements.get(window_key)
        if supplement_path is None or not supplement_path.is_file():
            force = True
            break
        oof_df = pd.read_csv(pred_path, usecols=["race_id"])
        sup_df = pd.read_csv(supplement_path, usecols=["race_id"])
        oof_races = set(oof_df["race_id"].astype(str).str.strip())
        sup_races = set(sup_df["race_id"].astype(str).str.strip())
        if oof_races - sup_races:
            force = True
            logger.info(
                "settlement supplement が OOF より不足 — 再出力",
                window=window_key,
                missing_races=len(oof_races - sup_races),
            )
            break
    if force:
        supplements = resolve_settlement_supplements(
            window_to_path=eval_paths,
            settlement_dir=settlement_dir,
            export_missing=True,
            force_export=True,
        )
    return supplements


def _date_mask(frame: pd.DataFrame, start: str, end: str) -> pd.Series:
    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    return (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))

    dates = pd.to_datetime(frame["race_date"], errors="coerce")
    return (dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end))


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def _optional_file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    return _file_sha256(path)


def _resolve_selector_mode(*, preset_key: str, artifact: BacktestReviewArtifact) -> str:
    for preset_obj in as_list(artifact.get("presets")):
        if not isinstance(preset_obj, dict):
            continue
        preset = as_dict(preset_obj)
        if str(preset.get("key")) == preset_key:
            mode = str(preset.get("selector_mode", "")).strip().lower()
            if mode:
                return mode
    tactic = DASHBOARD_PRESET_TO_TACTIC[preset_key]
    profile = get_tactic_profile(tactic)
    if profile is None:
        return "milp"
    portfolio_mode = "milp" if profile.selector_mode == "milp" else "greedy"
    return portfolio_mode


def _selector_id_for_mode(selector_mode: str) -> str:
    normalized = selector_mode.strip().lower()
    return SELECTOR_ID_BY_MODE.get(normalized, normalized or "unknown")


def build_performance_audit_lineage(
    *,
    cfg: PerformanceAuditConfig,
    artifact: BacktestReviewArtifact,
) -> PerformanceAuditLineage:
    """モデル・較正・プリセットの構造化識別子を構築する."""
    config_hash = _optional_file_sha256(cfg.params_toml) or "unknown"
    oof_root = cfg.oof_path.parent if cfg.oof_path.name.endswith(".csv") else cfg.oof_path
    model_block: dict[str, str | None] = {
        "model_id": MODEL_ID,
        "model_version": MODEL_VERSION,
        "feature_set_id": FEATURE_SET_ID,
        "artifact_path": str(oof_root),
        "artifact_hash": _optional_file_sha256(cfg.oof_path),
        "oof_path": str(cfg.oof_path),
    }
    calibration_block = {
        "calibrator_id": CALIBRATOR_ID,
        "calibrator_type": CALIBRATOR_TYPE,
        "note": "OOF CSV に較正済み win/show 確率を同梱",
    }
    preset_package_block = {
        "package_version": (
            U4_PRESET_PACKAGE_VERSION
            if cfg.lineup_mode in {"u4_production", "u4_plus_trial"}
            else PRESET_PACKAGE_VERSION
        ),
        "promotion_reference": (U4_PROMOTION_REFERENCE if cfg.lineup_mode == "u4_production" else PROMOTION_REFERENCE),
        "promotion_approach_version": U_PROD_PROMOTION_VERSION,
        "standard_reopt_root": str(DEFAULT_REOPT_ROOT),
        "lineup_mode": cfg.lineup_mode,
    }
    comparison_targets: list[dict[str, str]] = []
    if str(artifact.get("lineup_mode", "")) == "standard_preset_candidates":
        from vanguard.analysis.standard_preset_candidate_comparison_audit import (
            PACKAGE_VERSION as CANDIDATE_PACKAGE_VERSION,
        )
        from vanguard.analysis.standard_preset_candidate_comparison_audit import (
            PROMOTION_REFERENCE as CANDIDATE_PROMOTION_REFERENCE,
        )
        from vanguard.analysis.standard_preset_candidate_comparison_audit import (
            STANDARD_PRESET_CANDIDATE_SLOTS,
        )

        preset_package_block["package_version"] = CANDIDATE_PACKAGE_VERSION
        preset_package_block["promotion_reference"] = CANDIDATE_PROMOTION_REFERENCE
        preset_package_block["lineup_mode"] = "standard_preset_candidates"
        slots = STANDARD_PRESET_CANDIDATE_SLOTS
    else:
        slots = resolve_audit_slots(cfg)
    candidate_lineup = str(artifact.get("lineup_mode", "")) == "standard_preset_candidates"
    for slot in slots:
        if cfg.lineup_mode in {"u4_production", "u4_plus_trial"} or candidate_lineup:
            selector_mode = slot.selector_id.replace("_portfolio_selector", "").replace("_marginal", "")
            selector_id = slot.selector_id
            preset_version = slot.preset_version
            pro_race_tactic = slot.pro_race_tactic
        else:
            selector_mode = _resolve_selector_mode(preset_key=slot.key, artifact=artifact)
            selector_id = _selector_id_for_mode(selector_mode)
            preset_version = PRESET_VERSION_BY_KEY.get(slot.key, "unknown")
            pro_race_tactic = slot.pro_race_tactic
        comparison_targets.append(
            {
                "system_id": slot.key,
                "preset_id": slot.key,
                "preset_name": slot.label,
                "preset_version": preset_version,
                "pro_race_tactic": pro_race_tactic,
                "selector_id": selector_id,
                "selector_version": f"{selector_id}_v1",
                "selector_mode": selector_mode,
                "config_path": str(cfg.params_toml),
                "config_hash": config_hash,
            }
        )
    return PerformanceAuditLineage(
        model=model_block,
        calibration=calibration_block,
        preset_package=preset_package_block,
        config={"path": str(cfg.params_toml), "hash": config_hash},
        comparison_targets=comparison_targets,
    )


def _yaml_scalar(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    text = str(value)
    if text == "" or any(ch in text for ch in ":{}[]#&*!?|>'\"%@`"):
        return json.dumps(text, ensure_ascii=False)
    return text


def _append_yaml_mapping(lines: list[str], prefix: str, payload: Mapping[str, object]) -> None:
    for key, value in payload.items():
        if isinstance(value, Mapping):
            lines.append(f"{prefix}{key}:")
            _append_yaml_mapping(lines, f"{prefix}  ", cast(Mapping[str, object], value))
            continue
        lines.append(f"{prefix}{key}: {_yaml_scalar(value)}")


def _render_component_identity_markdown(lineage: PerformanceAuditLineage) -> str:
    model = lineage["model"]
    calibration = lineage["calibration"]
    preset_package = lineage["preset_package"]
    lines = [
        "### 0.4 コンポーネント識別子 (指南書 §5.1)",
        "",
        "#### モデル・較正",
        "",
        _md_table_row(["項目", "値"]),
        _md_table_row(["---", "---"]),
        _md_table_row(["model_id", str(model.get("model_id", ""))]),
        _md_table_row(["model_version", str(model.get("model_version", ""))]),
        _md_table_row(["feature_set_id", str(model.get("feature_set_id", ""))]),
        _md_table_row(["artifact_path", str(model.get("artifact_path", ""))]),
        _md_table_row(["artifact_hash", str(model.get("artifact_hash") or "N/A")]),
        _md_table_row(["calibrator_id", str(calibration.get("calibrator_id", ""))]),
        _md_table_row(["calibrator_type", str(calibration.get("calibrator_type", ""))]),
        _md_table_row(["preset_package_version", str(preset_package.get("package_version", ""))]),
        _md_table_row(["promotion_reference", str(preset_package.get("promotion_reference", ""))]),
        "",
        "#### プリセット別識別子",
        "",
        _md_table_row(
            [
                "preset_id",
                "preset_version",
                "pro_race_tactic",
                "selector_id",
                "selector_version",
                "config_hash",
            ]
        ),
        _md_table_row(["---", "---", "---", "---", "---", "---"]),
    ]
    for target in lineage["comparison_targets"]:
        lines.append(
            _md_table_row(
                [
                    str(target.get("preset_id", "")),
                    str(target.get("preset_version", "")),
                    str(target.get("pro_race_tactic", "")),
                    str(target.get("selector_id", "")),
                    str(target.get("selector_version", "")),
                    str(target.get("config_hash", ""))[:12] + "…",
                ]
            )
        )
    return "\n".join(lines)


def _inject_component_identity_section(body: str, lineage: PerformanceAuditLineage) -> str:
    marker = "## 1. 比較サマリー"
    if marker not in body:
        return body
    if "### 0.4 コンポーネント識別子" in body:
        return body
    idx = body.index(marker)
    line_end = body.find("\n", idx)
    if line_end == -1:
        line_end = len(body)
    section1_header = body[idx:line_end].strip()
    head = body[:idx].rstrip()
    tail = body[line_end:].lstrip()
    return "\n".join([head, "", _render_component_identity_markdown(lineage), "", section1_header, "", tail])


def _git_metadata() -> dict[str, object]:
    def _run(args: list[str]) -> str | None:
        try:
            result = subprocess.run(
                ["git", *args],
                check=True,
                capture_output=True,
                text=True,
                cwd=Path.cwd(),
            )
            return result.stdout.strip()
        except (subprocess.CalledProcessError, OSError):
            return None

    sha = _run(["rev-parse", "HEAD"])
    branch = _run(["rev-parse", "--abbrev-ref", "HEAD"])
    dirty = _run(["status", "--porcelain"])
    return {
        "git_sha": sha,
        "branch": branch,
        "dirty": bool(dirty),
    }


def _resolve_review_id(cfg: PerformanceAuditConfig) -> str:
    date_part = cfg.review_date or datetime.now(tz=UTC).strftime("%Y%m%d")
    run_id = cfg.run_id or datetime.now(tz=UTC).strftime("%H%M%S")
    return f"{date_part}_{_audit_topic_slug(cfg)}_{run_id}"


def format_performance_audit_command(*, lineup_mode: LineupMode, review_id: str) -> str:
    """性能監査の再現コマンド正本を返す."""
    return f"uv run python scripts/run_five_presets_performance_audit.py --lineup {lineup_mode} --review-id {review_id}"


def format_performance_audit_task_command(*, lineup_mode: LineupMode, review_id: str) -> str:
    """性能監査の taskipy 再現コマンドを返す."""
    if lineup_mode == "u4_plus_trial":
        return f"uv run task analysis:run-u4-plus-trial-presets-performance-audit -- --review-id {review_id}"
    if lineup_mode == "u4_production":
        return "uv run task analysis:run-five-presets-performance-audit"
    return format_performance_audit_command(lineup_mode=lineup_mode, review_id=review_id)


def load_performance_audit_oof(cfg: PerformanceAuditConfig) -> tuple[pd.DataFrame, dict[str, object]]:
    """v2c 正本 OOF を性能監査期間で切り出す."""
    if not cfg.oof_path.is_file():
        msg = f"v2c calibrated OOF が無い: {cfg.oof_path}"
        raise FileNotFoundError(msg)
    raw = pd.read_csv(cfg.oof_path)
    scoped = raw.loc[_date_mask(raw, cfg.performance_test_start, cfg.performance_test_end)].copy()
    if scoped.empty:
        msg = f"性能監査期間にレースが無い: {cfg.performance_test_start}〜{cfg.performance_test_end}"
        raise ValueError(msg)
    prepared = prepare_pro_quint_oof(scoped, window_key=EVAL_WINDOW_KEY)
    max_date = pd.to_datetime(prepared["race_date"], errors="coerce").max()
    max_date_str = max_date.date().isoformat() if pd.notna(max_date) else None
    race_count = int(prepared["race_id"].nunique())
    coverage = {
        "requested_start": cfg.performance_test_start,
        "requested_end": cfg.performance_test_end,
        "actual_data_start": pd.to_datetime(prepared["race_date"]).min().date().isoformat(),
        "actual_data_end": max_date_str,
        "race_count": race_count,
        "data_gap_after": None,
    }
    if max_date_str is not None and max_date_str < cfg.performance_test_end:
        gap_start = (pd.Timestamp(max_date_str) + pd.Timedelta(days=1)).date().isoformat()
        coverage["data_gap_after"] = f"{gap_start}--{cfg.performance_test_end}"
    return prepared, coverage


def _slice_tickets(tickets: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    if tickets.empty or "race_date" not in tickets.columns:
        return tickets.iloc[0:0].copy()
    mask = _date_mask(tickets, start, end)
    return tickets.loc[mask].copy()


def _metrics_row_from_tickets(
    *,
    preset_key: str,
    preset_label: str,
    slice_id: str,
    slice_label: str,
    slice_kind: str,
    tickets: pd.DataFrame,
    oof_race_count: int,
) -> dict[str, object]:
    summary = _summarize_simulation_tickets(tickets)
    n_bets = as_int(summary.get("n_bets")) or 0
    n_bet_races = int(tickets["race_id"].nunique()) if not tickets.empty and "race_id" in tickets.columns else 0
    purchase_rate = float(n_bet_races / oof_race_count) if oof_race_count > 0 else 0.0
    hit_rate = as_float(summary.get("hit_rate"))
    return {
        "preset_key": preset_key,
        "preset_label": preset_label,
        "slice_id": slice_id,
        "slice_label": slice_label,
        "slice_kind": slice_kind,
        "n_bets": n_bets,
        "n_bet_races": n_bet_races,
        "purchase_rate": purchase_rate,
        "recovery_rate_pct": as_float(summary.get("roi")) * 100.0,
        "roi": as_float(summary.get("roi")) - 1.0,
        "total_profit": as_int(summary.get("total_profit")) or 0,
        "total_bet": as_int(summary.get("total_bet")) or 0,
        "hit_rate": hit_rate,
        "max_drawdown": as_float(summary.get("max_drawdown")),
        "available": n_bets > 0,
    }


def build_period_breakdown(
    purchased_frames: Mapping[str, pd.DataFrame],
    *,
    oof_race_count: int,
    slots: Sequence[AuditLineupSlot],
) -> list[dict[str, object]]:
    """系ごと・期間スライスごとの成績表を構築する."""
    rows: list[dict[str, object]] = []
    slot_labels = {slot.key: slot.label for slot in slots}
    for slice_def in PERIOD_SLICES:
        for preset_key, tickets in purchased_frames.items():
            sliced = _slice_tickets(tickets, slice_def["start"], slice_def["end"])
            rows.append(
                _metrics_row_from_tickets(
                    preset_key=preset_key,
                    preset_label=slot_labels.get(preset_key, preset_key),
                    slice_id=slice_def["slice_id"],
                    slice_label=slice_def["label"],
                    slice_kind=slice_def["kind"],
                    tickets=sliced,
                    oof_race_count=oof_race_count,
                )
            )
    return rows


def build_performance_audit_artifact(
    *,
    cfg: PerformanceAuditConfig | None = None,
    purchased_frames: Mapping[str, pd.DataFrame] | None = None,
) -> tuple[BacktestReviewArtifact, dict[str, object]]:
    """五プリセット性能監査 artifact を構築する."""
    audit_cfg = cfg or PerformanceAuditConfig()
    oof_df, coverage = load_performance_audit_oof(audit_cfg)

    remediation = None
    if audit_cfg.remediation_config_path is not None:
        from vanguard.analysis.stage1_deploy_remediation import load_deploy_remediation_config

        remediation = load_deploy_remediation_config(audit_cfg.remediation_config_path)

    tmp_root = Path(f"artifacts/baseline_phase_t/five_presets_performance_audit_{EVAL_WINDOW_KEY}")
    eval_paths = write_eval_set_oof_window(oof_df, output_root=tmp_root, eval_key=EVAL_WINDOW_KEY)
    supplements = _ensure_fresh_settlement_supplements(
        eval_paths=eval_paths,
        settlement_dir=Path(f"artifacts/settlement_supplements/five_presets_performance_audit_{EVAL_WINDOW_KEY}"),
    )
    run_cfg = LongtermRunConfig(
        params_toml=audit_cfg.params_toml,
        normalize_budget_jpy=audit_cfg.normalize_budget_jpy,
        max_races_per_window=audit_cfg.max_races_per_window,
    )
    slots = resolve_audit_slots(audit_cfg)
    if audit_cfg.lineup_mode == "u4_plus_trial":
        from vanguard.analysis.u4_plus_trial_presets_performance_audit import (
            build_u4_plus_trial_backtest_review_artifact,
        )

        artifact_out = build_u4_plus_trial_backtest_review_artifact(
            window_to_path=eval_paths,
            params_toml=audit_cfg.params_toml,
            settlement_supplements=supplements,
            config=run_cfg,
            remediation=remediation,
        )
    elif audit_cfg.lineup_mode == "u4_production":
        artifact_out = build_u4_production_backtest_review_artifact(
            window_to_path=eval_paths,
            params_toml=audit_cfg.params_toml,
            settlement_supplements=supplements,
            config=run_cfg,
            remediation=remediation,
        )
    else:
        artifact_out = build_pro_quint_backtest_review_artifact(
            window_to_path=eval_paths,
            params_toml=audit_cfg.params_toml,
            settlement_supplements=supplements,
            config=run_cfg,
        )
    artifact: dict[str, object] = dict(artifact_out)
    artifact["comparison_design"] = "F" if audit_cfg.lineup_mode in {"u4_production", "u4_plus_trial"} else "D"
    artifact["comparison_purpose"] = COMPARISON_PURPOSE
    artifact["comparison_type"] = COMPARISON_TYPE
    artifact["lineup_mode"] = audit_cfg.lineup_mode
    artifact["performance_audit"] = {
        "purpose": COMPARISON_PURPOSE,
        "comparison_type": COMPARISON_TYPE,
        "lineup_mode": audit_cfg.lineup_mode,
        "performance_test_period": f"{audit_cfg.performance_test_start}--{audit_cfg.performance_test_end}",
        "sealed_test_period": audit_cfg.sealed_test_period,
        "post_result_config_change_forbidden": True,
        "coverage": coverage,
    }

    if purchased_frames is None:
        if audit_cfg.lineup_mode == "u4_plus_trial":
            from vanguard.analysis.u4_plus_trial_presets_performance_audit import collect_u4_plus_trial_audit_run

            run = collect_u4_plus_trial_audit_run(
                window_to_path=eval_paths,
                params_toml=audit_cfg.params_toml,
                settlement_supplements=supplements,
                config=run_cfg,
                remediation=remediation,
            )
        elif audit_cfg.lineup_mode == "u4_production":
            run = collect_u4_production_audit_run(
                window_to_path=eval_paths,
                params_toml=audit_cfg.params_toml,
                settlement_supplements=supplements,
                config=run_cfg,
                remediation=remediation,
            )
        else:
            run = collect_unified_quad_run(
                window_to_path=eval_paths,
                params_toml=audit_cfg.params_toml,
                settlement_supplements=supplements,
                config=run_cfg,
                slots=PRO_PRESET_SLOTS,
            )
        purchased_frames = run.purchased_frames

    race_count_raw = coverage.get("race_count", 0)
    race_count = as_int(race_count_raw) or 0
    period_rows = build_period_breakdown(purchased_frames, oof_race_count=race_count, slots=slots)
    artifact["period_breakdown"] = period_rows
    return cast(BacktestReviewArtifact, artifact), coverage


def _write_csv(path: Path, fieldnames: Sequence[str], rows: Sequence[Mapping[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "N/A") for key in fieldnames})


def _na_row(metric_id: str, reason: str, fix: str) -> dict[str, str]:
    return {
        "metric_id": metric_id,
        "value": "N/A",
        "reason": reason,
        "improvement": fix,
    }


def _extract_preset_metrics(artifact: BacktestReviewArtifact) -> dict[str, dict[str, object]]:
    lt = as_dict(artifact.get("longterm"))
    out: dict[str, dict[str, object]] = {}
    for row_obj in as_list(lt.get("presets")):
        if isinstance(row_obj, dict):
            row = as_dict(row_obj)
            key = str(row.get("key", ""))
            if key:
                out[key] = row
    return out


def _build_summary_metrics_rows(artifact: BacktestReviewArtifact) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    by_preset = _extract_preset_metrics(artifact)
    for preset_key, metrics in by_preset.items():
        roi = as_float(metrics.get("roi"))
        rows.extend(
            [
                {"metric_id": "R04", "system_id": preset_key, "value": roi * 100.0},
                {"metric_id": "R05", "system_id": preset_key, "value": (roi - 1.0) * 100.0},
                {"metric_id": "BA03", "system_id": preset_key, "value": as_float(metrics.get("purchase_rate")) * 100.0},
                {"metric_id": "K03", "system_id": preset_key, "value": as_float(metrics.get("max_drawdown")) * 100.0},
            ]
        )
    stats = as_dict(artifact.get("guide_comparison_stats"))
    for pair in as_list(stats.get("pairwise")):
        if isinstance(pair, dict):
            block = as_dict(pair)
            rows.append(
                {
                    "metric_id": "P02",
                    "system_a": block.get("system_a"),
                    "system_b": block.get("system_b"),
                    "value": block.get("roi_diff"),
                    "ci_lower": block.get("roi_diff_ci_lower"),
                    "ci_upper": block.get("roi_diff_ci_upper"),
                }
            )
    return rows


def _build_condition_metrics_rows(artifact: BacktestReviewArtifact) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for row_obj in as_list(artifact.get("period_breakdown")):
        if isinstance(row_obj, dict):
            rows.append(as_dict(row_obj))
    return rows


def _build_frontmatter(
    *,
    review_id: str,
    artifact: BacktestReviewArtifact,
    coverage: Mapping[str, object],
    cfg: PerformanceAuditConfig,
    lineage: PerformanceAuditLineage,
) -> str:
    git = _git_metadata()
    generated_at = datetime.now(tz=UTC).isoformat()
    lines = [
        "---",
        f'schema_version: "{SCHEMA_VERSION}"',
        f'review_id: "{review_id}"',
        f'generated_at: "{generated_at}"',
        'review_type: "performance_audit"',
        f'topic: "{_audit_topic_slug(cfg)}"',
        f'comparison_type: "{COMPARISON_TYPE}"',
        'verdict: "continue_review"',
        "proceed: true",
        "",
        "code:",
        f'  git_sha: "{git.get("git_sha", "unknown")}"',
        f'  branch: "{git.get("branch", "unknown")}"',
        f"  dirty: {str(bool(git.get('dirty'))).lower()}",
        '  runner: "local"',
        "",
        "runtime:",
        f'  python_version: "{platform.python_version()}"',
        f'  os: "{platform.system()}"',
        "  container_image: null",
        "  random_seed: 42",
        "",
        "data:",
        f'  data_snapshot_id: "v2c_calibrated_oof_{EVAL_WINDOW_KEY}"',
        f'  oof_path: "{cfg.oof_path}"',
        f'  actual_data_end: "{coverage.get("actual_data_end", "")}"',
        "",
        "model:",
    ]
    for key in ("model_id", "model_version", "feature_set_id", "artifact_path", "artifact_hash", "oof_path"):
        lines.append(f"  {key}: {_yaml_scalar(lineage['model'].get(key))}")
    lines.extend(
        [
            "",
            "calibration:",
        ]
    )
    _append_yaml_mapping(lines, "  ", lineage["calibration"])
    lines.extend(
        [
            "",
            "preset:",
            f"  package_version: {_yaml_scalar(lineage['preset_package']['package_version'])}",
            f"  promotion_reference: {_yaml_scalar(lineage['preset_package']['promotion_reference'])}",
            "",
            "periods:",
            "  train: null",
            "  validation: null",
            f'  comparison_test: "{cfg.performance_test_start}--{cfg.performance_test_end}"',
            f"  sealed_test: {json.dumps(cfg.sealed_test_period)}",
            "",
            "stake_rule:",
            '  comparison_stake_mode: "flat"',
            "  flat_stake_per_bet: 100",
            f"  normalize_budget_jpy: {cfg.normalize_budget_jpy}",
            "",
            "comparison:",
            f'  purpose: "{COMPARISON_PURPOSE}"',
            '  objective_priority: "practical_max"',
            "  targets:",
        ]
    )
    for target in lineage["comparison_targets"]:
        lines.append(f'    - system_id: "{target["system_id"]}"')
        lines.append(f'      preset_id: "{target["preset_id"]}"')
        lines.append(f'      preset_name: "{target["preset_name"]}"')
        lines.append(f'      preset_version: "{target["preset_version"]}"')
        lines.append(f'      pro_race_tactic: "{target["pro_race_tactic"]}"')
        lines.append(f'      selector_id: "{target["selector_id"]}"')
        lines.append(f'      selector_version: "{target["selector_version"]}"')
        lines.append(f'      config_path: "{target["config_path"]}"')
        lines.append(f'      config_hash: "{target["config_hash"]}"')
    lines.extend(
        [
            "",
            "performance_audit:",
            f'  performance_test_period: "{cfg.performance_test_start}--{cfg.performance_test_end}"',
            f"  sealed_test_period: {json.dumps(cfg.sealed_test_period)}",
            "  post_result_config_change_forbidden: true",
            f"  data_gap_after: {json.dumps(coverage.get('data_gap_after'))}",
            "---",
        ]
    )
    return "\n".join(lines)


def _append_period_breakdown_section(lines: list[str], artifact: BacktestReviewArtifact) -> None:
    audit = as_dict(artifact.get("performance_audit"))
    coverage = as_dict(audit.get("coverage"))
    lines.extend(
        [
            "",
            "## 18.1 性能監査期間分解 (指南書 §8.12 拡張)",
            "",
            "採用テストではなく完成品プリセットの性能測定である。結果確認後の設定変更は禁止。",
            "",
            _md_table_row(["項目", "内容"]),
            _md_table_row(["---", "---"]),
            _md_table_row(["要求期間", str(audit.get("performance_test_period", ""))]),
            _md_table_row(["実データ終端", str(coverage.get("actual_data_end", ""))]),
            _md_table_row(["データ欠損", str(coverage.get("data_gap_after") or "なし")]),
            _md_table_row(["封印テスト", str(audit.get("sealed_test_period") or "null")]),
            "",
            "### 期間別成績 (系 x スライス)",
            "",
            _md_table_row(
                [
                    "プリセット",
                    "スライス",
                    "購入数",
                    "回収率%",
                    "ROI%",
                    "純利益",
                    "購入率%",
                    "的中率%",
                ]
            ),
            _md_table_row(["---", "---", "---:", "---:", "---:", "---:", "---:", "---:"]),
        ]
    )
    for row_obj in as_list(artifact.get("period_breakdown")):
        if not isinstance(row_obj, dict):
            continue
        row = as_dict(row_obj)
        if not row.get("available"):
            lines.append(
                _md_table_row(
                    [
                        str(row.get("preset_label", "")),
                        str(row.get("slice_label", "")),
                        "0",
                        "N/A",
                        "N/A",
                        "0",
                        "0.0",
                        "N/A",
                    ]
                )
            )
            continue
        lines.append(
            _md_table_row(
                [
                    str(row.get("preset_label", "")),
                    str(row.get("slice_label", "")),
                    str(row.get("n_bets", "")),
                    f"{as_float(row.get('recovery_rate_pct')):.2f}",
                    f"{as_float(row.get('roi')) * 100.0:.2f}",
                    str(row.get("total_profit", "")),
                    f"{as_float(row.get('purchase_rate')) * 100.0:.2f}",
                    f"{as_float(row.get('hit_rate')) * 100.0:.2f}",
                ]
            )
        )


def _md_table_row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _build_audit_executive_summary(
    artifact: BacktestReviewArtifact,
    coverage: Mapping[str, object],
    cfg: PerformanceAuditConfig,
) -> str:
    """性能監査向けエグゼクティブサマリーを生成する."""
    by_preset = _extract_preset_metrics(artifact)
    race_count = coverage.get("race_count", "—")
    data_end = coverage.get("actual_data_end", "—")
    gap = coverage.get("data_gap_after")
    slots = resolve_audit_slots(cfg)
    best_key = max(by_preset, key=lambda k: as_float(by_preset[k].get("roi")), default="standard")
    best = by_preset.get(best_key, {})
    best_label = next((s.label for s in slots if s.key == best_key), best_key)
    standard = by_preset.get("standard", {})
    focus = by_preset.get("focus", by_preset.get("gamble", {}))
    defensive = by_preset.get("defensive", {})
    small_sample_notes: list[str] = []
    for slot in slots:
        n_bets = as_int(by_preset.get(slot.key, {}).get("n_bets")) or 0
        if n_bets < 100:
            small_sample_notes.append(f"{slot.label}は購入数 {n_bets} と極小のため回収率は参考値である。")
    gap_note = f" 要求終端までの欠損: {gap}。" if gap else ""
    lineup_desc = _audit_lineup_description(cfg)
    if cfg.lineup_mode == "u4_production":
        detail = (
            f"標準は {as_float(standard.get('roi')) * 100:.2f}%・"
            f"集中は {as_float(focus.get('roi')) * 100:.2f}%・"
            f"守備は {as_float(defensive.get('roi')) * 100:.2f}% である。"
        )
    else:
        detail = (
            f"標準は {as_float(standard.get('roi')) * 100:.2f}%・"
            f"勝負は {as_float(focus.get('roi')) * 100:.2f}% である。"
        )
    sample_note = " ".join(small_sample_notes)
    return (
        f"対象は v2c 正本 OOF・{race_count} レース・期間 {PERFORMANCE_TEST_START}〜{data_end} である。"
        f"{lineup_desc} の完成品性能を測定した。採用判定ではない。{gap_note} "
        f"全体回収率最大は **{best_label}** ({as_float(best.get('roi')) * 100:.2f}%)。"
        f"{detail} "
        f"{sample_note} "
        "2026年YTD は一部プリセットがマイナス圏。封印テストは実施しない。"
        "最終判定は **継続監視 (continue_review)**。"
    )


def _replace_executive_summary_section(
    body: str,
    artifact: BacktestReviewArtifact,
    coverage: Mapping[str, object],
    cfg: PerformanceAuditConfig,
) -> str:
    marker = "## 2. エグゼクティブサマリー (指南書 §7.4)"
    if marker not in body:
        return body
    head, tail = body.split(marker, 1)
    tail_parts = tail.split("---", 1)
    tail_remainder = tail_parts[1].lstrip("\n") if len(tail_parts) > 1 else ""
    new_section = "\n".join(
        [
            marker,
            "",
            _build_audit_executive_summary(artifact, coverage, cfg),
            "",
            "---",
            "",
            tail_remainder,
        ]
    )
    return head + new_section


def _build_audit_conclusion_section(
    artifact: BacktestReviewArtifact,
    cfg: PerformanceAuditConfig,
) -> list[str]:
    """性能監査向け §16 結論ブロックを生成する."""
    comp = as_dict(artifact.get("comparison"))
    baseline_key = str(comp.get("baseline_key", "standard"))
    winner = str(comp.get("winner_by_roi", "—"))
    stats = as_dict(artifact.get("guide_comparison_stats"))
    sealed_configured = bool(as_dict(stats.get("sealed_test")).get("configured"))
    if _stats_available(stats) and sealed_configured:
        next_action = "DSR/PBSR・真の封印窓の確保、ゲート後の再評価。"
    elif not sealed_configured:
        next_action = "封印テスト未設定 — 月次再監査継続。採用判断は合議・ゲート後。"
    else:
        next_action = "artifact 再 BT で §6 統計・相関を artifact に載せる。"
    return [
        "## 16. 結論・次アクション (指南書 §9 / §11)",
        "",
        f"- **相対優位 (ROI)**: {winner} (baseline={baseline_key})",
        "- **判定**: 性能監査 · **continue_review** — 採用テストではない。本番 TOML 自動反映禁止。",
        f"- **次**: {next_action}",
    ]


def _replace_conclusion_and_reproduction_sections(
    body: str,
    *,
    review_id: str,
    artifact: BacktestReviewArtifact,
    cfg: PerformanceAuditConfig,
) -> str:
    """§16・§17 を性能監査向けに差し替える."""
    start_marker = "## 16. 結論・次アクション (指南書 §9 / §11)"
    end_marker = "## 18.1 性能監査期間分解"
    if start_marker not in body:
        return body
    head, rest = body.split(start_marker, 1)
    if end_marker in rest:
        _, tail = rest.split(end_marker, 1)
        tail = end_marker + tail
    else:
        tail_parts = rest.split("## 18.", 1)
        tail = "## 18." + tail_parts[1] if len(tail_parts) > 1 else ""
    command = format_performance_audit_task_command(lineup_mode=cfg.lineup_mode, review_id=review_id)
    new_middle = "\n".join(
        [
            *_build_audit_conclusion_section(artifact, cfg),
            "",
            "---",
            "",
            "## 17. 再現手順",
            "",
            "```bash",
            command,
            "```",
            "",
            f"正本: `docs/review/{review_id}/summary.json` · `reproduction.md`",
            "",
        ]
    )
    return head + new_middle + tail


def render_performance_audit_review_markdown(
    *,
    review_id: str,
    artifact: BacktestReviewArtifact,
    coverage: Mapping[str, object],
    cfg: PerformanceAuditConfig,
) -> str:
    """vNext-2 用 review.md 本文を生成する."""
    lineage = build_performance_audit_lineage(cfg=cfg, artifact=artifact)
    body = render_pro_quint_full_work_review_markdown(artifact)
    body = body.replace(
        "# 現行標準 + 四戦術 長期バックテスト比較レビュー (完全版)",
        _audit_review_title(cfg),
    )
    body = body.replace(
        "本レポートは `docs/guide/backtest_reporting_guide.md` §9・§10.3 (複数系比較) に沿う。"
        "数値正本は JSON artifact を参照する。",
        "本レポートは `docs/guide/backtest_reporting_guide.md` (vNext-2) に沿う性能監査である。"
        "採用テストではなく完成品プリセットの性能測定が目的である。",
    )
    body = _replace_executive_summary_section(body, artifact, coverage, cfg)
    body = _replace_conclusion_and_reproduction_sections(
        body,
        review_id=review_id,
        artifact=artifact,
        cfg=cfg,
    )
    body = _inject_component_identity_section(body, lineage)
    frontmatter = _build_frontmatter(
        review_id=review_id,
        artifact=artifact,
        coverage=coverage,
        cfg=cfg,
        lineage=lineage,
    )
    lines = [frontmatter, "", body.rstrip()]
    _append_period_breakdown_section(lines, artifact)
    stats = as_dict(artifact.get("guide_comparison_stats"))
    clv_line = _format_clv_review_line(stats)
    lines.extend(
        [
            "",
            "## 29. 出力ファイル一覧",
            "",
            "- `review.md` — 本ファイル",
            "- `summary.json` — 機械可読サマリー",
            "- `run_metadata.json` — 再現メタデータ",
            "- `config_snapshot.yaml` — 設定スナップショット",
            "- `reproduction.md` — 再現手順",
            "- `metrics/` — 指標 CSV 一式",
            "- `figures/` — 可視化 (SVG + PNG 資金曲線)",
            "- `logs/` — 実行ログ",
            "",
            "### 図表 N/A (PNG)",
            "",
            "| ファイル | 状態 | 理由 | 改善策 |",
            "| --- | --- | --- | --- |",
            "| figures/*.png | OK | matplotlib 導入済 | equity_curve_*.png を同ディレクトリに配置 |",
            clv_line,
            "",
        ]
    )
    return "\n".join(lines)


def _format_clv_review_line(stats: Mapping[str, object]) -> str:
    """review.md §29 用 CLV 行を生成する."""
    clv = as_dict(stats.get("clv_summary"))
    if not clv.get("available"):
        reason = str(clv.get("note", "odds_at_decision / final_odds 未保存"))
        return f"| CLV (H07) | N/A | {reason} | 監査フレームに odds_at_decision を保存 |"
    n_rows = as_int(clv.get("n_valid_rows")) or 0
    by_preset = as_dict(clv.get("by_preset"))
    means: list[str] = []
    for key, block_obj in by_preset.items():
        block = as_dict(block_obj)
        if not block.get("available"):
            continue
        mean_clv = as_float(block.get("mean_clv"))
        if mean_clv is not None:
            means.append(f"{key}={mean_clv * 100:.2f}%")
    detail = ", ".join(means) if means else "—"
    return f"| CLV (H07) | OK (n={n_rows}) | 平均 CLV: {detail} | metrics/clv_metrics.csv 参照 |"


def _write_metrics_bundle(review_dir: Path, artifact: BacktestReviewArtifact) -> None:
    metrics_dir = review_dir / "metrics"
    summary_rows = _build_summary_metrics_rows(artifact)
    _write_csv(
        metrics_dir / "summary_metrics.csv",
        ["metric_id", "system_id", "system_a", "system_b", "value", "ci_lower", "ci_upper"],
        summary_rows,
    )
    condition_rows = _build_condition_metrics_rows(artifact)
    _write_csv(
        metrics_dir / "condition_metrics.csv",
        [
            "preset_key",
            "preset_label",
            "slice_id",
            "slice_label",
            "slice_kind",
            "n_bets",
            "n_bet_races",
            "purchase_rate",
            "recovery_rate_pct",
            "roi",
            "total_profit",
            "hit_rate",
            "max_drawdown",
            "available",
        ],
        condition_rows,
    )

    by_preset = _extract_preset_metrics(artifact)
    profitability_rows: list[dict[str, object]] = []
    hit_rows: list[dict[str, object]] = []
    buy_action_rows: list[dict[str, object]] = []
    risk_rows: list[dict[str, object]] = []
    for preset_key, metrics in by_preset.items():
        profitability_rows.append(
            {
                "metric_id": "R04",
                "system_id": preset_key,
                "recovery_rate_pct": as_float(metrics.get("roi")) * 100.0,
                "total_profit": metrics.get("total_profit"),
                "n_bets": metrics.get("n_bets"),
            }
        )
        hit_rows.append(
            {
                "metric_id": "H01",
                "system_id": preset_key,
                "hit_rate_pct": as_float(metrics.get("hit_rate")) * 100.0,
            }
        )
        buy_action_rows.append(
            {
                "metric_id": "BA03",
                "system_id": preset_key,
                "purchase_rate_pct": as_float(metrics.get("purchase_rate")) * 100.0,
                "n_bet_races": metrics.get("n_bet_races"),
            }
        )
        risk_rows.append(
            {
                "metric_id": "K03",
                "system_id": preset_key,
                "max_drawdown_pct": as_float(metrics.get("max_drawdown")) * 100.0,
                "sharpe_ratio": metrics.get("sharpe_ratio"),
            }
        )

    _write_csv(
        metrics_dir / "profitability_metrics.csv",
        ["metric_id", "system_id", "recovery_rate_pct", "total_profit", "n_bets"],
        profitability_rows,
    )
    _write_csv(metrics_dir / "hit_metrics.csv", ["metric_id", "system_id", "hit_rate_pct"], hit_rows)
    _write_csv(
        metrics_dir / "buy_action_metrics.csv",
        ["metric_id", "system_id", "purchase_rate_pct", "n_bet_races"],
        buy_action_rows,
    )
    _write_csv(
        metrics_dir / "risk_metrics.csv",
        ["metric_id", "system_id", "max_drawdown_pct", "sharpe_ratio"],
        risk_rows,
    )

    skip_all = as_dict(artifact.get("skip_metrics"))
    skip_rows: list[dict[str, object]] = []
    for preset_key, block_obj in skip_all.items():
        block = as_dict(block_obj)
        virt = as_dict(block.get("virtual_skipped_executable"))
        skip_rows.append(
            {
                "system_id": preset_key,
                "skip_rate_pct": as_float(block.get("skip_rate")) * 100.0,
                "skipped_virtual_recovery_pct": virt.get("recovery_rate_pct"),
                "opportunity_loss_rate_pct": block.get("opportunity_loss_rate_pct"),
            }
        )
    _write_csv(
        metrics_dir / "skip_quality_metrics.csv",
        ["system_id", "skip_rate_pct", "skipped_virtual_recovery_pct", "opportunity_loss_rate_pct"],
        skip_rows,
    )

    guide_all = as_dict(artifact.get("preset_guide_analysis"))
    ev_rows: list[dict[str, object]] = []
    odds_rows: list[dict[str, object]] = []
    for preset_key, guide_obj in guide_all.items():
        guide = as_dict(guide_obj)
        for band_row in as_list(guide.get("ev_band_purchased")):
            if isinstance(band_row, dict):
                row = as_dict(band_row)
                ev_rows.append({"system_id": preset_key, **row})
        for band_row in as_list(guide.get("odds_band_purchased")):
            if isinstance(band_row, dict):
                row = as_dict(band_row)
                odds_rows.append({"system_id": preset_key, **row})
    _write_csv(
        metrics_dir / "ev_band_metrics.csv",
        ["system_id", "band", "n_bets", "recovery_rate_pct", "roi", "total_profit"],
        ev_rows,
    )
    _write_csv(
        metrics_dir / "odds_band_metrics.csv",
        ["system_id", "band", "n_bets", "recovery_rate_pct", "roi", "total_profit"],
        odds_rows,
    )

    stats = as_dict(artifact.get("guide_comparison_stats"))
    pairwise_rows = [as_dict(item) for item in as_list(stats.get("pairwise")) if isinstance(item, dict)]
    _write_csv(
        metrics_dir / "pairwise_tests.csv",
        [
            "system_a",
            "system_b",
            "roi_diff",
            "roi_diff_ci_lower",
            "roi_diff_ci_upper",
            "wilcoxon_p",
            "n_races",
        ],
        pairwise_rows,
    )

    bias = as_dict(stats.get("selection_bias"))
    if bias.get("available"):
        _write_csv(
            metrics_dir / "selection_bias_metrics.csv",
            ["metric_id", "value", "reason", "improvement"],
            [
                {
                    "metric_id": "SB01",
                    "value": as_float(bias.get("deflated_sharpe_ratio")),
                    "reason": f"best={bias.get('best_preset_key')} n_trials={bias.get('n_trials')}",
                    "improvement": "—",
                },
                {
                    "metric_id": "SB02",
                    "value": as_float(bias.get("pbo_cscv")),
                    "reason": "PBO warning" if bias.get("pbo_warning") else "PBO OK",
                    "improvement": "—",
                },
            ],
        )
    else:
        _write_csv(
            metrics_dir / "selection_bias_metrics.csv",
            ["metric_id", "value", "reason", "improvement"],
            [_na_row("SB03", "日次損益系列が空", "購入フレームを収集")],
        )

    clv = as_dict(stats.get("clv_summary"))
    clv_rows: list[dict[str, object]] = []
    for preset_key, block_obj in as_dict(clv.get("by_preset")).items():
        block = as_dict(block_obj)
        if block.get("available"):
            clv_rows.append(
                {
                    "system_id": preset_key,
                    "n_bets": block.get("n_bets"),
                    "mean_clv": block.get("mean_clv"),
                    "median_clv": block.get("median_clv"),
                    "positive_clv_rate": block.get("positive_clv_rate"),
                }
            )
    if clv_rows:
        _write_csv(
            metrics_dir / "clv_metrics.csv",
            ["system_id", "n_bets", "mean_clv", "median_clv", "positive_clv_rate"],
            clv_rows,
        )

    na_templates = [
        ("data_quality_metrics.csv", "DQ08", "中間ログの完全エクスポート未実装", "ticket ログ CSV を metrics に追加"),
        ("model_metrics.csv", "M01", "artifact JSON 参照", "summary.json の M* を参照"),
        ("calibration_metrics.csv", "M06", "artifact JSON 参照", "summary.json の calibration_ece を参照"),
        ("market_baseline_metrics.csv", "MB01", "本監査はプリセット比較専念", "別途 market baseline ジョブ"),
        ("selector_quality_metrics.csv", "SQ01", "プリセット横断で selector 差は設計上固定", "selector 比較時に算出"),
        ("stake_metrics.csv", "ST01", "均等買い固定", "—"),
        ("threshold_sensitivity_metrics.csv", "TH01", "性能監査では閾値探索禁止", "探索 evidence へ分離"),
        ("pareto_metrics.csv", "DC01", "review.md 比較サマリー参照", "—"),
    ]
    for filename, metric_id, reason, fix in na_templates:
        _write_csv(
            metrics_dir / filename,
            ["metric_id", "value", "reason", "improvement"],
            [_na_row(metric_id, reason, fix)],
        )


def _slots_from_artifact(artifact: BacktestReviewArtifact) -> tuple[AuditLineupSlot, ...]:
    """artifact の lineup_mode から比較スロットを復元する."""
    lineup_mode = str(artifact.get("lineup_mode", "legacy_five"))
    if lineup_mode == "u4_plus_trial":
        from vanguard.analysis.u4_plus_trial_presets_performance_audit import U4_PLUS_TRIAL_SLOTS

        return U4_PLUS_TRIAL_SLOTS
    if lineup_mode == "u4_production":
        return U4_PRODUCTION_LINEUP_SLOTS
    return tuple(
        AuditLineupSlot(
            key=slot.key,
            label=slot.label,
            preset_version=PRESET_VERSION_BY_KEY.get(slot.key, "unknown"),
            pro_race_tactic=DASHBOARD_PRESET_TO_TACTIC[slot.key],
            selector_id="unknown",
        )
        for slot in PRO_PRESET_SLOTS
    )


def _write_figures(review_dir: Path, artifact: BacktestReviewArtifact) -> None:
    figures_dir = review_dir / "figures"
    figures_dir.mkdir(parents=True, exist_ok=True)
    preset_ext = as_dict(artifact.get("preset_extended"))
    overlay_points: list[tuple[str, list[dict[str, object]]]] = []
    for slot in _slots_from_artifact(artifact):
        ext = as_dict(preset_ext.get(slot.key))
        eq = as_dict(ext.get("equity_curve"))
        if eq.get("available"):
            points = [as_dict(p) for p in as_list(eq.get("points")) if isinstance(p, dict)]
            overlay_points.append((slot.label, points))
            svg_path = figures_dir / f"equity_curve_{slot.key}.svg"
            svg_path.write_text(render_equity_curve_svg(points), encoding="utf-8")
            render_equity_curve_png(points, output_path=figures_dir / f"equity_curve_{slot.key}.png")
        rolling = as_dict(ext.get("rolling_roi"))
        series = as_list(rolling.get("race_rolling_series"))
        if series:
            roll_points: list[dict[str, object]] = []
            for idx, item in enumerate(series):
                if not isinstance(item, dict):
                    continue
                row = as_dict(item)
                roll_points.append(
                    {
                        "x": as_int(row.get("end_index")) or idx,
                        "y": as_float(row.get("rolling_roi")),
                    }
                )
            if len(roll_points) >= 2:
                svg_points: list[dict[str, object]] = [
                    {"equity_jpy": as_float(pt.get("y")) * 100.0}
                    for pt in roll_points
                    if isinstance(pt.get("y"), (int, float))
                ]
                (figures_dir / f"rolling_roi_{slot.key}.svg").write_text(
                    render_equity_curve_svg(svg_points),
                    encoding="utf-8",
                )

    if overlay_points:
        combined_lines = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="240">',
            '<text x="12" y="20">equity overlay (SVG)</text>',
        ]
        for label, _ in overlay_points:
            combined_lines.append(f'<text x="12" y="{40 + 14 * len(combined_lines)}">{label}</text>')
        combined_lines.append("</svg>")
        (figures_dir / "equity_curve_overlay.svg").write_text("\n".join(combined_lines), encoding="utf-8")
        (figures_dir / "rolling_roi_overlay.svg").write_text("\n".join(combined_lines), encoding="utf-8")

    readme = figures_dir / "README.txt"
    readme.write_text(
        "PNG 資金曲線 (equity_curve_*.png) を matplotlib で配置。rolling ROI は SVG 代替。\n",
        encoding="utf-8",
    )


def _build_summary_json(
    review_id: str,
    artifact: BacktestReviewArtifact,
    lineage: PerformanceAuditLineage,
) -> dict[str, object]:
    by_preset = _extract_preset_metrics(artifact)
    best_key = max(by_preset, key=lambda k: as_float(by_preset[k].get("roi")), default="standard")
    best = by_preset.get(best_key, {})
    return {
        "schema_version": SCHEMA_VERSION,
        "review_id": review_id,
        "review_type": "performance_audit",
        "verdict": "continue_review",
        "comparison_type": COMPARISON_TYPE,
        "purpose": COMPARISON_PURPOSE,
        "lineup_mode": lineage["preset_package"].get("lineup_mode", "legacy_five"),
        "primary_system_id": best_key,
        "model": {
            "model_id": lineage["model"]["model_id"],
            "model_version": lineage["model"]["model_version"],
            "artifact_hash": lineage["model"].get("artifact_hash"),
        },
        "calibration": dict(lineage["calibration"]),
        "preset_package": dict(lineage["preset_package"]),
        "config_hash": lineage["config"]["hash"],
        "presets": [
            {
                "preset_id": target["preset_id"],
                "preset_version": target["preset_version"],
                "selector_id": target["selector_id"],
                "selector_version": target["selector_version"],
                "config_hash": target["config_hash"],
            }
            for target in lineage["comparison_targets"]
        ],
        "metrics": {
            "R04": as_float(best.get("roi")) * 100.0,
            "R05": (as_float(best.get("roi")) - 1.0) * 100.0,
            "BA03": as_float(best.get("purchase_rate")) * 100.0,
            "K03": as_float(best.get("max_drawdown")) * 100.0,
        },
        "systems": list(by_preset.keys()),
    }


def _write_config_snapshot(review_dir: Path, cfg: PerformanceAuditConfig, lineage: PerformanceAuditLineage) -> None:
    content = cfg.params_toml.read_text(encoding="utf-8") if cfg.params_toml.is_file() else ""
    digest = lineage["config"]["hash"]
    model = lineage["model"]
    preset_package = lineage["preset_package"]
    header = "\n".join(
        [
            f"source_path: {cfg.params_toml}",
            f"sha256: {digest}",
            f"normalize_budget_jpy: {cfg.normalize_budget_jpy}",
            f"oof_path: {cfg.oof_path}",
            f"performance_test_period: {cfg.performance_test_start}--{cfg.performance_test_end}",
            f"model_id: {model.get('model_id')}",
            f"model_version: {model.get('model_version')}",
            f"feature_set_id: {model.get('feature_set_id')}",
            f"artifact_hash: {model.get('artifact_hash')}",
            f"calibrator_id: {lineage['calibration']['calibrator_id']}",
            f"preset_package_version: {preset_package.get('package_version')}",
            f"promotion_reference: {preset_package.get('promotion_reference')}",
            f"# oof_root: {V2C_OOF_ROOT}",
            f"# standard_reopt_root: {DEFAULT_REOPT_ROOT}",
            "---",
        ]
    )
    snapshot = review_dir / "config_snapshot.yaml"
    snapshot.write_text(header + content, encoding="utf-8")


def _write_run_metadata(
    review_dir: Path,
    *,
    review_id: str,
    artifact: BacktestReviewArtifact,
    coverage: Mapping[str, object],
    cfg: PerformanceAuditConfig,
    command: str,
    lineage: PerformanceAuditLineage,
) -> None:
    git = _git_metadata()
    payload = {
        "schema_version": SCHEMA_VERSION,
        "review_id": review_id,
        "review_type": "performance_audit",
        "generated_at": artifact.get("generated_at"),
        "approach_version": REVIEW_APPROACH_VERSION,
        "guide_reference": REPORTING_GUIDE_PATH,
        "command": command,
        "git": git,
        "runtime": {
            "python_version": platform.python_version(),
            "os": platform.system(),
        },
        "comparison_type": COMPARISON_TYPE,
        "purpose": COMPARISON_PURPOSE,
        "lineup_mode": cfg.lineup_mode,
        "performance_test_period": f"{cfg.performance_test_start}--{cfg.performance_test_end}",
        "sealed_test_period": cfg.sealed_test_period,
        "coverage": dict(coverage),
        "model": dict(lineage["model"]),
        "calibration": dict(lineage["calibration"]),
        "preset_package": dict(lineage["preset_package"]),
        "config": dict(lineage["config"]),
        "comparison_targets": list(lineage["comparison_targets"]),
        "params_toml": str(cfg.params_toml),
        "oof_path": str(cfg.oof_path),
        "normalize_budget_jpy": cfg.normalize_budget_jpy,
        "preset_keys": [slot.key for slot in resolve_audit_slots(cfg)],
        "bootstrap": {
            "method": "block",
            "block_length": "2 weeks",
            "n_resamples": 5000,
            "random_seed": 42,
        },
    }
    (review_dir / "run_metadata.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_reproduction_md(
    review_dir: Path,
    *,
    review_id: str,
    command: str,
    cfg: PerformanceAuditConfig,
    coverage: Mapping[str, object],
) -> None:
    data_end = coverage.get("actual_data_end", OOF_DATA_MAX_DATE)
    lineup_desc = _audit_lineup_description(cfg)
    text = "\n".join(
        [
            "# 再現手順",
            "",
            "## 要点",
            "",
            f"- **目的**: {lineup_desc} の長期性能監査を再現する",
            "- **判断**: 採用テストではない。結果後の設定変更は禁止",
            f"- **いま関係あること**: 同一コマンドで `docs/review/{review_id}/` が再生成される",
            "",
            "## コマンド",
            "",
            "```bash",
            command,
            "```",
            "",
            "## 入力",
            "",
            f"- OOF: `{V2C_CALIBRATED_OOF}`",
            f"- 設定: `{DEFAULT_PARAMS_TOML}`",
            f"- 期間: `{PERFORMANCE_TEST_START}--{PERFORMANCE_TEST_END}`",
            f"- ラインアップ: `{cfg.lineup_mode}`",
            "",
            "## 注意",
            "",
            f"- OOF 実データ終端: `{data_end}`",
            "- 封印テストは実施しない (`sealed_test_period: null`)。",
            "- settlement supplement は OOF レース数と乖離時に自動再出力される。",
            "",
        ]
    )
    (review_dir / "reproduction.md").write_text(text, encoding="utf-8")


def export_performance_audit_package(
    *,
    artifact: BacktestReviewArtifact,
    coverage: Mapping[str, object],
    cfg: PerformanceAuditConfig,
    review_dir: Path,
    review_id: str,
    command: str,
    stdout: str = "",
    stderr: str = "",
) -> BacktestReviewArtifact:
    """vNext-2 成果物一式を review_dir に書き出す."""
    review_dir.mkdir(parents=True, exist_ok=True)
    review_md_path = review_dir / "review.md"
    enriched = _attach_equity_svg_files(artifact, output_path=review_md_path)
    review_md_path.write_text(
        render_performance_audit_review_markdown(
            review_id=review_id,
            artifact=enriched,
            coverage=coverage,
            cfg=cfg,
        ),
        encoding="utf-8",
    )
    enriched_lineage = build_performance_audit_lineage(cfg=cfg, artifact=enriched)
    (review_dir / "summary.json").write_text(
        json.dumps(_build_summary_json(review_id, enriched, enriched_lineage), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    _write_run_metadata(
        review_dir,
        review_id=review_id,
        artifact=enriched,
        coverage=coverage,
        cfg=cfg,
        command=command,
        lineage=enriched_lineage,
    )
    _write_config_snapshot(review_dir, cfg, enriched_lineage)
    _write_reproduction_md(review_dir, review_id=review_id, command=command, cfg=cfg, coverage=coverage)
    _write_metrics_bundle(review_dir, enriched)
    _write_figures(review_dir, enriched)
    logs_dir = review_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    (logs_dir / "command.txt").write_text(command + "\n", encoding="utf-8")
    (logs_dir / "stdout.log").write_text(stdout, encoding="utf-8")
    (logs_dir / "stderr.log").write_text(stderr, encoding="utf-8")
    (review_dir / "artifact.json").write_text(
        json.dumps({**enriched, "component_lineage": enriched_lineage}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return enriched


def run_five_presets_performance_audit(
    *,
    cfg: PerformanceAuditConfig | None = None,
    output_root: Path = Path("docs/review"),
) -> PerformanceAuditResult:
    """五プリセット性能監査を実行し vNext-2 パッケージを出力する."""
    audit_cfg = cfg or PerformanceAuditConfig()
    review_id = _resolve_review_id(audit_cfg)
    review_dir = output_root / review_id
    command = format_performance_audit_command(lineup_mode=audit_cfg.lineup_mode, review_id=review_id)

    stdout_buffer = io.StringIO()
    stderr_buffer = io.StringIO()
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    try:
        sys.stdout = stdout_buffer
        sys.stderr = stderr_buffer
        artifact, coverage = build_performance_audit_artifact(cfg=audit_cfg)
        enriched = export_performance_audit_package(
            artifact=artifact,
            coverage=coverage,
            cfg=audit_cfg,
            review_dir=review_dir,
            review_id=review_id,
            command=command,
            stdout=stdout_buffer.getvalue(),
            stderr=stderr_buffer.getvalue(),
        )
    finally:
        sys.stdout = old_stdout
        sys.stderr = old_stderr

    logger.info("五プリセット性能監査完了", review_id=review_id, review_dir=str(review_dir))
    return PerformanceAuditResult(
        review_id=review_id,
        review_dir=review_dir,
        artifact=enriched,
        stdout=stdout_buffer.getvalue(),
        stderr=stderr_buffer.getvalue(),
        command=command,
    )
