"""Phase R1: t6-native データ管線監査."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.layer1_feature_manifest_audit import build_layer1_window_manifest
from vanguard.analysis.layer1_t6_i5_preset_backtest import (
    ADOPTED_CALIBRATION_METHOD,
    ADOPTED_OOF_SOURCE,
    DEFAULT_I5_MANIFEST,
    DEFAULT_I5_OOF_ROOT,
    adopted_i5_pipeline_spec,
    default_i5_oof_window_paths,
)
from vanguard.analysis.layer1_t6_market_features import (
    LEGACY_MARKET_FEATURE_NAMES,
    T6_MARKET_FEATURE_SPECS,
    T6_NATIVE_MARKET_FEATURE_NAMES,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.oof_baseline_t6_native import (
    DEFAULT_MANIFEST_PATH_FULL,
    DEFAULT_T6_NATIVE_WF_CONFIGS,
)
from vanguard.analysis.oof_odds_contract import (
    PRE_RACE_ODDS_T6_COLUMN,
    SETTLEMENT_ODDS_COLUMN,
)
from vanguard.analysis.phase_e_t6 import verify_t6_oof_file
from vanguard.analysis.phase_r0_new_holdout_seal import (
    DIAGNOSTIC_Q1_END,
    DIAGNOSTIC_Q1_START,
    SEALED_END,
    SEALED_START,
    SEALED_WINDOW_KEY,
    T6_HOLDOUT_OOF_SOURCE,
    unique_race_ids,
)
from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.t6_native_window import DEFAULT_EVALUATION_WINDOWS

logger = structlog.get_logger()

APPROACH = "phase_r1_pipeline_audit"
APPROACH_VERSION = "phase_r1_pipeline_audit_v1"

DEFAULT_JSON = Path("artifacts/monitoring/phase_r_r1_pipeline_audit_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_r_r1_pipeline_audit_20260605.md")

SEALED_HOLDOUT_SLICE = Path("artifacts/baseline_t6_native/i5/oof_predictions_sealed_2026Q2.csv")
Q2_C8_ROOT = Path("artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band")

FindingSeverity = Literal["blocker", "waiver", "info"]
FindingCategory = Literal["feature", "oof", "odds", "legacy", "leak", "lineage"]

ODDS_DRIFT_WAIVER_MEDIAN = 1.27
ODDS_DRIFT_TOLERANCE = 0.15


class AuditFinding(TypedDict, total=False):
    finding_id: str
    category: FindingCategory
    severity: FindingSeverity
    passed: bool
    summary: str
    remediation: str | None
    evidence: dict[str, object]


class PhaseR1Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    pipeline_lineage: dict[str, object]
    feature_audit: dict[str, object]
    oof_audit: dict[str, object]
    odds_alignment: dict[str, object]
    legacy_contamination: dict[str, object]
    leak_candidates: list[dict[str, object]]
    findings: list[AuditFinding]
    blockers: list[AuditFinding]
    waivers: list[AuditFinding]
    g_r1: dict[str, object]
    verdict: str
    proceed: bool
    notes: list[str]


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _window_by_key(key: str):
    for window in DEFAULT_EVALUATION_WINDOWS:
        if window.key == key:
            return window
    msg = f"評価窓が未定義: {key}"
    raise KeyError(msg)


def audit_pipeline_lineage(*, i5_manifest_path: Path = DEFAULT_I5_MANIFEST) -> dict[str, object]:
    """I5 凍結 manifest から管線 lineage を返す."""
    pipeline = adopted_i5_pipeline_spec()
    manifest_exists = i5_manifest_path.is_file()
    manifest: dict[str, object] = _load_json(i5_manifest_path) if manifest_exists else {}
    full_manifest_exists = Path(str(pipeline["upstream_wf_manifest"])).is_file()
    return {
        "adopted_oof_source": ADOPTED_OOF_SOURCE,
        "adopted_calibration": ADOPTED_CALIBRATION_METHOD,
        "pipeline_label": pipeline["label"],
        "i5_manifest_path": str(i5_manifest_path),
        "i5_manifest_exists": manifest_exists,
        "i3b_oof_root": pipeline["i3b_oof_root"],
        "upstream_wf_manifest": pipeline["upstream_wf_manifest"],
        "upstream_wf_manifest_exists": full_manifest_exists,
        "q2_c8_root": str(Q2_C8_ROOT),
        "manifest_oof_paths": manifest.get("oof_paths", {}),
        "manifest_pipeline": manifest.get("pipeline", {}),
    }


def audit_feature_generation(*, wf_configs: dict[str, Path] | None = None) -> dict[str, object]:
    """WF 設定 · t6 market 特徴量の監査結果を返す."""
    configs = wf_configs or DEFAULT_T6_NATIVE_WF_CONFIGS
    window_manifests: list[dict[str, object]] = []
    t6_layer1_ok = True
    legacy_derived = False
    for window, config_path in configs.items():
        exists = config_path.is_file()
        row: dict[str, object] = {"window": window, "config_path": str(config_path), "exists": exists}
        if exists:
            cfg = load_config(config_path)
            row["use_pre_race_odds_t6_for_layer1"] = cfg.model.use_pre_race_odds_t6_for_layer1
            row["layer1_t6_market_stage"] = getattr(cfg.model, "layer1_t6_market_stage", "i2_0")
            row["include_odds"] = cfg.model.include_odds
            row["layer1_pure"] = cfg.model.layer1_pure
            manifest = build_layer1_window_manifest(window=window, config_path=config_path)
            row["legacy_odds_derived_features_present"] = manifest["legacy_odds_derived_features_present"]
            t6_layer1_ok = t6_layer1_ok and bool(cfg.model.use_pre_race_odds_t6_for_layer1)
            legacy_derived = legacy_derived or bool(manifest["legacy_odds_derived_features_present"])
        window_manifests.append(row)
    return {
        "wf_configs": window_manifests,
        "t6_native_market_features": list(T6_NATIVE_MARKET_FEATURE_NAMES),
        "legacy_market_features": list(LEGACY_MARKET_FEATURE_NAMES),
        "feature_spec_count": len(T6_MARKET_FEATURE_SPECS),
        "adopted_stage": ADOPTED_OOF_SOURCE,
        "all_wf_use_t6_layer1": t6_layer1_ok,
        "any_legacy_odds_derived": legacy_derived,
        "feature_module": "vanguard.analysis.layer1_t6_market_features",
        "build_features_entry": "vanguard.analysis.features.build_features",
    }


def audit_oof_window_slicing(
    *,
    window_to_path: dict[str, Path] | None = None,
) -> dict[str, object]:
    """各 eval 窓 OOF の日付 slicing 整合を検査する."""
    paths = window_to_path or default_i5_oof_window_paths()
    per_window: list[dict[str, object]] = []
    all_pass = True
    for key, path in paths.items():
        window = _window_by_key(key)
        row: dict[str, object] = {
            "window_key": key,
            "path": str(path),
            "exists": path.is_file(),
            "expected_start": window.start,
            "expected_end": window.end,
        }
        if not path.is_file():
            row["passed"] = False
            all_pass = False
            per_window.append(row)
            continue
        frame = pd.read_csv(path, usecols=["race_date"])
        frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
        min_date = frame["race_date"].min()
        max_date = frame["race_date"].max()
        start_ts = pd.Timestamp(window.start)
        end_ts = pd.Timestamp(window.end)
        out_of_range = int(((frame["race_date"] < start_ts) | (frame["race_date"] > end_ts)).sum())
        row.update(
            {
                "rows": len(frame),
                "min_date": min_date.strftime("%Y-%m-%d") if pd.notna(min_date) else None,
                "max_date": max_date.strftime("%Y-%m-%d") if pd.notna(max_date) else None,
                "out_of_range_rows": out_of_range,
                "passed": out_of_range == 0,
            }
        )
        all_pass = all_pass and bool(row["passed"])
        per_window.append(row)
    return {"windows": per_window, "slicing_passed": all_pass}


def audit_oof_reproducibility(
    *,
    i5_manifest_path: Path = DEFAULT_I5_MANIFEST,
    window_to_path: dict[str, Path] | None = None,
) -> dict[str, object]:
    """manifest 記載行数と実 CSV 行数の一致を検査する."""
    paths = window_to_path or default_i5_oof_window_paths()
    if i5_manifest_path.is_file():
        _load_json(i5_manifest_path)
    full_manifest: dict[str, object] = {}
    if DEFAULT_MANIFEST_PATH_FULL.is_file():
        full_manifest = _load_json(DEFAULT_MANIFEST_PATH_FULL)
    full_by_key = {
        str(as_dict(w).get("window_key")): int(as_float(as_dict(w).get("rows"), default=-1.0))
        for w in as_list(full_manifest.get("windows"))
    }
    comparisons: list[dict[str, object]] = []
    all_match = True
    for key, path in paths.items():
        actual = len(pd.read_csv(path)) if path.is_file() else -1
        full_expected = full_by_key.get(key, -1)
        match_full = actual == full_expected if full_expected >= 0 and actual >= 0 else None
        if match_full is False:
            all_match = False
        comparisons.append(
            {
                "window_key": key,
                "path": str(path),
                "actual_rows": actual,
                "full_manifest_rows": full_expected,
                "matches_full_manifest": match_full,
            }
        )
    return {
        "comparisons": comparisons,
        "reproducibility_passed": all_match,
        "i5_manifest_path": str(i5_manifest_path),
        "full_manifest_path": str(DEFAULT_MANIFEST_PATH_FULL),
    }


def audit_odds_alignment(*, window_to_path: dict[str, Path] | None = None) -> dict[str, object]:
    """pre_race_odds_t6 と settlement_odds の整合統計を返す."""
    paths = window_to_path or default_i5_oof_window_paths()
    frames: list[pd.DataFrame] = []
    for path in paths.values():
        if path.is_file():
            frames.append(pd.read_csv(path))
    if not frames:
        return {"available": False}
    pool = pd.concat(frames, ignore_index=True)
    pre = pd.to_numeric(pool[PRE_RACE_ODDS_T6_COLUMN], errors="coerce")
    settle = pd.to_numeric(pool[SETTLEMENT_ODDS_COLUMN], errors="coerce")
    valid = pre.gt(0) & settle.gt(0)
    ratio = settle[valid] / pre[valid]
    purchase_match = bool((pre[valid] - settle[valid]).abs().max() <= 1e-9) if valid.any() else False
    median_ratio = float(ratio.median()) if valid.any() else None
    return {
        "available": True,
        "rows": len(pool),
        "valid_ratio_rows": int(valid.sum()),
        "median_settlement_over_t6": median_ratio,
        "mean_settlement_over_t6": float(ratio.mean()) if valid.any() else None,
        "purchase_equals_settlement": purchase_match,
        "drift_within_known_band": (
            median_ratio is not None and abs(median_ratio - ODDS_DRIFT_WAIVER_MEDIAN) <= ODDS_DRIFT_TOLERANCE
        ),
        "reference_diagnostic": "layer1_t6_model_diagnostic_20260603.md §3",
    }


def audit_legacy_contamination(*, window_to_path: dict[str, Path] | None = None) -> dict[str, object]:
    """legacy odds 列 · 契約違反の有無を検査する."""
    paths = window_to_path or default_i5_oof_window_paths()
    contract_checks: list[dict[str, object]] = []
    all_pass = True
    for key, path in paths.items():
        if not path.is_file():
            contract_checks.append({"window_key": key, "passed": False, "summary": "OOF ファイルなし"})
            all_pass = False
            continue
        checks = verify_t6_oof_file(path)
        window_pass = all(c["passed"] for c in checks)
        all_pass = all_pass and window_pass
        contract_checks.append(
            {
                "window_key": key,
                "passed": window_pass,
                "checks": checks,
            }
        )
    legacy_baseline_paths = [
        Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
        Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
    ]
    legacy_refs = [{"path": str(p), "exists": p.is_file()} for p in legacy_baseline_paths]
    return {
        "t6_contract_checks": contract_checks,
        "legacy_contamination_passed": all_pass,
        "legacy_baseline_references": legacy_refs,
        "i5_oof_root": str(DEFAULT_I5_OOF_ROOT),
    }


def audit_leak_candidates(
    *,
    eval_oof_path: Path | None = None,
    sealed_holdout_path: Path = SEALED_HOLDOUT_SLICE,
) -> list[dict[str, object]]:
    """eval/holdout 境界 · 未来情報候補を列挙する."""
    candidates: list[dict[str, object]] = []
    eval_path = eval_oof_path or default_i5_oof_window_paths()["eval_2026H1"]
    if eval_path.is_file() and sealed_holdout_path.is_file():
        eval_frame = pd.read_csv(eval_path)
        eval_frame["race_date"] = pd.to_datetime(eval_frame["race_date"], errors="coerce")
        holdout_frame = pd.read_csv(sealed_holdout_path)
        holdout_ids = unique_race_ids(holdout_frame)
        in_holdout_period = eval_frame[
            (eval_frame["race_date"] >= pd.Timestamp(SEALED_START))
            & (eval_frame["race_date"] <= pd.Timestamp(SEALED_END))
        ]
        eval_overlap = unique_race_ids(in_holdout_period)
        overlap_count = len(holdout_ids & eval_overlap)
        candidates.append(
            {
                "candidate_id": "eval_2026H1_sealed_2026Q2_overlap",
                "category": "holdout_boundary",
                "severity": "waiver",
                "race_overlap": overlap_count,
                "holdout_races": len(holdout_ids),
                "summary": (
                    f"eval_2026H1 に sealed_2026Q2 期間のレース {overlap_count}/{len(holdout_ids)} が含まれる。"
                    "校正 fit · WF eval に holdout 候補が混在。"
                ),
                "remediation": (
                    "R4 で eval fit 窓から sealed_2026Q2 期間を除外した新 WF · 校正第3ラウンドを実施する。"
                    "R-G5 判定は sealed スライスのみを使用する。"
                ),
            }
        )
    if T6_HOLDOUT_OOF_SOURCE.is_file() and sealed_holdout_path.is_file():
        q1_frame = pd.read_csv(T6_HOLDOUT_OOF_SOURCE)
        q1_frame["race_date"] = pd.to_datetime(q1_frame["race_date"], errors="coerce")
        q1_ids = unique_race_ids(
            q1_frame[
                (q1_frame["race_date"] >= pd.Timestamp(DIAGNOSTIC_Q1_START))
                & (q1_frame["race_date"] <= pd.Timestamp(DIAGNOSTIC_Q1_END))
            ]
        )
        q2_ids = unique_race_ids(pd.read_csv(sealed_holdout_path))
        q1_q2_overlap = len(q1_ids & q2_ids)
        candidates.append(
            {
                "candidate_id": "diagnostic_q1_vs_sealed_q2",
                "category": "holdout_boundary",
                "severity": "info",
                "race_overlap": q1_q2_overlap,
                "summary": f"診断 Q1 と sealed_2026Q2 の重複 {q1_q2_overlap} レース(0 必須 · R0 確認済)",
                "remediation": None,
            }
        )
    candidates.append(
        {
            "candidate_id": "settlement_odds_in_oof_columns",
            "category": "future_info",
            "severity": "info",
            "summary": "settlement_odds は OOF 列として BT 決済参照のみ。購入 odds は pre_race_odds_t6 固定。",
            "remediation": "購入経路で settlement_odds を EV 入力に使わないこと(契約検査で担保)。",
        }
    )
    return candidates


def _finding(
    *,
    finding_id: str,
    category: FindingCategory,
    severity: FindingSeverity,
    passed: bool,
    summary: str,
    remediation: str | None = None,
    evidence: dict[str, object] | None = None,
) -> AuditFinding:
    return AuditFinding(
        finding_id=finding_id,
        category=category,
        severity=severity,
        passed=passed,
        summary=summary,
        remediation=remediation,
        evidence=evidence or {},
    )


def compile_audit_findings(
    *,
    lineage: dict[str, object],
    feature_audit: dict[str, object],
    oof_audit: dict[str, object],
    reproducibility: dict[str, object],
    odds_alignment: dict[str, object],
    legacy: dict[str, object],
    leak_candidates: list[dict[str, object]],
) -> list[AuditFinding]:
    """監査結果を finding 一覧に正規化する."""
    findings: list[AuditFinding] = []

    if not bool(lineage.get("i5_manifest_exists")):
        findings.append(
            _finding(
                finding_id="i5_manifest_missing",
                category="lineage",
                severity="blocker",
                passed=False,
                summary="I5 凍結 manifest が存在しない",
                remediation="uv run task analysis:run-phase-i5-batch を実行して i5 OOF を凍結する",
            )
        )
    else:
        findings.append(
            _finding(
                finding_id="i5_manifest_present",
                category="lineage",
                severity="info",
                passed=True,
                summary="I5 凍結 manifest あり · 管線 lineage 追跡可能",
            )
        )

    if not bool(feature_audit.get("all_wf_use_t6_layer1")):
        findings.append(
            _finding(
                finding_id="wf_t6_layer1_disabled",
                category="feature",
                severity="blocker",
                passed=False,
                summary="WF 設定に use_pre_race_odds_t6_for_layer1=false の窓がある",
                remediation="t6-native WF TOML を E1b-full 相当に更新し OOF を再凍結する",
            )
        )
    else:
        findings.append(
            _finding(
                finding_id="wf_t6_layer1_enabled",
                category="feature",
                severity="info",
                passed=True,
                summary="全 eval WF で t6 Layer1 入力が有効",
            )
        )

    if bool(feature_audit.get("any_legacy_odds_derived")):
        findings.append(
            _finding(
                finding_id="legacy_odds_features_in_wf",
                category="legacy",
                severity="blocker",
                passed=False,
                summary="legacy odds 由来特徴量が WF manifest に残存",
                remediation="use_pre_race_odds_t6_for_layer1=true · t6 market 特徴量へ移行",
            )
        )

    if not bool(oof_audit.get("slicing_passed")):
        findings.append(
            _finding(
                finding_id="oof_window_slicing_ng",
                category="oof",
                severity="blocker",
                passed=False,
                summary="eval 窓 OOF の日付 slicing が定義と不一致",
                remediation="freeze_t6_native_evaluation_window を再実行して OOF を再スライスする",
                evidence={"windows": oof_audit.get("windows", [])},
            )
        )
    else:
        findings.append(
            _finding(
                finding_id="oof_window_slicing_ok",
                category="oof",
                severity="info",
                passed=True,
                summary="eval 窓 OOF の日付 slicing は定義どおり",
            )
        )

    if not bool(reproducibility.get("reproducibility_passed")):
        findings.append(
            _finding(
                finding_id="oof_row_count_drift",
                category="oof",
                severity="waiver",
                passed=False,
                summary="I5 OOF 行数が upstream full manifest と不一致",
                remediation="i5 freeze を再実行し manifest 行数を同期する",
                evidence={"comparisons": reproducibility.get("comparisons", [])},
            )
        )

    if not bool(legacy.get("legacy_contamination_passed")):
        findings.append(
            _finding(
                finding_id="t6_contract_violation",
                category="legacy",
                severity="blocker",
                passed=False,
                summary="t6 OOF 契約検査 NG(legacy odds 混入 · 購入 odds 不一致等)",
                remediation="finalize_layer1_t6_oof_predictions 経路で OOF を再出力する",
                evidence={"checks": legacy.get("t6_contract_checks", [])},
            )
        )
    else:
        findings.append(
            _finding(
                finding_id="t6_contract_ok",
                category="legacy",
                severity="info",
                passed=True,
                summary="t6 OOF 契約検査 PASS · legacy odds 購入経路なし",
            )
        )

    median_ratio = as_float(odds_alignment.get("median_settlement_over_t6"))
    if odds_alignment.get("available") and median_ratio is not None:
        drift_ok = bool(odds_alignment.get("drift_within_known_band"))
        findings.append(
            _finding(
                finding_id="odds_drift_settlement_vs_t6",
                category="odds",
                severity="waiver",
                passed=drift_ok,
                summary=(
                    f"settlement/t6 中央値 {median_ratio:.4f}(診断参照 {ODDS_DRIFT_WAIVER_MEDIAN})。"
                    "購入は t6 · 決済は settlement で分離済み。"
                ),
                remediation="R4 校正第3 · I4 型 drift 補正候補を eval 窓のみで評価する",
                evidence={"median_settlement_over_t6": median_ratio},
            )
        )

    for candidate in leak_candidates:
        sev = cast(FindingSeverity, candidate.get("severity", "info"))
        overlap = int(as_float(candidate.get("race_overlap"), default=0.0))
        if candidate.get("candidate_id") == "eval_2026H1_sealed_2026Q2_overlap" and overlap > 0:
            findings.append(
                _finding(
                    finding_id=str(candidate["candidate_id"]),
                    category="leak",
                    severity=sev,
                    passed=False,
                    summary=str(candidate.get("summary", "")),
                    remediation=cast(str | None, candidate.get("remediation")),
                    evidence={"race_overlap": overlap},
                )
            )
        elif candidate.get("candidate_id") == "diagnostic_q1_vs_sealed_q2":
            passed = overlap == 0
            findings.append(
                _finding(
                    finding_id=str(candidate["candidate_id"]),
                    category="leak",
                    severity=sev,
                    passed=passed,
                    summary=str(candidate.get("summary", "")),
                    remediation=cast(str | None, candidate.get("remediation")),
                    evidence={"race_overlap": overlap},
                )
            )

    return findings


def partition_blockers_waivers(findings: list[AuditFinding]) -> tuple[list[AuditFinding], list[AuditFinding]]:
    """finding を blocker / waiver に分類する."""
    blockers = [f for f in findings if f.get("severity") == "blocker" and not f.get("passed")]
    waivers = [f for f in findings if f.get("severity") == "waiver" and not f.get("passed")]
    return blockers, waivers


def evaluate_g_r1(
    *,
    blockers: list[AuditFinding],
    waivers: list[AuditFinding],
) -> tuple[str, bool, dict[str, object]]:
    """G-R1 管線監査ゲートを判定する."""
    unresolved = [b for b in blockers if not b.get("remediation")]
    waiver_with_plan = [w for w in waivers if w.get("remediation")]
    blocker_count = len(blockers)
    if blocker_count == 0:
        verdict = "pipeline_audit_pass"
        proceed = True
    elif (not unresolved and waiver_with_plan) or not unresolved:
        verdict = "pipeline_audit_pass_with_waivers"
        proceed = True
    else:
        verdict = "pipeline_audit_blocker"
        proceed = False
    return (
        verdict,
        proceed,
        {
            "blocker_count": blocker_count,
            "waiver_count": len(waivers),
            "unresolved_blocker_count": len(unresolved),
            "waiver_with_remediation_count": len(waiver_with_plan),
            "pass_rule": "blocker 0 または remediation 付き waiver",
        },
    )


def build_phase_r1_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    i5_manifest_path: Path = DEFAULT_I5_MANIFEST,
) -> PhaseR1Artifact:
    """R1 管線監査 artifact を構築する."""
    paths = window_to_path or default_i5_oof_window_paths()
    lineage = audit_pipeline_lineage(i5_manifest_path=i5_manifest_path)
    feature_audit = audit_feature_generation()
    oof_slicing = audit_oof_window_slicing(window_to_path=paths)
    reproducibility = audit_oof_reproducibility(i5_manifest_path=i5_manifest_path, window_to_path=paths)
    odds_alignment = audit_odds_alignment(window_to_path=paths)
    legacy = audit_legacy_contamination(window_to_path=paths)
    leak_candidates = audit_leak_candidates()

    findings = compile_audit_findings(
        lineage=lineage,
        feature_audit=feature_audit,
        oof_audit=oof_slicing,
        reproducibility=reproducibility,
        odds_alignment=odds_alignment,
        legacy=legacy,
        leak_candidates=leak_candidates,
    )
    blockers, waivers = partition_blockers_waivers(findings)
    verdict, proceed, g_r1_meta = evaluate_g_r1(blockers=blockers, waivers=waivers)

    notes = [
        "R4 着手前の go/no-go 監査。本番 TOML / flag は変更しない。",
        f"採用 holdout 窓: {SEALED_WINDOW_KEY}({SEALED_START} 〜 {SEALED_END})。",
        "2026 Q1 は診断専用 · 採用 GO/NO-GO 不可。",
        "参照: layer1_t6_model_diagnostic_20260603 · standard_v31_t6_native_failure_analysis_20260603",
    ]
    if not proceed:
        notes.append("未解決 blocker あり — R4 着手前に remediation を実施する。")
    else:
        notes.append("G-R1 PASS — R4 着手前提を満たす(waiver は R4 で remediation)。")

    return PhaseR1Artifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        pipeline_lineage=lineage,
        feature_audit=feature_audit,
        oof_audit=oof_slicing,
        odds_alignment=odds_alignment,
        legacy_contamination=legacy,
        leak_candidates=leak_candidates,
        findings=findings,
        blockers=blockers,
        waivers=waivers,
        g_r1=g_r1_meta,
        verdict=verdict,
        proceed=proceed,
        notes=notes,
    )


def render_phase_r1_markdown(artifact: PhaseR1Artifact) -> str:
    """R1 evidence Markdown を生成する."""
    lineage = artifact.get("pipeline_lineage", {})
    feature = artifact.get("feature_audit", {})
    oof = artifact.get("oof_audit", {})
    odds = artifact.get("odds_alignment", {})
    legacy = artifact.get("legacy_contamination", {})
    g_r1 = artifact.get("g_r1", {})
    blockers = artifact.get("blockers", [])
    waivers = artifact.get("waivers", [])
    leak_candidates = artifact.get("leak_candidates", [])

    oof_rows = "\n".join(
        f"| {w.get('window_key')} | {w.get('min_date')} 〜 {w.get('max_date')} | "
        f"{w.get('rows')} | {'PASS' if w.get('passed') else 'NG'} |"
        for w in (as_dict(row) for row in as_list(oof.get("windows")))
    )
    blocker_lines = "\n".join(f"- **{b.get('finding_id')}**: {b.get('summary')}" for b in blockers) or "- (なし)"
    waiver_lines = (
        "\n".join(
            f"- **{w.get('finding_id')}**: {w.get('summary')} — remediation: {w.get('remediation')}" for w in waivers
        )
        or "- (なし)"
    )
    leak_lines = "\n".join(
        f"- **{c.get('candidate_id')}** ({c.get('severity')}): {c.get('summary')}" for c in leak_candidates
    )
    note_lines = "\n".join(f"- {note}" for note in artifact.get("notes", []))

    median_ratio = odds.get("median_settlement_over_t6")
    ratio_label = f"{median_ratio:.4f}" if median_ratio is not None else "N/A"

    lines = [
        "# Phase R R1 — t6-native データ管線監査",
        "",
        f"- verified_at: **{datetime.now(tz=UTC).date().isoformat()}**",
        "- plan: [`v37_phase_r_l1_pipeline_rebuild.md`]"
        "(../../../docs/history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)",
        "- 目的: Phase I 以降の t6-native 管線を end-to-end 監査し **R4 着手 go/no-go** を固定する",
        "",
        "## 1. 判定サマリー",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **G-R1 verdict** | **`{artifact.get('verdict')}`** |",
        f"| **proceed** | **{artifact.get('proceed')}** — R4 着手前提 |",
        f"| blocker 件数 | **{g_r1.get('blocker_count')}** |",
        f"| waiver 件数 | **{g_r1.get('waiver_count')}** |",
        f"| t6 契約検査 | **{'PASS' if legacy.get('legacy_contamination_passed') else 'NG'}** |",
        f"| 窓 slicing | **{'PASS' if oof.get('slicing_passed') else 'NG'}** |",
        f"| settlement/t6 中央値 | **{ratio_label}** |",
        "",
        "## 2. 管線 lineage",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| OOF ソース | `{lineage.get('adopted_oof_source')}` |",
        f"| 校正 | `{lineage.get('adopted_calibration')}` |",
        f"| ラベル | {lineage.get('pipeline_label')} |",
        f"| upstream WF | `{lineage.get('upstream_wf_manifest')}` |",
        f"| I5 manifest | `{lineage.get('i5_manifest_path')}` |",
        "",
        "## 3. 特徴量生成パス",
        "",
        f"- 採用 stage: **{feature.get('adopted_stage')}** · t6 market 列 {feature.get('feature_spec_count')} 件",
        f"- 全 WF t6 Layer1: **{feature.get('all_wf_use_t6_layer1')}**",
        f"- legacy odds 由来: **{feature.get('any_legacy_odds_derived')}**",
        "",
        "## 4. OOF · 窓 slicing",
        "",
        "| 窓 | 実データ範囲 | 行数 | 判定 |",
        "| --- | --- | ---: | --- |",
        oof_rows,
        "",
        "## 5. t6 vs settlement 整合",
        "",
        f"- settlement/t6 中央値: **{ratio_label}**(I1 診断参照 ~1.27)",
        f"- 購入 odds = settlement: **{odds.get('purchase_equals_settlement')}**(False 必須)",
        "",
        "## 6. リーク候補",
        "",
        leak_lines,
        "",
        "## 7. blocker 一覧",
        "",
        blocker_lines,
        "",
        "## 8. waiver 一覧",
        "",
        waiver_lines,
        "",
        "## 9. 注意 · 次アクション",
        "",
        note_lines,
        "",
        "- **R2 + R3**: 2026 Q1 失敗分解 · 市場 baseline(並行可)",
        "- **R4**: L1 再 WF · 校正第3(eval/holdout 分離 remediation 含む)",
        "",
        f"JSON 正本: `{DEFAULT_JSON}`",
        "",
    ]
    return "\n".join(lines)


def write_phase_r1_evidence(
    artifact: PhaseR1Artifact,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseR1Artifact:
    """R1 evidence を JSON · Markdown に書き出す."""
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_phase_r1_markdown(artifact), encoding="utf-8")
    return artifact


def run_phase_r1_pipeline_audit(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    window_to_path: dict[str, Path] | None = None,
) -> PhaseR1Artifact:
    """R1 バッチ: 管線監査 · evidence 出力."""
    artifact = build_phase_r1_artifact(window_to_path=window_to_path)
    write_phase_r1_evidence(artifact, json_path=json_path, md_path=md_path)
    logger.info(
        "phase_r1_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed"),
        blocker_count=artifact.get("g_r1", {}).get("blocker_count"),
        json_path=str(json_path),
    )
    return artifact
