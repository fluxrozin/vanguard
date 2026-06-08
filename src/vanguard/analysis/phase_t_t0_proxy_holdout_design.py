"""Phase T T0-proxy: eval 非重複ギャップ holdout 設計 (案 A · T-G6-proxy)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_odds_snapshot, load_quinella_bracket_odds
from vanguard.analysis.object_coercion import as_dict, as_int
from vanguard.analysis.phase_t_t0_release_c_holdout_design import (
    MIN_HOLDOUT_RACES,
    probe_db_races_in_period,
    verify_release_c_overlaps,
)
from vanguard.analysis.phase_t_t6b_limited_backtest import EXT_A_CALIBRATED_OOF_ROOT

logger = structlog.get_logger()

APPROACH = "phase_t_t0_proxy_holdout_design"
APPROACH_VERSION = "t0_proxy_gap_2024H1_v1"

PROXY_WINDOW_KEY = "proxy_gap_2024H1"
PROXY_START = "2024-03-01"
PROXY_END = "2024-07-19"
PROXY_LABEL = "eval_gap_2024H1"

PROMOTED_FULL_OOF = EXT_A_CALIBRATED_OOF_ROOT / "oof_predictions_full.csv"
PROXY_OOF_OUT = (
    Path("artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c")
    / f"oof_predictions_{PROXY_WINDOW_KEY}.csv"
)

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t0_proxy_holdout_design_20260608.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t0_proxy_holdout_design_20260608.md")
RELEASE_C_DESIGN_JSON = Path("artifacts/monitoring/phase_t_t0_release_c_holdout_design_20260608.json")


class ProxyHoldoutDesignArtifact(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    plan_amendment: dict[str, object]
    proxy_holdout: dict[str, object]
    db_probe: dict[str, object]
    oof_coverage: dict[str, object]
    odds_data_coverage: dict[str, object]
    overlap_checks: dict[str, object]
    release_c_formal: dict[str, object]
    verdict: str
    proceed_to_proxy_bt: bool
    notes: list[str]


def _race_ids_from_oof_slice(*, start: str = PROXY_START, end: str = PROXY_END) -> set[str]:
    if not PROMOTED_FULL_OOF.is_file():
        return set()
    frame = pd.read_csv(PROMOTED_FULL_OOF, usecols=["race_id", "race_date"])
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    sliced = frame[(frame["race_date"] >= start_ts) & (frame["race_date"] <= end_ts)]
    return {str(r) for r in sliced["race_id"].astype(str).unique()}


def probe_proxy_oof_coverage() -> dict[str, object]:
    """promoted full OOF から proxy 窓のカバレッジを返す."""
    if not PROMOTED_FULL_OOF.is_file():
        return {"available": False, "reason": f"missing:{PROMOTED_FULL_OOF}"}
    frame = pd.read_csv(PROMOTED_FULL_OOF, usecols=["race_id", "race_date", "odds"])
    frame["race_date"] = pd.to_datetime(frame["race_date"], errors="coerce")
    start_ts = pd.Timestamp(PROXY_START)
    end_ts = pd.Timestamp(PROXY_END)
    sliced = frame[(frame["race_date"] >= start_ts) & (frame["race_date"] <= end_ts)]
    race_count = int(sliced["race_id"].nunique())
    odds_non_null = int(pd.to_numeric(sliced["odds"], errors="coerce").notna().sum()) if not sliced.empty else 0
    dates = sliced["race_date"].dropna()
    return {
        "available": race_count > 0,
        "holdout_race_count": race_count,
        "row_count": len(sliced),
        "oof_odds_non_null_rows": odds_non_null,
        "oof_date_min": str(dates.min().date()) if not dates.empty else None,
        "oof_date_max": str(dates.max().date()) if not dates.empty else None,
        "expected_window": f"{PROXY_START} .. {PROXY_END}",
        "min_races_required": MIN_HOLDOUT_RACES,
        "oof_ready": race_count >= MIN_HOLDOUT_RACES,
    }


def probe_proxy_odds_data_coverage() -> dict[str, object]:
    """BT 用オッズ・決済データの proxy 窓カバレッジ."""
    snap = load_odds_snapshot(start_date=PROXY_START, end_date=PROXY_END, snapshot_key="t6")
    qb = load_quinella_bracket_odds(start_date=PROXY_START, end_date=PROXY_END)
    oof_ids = _race_ids_from_oof_slice()
    qb_races = set(qb["race_id"].astype(str).unique()) if not qb.empty else set()
    missing_qb = sorted(oof_ids - qb_races) if oof_ids else []
    return {
        "odds_anomaly_t6_snapshot_rows": len(snap),
        "odds_anomaly_t6_snapshot_races": int(snap["race_id"].nunique()) if not snap.empty else 0,
        "odds_anomaly_available": len(snap) > 0,
        "quinella_bracket_rows": len(qb),
        "quinella_bracket_races": len(qb_races),
        "quinella_bracket_missing_race_count": len(missing_qb),
        "bt_uses_oof_static_odds": True,
        "bt_uses_settlement_supplement_from_db": True,
        "note": (
            "proxy BT は OOF odds 列 + DB settlement supplement を正本とする。"
            "odds_anomaly 時系列が無くても pro_quint BT は eval 窓と同経路で実行可能。"
        ),
    }


def build_proxy_holdout_design_artifact() -> ProxyHoldoutDesignArtifact:
    """T0-proxy 計画改定 evidence."""
    db_probe = probe_db_races_in_period(start=PROXY_START, end=PROXY_END)
    oof_coverage = probe_proxy_oof_coverage()
    odds_coverage = probe_proxy_odds_data_coverage()

    candidate_ids = _race_ids_from_oof_slice()
    if not candidate_ids:
        db_race_count = as_int(db_probe.get("unique_race_count"), 0)
        if db_race_count > 0:
            from vanguard.analysis.data_loader import load_race_entries

            entries = load_race_entries(start_date=PROXY_START, end_date=PROXY_END)
            candidate_ids = {str(r) for r in entries["race_id"].astype(str).unique()}

    overlap = verify_release_c_overlaps(candidate_ids=candidate_ids)
    oof_races = as_int(oof_coverage.get("holdout_race_count"), 0)
    non_overlap_ok = bool(overlap.get("non_overlap_ok"))
    oof_ready = oof_races >= MIN_HOLDOUT_RACES

    if oof_ready and non_overlap_ok:
        verdict = "proxy_holdout_design_ok"
        proceed = True
    elif not non_overlap_ok:
        verdict = "proxy_holdout_overlap_ng"
        proceed = False
    else:
        verdict = "proxy_holdout_oof_insufficient"
        proceed = False

    release_c_formal: dict[str, object] = {"design_json": str(RELEASE_C_DESIGN_JSON)}
    if RELEASE_C_DESIGN_JSON.is_file():
        release_c_formal["unchanged"] = True
        release_c_formal["formal_window_key"] = "sealed_2026Q3"

    notes = [
        "計画改定: T6-proxy holdout = eval 非重複ギャップ (2024-03-01 .. 2024-07-19)。",
        "T-G6-proxy は開発・パイプライン検証用。Release C 正式 T-G6 (sealed_2026Q3) は 2026 Q3 DB 到着後も維持。",
        "sealed_2026Q2 は Phase T fit/tuning 禁止 (変更なし)。",
        "odds_anomaly t6 スナップショットは proxy 期間で 0 件 — BT は OOF static odds + settlement supplement。",
        f"枠連オッズ欠損レース: {odds_coverage.get('quinella_bracket_missing_race_count')} 件 (近似フォールバック)。",
    ]

    return ProxyHoldoutDesignArtifact(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=APPROACH_VERSION,
        plan_amendment={
            "amended_at": "2026-06-08",
            "from_window": "sealed_2026Q3 (DB pending)",
            "proxy_window_key": PROXY_WINDOW_KEY,
            "proxy_period": f"{PROXY_START} .. {PROXY_END}",
            "gate_id": "T-G6-proxy",
            "formal_release_c_deferred": True,
        },
        proxy_holdout={
            "window_key": PROXY_WINDOW_KEY,
            "label": PROXY_LABEL,
            "period": f"{PROXY_START} .. {PROXY_END}",
            "oof_output_path": str(PROXY_OOF_OUT),
        },
        db_probe=db_probe,
        oof_coverage=oof_coverage,
        odds_data_coverage=odds_coverage,
        overlap_checks=overlap,
        release_c_formal=release_c_formal,
        verdict=verdict,
        proceed_to_proxy_bt=proceed,
        notes=notes,
    )


def render_proxy_holdout_design_markdown(artifact: ProxyHoldoutDesignArtifact) -> str:
    """T0-proxy evidence Markdown."""
    plan = as_dict(artifact.get("plan_amendment"))
    proxy = as_dict(artifact.get("proxy_holdout"))
    db = as_dict(artifact.get("db_probe"))
    oof = as_dict(artifact.get("oof_coverage"))
    odds = as_dict(artifact.get("odds_data_coverage"))
    overlap = as_dict(artifact.get("overlap_checks"))
    formal = as_dict(artifact.get("release_c_formal"))
    note_lines = "\n".join(f"- {n}" for n in artifact.get("notes", []))

    return f"""# Phase T T0-proxy — Holdout 計画改定 (案 A)

- generated_at: `{artifact.get("generated_at")}`
- verdict: **`{artifact.get("verdict")}`**
- proceed_to_proxy_bt: **`{artifact.get("proceed_to_proxy_bt")}`**

## 0. 要点

| 項目 | 値 |
| --- | --- |
| **proxy 窓** | **`{proxy.get("window_key")}`** · {proxy.get("period")} |
| **ゲート** | **{plan.get("gate_id")}** (正式 T-G6 とは別) |
| **OOF レース数** | **{oof.get("holdout_race_count")}** |
| **eval 窓との重複** | **{"なし" if overlap.get("non_overlap_ok") else "あり"}** |
| **odds_anomaly t6** | **{odds.get("odds_anomaly_t6_snapshot_races")} レース** |

## 1. 計画改定

- 旧: sealed_2026Q3 (2026 Q3 · DB 待ち)
- 新: **proxy_gap_2024H1** — eval_2023_2024 と eval_2024_2025 の**間**のギャップ期間
- 正式 Release C: **`{formal.get("formal_window_key")}`** は **2026-10+ も維持**

## 2. データカバレッジ

| 種別 | proxy 期間 |
| --- | --- |
| DB レース | **{db.get("unique_race_count")}** |
| OOF レース | **{oof.get("holdout_race_count")}** |
| OOF odds 行 | **{oof.get("oof_odds_non_null_rows")}** |
| odds_anomaly t6 | **{odds.get("odds_anomaly_t6_snapshot_races")}** |
| 枠連オッズ | **{odds.get("quinella_bracket_races")}** レース |
| 枠連欠損 | **{odds.get("quinella_bracket_missing_race_count")}** レース |

## 3. 非重複確認

| 窓 | 重複 |
| --- | ---: |
| eval_2023_2024 | {as_dict(overlap.get("eval_window_overlaps")).get("eval_2023_2024", "—")} |
| eval_2024_2025 | {as_dict(overlap.get("eval_window_overlaps")).get("eval_2024_2025", "—")} |
| sealed_2026Q2 | {overlap.get("sealed_q2_overlap", "—")} |

## 4. 注意

{note_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def write_proxy_holdout_design_evidence(
    artifact: ProxyHoldoutDesignArtifact,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> ProxyHoldoutDesignArtifact:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_proxy_holdout_design_markdown(artifact), encoding="utf-8")
    return artifact


def run_phase_t_t0_proxy_holdout_design(
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> ProxyHoldoutDesignArtifact:
    artifact = build_proxy_holdout_design_artifact()
    write_proxy_holdout_design_evidence(artifact, json_path=json_path, md_path=md_path)
    logger.info(
        "phase_t_t0_proxy_design_complete",
        verdict=artifact.get("verdict"),
        proceed=artifact.get("proceed_to_proxy_bt"),
        json_path=str(json_path),
    )
    return artifact
