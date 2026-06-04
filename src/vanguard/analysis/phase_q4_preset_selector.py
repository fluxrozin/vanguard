"""Phase Q4: プリセット · selector 再設計 · G-Q4 構造ゲート."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import structlog

from vanguard.analysis.layer1_t6_q2_calibration import _run_pro_quint_backtest
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_q3_execution_layer import Q2_ADOPTED_METHOD, resolve_q2_c8_window_paths
from vanguard.services.tactic_profile import Q4_SEALED_TACTICS, is_tactic_sealed_for_q4

logger = structlog.get_logger()

Q3_BASELINE_BT_JSON = Path(f"artifacts/monitoring/phase_q_q3_pro_quint_bt_{Q2_ADOPTED_METHOD}_20260604.json")

DEFAULT_JSON = Path("artifacts/monitoring/phase_q_q4_preset_selector_20260604.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_q_q4_preset_selector_20260604.md")
DEFAULT_Q4_BT_JSON = Path(f"artifacts/monitoring/phase_q_q4_pro_quint_bt_{Q2_ADOPTED_METHOD}_20260604.json")

G4_OVERLAP_TARGET = 0.50
PRESET_KEY_CONSERVATIVE = "conservative"
PRESET_KEY_DIVERSIFIED = "diversified"
PRESET_KEY_AGGRESSIVE = "aggressive"
PRESET_KEY_STANDARD = "standard"
DASHBOARD_SEALED_KEY = "diversified"
DASHBOARD_SEALED_TACTIC = "diversify"


class PhaseQ4Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    q3_baseline_bt_path: str
    q4_bt: dict[str, object]
    g_q4: dict[str, object]
    profile_changes: dict[str, object]
    notes: list[str]


def _preset_metrics(artifact: dict[str, object], key: str) -> dict[str, object]:
    lt = as_dict(artifact.get("longterm"))
    for row in as_list(lt.get("presets")):
        block = as_dict(row)
        if block.get("key") == key:
            return block
    return {}


def _skip_executable_recovery_pct(artifact: dict[str, object], preset_key: str) -> float | None:
    skip_metrics = as_dict(artifact.get("skip_metrics"))
    block = as_dict(skip_metrics.get(preset_key))
    virt = as_dict(block.get("virtual_skipped_executable"))
    val = virt.get("recovery_rate_pct")
    return float(val) if isinstance(val, (int, float)) else None


def _pairwise_overlap_pct(artifact: dict[str, object], key_a: str, key_b: str) -> float | None:
    guide = as_dict(artifact.get("guide_comparison_stats"))
    for row in as_list(guide.get("pairwise")):
        block = as_dict(row)
        a = str(block.get("a", ""))
        b = str(block.get("b", ""))
        if {a, b} != {key_a, key_b}:
            continue
        ov = as_dict(block.get("bet_overlap"))
        pct = ov.get("overlap_pct_of_a")
        if key_a != a and isinstance(ov.get("overlap_pct_of_b"), (int, float)):
            pct = ov.get("overlap_pct_of_b")
        return float(pct) if isinstance(pct, (int, float)) else None
    return None


def evaluate_g_q4(*, bt_artifact: dict[str, object]) -> dict[str, object]:
    """G-Q4 構造ゲート (保守 DD · 分散封印/見送り · 積極 vs 保守重複)."""
    std = _preset_metrics(bt_artifact, PRESET_KEY_STANDARD)
    con = _preset_metrics(bt_artifact, PRESET_KEY_CONSERVATIVE)
    div = _preset_metrics(bt_artifact, PRESET_KEY_DIVERSIFIED)

    std_dd = as_float(std.get("max_drawdown"), default=-999.0)
    con_dd = as_float(con.get("max_drawdown"), default=-999.0)
    con_purchase = as_float(con.get("purchase_rate"), default=0.0)
    div_purchase_roi = as_float(div.get("roi"), default=0.0)
    div_skip_rec = _skip_executable_recovery_pct(bt_artifact, PRESET_KEY_DIVERSIFIED)
    overlap = _pairwise_overlap_pct(bt_artifact, PRESET_KEY_CONSERVATIVE, PRESET_KEY_AGGRESSIVE)

    conservative_dd_ok = con_dd >= std_dd - 1e-9
    diversify_sealed = is_tactic_sealed_for_q4(DASHBOARD_SEALED_TACTIC)
    if diversify_sealed:
        diversify_skip_ok = True
        diversify_verdict = "SEALED_WAIVER"
    elif div_skip_rec is None:
        diversify_skip_ok = False
        diversify_verdict = "NG_NO_DATA"
    else:
        div_purchase_rec = div_purchase_roi * 100.0
        diversify_skip_ok = div_skip_rec < div_purchase_rec
        diversify_verdict = "PASS" if diversify_skip_ok else "NG_SKIP_INVERSION"

    overlap_ok = overlap is not None and overlap < G4_OVERLAP_TARGET
    overlap_verdict = "PASS" if overlap_ok else ("NG_NO_DATA" if overlap is None else "NG_OVERLAP")

    mandatory = conservative_dd_ok and diversify_skip_ok and overlap_ok
    verdict = "PASS" if mandatory else "NG"

    return {
        "verdict": verdict,
        "checks": {
            "conservative_max_dd_lte_standard": conservative_dd_ok,
            "diversify_skip_recovery_lt_purchase": diversify_skip_ok,
            "aggressive_vs_conservative_overlap_lt_50pct": overlap_ok,
        },
        "metrics": {
            "standard_max_drawdown": std_dd,
            "conservative_max_drawdown": con_dd,
            "conservative_purchase_rate": con_purchase,
            "diversified_purchase_roi_pct": div_purchase_roi * 100.0,
            "diversified_skip_executable_recovery_pct": div_skip_rec,
            "aggressive_vs_conservative_overlap_pct_of_a": overlap * 100.0 if overlap is not None else None,
            "overlap_target_pct": G4_OVERLAP_TARGET * 100.0,
        },
        "sub_verdicts": {
            "conservative_dd": "PASS" if conservative_dd_ok else "NG",
            "diversify": diversify_verdict,
            "aggressive_conservative_overlap": overlap_verdict,
        },
        "sealed_tactics": sorted(Q4_SEALED_TACTICS),
    }


def build_phase_q4_artifact(
    *,
    q4_bt_output: Path | None = None,
    q3_baseline_path: Path | None = None,
) -> PhaseQ4Artifact:
    """Q4 プロファイル変更後の pro_quint BT と G-Q4 判定 artifact."""
    window_paths = resolve_q2_c8_window_paths()
    q4_out = q4_bt_output or DEFAULT_Q4_BT_JSON
    q4_summary = _run_pro_quint_backtest(window_paths, method_id="q4_preset_selector", output_path=q4_out)

    q3_path = q3_baseline_path or Q3_BASELINE_BT_JSON
    q4_bt_raw: dict[str, object] = {}
    if q4_out.is_file():
        q4_bt_raw = json.loads(q4_out.read_text(encoding="utf-8"))

    g_q4 = evaluate_g_q4(bt_artifact=q4_bt_raw)

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "phase_q4_preset_selector",
        "q3_baseline_bt_path": str(q3_path),
        "q4_bt": q4_summary,
        "g_q4": g_q4,
        "profile_changes": {
            "conservative": {
                "budget_ratio": 0.38,
                "min_eri_add": 0.20,
                "min_tickets_gate": 1,
                "max_tickets_ceiling": 4,
                "focus": "show 中心 · 低予算 · DD ≤ 標準",
            },
            "aggressive": {
                "min_eri_add": -0.02,
                "min_tickets_gate": 2,
                "focus": "win/quinella/exacta · 保守との券種差別化",
            },
            "diversify": {
                "status": "sealed",
                "sealed_tactics": sorted(Q4_SEALED_TACTICS),
                "reason": "見送り逆転 (S04) · Q6 まで再設計待ち",
            },
            "gamble": {"status": "unchanged", "note": "単勝 sensitivity のみ · Q6 まで採用判断禁止"},
            "normalize_budget": "budget_ratio 維持 (single_race_max_bet_per_race = min(cap, b_disp))",
        },
        "notes": [
            "L1=c8 固定 · L3=Q3 済 · L4=プリセット/selector 再設計",
            "eval 窓 ROI は採用根拠にしない (Q6 holdout 待ち)",
            "分散は BT 参照用にプロファイル維持 · 本番参戦は封印",
        ],
    }


def render_phase_q4_markdown(artifact: PhaseQ4Artifact) -> str:
    """Phase Q4 evidence Markdown."""
    g_q4 = as_dict(artifact.get("g_q4"))
    checks = as_dict(g_q4.get("checks"))
    metrics = as_dict(g_q4.get("metrics"))
    sub = as_dict(g_q4.get("sub_verdicts"))
    q4 = as_dict(artifact.get("q4_bt"))
    changes = as_dict(artifact.get("profile_changes"))

    lines = [
        "# Phase Q Q4 — プリセット · selector 再設計",
        "",
        f"- generated_at: `{artifact.get('generated_at')}`",
        f"- Q3 baseline BT: `{artifact.get('q3_baseline_bt_path')}`",
        f"- Q4 BT JSON: `{q4.get('output_path')}`",
        f"- **G-Q4**: **{g_q4.get('verdict')}**",
        "",
        "## 1. プロファイル変更",
        "",
        "| 戦術 | 変更 |",
        "| --- | --- |",
    ]
    for key in ("conservative", "aggressive", "diversify", "gamble"):
        block = as_dict(changes.get(key))
        if block.get("status") == "sealed":
            lines.append(f"| {key} | **封印** — {block.get('reason')} |")
        elif block.get("status") == "unchanged":
            lines.append(f"| {key} | 変更なし — {block.get('note')} |")
        else:
            lines.append(f"| {key} | {block.get('focus')} |")

    norm = as_dict(changes.get("normalize_budget"))
    if norm:
        lines.append(f"| 予算正規化 | {norm} |")

    lines.extend(
        [
            "",
            "## 2. G-Q4 構造ゲート",
            "",
            "| 条件 | 結果 | 値 |",
            "| --- | --- | --- |",
            f"| 保守 Max DD ≤ 標準 | {sub.get('conservative_dd')} | "
            f"保守 {metrics.get('conservative_max_drawdown')} / 標準 {metrics.get('standard_max_drawdown')} |",
            f"| 分散 見送り < 購入 (S04) | {sub.get('diversify')} | "
            f"見送り {metrics.get('diversified_skip_executable_recovery_pct')}% / "
            f"購入 {metrics.get('diversified_purchase_roi_pct')}% |",
            f"| 積極 vs 保守 重複 < 50% | {sub.get('aggressive_conservative_overlap')} | "
            f"{metrics.get('aggressive_vs_conservative_overlap_pct_of_a')}% |",
            "",
            "## 3. チェック一覧",
            "",
        ]
    )
    for name, ok in checks.items():
        mark = "✅" if ok else "❌"
        lines.append(f"- {mark} `{name}`")

    lines.extend(
        [
            "",
            "## 4. 再現",
            "",
            "```bash",
            "uv run task analysis:run-phase-q4-preset-batch",
            "```",
        ]
    )
    for note in artifact.get("notes") or []:
        lines.append(f"- {note}")
    return "\n".join(lines) + "\n"


def run_phase_q4_preset_batch(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    q4_bt_output: Path | None = None,
) -> PhaseQ4Artifact:
    """Q4 バッチ: BT 実行 · G-Q4 判定 · evidence 出力."""
    artifact = build_phase_q4_artifact(q4_bt_output=q4_bt_output)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_phase_q4_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_q4_batch_complete",
        g_q4=as_dict(artifact.get("g_q4")).get("verdict"),
        json=str(json_path),
    )
    return artifact
