"""Phase R5-final 実行準備: 非適応的総括 · 監査 · NG 時分岐."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.performance_dashboard_preset_backtest import DEFAULT_PARAMS_TOML
from vanguard.analysis.phase_q5_capital_constraint import Q5_BASELINE_RULES
from vanguard.analysis.phase_r0_new_holdout_seal import HOLDOUT_OOF_SLICE_OUT, SEALED_WINDOW_KEY
from vanguard.analysis.phase_r5_q_asset_reconnect import (
    DEFAULT_HOLDOUT_BT_JSON,
    R4_REJECTED_METHODS,
    R5_L1_METHOD,
    R5_L1_Q2_EQUIVALENT,
    _holdout_coverage_meta,
)
from vanguard.analysis.phase_r5_q_asset_reconnect import (
    DEFAULT_JSON as PRECHECK_JSON,
)

logger = structlog.get_logger()

APPROACH = "phase_r5_final_readiness"
APPROACH_VERSION = "phase_r5_final_readiness_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_r_r5_final_readiness_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_r_r5_final_readiness_20260605.md")

DEFAULT_JSON_FINAL = Path("artifacts/monitoring/phase_r_r5_q_asset_reconnect_final_20260605.json")
DEFAULT_MD_FINAL = Path("docs/analysis/evidence/phase_r_r5_q_asset_reconnect_final_20260605.md")

PRECHECK_VERDICT_LOCKED = "NG"
PRECHECK_PROCEED_PROVISIONAL_LOCKED = False

R5_FINAL_ARTIFACT_SCHEMA_KEYS: tuple[str, ...] = (
    "generated_at",
    "approach",
    "approach_version",
    "run_mode",
    "r4_to_r5_handoff",
    "r5_policy",
    "sealed_holdout",
    "eval_bt",
    "holdout_bt",
    "monthly_roi_holdout",
    "holdout_capital_constraint",
    "selection_bias_eval",
    "g_q4_structure_eval",
    "g_r5",
    "proceed",
    "proceed_provisional",
    "formal_proceed",
    "notes",
)


class PhaseR5FinalReadinessArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    precheck_verdict_locked: dict[str, object]
    r5_final_output_contract: dict[str, object]
    bankruptcy_definition: dict[str, object]
    production_unchanged_check: dict[str, object]
    phase_r_close_branch: dict[str, object]
    forbidden_adaptive_actions: list[str]
    preflight_r5_final: dict[str, object]
    capital_constraint_reproducibility: dict[str, object]
    results_history_final_template: str
    notes: list[str]


def load_precheck_artifact(*, json_path: Path = PRECHECK_JSON) -> dict[str, object]:
    """R5-precheck JSON 正本を読み込む."""
    if not json_path.is_file():
        msg = f"R5-precheck 正本が無い: {json_path}"
        raise FileNotFoundError(msg)
    return cast(dict[str, object], json.loads(json_path.read_text(encoding="utf-8")))


def build_precheck_verdict_locked_section(*, precheck: dict[str, object]) -> dict[str, object]:
    """合議で固定した R5-precheck 判定 (結果に合わせた再解釈禁止)."""
    g_r5 = as_dict(precheck.get("g_r5"))
    metrics = as_dict(g_r5.get("metrics"))
    checks = as_dict(g_r5.get("checks"))
    monthly_failures = as_list(metrics.get("monthly_failures"))
    april_roi: float | None = None
    for row in monthly_failures:
        block = as_dict(row)
        if block.get("month") == "2026-04":
            april_roi = as_float(block.get("roi_pct"))

    return {
        "verdict": PRECHECK_VERDICT_LOCKED,
        "severity": "provisional_ng_near_red",
        "proceed_provisional": PRECHECK_PROCEED_PROVISIONAL_LOCKED,
        "proceed_formal": False,
        "adoption_expectation": "low_until_r5_final",
        "critical_findings": [
            "標準 holdout ROI 96.3% — 100% 閾値未達",
            "4 月単月 ROI 87.3% — 月別 90% ゲート未達 (5 月回復だけでは不十分)",
            "標準プリセット資金制約破産あり — R-G5 必須条件違反",
            "DSR 0.61 — 0.80 閾値未達",
        ],
        "metrics_snapshot": {
            "standard_holdout_roi_pct": metrics.get("standard_holdout_roi_pct"),
            "april_roi_pct": april_roi,
            "dsr": metrics.get("deflated_sharpe_ratio"),
            "pbo_cscv": metrics.get("pbo_cscv"),
            "holdout_standard_no_bankruptcy": checks.get("holdout_standard_no_bankruptcy"),
        },
        "policy": "precheck NG は固定。6 月 OOF 到着後も判定方針 (c8_baseline · 非適応) は変えない。",
    }


def build_r5_final_output_contract() -> dict[str, object]:
    """R5-final 出力パス · JSON schema 固定."""
    return {
        "run_command": "uv run task analysis:run-phase-r5-q-asset-reconnect -- --run-mode final",
        "json_path": str(DEFAULT_JSON_FINAL),
        "md_path": str(DEFAULT_MD_FINAL),
        "run_mode": "final",
        "schema_keys": list(R5_FINAL_ARTIFACT_SCHEMA_KEYS),
        "precheck_reference": str(PRECHECK_JSON),
        "holdout_window_only": SEALED_WINDOW_KEY,
        "l1_method": R5_L1_METHOD,
        "l1_q2_equivalent": R5_L1_Q2_EQUIVALENT,
        "r4_rejected_methods": list(R4_REJECTED_METHODS),
        "formal_proceed_rule": "run_mode=final かつ june_oof_pending=False かつ g_r5 checks 全 PASS",
    }


def build_bankruptcy_definition_section() -> dict[str, object]:
    """標準破産の計算定義 (Q5 baseline 正本)."""
    rules = Q5_BASELINE_RULES
    return {
        "rules_source": "phase_q5_capital_constraint.Q5_BASELINE_RULES",
        "simulator": "capital_constraint_simulator.simulate_capital_constrained_tickets",
        "initial_bankroll_jpy": rules.initial_bankroll_jpy,
        "min_bankroll_jpy": rules.min_bankroll_jpy,
        "min_stake_jpy": rules.min_stake_jpy,
        "allow_top_up": rules.allow_top_up,
        "insufficient_balance_action": rules.insufficient_balance_action,
        "bankrupt_definition": (
            "レース時系列で stake を差し引いた後、残高 < min_bankroll_jpy になった時点で bankrupt=True。"
            "以降の購入は停止する。"
        ),
        "g_r5_gate": "holdout 標準 preset で bankrupt=False が必須",
    }


def build_production_unchanged_check() -> dict[str, object]:
    """本番 flag / TOML 非変更チェック (Phase R 継続中)."""
    params_path = Path(DEFAULT_PARAMS_TOML)
    return {
        "params_toml_path": str(params_path),
        "params_toml_exists": params_path.is_file(),
        "production_flag_on": False,
        "aud_26_staging": "pause",
        "portfolio_replacement": False,
        "phase_r_policy": "R0-R-G5 中は本番 TOML / v3 flag 変更禁止",
        "check_method": "policy 固定 + params パス正本化 (R5-final でも変更しない)",
    }


def build_phase_r_close_branch_plan() -> dict[str, object]:
    """R-G5 結果に応じた Phase R クローズ分岐 (plan §6)."""
    return {
        "r_g5_pass": {
            "next": "R6 合議 · staging 再検討 (別計画起票)",
            "production": "本番 flag / TOML は R6 合議まで変更しない",
        },
        "r_g5_ng": {
            "next": "Phase R NG クローズ · L1 再設計第2レーン検討",
            "production": "本番 flag ON · AUD-26 再開は禁止 (Q7 継承)",
            "note": "precheck 時点で採用期待は低いが、R5-final は封印窓の正式記録として必須",
        },
        "precheck_locked": PRECHECK_VERDICT_LOCKED,
    }


def build_forbidden_adaptive_actions() -> list[str]:
    """holdout 4-5 月結果に合わせた調整禁止一覧."""
    return [
        "4 月 87.3% に合わせた月別フィルタ追加",
        "標準破産回避のための stake 調整",
        "DSR 0.61 改善のためのプリセット再選抜",
        "5 月のみ良い条件の採用案 (partial holdout GO)",
        "c11 / c9 / c10 の R4 新候補復活",
        "sealed_2026Q2 fit · 閾値探索 · 校正再チューニング (封印窓汚染)",
        "2026 Q1 (sealed_2026Q1) を採用 GO/NO-GO に使用",
        "eval 窓 ROI のみでの本番 GO",
    ]


def preflight_r5_final(*, holdout_oof_slice: Path = HOLDOUT_OOF_SLICE_OUT) -> dict[str, object]:
    """R5-final 実行可否 (6 月 OOF 到着確認)."""
    if not holdout_oof_slice.is_file():
        return {
            "can_run_final": False,
            "reason": "holdout_oof_slice_missing",
            "holdout_oof_slice": str(holdout_oof_slice),
        }
    frame = pd.read_csv(holdout_oof_slice)
    coverage = _holdout_coverage_meta(frame)
    june_pending = bool(coverage.get("june_oof_pending"))
    return {
        "can_run_final": not june_pending,
        "june_oof_pending": june_pending,
        "holdout_oof_slice": str(holdout_oof_slice),
        **coverage,
        "final_command": "uv run task analysis:run-phase-r5-q-asset-reconnect -- --run-mode final",
    }


def verify_capital_constraint_reproducibility(*, precheck: dict[str, object]) -> dict[str, object]:
    """precheck 正本の標準破産フラグを再確認 (非適応的監査)."""
    capital_rows = as_list(precheck.get("holdout_capital_constraint"))
    standard_row = next((as_dict(r) for r in capital_rows if as_dict(r).get("key") == "standard"), {})
    constrained = as_dict(standard_row.get("constrained"))
    bankrupt = bool(constrained.get("bankrupt")) if standard_row.get("available") else None
    g_r5 = as_dict(precheck.get("g_r5"))
    checks = as_dict(g_r5.get("checks"))
    expected_no_bankruptcy = checks.get("holdout_standard_no_bankruptcy")
    return {
        "standard_available": standard_row.get("available"),
        "standard_bankrupt": bankrupt,
        "bankrupt_at_race_id": constrained.get("bankrupt_at_race_id"),
        "g_r5_holdout_standard_no_bankruptcy_check": expected_no_bankruptcy,
        "reproducible": bankrupt is True and expected_no_bankruptcy is False,
        "holdout_bt_path": str(DEFAULT_HOLDOUT_BT_JSON),
    }


def build_results_history_final_template() -> str:
    """results-history §6.43 追記テンプレート (R5-final 実行後に埋める)."""
    return """### 6.43 Phase R R5 Q 資産再接続 final (YYYY-MM-DD)

| 項目     | 内容 |
| -------- | ---- |
| 工程     | **Phase R R5-final** — c8_baseline · sealed_2026Q2 全体 |
| holdout  | sealed_2026Q2 · **N レース** (2026-04〜06) |
| **G-R5** | **PASS / NG** · proceed **True/False** |
| holdout  | 標準 ROI **X%** · 月別 **…** · DSR **…** · PBO **…** |
| 分岐     | R-G5 PASS → R6 合議 / NG → Phase R NG クローズ |
| CLI      | `uv run task analysis:run-phase-r5-q-asset-reconnect -- --run-mode final` |
| 証跡     | `docs/analysis/evidence/phase_r_r5_q_asset_reconnect_final_20260605.md` |
"""


def build_phase_r5_final_readiness_artifact(
    *,
    precheck_json: Path = PRECHECK_JSON,
) -> PhaseR5FinalReadinessArtifact:
    """R5-final 実行準備 artifact."""
    precheck = load_precheck_artifact(json_path=precheck_json)
    preflight = preflight_r5_final()
    repro = verify_capital_constraint_reproducibility(precheck=precheck)

    notes = [
        "R5-precheck は合議により NG 固定 — proceed_provisional=False",
        "R5-final まで非適応的改善 (閾値 · stake · 校正 · R4 新候補) は禁止",
        f"6 月 OOF pending={preflight.get('june_oof_pending')} — can_run_final={preflight.get('can_run_final')}",
        "R5-final 実行時も c8_baseline · sealed_2026Q2 のみ · 本番非変更",
    ]
    if not preflight.get("can_run_final"):
        notes.append("R5-final は 6 月 OOF 到着まで実行しない。")

    return PhaseR5FinalReadinessArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        precheck_verdict_locked=build_precheck_verdict_locked_section(precheck=precheck),
        r5_final_output_contract=build_r5_final_output_contract(),
        bankruptcy_definition=build_bankruptcy_definition_section(),
        production_unchanged_check=build_production_unchanged_check(),
        phase_r_close_branch=build_phase_r_close_branch_plan(),
        forbidden_adaptive_actions=build_forbidden_adaptive_actions(),
        preflight_r5_final=preflight,
        capital_constraint_reproducibility=repro,
        results_history_final_template=build_results_history_final_template(),
        notes=notes,
    )


def render_phase_r5_final_readiness_markdown(artifact: PhaseR5FinalReadinessArtifact) -> str:
    """R5-final 実行準備 evidence."""
    locked = as_dict(artifact.get("precheck_verdict_locked"))
    contract = as_dict(artifact.get("r5_final_output_contract"))
    bankrupt = as_dict(artifact.get("bankruptcy_definition"))
    prod = as_dict(artifact.get("production_unchanged_check"))
    branch = as_dict(artifact.get("phase_r_close_branch"))
    preflight = as_dict(artifact.get("preflight_r5_final"))
    repro = as_dict(artifact.get("capital_constraint_reproducibility"))
    metrics = as_dict(locked.get("metrics_snapshot"))
    critical = cast(list[str], locked.get("critical_findings", []))
    forbidden = artifact.get("forbidden_adaptive_actions", [])
    rejected = cast(list[str], contract.get("r4_rejected_methods", []))

    return f"""# Phase R R5-final 実行準備

- generated_at: `{artifact.get("generated_at")}`
- precheck 正本: `{PRECHECK_JSON}`

## 1. 合議判断 — R5-precheck 固定

- verdict: **{locked.get("verdict")}** ({locked.get("severity")})
- proceed_provisional: **{locked.get("proceed_provisional")}**
- 採用期待 (現時点): **{locked.get("adoption_expectation")}**

| 指標 | precheck | 評価 |
| --- | ---: | --- |
| 標準 holdout ROI | {metrics.get("standard_holdout_roi_pct")}% | NG |
| 4 月 ROI | {metrics.get("april_roi_pct")}% | NG |
| DSR | {metrics.get("dsr")} | NG |
| PBO | {metrics.get("pbo_cscv")} | PASS |
| 標準破産なし | {metrics.get("holdout_standard_no_bankruptcy")} | NG |

### 特に重い所見

{chr(10).join(f"- {c}" for c in critical)}

## 2. R5-final 出力契約

- コマンド: `{contract.get("run_command")}`
- JSON: `{contract.get("json_path")}`
- MD: `{contract.get("md_path")}`
- L1: **{contract.get("l1_method")}** (= Q2 `{contract.get("l1_q2_equivalent")}`)
- R4 新候補: **不使用** ({", ".join(f"`{m}`" for m in rejected)})

## 3. 標準破産の定義

- ルール: `{bankrupt.get("rules_source")}`
- 初期資金: **{bankrupt.get("initial_bankroll_jpy")}** 円 · 破産閾値: **{bankrupt.get("min_bankroll_jpy")}** 円
- 定義: {bankrupt.get("bankrupt_definition")}

## 4. 本番非変更チェック

- params TOML: `{prod.get("params_toml_path")}` (exists={prod.get("params_toml_exists")})
- 本番 flag: **OFF** · AUD-26: **pause**

## 5. Phase R クローズ分岐

- R-G5 PASS → {as_dict(branch.get("r_g5_pass")).get("next")}
- R-G5 NG → {as_dict(branch.get("r_g5_ng")).get("next")}

## 6. 禁止 (封印窓汚染)

{chr(10).join(f"- {f}" for f in forbidden)}

## 7. R5-final preflight

- can_run_final: **{preflight.get("can_run_final")}**
- june_oof_pending: **{preflight.get("june_oof_pending")}**
- 現 holdout: {preflight.get("holdout_race_count")} races · months={preflight.get("months_present")}

## 8. 資金制約再現性 (precheck 監査)

- 標準 bankrupt: **{repro.get("standard_bankrupt")}** @ `{repro.get("bankrupt_at_race_id")}`
- 再現確認: **{repro.get("reproducible")}**

## 9. results-history テンプレート (final 後)

{artifact.get("results_history_final_template")}

JSON 正本: `{DEFAULT_JSON}`
"""


def write_phase_r5_final_readiness_evidence(
    artifact: PhaseR5FinalReadinessArtifact,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseR5FinalReadinessArtifact:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(dict(artifact), ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    md_path.write_text(render_phase_r5_final_readiness_markdown(artifact), encoding="utf-8")
    return artifact


def run_phase_r5_final_readiness(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    precheck_json: Path = PRECHECK_JSON,
) -> PhaseR5FinalReadinessArtifact:
    """R5-final 実行準備バッチ."""
    artifact = build_phase_r5_final_readiness_artifact(precheck_json=precheck_json)
    write_phase_r5_final_readiness_evidence(artifact, json_path=json_path, md_path=md_path)
    preflight = as_dict(artifact.get("preflight_r5_final"))
    logger.info(
        "phase_r5_final_readiness_complete",
        can_run_final=preflight.get("can_run_final"),
        json_path=str(json_path),
    )
    return artifact
