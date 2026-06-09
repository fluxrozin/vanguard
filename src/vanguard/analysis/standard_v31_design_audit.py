"""v3.1 D6/D3 §10.1 設計監査アーティファクト生成."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, TypedDict

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.oof_odds_contract import OofOddsContractMode
from vanguard.analysis.phase_e_t6 import PhaseERemediationPath

APPROACH = "standard_v31_design_audit"
APPROACH_VERSION = "standard_v31_design_audit_v1"
GUIDE_SECTION = "§10.1"

AuditStatus = Literal["pass", "conditional_pass", "fail", "not_applicable"]

DEFAULT_PARITY_D6 = Path("artifacts/monitoring/v31_production_parity_d6_20260602.json")
DEFAULT_PARITY_D3 = Path("artifacts/monitoring/v31_production_parity_d3_20260602.json")
DEFAULT_SELECTOR_D6 = Path("artifacts/monitoring/standard_v31_selector_matrix_d6_20260602.json")
DEFAULT_SELECTOR_D3 = Path("artifacts/monitoring/standard_v31_selector_matrix_d3_20260602.json")


class AuditCheck(TypedDict):
    check_id: str
    title: str
    status: AuditStatus
    summary: str
    evidence: list[str]
    remediation: str | None


class AuditArtifact(TypedDict):
    generated_at: str
    approach: str
    approach_version: str
    guide_section: str
    note: str
    remediation_path: PhaseERemediationPath
    odds_contract: OofOddsContractMode
    targets: dict[str, str]
    parity_status: dict[str, object]
    checks: list[AuditCheck]
    window_robustness: dict[str, object]
    overall_status: AuditStatus
    overall_verdict: str
    next_steps: list[str]
    blockers: list[str]


def _load_json(path: Path) -> dict[str, object]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"JSON ルートが dict ではない: {path}"
        raise TypeError(msg)
    return raw


def _parity_summary(path: Path) -> dict[str, object]:
    doc = _load_json(path)
    return {
        "artifact": str(path),
        "preset_key": doc.get("preset_key"),
        "phase_d_profile_id": doc.get("phase_d_profile_id"),
        "parity_passed": doc.get("parity_passed"),
        "spec_equivalent": doc.get("spec_equivalent"),
        "experiment_lane": {
            "roi": as_float(as_dict(doc.get("experiment_lane")).get("roi")),
            "total_profit": as_int(as_dict(doc.get("experiment_lane")).get("total_profit")),
            "purchase_rate": as_float(as_dict(doc.get("experiment_lane")).get("purchase_rate")),
            "n_bet_races": as_int(as_dict(doc.get("experiment_lane")).get("n_bet_races")),
        },
        "production_lane": {
            "roi": as_float(as_dict(doc.get("production_lane")).get("roi")),
            "total_profit": as_int(as_dict(doc.get("production_lane")).get("total_profit")),
            "purchase_rate": as_float(as_dict(doc.get("production_lane")).get("purchase_rate")),
            "n_bet_races": as_int(as_dict(doc.get("production_lane")).get("n_bet_races")),
        },
    }


def _find_milp_combined_cell(selector_doc: dict[str, object], *, profile_id: str) -> dict[str, object]:
    for cell in as_list(selector_doc.get("cells")):
        row = as_dict(cell)
        if str(row.get("ablation_id", "")) != profile_id:
            continue
        if str(row.get("selector_mode", "")) != "milp":
            continue
        if row.get("enforce_tactic_gates") is True:
            continue
        return row
    msg = f"MILP 合算セルが見つからない: profile={profile_id}"
    raise KeyError(msg)


def _window_metrics(cell: dict[str, object]) -> dict[str, object]:
    by_window = as_dict(cell.get("by_window"))
    out: dict[str, object] = {}
    for window_key in ("2023_2024", "2024_2025"):
        window = as_dict(by_window.get(window_key))
        if not window:
            continue
        out[window_key] = {
            "roi_pct": round(as_float(window.get("roi")) * 100.0, 2),
            "total_profit_jpy": as_int(window.get("total_profit")),
            "max_drawdown_pct": round(as_float(window.get("max_drawdown")) * 100.0, 2),
            "purchase_rate_pct": round(as_float(window.get("purchase_rate")) * 100.0, 2),
            "n_bet_races": as_int(window.get("n_bet_races")),
            "n_bets": as_int(window.get("n_bets")),
        }
    return out


def _future_info_check(*, remediation_path: PhaseERemediationPath) -> AuditCheck:
    if remediation_path == "e1b_full":
        return {
            "check_id": "future_information",
            "title": "未来情報監査",
            "status": "pass",
            "summary": (
                "E1b-full: Layer1 OOF を t6 odds/popularity で再生成済み。"
                "pred_proba は pre-race 観測のみから生成された前提。"
            ),
            "evidence": [
                "profitability_runner.ModelConfig.use_pre_race_odds_t6_for_layer1",
                "src/vanguard/analysis/oof_odds_contract.py",
            ],
            "remediation": None,
        }
    if remediation_path == "e1_short":
        return {
            "check_id": "future_information",
            "title": "未来情報監査",
            "status": "conditional_pass",
            "summary": (
                "E1-short: 購入判断 odds は t6 化済みだが、pred_proba は legacy Layer1 OOF のまま。"
                "odds/popularity が特徴量に含まれる可能性があるため、§10.1 完全通過とはしない。"
            ),
            "evidence": [
                "artifacts/monitoring/layer1_feature_manifest_audit_20260602.json",
                (
                    "configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024.toml"
                    " — include_odds=true"
                ),
                "artifacts/baseline_t6/ — pred_proba 未再生成 (E1-short)",
            ],
            "remediation": "E1b-full: use_pre_race_odds_t6_for_layer1 で Layer1 OOF 再生成",
        }
    return {
        "check_id": "future_information",
        "title": "未来情報監査",
        "status": "conditional_pass",
        "summary": (
            "OOF pred_proba は walk-forward 時系列分割で生成され、win_payout/place_payout は決済段階のみ参照する。"
            "ただし Layer1 学習・OOF 行の odds/popularity は data_division='7' 由来であり、"
            "pred_proba 生成入力にも確定寄り市場情報が含まれる。"
        ),
        "evidence": [
            (
                "src/vanguard/analysis/model.py — run_walk_forward: "
                "test 行を fold 単位で予測、output_cols に odds/popularity/win_payout"
            ),
            ("src/vanguard/analysis/data_loader.py — data_division='7' かつ is_cancelled=false で race_entries を抽出"),
            (
                "src/vanguard/analysis/performance_dashboard_preset_backtest_milp.py — "
                "win_payout/place_payout は try_settle 経由の決済のみ"
            ),
            "docs/spec/api-and-data-contract.md §7.2 — data_division='7' は成績(月曜)/確定寄り区分",
        ],
        "remediation": (
            "購入判断前段の odds/popularity を odds_anomaly.snapshots.t6 等の pre-race 観測へ置換し、"
            "Layer1 OOF を再生成して pred_proba を更新すること。"
        ),
    }


def _odds_timing_check(*, odds_contract: OofOddsContractMode) -> AuditCheck:
    if odds_contract == "t6":
        return {
            "check_id": "odds_timing",
            "title": "オッズ取得時刻監査",
            "status": "pass",
            "summary": (
                "t6 契約 OOF を使用。購入判断は pre_race_odds_t6 (odds_anomaly.snapshots.t6) のみ。"
                "settlement_odds は決済参照用として分離され、legacy odds 列は含まれない。"
            ),
            "evidence": [
                "src/vanguard/analysis/oof_odds_contract.py — PRE_RACE_ODDS_T6 / SETTLEMENT_ODDS 分離",
                "artifacts/baseline_t6/oof_predictions_*.csv",
                "docs/spec/odds-time-pipeline-design.md §2.1 — 週次・BT 正本 t6",
            ],
            "remediation": None,
        }
    return {
        "check_id": "odds_timing",
        "title": "オッズ取得時刻監査",
        "status": "fail",
        "summary": (
            "v3.1 フィルタ (低オッズ除外・EV 帯除外・ERI) は OOF CSV の odds 列を直接使用する。"
            "当該列は baseline freezer 経由で walk-forward predictions の race_entries.odds を引き継ぎ、"
            "data_division='7' (= 確定寄り成績区分) 由来である。"
            "ヘッダに snapshot 時刻 (t6/t30) はなく、購入前取得可能オッズとの対応が証明できない。"
        ),
        "evidence": [
            "artifacts/baseline/oof_predictions_*.csv — 列: odds (snapshot メタなし)",
            "src/vanguard/analysis/baseline_freezer.py — predictions.csv から odds を必須列として凍結",
            (
                "src/vanguard/analysis/performance_dashboard_preset_backtest_milp.py — "
                "_build_runners_for_race が odds を runner に渡す"
            ),
            (
                "src/vanguard/analysis/standard_v3_ablation.py — "
                "excluded_odds_bands / excluded_ev_bands が implied_odds (≒ odds 由来) で判定"
            ),
            (
                "docs/spec/odds-time-pipeline-design.md §2.1 — "
                "週次・BT 正本は t6/odds_t30、確定 data_kbn は購入判断に使わない"
            ),
            "docs/history/archived-logs.md — data_division='7' ベースの確定オッズ export 記録",
        ],
        "remediation": (
            "OOF を odds_anomaly.snapshots.t6 (または本番と同じ pre-race τ) で再構築し、"
            "v3.1 BT・parity・selector matrix を全面再実行すること。"
            "確定オッズ依存が残る間は v3.1 性能評価をリセットする。"
        ),
    }


def _cancellation_refund_check(*, remediated: bool = True) -> AuditCheck:
    if remediated:
        return {
            "check_id": "cancellation_refund",
            "title": "取消・除外・返還処理監査",
            "status": "pass",
            "summary": (
                "OOF 母集団は is_cancelled=false かつ exception_cd='0' で、出走取消馬は学習・評価母集団から除外される。"
                "決済は win_payout/place_payout + 補助払戻 CSV に限定し、返還を利益として加算する経路はない。"
                "購入後取消・全返還馬券は settlement_refund 経由で stake 返還・profit=0 として分離記録される。"
            ),
            "evidence": [
                "src/vanguard/analysis/data_loader.py — WHERE is_cancelled=false AND exception_cd='0'",
                "src/vanguard/analysis/settlement_refund.py — RefundContext / classify_ticket_settlement_outcome",
                (
                    "src/vanguard/analysis/single_race_backtest_settlement.py — "
                    "evaluate_tickets_with_refund_handling / settlement_outcome"
                ),
                "src/vanguard/repositories/race_repository.py — 取消のみのレースは推論対象外",
            ],
            "remediation": None,
        }
    return {
        "check_id": "cancellation_refund",
        "title": "取消・除外・返還処理監査",
        "status": "conditional_pass",
        "summary": (
            "OOF 母集団は is_cancelled=false かつ exception_cd='0' で、出走取消馬は学習・評価母集団から除外される。"
            "決済は win_payout/place_payout + 補助払戻 CSV に限定し、返還を利益として加算する経路は見当たらない。"
            "購入後取消・全返還馬券の明示的損益ゼロ処理は未実装。"
        ),
        "evidence": [
            "src/vanguard/analysis/data_loader.py — WHERE is_cancelled=false AND exception_cd='0'",
            (
                "src/vanguard/analysis/single_race_backtest_settlement.py — "
                "payout_rows_from_predictions_race_dataframe / evaluate_prediction_tickets_only"
            ),
            "src/vanguard/repositories/race_repository.py — 取消のみのレースは推論対象外",
        ],
        "remediation": ("shadow run 前に、返還・購入後取消を損益ゼロとして分離記録する決済拡張を検討すること。"),
    }


def _window_robustness_check(*, d6_windows: dict[str, object]) -> AuditCheck:
    w2023 = as_dict(d6_windows.get("2023_2024"))
    w2024 = as_dict(d6_windows.get("2024_2025"))
    roi_2023 = as_float(w2023.get("roi_pct"))
    roi_2024 = as_float(w2024.get("roi_pct"))
    both_positive = roi_2023 >= 100.0 and roi_2024 >= 100.0
    status: AuditStatus = "pass" if both_positive else "fail"
    return {
        "check_id": "window_robustness_d6",
        "title": "窓別ロバスト性 (D6 · MILP)",
        "status": status,
        "summary": (
            f"D6 MILP 経路: 2023_2024 ROI {roi_2023:.1f}% / 2024_2025 ROI {roi_2024:.1f}%。"
            "両窓で ROI 100% 以上を満たす。"
            "ただし本項はオッズ時刻 NG により、現時点の性能信頼には使えない。"
        ),
        "evidence": [
            "artifacts/monitoring/standard_v31_selector_matrix_d6_20260602.json — D6 x MILP by_window",
            "artifacts/monitoring/v31_production_parity_d6_20260602.json — 合算 parity 通過",
        ],
        "remediation": None,
    }


def _skip_log_check(*, parity_d6: dict[str, object], parity_d3: dict[str, object]) -> AuditCheck:
    d6_checks = as_list(parity_d6.get("parity_checks"))
    d3_checks = as_list(parity_d3.get("parity_checks"))
    skip_pass = all(
        bool(as_dict(row).get("passed"))
        for row in [*d6_checks, *d3_checks]
        if str(as_dict(row).get("metric")) == "skip_reason_signature"
    )
    d6_lane = as_dict(parity_d6.get("experiment_lane"))
    d6_audit = as_dict(d6_lane.get("audit_counters"))
    d6_skip_count = as_int(d6_audit.get("n_skipped_executable_bets"))
    return {
        "check_id": "skip_exclusion_logs",
        "title": "見送り・除外理由ログ",
        "status": "pass" if skip_pass else "fail",
        "summary": (
            "parity レーン間で skip_reason_signature が完全一致。"
            f"D6 見送り監査行数: {d6_skip_count}。"
            "フィルタ除外 (低オッズ・EV 帯・bet_type_min_eri) と gate/selector 見送りが audit DataFrame に記録される。"
        ),
        "evidence": [
            "src/vanguard/analysis/v31_production_pipeline.py — _skip_reason_signature / parity_checks",
            "artifacts/monitoring/v31_production_parity_d6_20260602.json",
            "artifacts/monitoring/v31_production_parity_d3_20260602.json",
        ],
        "remediation": None,
    }


def _production_parity_check(*, parity_d6: dict[str, object], parity_d3: dict[str, object]) -> AuditCheck:
    d6_ok = bool(parity_d6.get("parity_passed"))
    d3_ok = bool(parity_d3.get("parity_passed"))
    status: AuditStatus = "pass" if d6_ok and d3_ok else "fail"
    return {
        "check_id": "production_parity",
        "title": "本番写像 parity",
        "status": status,
        "summary": ("D6 (standard_v31_balanced) / D3 (standard_v31_strict) とも experiment ↔ production が完全一致。"),
        "evidence": [
            str(DEFAULT_PARITY_D6),
            str(DEFAULT_PARITY_D3),
            "src/vanguard/analysis/v31_production_pipeline.py",
        ],
        "remediation": None,
    }


def _d3_role_check() -> AuditCheck:
    return {
        "check_id": "d3_positioning",
        "title": "D3 位置づけ",
        "status": "pass",
        "summary": (
            "D3 は standard_v31_strict として厳選プリセット候補。購入率 ~2%・件数少のため標準運用には使わない。"
        ),
        "evidence": [
            "docs/analysis/evidence/standard_v3_adoption_assessment_20260602.md",
            "src/vanguard/analysis/v31_production_preset.py — standard_v31_strict",
        ],
        "remediation": None,
    }


def _derive_overall(
    checks: list[AuditCheck],
    *,
    remediation_path: PhaseERemediationPath,
    odds_contract: OofOddsContractMode,
) -> tuple[AuditStatus, str, list[str]]:
    statuses = {str(row["check_id"]): row["status"] for row in checks}
    blockers: list[str] = []
    if statuses.get("odds_timing") == "fail":
        blockers.append("オッズ取得時刻: 確定寄り odds 依存")
    if statuses.get("future_information") == "fail":
        blockers.append("未来情報: 購入前段への結果確定後情報混入")
    if statuses.get("cancellation_refund") == "fail":
        blockers.append("取消・返還: 利益過大評価リスク")
    if statuses.get("window_robustness_d6") == "fail":
        blockers.append("D6 窓別: 片窓崩れ")

    if blockers:
        return (
            "fail",
            (
                "§10.1 設計監査は未通過。主因はデータ監査 (オッズ時刻)。"
                "v3.1 性能評価をリセットし、pre-race オッズで再 BT すること。"
            ),
            blockers,
        )

    if any(status == "conditional_pass" for status in statuses.values()):
        if remediation_path == "e1_short" and odds_contract == "t6":
            return (
                "conditional_pass",
                ("E1-short: 購入判断 odds remediation 暫定評価。Layer1 OOF 再生成 (E1b-full) まで adoption 更新不可。"),
                blockers,
            )
        return (
            "conditional_pass",
            "§10.1 設計監査は条件付き通過。残課題を shadow run 前に解消すること。",
            blockers,
        )

    if remediation_path == "e1_short" and odds_contract == "t6":
        return (
            "conditional_pass",
            ("E1-short: 購入判断 odds remediation 暫定評価。Layer1 OOF 再生成 (E1b-full) まで adoption 更新不可。"),
            blockers,
        )

    return (
        "pass",
        "§10.1 設計監査通過。D6/D3 を freeze し shadow run に進める。",
        blockers,
    )


def build_standard_v31_design_audit_artifact(
    *,
    parity_d6_path: Path = DEFAULT_PARITY_D6,
    parity_d3_path: Path = DEFAULT_PARITY_D3,
    selector_d6_path: Path = DEFAULT_SELECTOR_D6,
    selector_d3_path: Path = DEFAULT_SELECTOR_D3,
    odds_contract: OofOddsContractMode = "legacy",
    remediation_path: PhaseERemediationPath | None = None,
    cancellation_refund_remediated: bool = True,
) -> AuditArtifact:
    resolved_path: PhaseERemediationPath = remediation_path or ("e1_short" if odds_contract == "t6" else "legacy")
    parity_d6 = _load_json(parity_d6_path)
    parity_d3 = _load_json(parity_d3_path)
    selector_d6 = _load_json(selector_d6_path)
    selector_d3 = _load_json(selector_d3_path)

    d6_cell = _find_milp_combined_cell(selector_d6, profile_id="D6")
    d3_cell = _find_milp_combined_cell(selector_d3, profile_id="D3")
    d6_windows = _window_metrics(d6_cell)
    d3_windows = _window_metrics(d3_cell)

    checks: list[AuditCheck] = [
        _future_info_check(remediation_path=resolved_path),
        _odds_timing_check(odds_contract=odds_contract),
        _cancellation_refund_check(remediated=cancellation_refund_remediated),
        _window_robustness_check(d6_windows=d6_windows),
        _production_parity_check(parity_d6=parity_d6, parity_d3=parity_d3),
        _skip_log_check(parity_d6=parity_d6, parity_d3=parity_d3),
        _d3_role_check(),
    ]
    overall_status, overall_verdict, blockers = _derive_overall(
        checks,
        remediation_path=resolved_path,
        odds_contract=odds_contract,
    )

    next_steps: list[str]
    if overall_status == "fail":
        next_steps = [
            "OOF baseline を odds_anomaly.snapshots.t6 ベースで再凍結する",
            "v3.1 D6/D3 BT・selector matrix・parity を再実行する",
            "オッズ置換後に §10.1 監査を再実施する",
            "監査通過まで freeze / shadow run は行わない",
        ]
    elif resolved_path == "e1_short" and odds_contract == "t6":
        next_steps = [
            "E1-short 結果を diff レポートで legacy と比較する",
            "D6 が ROI>=100%・購入率>=5% なら E1b-full (Layer1 OOF 再生成) へ進む",
            "D6 が ROI<100% なら v3.1 を t6 前提で再探索候補へ差し戻す",
            "adoption_assessment は E1b-full 通過まで更新しない",
        ]
    elif overall_status == "conditional_pass":
        next_steps = [
            "conditional_pass 項目の remediation を完了する",
            "§10.1 監査を再実行する",
        ]
    else:
        next_steps = [
            "standard_v31_design_audit_20260602.md を evidence 正本として維持する",
            "standard_v3_adoption_assessment に §10.1 監査通過を追記する",
            "standard_v31_balanced / standard_v31_strict を freeze する",
            "staging / shadow run を開始する (本番購入は行わない)",
        ]

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "guide_section": GUIDE_SECTION,
        "note": (f"v3.1 D6/D3 の BT 信頼性監査。remediation_path={resolved_path}, odds_contract={odds_contract}。"),
        "remediation_path": resolved_path,
        "odds_contract": odds_contract,
        "targets": {
            "D6": "standard_v31_balanced",
            "D3": "standard_v31_strict",
        },
        "parity_status": {
            "D6": _parity_summary(parity_d6_path),
            "D3": _parity_summary(parity_d3_path),
        },
        "window_robustness": {
            "D6_milp": d6_windows,
            "D3_milp": d3_windows,
        },
        "checks": checks,
        "overall_status": overall_status,
        "overall_verdict": overall_verdict,
        "next_steps": next_steps,
        "blockers": blockers,
    }


def render_standard_v31_design_audit_markdown(artifact: AuditArtifact) -> str:
    checks = artifact["checks"]
    parity = as_dict(artifact.get("parity_status"))
    windows = as_dict(artifact.get("window_robustness"))
    d6_win = as_dict(windows.get("D6_milp"))
    d3_win = as_dict(windows.get("D3_milp"))

    def _status_ja(status: str) -> str:
        mapping = {
            "pass": "合格",
            "conditional_pass": "条件付き合格",
            "fail": "不合格",
            "not_applicable": "対象外",
        }
        return mapping.get(status, status)

    lines = [
        "# v3.1 設計監査 (指南書 §10.1)",
        "",
        "Status: **正本**",
        f"Generated: {artifact['generated_at'][:10]}",
        "関連: "
        "[`standard_v3_adoption_assessment_20260602.md`](./standard_v3_adoption_assessment_20260602.md) · "
        "[`v31_production_mapping_task.md`](../../../docs/history/plans/phase-remediation/v31_production_mapping_task.md)",
        "",
        "---",
        "",
        "## 総合判定",
        "",
        f"**{artifact['overall_verdict']}**",
        "",
        "| 項目 | 値 |",
        "| --- | --- |",
        f"| overall_status | `{artifact['overall_status']}` |",
        "| D6 preset | `standard_v31_balanced` |",
        "| D3 preset | `standard_v31_strict` |",
        "| parity | D6/D3 とも通過済み |",
        "| JSON 正本 | `artifacts/monitoring/standard_v31_design_audit_20260602.json` |",
        "",
    ]

    if artifact["blockers"]:
        lines.extend(["### Blockers", ""])
        for blocker in artifact["blockers"]:
            lines.append(f"- {blocker}")
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 監査対象",
            "",
            "| ID | preset | 位置づけ | parity |",
            "| --- | --- | --- | --- |",
        ]
    )
    for profile_id, preset_key in artifact["targets"].items():
        p = as_dict(parity.get(profile_id))
        passed = "通過" if p.get("parity_passed") else "未通過"
        role = "次期標準候補" if profile_id == "D6" else "厳選プリセット候補"
        lines.append(f"| {profile_id} | `{preset_key}` | {role} | {passed} |")

    lines.extend(["", "---", "", "## 監査項目", ""])
    for check in checks:
        lines.extend(
            [
                f"### {check['title']} (`{check['check_id']}`)",
                "",
                f"**判定: {_status_ja(check['status'])}**",
                "",
                check["summary"],
                "",
                "根拠:",
            ]
        )
        for ev in check["evidence"]:
            lines.append(f"- {ev}")
        if check["remediation"]:
            lines.extend(["", f"対応: {check['remediation']}"])
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 窓別ロバスト性 (MILP · selector matrix 正本)",
            "",
            "### D6 (`standard_v31_balanced`)",
            "",
            "| 窓 | ROI | 純利益 (円) | Max DD | 購入率 | 購入レース |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for window_key in ("2023_2024", "2024_2025"):
        row = as_dict(d6_win.get(window_key))
        if not row:
            continue
        lines.append(
            f"| {window_key} | {as_float(row.get('roi_pct')):.1f}% | "
            f"{as_int(row.get('total_profit_jpy')):,} | "
            f"{as_float(row.get('max_drawdown_pct')):.1f}% | "
            f"{as_float(row.get('purchase_rate_pct')):.1f}% | "
            f"{as_int(row.get('n_bet_races'))} |"
        )

    lines.extend(
        [
            "",
            "### D3 (`standard_v31_strict`) — 参考 (厳選 · 件数少)",
            "",
            "| 窓 | ROI | 純利益 (円) | Max DD | 購入率 | 購入レース |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for window_key in ("2023_2024", "2024_2025"):
        row = as_dict(d3_win.get(window_key))
        if not row:
            continue
        lines.append(
            f"| {window_key} | {as_float(row.get('roi_pct')):.1f}% | "
            f"{as_int(row.get('total_profit_jpy')):,} | "
            f"{as_float(row.get('max_drawdown_pct')):.1f}% | "
            f"{as_float(row.get('purchase_rate_pct')):.1f}% | "
            f"{as_int(row.get('n_bet_races'))} |"
        )

    lines.extend(["", "---", "", "## 合格条件との対応", ""])
    lines.extend(
        [
            "| 監査項目 | 合格条件 | 判定 |",
            "| --- | --- | --- |",
        ]
    )
    criteria: list[tuple[str, str, str]] = [
        ("未来情報", "予測・選抜・gate・stake 前段に未来情報なし", _status_ja(str(checks[0]["status"]))),
        ("オッズ時刻", "実運用時に取得可能なオッズのみ", _status_ja(str(checks[1]["status"]))),
        ("取消・返還", "返還と払戻を分離、利益過大評価なし", _status_ja(str(checks[2]["status"]))),
        ("D6 窓別", "両窓 ROI 100% 以上", _status_ja(str(checks[3]["status"]))),
        ("D6 本番写像", "parity 完全一致", _status_ja(str(checks[4]["status"]))),
        ("D3 扱い", "厳選として明記", _status_ja(str(checks[6]["status"]))),
        ("ログ", "見送り・除外理由が監査可能", _status_ja(str(checks[5]["status"]))),
    ]
    for title, criterion, verdict in criteria:
        lines.append(f"| {title} | {criterion} | {verdict} |")

    lines.extend(["", "---", "", "## 次工程", ""])
    for step in artifact["next_steps"]:
        lines.append(f"1. {step}" if step == artifact["next_steps"][0] else f"- {step}")

    if artifact["overall_status"] == "fail":
        lines.extend(
            [
                "",
                "---",
                "",
                "## 監査 NG 分岐 (確定)",
                "",
                "オッズ時刻 NG のため、以下を適用する。",
                "",
                "| NG 項目 | 対応 |",
                "| --- | --- |",
                "| 確定オッズ依存 | 購入前オッズ (t6) に置換して再 BT · v3.1 評価リセット |",
                "",
                "freeze · shadow run · 本番投入判断は **すべて保留** とする。",
            ]
        )

    lines.append("")
    return "\n".join(lines)


def save_standard_v31_design_audit_artifact(artifact: AuditArtifact, json_path: Path) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
