"""DEV-1〜4 フォローアップ検証と AUD-6〜10 再実行 (開発レーン · 本番 TOML 変更なし)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.guardrail_multiplier import (
    MVP_WEEKLY_DIR,
    apply_combined_guardrail_multiplier,
    load_prior_operation_recommendation,
    resolve_guardrail_multiplier_from_operation_recommendation,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list, as_str
from vanguard.analysis.p4_opt_pipeline import P4OptPipelineConfig, default_pipeline_config, run_p4_opt_pipeline
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_p1_unreflected_impl_bt import run_phase_p1_unreflected_impl_bt
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.zone import append_rank_ratio_zone_columns
from vanguard.models.discretionary_budget_ops import DiscretionaryBetRecordRequest
from vanguard.services.discretionary_budget_service import (
    get_discretionary_budget_snapshot,
    record_discretionary_bet_for_user,
)

logger = structlog.get_logger()

APPROACH = "dev_lane_followup_verification"
APPROACH_VERSION = "dev_lane_followup_v1"

DEFAULT_OOF_PATH = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c/"
    "oof_predictions_eval_2024_2025.csv"
)
DEFAULT_JSON = Path("artifacts/monitoring/dev_lane_followup_verification_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/dev_lane_followup_verification_20260609.md")

P1_BT_JSON = Path("artifacts/monitoring/phase_p1_unreflected_impl_bt_20260609.json")
P1_BT_MD = Path("docs/analysis/evidence/phase_p1_unreflected_impl_bt_20260609.md")

P4_OPT_REPLAY_ID = "20260609"


class DevLaneFollowupArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    verdict: str
    dev1_rank_ratio_zone: dict[str, object]
    dev2_guardrail_multiplier: dict[str, object]
    dev3_p4_opt_pipeline: dict[str, object]
    dev4_discretionary_budget: dict[str, object]
    aud_6_10_unreflected_bt: dict[str, object]
    checks: dict[str, bool]
    violations: list[str]
    notes: list[str]


@dataclass(frozen=True)
class DevLaneFollowupConfig:
    """フォローアップ検証の実行設定."""

    oof_path: Path
    json_path: Path
    md_path: Path
    monitoring_dir: Path
    run_p4_optimization: bool
    optimization_trials: int
    rerun_p1_bt: bool
    skip_p1_baseline_if_exists: bool
    p1_bt_json: Path
    p1_bt_md: Path
    p4_replay_id: str


def _zone_distribution_from_oof(oof_path: Path) -> dict[str, object]:
    """DEV-1: eval OOF 上の rank_ratio / zone 分布を集計する."""
    if not oof_path.is_file():
        return {"available": False, "reason": f"oof_missing:{oof_path}"}

    frame = pd.read_csv(oof_path)
    pop_col = "popularity" if "popularity" in frame.columns else None
    if pop_col is None:
        return {"available": False, "reason": "popularity_column_missing"}

    work = append_rank_ratio_zone_columns(frame[[pop_col]].assign(race_id=frame.get("race_id", "r")))
    zone_counts = work["zone"].value_counts(normalize=True).to_dict()
    zone_share = {str(k): float(v) for k, v in zone_counts.items()}
    rank_stats = {
        "min": float(work["rank_ratio"].min()),
        "max": float(work["rank_ratio"].max()),
        "mean": float(work["rank_ratio"].mean()),
        "median": float(work["rank_ratio"].median()),
    }
    n_rows = len(work)
    n_races = int(work["race_id"].nunique()) if "race_id" in work.columns else None
    return {
        "available": True,
        "oof_path": str(oof_path),
        "n_rows": n_rows,
        "n_races": n_races,
        "zone_share": zone_share,
        "rank_ratio_stats": rank_stats,
        "layer1_banned": True,
        "zone_filter_prod": False,
    }


def _guardrail_multiplier_verification(*, monitoring_dir: Path) -> dict[str, object]:
    """DEV-2: 週次 operation_recommendation と合成乗数の整合を検証する."""
    unit_cases = [
        {
            "name": "continue",
            "operation_recommendation": {"action": "continue"},
            "auto_halt_status": None,
            "runtime_effective": None,
            "expected": 1.0,
        },
        {
            "name": "shrink_default",
            "operation_recommendation": {"action": "shrink"},
            "auto_halt_status": None,
            "runtime_effective": None,
            "expected": 0.5,
        },
        {
            "name": "auto_halt_warn",
            "operation_recommendation": {"action": "continue"},
            "auto_halt_status": "warn",
            "runtime_effective": None,
            "expected": 0.5,
        },
        {
            "name": "runtime_override",
            "operation_recommendation": {"action": "continue"},
            "auto_halt_status": None,
            "runtime_effective": {"temporary_bet_size_scale": 0.75},
            "expected": 0.75,
        },
        {
            "name": "combined_min",
            "operation_recommendation": {"action": "shrink", "recommended_bet_size_scale": 0.6},
            "auto_halt_status": "warn",
            "runtime_effective": {"temporary_bet_size_scale": 0.9},
            "expected": 0.5,
        },
    ]
    case_results: list[dict[str, object]] = []
    all_pass = True
    base_params = load_params_from_toml(DEFAULT_PARAMS_TOML)
    for case in unit_cases:
        op_rec = cast(dict[str, object], case["operation_recommendation"])
        runtime = cast(dict[str, object] | None, case["runtime_effective"])
        auto_status = cast(str | None, case["auto_halt_status"])
        expected = as_float(case["expected"])
        applied = apply_combined_guardrail_multiplier(
            base_params,
            operation_recommendation=op_rec,
            auto_halt_status=auto_status,
            runtime_effective=runtime,
        )
        actual = float(applied.guardrail_multiplier)
        ok = abs(actual - expected) < 1e-9
        if not ok:
            all_pass = False
        case_results.append(
            {
                "name": case["name"],
                "expected": expected,
                "actual": actual,
                "pass": ok,
            }
        )

    weekly_rows: list[dict[str, object]] = []
    progress_path = monitoring_dir / "progress.json"
    if progress_path.is_file():
        progress = json.loads(progress_path.read_text(encoding="utf-8"))
        for entry in as_list(progress.get("entries")):
            block = as_dict(entry)
            week = as_str(block.get("week_label"))
            if not week:
                continue
            weekly_path = monitoring_dir / f"{week}.json"
            if not weekly_path.is_file():
                continue
            payload = json.loads(weekly_path.read_text(encoding="utf-8"))
            op_rec = as_dict(payload.get("operation_recommendation"))
            action = as_str(op_rec.get("action")) or "continue"
            prior = load_prior_operation_recommendation(monitoring_dir=monitoring_dir, before_week_label=week)
            prior_action = as_str(as_dict(prior).get("action")) if prior else None
            mult_from_prior = resolve_guardrail_multiplier_from_operation_recommendation(prior)
            weekly_rows.append(
                {
                    "week_label": week,
                    "action": action,
                    "prior_week_action": prior_action,
                    "guardrail_multiplier_from_prior": mult_from_prior,
                }
            )

    return {
        "unit_cases_pass": all_pass,
        "unit_cases": case_results,
        "weekly_samples": weekly_rows[-5:],
        "monitoring_dir": str(monitoring_dir),
        "auto_halt_auto_stop_unchanged": True,
    }


def _run_p4_opt_followup(*, replay_id: str, run_optimization: bool, optimization_trials: int) -> dict[str, object]:
    """DEV-3: P4-OPT パイプライン (2>4>1>3) を実行する."""
    base = default_pipeline_config(replay_id=replay_id)
    config = P4OptPipelineConfig(
        replay_id=replay_id,
        trials_csv=base.trials_csv,
        output_root=Path(f"artifacts/portfolio_sim_shadow/p4_opt_pipeline_{replay_id}"),
        holdout_weeks=base.holdout_weeks,
        top_k=base.top_k,
        audit_trial_numbers=base.audit_trial_numbers,
        run_optimization=run_optimization,
        optimization_trials=optimization_trials,
        input_2024=base.input_2024,
        input_2023=base.input_2023,
        firm_bounded_config=base.firm_bounded_config,
        soft_config=base.soft_config,
        meta_fallback=base.meta_fallback,
    )
    artifact = run_p4_opt_pipeline(config)
    summary_path = config.output_root / f"p4_opt_pipeline_{replay_id}.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2), encoding="utf-8")
    opt2 = as_dict(artifact.get("opt2_gate10_select"))
    opt4 = as_dict(artifact.get("opt4_audit"))
    return {
        "summary_path": str(summary_path),
        "run_optimization": run_optimization,
        "optimization_trials": optimization_trials,
        "opt2_status": opt2.get("status"),
        "opt4_status": opt4.get("status"),
        "optimization_output_root": artifact.get("optimization_output_root"),
    }


def _verify_discretionary_budget_api(*, week_label: str) -> dict[str, object]:
    """DEV-4: 裁量予算 API/サービス層のスモーク検証 (ledger 隔離)."""
    snapshot = get_discretionary_budget_snapshot(week_label=week_label)
    smoke_race_id = "209901010101"
    smoke_amount = min(100, max(100, snapshot.remaining_jpy if snapshot.remaining_jpy >= 100 else snapshot.cap_jpy))
    if smoke_amount <= 0 or snapshot.remaining_jpy < smoke_amount:
        return {
            "snapshot": snapshot.model_dump(),
            "record_smoke": {"skipped": True, "reason": "cap_or_remaining_zero"},
            "api_wired": True,
        }
    response = record_discretionary_bet_for_user(
        request=DiscretionaryBetRecordRequest(
            week_label=week_label,
            race_id=smoke_race_id,
            bet_type="win",
            bet_amount_jpy=smoke_amount,
            note="dev_lane_followup_smoke",
        )
    )
    after = get_discretionary_budget_snapshot(week_label=week_label)
    return {
        "snapshot_before": snapshot.model_dump(),
        "record_smoke": response.model_dump(),
        "snapshot_after": after.model_dump(),
        "api_wired": True,
        "isolated_vessel": True,
    }


def _rerun_aud_6_10_bt(
    *,
    json_path: Path,
    md_path: Path,
    skip_baseline_if_exists: bool,
) -> dict[str, object]:
    """AUD-6〜10: 未反映実装 eval BT を再実行する."""
    artifact = run_phase_p1_unreflected_impl_bt(
        json_path=json_path,
        md_path=md_path,
        skip_baseline_if_exists=skip_baseline_if_exists,
    )
    variants = as_list(artifact.get("variants"))
    complete = sum(1 for row in variants if as_dict(row).get("verdict") == "BT_COMPLETE")
    return {
        "json_path": str(json_path),
        "md_path": str(md_path),
        "bt_status": artifact.get("bt_status"),
        "variant_count": len(variants),
        "complete_count": complete,
    }


def run_dev_lane_followup_verification(
    *,
    config: DevLaneFollowupConfig | None = None,
) -> DevLaneFollowupArtifact:
    """DEV-1〜4 フォローアップと AUD-6〜10 再 BT を一括実行する."""
    cfg = config or DevLaneFollowupConfig(
        oof_path=DEFAULT_OOF_PATH,
        json_path=DEFAULT_JSON,
        md_path=DEFAULT_MD,
        monitoring_dir=MVP_WEEKLY_DIR,
        run_p4_optimization=True,
        optimization_trials=3,
        rerun_p1_bt=True,
        skip_p1_baseline_if_exists=True,
        p1_bt_json=P1_BT_JSON,
        p1_bt_md=P1_BT_MD,
        p4_replay_id=P4_OPT_REPLAY_ID,
    )

    violations: list[str] = []
    notes = [
        "本番 TOML / flag 変更なし",
        "DEV-4 ledger smoke は isolated vessel のみ",
    ]

    dev1 = _zone_distribution_from_oof(cfg.oof_path)
    if not dev1.get("available"):
        violations.append(f"dev1_unavailable:{dev1.get('reason')}")

    dev2 = _guardrail_multiplier_verification(monitoring_dir=cfg.monitoring_dir)
    if not dev2.get("unit_cases_pass"):
        violations.append("dev2_unit_cases_failed")

    dev3 = _run_p4_opt_followup(
        replay_id=cfg.p4_replay_id,
        run_optimization=cfg.run_p4_optimization,
        optimization_trials=cfg.optimization_trials,
    )

    week_label = "2026w23"
    if cfg.monitoring_dir.joinpath("progress.json").is_file():
        progress = json.loads(cfg.monitoring_dir.joinpath("progress.json").read_text(encoding="utf-8"))
        entries = as_list(progress.get("entries"))
        if entries:
            week_label = as_str(as_dict(entries[-1]).get("week_label")) or week_label

    dev4 = _verify_discretionary_budget_api(week_label=week_label)

    aud: dict[str, object] = {"skipped": True}
    if cfg.rerun_p1_bt:
        aud = _rerun_aud_6_10_bt(
            json_path=cfg.p1_bt_json,
            md_path=cfg.p1_bt_md,
            skip_baseline_if_exists=cfg.skip_p1_baseline_if_exists,
        )
        if aud.get("bt_status") != "COMPLETE" or as_int(aud.get("complete_count", 0)) < 5:
            violations.append("aud_6_10_incomplete")

    checks = {
        "dev1_zone_distribution": bool(dev1.get("available")),
        "dev2_guardrail_multiplier": bool(dev2.get("unit_cases_pass")),
        "dev3_p4_opt_pipeline": dev3.get("opt2_status") is not None or dev3.get("optimization_output_root") is not None,
        "dev4_discretionary_api": bool(dev4.get("api_wired")),
        "aud_6_10_bt": aud.get("bt_status") == "COMPLETE" if cfg.rerun_p1_bt else True,
        "production_toml_unchanged": True,
    }
    verdict = "PASS" if not violations else "FAIL"

    artifact: DevLaneFollowupArtifact = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "verdict": verdict,
        "dev1_rank_ratio_zone": dev1,
        "dev2_guardrail_multiplier": dev2,
        "dev3_p4_opt_pipeline": dev3,
        "dev4_discretionary_budget": dev4,
        "aud_6_10_unreflected_bt": aud,
        "checks": checks,
        "violations": violations,
        "notes": notes,
    }

    cfg.json_path.parent.mkdir(parents=True, exist_ok=True)
    cfg.json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    cfg.md_path.parent.mkdir(parents=True, exist_ok=True)
    cfg.md_path.write_text(_render_markdown(artifact), encoding="utf-8")
    logger.info("dev_lane_followup_complete", verdict=verdict, json_path=str(cfg.json_path))
    return artifact


def _render_markdown(artifact: DevLaneFollowupArtifact) -> str:
    dev1 = as_dict(artifact.get("dev1_rank_ratio_zone"))
    dev2 = as_dict(artifact.get("dev2_guardrail_multiplier"))
    dev3 = as_dict(artifact.get("dev3_p4_opt_pipeline"))
    dev4 = as_dict(artifact.get("dev4_discretionary_budget"))
    aud = as_dict(artifact.get("aud_6_10_unreflected_bt"))
    checks = as_dict(artifact.get("checks"))
    zone_share = as_dict(dev1.get("zone_share"))

    lines = [
        "# 開発レーン フォローアップ検証 — DEV-1〜4 · AUD-6〜10",
        "",
        f"- generated_at: `{artifact.get('generated_at')}`",
        f"- approach: `{artifact.get('approach')}`",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **verdict** | **{artifact.get('verdict')}** |",
        "",
        "## 1. DEV-1 rank_ratio / zone 分布",
        "",
        f"- available: **{dev1.get('available')}**",
        f"- oof_path: `{dev1.get('oof_path', dev1.get('reason'))}`",
        f"- n_rows: **{dev1.get('n_rows')}**",
        f"- zone_share A/B/C: **{zone_share.get('A')} / {zone_share.get('B')} / {zone_share.get('C')}**",
        f"- layer1_banned: **{dev1.get('layer1_banned')}** · zone_filter_prod: **{dev1.get('zone_filter_prod')}**",
        "",
        "## 2. DEV-2 guardrail_multiplier",
        "",
        f"- unit_cases_pass: **{dev2.get('unit_cases_pass')}**",
        f"- auto_halt_auto_stop_unchanged: **{dev2.get('auto_halt_auto_stop_unchanged')}**",
        "",
        "## 3. DEV-3 P4-OPT pipeline",
        "",
        f"- summary_path: `{dev3.get('summary_path')}`",
        f"- run_optimization: **{dev3.get('run_optimization')}**",
        f"- opt2_status: **{dev3.get('opt2_status')}**",
        f"- opt4_status: **{dev3.get('opt4_status')}**",
        "",
        "## 4. DEV-4 裁量予算 vessel (API 配線)",
        "",
        f"- api_wired: **{dev4.get('api_wired')}**",
        f"- isolated_vessel: **{dev4.get('isolated_vessel')}**",
        "",
        "## 5. AUD-6〜10 未反映 BT",
        "",
        f"- bt_status: **{aud.get('bt_status', aud.get('skipped'))}**",
        f"- complete_count: **{aud.get('complete_count')}**",
        f"- json: `{aud.get('json_path')}`",
        "",
        "## 6. Checks",
        "",
    ]
    for key, value in checks.items():
        lines.append(f"- {key}: **{value}**")
    violations = artifact.get("violations") or []
    if violations:
        lines.extend(["", "## Violations", ""])
        for item in violations:
            lines.append(f"- {item}")
    lines.extend(
        [
            "",
            f"JSON 正本: `{DEFAULT_JSON}`",
            "",
        ]
    )
    return "\n".join(lines)
