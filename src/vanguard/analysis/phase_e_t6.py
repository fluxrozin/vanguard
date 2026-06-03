"""Phase E: t6 remediation パス判定・契約検証・legacy/t6 差分."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.oof_odds_contract import (
    LEGACY_ODDS_COLUMN,
    PRE_RACE_ODDS_T6_COLUMN,
    SETTLEMENT_ODDS_COLUMN,
    T6OddsSourceManifest,
    build_t6_odds_source_manifest,
    validate_t6_oof_contract,
)

PhaseERemediationPath = Literal["legacy", "e1_short", "e1b_full"]

APPROACH = "phase_e_t6_remediation"
APPROACH_VERSION = "phase_e_t6_remediation_v1"

DEFAULT_LEGACY_UNIFIED = Path("artifacts/monitoring/standard_v3_unified_quad_20260602.json")
DEFAULT_T6_UNIFIED = Path("artifacts/monitoring/standard_v3_unified_quad_t6_20260602.json")

DIFF_PRESET_PAIRS: tuple[tuple[str, str, str], ...] = (
    ("v31_d6", "legacy-v3.1 D6", "t6-short D6"),
    ("v31_d3", "legacy-v3.1 D3", "t6-short D3"),
    ("standard", "standard legacy", "standard t6"),
    ("candidate_standard_v3", "v3 legacy", "v3 t6"),
)

DIFF_METRICS: tuple[str, ...] = (
    "roi",
    "total_profit",
    "purchase_rate",
    "n_bet_races",
    "n_bets",
    "max_drawdown",
    "monthly_positive_rate",
)


class T6ContractCheck(TypedDict):
    check_id: str
    passed: bool
    summary: str


class T6OofComplianceArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    remediation_path: PhaseERemediationPath
    oof_paths: dict[str, str]
    odds_source_manifest: T6OddsSourceManifest
    layer1_feature_manifest_json: str
    checks: list[T6ContractCheck]
    compliance_passed: bool


class D6AdoptionGateRow(TypedDict):
    metric: str
    minimum: str
    legacy_value: float | None
    t6_value: float | None
    passed: bool | None
    comment: str


class T6DiffPresetRow(TypedDict):
    pair_label: str
    preset_key: str
    metric: str
    legacy_value: float | None
    t6_value: float | None
    delta: float | None


class T6DiffReportArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    remediation_path: PhaseERemediationPath
    legacy_unified_json: str
    t6_unified_json: str
    odds_source_manifest: T6OddsSourceManifest
    preset_rows: list[T6DiffPresetRow]
    d6_adoption_gate: list[D6AdoptionGateRow]
    provisional_verdict: str


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _preset_map(doc: dict[str, object]) -> dict[str, dict[str, object]]:
    out: dict[str, dict[str, object]] = {}
    for item in as_list(doc.get("presets")):
        row = as_dict(item)
        key = str(row.get("key", ""))
        if key:
            out[key] = row
    return out


def _metric_value(row: dict[str, object], metric: str) -> float | None:
    if metric not in row:
        return None
    value = as_float(row.get(metric))
    if metric == "roi":
        return value * 100.0
    if metric == "purchase_rate":
        return value * 100.0
    if metric == "max_drawdown":
        return value * 100.0
    if metric == "monthly_positive_rate":
        return value * 100.0
    return value


def verify_t6_oof_file(path: Path) -> list[T6ContractCheck]:
    """凍結 t6 OOF CSV の契約違反を検査する."""
    df = pd.read_csv(path)
    checks: list[T6ContractCheck] = []

    try:
        validate_t6_oof_contract(df, path_label=f" ({path})")
        checks.append(
            {
                "check_id": "t6_contract_schema",
                "passed": True,
                "summary": "legacy odds 列なし・pre_race_odds_t6 / settlement_odds 分離済み",
            }
        )
    except ValueError as exc:
        checks.append(
            {
                "check_id": "t6_contract_schema",
                "passed": False,
                "summary": str(exc),
            }
        )
        return checks

    if LEGACY_ODDS_COLUMN in df.columns:
        checks.append(
            {
                "check_id": "no_legacy_odds_column",
                "passed": False,
                "summary": f"legacy {LEGACY_ODDS_COLUMN} 列が混入している",
            }
        )
    else:
        checks.append(
            {
                "check_id": "no_legacy_odds_column",
                "passed": True,
                "summary": f"legacy {LEGACY_ODDS_COLUMN} 列なし",
            }
        )

    pre = pd.to_numeric(df[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    missing_t6 = int(pre.isna().sum() + (pre <= 0).sum())
    checks.append(
        {
            "check_id": "no_missing_pre_race_odds_t6",
            "passed": missing_t6 == 0,
            "summary": (
                f"pre_race_odds_t6 欠損/非正: {missing_t6} 行"
                if missing_t6
                else "pre_race_odds_t6 欠損なし (legacy fallback 禁止)"
            ),
        }
    )

    from vanguard.analysis.performance_dashboard_preset_backtest_milp import _load_oof_predictions

    loaded = _load_oof_predictions(path, odds_contract="t6")
    purchase = pd.to_numeric(loaded["_purchase_odds"], errors="coerce")
    source = pd.to_numeric(loaded[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    aligned = bool((purchase - source).abs().max() <= 1e-9)
    checks.append(
        {
            "check_id": "purchase_odds_equals_pre_race_odds_t6",
            "passed": aligned,
            "summary": "_purchase_odds が pre_race_odds_t6 と一致",
        }
    )

    settle = pd.to_numeric(df[SETTLEMENT_ODDS_COLUMN], errors="coerce")
    purchase_full = pd.to_numeric(df[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    if len(purchase_full) and len(settle):
        match_rate = float(((purchase_full - settle).abs() <= 1e-9).mean())
        checks.append(
            {
                "check_id": "settlement_odds_not_used_for_purchase",
                "passed": match_rate < 0.999,
                "summary": (f"settlement_odds と pre_race_odds_t6 の一致率 {match_rate:.4f} (< 0.999 必須)"),
            }
        )

    return checks


def _odds_source_manifest_checks(manifest: T6OddsSourceManifest) -> list[T6ContractCheck]:
    expected = build_t6_odds_source_manifest(legacy_odds_fallback_used=False)
    checks: list[T6ContractCheck] = []
    for key in (
        "purchase_odds_source",
        "settlement_odds_source",
        "filter_odds_source",
        "ev_band_filter_source",
        "eri_source",
    ):
        passed = manifest[key] == expected[key]  # type: ignore[literal-required]
        checks.append(
            {
                "check_id": f"odds_source_{key}",
                "passed": passed,
                "summary": f"{key}={manifest[key]}",
            }
        )
    fallback = manifest["legacy_odds_fallback_used"]
    checks.append(
        {
            "check_id": "legacy_odds_fallback_used",
            "passed": fallback is False,
            "summary": f"legacy_odds_fallback_used={fallback} (false 必須)",
        }
    )
    return checks


def build_t6_oof_compliance_artifact(
    *,
    window_to_path: dict[str, Path],
    remediation_path: PhaseERemediationPath = "e1_short",
    layer1_feature_manifest_json: Path | None = None,
) -> T6OofComplianceArtifact:
    all_checks: list[T6ContractCheck] = []
    for label, path in window_to_path.items():
        window_checks = verify_t6_oof_file(path)
        for row in window_checks:
            all_checks.append(
                {
                    "check_id": f"{label}:{row['check_id']}",
                    "passed": row["passed"],
                    "summary": row["summary"],
                }
            )

    odds_manifest = build_t6_odds_source_manifest(legacy_odds_fallback_used=False)
    all_checks.extend(_odds_source_manifest_checks(odds_manifest))

    passed = all(row["passed"] for row in all_checks)
    manifest_path = layer1_feature_manifest_json or Path(
        "artifacts/monitoring/layer1_feature_manifest_audit_20260602.json"
    )
    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "remediation_path": remediation_path,
        "oof_paths": {k: str(v) for k, v in window_to_path.items()},
        "odds_source_manifest": odds_manifest,
        "layer1_feature_manifest_json": str(manifest_path),
        "checks": all_checks,
        "compliance_passed": passed,
    }


def _evaluate_d6_gate(
    *,
    legacy_d6: dict[str, object] | None,
    t6_d6: dict[str, object] | None,
    legacy_v3: dict[str, object] | None,
) -> list[D6AdoptionGateRow]:
    legacy_roi = _metric_value(legacy_d6, "roi") if legacy_d6 else None
    t6_roi = _metric_value(t6_d6, "roi") if t6_d6 else None
    legacy_pr = _metric_value(legacy_d6, "purchase_rate") if legacy_d6 else None
    t6_pr = _metric_value(t6_d6, "purchase_rate") if t6_d6 else None
    t6_d6_dd = _metric_value(t6_d6, "max_drawdown") if t6_d6 else None
    v3_legacy_dd = _metric_value(legacy_v3, "max_drawdown") if legacy_v3 else None

    dd_pass = None if t6_d6_dd is None or v3_legacy_dd is None else t6_d6_dd >= v3_legacy_dd

    return [
        {
            "metric": "ROI (%)",
            "minimum": ">= 100",
            "legacy_value": legacy_roi,
            "t6_value": t6_roi,
            "passed": t6_roi is not None and t6_roi >= 100.0,
            "comment": "100% 未満なら v3.1 D6 条件付き Go 保留",
        },
        {
            "metric": "購入率 (%)",
            "minimum": ">= 5",
            "legacy_value": legacy_pr,
            "t6_value": t6_pr,
            "passed": t6_pr is not None and t6_pr >= 5.0,
            "comment": "標準候補としての最低購入率",
        },
        {
            "metric": "Max DD vs v3 legacy (%)",
            "minimum": "v3 legacy より悪化しない",
            "legacy_value": v3_legacy_dd,
            "t6_value": t6_d6_dd,
            "passed": dd_pass,
            "comment": "t6 D6 Max DD が v3 legacy より深くならないこと",
        },
    ]


def build_t6_diff_report_artifact(
    *,
    legacy_unified_path: Path = DEFAULT_LEGACY_UNIFIED,
    t6_unified_path: Path = DEFAULT_T6_UNIFIED,
    remediation_path: PhaseERemediationPath = "e1_short",
) -> T6DiffReportArtifact:
    legacy_doc = _load_json(legacy_unified_path)
    t6_doc = _load_json(t6_unified_path)
    legacy_map = _preset_map(legacy_doc)
    t6_map = _preset_map(t6_doc)

    rows: list[T6DiffPresetRow] = []
    for preset_key, legacy_label, t6_label in DIFF_PRESET_PAIRS:
        legacy_row = legacy_map.get(preset_key)
        t6_row = t6_map.get(preset_key)
        pair_label = f"{legacy_label} vs {t6_label}"
        for metric in DIFF_METRICS:
            legacy_val = _metric_value(legacy_row, metric) if legacy_row else None
            t6_val = _metric_value(t6_row, metric) if t6_row else None
            delta = (t6_val - legacy_val) if legacy_val is not None and t6_val is not None else None
            rows.append(
                {
                    "pair_label": pair_label,
                    "preset_key": preset_key,
                    "metric": metric,
                    "legacy_value": legacy_val,
                    "t6_value": t6_val,
                    "delta": delta,
                }
            )

    d6_gate = _evaluate_d6_gate(
        legacy_d6=legacy_map.get("v31_d6"),
        t6_d6=t6_map.get("v31_d6"),
        legacy_v3=legacy_map.get("candidate_standard_v3"),
    )
    t6_roi = next((r["t6_value"] for r in d6_gate if r["metric"] == "ROI (%)"), None)
    t6_pr = next((r["t6_value"] for r in d6_gate if r["metric"] == "購入率 (%)"), None)

    if remediation_path == "e1_short":
        if t6_roi is not None and t6_roi < 100.0:
            verdict = "E1-short: D6 ROI 100% 未満。t6 前提で v3.1 D6/D3 を条件付き Go 保留し再探索候補へ差し戻す。"
        elif t6_roi is not None and t6_pr is not None and t6_roi >= 100.0 and t6_pr >= 5.0:
            verdict = (
                "E1-short: D6 は購入判断 odds t6 化後も暫定的に有望。"
                "Layer1 OOF 再生成 (E1b-full) まで adoption 更新不可。"
            )
        else:
            verdict = "E1-short: D6 暫定評価。主要指標を確認し E1b-full まで adoption 更新不可。"
    else:
        verdict = "E1b-full: full-t6 BT 完了。§10.1 再監査と D6 ゲートを総合判定する。"

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "remediation_path": remediation_path,
        "legacy_unified_json": str(legacy_unified_path),
        "t6_unified_json": str(t6_unified_path),
        "odds_source_manifest": build_t6_odds_source_manifest(legacy_odds_fallback_used=False),
        "preset_rows": rows,
        "d6_adoption_gate": d6_gate,
        "provisional_verdict": verdict,
    }


def render_t6_diff_report_markdown(artifact: T6DiffReportArtifact) -> str:
    lines = [
        "# Phase E t6 差分レポート",
        "",
        f"Remediation path: `{artifact['remediation_path']}`",
        f"Legacy: `{artifact['legacy_unified_json']}`",
        f"T6: `{artifact['t6_unified_json']}`",
        "",
        "## odds 参照宣言 (監査証跡)",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
    ]
    manifest = artifact["odds_source_manifest"]
    for key in (
        "purchase_odds_source",
        "settlement_odds_source",
        "legacy_odds_fallback_used",
        "filter_odds_source",
        "ev_band_filter_source",
        "eri_source",
    ):
        lines.append(f"| {key} | `{manifest[key]}` |")

    lines.extend(
        [
            "",
            "## 暫定判定",
            "",
            artifact["provisional_verdict"],
            "",
            "## D6 採用ゲート",
            "",
            "| 指標 | 最低条件 | legacy | t6 | 判定 |",
            "| --- | --- | ---: | ---: | --- |",
        ]
    )
    for row in artifact["d6_adoption_gate"]:
        legacy = row["legacy_value"]
        t6 = row["t6_value"]
        legacy_s = f"{legacy:.2f}" if legacy is not None else "-"
        t6_s = f"{t6:.2f}" if t6 is not None else "-"
        passed = row["passed"]
        verdict = "合格" if passed else ("不合格" if passed is False else "-")
        lines.append(f"| {row['metric']} | {row['minimum']} | {legacy_s} | {t6_s} | {verdict} |")

    lines.extend(["", "## プリセット差分", ""])
    current_pair = ""
    for row in artifact["preset_rows"]:
        if row["pair_label"] != current_pair:
            current_pair = row["pair_label"]
            lines.extend(
                [
                    "",
                    f"### {current_pair}",
                    "",
                    "| 指標 | legacy | t6 | delta |",
                    "| --- | ---: | ---: | ---: |",
                ]
            )
        legacy = row["legacy_value"]
        t6 = row["t6_value"]
        delta = row["delta"]
        legacy_s = f"{legacy:.2f}" if legacy is not None else "-"
        t6_s = f"{t6:.2f}" if t6 is not None else "-"
        delta_s = f"{delta:+.2f}" if delta is not None else "-"
        lines.append(f"| {row['metric']} | {legacy_s} | {t6_s} | {delta_s} |")
    lines.append("")
    return "\n".join(lines)
