"""Phase T: proxy holdout NG 月の L1 診断 (T5 継続 · eval/proxy 窓のみ)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.layer1_t6_i3_calibration import _popularity_band_series
from vanguard.analysis.object_coercion import as_dict, as_float, as_list
from vanguard.analysis.phase_t_t0_proxy_holdout_design import (
    PROMOTED_FULL_OOF,
    PROXY_END,
    PROXY_START,
    PROXY_WINDOW_KEY,
)
from vanguard.analysis.phase_t_t5_dual_metric import (
    UNDERPRICED_R_THRESHOLD,
    _band_auc_metrics,
    _evaluate_m_rules,
    _evaluate_p_rules,
    _horse_level_metrics,
    attach_residual_labels,
)
from vanguard.analysis.phase_t_t6b_handoff_closure import POLICY_ID, PROMOTED_CANDIDATE_ID

logger = structlog.get_logger()

APPROACH = "phase_t_t5_proxy_ng_month_l1_diagnostic"
APPROACH_VERSION = "proxy_ng_l1_v1"
APPROACH_VERSION_SHOW_TOP3 = "proxy_ng_l1_show_top3_v1"

RAW_EXT_A_OOF = Path("artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a/oof_predictions_full.csv")
CALIBRATED_OOF = PROMOTED_FULL_OOF
RAW_SHOW_TOP3_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3/oof_predictions_full.csv"
)
CALIBRATED_SHOW_TOP3_OOF = Path(
    "artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c"
    "/oof_predictions_full.csv"
)
PROXY_BT_JSON = Path("artifacts/monitoring/phase_t_t6_pro_quint_bt_holdout_proxy_gap_2024H1_20260608.json")
T6_PROXY_JSON = Path("artifacts/monitoring/phase_t_t6_proxy_q_asset_reconnect_20260608.json")
T6_PROXY_SHOW_TOP3_JSON = Path("artifacts/monitoring/phase_t_t6_proxy_show_top3_recheck_20260609.json")

SHOW_TOP3_CANDIDATE_ID = "t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c"

DEFAULT_JSON = Path("artifacts/monitoring/phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.json")
DEFAULT_MD = Path("docs/analysis/evidence/phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md")
DEFAULT_SHOW_TOP3_JSON = Path("artifacts/monitoring/phase_t_t5_proxy_ng_month_l1_diagnostic_show_top3_20260609.json")
DEFAULT_SHOW_TOP3_MD = Path("docs/analysis/evidence/phase_t_t5_proxy_ng_month_l1_diagnostic_show_top3_20260609.md")

T_G6_SUBWINDOW_ROI_MIN = 0.90


class ProxyNgMonthL1Diagnostic(TypedDict, total=False):
    generated_at: str
    approach: str
    approach_version: str
    candidate_id: str
    policy_id: str
    proxy_window: dict[str, object]
    oof_sources: dict[str, str]
    monthly_l1: list[dict[str, object]]
    ng_vs_pass_summary: dict[str, object]
    root_cause: list[str]
    recommended_next: list[str]
    v2d_design_sketch: dict[str, object]


def _ensure_pred_r_hat(frame: pd.DataFrame) -> pd.DataFrame:
    work = frame.copy()
    if "pred_r_hat" not in work.columns:
        if "pred_r_lift" in work.columns:
            work["pred_r_hat"] = pd.to_numeric(work["pred_r_lift"], errors="coerce")
        elif {"pred_proba", "implied_prob_norm"}.issubset(work.columns):
            work["pred_r_hat"] = pd.to_numeric(work["pred_proba"], errors="coerce") - pd.to_numeric(
                work["implied_prob_norm"], errors="coerce"
            )
        else:
            work["pred_r_hat"] = 0.0
    return work


def _slice_proxy_window(frame: pd.DataFrame) -> pd.DataFrame:
    work = frame.copy()
    work["race_date"] = pd.to_datetime(work["race_date"], errors="coerce")
    start_ts = pd.Timestamp(PROXY_START)
    end_ts = pd.Timestamp(PROXY_END)
    return work[(work["race_date"] >= start_ts) & (work["race_date"] <= end_ts)].copy()


def _merge_calibrated_proba(raw: pd.DataFrame, calibrated: pd.DataFrame) -> pd.DataFrame:
    cal_cols = calibrated[["race_id", "horse_number", "pred_proba"]].rename(columns={"pred_proba": "pred_proba_cal"})
    merged = raw.merge(cal_cols, on=["race_id", "horse_number"], how="left")
    if merged["pred_proba_cal"].notna().any():
        merged["pred_proba"] = merged["pred_proba_cal"].fillna(merged.get("pred_proba"))
    merged = merged.drop(columns=["pred_proba_cal"], errors="ignore")
    return merged


def _top2_selection_metrics(frame: pd.DataFrame, *, score_col: str = "pred_proba") -> dict[str, object]:
    winner_hits: list[bool] = []
    show_hits: list[bool] = []
    for _, group in frame.groupby("race_id", observed=True):
        winners = pd.to_numeric(group["target_win"], errors="coerce").fillna(0).astype(int)
        if int(winners.sum()) != 1:
            continue
        top = group.nlargest(2, score_col)
        winner_hits.append(bool((pd.to_numeric(top["target_win"], errors="coerce").fillna(0) > 0).any()))
        if "target_show" in top.columns:
            show_hits.append(bool((pd.to_numeric(top["target_show"], errors="coerce").fillna(0) > 0).any()))
    return {
        "winner_in_top2_rate": float(np.mean(winner_hits)) if winner_hits else None,
        "show_in_top2_rate": float(np.mean(show_hits)) if show_hits else None,
        "n_races_top2_evaluated": len(winner_hits),
    }


def _underpriced_sign_hit(frame: pd.DataFrame) -> float | None:
    residual = pd.to_numeric(frame["residual_win"], errors="coerce")
    r_hat = pd.to_numeric(frame["pred_r_hat"], errors="coerce")
    mask = residual > UNDERPRICED_R_THRESHOLD
    if not mask.any():
        return None
    return float((r_hat[mask] > 0).mean())


def _load_monthly_doctrine_roi(*, t6_proxy_json: Path = T6_PROXY_JSON) -> dict[str, dict[str, object]]:
    """T6-proxy artifact から standard 月別 ROI を読む."""
    out: dict[str, dict[str, object]] = {}
    if not t6_proxy_json.is_file():
        return out
    payload = json.loads(t6_proxy_json.read_text(encoding="utf-8"))
    for row in as_list(payload.get("monthly_roi_proxy")):
        block = as_dict(row)
        if block.get("preset_key") != "standard":
            continue
        month = str(block.get("month", ""))
        roi = as_float(block.get("roi"))
        if not month or roi is None:
            continue
        out[month] = {
            "doctrine_bt_roi_pct": roi * 100.0,
            "doctrine_bt_pass_90pct": roi >= T_G6_SUBWINDOW_ROI_MIN,
        }
    return out


def _monthly_l1_row(
    frame: pd.DataFrame,
    *,
    month: str,
    doctrine: dict[str, object],
) -> dict[str, object]:
    metrics = _horse_level_metrics(frame)
    bands = _band_auc_metrics(frame)
    m_rules = _evaluate_m_rules(metrics, bands)
    p_rules = _evaluate_p_rules(metrics)
    top2 = _top2_selection_metrics(frame)
    band_rows: list[dict[str, object]] = []
    work = frame.copy()
    work["popularity_band"] = _popularity_band_series(work)
    for band, group in work.groupby("popularity_band", observed=True):
        residual = pd.to_numeric(group["residual_win"], errors="coerce")
        band_rows.append(
            {
                "band": str(band),
                "n": len(group),
                "win_rate": float(pd.to_numeric(group["target_win"], errors="coerce").fillna(0).mean()),
                "underpriced_rate": float((residual > UNDERPRICED_R_THRESHOLD).mean()),
                "sign_hit_underpriced": _underpriced_sign_hit(group),
            }
        )
    return {
        "month": month,
        "n_rows": len(frame),
        "n_races": int(frame["race_id"].nunique()),
        **doctrine,
        "horse_metrics": metrics,
        "m_rules": m_rules,
        "p_rules": p_rules,
        "top2_per_race": top2,
        "popularity_bands": band_rows,
        "sign_hit_underpriced_all": _underpriced_sign_hit(frame),
    }


def _ng_vs_pass_summary(monthly: list[dict[str, object]]) -> dict[str, object]:
    ng_rows = [r for r in monthly if not bool(as_dict(r).get("doctrine_bt_pass_90pct"))]
    pass_rows = [r for r in monthly if bool(as_dict(r).get("doctrine_bt_pass_90pct"))]

    def _avg(rows: list[dict[str, object]], path: tuple[str, ...]) -> float | None:
        vals: list[float] = []
        for row in rows:
            cur: object = row
            for key in path:
                if not isinstance(cur, dict):
                    cur = None
                    break
                cur = cast(dict[str, object], cur).get(key)
            val = as_float(cur) if cur is not None else None
            if val is not None:
                vals.append(val)
        return float(np.mean(vals)) if vals else None

    return {
        "ng_months": [as_dict(r).get("month") for r in ng_rows],
        "pass_months": [as_dict(r).get("month") for r in pass_rows],
        "ng_avg_delta_auc": _avg(ng_rows, ("horse_metrics", "delta_auc_vs_implied_norm")),
        "pass_avg_delta_auc": _avg(pass_rows, ("horse_metrics", "delta_auc_vs_implied_norm")),
        "ng_avg_winner_in_top2": _avg(ng_rows, ("top2_per_race", "winner_in_top2_rate")),
        "pass_avg_winner_in_top2": _avg(pass_rows, ("top2_per_race", "winner_in_top2_rate")),
        "ng_avg_sign_hit_underpriced": _avg(ng_rows, ("sign_hit_underpriced_all",)),
        "pass_avg_sign_hit_underpriced": _avg(pass_rows, ("sign_hit_underpriced_all",)),
        "ng_m_rules_all_pass_count": sum(1 for r in ng_rows if as_dict(r.get("m_rules")).get("all_pass")),
        "pass_m_rules_all_pass_count": sum(1 for r in pass_rows if as_dict(r.get("m_rules")).get("all_pass")),
    }


def _build_root_cause(summary: dict[str, object], monthly: list[dict[str, object]]) -> list[str]:
    causes: list[str] = []
    ng_delta = as_float(summary.get("ng_avg_delta_auc"))
    pass_delta = as_float(summary.get("pass_avg_delta_auc"))
    if ng_delta is not None and pass_delta is not None and ng_delta < pass_delta - 0.005:
        causes.append("NG 月は市場比 ΔAUC が PASS 月より低い (L1 優位の月次ブレ)")

    ng_top2 = as_float(summary.get("ng_avg_winner_in_top2"))
    pass_top2 = as_float(summary.get("pass_avg_winner_in_top2"))
    if ng_top2 is not None and pass_top2 is not None and ng_top2 < pass_top2 - 0.02:
        causes.append("NG 月は top2_per_race の勝ち馬捕捉率が PASS 月より低い")

    for row in monthly:
        block = as_dict(row)
        if bool(block.get("doctrine_bt_pass_90pct")):
            continue
        month = block.get("month")
        m_rules = as_dict(block.get("m_rules"))
        if not m_rules.get("M1"):
            causes.append(f"{month}: M1 (ΔAUC vs 市場) 未達")
        if not m_rules.get("M4"):
            causes.append(f"{month}: M4 (ECE) 未達 — 校正ドリフト疑い")
        top2 = as_dict(block.get("top2_per_race"))
        if as_float(top2.get("winner_in_top2_rate"), 1.0) < 0.22:
            causes.append(f"{month}: top2 勝ち馬捕捉率が低い (<22%)")

    zero_roi_months = [
        str(as_dict(r).get("month"))
        for r in monthly
        if as_float(as_dict(r).get("doctrine_bt_roi_pct"), default=1.0) <= 0.01
    ]
    if zero_roi_months:
        causes.append(f"{'/'.join(zero_roi_months)}: doctrine BT ROI 0% — 実行層全滅または L1 選抜が全外れ (下振れ)")

    if not causes:
        causes.append("月次 L1 指標だけでは NG 原因を単一特定できない — 券種別 BT 監査を併用")
    return causes


def _v2d_design_sketch(summary: dict[str, object]) -> dict[str, object]:
    return {
        "scope": "eval/proxy 窓のみ · holdout 適応禁止",
        "candidates": [
            {
                "id": "v2d_band_conditional_residual",
                "hypothesis": "人気帯別 residual ヘッド (4-6 / 7-9 / 10+) で NG 月の中穴帯 sign_hit を改善",
                "eval_only": True,
            },
            {
                "id": "v2d_show_top3_joint_target",
                "hypothesis": "Core (複勝/ワイド) 整合のため show/top3 多タスクで top2 捕捉率を上げる",
                "eval_only": True,
            },
            {
                "id": "v2d_calibration_drift_guard",
                "hypothesis": "proxy 月別 ECE 監視 + 月次再校正は holdout 禁止 · eval 窓 Platt 再 fit の ablation のみ",
                "eval_only": True,
            },
        ],
        "ng_months": summary.get("ng_months"),
        "gate": "T5 二階 PASS 後に T6-proxy doctrine BT 再確認 (採用判断は sealed_2026Q3)",
    }


def run_proxy_ng_month_l1_diagnostic(
    *,
    raw_oof_path: Path = RAW_EXT_A_OOF,
    calibrated_oof_path: Path = CALIBRATED_OOF,
    candidate_id: str = PROMOTED_CANDIDATE_ID,
    policy_id: str = POLICY_ID,
    t6_proxy_json: Path = T6_PROXY_JSON,
    approach_version: str = APPROACH_VERSION,
    v2d_ablation_complete: bool = False,
) -> ProxyNgMonthL1Diagnostic:
    """proxy 窓を月別に L1 指標分解する."""
    if not raw_oof_path.is_file():
        msg = f"raw OOF が無い: {raw_oof_path}"
        raise FileNotFoundError(msg)

    raw = pd.read_csv(raw_oof_path)
    if "implied_prob_norm" not in raw.columns:
        raw = attach_residual_labels(raw)
    raw = _ensure_pred_r_hat(raw)

    if calibrated_oof_path.is_file():
        cal = pd.read_csv(calibrated_oof_path)
        raw = _merge_calibrated_proba(raw, cal)

    proxy = _slice_proxy_window(raw)
    if proxy.empty:
        msg = f"proxy 窓 OOF が空: {PROXY_START} .. {PROXY_END}"
        raise ValueError(msg)

    doctrine_by_month = _load_monthly_doctrine_roi(t6_proxy_json=t6_proxy_json)
    proxy["month"] = pd.to_datetime(proxy["race_date"], errors="coerce").dt.to_period("M").astype(str)

    monthly: list[dict[str, object]] = []
    for month, group in proxy.groupby("month", sort=True):
        doctrine = doctrine_by_month.get(str(month), {"doctrine_bt_roi_pct": None, "doctrine_bt_pass_90pct": None})
        monthly.append(_monthly_l1_row(group, month=str(month), doctrine=doctrine))

    summary = _ng_vs_pass_summary(monthly)
    root_cause = _build_root_cause(summary, monthly)
    if v2d_ablation_complete:
        recommended = [
            "v2d 能動 ablation は完了 — 新仮説が立つまで eval 窓 WF は保留",
            "proxy NG 月 (例: 2024-05) は sealed_2026Q3 正式 T-G6 まで採用根拠にしない",
            "sealed_2026Q3 DB 到着後に R0 同型で封印 → holdout pro_quint BT → T-G6",
            "6 月 OOF 到着後に R5-final post-close audit (採用判断は変更しない)",
        ]
    else:
        recommended = [
            "v2d_band_conditional_residual を eval 窓 WF ablation で試験 (holdout 禁止)",
            "NG 月の popularity band 別 sign_hit を T5 ゲート P4 と併記",
            "proxy 窓 preset チューニングは行わない (過適合リスク)",
            "sealed_2026Q3 到着後に正式 T-G6 のみ採用判断",
        ]

    return ProxyNgMonthL1Diagnostic(
        generated_at=datetime.now(tz=UTC).isoformat(),
        approach=APPROACH,
        approach_version=approach_version,
        candidate_id=candidate_id,
        policy_id=policy_id,
        proxy_window={
            "window_key": PROXY_WINDOW_KEY,
            "start": PROXY_START,
            "end": PROXY_END,
            "n_rows": len(proxy),
            "n_races": int(proxy["race_id"].nunique()),
        },
        oof_sources={
            "raw_oof": str(raw_oof_path),
            "calibrated_oof": str(calibrated_oof_path),
            "proxy_bt_json": str(PROXY_BT_JSON),
            "t6_proxy_json": str(t6_proxy_json),
        },
        monthly_l1=monthly,
        ng_vs_pass_summary=summary,
        root_cause=root_cause,
        recommended_next=recommended,
        v2d_design_sketch=_v2d_design_sketch(summary),
    )


def render_proxy_ng_month_l1_markdown(artifact: ProxyNgMonthL1Diagnostic) -> str:
    """evidence Markdown."""
    proxy = as_dict(artifact.get("proxy_window"))
    summary = as_dict(artifact.get("ng_vs_pass_summary"))
    sketch = as_dict(artifact.get("v2d_design_sketch"))
    root = artifact.get("root_cause") or []
    rec = artifact.get("recommended_next") or []

    month_lines: list[str] = []
    for row in artifact.get("monthly_l1") or []:
        block = as_dict(row)
        hm = as_dict(block.get("horse_metrics"))
        mr = as_dict(block.get("m_rules"))
        top2 = as_dict(block.get("top2_per_race"))
        roi = block.get("doctrine_bt_roi_pct")
        roi_str = f"{as_float(roi):.1f}%" if roi is not None else "—"
        pass_flag = block.get("doctrine_bt_pass_90pct")
        verdict = "PASS" if pass_flag else "NG"
        month_lines.append(
            f"| {block.get('month')} | {verdict} | {roi_str} | "
            f"{as_float(hm.get('delta_auc_vs_implied_norm')):+.4f} | "
            f"{as_float(hm.get('ece')):.4f} | "
            f"{as_float(top2.get('winner_in_top2_rate')):.1%} | "
            f"{mr.get('all_pass')} |"
        )

    cause_lines = "\n".join(f"- {c}" for c in root)
    rec_lines = "\n".join(f"- {r}" for r in rec)
    cand_lines = "\n".join(
        f"- **{as_dict(c).get('id')}**: {as_dict(c).get('hypothesis')}" for c in as_list(sketch.get("candidates"))
    )
    ng_dauc = as_float(summary.get("ng_avg_delta_auc"))
    pass_dauc = as_float(summary.get("pass_avg_delta_auc"))
    ng_top2 = as_float(summary.get("ng_avg_winner_in_top2"))
    pass_top2 = as_float(summary.get("pass_avg_winner_in_top2"))

    return f"""# Phase T proxy NG 月 L1 診断

- generated_at: `{artifact.get("generated_at")}`
- candidate: **`{artifact.get("candidate_id")}`** · policy: **`{artifact.get("policy_id")}`**
- proxy 窓: **`{proxy.get("window_key")}`** ({proxy.get("start")} .. {proxy.get("end")})

## 0. 要点

proxy holdout で **doctrine BT 月別 NG** となった月について、**L1 指標だけ**を月次分解した。
preset チューニングや holdout 適応は行わない。

## 1. NG vs PASS サマリ

| 項目 | NG 月 | PASS 月 |
| --- | --- | --- |
| 対象月 | {summary.get("ng_months")} | {summary.get("pass_months")} |
| 平均 ΔAUC vs 市場 | {ng_dauc:+.4f} | {pass_dauc:+.4f} |
| top2 勝ち馬捕捉率 | {ng_top2:.1%} | {pass_top2:.1%} |
| underpriced sign_hit | {summary.get("ng_avg_sign_hit_underpriced")} | {summary.get("pass_avg_sign_hit_underpriced")} |
| M ルール全 PASS 月数 | {summary.get("ng_m_rules_all_pass_count")} | {summary.get("pass_m_rules_all_pass_count")} |

## 2. 月別 L1 と doctrine BT

| 月 | BT | doctrine ROI | ΔAUC | ECE | top2 勝ち捕捉 | M全PASS |
| --- | --- | ---: | ---: | ---: | ---: | --- |
{chr(10).join(month_lines) if month_lines else "| — | — | — | — | — | — | — |"}

## 3. 根因候補

{cause_lines}

## 4. 次アクション (v2d 設計)

{cand_lines}

{rec_lines}

JSON 正本: `{DEFAULT_JSON}`
"""


def write_proxy_ng_month_l1_diagnostic(
    artifact: ProxyNgMonthL1Diagnostic,
    *,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> ProxyNgMonthL1Diagnostic:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(dict(artifact), ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_proxy_ng_month_l1_markdown(artifact), encoding="utf-8")
    return artifact


def run_and_save_proxy_ng_month_l1_diagnostic(
    *,
    raw_oof_path: Path = RAW_EXT_A_OOF,
    calibrated_oof_path: Path = CALIBRATED_OOF,
    candidate_id: str = PROMOTED_CANDIDATE_ID,
    policy_id: str = POLICY_ID,
    t6_proxy_json: Path = T6_PROXY_JSON,
    approach_version: str = APPROACH_VERSION,
    v2d_ablation_complete: bool = False,
    json_path: Path = DEFAULT_JSON,
    md_path: Path = DEFAULT_MD,
) -> ProxyNgMonthL1Diagnostic:
    artifact = run_proxy_ng_month_l1_diagnostic(
        raw_oof_path=raw_oof_path,
        calibrated_oof_path=calibrated_oof_path,
        candidate_id=candidate_id,
        policy_id=policy_id,
        t6_proxy_json=t6_proxy_json,
        approach_version=approach_version,
        v2d_ablation_complete=v2d_ablation_complete,
    )
    write_proxy_ng_month_l1_diagnostic(artifact, json_path=json_path, md_path=md_path)
    logger.info(
        "phase_t_t5_proxy_ng_month_l1_diagnostic_complete",
        json_path=str(json_path),
        ng_months=as_dict(artifact.get("ng_vs_pass_summary")).get("ng_months"),
    )
    return artifact
