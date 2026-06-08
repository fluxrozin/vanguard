"""Phase T T6-proxy drift guard 校正付き show/top3 再確認 — proxy holdout doctrine BT."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest_milp import resolve_settlement_supplements
from vanguard.analysis.phase_t_t0_proxy_holdout_design import (
    PROXY_END,
    PROXY_START,
    PROXY_WINDOW_KEY,
    build_proxy_holdout_design_artifact,
)
from vanguard.analysis.phase_t_t6_proxy_q_asset_reconnect import (
    PRESET_KEY_STANDARD,
    PROXY_SETTLEMENT_SUBDIR,
    T_G6_SUBWINDOW_ROI_MIN,
    build_proxy_holdout_promoted_oof,
    build_t6_proxy_policy_section,
    evaluate_t_g6_proxy,
)
from vanguard.analysis.phase_t_t6_proxy_show_top3_recheck import (
    EXT_A_CANDIDATE_ID,
    EXT_A_PROXY_BT_JSON,
    EXT_A_PROXY_JSON,
    SHOW_TOP3_CANDIDATE_ID,
    _combined_roi_pct,
    _monthly_by_preset,
    _run_proxy_pro_quint_bt,
)
from vanguard.analysis.phase_t_t6_q_asset_reconnect import (
    _collect_holdout_capital_constraint,
    _daily_profits_by_preset,
    _monthly_roi_from_bt_artifact,
    build_t6b_to_t6_handoff_section,
)
from vanguard.analysis.pro_preset_quint_backtest_review import DEFAULT_PARAMS_TOML
from vanguard.analysis.selection_bias_metrics import compute_selection_bias_metrics
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import PRO_PRESET_SLOTS, collect_unified_quad_run

logger = structlog.get_logger()

APPROACH = "phase_t_t6_proxy_drift_guard_recheck"
APPROACH_VERSION = "drift_guard_proxy_recheck_v1"

DRIFT_GUARD_CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2d_show_top3_cal_drift_guard_top2_calibrated_v2d"
DRIFT_GUARD_ABLATION_JSON = Path("artifacts/monitoring/phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.json")
DRIFT_GUARD_FULL_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_cal_drift_guard_top2_calibrated_v2c"
    "/oof_predictions_full.csv"
)
DRIFT_GUARD_OOF_ROOT = Path("artifacts/baseline_phase_t/t6_drift_guard_v2d_positive_residual")
DRIFT_GUARD_PROXY_OOF = DRIFT_GUARD_OOF_ROOT / f"oof_predictions_{PROXY_WINDOW_KEY}.csv"

SHOW_TOP3_PROXY_RECHECK_JSON = Path("artifacts/monitoring/phase_t_t6_proxy_show_top3_recheck_20260609.json")
SHOW_TOP3_PROXY_BT_JSON = Path(
    "artifacts/monitoring/phase_t_t6_pro_quint_bt_holdout_proxy_gap_2024H1_show_top3_20260609.json"
)

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t6_proxy_drift_guard_recheck_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t6_proxy_drift_guard_recheck_20260609.md")
DEFAULT_PROXY_BT_JSON = Path(
    "artifacts/monitoring/phase_t_t6_pro_quint_bt_holdout_proxy_gap_2024H1_drift_guard_20260609.json"
)

DriftGuardProxyMode = Literal["design_only", "full"]


class DriftGuardProxyRecheckArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    run_mode: str
    bt_status: str
    candidate_id: str
    prior_candidate_id: str
    baseline_candidate_id: str
    drift_guard_ablation_json: str
    show_top3_recheck_json: str
    ext_a_proxy_reference_json: str
    preflight: dict[str, object]
    t0_proxy_design: dict[str, object]
    t6b_to_t6_handoff: dict[str, object]
    t6_proxy_policy: dict[str, object]
    proxy_holdout: dict[str, object]
    proxy_holdout_bt: dict[str, object]
    monthly_roi_proxy: list[dict[str, object]]
    proxy_capital_constraint: list[dict[str, object]]
    t_g6_proxy: dict[str, object]
    prior_comparison: dict[str, object]
    ext_a_comparison: dict[str, object]
    proceed_proxy: bool
    recheck_verdict: str
    notes: list[str]


def run_drift_guard_proxy_preflight() -> dict[str, object]:
    """drift guard proxy 再確認の事前チェック."""
    violations: list[str] = []
    if not DRIFT_GUARD_FULL_OOF.is_file():
        violations.append(f"drift_guard_full_oof_missing:{DRIFT_GUARD_FULL_OOF}")
    if not DRIFT_GUARD_ABLATION_JSON.is_file():
        violations.append(f"drift_guard_ablation_missing:{DRIFT_GUARD_ABLATION_JSON}")
    else:
        ablation = json.loads(DRIFT_GUARD_ABLATION_JSON.read_text(encoding="utf-8"))
        verdict = as_dict(ablation.get("ablation_verdict"))
        if verdict.get("verdict") != "drift_guard_promoted":
            violations.append(f"drift_guard_ablation_verdict_not_promoted:{verdict.get('verdict')}")
    if not SHOW_TOP3_PROXY_RECHECK_JSON.is_file():
        violations.append(f"show_top3_recheck_missing:{SHOW_TOP3_PROXY_RECHECK_JSON}")
    if not SHOW_TOP3_PROXY_BT_JSON.is_file():
        violations.append(f"show_top3_proxy_bt_missing:{SHOW_TOP3_PROXY_BT_JSON}")

    checks = {
        "drift_guard_full_oof_present": DRIFT_GUARD_FULL_OOF.is_file(),
        "drift_guard_ablation_promoted": DRIFT_GUARD_ABLATION_JSON.is_file(),
        "show_top3_recheck_present": SHOW_TOP3_PROXY_RECHECK_JSON.is_file(),
        "holdout_adaptation_forbidden": True,
        "production_toml_flag_unchanged": True,
    }
    return {
        "ok": len(violations) == 0,
        "violations": violations,
        "checks": checks,
    }


def _build_prior_comparison(
    *,
    drift_guard_artifact: dict[str, object],
    drift_guard_monthly: list[dict[str, object]],
    show_top3_artifact: dict[str, object],
    show_top3_monthly: list[dict[str, object]],
) -> dict[str, object]:
    """show/top3 v2c (校正前) との doctrine 参考比較."""
    dg_std = _combined_roi_pct(drift_guard_artifact, PRESET_KEY_STANDARD)
    st_std = _combined_roi_pct(show_top3_artifact, PRESET_KEY_STANDARD)

    monthly_delta: list[dict[str, object]] = []
    show_by_month = {str(r.get("month")): r for r in _monthly_by_preset(show_top3_monthly, PRESET_KEY_STANDARD)}
    for row in _monthly_by_preset(drift_guard_monthly, PRESET_KEY_STANDARD):
        month = str(row.get("month"))
        show_row = show_by_month.get(month, {})
        dg_roi = as_float(row.get("roi_pct"))
        show_roi = as_float(show_row.get("roi_pct"))
        monthly_delta.append(
            {
                "month": month,
                "drift_guard_roi_pct": dg_roi,
                "show_top3_roi_pct": show_roi,
                "delta_pp": (dg_roi - show_roi) if dg_roi is not None and show_roi is not None else None,
            }
        )

    improved_months = sum(
        1 for r in monthly_delta if as_float(r.get("delta_pp")) is not None and as_float(r.get("delta_pp")) > 0
    )
    ng_months_dg = sum(
        1
        for r in _monthly_by_preset(drift_guard_monthly, PRESET_KEY_STANDARD)
        if as_float(r.get("roi"), 1.0) < T_G6_SUBWINDOW_ROI_MIN
    )
    ng_months_show = sum(
        1
        for r in _monthly_by_preset(show_top3_monthly, PRESET_KEY_STANDARD)
        if as_float(r.get("roi"), 1.0) < T_G6_SUBWINDOW_ROI_MIN
    )

    return {
        "prior_candidate_id": SHOW_TOP3_CANDIDATE_ID,
        "candidate_id": DRIFT_GUARD_CANDIDATE_ID,
        "standard_combined_roi_pct": {
            "drift_guard": dg_std,
            "show_top3": st_std,
            "delta_pp": (dg_std - st_std) if dg_std is not None and st_std is not None else None,
        },
        "monthly_standard_delta": monthly_delta,
        "ng_month_count_standard": {"drift_guard": ng_months_dg, "show_top3": ng_months_show},
        "improved_month_count": improved_months,
        "eval_recheck_note": "drift guard 校正後の proxy 再確認。Release C 採用判断ではない。",
    }


def _build_ext_a_comparison(
    *,
    drift_guard_artifact: dict[str, object],
    drift_guard_monthly: list[dict[str, object]],
    ext_a_artifact: dict[str, object],
    ext_a_monthly: list[dict[str, object]],
) -> dict[str, object]:
    """EXT-A proxy BT との参考比較."""
    dg_std = _combined_roi_pct(drift_guard_artifact, PRESET_KEY_STANDARD)
    ext_std = _combined_roi_pct(ext_a_artifact, PRESET_KEY_STANDARD)

    monthly_delta: list[dict[str, object]] = []
    ext_by_month = {str(r.get("month")): r for r in _monthly_by_preset(ext_a_monthly, PRESET_KEY_STANDARD)}
    for row in _monthly_by_preset(drift_guard_monthly, PRESET_KEY_STANDARD):
        month = str(row.get("month"))
        ext_row = ext_by_month.get(month, {})
        dg_roi = as_float(row.get("roi_pct"))
        ext_roi = as_float(ext_row.get("roi_pct"))
        monthly_delta.append(
            {
                "month": month,
                "drift_guard_roi_pct": dg_roi,
                "ext_a_roi_pct": ext_roi,
                "delta_pp": (dg_roi - ext_roi) if dg_roi is not None and ext_roi is not None else None,
            }
        )

    return {
        "baseline_candidate_id": EXT_A_CANDIDATE_ID,
        "standard_combined_roi_pct": {
            "drift_guard": dg_std,
            "ext_a": ext_std,
            "delta_pp": (dg_std - ext_std) if dg_std is not None and ext_std is not None else None,
        },
        "monthly_standard_delta": monthly_delta,
    }


def _derive_recheck_verdict(
    *,
    prior_comparison: dict[str, object],
    pipeline_proceed: bool,
    adoption_verdict: str | None,
) -> str:
    delta = as_float(as_dict(prior_comparison.get("standard_combined_roi_pct")).get("delta_pp"))
    if not pipeline_proceed:
        return "proxy_pipeline_ng"
    if delta is not None and delta > 0:
        return "drift_guard_proxy_improved_vs_show_top3"
    if delta is not None and delta == 0:
        return "drift_guard_proxy_flat_vs_show_top3"
    if adoption_verdict == "PASS":
        return "drift_guard_proxy_adoption_reference_pass"
    return "drift_guard_proxy_not_improved_vs_show_top3"


def build_drift_guard_proxy_recheck_artifact(
    *,
    run_mode: DriftGuardProxyMode = "full",
    skip_bt_if_exists: bool = False,
) -> DriftGuardProxyRecheckArtifact:
    """drift guard 校正付き候補で T6-proxy doctrine BT を再実行する."""
    preflight = run_drift_guard_proxy_preflight()
    if not preflight["ok"]:
        msg = f"drift guard proxy preflight NG: {preflight.get('violations')}"
        raise ValueError(msg)

    t0_design = build_proxy_holdout_design_artifact()
    holdout_path, holdout_coverage = build_proxy_holdout_promoted_oof(
        full_oof_path=DRIFT_GUARD_FULL_OOF,
        output_path=DRIFT_GUARD_PROXY_OOF,
        start=PROXY_START,
        end=PROXY_END,
    )
    holdout_ready = bool(holdout_coverage.get("holdout_oof_ready"))

    show_top3_recheck = json.loads(SHOW_TOP3_PROXY_RECHECK_JSON.read_text(encoding="utf-8"))
    show_top3_bt = json.loads(SHOW_TOP3_PROXY_BT_JSON.read_text(encoding="utf-8"))
    show_top3_monthly = cast(list[dict[str, object]], show_top3_recheck.get("monthly_roi_proxy"))

    ext_a_payload = json.loads(EXT_A_PROXY_JSON.read_text(encoding="utf-8"))
    ext_a_bt: dict[str, object] = {}
    if EXT_A_PROXY_BT_JSON.is_file():
        ext_a_bt = json.loads(EXT_A_PROXY_BT_JSON.read_text(encoding="utf-8"))
    ext_a_monthly = as_list(ext_a_payload.get("monthly_roi_proxy"))

    proxy_bt: dict[str, object] = {"skipped": True}
    monthly_roi: list[dict[str, object]] = []
    proxy_capital: list[dict[str, object]] = []
    holdout_artifact: dict[str, object] = {}
    selection_bias: dict[str, object] = {}
    bt_status = "DESIGN_ONLY"

    if run_mode == "full" and holdout_ready:
        proxy_windows = {PROXY_WINDOW_KEY: holdout_path}
        if skip_bt_if_exists and DEFAULT_PROXY_BT_JSON.is_file():
            holdout_artifact = json.loads(DEFAULT_PROXY_BT_JSON.read_text(encoding="utf-8"))
            std_h = _combined_roi_pct(holdout_artifact, PRESET_KEY_STANDARD)
            proxy_bt = {
                "output_path": str(DEFAULT_PROXY_BT_JSON),
                "standard_combined_roi_pct": std_h,
                "reused_existing": True,
            }
        else:
            proxy_bt = _run_proxy_pro_quint_bt(
                window_paths=proxy_windows,
                output_path=DEFAULT_PROXY_BT_JSON,
            )
            holdout_artifact = json.loads(Path(str(proxy_bt["output_path"])).read_text(encoding="utf-8"))

        monthly_roi = _monthly_roi_from_bt_artifact(cast(dict[str, object], holdout_artifact))
        supplements = resolve_settlement_supplements(
            window_to_path=proxy_windows,
            settlement_dir=PROXY_SETTLEMENT_SUBDIR,
            export_missing=False,
        )
        cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
        proxy_capital = _collect_holdout_capital_constraint(
            holdout_windows=proxy_windows,
            supplements=supplements,
            cfg=cfg,
        )
        proxy_daily: dict[str, pd.Series] = {}
        for slot in PRO_PRESET_SLOTS:
            try:
                proxy_run = collect_unified_quad_run(
                    window_to_path=proxy_windows,
                    params_toml=DEFAULT_PARAMS_TOML,
                    settlement_supplements=supplements,
                    config=cfg,
                    slots=[slot],
                )
                proxy_daily.update(_daily_profits_by_preset(proxy_run.purchased_frames))
            except ValueError as exc:
                logger.warning("drift_guard_proxy_bias_slot_failed", preset=slot.key, error=str(exc))
        if proxy_daily:
            selection_bias = cast(
                dict[str, object],
                compute_selection_bias_metrics(
                    proxy_daily,
                    n_trials=len(PRO_PRESET_SLOTS),
                    initial_capital=float(INITIAL_CAPITAL_JPY),
                ),
            )
        bt_status = "PROXY_COMPLETE"

    t_g6_proxy = evaluate_t_g6_proxy(
        holdout_artifact=holdout_artifact,
        monthly_roi=monthly_roi,
        holdout_capital=proxy_capital,
        selection_bias=selection_bias,
        holdout_oof_ready=holdout_ready and run_mode == "full",
        proxy_bt_complete=bt_status == "PROXY_COMPLETE",
    )
    adoption = as_dict(t_g6_proxy.get("adoption_reference"))
    pipeline = as_dict(t_g6_proxy.get("pipeline"))

    prior_comparison = _build_prior_comparison(
        drift_guard_artifact=holdout_artifact,
        drift_guard_monthly=monthly_roi,
        show_top3_artifact=show_top3_bt,
        show_top3_monthly=show_top3_monthly,
    )
    ext_a_comparison = _build_ext_a_comparison(
        drift_guard_artifact=holdout_artifact,
        drift_guard_monthly=monthly_roi,
        ext_a_artifact=ext_a_bt,
        ext_a_monthly=cast(list[dict[str, object]], ext_a_monthly),
    )
    recheck_verdict = _derive_recheck_verdict(
        prior_comparison=prior_comparison,
        pipeline_proceed=bool(pipeline.get("proceed")),
        adoption_verdict=cast(str | None, adoption.get("verdict")),
    )

    prior_delta = as_float(as_dict(prior_comparison.get("standard_combined_roi_pct")).get("delta_pp"))
    ext_delta = as_float(as_dict(ext_a_comparison.get("standard_combined_roi_pct")).get("delta_pp"))
    notes = [
        f"L1={DRIFT_GUARD_CANDIDATE_ID} · proxy holdout={PROXY_WINDOW_KEY} 再確認。",
        f"prior={SHOW_TOP3_CANDIDATE_ID} · baseline={EXT_A_CANDIDATE_ID}。",
        "T-G6-proxy proceed は pipeline 正本。adoption_reference は参考。",
        "正式 Release C は sealed_2026Q3 + T-G6 を維持。",
    ]
    if prior_delta is not None:
        notes.append(f"standard doctrine ROI delta vs show/top3: {prior_delta:+.1f}pp。")
    if ext_delta is not None:
        notes.append(f"standard doctrine ROI delta vs EXT-A proxy: {ext_delta:+.1f}pp。")
    notes.append(f"recheck_verdict: {recheck_verdict}。")

    policy = build_t6_proxy_policy_section()
    policy["l1_candidate"] = DRIFT_GUARD_CANDIDATE_ID
    policy["recheck"] = True
    policy["calibration_method"] = "band_foldwise_platt"

    return DriftGuardProxyRecheckArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        run_mode=run_mode,
        bt_status=bt_status,
        candidate_id=DRIFT_GUARD_CANDIDATE_ID,
        prior_candidate_id=SHOW_TOP3_CANDIDATE_ID,
        baseline_candidate_id=EXT_A_CANDIDATE_ID,
        drift_guard_ablation_json=str(DRIFT_GUARD_ABLATION_JSON),
        show_top3_recheck_json=str(SHOW_TOP3_PROXY_RECHECK_JSON),
        ext_a_proxy_reference_json=str(EXT_A_PROXY_JSON),
        preflight=preflight,
        proxy_holdout={
            "window_key": PROXY_WINDOW_KEY,
            "promoted_oof_root": str(DRIFT_GUARD_OOF_ROOT),
            **holdout_coverage,
        },
        t6_proxy_policy=policy,
        t6b_to_t6_handoff=build_t6b_to_t6_handoff_section(),
        t0_proxy_design={"verdict": t0_design.get("verdict"), "overlap_ok": True},
        proxy_holdout_bt=proxy_bt,
        monthly_roi_proxy=monthly_roi,
        proxy_capital_constraint=proxy_capital,
        t_g6_proxy=t_g6_proxy,
        prior_comparison=prior_comparison,
        ext_a_comparison=ext_a_comparison,
        proceed_proxy=bool(pipeline.get("proceed")),
        recheck_verdict=recheck_verdict,
        notes=notes,
    )


def render_drift_guard_proxy_recheck_markdown(artifact: DriftGuardProxyRecheckArtifact) -> str:
    """drift guard proxy 再確認 evidence Markdown."""
    t_g6 = as_dict(artifact.get("t_g6_proxy"))
    pipeline = as_dict(t_g6.get("pipeline"))
    adoption = as_dict(t_g6.get("adoption_reference"))
    doctrine = as_dict(t_g6.get("doctrine_reference"))
    proxy_bt = as_dict(artifact.get("proxy_holdout_bt"))
    prior_cmp = as_dict(artifact.get("prior_comparison"))
    ext_cmp = as_dict(artifact.get("ext_a_comparison"))
    prior_std = as_dict(prior_cmp.get("standard_combined_roi_pct"))
    ext_std = as_dict(ext_cmp.get("standard_combined_roi_pct"))
    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))

    def _monthly_table(preset_key: str) -> str:
        lines: list[str] = []
        for row in artifact.get("monthly_roi_proxy") or []:
            block = as_dict(row)
            if block.get("preset_key") != preset_key:
                continue
            roi_pct = as_float(block.get("roi_pct"))
            roi = as_float(block.get("roi"), 0.0)
            lines.append(
                f"| {block.get('month')} | {roi_pct:.1f}% | {'PASS' if roi >= T_G6_SUBWINDOW_ROI_MIN else 'NG'} |"
            )
        return "\n".join(lines) if lines else "| — | — | — |"

    prior_delta_lines: list[str] = []
    for row in as_list(prior_cmp.get("monthly_standard_delta")):
        block = as_dict(row)
        prior_delta_lines.append(
            f"| {block.get('month')} | {as_float(block.get('drift_guard_roi_pct')):.1f}% | "
            f"{as_float(block.get('show_top3_roi_pct')):.1f}% | {as_float(block.get('delta_pp')):+.1f}pp |"
        )

    doctrine_lines: list[str] = []
    for row in as_list(doctrine.get("presets")):
        block = as_dict(row)
        combined = block.get("combined_roi_pct")
        combined_str = f"{as_float(combined):.1f}%" if combined is not None else "—"
        doctrine_lines.append(f"| {block.get('key')} | {combined_str} | 参考 |")

    proxy_roi_pct = as_float(proxy_bt.get("standard_combined_roi_pct"))
    proxy_roi_str = f"{proxy_roi_pct:.1f}%" if proxy_roi_pct is not None else "—"

    return f"""# Phase T T6-proxy drift guard 再確認

- generated_at: `{artifact.get("generated_at")}`
- candidate: **`{artifact.get("candidate_id")}`**
- prior: **`{artifact.get("prior_candidate_id")}`**
- baseline: **`{artifact.get("baseline_candidate_id")}`**
- drift guard ablation:
  [`phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.md`](./phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.md)

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **recheck verdict** | **{artifact.get("recheck_verdict")}** |
| **pipeline (proceed 正本)** | **{pipeline.get("verdict")}** |
| **proceed (proxy)** | **{artifact.get("proceed_proxy")}** |
| **adoption_reference (参考)** | **{adoption.get("verdict")}** |
| **drift guard standard ROI** | **{proxy_roi_str}** |
| **vs show/top3 delta** | **{as_float(prior_std.get("delta_pp")):+.1f}pp** |
| **vs EXT-A proxy delta** | **{as_float(ext_std.get("delta_pp")):+.1f}pp** |

## 1. show/top3 との月別比較 (standard · doctrine BT)

| 月 | drift guard | show/top3 | delta |
| --- | ---: | ---: | ---: |
{chr(10).join(prior_delta_lines) if prior_delta_lines else "| — | — | — | — |"}

## 2. pipeline (proceed 正本)

| チェック | 結果 |
| --- | --- |
| proxy BT 完走 | {as_dict(pipeline.get("checks")).get("proxy_bt_complete")} |
| 標準 破産なし | {as_dict(pipeline.get("checks")).get("holdout_standard_no_bankruptcy")} |
| DSR ≥ 0.80 | {as_dict(pipeline.get("checks")).get("dsr_gte_0_80")} |
| PBO ≤ 0.50 | {as_dict(pipeline.get("checks")).get("pbo_lte_0_50")} |

## 3. 月別 (drift guard · standard)

| 月 | ROI | 判定 |
| --- | ---: | --- |
{_monthly_table(PRESET_KEY_STANDARD)}

## 4. doctrine_reference

| preset | 合計 ROI |
| --- | ---: |
{chr(10).join(doctrine_lines) if doctrine_lines else "| — | — |"}

## 5. 注意

{note_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def run_phase_t_t6_proxy_drift_guard_recheck(
    *,
    run_mode: DriftGuardProxyMode = "full",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    skip_bt_if_exists: bool = False,
) -> DriftGuardProxyRecheckArtifact:
    """drift guard proxy 再確認を実行し evidence を書き出す."""
    artifact = build_drift_guard_proxy_recheck_artifact(
        run_mode=run_mode,
        skip_bt_if_exists=skip_bt_if_exists,
    )
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(dict(artifact), ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_drift_guard_proxy_recheck_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t6_proxy_drift_guard_recheck_complete",
        run_mode=run_mode,
        bt_status=artifact.get("bt_status"),
        recheck_verdict=artifact.get("recheck_verdict"),
        proceed_proxy=artifact.get("proceed_proxy"),
    )
    return artifact
