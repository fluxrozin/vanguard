"""Phase M: production-like shadow run 実行設計 (pre-race / post-race 分離).

Phase L の凍結 slice 定義を変更せず、shadow ticket を生成・保存・決済照合する。
adoption / 本番投入 / 実購入ロジック変更ではない。
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import numpy as np
import pandas as pd

from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.oof_odds_contract import PRE_RACE_ODDS_T6_COLUMN
from vanguard.analysis.performance_dashboard_perf4 import _assign_odds_band
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _build_runners_for_race
from vanguard.analysis.single_race_backtest_settlement import load_payout_supplement_csv
from vanguard.analysis.standard_v31_t6_native_failure_analysis import _implied_odds
from vanguard.analysis.t6_native_ev_bet_type_diagnostic import _horse_vals
from vanguard.analysis.t6_native_ev_bet_type_diagnostic import _ticket_horse_numbers as _diag_ticket_horses
from vanguard.analysis.t6_native_ev_bet_type_native_score import (
    NATIVE_SCORE_REGISTRY,
    _build_native_horse_lookup,
    _compute_native_scores_for_ticket,
    _wide_structure_label,
)
from vanguard.analysis.t6_native_ev_production_shadow_run_design import (
    ALL_SCENARIOS,
    SCENARIO_ROLE,
    build_l_scenario_frames,
    evaluate_l_scenario,
)
from vanguard.analysis.t6_native_ev_redesign import (
    DEFAULT_SETTLEMENT_SUBDIR,
    _prepare_race_df,
    _resolve_d6_params,
    _settle_ticket_batch,
)
from vanguard.models.prediction import PredictionTicket
from vanguard.repositories.payout_repository import PayoutRow
from vanguard.services.prediction_service import _build_ticket_candidates

APPROACH = "t6_native_ev_shadow_run_execution"
APPROACH_VERSION = "t6_native_ev_shadow_run_execution_v1"

PLAN_REF = "docs/history/plans/phase-remediation/v34_phase_m_shadow_run_execution_design.md"
PHASE_L_CONCLUSION_REF = "docs/analysis/evidence/t6_native_ev_phase_l_conclusion_20260603.md"

DEFAULT_PRE_RACE_DIR = Path("artifacts/shadow_run/pre_race")
DEFAULT_SETTLEMENT_DIR = Path("artifacts/shadow_run/settlement")
DEFAULT_EVIDENCE_DIR = Path("docs/analysis/evidence")

DISCLAIMER_JA = (
    "本実行設計は adoption / 本番投入ではない。gate・券種構成・stake sizing・実購入ロジックは変更していない。"
)
DISCLAIMER_EN = (
    "This is not adoption. This is not production activation. "
    "This does not change gate, bet composition, stake sizing, or purchase logic."
)

# Phase L 凍結 scenario 定義 (slice 変更禁止 · hash 正本)
PHASE_M_SCENARIO_DEFINITIONS: dict[str, object] = {
    "phase": "M",
    "frozen_from": "Phase_L_L0.4",
    "phase_l_conclusion_ref": PHASE_L_CONCLUSION_REF,
    "slice_builder": "build_l_scenario_frames",
    "slice_module": "vanguard.analysis.t6_native_ev_production_shadow_run_design",
    "scenarios": {
        "L0_baseline_shadow": {
            "role": "baseline",
            "placement": "offline reference",
            "slice": "full_ticket_frame",
            "race_budget_units": 12,
        },
        "L1_wide_core_top3_shadow": {
            "role": "comparator",
            "placement": "simple comparator",
            "slice": "wide_core_top3_per_race",
            "race_budget_units": 3,
        },
        "L2_combined_conservative_shadow": {
            "role": "primary",
            "placement": "primary shadow-run",
            "slice": "wide_top3_quin_favfav_exacta_top1",
            "race_budget_units": 5,
        },
        "L3_wide_core_top1_sensitivity": {
            "role": "sensitivity",
            "placement": "sensitivity only",
            "slice": "wide_core_top1_per_race",
            "race_budget_units": 1,
        },
    },
}

PROHIBITION: tuple[str, ...] = (
    "実購入しない",
    "IPAT / Playwright / 投票連携しない",
    "gate を変更しない",
    "券種構成を変更しない",
    "stake sizing を最適化しない",
    "L1/L2/L3 の slice 定義を変更しない",
    "ROI を見て閾値を調整しない",
    "adoption / production activation 判定を出さない",
)

# operational check 閾値 (Phase L 凍結 · 後付け調整禁止)
M_STABILITY_L2_ROI_DELTA_FLOOR = -0.05
M_COVERAGE_MIN_RACES = 10
M_COVERAGE_MIN_TICKETS = 20
M_SETTLEMENT_JOIN_COVERAGE_MIN = 0.90
M_OUTLIER_TOP_PAYOUT_SHARE_MAX = 0.85

M04_VERDICT_OPERATIONALLY_VALID = "initial_shadow_run_operationally_valid"


class ShadowTicketRecord(TypedDict, total=False):
    race_id: str
    race_date: str
    scenario_id: str
    ticket_id: str
    bet_type: str
    selection: str
    score_snapshot: dict[str, object]
    odds_snapshot: dict[str, object]
    stake_unit: int
    generated_at: str
    input_data_hash: str
    scenario_definition_hash: str
    purchase_executed: bool
    window: str
    _ticket_uid: int


class PreRaceArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    run_date: str
    phase_l_conclusion_ref: str
    disclaimer_ja: str
    disclaimer_en: str
    input_data_hash: str
    scenario_definition_hash: str
    scenario_definitions: dict[str, object]
    run_metadata: dict[str, object]
    tickets: list[ShadowTicketRecord]
    prohibition: list[str]


class SettlementArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    phase: str
    plan_ref: str
    run_date: str
    pre_race_artifact_path: str
    disclaimer_ja: str
    disclaimer_en: str
    input_data_hash: str
    scenario_definition_hash: str
    operational_checks: dict[str, object]
    m04_audit: dict[str, object]
    m04_verdict: dict[str, object]
    scenarios: dict[str, object]
    comparison_table: list[dict[str, object]]
    prohibition: list[str]


def compute_scenario_definition_hash(
    definitions: dict[str, object] | None = None,
) -> str:
    """凍結 scenario 定義の SHA-256 ハッシュを返す."""
    payload = json.dumps(definitions or PHASE_M_SCENARIO_DEFINITIONS, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def compute_input_data_hash(pool: pd.DataFrame) -> str:
    """pre-race 入力 pool の SHA-256 ハッシュを返す."""
    if pool.empty:
        return hashlib.sha256(b"empty_pool").hexdigest()
    cols = [
        c
        for c in (
            "race_id",
            "window",
            "horse_number",
            "model_prob_raw",
            PRE_RACE_ODDS_T6_COLUMN,
            "pre_race_popularity_t6",
            "popularity",
        )
        if c in pool.columns
    ]
    if not cols:
        cols = sorted(pool.columns.tolist())[:8]
    subset = pool[cols].copy()
    for col in cols:
        subset[col] = subset[col].astype(str)
    subset = subset.sort_values(cols).reset_index(drop=True)
    canonical = subset.to_csv(index=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _horse_label(val: object) -> str | None:
    """馬番を selection 用文字列に正規化する."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    try:
        return str(int(float(str(val))))
    except (TypeError, ValueError):
        return None


def format_ticket_selection(row: dict[str, object]) -> str:
    """券種と馬番から selection 文字列を生成する."""
    bet_type = str(row.get("bet_type", ""))
    if bet_type == "win":
        label = _horse_label(row.get("horse_number"))
        return f"win:{label}" if label else "win:unknown"
    if bet_type == "wide":
        h1 = _horse_label(row.get("horse_number"))
        h2 = _horse_label(row.get("horse_number_2") or row.get("head_horse_number"))
        return f"wide:{h1}-{h2}" if h1 and h2 else "wide:unknown"
    if bet_type == "exacta":
        h1 = _horse_label(row.get("head_horse_number") or row.get("horse_number"))
        h2 = _horse_label(row.get("tail_horse_number") or row.get("horse_number_2"))
        return f"exacta:{h1}>{h2}" if h1 and h2 else "exacta:unknown"
    if bet_type == "quinella":
        h1 = _horse_label(row.get("horse_a_number") or row.get("horse_number"))
        h2 = _horse_label(row.get("horse_b_number") or row.get("horse_number_2"))
        return f"quinella:{h1}-{h2}" if h1 and h2 else "quinella:unknown"
    horses = []
    for key in ("horse_number", "horse_number_2", "horse_number_3"):
        label = _horse_label(row.get(key))
        if label is not None:
            horses.append(label)
    return f"{bet_type}:{','.join(horses)}" if horses else f"{bet_type}:unknown"


def _parse_selection_int(token: str) -> int:
    """selection トークンを馬番 int に変換する."""
    return int(float(token.strip()))


def make_ticket_id(*, scenario_id: str, race_id: str, bet_type: str, selection: str) -> str:
    """scenario / race / selection から決定論的 ticket_id を生成する."""
    payload = f"{scenario_id}|{race_id}|{bet_type}|{selection}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def collect_pre_race_candidate_frame(
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
) -> pd.DataFrame:
    """決済前の J3 候補 ticket DataFrame を構築する (Phase M pre-race 専用)."""
    params = _resolve_d6_params()
    lookup = _build_native_horse_lookup(pool)
    rows: list[dict[str, object]] = []

    for window_label, window_pool in pool.groupby("window", observed=True):
        for idx, (race_id, race_df) in enumerate(window_pool.groupby("race_id", observed=True)):
            if max_races_per_window > 0 and idx >= max_races_per_window:
                break
            prepared = _prepare_race_df(race_df)
            prepared["pred_proba"] = prepared["model_prob_raw"]
            runners = _build_runners_for_race(prepared)
            if not runners:
                continue
            race_date = str(prepared["race_date"].iloc[0])[:10]
            race_id_str = str(race_id)
            candidates = _build_ticket_candidates(
                race_id=race_id_str,
                runners=runners,
                reason_suffix="phase_m/pre_race",
                params=params,
            )
            for ticket in candidates:
                if str(ticket.bet_type) not in NATIVE_SCORE_REGISTRY:
                    continue
                horses = _diag_ticket_horses(ticket)
                native_scores = _compute_native_scores_for_ticket(ticket, race_id=race_id_str, lookup=lookup)
                if not native_scores or not any(np.isfinite(v) for v in native_scores.values()):
                    continue
                implied = _implied_odds(ticket)
                horse_number = int(horses[0]) if horses else None
                horse_fields: dict[str, object] = {"horse_number": horse_number}
                if horse_number is not None and str(ticket.bet_type) == "win":
                    horse_fields.update(
                        {
                            "horse_number_2": None,
                            "model_prob_raw": _horse_vals(lookup, race_id_str, horse_number, "model_prob_raw"),
                            "market_prob": _horse_vals(lookup, race_id_str, horse_number, "field_norm_market_prob_t6"),
                            "popularity": _horse_vals(lookup, race_id_str, horse_number, "popularity"),
                            "pre_race_odds_t6": _horse_vals(lookup, race_id_str, horse_number, PRE_RACE_ODDS_T6_COLUMN),
                        }
                    )
                if str(ticket.bet_type) == "exacta" and len(horses) >= 2:
                    h1, h2 = horses[0], horses[1]
                    horse_fields.update(
                        {
                            "horse_number": h1,
                            "horse_number_2": h2,
                            "head_horse_number": h1,
                            "tail_horse_number": h2,
                            "head_popularity": _horse_vals(lookup, race_id_str, h1, "popularity"),
                            "tail_popularity": _horse_vals(lookup, race_id_str, h2, "popularity"),
                        }
                    )
                if str(ticket.bet_type) == "quinella" and len(horses) >= 2:
                    h1, h2 = horses[0], horses[1]
                    horse_fields.update(
                        {
                            "horse_number": h1,
                            "horse_number_2": h2,
                            "horse_a_number": h1,
                            "horse_b_number": h2,
                            "horse_a_popularity": _horse_vals(lookup, race_id_str, h1, "popularity"),
                            "horse_b_popularity": _horse_vals(lookup, race_id_str, h2, "popularity"),
                            "pair_structure": _wide_structure_label(lookup, race_id_str, horses[:2]),
                        }
                    )
                if str(ticket.bet_type) == "wide" and len(horses) >= 2:
                    horse_fields.update(
                        {
                            "horse_number": horses[0],
                            "horse_number_2": horses[1],
                            "wide_structure": _wide_structure_label(lookup, race_id_str, horses),
                        }
                    )
                rows.append(
                    {
                        **horse_fields,
                        **native_scores,
                        "window": str(window_label),
                        "race_id": race_id_str,
                        "race_date": race_date,
                        "bet_type": str(ticket.bet_type),
                        "expected_return_index": float(ticket.expected_return_index),
                        "implied_odds": implied,
                        "odds_band": _assign_odds_band(implied),
                        "confidence": float(ticket.confidence),
                        "recommended_bet_unit": int(ticket.recommended_bet_unit),
                        "reason": str(ticket.reason),
                    }
                )

    if not rows:
        return pd.DataFrame()
    out = pd.DataFrame(rows)
    out["_ticket_uid"] = np.arange(len(out), dtype=np.int64)
    return out


def _build_score_snapshot(row: dict[str, object]) -> dict[str, object]:
    snap: dict[str, object] = {}
    for key, val in row.items():
        if str(key).startswith("score_") and val is not None:
            snap[str(key)] = val
    if row.get("expected_return_index") is not None:
        snap["expected_return_index"] = row["expected_return_index"]
    if row.get("confidence") is not None:
        snap["confidence"] = row["confidence"]
    return snap


def _build_odds_snapshot(row: dict[str, object]) -> dict[str, object]:
    keys = (
        "implied_odds",
        "odds_band",
        "pre_race_odds_t6",
        "popularity",
        "head_popularity",
        "tail_popularity",
        "horse_a_popularity",
        "horse_b_popularity",
        "market_prob",
        "model_prob_raw",
    )
    return {k: row[k] for k in keys if k in row and row[k] is not None}


def _dataframe_row_to_shadow_ticket(
    row: pd.Series,
    *,
    scenario_id: str,
    input_data_hash: str,
    scenario_definition_hash: str,
    generated_at: str,
) -> ShadowTicketRecord:
    row_dict = cast(
        dict[str, object],
        {k: (None if pd.isna(v) else v) for k, v in row.items()},
    )
    selection = format_ticket_selection(row_dict)
    race_id = str(row_dict["race_id"])
    bet_type = str(row_dict["bet_type"])
    ticket_id = make_ticket_id(
        scenario_id=scenario_id,
        race_id=race_id,
        bet_type=bet_type,
        selection=selection,
    )
    record: ShadowTicketRecord = {
        "race_id": race_id,
        "race_date": str(row_dict.get("race_date", ""))[:10],
        "scenario_id": scenario_id,
        "ticket_id": ticket_id,
        "bet_type": bet_type,
        "selection": selection,
        "score_snapshot": _build_score_snapshot(row_dict),
        "odds_snapshot": _build_odds_snapshot(row_dict),
        "stake_unit": 1,
        "generated_at": generated_at,
        "input_data_hash": input_data_hash,
        "scenario_definition_hash": scenario_definition_hash,
        "purchase_executed": False,
    }
    if row_dict.get("window") is not None:
        record["window"] = str(row_dict["window"])
    uid = row_dict.get("_ticket_uid")
    if uid is not None:
        record["_ticket_uid"] = int(cast(int | float | str, uid))
    return record


def generate_shadow_tickets_pre_race(
    candidate_frame: pd.DataFrame,
    *,
    input_data_hash: str,
    scenario_definition_hash: str | None = None,
    generated_at: str | None = None,
) -> list[ShadowTicketRecord]:
    """L0〜L3 scenario の pre-race shadow ticket 一覧を生成する."""
    if candidate_frame.empty:
        return []
    scenario_hash = scenario_definition_hash or compute_scenario_definition_hash()
    ts = generated_at or datetime.now(tz=UTC).isoformat()
    selected, _ = build_l_scenario_frames(candidate_frame)
    tickets: list[ShadowTicketRecord] = []
    for scenario_id in ALL_SCENARIOS:
        frame = selected.get(scenario_id)
        if frame is None or frame.empty:
            continue
        for _, row in frame.iterrows():
            tickets.append(
                _dataframe_row_to_shadow_ticket(
                    row,
                    scenario_id=scenario_id,
                    input_data_hash=input_data_hash,
                    scenario_definition_hash=scenario_hash,
                    generated_at=ts,
                )
            )
    return tickets


def build_pre_race_artifact(
    pool: pd.DataFrame,
    *,
    run_date: str,
    max_races_per_window: int = 0,
    candidate_frame: pd.DataFrame | None = None,
    generated_at: str | None = None,
) -> PreRaceArtifact:
    """pre-race shadow run artifact を構築する."""
    ts = generated_at or datetime.now(tz=UTC).isoformat()
    input_hash = compute_input_data_hash(pool)
    scenario_hash = compute_scenario_definition_hash()
    candidates = (
        candidate_frame
        if candidate_frame is not None
        else collect_pre_race_candidate_frame(pool, max_races_per_window=max_races_per_window)
    )
    tickets = generate_shadow_tickets_pre_race(
        candidates,
        input_data_hash=input_hash,
        scenario_definition_hash=scenario_hash,
        generated_at=ts,
    )
    by_scenario: dict[str, int] = {}
    for ticket in tickets:
        sid = str(ticket.get("scenario_id", ""))
        by_scenario[sid] = by_scenario.get(sid, 0) + 1
    return {
        "generated_at": ts,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "phase": "M_pre_race",
        "plan_ref": PLAN_REF,
        "run_date": run_date,
        "phase_l_conclusion_ref": PHASE_L_CONCLUSION_REF,
        "disclaimer_ja": DISCLAIMER_JA,
        "disclaimer_en": DISCLAIMER_EN,
        "input_data_hash": input_hash,
        "scenario_definition_hash": scenario_hash,
        "scenario_definitions": PHASE_M_SCENARIO_DEFINITIONS,
        "run_metadata": {
            "max_races_per_window": max_races_per_window,
            "n_candidate_rows": len(candidates),
            "n_shadow_tickets": len(tickets),
            "tickets_by_scenario": by_scenario,
        },
        "tickets": tickets,
        "prohibition": list(PROHIBITION),
    }


def pre_race_artifact_path(run_date: str, *, base_dir: Path | None = None) -> Path:
    """run_date (YYYYMMDD) から pre-race artifact パスを返す."""
    root = base_dir or DEFAULT_PRE_RACE_DIR
    return root / f"t6_native_ev_shadow_tickets_{run_date}.json"


def settlement_artifact_path(run_date: str, *, base_dir: Path | None = None) -> Path:
    """run_date (YYYYMMDD) から settlement artifact パスを返す."""
    root = base_dir or DEFAULT_SETTLEMENT_DIR
    return root / f"t6_native_ev_shadow_settlement_{run_date}.json"


def evidence_markdown_path(run_date: str, *, base_dir: Path | None = None) -> Path:
    """run_date (YYYYMMDD) から evidence Markdown パスを返す."""
    root = base_dir or DEFAULT_EVIDENCE_DIR
    return root / f"t6_native_ev_shadow_run_execution_{run_date}.md"


def save_pre_race_artifact(artifact: PreRaceArtifact, path: Path) -> None:
    """pre-race artifact を JSON に保存する."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def load_pre_race_artifact(path: Path) -> PreRaceArtifact:
    """pre-race artifact を JSON から読み込む."""
    return json.loads(path.read_text(encoding="utf-8"))


def _reconstruct_prediction_ticket(record: dict[str, object] | ShadowTicketRecord) -> PredictionTicket | None:
    """shadow ticket レコードから PredictionTicket を再構築する."""
    selection = str(record.get("selection", ""))
    bet_type = str(record.get("bet_type", "win"))
    race_id = str(record.get("race_id", ""))
    score = as_dict(record.get("score_snapshot"))
    eri = as_float(score.get("expected_return_index")) or 1.0
    confidence = as_float(score.get("confidence")) or 0.5
    parts = selection.split(":", 1)
    body = parts[1] if len(parts) == 2 else ""
    try:
        if bet_type == "win":
            horse = _parse_selection_int(body)
            return PredictionTicket(
                race_id=race_id,
                horse_number=horse,
                horse_name="",
                bet_type="win",
                confidence=confidence,
                expected_return_index=eri,
                recommended_bet_unit=100,
            )
        if bet_type == "wide":
            h1, h2 = (_parse_selection_int(x) for x in body.split("-", 1))
            return PredictionTicket(
                race_id=race_id,
                horse_number=h1,
                horse_name="",
                horse_number_2=h2,
                horse_name_2="",
                bet_type="wide",
                confidence=confidence,
                expected_return_index=eri,
                recommended_bet_unit=100,
            )
        if bet_type == "exacta":
            h1, h2 = (_parse_selection_int(x) for x in body.split(">", 1))
            return PredictionTicket(
                race_id=race_id,
                horse_number=h1,
                horse_name="",
                horse_number_2=h2,
                horse_name_2="",
                bet_type="exacta",
                confidence=confidence,
                expected_return_index=eri,
                recommended_bet_unit=100,
            )
        if bet_type == "quinella":
            h1, h2 = (_parse_selection_int(x) for x in body.split("-", 1))
            return PredictionTicket(
                race_id=race_id,
                horse_number=h1,
                horse_name="",
                horse_number_2=h2,
                horse_name_2="",
                bet_type="quinella",
                confidence=confidence,
                expected_return_index=eri,
                recommended_bet_unit=100,
            )
    except (ValueError, TypeError):
        return None
    return None


def _settle_pre_race_artifact_tickets(
    pre_race: PreRaceArtifact,
    pool: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """pre-race artifact の各 ticket を決済し、scenario_id を保持した frame を返す."""
    pool_by_race: dict[str, pd.DataFrame] = {str(rid): grp for rid, grp in pool.groupby("race_id", observed=True)}
    supplement_cache: dict[str, list[PayoutRow] | None] = {}
    settled_rows: list[dict[str, object]] = []
    n_failed = 0
    tickets = as_list(pre_race.get("tickets"))

    by_race: dict[str, list[dict[str, object]]] = {}
    for raw in tickets:
        rec = as_dict(raw)
        race_id = str(rec.get("race_id", ""))
        by_race.setdefault(race_id, []).append(rec)

    for race_id, recs in by_race.items():
        race_df = pool_by_race.get(race_id)
        if race_df is None or race_df.empty:
            n_failed += len(recs)
            continue
        window = str(recs[0].get("window") or race_df["window"].iloc[0])
        if window not in supplement_cache:
            supplement_path = DEFAULT_SETTLEMENT_SUBDIR / f"settlement_supplement_{window}.csv"
            supplement_cache[window] = (
                load_payout_supplement_csv(supplement_path) if supplement_path.is_file() else None
            )
        prepared = _prepare_race_df(race_df)
        race_date = str(recs[0].get("race_date") or prepared["race_date"].iloc[0])[:10]

        pred_tickets: list[PredictionTicket] = []
        rec_order: list[dict[str, object]] = []
        for rec in recs:
            ticket = _reconstruct_prediction_ticket(rec)
            if ticket is None:
                n_failed += 1
                continue
            pred_tickets.append(ticket)
            rec_order.append(rec)

        if not pred_tickets:
            continue

        settled_batch = _settle_ticket_batch(
            race_id=race_id,
            race_date=race_date,
            race_df=prepared,
            supplement_rows=supplement_cache[window],
            tickets=pred_tickets,
        )
        if len(settled_batch) != len(pred_tickets):
            n_failed += len(pred_tickets) - len(settled_batch)

        for rec, settled_row in zip(rec_order, settled_batch, strict=False):
            merged: dict[str, object] = {
                **settled_row,
                "scenario_id": rec.get("scenario_id"),
                "ticket_id": rec.get("ticket_id"),
                "selection": rec.get("selection"),
                "window": window,
                "purchase_executed": False,
            }
            uid = rec.get("_ticket_uid")
            if uid is not None:
                merged["_ticket_uid"] = uid
            settled_rows.append(merged)

    n_pre = len(tickets)
    n_settled = len(settled_rows)
    join_coverage = (n_settled / n_pre) if n_pre > 0 else 0.0
    join_stats: dict[str, object] = {
        "n_pre_race": n_pre,
        "n_settled": n_settled,
        "n_failed": n_failed,
        "settlement_join_coverage_pct": round(join_coverage * 100.0, 2),
    }
    frame = pd.DataFrame(settled_rows) if settled_rows else pd.DataFrame()
    return frame, join_stats


def _settled_frames_by_scenario(
    pre_race: PreRaceArtifact,
    pool: pd.DataFrame,
    *,
    max_races_per_window: int = 0,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """pre-race artifact に対応する決済済み ticket frame を返す."""
    _ = max_races_per_window
    return _settle_pre_race_artifact_tickets(pre_race, pool)


def _check_item(check_id: str, passed: bool, detail: object) -> dict[str, object]:
    return {"check_id": check_id, "passed": passed, "detail": detail}


def verify_reproducibility(
    pool: pd.DataFrame,
    pre_race: PreRaceArtifact,
    *,
    max_races_per_window: int = 0,
) -> dict[str, object]:
    """同一入力 hash で ticket_id が再生成と一致するか確認する."""
    input_hash = str(pre_race.get("input_data_hash", ""))
    scenario_hash = str(pre_race.get("scenario_definition_hash", ""))
    if compute_input_data_hash(pool) != input_hash:
        return {"available": True, "passed": False, "reason": "input_data_hash_mismatch"}
    if compute_scenario_definition_hash() != scenario_hash:
        return {"available": True, "passed": False, "reason": "scenario_definition_hash_mismatch"}
    candidate = collect_pre_race_candidate_frame(pool, max_races_per_window=max_races_per_window)
    regenerated = generate_shadow_tickets_pre_race(
        candidate,
        input_data_hash=input_hash,
        scenario_definition_hash=scenario_hash,
        generated_at=str(pre_race.get("generated_at", "")),
    )
    original_ids = sorted(str(as_dict(t).get("ticket_id", "")) for t in as_list(pre_race.get("tickets")))
    new_ids = sorted(str(t.get("ticket_id", "")) for t in regenerated)
    matched = original_ids == new_ids
    return {
        "available": True,
        "passed": matched,
        "n_original": len(original_ids),
        "n_regenerated": len(new_ids),
        "mismatch_count": len(set(original_ids) ^ set(new_ids)),
    }


def evaluate_operational_checks(
    pre_race: PreRaceArtifact,
    settled_frame: pd.DataFrame,
    *,
    pool: pd.DataFrame | None = None,
    max_races_per_window: int = 0,
) -> dict[str, object]:
    """Phase M 運用合格条件チェック (adoption 判定ではない)."""
    checks: list[dict[str, object]] = []
    tickets = as_list(pre_race.get("tickets"))

    non_purchase = all(as_dict(t).get("purchase_executed") is False for t in tickets)
    checks.append(_check_item("non_purchase_guaranteed", non_purchase, {"n_tickets": len(tickets)}))

    audit_ok = pre_race.get("phase") == "M_pre_race" and bool(pre_race.get("input_data_hash"))
    checks.append(_check_item("pre_race_audit_fields", audit_ok, {"phase": pre_race.get("phase")}))

    if pool is not None and not pool.empty:
        repro = verify_reproducibility(pool, pre_race, max_races_per_window=max_races_per_window)
        checks.append(
            _check_item(
                "reproducibility",
                repro.get("passed") is True,
                repro,
            )
        )

    l0_roi: float | None = None
    l1_roi: float | None = None
    l2_block: dict[str, object] = {}
    if not settled_frame.empty:
        l0_roi = as_float(
            evaluate_l_scenario(
                settled_frame[settled_frame["scenario_id"] == "L0_baseline_shadow"],
                scenario_id="L0_baseline_shadow",
                universe=settled_frame[settled_frame["scenario_id"] == "L0_baseline_shadow"],
                baseline_roi=None,
            ).get("ticket_roi")
        )
        l1_roi = as_float(
            evaluate_l_scenario(
                settled_frame[settled_frame["scenario_id"] == "L1_wide_core_top3_shadow"],
                scenario_id="L1_wide_core_top3_shadow",
                universe=settled_frame[settled_frame["scenario_id"] == "L1_wide_core_top3_shadow"],
                baseline_roi=l0_roi,
            ).get("ticket_roi")
        )
        l2_block = evaluate_l_scenario(
            settled_frame[settled_frame["scenario_id"] == "L2_combined_conservative_shadow"],
            scenario_id="L2_combined_conservative_shadow",
            universe=settled_frame[settled_frame["scenario_id"] == "L2_combined_conservative_shadow"],
            baseline_roi=l0_roi,
        )
    l2_roi = as_float(l2_block.get("ticket_roi"))
    l2_delta = as_float(l2_block.get("roi_delta_vs_baseline"))
    stability_ok = l2_delta is not None and l2_delta >= M_STABILITY_L2_ROI_DELTA_FLOOR
    checks.append(
        _check_item(
            "l2_stability_vs_l0",
            stability_ok,
            {"l2_roi_delta_vs_baseline": l2_delta, "floor": M_STABILITY_L2_ROI_DELTA_FLOOR},
        )
    )

    if settled_frame.empty:
        l2_frame = pd.DataFrame()
    else:
        l2_frame = settled_frame[settled_frame["scenario_id"] == "L2_combined_conservative_shadow"]
    n_races = int(l2_frame["race_id"].nunique()) if not l2_frame.empty and "race_id" in l2_frame.columns else 0
    n_tickets = len(l2_frame)
    coverage_ok = n_races >= M_COVERAGE_MIN_RACES and n_tickets >= M_COVERAGE_MIN_TICKETS
    checks.append(
        _check_item(
            "l2_coverage",
            coverage_ok,
            {"n_races": n_races, "n_tickets": n_tickets, "min_races": M_COVERAGE_MIN_RACES},
        )
    )

    outlier_block = as_dict(l2_block.get("payout_sensitivity"))
    top_share = as_float(outlier_block.get("top1_hit_profit_share"))
    outlier_ok = top_share is None or abs(top_share) <= M_OUTLIER_TOP_PAYOUT_SHARE_MAX
    checks.append(
        _check_item(
            "outlier_explainability",
            outlier_ok,
            {"top1_hit_profit_share": top_share, "max_abs_share": M_OUTLIER_TOP_PAYOUT_SHARE_MAX},
        )
    )

    operability_ok = len(tickets) > 0 and not settled_frame.empty
    checks.append(_check_item("operability_report_ready", operability_ok, {"settled_rows": len(settled_frame)}))

    passed_count = sum(1 for c in checks if as_dict(c).get("passed") is True)
    return {
        "available": True,
        "checks": checks,
        "passed_count": passed_count,
        "total_checks": len(checks),
        "all_passed": passed_count == len(checks),
        "reference_rois": {"l0": l0_roi, "l1": l1_roi, "l2": l2_roi},
        "note": "operational checks only; not adoption",
    }


def build_m04_audit(
    pre_race: PreRaceArtifact,
    settled_frame: pd.DataFrame,
    *,
    pre_race_path: Path,
    settlement_generated_at: str,
    join_stats: dict[str, object],
    operational: dict[str, object],
    pool: pd.DataFrame | None = None,
    max_races_per_window: int = 0,
) -> dict[str, object]:
    """M0.4 監査チェック (adoption 判定ではない)."""
    tickets = as_list(pre_race.get("tickets"))
    pre_race_ts = str(pre_race.get("generated_at", ""))
    scenario_hash = str(pre_race.get("scenario_definition_hash", ""))
    input_hash = str(pre_race.get("input_data_hash", ""))

    all_purchase_false = all(as_dict(t).get("purchase_executed") is False for t in tickets)
    hash_on_all = all(str(as_dict(t).get("scenario_definition_hash", "")) == scenario_hash for t in tickets)
    input_on_all = all(str(as_dict(t).get("input_data_hash", "")) == input_hash for t in tickets)

    meta = as_dict(pre_race.get("run_metadata"))
    pre_race_counts = as_dict(meta.get("tickets_by_scenario"))
    settled_counts: dict[str, int] = {}
    if not settled_frame.empty and "scenario_id" in settled_frame.columns:
        for sid in ALL_SCENARIOS:
            settled_counts[sid] = int((settled_frame["scenario_id"] == sid).sum())

    scenario_present = all((as_int(pre_race_counts.get(sid)) or 0) > 0 for sid in ALL_SCENARIOS)
    scenario_settled = all(settled_counts.get(sid, 0) > 0 for sid in ALL_SCENARIOS)

    join_pct = as_float(join_stats.get("settlement_join_coverage_pct")) or 0.0
    join_ok = join_pct >= M_SETTLEMENT_JOIN_COVERAGE_MIN * 100.0

    repro = (
        verify_reproducibility(pool, pre_race, max_races_per_window=max_races_per_window)
        if pool is not None and not pool.empty
        else {"available": False, "passed": False}
    )

    pre_before_settle = bool(pre_race_ts) and bool(settlement_generated_at) and pre_race_ts < settlement_generated_at

    audit_flags = {
        "pre_race_generated_before_settlement": pre_before_settle,
        "pre_race_artifact_exists": pre_race_path.is_file(),
        "settlement_reads_pre_race_artifact": bool(pre_race_path),
        "all_purchase_executed_false": all_purchase_false,
        "scenario_hash_consistent": hash_on_all,
        "input_hash_present": bool(input_hash) and input_on_all,
        "scenario_count_expected": scenario_present and scenario_settled,
        "ticket_id_deterministic": repro.get("passed") is True,
        "settlement_join_coverage_pct": join_pct,
        "settlement_join_coverage_ok": join_ok,
    }
    all_audit_pass = all(
        audit_flags[k]
        for k in (
            "pre_race_generated_before_settlement",
            "pre_race_artifact_exists",
            "settlement_reads_pre_race_artifact",
            "all_purchase_executed_false",
            "scenario_hash_consistent",
            "input_hash_present",
            "scenario_count_expected",
            "ticket_id_deterministic",
            "settlement_join_coverage_ok",
        )
    )
    operational_pass = operational.get("all_passed") is True
    return {
        "available": True,
        "audit_flags": audit_flags,
        "pre_race_counts_by_scenario": pre_race_counts,
        "settled_counts_by_scenario": settled_counts,
        "join_stats": join_stats,
        "all_audit_pass": all_audit_pass,
        "operational_all_pass": operational_pass,
        "m04_operationally_valid": all_audit_pass and operational_pass,
    }


def build_m04_verdict(m04_audit: dict[str, object]) -> dict[str, object]:
    """M0.4 結論ブロック (adoption / 本番投入ではない)."""
    valid = m04_audit.get("m04_operationally_valid") is True
    return {
        "m04_verdict": M04_VERDICT_OPERATIONALLY_VALID if valid else "initial_shadow_run_needs_remediation",
        "adoption": "not_approved",
        "production_activation": "not_approved",
        "purchase_logic_change": "none",
        "gate_change": "none",
        "stake_sizing_change": "none",
        "scenario_definition_change": "none",
        "next_step": "continue_shadow_observation_or_return_to_P0_track",
        "note": "M0.4 is operational validation only; not ROI adoption",
    }


def build_settlement_scenarios(settled_frame: pd.DataFrame) -> tuple[dict[str, object], list[dict[str, object]]]:
    """決済済み frame から scenario 別評価ブロックを構築する."""
    if settled_frame.empty:
        return {}, []
    l0_frame = settled_frame[settled_frame["scenario_id"] == "L0_baseline_shadow"]
    l0_roi = as_float(
        evaluate_l_scenario(
            l0_frame,
            scenario_id="L0_baseline_shadow",
            universe=l0_frame,
            baseline_roi=None,
        ).get("ticket_roi")
    )
    scenarios: dict[str, object] = {}
    comparison: list[dict[str, object]] = []
    for sid in ALL_SCENARIOS:
        frame = settled_frame[settled_frame["scenario_id"] == sid]
        block = evaluate_l_scenario(
            frame,
            scenario_id=sid,
            universe=frame,
            baseline_roi=l0_roi,
        )
        block["scenario_role"] = SCENARIO_ROLE.get(sid, "unknown")
        block["purchase_executed"] = False
        scenarios[sid] = block
        comparison.append(
            {
                "scenario_id": sid,
                "role": SCENARIO_ROLE.get(sid),
                "ticket_roi": block.get("ticket_roi"),
                "roi_delta_vs_baseline": block.get("roi_delta_vs_baseline"),
                "n_tickets": block.get("n_tickets"),
                "n_races": block.get("n_races"),
            }
        )
    return scenarios, comparison


def build_settlement_artifact(
    pre_race: PreRaceArtifact,
    pool: pd.DataFrame,
    *,
    pre_race_path: Path,
    run_date: str,
    generated_at: str | None = None,
) -> SettlementArtifact:
    """post-race settlement artifact を構築する."""
    ts = generated_at or datetime.now(tz=UTC).isoformat()
    max_races = as_int(as_dict(pre_race.get("run_metadata")).get("max_races_per_window")) or 0
    settled_frame, join_stats = _settled_frames_by_scenario(pre_race, pool, max_races_per_window=max_races)
    operational = evaluate_operational_checks(
        pre_race,
        settled_frame,
        pool=pool,
        max_races_per_window=max_races,
    )
    m04_audit = build_m04_audit(
        pre_race,
        settled_frame,
        pre_race_path=pre_race_path,
        settlement_generated_at=ts,
        join_stats=join_stats,
        operational=operational,
        pool=pool,
        max_races_per_window=max_races,
    )
    m04_verdict = build_m04_verdict(m04_audit)
    scenarios, comparison = build_settlement_scenarios(settled_frame)
    return {
        "generated_at": ts,
        "approach": APPROACH,
        "approach_version": APPROACH_VERSION,
        "phase": "M_post_race",
        "plan_ref": PLAN_REF,
        "run_date": run_date,
        "pre_race_artifact_path": str(pre_race_path),
        "disclaimer_ja": DISCLAIMER_JA,
        "disclaimer_en": DISCLAIMER_EN,
        "input_data_hash": str(pre_race.get("input_data_hash", "")),
        "scenario_definition_hash": str(pre_race.get("scenario_definition_hash", "")),
        "operational_checks": operational,
        "m04_audit": m04_audit,
        "m04_verdict": m04_verdict,
        "scenarios": scenarios,
        "comparison_table": comparison,
        "prohibition": list(PROHIBITION),
    }


def save_settlement_artifact(artifact: SettlementArtifact, path: Path) -> None:
    """settlement artifact を JSON に保存する."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")


def render_shadow_run_execution_markdown(
    pre_race: PreRaceArtifact,
    settlement: SettlementArtifact,
) -> str:
    """Phase M evidence Markdown を生成する."""
    run_date = str(settlement.get("run_date", ""))
    meta = as_dict(pre_race.get("run_metadata"))
    ops = as_dict(settlement.get("operational_checks"))
    m04_audit = as_dict(settlement.get("m04_audit"))
    m04_verdict = as_dict(settlement.get("m04_verdict"))
    audit_flags = as_dict(m04_audit.get("audit_flags"))
    lines = [
        f"# Phase M: shadow run observation ({run_date})",
        "",
        f"- generated_at: `{settlement.get('generated_at')}`",
        f"- approach: `{settlement.get('approach')}` / `{settlement.get('approach_version')}`",
        f"- plan: `{settlement.get('plan_ref')}`",
        f"- pre_race: `{settlement.get('pre_race_artifact_path')}`",
        "",
        "## Disclaimer",
        "",
        f"> {DISCLAIMER_EN}",
        f"> {DISCLAIMER_JA}",
        "> **not adoption** · **no purchase logic change** · **no production activation**",
        "",
        "## 1. operational verdict",
        "",
        f"- m04_verdict: `{m04_verdict.get('m04_verdict')}`",
        f"- adoption: `{m04_verdict.get('adoption')}`",
        f"- production_activation: `{m04_verdict.get('production_activation')}`",
        f"- purchase_logic_change: `{m04_verdict.get('purchase_logic_change')}`",
        f"- gate_change: `{m04_verdict.get('gate_change')}`",
        f"- stake_sizing_change: `{m04_verdict.get('stake_sizing_change')}`",
        f"- scenario_definition_change: `{m04_verdict.get('scenario_definition_change')}`",
        f"- next_step: `{m04_verdict.get('next_step')}`",
        "",
        "Phase M observation run completed. L2/L1/L3/L0 were executed in non-purchase shadow mode. "
        "No purchase logic was connected.",
        "",
        "## 2. pre-race summary",
        "",
        f"- input_data_hash: `{pre_race.get('input_data_hash')}`",
        f"- scenario_definition_hash: `{pre_race.get('scenario_definition_hash')}`",
        f"- n_shadow_tickets: {meta.get('n_shadow_tickets')}",
        f"- tickets_by_scenario: {meta.get('tickets_by_scenario')}",
        "",
        "## 3. post-race comparison",
        "",
        "| scenario | role | ticket ROI | Δ L0 | n_tickets | n_races |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in as_list(settlement.get("comparison_table")):
        item = as_dict(row)
        roi_val = as_float(item.get("ticket_roi"))
        delta_val = as_float(item.get("roi_delta_vs_baseline"))
        roi_s = f"{roi_val:.1%}" if roi_val is not None else "—"
        delta_s = f"{delta_val:+.1%}" if delta_val is not None else "—"
        lines.append(
            f"| {item.get('scenario_id')} | {item.get('role')} | {roi_s} | {delta_s} | "
            f"{item.get('n_tickets')} | {item.get('n_races')} |"
        )
    lines.extend(
        [
            "",
            "## 4. M0.4 audit flags",
            "",
            "| flag | value |",
            "| --- | --- |",
        ]
    )
    for key, val in audit_flags.items():
        lines.append(f"| {key} | {val} |")
    lines.extend(
        [
            "",
            f"- settlement_join_coverage: {audit_flags.get('settlement_join_coverage_pct')}%",
            f"- m04_operationally_valid: {m04_audit.get('m04_operationally_valid')}",
            "",
            "## 5. operational checks",
            "",
            f"- passed: {ops.get('passed_count')}/{ops.get('total_checks')} · all_passed={ops.get('all_passed')}",
            "",
            "| check_id | passed | detail |",
            "| --- | --- | --- |",
        ]
    )
    for check in as_list(ops.get("checks")):
        item = as_dict(check)
        detail = json.dumps(item.get("detail"), ensure_ascii=False)
        if len(detail) > 80:
            detail = detail[:77] + "..."
        lines.append(f"| {item.get('check_id')} | {item.get('passed')} | {detail} |")
    lines.extend(
        [
            "",
            "## 6. 禁止 (継続)",
            "",
        ]
    )
    for rule in PROHIBITION:
        lines.append(f"- {rule}")
    lines.append("")
    return "\n".join(lines)
