"""Phase Q5: 資金制約 BT (pro_quint 五束)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.capital_constraint_simulator import (
    CapitalConstraintRules,
    compute_fixed_reference_drawdown,
    simulate_capital_constrained_tickets,
)
from vanguard.analysis.guide_backtest_metrics import INITIAL_CAPITAL_JPY
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    resolve_settlement_supplements,
)
from vanguard.analysis.phase_q3_execution_layer import Q2_ADOPTED_METHOD, resolve_q2_c8_window_paths
from vanguard.analysis.standard_v3_longterm_comparison import LongtermRunConfig
from vanguard.analysis.standard_v3_unified_comparison import PRO_PRESET_SLOTS, collect_unified_quad_run

logger = structlog.get_logger()

DEFAULT_JSON = Path("artifacts/monitoring/phase_q_q5_capital_constraint_20260604.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_q_q5_capital_constraint_20260604.md")

Q5_BASELINE_RULES = CapitalConstraintRules(
    initial_bankroll_jpy=100_000,
    min_stake_jpy=100,
    min_bankroll_jpy=100,
    allow_top_up=False,
    insufficient_balance_action="skip_race",
    daily_stop_loss_rate=None,
    daily_consecutive_loss_races=None,
)

Q5_OPTIONAL_GUARDS = CapitalConstraintRules(
    initial_bankroll_jpy=100_000,
    min_stake_jpy=100,
    min_bankroll_jpy=100,
    allow_top_up=False,
    insufficient_balance_action="skip_race",
    daily_stop_loss_rate=-0.30,
    daily_consecutive_loss_races=5,
)

PRESET_KEYS: tuple[str, ...] = tuple(slot.key for slot in PRO_PRESET_SLOTS)


class PhaseQ5Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    rules_baseline: dict[str, object]
    rules_optional_guards: dict[str, object]
    oof_windows: dict[str, str]
    presets: list[dict[str, object]]
    optional_guard_presets: list[dict[str, object]]
    bankruptcy_summary: dict[str, object]
    notes: list[str]


def _collect_pro_quint_purchased() -> dict[str, object]:
    """c8 OOF 固定 · pro_quint 五束の購入フレームを収集する."""
    window_paths = resolve_q2_c8_window_paths()
    supplements = resolve_settlement_supplements(
        window_to_path=window_paths,
        settlement_dir=DEFAULT_SETTLEMENT_DIR / "q2_calibrated",
        export_missing=True,
    )
    cfg = LongtermRunConfig(params_toml=DEFAULT_PARAMS_TOML, normalize_budget_jpy=3000)
    run = collect_unified_quad_run(
        window_to_path=window_paths,
        params_toml=DEFAULT_PARAMS_TOML,
        settlement_supplements=supplements,
        config=cfg,
        slots=PRO_PRESET_SLOTS,
    )
    return {
        "window_paths": window_paths,
        "purchased_by_key": run.purchased_frames,
    }


def _analyze_preset(
    *,
    preset_key: str,
    label: str,
    tickets,
    rules: CapitalConstraintRules,
) -> dict[str, object]:
    fixed_dd = compute_fixed_reference_drawdown(tickets, initial_capital=INITIAL_CAPITAL_JPY)
    constrained = simulate_capital_constrained_tickets(tickets, rules=rules)
    return {
        "key": preset_key,
        "label": label,
        "fixed_reference_max_drawdown": fixed_dd,
        "constrained": constrained,
        "delta_max_drawdown": (
            as_float(constrained.get("max_drawdown_ratio")) - fixed_dd if constrained.get("available") else None
        ),
    }


def build_phase_q5_artifact(*, collected: dict[str, object] | None = None) -> PhaseQ5Artifact:
    """Q5 資金制約 BT artifact を構築する."""
    if collected is None:
        collected = _collect_pro_quint_purchased()
    purchased_by_key_raw = collected.get("purchased_by_key")
    if not isinstance(purchased_by_key_raw, dict):
        msg = "purchased_by_key が無い"
        raise ValueError(msg)
    purchased_by_key: dict[str, pd.DataFrame] = {
        str(key): frame for key, frame in purchased_by_key_raw.items() if isinstance(frame, pd.DataFrame)
    }

    slot_labels = {slot.key: slot.label for slot in PRO_PRESET_SLOTS}
    presets_out: list[dict[str, object]] = []
    optional_out: list[dict[str, object]] = []

    for slot in PRO_PRESET_SLOTS:
        tickets = purchased_by_key.get(slot.key)
        if tickets is None:
            continue
        presets_out.append(
            _analyze_preset(
                preset_key=slot.key,
                label=slot_labels.get(slot.key, slot.key),
                tickets=tickets,
                rules=Q5_BASELINE_RULES,
            )
        )
        optional_out.append(
            _analyze_preset(
                preset_key=slot.key,
                label=slot_labels.get(slot.key, slot.key),
                tickets=tickets,
                rules=Q5_OPTIONAL_GUARDS,
            )
        )

    bankrupt_keys = [
        str(row.get("key")) for row in presets_out if as_dict(row.get("constrained")).get("bankrupt") is True
    ]
    window_paths = collected.get("window_paths")
    oof_windows: dict[str, str] = (
        {str(k): str(v) for k, v in window_paths.items()} if isinstance(window_paths, dict) else {}
    )

    return cast(
        PhaseQ5Artifact,
        {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "approach": "phase_q5_capital_constraint",
            "rules_baseline": {
                "description": "追加入金なし · 残高不足時はレース単位で購入停止 · 破産=残高<100円",
                **_rules_dict(Q5_BASELINE_RULES),
            },
            "rules_optional_guards": {
                "description": "sensitivity のみ · 日次損失率 -30% または連敗 5 レースで当日停止",
                **_rules_dict(Q5_OPTIONAL_GUARDS),
                "adopted_for_g_q6": False,
            },
            "oof_windows": oof_windows,
            "presets": presets_out,
            "optional_guard_presets": optional_out,
            "bankruptcy_summary": {
                "any_bankrupt": bool(bankrupt_keys),
                "bankrupt_preset_keys": bankrupt_keys,
                "g_q6_precheck_no_bankruptcy": not bool(bankrupt_keys),
            },
            "notes": [
                "L1=c8 固定 · L4=Q4 プロファイル · eval 窓のみ",
                "fixed_reference_max_drawdown は 10 万円起点・無制約累積 (現行 BT 方式)",
                "eval 窓 ROI は採用根拠にしない (Q6 holdout 待ち)",
            ],
        },
    )


def render_phase_q5_markdown(artifact: PhaseQ5Artifact) -> str:
    """Phase Q5 evidence Markdown."""
    rules = as_dict(artifact.get("rules_baseline"))
    optional = as_dict(artifact.get("rules_optional_guards"))
    summary = as_dict(artifact.get("bankruptcy_summary"))

    lines = [
        "# Phase Q Q5 — 資金制約 BT",
        "",
        f"- generated_at: `{artifact.get('generated_at')}`",
        f"- OOF: c8 LOO 校正 ({Q2_ADOPTED_METHOD})",
        "",
        "## 1. ルール (baseline · G-Q6 前提)",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| 初期資金 | {rules.get('initial_bankroll_jpy')} 円 |",
        f"| 追加入金 | {'禁止' if rules.get('allow_top_up') is False else '可'} |",
        "| 残高不足 | レース購入額 > 残高 → **そのレース見送り** |",
        f"| 破産定義 | 残高 < {rules.get('min_bankroll_jpy')} 円 → 以降停止 |",
        f"| 日次損失上限 | {_fmt_optional(rules.get('daily_stop_loss_rate'))} |",
        f"| 連敗停止 | {_fmt_optional(rules.get('daily_consecutive_loss_races'))} |",
        "",
        "## 2. optional guards (sensitivity · 未採用)",
        "",
        f"- {optional.get('description')}",
        f"- adopted_for_g_q6: **{optional.get('adopted_for_g_q6')}**",
        "",
        "## 3. 五束比較 (fixed 10万 DD vs 資金制約)",
        "",
        "| プリセット | fixed Max DD | constrained Max DD | 最小残高 | 期末残高 | 破産 | 不足見送りレース |",
        "| --- | ---: | ---: | ---: | ---: | --- | ---: |",
    ]

    for row in as_list(artifact.get("presets")):
        block = as_dict(row)
        c = as_dict(block.get("constrained"))
        lines.append(
            f"| {block.get('label')} | {_pct_ratio(block.get('fixed_reference_max_drawdown'))} | "
            f"{_pct_ratio(c.get('max_drawdown_ratio'))} | {c.get('min_equity_jpy')} | "
            f"{c.get('final_bankroll_jpy')} | {'Yes' if c.get('bankrupt') else 'No'} | "
            f"{c.get('n_races_skipped_insufficient')} |"
        )

    lines.extend(
        [
            "",
            "## 4. 破綻サマリ",
            "",
            f"- any_bankrupt: **{summary.get('any_bankrupt')}**",
            f"- bankrupt_presets: `{summary.get('bankrupt_preset_keys')}`",
            f"- G-Q6 precheck (no_bankruptcy): **{summary.get('g_q6_precheck_no_bankruptcy')}**",
            "",
            "## 5. 再現",
            "",
            "```bash",
            "uv run task analysis:run-phase-q5-capital-batch",
            "```",
        ]
    )
    for note in artifact.get("notes") or []:
        lines.append(f"- {note}")
    return "\n".join(lines) + "\n"


def run_phase_q5_capital_batch(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseQ5Artifact:
    """Q5 バッチ: 五束資金制約 BT · evidence 出力."""
    artifact = build_phase_q5_artifact()
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_phase_q5_markdown(artifact), encoding="utf-8")
    summary = as_dict(artifact.get("bankruptcy_summary"))
    logger.info(
        "phase_q5_batch_complete",
        any_bankrupt=summary.get("any_bankrupt"),
        json=str(json_path),
    )
    return artifact


def _rules_dict(rules: CapitalConstraintRules) -> dict[str, object]:
    return {
        "initial_bankroll_jpy": rules.initial_bankroll_jpy,
        "min_stake_jpy": rules.min_stake_jpy,
        "min_bankroll_jpy": rules.min_bankroll_jpy,
        "allow_top_up": rules.allow_top_up,
        "insufficient_balance_action": rules.insufficient_balance_action,
        "daily_stop_loss_rate": rules.daily_stop_loss_rate,
        "daily_consecutive_loss_races": rules.daily_consecutive_loss_races,
    }


def _fmt_optional(value: object) -> str:
    return "なし" if value is None else str(value)


def _pct_ratio(value: object) -> str:
    if not isinstance(value, (int, float)):
        return "—"
    return f"{float(value) * 100:.2f}%"
