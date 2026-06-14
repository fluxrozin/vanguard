"""PG-5: shadow pilot 封印窓 · DSR/PBSR 評価."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.five_presets_performance_audit import PERFORMANCE_TEST_END
from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.selection_bias_metrics import compute_selection_bias_metrics
from vanguard.analysis.stage1_deploy_fpa012_postpurchase_gates_audit import apply_postpurchase_gates_to_frames
from vanguard.analysis.stage1_deploy_fpa013_combined_remediation_audit import (
    DEFAULT_JOINT_GATES_OPTUNA_JSON,
    DEFAULT_JOINT_GATES_TRIAL_NUMBER,
    resolve_combined_cache_paths,
)
from vanguard.analysis.stage1_deploy_fpa014_pg9_standard_redesign_audit import (
    DEFAULT_PG9_OPTUNA_JSON,
    DEFAULT_PG9_TRIAL_NUMBER,
    PG9_STANDARD_CACHE_FILENAME,
    load_pg9_trial_bundle,
)
from vanguard.analysis.stage1_deploy_postpurchase_gate_optuna import (
    PRESET_LABELS,
    PresetGateConfig,
    PresetKey,
    _find_trial_record,
    gate_config_from_trial_params,
    load_triple_preset_purchased_cache,
)
from vanguard.analysis.stage1_deploy_q3_condition_analysis import (
    _aggregate_purchased_slice,
    _filter_purchased_by_dates,
)
from vanguard.analysis.stage1_deploy_standard_redesign_optuna import _IDENTITY_GATE

logger = structlog.get_logger()

DEFAULT_MANIFEST_PATH = Path("artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json")
DEFAULT_OUTPUT_ROOT = Path("artifacts/monitoring/stage1_deploy_pg5_sealed_dsr_pbsr")
DEFAULT_PG9_CACHE_ROOT = Path(
    "artifacts/monitoring/stage1_deploy_fpa014_pg9_standard_redesign_audit/pg9_purchased_cache"
)
DEFAULT_COMBINED_CACHE_ROOT = Path(
    "artifacts/monitoring/stage1_deploy_fpa013_combined_remediation_audit/combined_remediation_purchased_cache"
)
DEFAULT_PG7_OPTUNA_JSON = Path(
    "artifacts/monitoring/stage1_deploy_defensive_decouple/pg7_defensive_decouple_optuna.json"
)

PG5_SEALED_WINDOW_U4 = ("2026-05-01", "2026-06-07")
PG5_SEALED_WINDOW_Q1 = ("2026-01-01", "2026-03-31")
SEALED_ROI_MIN_PCT = 90.0
SEALED_PROFIT_MIN_JPY = -80_000
SEALED_MIN_BETS = 5
PBO_PASS_MAX = 0.50
DSR_PASS_MIN = 0.0

Pg5Verdict = Literal["PASS", "FAIL", "PARTIAL"]


class Pg5SealedPresetRow(TypedDict, total=False):
    preset_key: str
    ui_label: str
    window_id: str
    window_start: str
    window_end: str
    recovery_rate_pct: float
    total_profit_jpy: int
    n_bets: int
    n_races: int
    passes_sealed_gate: bool


class Pg5SelectionBiasRow(TypedDict, total=False):
    preset_key: str
    ui_label: str
    n_trials: int
    n_observations: int
    deflated_sharpe_ratio: float
    pbo_cscv: float
    pbo_warning: bool
    passes_dsr: bool
    passes_pbo: bool


def format_pg5_command(*, manifest_path: Path = DEFAULT_MANIFEST_PATH) -> str:
    """PG-5 評価の再現コマンド正本を返す."""
    return f"uv run task analysis:stage1-deploy-pg5-sealed-dsr-pbsr -- --manifest-path {manifest_path}"


def load_optuna_n_trials(json_path: Path) -> int:
    """Optuna 成果物 JSON から試行数 n_trials を読み込む."""
    if not json_path.is_file():
        msg = f"Optuna JSON が無い: {json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    n_trials = payload.get("n_trials")
    if isinstance(n_trials, int) and n_trials > 0:
        return n_trials
    summaries = payload.get("trial_summaries")
    if isinstance(summaries, list) and summaries:
        return len(summaries)
    msg = f"n_trials を解決できない: {json_path}"
    raise ValueError(msg)


def load_joint_trial_gate_configs(
    json_path: Path,
    trial_number: int,
) -> dict[PresetKey, PresetGateConfig]:
    """joint Optuna trial から 3 系ゲート設定を復元する."""
    if not json_path.is_file():
        msg = f"joint Optuna JSON が無い: {json_path}"
        raise FileNotFoundError(msg)
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    record = _find_trial_record(payload, trial_number)
    raw_params = record.get("params")
    if not isinstance(raw_params, dict):
        msg = f"trial #{trial_number} に params が無い: {json_path}"
        raise ValueError(msg)
    params: dict[str, Any] = raw_params
    return {
        "standard": gate_config_from_trial_params(params, "standard"),
        "focus": gate_config_from_trial_params(params, "focus"),
        "defensive": gate_config_from_trial_params(params, "defensive"),
    }


def load_shadow_pilot_bundle(
    *,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    pg9_cache_root: Path = DEFAULT_PG9_CACHE_ROOT,
    combined_cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
    pg9_optuna_json: Path = DEFAULT_PG9_OPTUNA_JSON,
    pg9_trial_number: int = DEFAULT_PG9_TRIAL_NUMBER,
    joint_gates_json: Path = DEFAULT_JOINT_GATES_OPTUNA_JSON,
    joint_gates_trial: int = DEFAULT_JOINT_GATES_TRIAL_NUMBER,
) -> tuple[dict[PresetKey, pd.DataFrame], dict[PresetKey, PresetGateConfig], dict[str, Any]]:
    """shadow pilot manifest に沿って 3 系購入行とゲート設定を読み込む."""
    if not manifest_path.is_file():
        msg = f"shadow pilot manifest が無い: {manifest_path}"
        raise FileNotFoundError(msg)

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    _, standard_gate, pg9_meta = load_pg9_trial_bundle(pg9_optuna_json, trial_number=pg9_trial_number)

    standard_cache = pg9_cache_root / PG9_STANDARD_CACHE_FILENAME
    if not standard_cache.is_file():
        msg = f"PG-9 標準購入 CSV が無い: {standard_cache}"
        raise FileNotFoundError(msg)

    combined_paths = resolve_combined_cache_paths(combined_cache_root)
    combined = load_triple_preset_purchased_cache(combined_paths)
    standard_raw = pd.read_csv(standard_cache)

    joint_gates = load_joint_trial_gate_configs(joint_gates_json, joint_gates_trial)
    gate_configs: dict[PresetKey, PresetGateConfig] = {
        "standard": standard_gate,
        "focus": joint_gates["focus"],
        "defensive": _IDENTITY_GATE,
    }
    purchased: dict[PresetKey, pd.DataFrame] = {
        "standard": standard_raw,
        "focus": combined["focus"],
        "defensive": combined["defensive"],
    }
    meta = {
        "manifest_path": str(manifest_path),
        "pg9_meta": pg9_meta,
        "pg9_trial_number": pg9_trial_number,
        "joint_gates_trial": joint_gates_trial,
        "presets": manifest.get("presets", {}),
    }
    return purchased, gate_configs, meta


def evaluate_sealed_window_row(
    gated: pd.DataFrame,
    *,
    preset_key: PresetKey,
    window_id: str,
    start: str,
    end: str,
) -> Pg5SealedPresetRow:
    """1 プリセット · 1 封印窓の指標行を返す."""
    subset = _filter_purchased_by_dates(gated, start=start, end=end)
    summary = _aggregate_purchased_slice(subset)
    roi = as_float(summary.get("recovery_rate_pct")) or 0.0
    profit = as_int(summary.get("total_profit_jpy")) or 0
    n_bets = as_int(summary.get("n_bets")) or 0
    n_races = as_int(summary.get("n_races")) or 0
    passes = roi >= SEALED_ROI_MIN_PCT and profit >= SEALED_PROFIT_MIN_JPY and n_bets >= SEALED_MIN_BETS
    return {
        "preset_key": preset_key,
        "ui_label": PRESET_LABELS.get(preset_key, preset_key),
        "window_id": window_id,
        "window_start": start,
        "window_end": end,
        "recovery_rate_pct": roi,
        "total_profit_jpy": profit,
        "n_bets": n_bets,
        "n_races": n_races,
        "passes_sealed_gate": passes,
    }


def evaluate_sealed_windows(
    gated_frames: dict[str, pd.DataFrame],
) -> list[Pg5SealedPresetRow]:
    """3 系 x 封印窓の指標を返す."""
    windows = (
        ("u4_sealed_test", *PG5_SEALED_WINDOW_U4),
        ("q2026_q1_diagnostic", *PG5_SEALED_WINDOW_Q1),
    )
    rows: list[Pg5SealedPresetRow] = []
    for preset_key in ("standard", "focus", "defensive"):
        gated = gated_frames[preset_key]
        for window_id, start, end in windows:
            rows.append(
                evaluate_sealed_window_row(
                    gated,
                    preset_key=preset_key,
                    window_id=window_id,
                    start=start,
                    end=end,
                )
            )
    return rows


def _daily_profits_in_window(
    gated: pd.DataFrame,
    *,
    start: str,
    end: str,
) -> pd.Series:
    subset = _filter_purchased_by_dates(gated, start=start, end=end)
    if subset.empty or "race_date" not in subset.columns or "profit" not in subset.columns:
        return pd.Series(dtype=float)
    daily = subset.groupby("race_date", observed=True)["profit"].sum().sort_index()
    return pd.to_numeric(daily, errors="coerce").fillna(0.0)


def evaluate_selection_bias_per_lane(
    gated_frames: dict[str, pd.DataFrame],
    *,
    n_trials_by_preset: dict[PresetKey, int],
    window_start: str,
    window_end: str,
) -> list[Pg5SelectionBiasRow]:
    """eval 窓内日次損益から lane 別 DSR/PBSR を算出する."""
    rows: list[Pg5SelectionBiasRow] = []
    for preset_key in ("standard", "focus", "defensive"):
        daily = _daily_profits_in_window(
            gated_frames[preset_key],
            start=window_start,
            end=PERFORMANCE_TEST_END,
        )
        bias = compute_selection_bias_metrics(
            {preset_key: daily},
            n_trials=n_trials_by_preset[preset_key],
        )
        dsr = float(bias.get("deflated_sharpe_ratio", 0.0))
        pbo = float(bias.get("pbo_cscv", 1.0))
        rows.append(
            {
                "preset_key": preset_key,
                "ui_label": PRESET_LABELS.get(preset_key, preset_key),
                "n_trials": int(bias.get("n_trials", n_trials_by_preset[preset_key])),
                "n_observations": int(bias.get("n_observations", 0)),
                "deflated_sharpe_ratio": dsr,
                "pbo_cscv": pbo,
                "pbo_warning": bool(bias.get("pbo_warning", True)),
                "passes_dsr": dsr > DSR_PASS_MIN,
                "passes_pbo": pbo < PBO_PASS_MAX,
            }
        )
    return rows


def assess_pg5_verdict(
    sealed_rows: list[dict[str, Any]],
    bias_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """PG-5 総合判定を返す."""
    primary = [r for r in sealed_rows if r.get("window_id") == "u4_sealed_test"]
    primary_pass = all(bool(r.get("passes_sealed_gate")) for r in primary)
    bias_pass = all(bool(r.get("passes_dsr")) and bool(r.get("passes_pbo")) for r in bias_rows)
    pbo_warn = any(bool(r.get("pbo_warning")) for r in bias_rows)

    if primary_pass and bias_pass:
        verdict: Pg5Verdict = "PASS"
    elif primary_pass or bias_pass:
        verdict = "PARTIAL"
    else:
        verdict = "FAIL"

    tier_upgrade_eligible = verdict == "PASS"
    return {
        "verdict": verdict,
        "primary_sealed_all_pass": primary_pass,
        "selection_bias_all_pass": bias_pass,
        "pbo_warning_any": pbo_warn,
        "tier_upgrade_eligible": tier_upgrade_eligible,
        "note": ("Tier 昇格は PG-5 PASS に加え §0.6 ゴール充足が必要。本番 TOML 自動反映は禁止。"),
    }


def write_pg5_evidence_md(
    *,
    output_path: Path,
    manifest_meta: dict[str, Any],
    sealed_rows: list[Pg5SealedPresetRow],
    bias_rows: list[Pg5SelectionBiasRow],
    assessment: dict[str, Any],
    json_path: Path,
) -> Path:
    """PG-5 evidence Markdown を書き出す."""
    sealed_ok = "✅" if assessment["primary_sealed_all_pass"] else "❌"
    bias_ok = "✅" if assessment["selection_bias_all_pass"] else "❌"
    lines = [
        "# Stage1 deploy PG-5 — 封印窓 · DSR/PBSR — shadow pilot",
        "",
        f"- generated_at: `{datetime.now(tz=UTC).isoformat()}`",
        f"- manifest: `{manifest_meta.get('manifest_path')}`",
        f"- JSON 正本: `{json_path}`",
        "",
        "## 要点",
        "",
        f"- **判定**: **{assessment['verdict']}** — 封印窓(U4)={sealed_ok} · DSR/PBSR={bias_ok}",
        f"- **Tier 昇格 eligible**: **{assessment['tier_upgrade_eligible']}**",
        "- **本番 TOML 変更**: **なし**",
        "",
        "## 1. 封印窓 (U4: 2026-05-01〜2026-06-07)",
        "",
        "| プリセット | ROI% | 純利益(円) | 購入 | 判定 |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for row in sealed_rows:
        if row.get("window_id") != "u4_sealed_test":
            continue
        mark = "PASS" if row.get("passes_sealed_gate") else "FAIL"
        lines.append(
            f"| {row.get('ui_label')} | {float(row.get('recovery_rate_pct', 0.0)):.2f} | "
            f"{int(row.get('total_profit_jpy', 0))} | {int(row.get('n_bets', 0))} | {mark} |"
        )
    lines.extend(
        [
            "",
            "## 2. 診断窓 (2026 Q1 · Optuna 汚染あり)",
            "",
            "| プリセット | ROI% | 純利益(円) | 購入 | 判定 |",
            "| --- | ---: | ---: | ---: | --- |",
        ]
    )
    for row in sealed_rows:
        if row.get("window_id") != "q2026_q1_diagnostic":
            continue
        mark = "PASS" if row.get("passes_sealed_gate") else "FAIL"
        lines.append(
            f"| {row.get('ui_label')} | {float(row.get('recovery_rate_pct', 0.0)):.2f} | "
            f"{int(row.get('total_profit_jpy', 0))} | {int(row.get('n_bets', 0))} | {mark} |"
        )
    lines.extend(
        [
            "",
            "## 3. DSR / PBSR (lane 別 · eval 窓日次損益)",
            "",
            "| プリセット | n_trials | DSR | PBSR | 警告 | 判定 |",
            "| --- | ---: | ---: | ---: | --- | --- |",
        ]
    )
    for row in bias_rows:
        warn = "⚠" if row.get("pbo_warning") else "—"
        lane_pass = bool(row.get("passes_dsr")) and bool(row.get("passes_pbo"))
        lines.append(
            f"| {row.get('ui_label')} | {int(row.get('n_trials', 0))} | "
            f"{float(row.get('deflated_sharpe_ratio', 0.0)):.3f} | "
            f"{float(row.get('pbo_cscv', 1.0)):.3f} | {warn} | "
            f"{'PASS' if lane_pass else 'FAIL'} |"
        )
    lines.extend(
        [
            "",
            "## 4. 再現",
            "",
            "```bash",
            format_pg5_command(),
            "```",
            "",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def run_stage1_deploy_pg5_evaluation(
    *,
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    pg9_cache_root: Path = DEFAULT_PG9_CACHE_ROOT,
    combined_cache_root: Path = DEFAULT_COMBINED_CACHE_ROOT,
    pg9_optuna_json: Path = DEFAULT_PG9_OPTUNA_JSON,
    pg9_trial_number: int = DEFAULT_PG9_TRIAL_NUMBER,
    joint_gates_json: Path = DEFAULT_JOINT_GATES_OPTUNA_JSON,
    joint_gates_trial: int = DEFAULT_JOINT_GATES_TRIAL_NUMBER,
    pg7_optuna_json: Path = DEFAULT_PG7_OPTUNA_JSON,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    evidence_md_path: Path | None = None,
) -> dict[str, Any]:
    """PG-5: shadow pilot の封印窓 · DSR/PBSR 評価を実行する."""
    purchased, gate_configs, meta = load_shadow_pilot_bundle(
        manifest_path=manifest_path,
        pg9_cache_root=pg9_cache_root,
        combined_cache_root=combined_cache_root,
        pg9_optuna_json=pg9_optuna_json,
        pg9_trial_number=pg9_trial_number,
        joint_gates_json=joint_gates_json,
        joint_gates_trial=joint_gates_trial,
    )
    gated_frames = apply_postpurchase_gates_to_frames(purchased, gate_configs)
    sealed_rows = evaluate_sealed_windows(gated_frames)

    n_trials_by_preset: dict[PresetKey, int] = {
        "standard": load_optuna_n_trials(pg9_optuna_json),
        "focus": load_optuna_n_trials(joint_gates_json),
        "defensive": load_optuna_n_trials(pg7_optuna_json) if pg7_optuna_json.is_file() else 50,
    }
    bias_rows = evaluate_selection_bias_per_lane(
        gated_frames,
        n_trials_by_preset=n_trials_by_preset,
        window_start=PG5_SEALED_WINDOW_U4[0],
        window_end=PG5_SEALED_WINDOW_U4[1],
    )
    assessment = assess_pg5_verdict(
        cast(list[dict[str, Any]], sealed_rows),
        cast(list[dict[str, Any]], bias_rows),
    )

    output_root.mkdir(parents=True, exist_ok=True)
    result: dict[str, Any] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "method": "stage1_deploy_pg5_sealed_dsr_pbsr",
        "manifest_path": str(manifest_path),
        "pilot_meta": meta,
        "sealed_windows": {
            "primary": {"id": "u4_sealed_test", "start": PG5_SEALED_WINDOW_U4[0], "end": PG5_SEALED_WINDOW_U4[1]},
            "diagnostic": {
                "id": "q2026_q1_diagnostic",
                "start": PG5_SEALED_WINDOW_Q1[0],
                "end": PG5_SEALED_WINDOW_Q1[1],
                "note": "year_2026_ytd 目的関数に含まれるため診断専用",
            },
        },
        "gate_configs": {k: v.to_dict() for k, v in gate_configs.items()},
        "sealed_rows": sealed_rows,
        "selection_bias_rows": bias_rows,
        "n_trials_by_preset": n_trials_by_preset,
        "assessment": assessment,
        "production_toml_auto_apply": False,
        "reproduction": format_pg5_command(manifest_path=manifest_path),
    }
    json_path = output_root / "stage1_deploy_pg5_sealed_dsr_pbsr.json"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    result["json_path"] = str(json_path)

    md_path = evidence_md_path or Path("docs/analysis/evidence/stage1_deploy_pg5_sealed_dsr_pbsr_20260615.md")
    write_pg5_evidence_md(
        output_path=md_path,
        manifest_meta=meta,
        sealed_rows=sealed_rows,
        bias_rows=bias_rows,
        assessment=assessment,
        json_path=json_path,
    )
    result["evidence_md_path"] = str(md_path)
    logger.info(
        "pg5_evaluation_complete",
        verdict=assessment["verdict"],
        json_path=str(json_path),
        evidence=str(md_path),
    )
    return result
