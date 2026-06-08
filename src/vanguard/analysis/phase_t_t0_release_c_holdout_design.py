"""Phase T T0 Release C — sealed_2026Q3 holdout 設計 · 母数プローブ."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.object_coercion import as_float, as_int
from vanguard.analysis.phase_r0_new_holdout_seal import (
    EVAL_WINDOW_PATHS,
    T6_HOLDOUT_OOF_SOURCE,
    overlap_count,
    unique_race_ids,
)

logger = structlog.get_logger()

RELEASE_C_WINDOW_KEY = "sealed_2026Q3"
RELEASE_C_START = "2026-07-01"
RELEASE_C_END = "2026-09-30"
RELEASE_B_FORWARD_START = "2026-06-08"
RELEASE_B_FORWARD_END = "2026-07-31"

SEALED_Q2_PATH = Path("artifacts/baseline_t6_native/i5/oof_predictions_sealed_2026Q2.csv")
PHASE_T_EXT_A_OOF = Path("artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a/oof_predictions_full.csv")

HISTORICAL_Q3_RANGES: tuple[tuple[str, str, str], ...] = (
    ("2023_Q3", "2023-07-01", "2023-09-30"),
    ("2024_Q3", "2024-07-01", "2024-09-30"),
    ("2025_Q3", "2025-07-01", "2025-09-30"),
)

MIN_HOLDOUT_RACES = 500

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t0_release_c_holdout_design_20260608.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t0_release_c_holdout_design_20260608.md")


class ReleaseCHoldoutArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    window_key: str
    holdout_period: dict[str, str]
    db_probe: dict[str, object]
    historical_q3_reference: list[dict[str, object]]
    overlap_checks: dict[str, object]
    seal_readiness: dict[str, object]
    release_c_design: dict[str, object]
    verdict: str
    proceed_to_seal: bool
    notes: list[str]


def probe_db_races_in_period(
    *,
    start: str,
    end: str,
    statement_timeout_ms: int = 120_000,
) -> dict[str, object]:
    """指定期間の DB 出走行数とユニークレース数を返す."""
    from vanguard.analysis.data_loader import load_race_entries

    probe_error = ""
    entry_rows = 0
    race_count = 0
    monthly: list[dict[str, object]] = []
    try:
        frame = load_race_entries(
            start_date=start,
            end_date=end,
            statement_timeout_ms=statement_timeout_ms,
        )
        entry_rows = len(frame)
        if entry_rows > 0 and "race_id" in frame.columns:
            frame = frame.copy()
            frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
            race_count = int(frame["race_id"].astype(str).nunique())
            deduped = frame.drop_duplicates("race_id")
            grouped = deduped.groupby(deduped["race_date"].dt.to_period("M"))["race_id"].nunique()
            monthly = [{"month": str(period), "race_count": int(count)} for period, count in grouped.to_dict().items()]
    except Exception as exc:
        probe_error = str(exc)
        logger.warning("release_c_db_probe_failed", start=start, end=end, error=probe_error)

    return {
        "start": start,
        "end": end,
        "db_entry_rows": entry_rows,
        "unique_race_count": race_count,
        "monthly_race_counts": monthly,
        "db_ready": entry_rows > 0 and not probe_error,
        "probe_error": probe_error or None,
    }


def _race_ids_from_csv(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    usecols = ["race_id"]
    frame = pd.read_csv(path, usecols=usecols)
    return unique_race_ids(frame)


def _race_ids_in_date_range(path: Path, *, start: str, end: str) -> set[str]:
    if not path.is_file():
        return set()
    frame = pd.read_csv(path)
    if "race_date" not in frame.columns:
        return _race_ids_from_csv(path)
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    sliced = frame[(frame["race_date"] >= start_ts) & (frame["race_date"] <= end_ts)]
    return unique_race_ids(sliced)


def verify_release_c_overlaps(*, candidate_ids: set[str]) -> dict[str, object]:
    """Release C 候補期間と既存窓の重複を確認する."""
    q1_ids = _race_ids_in_date_range(
        T6_HOLDOUT_OOF_SOURCE,
        start="2026-01-01",
        end="2026-03-31",
    )
    q2_ids = _race_ids_from_csv(SEALED_Q2_PATH)
    release_b_ids = _race_ids_in_date_range(
        PHASE_T_EXT_A_OOF,
        start=RELEASE_B_FORWARD_START,
        end=RELEASE_B_FORWARD_END,
    )
    eval_overlaps: dict[str, int] = {}
    for key, path in EVAL_WINDOW_PATHS.items():
        eval_ids = _race_ids_from_csv(path)
        eval_overlaps[key] = overlap_count(candidate_ids, eval_ids)

    return {
        "diagnostic_q1_overlap": overlap_count(candidate_ids, q1_ids),
        "sealed_q2_overlap": overlap_count(candidate_ids, q2_ids),
        "release_b_forward_overlap": overlap_count(candidate_ids, release_b_ids),
        "eval_window_overlaps": eval_overlaps,
        "non_overlap_ok": (
            overlap_count(candidate_ids, q1_ids) == 0
            and overlap_count(candidate_ids, q2_ids) == 0
            and all(v == 0 for v in eval_overlaps.values())
        ),
    }


def evaluate_seal_readiness(
    *,
    target_race_count: int,
    db_race_count: int,
    historical_median: float,
    non_overlap_ok: bool,
) -> tuple[str, bool]:
    """封印前設計の可否を判定する. 実封印は別 Phase."""
    projected_ok = historical_median >= MIN_HOLDOUT_RACES
    if db_race_count >= MIN_HOLDOUT_RACES and non_overlap_ok:
        return "holdout_ready_for_seal", True
    if db_race_count == 0 and projected_ok and non_overlap_ok:
        return "holdout_design_ok_db_pending", False
    if not projected_ok:
        return "holdout_race_count_projection_ng", False
    if not non_overlap_ok:
        return "holdout_overlap_ng", False
    return "holdout_partial_data", False


def build_release_c_holdout_artifact(
    *,
    statement_timeout_ms: int = 120_000,
) -> ReleaseCHoldoutArtifact:
    """Release C holdout 設計 evidence を構築する."""
    db_probe = probe_db_races_in_period(
        start=RELEASE_C_START,
        end=RELEASE_C_END,
        statement_timeout_ms=statement_timeout_ms,
    )
    historical: list[dict[str, object]] = []
    hist_counts: list[int] = []
    for label, start, end in HISTORICAL_Q3_RANGES:
        row = probe_db_races_in_period(start=start, end=end, statement_timeout_ms=statement_timeout_ms)
        row["label"] = label
        historical.append(row)
        race_count = as_int(row.get("unique_race_count", 0))
        if race_count > 0:
            hist_counts.append(race_count)

    hist_median = float(pd.Series(hist_counts).median()) if hist_counts else 0.0

    db_race_count = as_int(db_probe.get("unique_race_count", 0))
    candidate_ids: set[str] = set()
    if db_race_count > 0:
        from vanguard.analysis.data_loader import load_race_entries

        frame = load_race_entries(
            start_date=RELEASE_C_START,
            end_date=RELEASE_C_END,
            statement_timeout_ms=statement_timeout_ms,
        )
        candidate_ids = unique_race_ids(frame)

    overlap = verify_release_c_overlaps(candidate_ids=candidate_ids)
    verdict, proceed = evaluate_seal_readiness(
        target_race_count=MIN_HOLDOUT_RACES,
        db_race_count=db_race_count,
        historical_median=hist_median,
        non_overlap_ok=bool(overlap.get("non_overlap_ok")),
    )

    notes = [
        "Release C 採用判定は T-G6 のみ. 新 holdout · ROI/月別/DSR/PBO/破産.",
        "sealed_2026Q2 は Phase T fit/tuning 禁止. R5-final post-close audit 専用.",
        "DB 到着前は設計固定のみ。母数 evidence 後に R0 同型で封印する。",
    ]
    if db_race_count == 0:
        notes.append(f"2026 Q3 DB 未到着 — 歴史 Q3 中央値 {hist_median:.0f} レースを目安とする。")

    return ReleaseCHoldoutArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach="phase_t_t0_release_c_holdout_design",
        window_key=RELEASE_C_WINDOW_KEY,
        holdout_period={
            "start": RELEASE_C_START,
            "end": RELEASE_C_END,
            "window_key": RELEASE_C_WINDOW_KEY,
        },
        db_probe=db_probe,
        historical_q3_reference=historical,
        overlap_checks=overlap,
        seal_readiness={
            "min_holdout_races": MIN_HOLDOUT_RACES,
            "historical_q3_median_races": hist_median,
            "current_db_races": db_race_count,
            "seal_deferred_until_db_ready": db_race_count < MIN_HOLDOUT_RACES,
        },
        release_c_design={
            "purpose": "正式リリース (T-G6)",
            "target_period": f"{RELEASE_C_START} .. {RELEASE_C_END}",
            "adoption_gate": "T-G6",
            "holdout_adaptation_forbidden": True,
            "earliest_release": "2026-10+",
            "release_b_must_not_substitute": True,
        },
        verdict=verdict,
        proceed_to_seal=proceed,
        notes=notes,
    )


def render_release_c_markdown(artifact: ReleaseCHoldoutArtifact) -> str:
    """Release C holdout 設計 evidence Markdown."""
    period = artifact.get("holdout_period", {})
    db_probe = artifact.get("db_probe", {})
    overlap = artifact.get("overlap_checks", {})
    seal = artifact.get("seal_readiness", {})
    design = artifact.get("release_c_design", {})
    historical = artifact.get("historical_q3_reference", [])
    eval_overlaps = cast(dict[str, int], overlap.get("eval_window_overlaps", {}))

    hist_lines = "\n".join(f"| {row.get('label')} | {row.get('unique_race_count')} |" for row in historical)
    note_lines = [f"- {note}" for note in artifact.get("notes", [])]

    lines = [
        "# Phase T T0 — Release C Holdout Design (sealed_2026Q3)",
        "",
        f"- generated_at: **{str(artifact.get('generated_at', ''))[:10]}**",
        "- T0 正本: [`phase_t_t0_eval_design_20260605.md`](./phase_t_t0_eval_design_20260605.md)",
        "- R0 封印手順参考: [`phase_r_r0_new_holdout_seal_20260605.md`](./phase_r_r0_new_holdout_seal_20260605.md)",
        "",
        "## 0. Verdict",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| **verdict** | **{artifact.get('verdict')}** |",
        f"| **proceed_to_seal** | **{artifact.get('proceed_to_seal')}** |",
        f"| **window_key** | `{artifact.get('window_key')}` |",
        f"| **期間** | {period.get('start')} 〜 {period.get('end')} |",
        "",
        "## 1. DB プローブ (2026 Q3)",
        "",
        f"- 出走行: **{db_probe.get('db_entry_rows')}**",
        f"- ユニークレース: **{db_probe.get('unique_race_count')}**",
        f"- db_ready: **{db_probe.get('db_ready')}**",
        "",
        "## 2. 歴史 Q3 参考母数",
        "",
        "| ラベル | レース数 |",
        "| --- | ---: |",
        hist_lines,
        "",
        f"- 中央値: **{as_float(seal.get('historical_q3_median_races')):.0f}** (min gate: {MIN_HOLDOUT_RACES})",
        "",
        "## 3. 非重複確認",
        "",
        f"- Q1 重複: **{overlap.get('diagnostic_q1_overlap')}**",
        f"- Q2 重複: **{overlap.get('sealed_q2_overlap')}**",
        f"- Release B forward 重複: **{overlap.get('release_b_forward_overlap')}**",
        f"- eval 2023_2024: **{eval_overlaps.get('2023_2024', 'N/A')}**",
        f"- eval 2024_2025: **{eval_overlaps.get('2024_2025', 'N/A')}**",
        f"- non_overlap_ok: **{overlap.get('non_overlap_ok')}**",
        "",
        "## 4. Release C 設計",
        "",
        f"- 目的: {design.get('purpose')}",
        f"- 採用ゲート: **{design.get('adoption_gate')}**",
        "- holdout 適応: **禁止**",
        f"- 最早リリース: **{design.get('earliest_release')}**",
        "",
        "## 5. Next",
        "",
        *note_lines,
        "",
        f"JSON 正本: `{DEFAULT_JSON}`",
    ]
    return "\n".join(lines) + "\n"


def run_phase_t_t0_release_c_holdout_design(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    statement_timeout_ms: int = 120_000,
) -> ReleaseCHoldoutArtifact:
    """Release C holdout 設計 evidence を生成する."""
    artifact = build_release_c_holdout_artifact(statement_timeout_ms=statement_timeout_ms)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(render_release_c_markdown(artifact), encoding="utf-8")
    logger.info(
        "phase_t_t0_release_c_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed_to_seal"),
        db_races=artifact.get("db_probe", {}).get("unique_race_count"),
    )
    return artifact
