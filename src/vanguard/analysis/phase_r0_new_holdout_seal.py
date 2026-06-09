"""Phase R0: 新 holdout 封印宣言 · レース母数確認."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import pandas as pd
import structlog

from vanguard.analysis.object_coercion import as_float
from vanguard.analysis.performance_dashboard_preset_backtest_milp import (
    DEFAULT_SETTLEMENT_DIR,
    export_settlement_supplement_for_predictions,
)

logger = structlog.get_logger()

SEALED_WINDOW_KEY = "sealed_2026Q2"
SEALED_START = "2026-04-01"
SEALED_END = "2026-06-30"
DIAGNOSTIC_Q1_WINDOW_KEY = "sealed_2026Q1"
DIAGNOSTIC_Q1_START = "2026-01-01"
DIAGNOSTIC_Q1_END = "2026-03-31"

T6_HOLDOUT_OOF_SOURCE = Path("artifacts/baseline_t6_native/i5/oof_predictions_eval_2026H1.csv")
HOLDOUT_OOF_SLICE_OUT = Path("artifacts/baseline_t6_native/i5/oof_predictions_sealed_2026Q2.csv")
SETTLEMENT_SUPPLEMENT_OUT = DEFAULT_SETTLEMENT_DIR / f"settlement_supplement_{SEALED_WINDOW_KEY}.csv"

EVAL_WINDOW_PATHS: dict[str, Path] = {
    "2023_2024": Path("artifacts/baseline/oof_predictions_2023_2024.csv"),
    "2024_2025": Path("artifacts/baseline/oof_predictions_2024_2025.csv"),
}

STATIC_SETTLEMENT_SUPPLEMENTS: tuple[Path, ...] = (
    Path("artifacts/backtest/settlement_payouts_supplement_t67_20260407-194420.csv"),
    Path("artifacts/backtest/settlement_payouts_supplement_t67_20260407.csv"),
    Path("artifacts/backtest/settlement_payouts_supplement_t67_20260405.csv"),
    Path("artifacts/backtest/settlement_payouts_supplement_p0b_verify_20260404.csv"),
)

MIN_HOLDOUT_RACES = 500

DEFAULT_JSON = Path("artifacts/monitoring/phase_r_r0_new_holdout_seal_20260605.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_r_r0_new_holdout_seal_20260605.md")


class PhaseR0Artifact(TypedDict, total=False):
    generated_at: str
    approach: str
    sealed_period: dict[str, str]
    holdout_oof_slice_path: str
    holdout_race_count: int
    oof_date_range: dict[str, str | None]
    june_oof_pending: bool
    monthly_race_counts: list[dict[str, object]]
    overlap_checks: dict[str, object]
    settlement: dict[str, object]
    seal_declaration: dict[str, object]
    verdict: str
    proceed: bool
    notes: list[str]


def load_new_holdout_raw_oof(
    *,
    source_path: Path = T6_HOLDOUT_OOF_SOURCE,
    start: str = SEALED_START,
    end: str = SEALED_END,
) -> pd.DataFrame:
    """t6_native 2026H1 OOF から新 holdout 候補期間の行のみ抽出する."""
    if not source_path.is_file():
        msg = f"holdout OOF ソースが無い: {source_path}"
        raise FileNotFoundError(msg)
    frame = pd.read_csv(source_path)
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    return frame[(frame["race_date"] >= start_ts) & (frame["race_date"] <= end_ts)].copy()


def unique_race_ids(frame: pd.DataFrame) -> set[str]:
    return set(frame["race_id"].astype(str).str.strip().unique())


def monthly_race_counts(frame: pd.DataFrame) -> list[dict[str, object]]:
    deduped = frame.drop_duplicates("race_id")
    grouped = deduped.groupby(deduped["race_date"].dt.to_period("M"))["race_id"].nunique()
    return [{"month": str(period), "race_count": int(count)} for period, count in grouped.to_dict().items()]


def overlap_count(left: set[str], right: set[str]) -> int:
    return len(left & right)


def verify_static_settlement_coverage(*, race_ids: set[str]) -> dict[str, object]:
    best_path: Path | None = None
    best_covered = 0
    per_file: list[dict[str, object]] = []
    for path in STATIC_SETTLEMENT_SUPPLEMENTS:
        if not path.is_file():
            per_file.append({"path": str(path), "exists": False, "covered": 0, "total": len(race_ids)})
            continue
        sup_ids = set(pd.read_csv(path, usecols=["race_id"])["race_id"].astype(str).str.strip().unique())
        covered = overlap_count(race_ids, sup_ids)
        per_file.append(
            {
                "path": str(path),
                "exists": True,
                "covered": covered,
                "total": len(race_ids),
                "coverage_pct": round(100.0 * covered / len(race_ids), 2) if race_ids else 0.0,
            }
        )
        if covered > best_covered:
            best_covered = covered
            best_path = path
    return {
        "mode": "static_supplement",
        "best_path": str(best_path) if best_path else None,
        "covered": best_covered,
        "total": len(race_ids),
        "coverage_pct": round(100.0 * best_covered / len(race_ids), 2) if race_ids else 0.0,
        "files": per_file,
    }


def export_db_settlement_supplement(
    *,
    holdout_oof_path: Path,
    output_path: Path = SETTLEMENT_SUPPLEMENT_OUT,
    force: bool = False,
) -> dict[str, object]:
    """DB から holdout OOF 用 settlement supplement を出力する."""
    export_settlement_supplement_for_predictions(
        predictions_path=holdout_oof_path,
        output_path=output_path,
        force=force,
    )
    oof_ids = unique_race_ids(pd.read_csv(holdout_oof_path))
    sup_ids = unique_race_ids(pd.read_csv(output_path, usecols=["race_id"]))
    covered = overlap_count(oof_ids, sup_ids)
    return {
        "mode": "db_export",
        "path": str(output_path),
        "covered": covered,
        "total": len(oof_ids),
        "coverage_pct": round(100.0 * covered / len(oof_ids), 2) if oof_ids else 0.0,
    }


def verify_overlap_checks(*, holdout_ids: set[str]) -> dict[str, object]:
    q1_frame = load_new_holdout_raw_oof(
        source_path=T6_HOLDOUT_OOF_SOURCE,
        start=DIAGNOSTIC_Q1_START,
        end=DIAGNOSTIC_Q1_END,
    )
    q1_ids = unique_race_ids(q1_frame)
    eval_overlaps: dict[str, int] = {}
    for key, path in EVAL_WINDOW_PATHS.items():
        if not path.is_file():
            eval_overlaps[key] = -1
            continue
        eval_ids = unique_race_ids(pd.read_csv(path, usecols=["race_id"]))
        eval_overlaps[key] = overlap_count(holdout_ids, eval_ids)
    q1_overlap = overlap_count(holdout_ids, q1_ids)
    return {
        "diagnostic_q1_overlap": q1_overlap,
        "eval_window_overlaps": eval_overlaps,
        "non_overlap_ok": q1_overlap == 0 and all(v == 0 for v in eval_overlaps.values() if v >= 0),
    }


def evaluate_r0_seal(
    *,
    holdout_race_count: int,
    settlement_coverage_pct: float,
    non_overlap_ok: bool,
    june_oof_pending: bool,
) -> tuple[str, bool]:
    """R0 封印可否を判定する."""
    count_ok = holdout_race_count >= MIN_HOLDOUT_RACES
    settlement_ok = settlement_coverage_pct >= 100.0
    if count_ok and settlement_ok and non_overlap_ok:
        verdict = "holdout_sealed_ok"
        proceed = True
    elif count_ok and settlement_ok and not non_overlap_ok:
        verdict = "holdout_overlap_ng"
        proceed = False
    elif count_ok and not settlement_ok:
        verdict = "holdout_settlement_ng"
        proceed = False
    else:
        verdict = "holdout_race_count_ng"
        proceed = False
    return verdict, proceed


def write_holdout_oof_slice(
    *,
    output_path: Path = HOLDOUT_OOF_SLICE_OUT,
    source_path: Path = T6_HOLDOUT_OOF_SOURCE,
) -> tuple[Path, pd.DataFrame]:
    """新 holdout 用 raw OOF スライスを書き出す (fit 禁止 · 封印対象)."""
    frame = load_new_holdout_raw_oof(source_path=source_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_path, index=False)
    return output_path, frame


def build_phase_r0_artifact(
    *,
    export_settlement: bool = True,
    force_settlement_export: bool = False,
    holdout_oof_path: Path = HOLDOUT_OOF_SLICE_OUT,
    settlement_output_path: Path = SETTLEMENT_SUPPLEMENT_OUT,
) -> PhaseR0Artifact:
    """R0 封印 evidence artifact を構築する."""
    holdout_oof_path, frame = write_holdout_oof_slice(output_path=holdout_oof_path)
    holdout_ids = unique_race_ids(frame)
    race_count = len(holdout_ids)
    deduped = frame.drop_duplicates("race_id")
    oof_min = deduped["race_date"].min()
    oof_max = deduped["race_date"].max()
    june_pending = oof_max < pd.Timestamp(SEALED_END) or deduped[deduped["race_date"].dt.month == 6].empty

    static_settlement = verify_static_settlement_coverage(race_ids=holdout_ids)
    settlement: dict[str, object]
    if export_settlement:
        try:
            settlement = export_db_settlement_supplement(
                holdout_oof_path=holdout_oof_path,
                output_path=settlement_output_path,
                force=force_settlement_export,
            )
            settlement["static_reference"] = static_settlement
        except Exception as exc:
            logger.warning("phase_r0_db_settlement_export_failed", error=str(exc))
            settlement = static_settlement
            settlement["db_export_error"] = str(exc)
    else:
        settlement = static_settlement

    overlap = verify_overlap_checks(holdout_ids=holdout_ids)
    coverage_pct = as_float(settlement.get("coverage_pct"), default=0.0)
    verdict, proceed = evaluate_r0_seal(
        holdout_race_count=race_count,
        settlement_coverage_pct=coverage_pct,
        non_overlap_ok=bool(overlap.get("non_overlap_ok")),
        june_oof_pending=june_pending,
    )

    notes = [
        "封印後は fit · 閾値探索 · 中間採用判断に使用しない (R-G5 のみ)。",
        "2026 Q1 (sealed_2026Q1) は診断専用 · 採用 GO/NO-GO 不可。",
    ]
    if june_pending:
        notes.append("2026-06 OOF 到着後は母数 evidence を更新するが、封印方針は維持する。")

    return PhaseR0Artifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach="phase_r0_new_holdout_seal",
        sealed_period={
            "start": SEALED_START,
            "end": SEALED_END,
            "window_key": SEALED_WINDOW_KEY,
        },
        holdout_oof_slice_path=str(holdout_oof_path),
        holdout_race_count=race_count,
        oof_date_range={
            "min": oof_min.strftime("%Y-%m-%d") if pd.notna(oof_min) else None,
            "max": oof_max.strftime("%Y-%m-%d") if pd.notna(oof_max) else None,
        },
        june_oof_pending=june_pending,
        monthly_race_counts=monthly_race_counts(frame),
        overlap_checks=overlap,
        settlement=settlement,
        seal_declaration={
            "sealed_at": datetime.now(tz=UTC).date().isoformat(),
            "fit_forbidden": True,
            "threshold_search_forbidden": True,
            "interim_adoption_forbidden": True,
            "adoption_gate_only": "R-G5",
            "diagnostic_q1_window_key": DIAGNOSTIC_Q1_WINDOW_KEY,
        },
        verdict=verdict,
        proceed=proceed,
        notes=notes,
    )


def render_phase_r0_markdown(artifact: PhaseR0Artifact) -> str:
    """R0 evidence Markdown を生成する."""
    sealed = artifact.get("sealed_period", {})
    oof_range = artifact.get("oof_date_range", {})
    settlement = artifact.get("settlement", {})
    overlap = artifact.get("overlap_checks", {})
    seal = artifact.get("seal_declaration", {})
    monthly = artifact.get("monthly_race_counts", [])
    eval_overlaps = cast(dict[str, int], overlap.get("eval_window_overlaps", {}))

    race_count = int(artifact.get("holdout_race_count", 0))
    count_label = "PASS" if race_count >= MIN_HOLDOUT_RACES else "NG"
    june_label = "未到着 (pending)" if artifact.get("june_oof_pending") else "到着済"
    overlap_label = "PASS" if overlap.get("non_overlap_ok") else "NG"
    settlement_path = settlement.get("path", "(static のみ)")

    monthly_lines = "\n".join(f"| {row.get('month')} | {row.get('race_count')} |" for row in monthly)
    note_lines = "\n".join(f"- {note}" for note in artifact.get("notes", []))

    lines = [
        "# Phase R R0 — 新 holdout 封印宣言 · 母数確認",
        "",
        f"- verified_at: **{datetime.now(tz=UTC).date().isoformat()}**",
        "- plan: [`v37_phase_r_l1_pipeline_rebuild.md`]"
        "(../../../docs/history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)",
        "- Phase Q クローズ: [`phase_q_q7_no_go_closure_20260605.md`](./phase_q_q7_no_go_closure_20260605.md)",
        f"- 目的: 新 holdout **{sealed.get('start')} 〜 {sealed.get('end')}** の母数確認と **封印宣言**",
        "",
        "## 1. 判定サマリー",
        "",
        "| 項目 | 結果 |",
        "| --- | --- |",
        f"| 封印窓キー | **`{sealed.get('window_key')}`** |",
        f"| 暦上の期間 | {sealed.get('start')} 〜 {sealed.get('end')} |",
        f"| OOF ユニークレース数 | **{race_count}** |",
        f"| OOF 実データ範囲 | {oof_range.get('min')} 〜 {oof_range.get('max')} |",
        f"| 2026-06 OOF | **{june_label}** |",
        f"| 目安 {MIN_HOLDOUT_RACES} レース | **{count_label}** |",
        f"| 決済カバレッジ | **{settlement.get('covered')}/{settlement.get('total')}** "
        f"({settlement.get('coverage_pct')}%) |",
        f"| eval/Q1 非重複 | **{overlap_label}** |",
        f"| **verdict** | **`{artifact.get('verdict')}`** |",
        f"| **proceed** | **{artifact.get('proceed')}** — R1/R2/R3 着手 |",
        "",
        "## 2. 封印宣言",
        "",
        "| 項目 | 内容 |",
        "| --- | --- |",
        f"| 封印日 | {seal.get('sealed_at')} |",
        "| fit 禁止 | **はい** |",
        "| 閾値探索禁止 | **はい** |",
        "| 中間採用判断禁止 | **はい** |",
        "| 採用判定 | **R-G5 のみ** (新 holdout) |",
        "| 2026 Q1 | **診断専用** · 採用 GO/NO-GO 不可 |",
        "",
        "## 3. データ源",
        "",
        "| 種別 | パス |",
        "| --- | --- |",
        f"| OOF ソース | `{T6_HOLDOUT_OOF_SOURCE}` |",
        f"| holdout スライス | `{artifact.get('holdout_oof_slice_path')}` |",
        f"| 決済 supplement | `{settlement_path}` |",
        "",
        "## 4. 月別内訳",
        "",
        "| 月 | ユニークレース数 |",
        "| --- | ---: |",
        monthly_lines,
        "",
        "## 5. 非重複確認",
        "",
        "| 対象 | 重複レース数 |",
        "| --- | ---: |",
        f"| 診断 Q1 (2026 Q1) | {overlap.get('diagnostic_q1_overlap')} |",
        f"| eval 2023_2024 | {eval_overlaps.get('2023_2024', 'N/A')} |",
        f"| eval 2024_2025 | {eval_overlaps.get('2024_2025', 'N/A')} |",
        "",
        "## 6. 注意 · 次アクション",
        "",
        note_lines,
        "",
        "- **R1**: t6-native 管線監査",
        "- **R2 + R3**: 2026 Q1 失敗分解 · 市場 baseline (並行可)",
        "",
        f"JSON 正本: `{DEFAULT_JSON}`",
        "",
    ]
    return "\n".join(lines)


def write_phase_r0_evidence(
    artifact: PhaseR0Artifact,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> PhaseR0Artifact:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_phase_r0_markdown(artifact), encoding="utf-8")
    return artifact


def run_phase_r0_new_holdout_seal(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
    export_settlement: bool = True,
    force_settlement_export: bool = False,
) -> PhaseR0Artifact:
    """R0 バッチ: 母数確認 · 封印 evidence 出力."""
    artifact = build_phase_r0_artifact(
        export_settlement=export_settlement,
        force_settlement_export=force_settlement_export,
    )
    write_phase_r0_evidence(artifact, json_path=json_path, md_path=md_path)
    logger.info(
        "phase_r0_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed"),
        holdout_race_count=artifact.get("holdout_race_count"),
        json_path=str(json_path),
    )
    return artifact
