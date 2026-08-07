"""F3 / A4-2: eval_lomo と EV ゲートの同時 shadow 集計.

既存 CAL-LIVE WP-5 観測 JSON から、同一レースで WF / eval_lomo の
「gap 通過 → EV 通過 → 最終 BET」3 段を対比する。本番 TOML は変更しない。
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

APPROACH = "f3_a4_joint_shadow"
DEFAULT_OUTPUT = Path("artifacts/monitoring/guardrail_streak_diagnosis/f3_a4_joint_shadow_20260730.json")

DEFAULT_WP5_SOURCES: tuple[Path, ...] = (
    Path("artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260729_round3.json"),
    Path("artifacts/monitoring/cal_live_1_wp5_shadow_pilot_observation_20260729_round4.json"),
)

# 本番 decision コード → 内部トークン
_PROD_CODE_TO_TOKEN: dict[str, str] = {
    "EV_BELOW_THRESHOLD": "min_race_ev",
    "MIN_CONFIDENCE_GAP": "min_confidence_gap",
    "RACE_TYPE_SKIP": "race_type_skip",
}


def _as_float(value: object, default: float = 0.0) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return default


def _gap_of(row: dict[str, Any], variant: str) -> float | None:
    gaps = row.get("gaps_by_variant")
    if not isinstance(gaps, dict):
        return None
    raw = gaps.get(variant)
    if raw is None:
        return None
    return _as_float(raw)


def _load_ok_rows(sources: list[Path]) -> tuple[list[dict[str, Any]], float]:
    rows: list[dict[str, Any]] = []
    threshold: float | None = None
    for path in sources:
        payload = json.loads(path.read_text(encoding="utf-8"))
        race_rows = payload.get("race_rows")
        if not isinstance(race_rows, list):
            continue
        for raw in race_rows:
            if not isinstance(raw, dict):
                continue
            if raw.get("status") != "ok":
                continue
            row = dict(raw)
            row["_source"] = str(path)
            if threshold is None:
                threshold = _as_float(row.get("production_gap_threshold"), 0.09963795977435588)
            rows.append(row)
    if threshold is None:
        threshold = 0.09963795977435588
    return rows, threshold


def _wf_gate_tokens(row: dict[str, Any]) -> list[str]:
    """本番 dry-run の decision / reason_code からゲートトークンを復元する."""
    if str(row.get("decision") or "") == "BET":
        return []
    code = str(row.get("no_bet_reason_code") or "")
    token = _PROD_CODE_TO_TOKEN.get(code)
    if token is None:
        return ["other"] if code else ["unknown"]
    return [token]


def _eval_gate_tokens(row: dict[str, Any]) -> list[str]:
    reasons = row.get("eval_lomo_portfolio_gate_reasons")
    if not isinstance(reasons, list):
        return ["unknown"]
    return [str(x) for x in reasons]


def _stage_counts(
    *,
    rows: list[dict[str, Any]],
    threshold: float,
    variant: str,
    tokens_fn,
) -> dict[str, Any]:
    n = len(rows)
    gap_pass_rows: list[dict[str, Any]] = []
    for row in rows:
        gap = _gap_of(row, variant)
        if gap is not None and gap >= threshold:
            gap_pass_rows.append(row)

    among_reason_counts: Counter[str] = Counter()
    gap_and_ev_ok = 0
    final_bet = 0
    for row in gap_pass_rows:
        tokens = tokens_fn(row)
        for token in tokens:
            among_reason_counts[token] += 1
        if "min_race_ev" not in tokens:
            gap_and_ev_ok += 1
        if tokens == []:
            final_bet += 1

    # カウンターファクト: gap 通過かつ min_race_ev 以外のゲートが無い
    would_bet_if_ev_waived = 0
    for row in gap_pass_rows:
        tokens = set(tokens_fn(row))
        if tokens <= {"min_race_ev"}:
            would_bet_if_ev_waived += 1

    return {
        "variant": variant,
        "n_races": n,
        "gap_pass_count": len(gap_pass_rows),
        "gap_pass_rate": len(gap_pass_rows) / max(n, 1),
        "gap_and_ev_ok_count": gap_and_ev_ok,
        "gap_and_ev_ok_rate": gap_and_ev_ok / max(n, 1),
        "final_bet_count": final_bet,
        "final_bet_rate": final_bet / max(n, 1),
        "among_gap_pass_reason_counts": dict(among_reason_counts),
        "counterfactual_ignore_min_race_ev_bet_count": would_bet_if_ev_waived,
        "counterfactual_ignore_min_race_ev_bet_rate": would_bet_if_ev_waived / max(n, 1),
    }


def build_joint_shadow_artifact(
    *,
    sources: list[Path] | None = None,
    output_path: Path = DEFAULT_OUTPUT,
) -> dict[str, Any]:
    """WP-5 観測から A4-2 joint shadow 成果物を構築して書き出す."""
    source_paths = list(sources) if sources is not None else list(DEFAULT_WP5_SOURCES)
    rows, threshold = _load_ok_rows(source_paths)
    race_dates = sorted({str(r.get("race_date")) for r in rows if r.get("race_date")})

    wf_stages = _stage_counts(rows=rows, threshold=threshold, variant="wf_default", tokens_fn=_wf_gate_tokens)
    eval_stages = _stage_counts(
        rows=rows,
        threshold=threshold,
        variant="eval_lomo_platt",
        tokens_fn=_eval_gate_tokens,
    )

    # gap のみ改善したレースでの残ゲート
    rescued_by_eval = 0
    rescued_then_ev: Counter[str] = Counter()
    for row in rows:
        wf_gap = _gap_of(row, "wf_default")
        ev_gap = _gap_of(row, "eval_lomo_platt")
        if wf_gap is None or ev_gap is None:
            continue
        if wf_gap < threshold <= ev_gap:
            rescued_by_eval += 1
            tokens = _eval_gate_tokens(row)
            key = "|".join(sorted(tokens)) if tokens else "(empty)"
            rescued_then_ev[key] += 1

    recommendation = {
        "q_f3_1_joint_shadow": "done",
        "q_f3_2_threshold_only": "reject_maintain",
        "q_f3_3_eval_lomo_prod_alone": "reject",
        "q_f3_4_reopen_cal_live_2": "defer_until_ev_lane",
        "production_toml_changed": False,
        "rationale": (
            "eval_lomo は gap 通過率を改善するが、同一チケット EV では最終 BET が 0 のまま。"
            "単独本番切替では F3(見送り率 stop)は解消しない。"
            "次は EV 側レーン(チケット再計算または min_race_ev 感度)の合議起票。"
        ),
    }

    artifact: dict[str, Any] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "sources": [str(p) for p in source_paths],
        "race_dates": race_dates,
        "n_races": len(rows),
        "production_gap_threshold": threshold,
        "note": (
            "min_race_ev は dry-run チケットの expected_return_index を参照する。"
            "eval_lomo は勝率ギャップを変えるが、本 shadow ではチケット EV は本番経路のまま。"
        ),
        "stages_by_variant": {
            "wf_default": wf_stages,
            "eval_lomo_platt": eval_stages,
        },
        "eval_rescues_wf_gap_fail": {
            "count": rescued_by_eval,
            "remaining_gate_multiset": dict(rescued_then_ev),
        },
        "recommendation": recommendation,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    artifact["output_path"] = str(output_path)
    return artifact
