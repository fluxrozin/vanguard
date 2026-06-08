"""Phase T T6-proxy: proxy holdout Q 資産再接続 BT (T-G6-proxy)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_t_t0_proxy_holdout_design import (
    DEFAULT_JSON as T0_PROXY_DESIGN_JSON,
)
from vanguard.analysis.phase_t_t0_proxy_holdout_design import (
    MIN_HOLDOUT_RACES,
    PROMOTED_FULL_OOF,
    PROXY_END,
    PROXY_OOF_OUT,
    PROXY_START,
    PROXY_WINDOW_KEY,
    build_proxy_holdout_design_artifact,
)
from vanguard.analysis.phase_t_t6_q_asset_reconnect import (
    DEFAULT_EVAL_BT_JSON,
    PRESET_KEY_STANDARD,
    PROMOTED_OOF_ROOT,
    T_G6_SUBWINDOW_ROI_MIN,
    _collect_holdout_capital_constraint,
    _daily_profits_by_preset,
    _monthly_roi_from_bt_artifact,
    _write_pro_quint_oof,
    build_t6_policy_section,
    build_t6b_to_t6_handoff_section,
    evaluate_t_g6,
    run_t6_preflight,
)
from vanguard.analysis.phase_t_t6b_handoff_closure import PROMOTED_CANDIDATE_ID
from vanguard.analysis.pro_preset_quint_backtest_review import build_pro_quint_backtest_review_artifact
from vanguard.analysis.selection_bias_metrics import compute_selection_bias_metrics
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import PRO_PRESET_SLOTS, collect_unified_quad_run

logger = structlog.get_logger()

APPROACH = "phase_t_t6_proxy_q_asset_reconnect"
APPROACH_VERSION = "phase_t_t6_proxy_v2"

PRESET_KEY_CONSERVATIVE = "conservative"
DOCTRINE_REFERENCE_PRESETS: tuple[str, ...] = ("standard", "conservative")

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t6_proxy_q_asset_reconnect_20260608.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t6_proxy_q_asset_reconnect_20260608.md")
DEFAULT_PROXY_BT_JSON = Path("artifacts/monitoring/phase_t_t6_pro_quint_bt_holdout_proxy_gap_2024H1_20260608.json")
PROXY_SETTLEMENT_SUBDIR = DEFAULT_SETTLEMENT_DIR / "t6_holdout_proxy_gap_2024H1"

T6ProxyMode = Literal["design_only", "full"]


class PhaseT6ProxyArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    run_mode: str
    bt_status: str
    t0_proxy_design: dict[str, object]
    t6b_to_t6_handoff: dict[str, object]
    t6_proxy_policy: dict[str, object]
    proxy_holdout: dict[str, object]
    preflight: dict[str, object]
    eval_bt_reference: dict[str, object]
    proxy_holdout_bt: dict[str, object]
    monthly_roi_proxy: list[dict[str, object]]
    proxy_capital_constraint: list[dict[str, object]]
    t_g6_proxy: dict[str, object]
    release_c_formal_deferred: dict[str, object]
    proceed_proxy: bool
    notes: list[str]


def _monthly_roi_by_preset(monthly_roi: list[dict[str, object]], preset_key: str) -> list[dict[str, object]]:
    return [as_dict(row) for row in monthly_roi if as_dict(row).get("preset_key") == preset_key]


def _combined_roi_pct_from_artifact(holdout_artifact: dict[str, object], preset_key: str) -> float | None:
    lt = as_dict(holdout_artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") != preset_key:
            continue
        roi = as_float(block.get("roi"))
        if roi is not None:
            return roi * 100.0
    return None


def build_doctrine_reference_section(
    *,
    holdout_artifact: dict[str, object],
    monthly_roi: list[dict[str, object]],
) -> dict[str, object]:
    """T-30 ドクトリン参考: standard (BT overlay) と conservative を情報のみで並記する."""
    presets: list[dict[str, object]] = []
    for preset_key in DOCTRINE_REFERENCE_PRESETS:
        presets.append(
            {
                "key": preset_key,
                "combined_roi_pct": _combined_roi_pct_from_artifact(holdout_artifact, preset_key),
                "monthly": _monthly_roi_by_preset(monthly_roi, preset_key),
            }
        )
    return {
        "informational_only": True,
        "standard_bt_doctrine_policy": "apply_standard_bt_doctrine_policy",
        "note": (
            "Release C 採用判定の参考列。T-G6-proxy の proceed はブロックしない。"
            " standard は T-30 Core/Satellite/Research overlay 済み BT。"
        ),
        "presets": presets,
    }


def evaluate_t_g6_proxy(
    *,
    holdout_artifact: dict[str, object],
    monthly_roi: list[dict[str, object]],
    holdout_capital: list[dict[str, object]],
    selection_bias: dict[str, object],
    holdout_oof_ready: bool,
    proxy_bt_complete: bool,
) -> dict[str, object]:
    """T-G6-proxy 二段判定: pipeline (proceed 正本) + adoption_reference (正式 T-G6 型 · 参考)."""
    adoption_reference = evaluate_t_g6(
        holdout_artifact=holdout_artifact,
        monthly_roi=monthly_roi,
        holdout_capital=holdout_capital,
        selection_bias=selection_bias,
        holdout_oof_ready=holdout_oof_ready,
    )

    if not holdout_oof_ready:
        pipeline = {
            "verdict": "PENDING",
            "proceed": False,
            "checks": {"holdout_oof_ready": False, "proxy_bt_complete": proxy_bt_complete},
            "note": "proxy OOF 未準備 — パイプライン判定保留",
        }
        return {
            "gate_id": "T-G6-proxy",
            "verdict": pipeline["verdict"],
            "proceed": False,
            "formal_t_g6_deferred": True,
            "pipeline": pipeline,
            "adoption_reference": adoption_reference,
            "doctrine_reference": {"informational_only": True, "presets": []},
            "note": "proxy holdout。sealed_2026Q3 到着後に T-G6 正式を別途実施すること。",
        }

    adoption_checks = as_dict(adoption_reference.get("checks"))
    pipeline_checks = {
        "holdout_oof_ready": True,
        "proxy_bt_complete": proxy_bt_complete,
        "holdout_standard_no_bankruptcy": adoption_checks.get("holdout_standard_no_bankruptcy"),
        "holdout_capital_data_complete": adoption_checks.get("holdout_capital_data_complete"),
        "dsr_gte_0_80": adoption_checks.get("dsr_gte_0_80"),
        "pbo_lte_0_50": adoption_checks.get("pbo_lte_0_50"),
    }
    pipeline_ok = all(value is True for value in pipeline_checks.values())
    pipeline = {
        "verdict": "PASS" if pipeline_ok else "NG",
        "proceed": pipeline_ok,
        "checks": pipeline_checks,
        "note": "BT 完走 · 破産なし · DSR/PBO · 資本制約データ。ROI/月別は adoption_reference を参照。",
    }
    doctrine_reference = build_doctrine_reference_section(
        holdout_artifact=holdout_artifact,
        monthly_roi=monthly_roi,
    )

    return {
        "gate_id": "T-G6-proxy",
        "verdict": pipeline["verdict"],
        "proceed": pipeline_ok,
        "formal_t_g6_deferred": True,
        "pipeline": pipeline,
        "adoption_reference": adoption_reference,
        "doctrine_reference": doctrine_reference,
        "note": "proceed は pipeline 正本。adoption_reference は正式 T-G6 型の参考 NG/PASS。",
    }


def build_proxy_holdout_promoted_oof(
    *,
    full_oof_path: Path = PROMOTED_FULL_OOF,
    output_path: Path = PROXY_OOF_OUT,
    start: str = PROXY_START,
    end: str = PROXY_END,
) -> tuple[Path, dict[str, object]]:
    """proxy 窓 OOF を full CSV から切り出して pro_quint 用に書き出す."""
    if not full_oof_path.is_file():
        msg = f"promoted full OOF が無い: {full_oof_path}"
        raise FileNotFoundError(msg)

    frame = pd.read_csv(full_oof_path)
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    sliced = frame[(frame["race_date"] >= start_ts) & (frame["race_date"] <= end_ts)].copy()
    race_count = int(sliced["race_id"].nunique()) if not sliced.empty else 0
    dates = sliced["race_date"].dropna()
    coverage: dict[str, object] = {
        "holdout_race_count": race_count,
        "oof_date_min": str(dates.min().date()) if not dates.empty else None,
        "oof_date_max": str(dates.max().date()) if not dates.empty else None,
        "expected_window": f"{start} .. {end}",
        "holdout_oof_ready": race_count >= MIN_HOLDOUT_RACES,
    }
    if race_count < MIN_HOLDOUT_RACES:
        msg = f"proxy OOF レース不足: {race_count} < {MIN_HOLDOUT_RACES}"
        raise ValueError(msg)

    _write_pro_quint_oof(output_path, sliced)
    coverage["holdout_oof_path"] = str(output_path)
    return output_path, coverage


def _run_proxy_pro_quint_bt(
    *,
    window_paths: dict[str, Path],
    output_path: Path,
) -> dict[str, object]:
    supplements = resolve_settlement_supplements(
        window_to_path=window_paths,
        settlement_dir=PROXY_SETTLEMENT_SUBDIR,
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
        "standard_combined_roi_pct": std_roi * 100.0 if std_roi is not None else None,
        "window_keys": list(window_paths.keys()),
    }


def build_t6_proxy_policy_section() -> dict[str, object]:
    """T6-proxy 実施方針."""
    base = build_t6_policy_section(run_mode="full")
    base["release_scope"] = "T6_proxy_pipeline_validation"
    base["holdout_window"] = PROXY_WINDOW_KEY
    base["holdout_period"] = f"{PROXY_START} .. {PROXY_END}"
    base["release_c_gate"] = "T-G6-proxy"
    base["formal_t_g6_deferred"] = True
    base["formal_holdout_window"] = "sealed_2026Q3"
    base["note"] = (
        "T-G6-proxy は proxy holdout のみ。正式 Release C は sealed_2026Q3 + T-G6 を 2026 Q3 DB 到着後に実施。"
    )
    return base


def build_phase_t6_proxy_artifact(
    *,
    run_mode: T6ProxyMode = "full",
    skip_bt_if_exists: bool = False,
) -> PhaseT6ProxyArtifact:
    """T6-proxy artifact: design + proxy holdout BT + T-G6-proxy."""
    t0_design = build_proxy_holdout_design_artifact()
    if not t0_design.get("proceed_to_proxy_bt"):
        msg = f"T0-proxy 設計 NG: {t0_design.get('verdict')}"
        raise ValueError(msg)

    preflight = run_t6_preflight()
    handoff = build_t6b_to_t6_handoff_section()
    policy = build_t6_proxy_policy_section()

    holdout_path, holdout_coverage = build_proxy_holdout_promoted_oof()
    holdout_ready = bool(holdout_coverage.get("holdout_oof_ready"))

    eval_ref: dict[str, object] = {"skipped": True}
    if DEFAULT_EVAL_BT_JSON.is_file():
        payload = json.loads(DEFAULT_EVAL_BT_JSON.read_text(encoding="utf-8"))
        std_roi: float | None = None
        lt = as_dict(payload.get("longterm"))
        for row in as_list(lt.get("presets")):
            block = as_dict(row)
            if block.get("key") == PRESET_KEY_STANDARD:
                roi = block.get("roi")
                if isinstance(roi, (int, float)):
                    std_roi = float(roi)
        eval_ref = {
            "output_path": str(DEFAULT_EVAL_BT_JSON),
            "standard_combined_roi_pct": std_roi * 100.0 if std_roi is not None else None,
            "note": "T6 eval 参考 BT (採用根拠外 · T-G6-proxy にも不使用)",
        }

    proxy_bt: dict[str, object] = {"skipped": True}
    monthly_roi: list[dict[str, object]] = []
    proxy_capital: list[dict[str, object]] = []
    holdout_artifact: dict[str, object] = {}
    bt_status = "DESIGN_ONLY"

    if run_mode == "full" and preflight.get("ok") and holdout_ready:
        proxy_windows = {PROXY_WINDOW_KEY: holdout_path}
        if skip_bt_if_exists and DEFAULT_PROXY_BT_JSON.is_file():
            holdout_artifact = json.loads(DEFAULT_PROXY_BT_JSON.read_text(encoding="utf-8"))
            std_h: float | None = None
            lt_h = as_dict(holdout_artifact.get("longterm"))
            for row in as_list(lt_h.get("presets")):
                block = as_dict(row)
                if block.get("key") == PRESET_KEY_STANDARD:
                    roi = block.get("roi")
                    if isinstance(roi, (int, float)):
                        std_h = float(roi)
            proxy_bt = {
                "output_path": str(DEFAULT_PROXY_BT_JSON),
                "standard_combined_roi": std_h,
                "standard_combined_roi_pct": std_h * 100.0 if std_h is not None else None,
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
        selection_bias: dict[str, object] = {}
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
                logger.warning("t6_proxy_bias_slot_failed", preset=slot.key, error=str(exc))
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
    else:
        selection_bias = {}

    t_g6_proxy_raw = evaluate_t_g6_proxy(
        holdout_artifact=holdout_artifact,
        monthly_roi=monthly_roi,
        holdout_capital=proxy_capital,
        selection_bias=selection_bias,
        holdout_oof_ready=holdout_ready and run_mode == "full",
        proxy_bt_complete=bt_status == "PROXY_COMPLETE",
    )
    t_g6_proxy = {
        **t_g6_proxy_raw,
        "gate_id": "T-G6-proxy",
        "formal_t_g6_deferred": True,
    }
    adoption = as_dict(t_g6_proxy.get("adoption_reference"))
    pipeline = as_dict(t_g6_proxy.get("pipeline"))

    notes = [
        f"L1={PROMOTED_CANDIDATE_ID} · proxy holdout={PROXY_WINDOW_KEY}。",
        "T-G6-proxy proceed は pipeline 正本 (BT 完走 · DSR/PBO · 破産なし)。",
        "standard BT は apply_standard_bt_doctrine_policy (T-30 Core/Satellite/Research) 適用済み。",
        "正式 Release C は sealed_2026Q3 + T-G6 を維持。",
        "BT 正本: OOF static odds + DB settlement supplement (odds_anomaly 時系列なし)。",
        "本番 TOML / flag 変更なし。",
    ]
    if as_dict(proxy_bt).get("standard_combined_roi") is not None:
        roi = as_float(proxy_bt.get("standard_combined_roi"))
        notes.append(f"proxy holdout 標準 preset ROI (doctrine BT): {roi * 100.0:.1f}%。")
    adoption_verdict = adoption.get("verdict")
    if adoption_verdict is not None:
        notes.append(f"adoption_reference (正式 T-G6 型 · 参考): {adoption_verdict}。")

    return PhaseT6ProxyArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        run_mode=run_mode,
        bt_status=bt_status,
        t0_proxy_design={
            "verdict": t0_design.get("verdict"),
            "json_path": str(T0_PROXY_DESIGN_JSON),
            "overlap_ok": as_dict(t0_design.get("overlap_checks")).get("non_overlap_ok"),
        },
        t6b_to_t6_handoff=handoff,
        t6_proxy_policy=policy,
        proxy_holdout={
            "window_key": PROXY_WINDOW_KEY,
            "promoted_oof_root": str(PROMOTED_OOF_ROOT),
            **holdout_coverage,
        },
        preflight=preflight,
        eval_bt_reference=eval_ref,
        proxy_holdout_bt=proxy_bt,
        monthly_roi_proxy=monthly_roi,
        proxy_capital_constraint=proxy_capital,
        t_g6_proxy=t_g6_proxy,
        release_c_formal_deferred={
            "formal_window": "sealed_2026Q3",
            "formal_gate": "T-G6",
            "trigger": "2026 Q3 DB/OOF 到着後",
        },
        proceed_proxy=bool(pipeline.get("proceed")),
        notes=notes,
    )


def render_phase_t6_proxy_markdown(artifact: PhaseT6ProxyArtifact) -> str:
    """T6-proxy evidence Markdown."""
    t_g6 = as_dict(artifact.get("t_g6_proxy"))
    pipeline = as_dict(t_g6.get("pipeline"))
    adoption = as_dict(t_g6.get("adoption_reference"))
    doctrine = as_dict(t_g6.get("doctrine_reference"))
    proxy = as_dict(artifact.get("proxy_holdout"))
    proxy_bt = as_dict(artifact.get("proxy_holdout_bt"))
    pipeline_checks = as_dict(pipeline.get("checks"))
    adoption_checks = as_dict(adoption.get("checks"))
    adoption_metrics = as_dict(adoption.get("metrics"))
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

    proxy_roi_pct = as_float(proxy_bt.get("standard_combined_roi_pct"))
    if proxy_roi_pct is None:
        roi_raw = as_float(proxy_bt.get("standard_combined_roi"))
        proxy_roi_pct = roi_raw * 100.0 if roi_raw is not None else None
    proxy_roi_str = f"{proxy_roi_pct:.1f}%" if proxy_roi_pct is not None else "—"
    std_holdout_roi = adoption_metrics.get("standard_holdout_roi_pct")
    pipeline_verdict = pipeline.get("verdict", t_g6.get("verdict"))
    adoption_verdict = adoption.get("verdict", "—")

    doctrine_lines: list[str] = []
    for row in as_list(doctrine.get("presets")):
        block = as_dict(row)
        key = block.get("key")
        combined = block.get("combined_roi_pct")
        combined_str = f"{as_float(combined):.1f}%" if combined is not None else "—"
        doctrine_lines.append(f"| {key} | {combined_str} | 参考のみ |")

    return f"""# Phase T T6-proxy — proxy holdout Q 資産再接続 BT

- generated_at: `{artifact.get("generated_at")}`
- run_mode: **`{artifact.get("run_mode")}`**
- bt_status: **`{artifact.get("bt_status")}`**
- design: [`phase_t_t0_proxy_holdout_design_20260608.md`](./phase_t_t0_proxy_holdout_design_20260608.md)

## 0. Verdict

| 項目 | 結果 |
| --- | --- |
| **pipeline (proceed 正本)** | **{pipeline_verdict}** |
| **proceed (proxy)** | **{artifact.get("proceed_proxy")}** |
| **adoption_reference (参考)** | **{adoption_verdict}** |
| **proxy 窓** | **`{proxy.get("window_key")}`** |
| **標準 proxy ROI (doctrine BT)** | **{proxy_roi_str}** |

**要点**: T-G6-proxy の **proceed** はパイプライン検証のみ。**Release C 採否**は sealed_2026Q3 + **T-G6 正式**。

## 1. proxy holdout

| 項目 | 値 |
| --- | --- |
| 期間 | {proxy.get("expected_window", f"{PROXY_START} .. {PROXY_END}")} |
| レース数 | **{proxy.get("holdout_race_count")}** |
| OOF | `{proxy.get("holdout_oof_path")}` |

## 2. pipeline (proceed 正本)

| チェック | 結果 |
| --- | --- |
| OOF 準備完了 | {pipeline_checks.get("holdout_oof_ready")} |
| proxy BT 完走 | {pipeline_checks.get("proxy_bt_complete")} |
| 標準 破産なし | {pipeline_checks.get("holdout_standard_no_bankruptcy")} |
| 資本制約データ完備 | {pipeline_checks.get("holdout_capital_data_complete")} |
| DSR ≥ 0.80 | {pipeline_checks.get("dsr_gte_0_80")} |
| PBO ≤ 0.50 | {pipeline_checks.get("pbo_lte_0_50")} |

## 3. adoption_reference (正式 T-G6 型 · 参考)

- verdict: **{adoption_verdict}** (proxy proceed には不使用)
- 標準 holdout ROI: **{std_holdout_roi}%**
- DSR: **{adoption_metrics.get("deflated_sharpe_ratio")}** · PBO: **{adoption_metrics.get("pbo_cscv")}**

| チェック | 結果 |
| --- | --- |
| 標準 holdout ROI ≥ 100% | {adoption_checks.get("standard_holdout_roi_gte_100pct")} |
| 月別 ROI ≥ 90% | {adoption_checks.get("holdout_monthly_roi_gte_90pct")} |
| 標準破産なし | {adoption_checks.get("holdout_standard_no_bankruptcy")} |

### 月別 (標準 preset · doctrine BT)

| 月 | ROI | 判定 |
| --- | ---: | --- |
{_monthly_table(PRESET_KEY_STANDARD)}

## 4. doctrine_reference (参考列)

standard BT は `apply_standard_bt_doctrine_policy` 適用済み (T-30 Core/Satellite/Research)。

| preset | 合計 ROI | 扱い |
| --- | ---: | --- |
{chr(10).join(doctrine_lines) if doctrine_lines else "| — | — | — |"}

### 月別 (保守 preset · 参考)

| 月 | ROI | 判定 |
| --- | ---: | --- |
{_monthly_table(PRESET_KEY_CONSERVATIVE)}

## 5. 正式 Release C (据置)

- 窓: **sealed_2026Q3** · ゲート: **T-G6** · トリガ: 2026 Q3 DB/OOF 到着後

## 6. 注意

{note_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def write_phase_t6_proxy_evidence(
    artifact: PhaseT6ProxyArtifact,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseT6ProxyArtifact:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(dict(artifact), ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_phase_t6_proxy_markdown(artifact), encoding="utf-8")
    return artifact


def run_phase_t_t6_proxy_q_asset_reconnect(
    *,
    run_mode: T6ProxyMode = "full",
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    skip_bt_if_exists: bool = False,
    write_t0_design: bool = True,
) -> PhaseT6ProxyArtifact:
    """T6-proxy バッチ: 計画改定 evidence + proxy holdout BT + T-G6-proxy."""
    if write_t0_design:
        from vanguard.analysis.phase_t_t0_proxy_holdout_design import run_phase_t_t0_proxy_holdout_design

        run_phase_t_t0_proxy_holdout_design()

    artifact = build_phase_t6_proxy_artifact(run_mode=run_mode, skip_bt_if_exists=skip_bt_if_exists)
    write_phase_t6_proxy_evidence(artifact, json_path=json_path, md_path=md_path)
    logger.info(
        "phase_t_t6_proxy_complete",
        run_mode=run_mode,
        bt_status=artifact.get("bt_status"),
        pipeline_verdict=as_dict(as_dict(artifact.get("t_g6_proxy")).get("pipeline")).get("verdict"),
        adoption_reference_verdict=as_dict(as_dict(artifact.get("t_g6_proxy")).get("adoption_reference")).get(
            "verdict"
        ),
        proceed_proxy=artifact.get("proceed_proxy"),
        json_path=str(json_path),
    )
    return artifact
