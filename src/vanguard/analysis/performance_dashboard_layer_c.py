"""層 C — プリセット本番検証窓 (T_preset 以降の portfolio_bets + 戦術別集計)."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.doctrine_alignment import _normalize_pro_race_tactic
from vanguard.analysis.performance_dashboard_builder import (
    DEFAULT_MVP_WEEKLY_BASE,
    _collect_cg1_entries,
    _load_portfolio_bets_csv,
    _resolve_portfolio_bets_path,
    is_canonical_cg1_week_label,
)
from vanguard.services.prediction_snapshot_store import load_legacy_adopted_prediction_snapshot_from_disk

logger = structlog.get_logger()

LAYER_C_NOTE = "§4.27 係数 v1 凍結の正本窓。層 O (OOF MILP) は係数決定に使わない。"

DEFAULT_T_PRESET = date(2026, 5, 28)
DEFAULT_ARTIFACT_PATH = Path("artifacts/monitoring/preset_layer_c.json")
C2_MIN_NBETS = 50
C3_MIN_NBETS_PER_TACTIC = 10

TACTIC_KEYS: tuple[str, ...] = ("standard", "conservative", "diversify", "aggressive")
TACTIC_LABELS: dict[str, str] = {
    "standard": "標準",
    "conservative": "保守",
    "diversify": "分散",
    "aggressive": "積極",
    "unmapped": "戦術未紐付",
}


class LayerCTacticRow(TypedDict, total=False):
    key: str
    label: str
    n_bets: int
    n_races: int
    roi: float
    hit_rate: float
    total_bet: int
    total_return: int
    total_profit: int
    bet_type_share: dict[str, float]
    closure_c3_met: bool


class LayerCClosureGates(TypedDict):
    c1_layer_o_updated: bool
    c2_min_n_bets: int
    c2_met: bool
    c3_min_n_bets_per_tactic: int
    c3_met: bool
    v1_numeric_freeze_ready: bool


class LayerCArtifact(TypedDict, total=False):
    generated_at: str
    layer: Literal["C"]
    t_preset: str
    note: str
    available: bool
    reason: str
    n_bets_total: int
    n_races_total: int
    n_bets_unmapped: int
    date_range: dict[str, str | None]
    week_labels_in_window: list[str]
    closure_gates: LayerCClosureGates
    tactics: list[LayerCTacticRow]
    portfolio_bets_paths: list[str]


def _as_record(value: object) -> dict[str, Any]:
    if isinstance(value, dict):
        return cast(dict[str, Any], value)
    return {}


def load_layer_c_portfolio_bets(
    *,
    mvp_weekly_base: Path = DEFAULT_MVP_WEEKLY_BASE,
    t_preset: date = DEFAULT_T_PRESET,
) -> tuple[pd.DataFrame, list[str], list[str]]:
    """CG1 正規週の portfolio_bets を読み、`race_date >= t_preset` でフィルタする."""
    progress_path = mvp_weekly_base / "progress.json"
    if not progress_path.is_file():
        msg = f"progress.json が見つからない: {progress_path}"
        raise FileNotFoundError(msg)

    progress = json.loads(progress_path.read_text(encoding="utf-8"))
    entries = _collect_cg1_entries(progress)
    frames: list[pd.DataFrame] = []
    paths: list[str] = []
    week_labels: list[str] = []

    for entry in entries:
        week_label = entry.get("week_label")
        if not isinstance(week_label, str) or not week_label:
            continue
        if not is_canonical_cg1_week_label(week_label):
            continue

        portfolio_path = _resolve_portfolio_bets_path(entry=entry, mvp_weekly_base=mvp_weekly_base)
        if portfolio_path is None or not portfolio_path.is_file():
            continue

        frame = _load_portfolio_bets_csv(portfolio_path)
        if frame.empty:
            continue

        if "race_date" not in frame.columns:
            continue

        cutoff = pd.Timestamp(t_preset)
        filtered = frame[frame["race_date"] >= cutoff]
        if filtered.empty:
            continue

        frames.append(filtered)
        paths.append(str(portfolio_path))
        week_labels.append(week_label)

    if not frames:
        return pd.DataFrame(), paths, week_labels

    merged = pd.concat(frames, ignore_index=True)
    return merged, paths, week_labels


def resolve_pro_race_tactic_by_race_id(race_ids: list[str]) -> dict[str, str]:
    """採用予測スナップショットから race_id → pro_race_tactic を解決する."""
    mapping: dict[str, str] = {}
    for race_id in race_ids:
        rid = str(race_id).strip()
        if not rid or rid in mapping:
            continue
        snapshot = load_legacy_adopted_prediction_snapshot_from_disk(race_id=rid)
        if snapshot is None:
            mapping[rid] = "unmapped"
            continue
        raw = snapshot.pro_race_tactic or snapshot.single_race_preset or "standard"
        tactic = _normalize_pro_race_tactic(str(raw))
        if tactic == "gamble":
            tactic = "unmapped"
        mapping[rid] = tactic
    return mapping


def _summarize_tactic_frame(frame: pd.DataFrame) -> LayerCTacticRow:
    n_bets = len(frame)
    n_races = int(frame["race_id"].nunique()) if "race_id" in frame.columns else 0
    total_bet = int(frame["bet_amount"].sum()) if "bet_amount" in frame.columns else 0
    total_return = int(frame["payout"].sum()) if "payout" in frame.columns else 0
    total_profit = int(frame["profit"].sum()) if "profit" in frame.columns else 0
    roi = float(total_return / total_bet) if total_bet > 0 else 0.0
    hit_rate = float(frame["is_hit"].mean()) if n_bets > 0 and "is_hit" in frame.columns else 0.0

    bet_type_share: dict[str, float] = {}
    if n_bets > 0 and "bet_type" in frame.columns:
        counts = frame["bet_type"].astype(str).value_counts(normalize=True)
        bet_type_share = {str(k): float(v) for k, v in counts.items()}

    key = str(frame["pro_race_tactic"].iloc[0]) if n_bets > 0 and "pro_race_tactic" in frame.columns else "standard"
    return {
        "key": key,
        "label": TACTIC_LABELS.get(key, key),
        "n_bets": n_bets,
        "n_races": n_races,
        "roi": roi,
        "hit_rate": hit_rate,
        "total_bet": total_bet,
        "total_return": total_return,
        "total_profit": total_profit,
        "bet_type_share": bet_type_share,
        "closure_c3_met": n_bets >= C3_MIN_NBETS_PER_TACTIC,
    }


def build_layer_c_artifact(
    *,
    mvp_weekly_base: Path = DEFAULT_MVP_WEEKLY_BASE,
    t_preset: date = DEFAULT_T_PRESET,
    layer_o_artifact_path: Path = Path("artifacts/monitoring/preset_backtest_milp.json"),
    c1_layer_o_required: bool = True,
) -> LayerCArtifact:
    """層 C 集計 JSON を組み立てる."""
    tickets, portfolio_paths, week_labels = load_layer_c_portfolio_bets(
        mvp_weekly_base=mvp_weekly_base,
        t_preset=t_preset,
    )

    c1_met = layer_o_artifact_path.is_file()
    if c1_layer_o_required and not c1_met:
        return {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "layer": "C",
            "t_preset": t_preset.isoformat(),
            "note": LAYER_C_NOTE,
            "available": False,
            "reason": "layer_o_artifact_missing",
            "n_bets_total": 0,
            "n_races_total": 0,
            "n_bets_unmapped": 0,
            "date_range": {"start": None, "end": None},
            "week_labels_in_window": [],
            "closure_gates": {
                "c1_layer_o_updated": False,
                "c2_min_n_bets": C2_MIN_NBETS,
                "c2_met": False,
                "c3_min_n_bets_per_tactic": C3_MIN_NBETS_PER_TACTIC,
                "c3_met": False,
                "v1_numeric_freeze_ready": False,
            },
            "tactics": [],
            "portfolio_bets_paths": [],
        }

    if tickets.empty:
        return {
            "generated_at": datetime.now(tz=UTC).isoformat(),
            "layer": "C",
            "t_preset": t_preset.isoformat(),
            "note": LAYER_C_NOTE,
            "available": True,
            "reason": "no_bets_after_t_preset",
            "n_bets_total": 0,
            "n_races_total": 0,
            "n_bets_unmapped": 0,
            "date_range": {"start": None, "end": None},
            "week_labels_in_window": week_labels,
            "closure_gates": {
                "c1_layer_o_updated": c1_met,
                "c2_min_n_bets": C2_MIN_NBETS,
                "c2_met": False,
                "c3_min_n_bets_per_tactic": C3_MIN_NBETS_PER_TACTIC,
                "c3_met": False,
                "v1_numeric_freeze_ready": False,
            },
            "tactics": [],
            "portfolio_bets_paths": portfolio_paths,
        }

    race_ids = sorted(tickets["race_id"].astype(str).unique().tolist())
    tactic_by_race = resolve_pro_race_tactic_by_race_id(race_ids)
    tickets = tickets.copy()
    tickets["pro_race_tactic"] = tickets["race_id"].astype(str).map(tactic_by_race).fillna("unmapped")

    n_unmapped = int((tickets["pro_race_tactic"] == "unmapped").sum())
    date_start: str | None = None
    date_end: str | None = None
    if "race_date" in tickets.columns and not tickets.empty:
        dated = tickets["race_date"].dropna()
        if not dated.empty:
            date_start = dated.min().date().isoformat()
            date_end = dated.max().date().isoformat()

    tactic_rows: list[LayerCTacticRow] = []
    for key in [*TACTIC_KEYS, "unmapped"]:
        subset = tickets[tickets["pro_race_tactic"] == key]
        if subset.empty:
            continue
        tactic_rows.append(_summarize_tactic_frame(subset))

    n_total = len(tickets)
    c2_met = n_total >= C2_MIN_NBETS
    # C-3: 保守・分散・積極がそれぞれ閾値以上 (標準は週次 MILP のため対象外)
    tactical_keys = ("conservative", "diversify", "aggressive")
    c3_met = all(
        any(row.get("key") == tactic and int(row.get("n_bets", 0)) >= C3_MIN_NBETS_PER_TACTIC for row in tactic_rows)
        for tactic in tactical_keys
    )

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "layer": "C",
        "t_preset": t_preset.isoformat(),
        "note": LAYER_C_NOTE,
        "available": True,
        "reason": "ok",
        "n_bets_total": n_total,
        "n_races_total": int(tickets["race_id"].nunique()),
        "n_bets_unmapped": n_unmapped,
        "date_range": {"start": date_start, "end": date_end},
        "week_labels_in_window": week_labels,
        "closure_gates": {
            "c1_layer_o_updated": c1_met,
            "c2_min_n_bets": C2_MIN_NBETS,
            "c2_met": c2_met,
            "c3_min_n_bets_per_tactic": C3_MIN_NBETS_PER_TACTIC,
            "c3_met": c3_met,
            "v1_numeric_freeze_ready": c1_met and c2_met and c3_met,
        },
        "tactics": tactic_rows,
        "portfolio_bets_paths": portfolio_paths,
    }


def run_and_save_layer_c_artifact(
    *,
    output_path: Path = DEFAULT_ARTIFACT_PATH,
    mvp_weekly_base: Path = DEFAULT_MVP_WEEKLY_BASE,
    t_preset: date = DEFAULT_T_PRESET,
) -> LayerCArtifact:
    """層 C artifact を生成して保存する."""
    artifact = build_layer_c_artifact(mvp_weekly_base=mvp_weekly_base, t_preset=t_preset)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "layer_c_artifact_saved",
        path=str(output_path),
        n_bets_total=artifact.get("n_bets_total"),
        v1_ready=artifact.get("closure_gates", {}).get("v1_numeric_freeze_ready"),
    )
    return artifact
