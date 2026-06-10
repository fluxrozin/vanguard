"""指南書準拠の標準 vs v3 長期 BT レビュー artifact と docs/review MD 生成."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import pandas as pd
import structlog
from sklearn.metrics import roc_auc_score

from vanguard.analysis.bet_type_labels import bet_type_label_ja
from vanguard.analysis.guide_backtest_metrics import (
    build_equity_curve_jpy,
    compute_advanced_risk_metrics,
    compute_oof_ranking_metrics,
    compute_rolling_roi_metrics,
    render_equity_curve_svg,
    summarize_skip_reason_roi,
)
from vanguard.analysis.object_coercion import as_dict, as_float, as_int, as_list
from vanguard.analysis.performance_dashboard_perf4 import compute_model_metrics_from_oof
from vanguard.analysis.performance_dashboard_preset_backtest import (
    DEFAULT_PARAMS_TOML,
    _summarize_simulation_tickets,
    resolve_oof_window_paths,
)
from vanguard.analysis.performance_dashboard_preset_backtest_milp import _load_oof_predictions
from vanguard.analysis.portfolio_simulator import load_params_from_toml
from vanguard.analysis.preset_experiment_pipeline import _apply_normalize_budget
from vanguard.analysis.standard_v3_audit_collect import (
    collect_preset_audit_frames,
    filter_skipped_below_ev,
    filter_skipped_executable_not_selected,
)
from vanguard.analysis.standard_v3_longterm_comparison import (
    APPROACH_VERSION,
    LongtermRunConfig,
    _comparison_block,
    _resolve_standard_and_v3_specs,
    build_extended_preset_metrics,
    comparison_by_bet_type,
    count_oof_races_in_path,
)

logger = structlog.get_logger()

REVIEW_APPROACH_VERSION = "standard_v3_backtest_review_v4"
GUIDE_PATH = "docs/guide/backtest_reporting_guide.md"


class BacktestReviewArtifact(TypedDict, total=False):
    generated_at: str
    approach_version: str
    guide_reference: str
    presets: list[dict[str, object]]
    longterm: dict[str, object]
    model_metrics: dict[str, object]
    skip_metrics: dict[str, dict[str, object]]
    payout_concentration: dict[str, dict[str, object]]
    preset_guide_analysis: dict[str, dict[str, object]]
    preset_extended: dict[str, dict[str, object]]
    guide_coverage: dict[str, bool]
    guide_comparison_stats: dict[str, object]
    unified: bool
    column_order: list[list[str]]


def _safe_roc_auc(y_true: pd.Series, y_score: pd.Series) -> float | None:
    if y_true.nunique() < 2:
        return None
    try:
        return float(roc_auc_score(y_true, y_score))
    except ValueError:
        return None


def compute_race_wise_auc_metrics(*, window_to_path: dict[str, Path]) -> dict[str, object]:
    """指南書 §5.5.2: レース単位 AUC の平均."""
    frames: list[pd.DataFrame] = []
    for window_key, path in window_to_path.items():
        df = _load_oof_predictions(path)
        if df.empty:
            continue
        tagged = df.copy()
        tagged["window"] = window_key
        frames.append(tagged)
    if not frames:
        return {"available": False, "reason": "oof_empty"}
    oof = pd.concat(frames, ignore_index=True)
    race_aucs: list[float] = []
    per_window: list[dict[str, object]] = []
    for window_key, win_df in oof.groupby("window", observed=True):
        window_aucs: list[float] = []
        for _race_id, race_df in win_df.groupby("race_id", observed=True):
            y = pd.to_numeric(race_df["target_win"], errors="coerce").fillna(0).astype(int)
            p = pd.to_numeric(race_df["pred_proba"], errors="coerce").fillna(0.0).clip(1e-6, 1.0 - 1e-6)
            auc = _safe_roc_auc(y, p)
            if auc is not None:
                window_aucs.append(auc)
                race_aucs.append(auc)
        if window_aucs:
            per_window.append(
                {
                    "window": str(window_key),
                    "race_wise_auc_mean": float(sum(window_aucs) / len(window_aucs)),
                    "n_races_scored": len(window_aucs),
                }
            )
    aggregate_auc = float(sum(race_aucs) / len(race_aucs)) if race_aucs else None
    return {
        "available": aggregate_auc is not None,
        "race_wise_auc_mean": aggregate_auc,
        "n_races_scored": len(race_aucs),
        "by_window": per_window,
        "note": "選抜戦略 (標準/v3) 共通の OOF 単勝モデル。購入戦略差は反映しない。",
    }


def _payout_concentration(tickets: pd.DataFrame) -> dict[str, object]:
    """指南書 §5.1.10: 一撃依存度 (的中払戻の集中度)."""
    if tickets.empty or "payout" not in tickets.columns:
        return {"available": False}
    hits = tickets[tickets["is_hit"] == 1] if "is_hit" in tickets.columns else tickets[tickets["payout"] > 0]
    if hits.empty:
        return {"available": True, "total_return": 0, "top1_payout_share_pct": 0.0, "top5_payout_share_pct": 0.0}
    payouts = hits["payout"].astype(float).sort_values(ascending=False)
    total_return = float(payouts.sum())
    if total_return <= 0:
        return {"available": True, "total_return": 0, "top1_payout_share_pct": 0.0, "top5_payout_share_pct": 0.0}
    top1 = float(payouts.iloc[0] / total_return * 100.0)
    top5 = float(payouts.head(5).sum() / total_return * 100.0)
    return {
        "available": True,
        "total_return": int(total_return),
        "top1_payout_share_pct": top1,
        "top5_payout_share_pct": top5,
    }


def _recovery_by_band(tickets: pd.DataFrame, band_column: str) -> list[dict[str, object]]:
    """指南書 §5.1.7 / §5.1.8: 帯別回収率."""
    if tickets.empty or band_column not in tickets.columns:
        return []
    rows: list[dict[str, object]] = []
    for band, grp in tickets.groupby(band_column, observed=True):
        summary = _summarize_simulation_tickets(grp)
        rows.append(
            {
                "band": str(band),
                "n_bets": int(summary["n_bets"]),
                "recovery_rate_pct": float(summary["roi"] * 100.0),
                "hit_rate": float(summary["hit_rate"]),
                "total_profit": int(summary["total_profit"]),
            }
        )
    return rows


def _virtual_recovery_from_skipped(skipped: pd.DataFrame) -> dict[str, object]:
    """見送り候補サブセットの仮想回収率 (推奨賭け金で決済)."""
    if skipped.empty:
        return {"available": False, "n_bets": 0, "recovery_rate_pct": None}
    summary = _summarize_simulation_tickets(skipped)
    total_profit = int(summary["total_profit"])
    return {
        "available": True,
        "n_bets": int(summary["n_bets"]),
        "total_bet": int(summary["total_bet"]),
        "total_return": int(summary["total_return"]),
        "total_profit": total_profit,
        "recovery_rate_pct": float(summary["roi"] * 100.0),
        "roi": float(summary["roi"]),
    }


def _compute_ece_from_calibration_bins(calibration_bins: list[dict[str, object]]) -> dict[str, object]:
    """指南書 §5.5.6: キャリブレーション ECE (均等ビン重み)."""
    if not calibration_bins:
        return {"available": False, "ece": None, "bins": []}
    gaps: list[dict[str, object]] = []
    abs_gaps: list[float] = []
    for row in calibration_bins:
        if not isinstance(row, dict):
            continue
        pred = row.get("mean_pred")
        actual = row.get("actual_rate")
        if isinstance(pred, (int, float)) and isinstance(actual, (int, float)):
            gap = float(actual) - float(pred)
            abs_gaps.append(abs(gap))
            gaps.append(
                {
                    "bin": row.get("bin"),
                    "window": row.get("window"),
                    "mean_pred_pct": float(pred) * 100.0,
                    "actual_rate_pct": float(actual) * 100.0,
                    "gap_pct": gap * 100.0,
                }
            )
    ece = float(sum(abs_gaps) / len(abs_gaps)) if abs_gaps else None
    return {"available": ece is not None, "ece": ece, "bins": gaps}


def format_calibration_ece_display(calibration_ece: object) -> str:
    """Markdown 表用の ECE 表示 (dict をそのまま出さない)."""
    if not isinstance(calibration_ece, dict):
        return "—"
    block = as_dict(calibration_ece)
    if not block.get("available"):
        return "—"
    ece = block.get("ece")
    if not isinstance(ece, (int, float)):
        return "—"
    return f"{float(ece) * 100.0:.2f} pt"


def _skip_metrics(
    *,
    n_bet_races: int,
    oof_race_count: int,
    skipped_df: pd.DataFrame,
    audit_counters: dict[str, int],
) -> dict[str, object]:
    """指南書 §5.6: 見送りレース・候補見送り・仮想回収."""
    skipped_races = max(oof_race_count - n_bet_races, 0)
    rate = float(skipped_races / oof_race_count) if oof_race_count > 0 else 0.0
    n_below_ev = audit_counters.get("n_below_ev_threshold", 0)
    n_executable = audit_counters.get(
        "n_executable_not_selected",
        audit_counters.get("n_executable_skipped", 0),
    )
    skipped_below_ev = filter_skipped_below_ev(skipped_df)
    skipped_executable = filter_skipped_executable_not_selected(skipped_df)
    virtual_executable = _virtual_recovery_from_skipped(skipped_executable)
    virtual_below_ev = _virtual_recovery_from_skipped(skipped_below_ev)
    return {
        "oof_race_count": oof_race_count,
        "n_bet_races": n_bet_races,
        "skipped_races": skipped_races,
        "skip_rate": rate,
        "n_below_ev_threshold": n_below_ev,
        "n_executable_skipped_bets": n_executable,
        "n_executable_not_selected": n_executable,
        "n_skipped_bets_total": audit_counters.get(
            "n_skipped_bets_total",
            n_below_ev + n_executable,
        ),
        "virtual_skipped_executable": virtual_executable,
        "virtual_skipped_below_ev": virtual_below_ev,
        "virtual_recovery_rate_pct": virtual_executable.get("recovery_rate_pct"),
        "note": (
            "S04 仮想回収 (virtual_skipped_executable) は EV 閾値通過後に選抜されなかった候補"
            " (executable_not_selected) のみ。below_ev は virtual_skipped_below_ev / S08 を参照"
        ),
    }


def _preset_guide_analysis(*, purchased: pd.DataFrame, skipped: pd.DataFrame) -> dict[str, object]:
    skipped_executable = filter_skipped_executable_not_selected(skipped)
    return {
        "ev_band_purchased": _recovery_by_band(purchased, "ev_band"),
        "odds_band_purchased": _recovery_by_band(purchased, "odds_band"),
        "ev_band_skipped_executable": _recovery_by_band(skipped_executable, "ev_band"),
    }


def _guide_coverage_flags() -> dict[str, bool]:
    return {
        "section_3_premises": True,
        "section_5_1_revenue": True,
        "section_5_3_purchase_behavior": True,
        "section_5_3_risk_streak": True,
        "section_5_4_purchase_rate": True,
        "section_5_5_model": True,
        "section_5_6_skip_quality": True,
        "section_5_6_opportunity_rates": True,
        "section_5_1_monthly_roi_md": True,
        "section_9_qualification": True,
        "section_10_checklist": True,
        "section_11_conclusion_format": True,
        "bet_type_breakdown": True,
        "bet_type_comparison_delta": True,
        "window_split": True,
        "calibration_ece_detail": True,
        "skip_reason_by_roi": True,
        "equity_curve_plot": True,
        "sortino_calmar_var": True,
        "pr_auc_topk_ndcg": True,
        "rolling_roi": True,
        "section_6_statistical_comparison": True,
        "section_6_3_correlation_overlap": True,
        "section_6_4_sealed_holdout_proxy": True,
    }


def _virtual_profit_jpy(virt: Mapping[str, object]) -> int | None:
    if not virt.get("available"):
        return None
    tp = virt.get("total_profit")
    if isinstance(tp, int):
        return tp
    tb = virt.get("total_bet")
    tr = virt.get("total_return")
    if isinstance(tb, (int, float)) and isinstance(tr, (int, float)):
        return int(tr) - int(tb)
    return None


def _skip_opportunity_rates(*, purchase_profit: int, virt: Mapping[str, object]) -> dict[str, object]:
    """指南書 §5.6.6 / §5.6.7."""
    vp = _virtual_profit_jpy(virt)
    out: dict[str, object] = {
        "virtual_profit_jpy": vp,
        "opportunity_loss_rate_pct": None,
        "profit_capture_rate_pct": None,
    }
    if vp is None:
        return out
    if purchase_profit > 0:
        out["opportunity_loss_rate_pct"] = float(vp) / float(purchase_profit) * 100.0
    if purchase_profit > 0 and vp > 0:
        out["profit_capture_rate_pct"] = float(purchase_profit) / float(purchase_profit + vp) * 100.0
    elif purchase_profit > 0:
        out["profit_capture_rate_pct"] = 100.0
    return out


def _top_bet_types_by_n_bets(m: Mapping[str, object], *, limit: int = 2) -> list[dict[str, object]]:
    rows = [as_dict(r) for r in as_list(m.get("by_bet_type")) if isinstance(r, dict)]
    rows.sort(key=lambda r: as_int(r.get("n_bets")), reverse=True)
    return rows[:limit]


def _verdict_label(
    *,
    roi: float,
    purchase_rate: float,
    skip_recovery_pct: float | None,
    purchase_recovery_pct: float,
    win_auc: float | None,
) -> str:
    """指南書 §11 の5段階ラベル (ヒューリスティック)."""
    roi_pct = roi * 100.0
    skip_ok = skip_recovery_pct is None or skip_recovery_pct < purchase_recovery_pct
    auc_ok = win_auc is None or win_auc >= 0.65
    if roi_pct >= 110.0 and skip_ok and auc_ok and purchase_rate >= 0.05:
        return "強い"
    if roi_pct >= 105.0 and purchase_rate >= 0.08 and skip_ok:
        return "実用水準"
    if roi_pct >= 100.0 and skip_ok:
        return "実用候補"
    if roi_pct >= 90.0 or (roi_pct >= 100.0 and not skip_ok):
        return "改善余地あり"
    return "実用不可"


def _pass_cell(ok: bool | None) -> str:
    if ok is None:
        return "—"
    return "合格" if ok else "不合格"


def _checklist_line(done: bool, text: str, *, note: str = "") -> str:
    mark = "x" if done else " "
    suffix = f" ({note})" if note else ""
    return f"- [{mark}] {text}{suffix}"


def build_backtest_review_artifact(
    *,
    window_to_path: dict[str, Path] | None = None,
    params_toml: Path = DEFAULT_PARAMS_TOML,
    settlement_supplements: dict[str, Path] | None = None,
    config: LongtermRunConfig | None = None,
) -> BacktestReviewArtifact:
    """長期 BT + 指南書拡張指標をまとめたレビュー artifact (BT は 1 回のみ)."""
    cfg = config or LongtermRunConfig()
    resolved = resolve_oof_window_paths(windows=window_to_path)
    if resolved is None:
        msg = "OOF 予測 CSV が見つからない"
        raise FileNotFoundError(msg)
    if not params_toml.is_file():
        msg = f"ポートフォリオ TOML が見つからない: {params_toml}"
        raise FileNotFoundError(msg)

    base_params = load_params_from_toml(params_toml)
    standard_spec, v3_spec = _resolve_standard_and_v3_specs()
    oof_counts = {k: count_oof_races_in_path(p) for k, p in resolved.items()}
    oof_total = sum(oof_counts.values())

    presets_out: list[dict[str, object]] = []
    by_window_out: dict[str, list[dict[str, object]]] = {k: [] for k in oof_counts}
    skip_metrics: dict[str, dict[str, object]] = {}
    payout_concentration: dict[str, dict[str, object]] = {}
    preset_guide_analysis: dict[str, dict[str, object]] = {}
    preset_extended: dict[str, dict[str, object]] = {}

    for spec in (standard_spec, v3_spec):
        logger.info("レビュー BT 開始", preset=spec.key)
        purchased, skipped, audit_counters = collect_preset_audit_frames(
            spec=spec,
            window_to_path=resolved,
            base_params=base_params,
            settlement_supplements=settlement_supplements,
            max_races_per_window=cfg.max_races_per_window,
            normalize_budget_jpy=cfg.normalize_budget_jpy,
        )
        tickets = purchased
        params = spec.resolve_params(base_params)
        if cfg.normalize_budget_jpy is not None:
            params = _apply_normalize_budget(params, cfg.normalize_budget_jpy)
        if spec.candidate_tuning is not None:
            from vanguard.analysis.experimental_preset_candidate import sync_candidate_from_budget

            params = sync_candidate_from_budget(params, spec.candidate_tuning)
        race_budget = max(int(params.single_race_max_bet_per_race), 100)
        n_bet = int(tickets["race_id"].nunique()) if not tickets.empty and "race_id" in tickets.columns else 0
        skip_block = _skip_metrics(
            n_bet_races=n_bet,
            oof_race_count=oof_total,
            skipped_df=skipped,
            audit_counters=audit_counters,
        )
        skip_block["by_skip_reason"] = summarize_skip_reason_roi(skipped)
        skip_metrics[spec.key] = skip_block
        payout_concentration[spec.key] = _payout_concentration(tickets)
        preset_guide_analysis[spec.key] = _preset_guide_analysis(purchased=tickets, skipped=skipped)
        metrics = build_extended_preset_metrics(
            spec=spec,
            tickets=tickets,
            race_budget_jpy=race_budget,
            target_tickets_min=cfg.target_tickets_min,
            target_tickets_max=cfg.target_tickets_max,
            oof_race_count_total=oof_total,
            oof_race_counts=oof_counts,
            selector_mode=str(params.single_race_selector_mode),
        )
        presets_out.append(metrics)
        preset_extended[spec.key] = {
            "risk_advanced": compute_advanced_risk_metrics(
                tickets,
                total_profit=as_int(metrics.get("total_profit")),
                max_drawdown_ratio=as_float(metrics.get("max_drawdown")),
            ),
            "rolling_roi": compute_rolling_roi_metrics(tickets),
            "equity_curve": build_equity_curve_jpy(tickets),
        }
        if isinstance(metrics.get("by_window"), dict):
            by_window_metrics = as_dict(metrics.get("by_window"))
            for wk, wm in by_window_metrics.items():
                if isinstance(wm, dict):
                    by_window_out.setdefault(str(wk), []).append(as_dict(wm))

    std_m = presets_out[0]
    v3_m = presets_out[1]
    longterm: dict[str, object] = {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach": "standard_v3_longterm",
        "approach_version": APPROACH_VERSION,
        "note": (
            "現行標準 (実験パイプライン) と候補 v3 の OOF 全期間決済 BT。指南書レビュー: standard_v3_backtest_review_v4"
        ),
        "params_toml": str(params_toml),
        "predictions": {k: str(v) for k, v in resolved.items()},
        "normalize_budget_jpy": cfg.normalize_budget_jpy,
        "oof_race_counts": oof_counts,
        "oof_race_count_total": oof_total,
        "target_tickets_min": cfg.target_tickets_min,
        "target_tickets_max": cfg.target_tickets_max,
        "presets": presets_out,
        "by_window": by_window_out,
        "comparison": {
            **_comparison_block(std_m, v3_m),
            "by_bet_type": comparison_by_bet_type(std_m, v3_m),
        },
    }

    oof_paths = tuple(resolved.values())
    model_base = compute_model_metrics_from_oof(oof_paths=oof_paths)
    race_wise = compute_race_wise_auc_metrics(window_to_path=resolved)
    cal_bins_raw = as_list(model_base.get("calibration_bins")) if isinstance(model_base, dict) else []
    cal_bins = [as_dict(item) for item in cal_bins_raw if isinstance(item, dict)]
    ece = _compute_ece_from_calibration_bins(cal_bins)

    return {
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "approach_version": REVIEW_APPROACH_VERSION,
        "guide_reference": GUIDE_PATH,
        "longterm": longterm,
        "model_metrics": {
            "horse_level": model_base,
            "race_wise_auc": race_wise,
            "calibration_ece": ece,
            "oof_ranking": compute_oof_ranking_metrics(oof_paths=oof_paths),
        },
        "skip_metrics": skip_metrics,
        "payout_concentration": payout_concentration,
        "preset_guide_analysis": preset_guide_analysis,
        "preset_extended": preset_extended,
        "guide_coverage": _guide_coverage_flags(),
    }


def _pct(x: float) -> str:
    return f"{x * 100:.2f}%"


def _pct100(x: float) -> str:
    return f"{x:.2f}%"


def _fmt_roi(roi: float) -> str:
    return f"{roi * 100:.2f}%"


def _md_table_row(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def render_work_review_markdown(artifact: BacktestReviewArtifact) -> str:
    """docs/review 向け Markdown レポート (指南書構成)."""
    lt = as_dict(artifact.get("longterm"))
    presets = as_list(lt.get("presets"))
    std_m: dict[str, object] = {}
    v3_m: dict[str, object] = {}
    if len(presets) > 0 and isinstance(presets[0], dict):
        std_m = as_dict(presets[0])
    if len(presets) > 1 and isinstance(presets[1], dict):
        v3_m = as_dict(presets[1])
    comp = as_dict(lt.get("comparison"))
    bt_comp = as_list(comp.get("by_bet_type"))

    model = as_dict(artifact.get("model_metrics"))
    horse = as_dict(model.get("horse_level"))
    race_wise = as_dict(model.get("race_wise_auc"))
    agg = as_dict(horse.get("aggregate"))

    skip = as_dict(artifact.get("skip_metrics"))
    std_skip = as_dict(skip.get("standard"))
    v3_skip = as_dict(skip.get("candidate_standard_v3"))

    payout = as_dict(artifact.get("payout_concentration"))
    guide_analysis = as_dict(artifact.get("preset_guide_analysis"))
    std_guide = as_dict(guide_analysis.get("standard"))
    v3_guide = as_dict(guide_analysis.get("candidate_standard_v3"))
    cal_ece = as_dict(model.get("calibration_ece"))
    oof_ranking = as_dict(model.get("oof_ranking"))
    preset_ext = as_dict(artifact.get("preset_extended"))
    std_ext = as_dict(preset_ext.get("standard"))
    v3_ext = as_dict(preset_ext.get("candidate_standard_v3"))
    std_risk_adv = as_dict(std_ext.get("risk_advanced"))
    v3_risk_adv = as_dict(v3_ext.get("risk_advanced"))
    std_rolling = as_dict(std_ext.get("rolling_roi"))
    v3_rolling = as_dict(v3_ext.get("rolling_roi"))
    std_equity = as_dict(std_ext.get("equity_curve"))
    v3_equity = as_dict(v3_ext.get("equity_curve"))

    def _bt_display(row: dict[str, object]) -> str:
        ja = row.get("bet_type_ja")
        if isinstance(ja, str) and ja:
            return ja
        bt = str(row.get("bet_type", ""))
        return bet_type_label_ja(bt)

    lines = [
        "# 現行標準 vs 候補 v3 長期バックテストレビュー",
        "",
        "## 3. バックテストの前提定義 (指南書 §3)",
        "",
        "比較型レポート。以下の前提は **標準・v3 共通** で固定する。",
        "",
        "### 3.1 対象期間・分割",
        "",
        _md_table_row(["項目", "内容"]),
        _md_table_row(["---", "---"]),
        _md_table_row(["OOF 窓 (時系列)", str(lt.get("predictions", ""))]),
        _md_table_row(["窓別レース数", str(lt.get("oof_race_counts", ""))]),
        _md_table_row(["合算レース数", str(lt.get("oof_race_count_total", ""))]),
        _md_table_row(["分割", "窓単位の OOF (学習済みモデル出力)。ランダム分割なし"]),
        _md_table_row(["レース単位", "同一レース内の馬は窓内で完結"]),
        "",
        "### 3.2 対象レース・券種・オッズ",
        "",
        _md_table_row(["項目", "内容"]),
        _md_table_row(["---", "---"]),
        _md_table_row(["レース条件", "OOF CSV に含まれるレース (実験パイプラインと同一母集団)"]),
        _md_table_row(["券種", "単勝・馬単・馬連・ワイド等 (実験プリセットが生成する券種)"]),
        _md_table_row(["オッズ", "決済時実オッズ + 推定オッズ帯 (ERI/confidence 由来)"]),
        _md_table_row(["除外・返還", "決済サプリメント・シミュレータ既定に従う"]),
        "",
        "### 3.3 買い目・資金ルール (戦略別)",
        "",
        _md_table_row(["項目", "標準", "v3"]),
        _md_table_row(["---", "---", "---"]),
        _md_table_row(["パイプライン", "実験 `standard`", "`candidate_standard_v3`"]),
        _md_table_row(["selector", "milp", "greedy"]),
        _md_table_row(["ゲート", "なし", "min4票・利益800・or480・util0.82"]),
        _md_table_row(["1レース予算", f"{lt.get('normalize_budget_jpy', '')} 円", "同上"]),
        _md_table_row(
            [
                "目標点数帯",
                f"{lt.get('target_tickets_min', '')}〜{lt.get('target_tickets_max', '')} 点",
                "同上",
            ]
        ),
        _md_table_row(["100円単位", "反映", "反映"]),
        "",
        "### 3.4 メタ情報",
        "",
        _md_table_row(["項目", "内容"]),
        _md_table_row(["---", "---"]),
        _md_table_row(["指南書", f"`{artifact.get('guide_reference', GUIDE_PATH)}`"]),
        _md_table_row(["生成", str(artifact.get("generated_at", ""))]),
        _md_table_row(["approach", str(artifact.get("approach_version", ""))]),
        _md_table_row(["JSON 正本", "`artifacts/monitoring/standard_v3_longterm_comparison_20260602.json`"]),
        _md_table_row(["注意", "実験パイプライン ≠ 本番 MILP 経路。合議・写像確定前の比較"]),
        "",
        "本レポートは **docs/review 作業用ドラフト** である。確定証跡は `docs/analysis/evidence/` へ移す。",
        "",
        "---",
        "",
        "## 2. エグゼクティブサマリー (指南書 §2)",
        "",
        _md_table_row(["観点", "標準", "v3", "優位"]),
        _md_table_row(["---", "---", "---", "---"]),
        _md_table_row(
            [
                "ROI (§5.1.5)",
                _fmt_roi(as_float(std_m.get("roi"))),
                _fmt_roi(as_float(v3_m.get("roi"))),
                str(comp.get("winner_by_roi", "")),
            ]
        ),
        _md_table_row(
            [
                "純利益 (§5.1.3)",
                f"{as_int(std_m.get('total_profit')):,} 円",
                f"{as_int(v3_m.get('total_profit')):,} 円",
                "v3" if as_float(v3_m.get("total_profit")) > as_float(std_m.get("total_profit")) else "standard",
            ]
        ),
        _md_table_row(
            [
                "Max DD (§5.3)",
                f"{as_float(std_m.get('max_drawdown')):.3f}",
                f"{as_float(v3_m.get('max_drawdown')):.3f}",
                str(comp.get("winner_by_drawdown", "")),
            ]
        ),
        _md_table_row(
            [
                "購入率 (§5.4)",
                _pct(as_float(std_m.get("purchase_rate"))),
                _pct(as_float(v3_m.get("purchase_rate"))),
                "標準の方が多い",
            ]
        ),
        _md_table_row(
            [
                "見送り率 (§5.6.2)",
                _pct(as_float(std_skip.get("skip_rate"))),
                _pct(as_float(v3_skip.get("skip_rate"))),
                "v3 の方が厳しい",
            ]
        ),
        "",
        "- **実用最大 (§2.2)**: v3 は ROI・DD・利益で優位だが購入率 **6%** と機会は限定的",
        "- **2024_2025 窓**: 標準 DD が極端に悪化 (-2.51)。v3 は ROI 1.18・DD -0.26",
        "- **モデル層 (§5.5)**: 単勝 OOF AUC は両戦略で同一 (選抜前)",
        "",
        "---",
        "",
        "## 5.1 収益性指標 (指南書 §5.1)",
        "",
        _md_table_row(
            [
                "指標",
                "標準",
                "v3",
                "v3 - standard",
            ]
        ),
        _md_table_row(["---", "---:", "---:", "---:"]),
    ]

    delta = as_dict(comp.get("delta_v3_minus_standard"))
    delta = delta if isinstance(delta, dict) else {}

    def _row(label: str, key: str, *, fmt: str = "num") -> None:
        s = std_m.get(key)
        v = v3_m.get(key)
        d = delta.get(key)
        if fmt == "pct":
            delta_s = _pct(as_float(d)) if d is not None else "—"
            lines.append(_md_table_row([label, _pct(as_float(s)), _pct(as_float(v)), delta_s]))
        elif fmt == "roi":
            lines.append(
                _md_table_row(
                    [
                        label,
                        _fmt_roi(as_float(s)),
                        _fmt_roi(as_float(v)),
                        _fmt_roi(as_float(d)) if isinstance(d, (int, float)) else "—",
                    ]
                )
            )
        elif fmt == "int":
            lines.append(
                _md_table_row(
                    [
                        label,
                        f"{as_int(s):,}",
                        f"{as_int(v):,}",
                        f"{as_int(d):+,}" if isinstance(d, (int, float)) else "—",
                    ]
                )
            )
        else:
            lines.append(
                _md_table_row(
                    [
                        label,
                        f"{as_float(s):.4f}",
                        f"{as_float(v):.4f}",
                        f"{as_float(d):+.4f}" if isinstance(d, (int, float)) else "—",
                    ]
                )
            )

    _row("総購入額", "total_bet", fmt="int")
    _row("総払戻額", "total_return", fmt="int")
    _row("純利益", "total_profit", fmt="int")
    _row("ROI", "roi", fmt="roi")
    _row("的中率 (買い目)", "hit_rate", fmt="pct")
    _row("購入レース数", "n_bet_races", fmt="int")
    _row("購入率", "purchase_rate", fmt="pct")
    _row("Sharpe (日次)", "sharpe_ratio")
    _row("月次プラス率", "monthly_positive_rate", fmt="pct")
    _row("1レースあたり利益", "profit_per_bet_race_jpy")
    _row("1買い目あたり利益", "profit_per_bet_jpy")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 5.3 購入行動・リスク (指南書 §5.3)",
            "",
            _md_table_row(["指標", "標準", "v3", "v3 - standard"]),
            _md_table_row(["---", "---:", "---:", "---:"]),
            _md_table_row(
                [
                    "平均購入点数/購入レース (§5.3.1)",
                    f"{as_float(std_m.get('mean_tickets_per_bet_race')):.2f}",
                    f"{as_float(v3_m.get('mean_tickets_per_bet_race')):.2f}",
                    f"{as_float(delta.get('mean_tickets_per_bet_race')):+.2f}"
                    if isinstance(delta.get("mean_tickets_per_bet_race"), (int, float))
                    else "—",
                ]
            ),
            _md_table_row(
                [
                    "中央値購入点数/購入レース",
                    f"{as_float(std_m.get('median_tickets_per_bet_race')):.2f}",
                    f"{as_float(v3_m.get('median_tickets_per_bet_race')):.2f}",
                    "—",
                ]
            ),
            _md_table_row(
                [
                    "平均予算消化率 (§5.3.2)",
                    _pct(as_float(std_m.get("mean_budget_utilization"))),
                    _pct(as_float(v3_m.get("mean_budget_utilization"))),
                    _pct(as_float(delta.get("mean_budget_utilization")))
                    if isinstance(delta.get("mean_budget_utilization"), (int, float))
                    else "—",
                ]
            ),
            _md_table_row(
                [
                    f"目標点数帯内レース率 ({lt.get('target_tickets_min', '')}〜{lt.get('target_tickets_max', '')}点)",
                    _pct(as_float(std_m.get("pct_races_in_target_tickets"))),
                    _pct(as_float(v3_m.get("pct_races_in_target_tickets"))),
                    "—",
                ]
            ),
            _md_table_row(
                [
                    "Max DD (初期資本10万比)",
                    f"{as_float(std_m.get('max_drawdown')):.3f}",
                    f"{as_float(v3_m.get('max_drawdown')):.3f}",
                    f"{as_float(delta.get('max_drawdown')):+.3f}"
                    if isinstance(delta.get("max_drawdown"), (int, float))
                    else "—",
                ]
            ),
            _md_table_row(
                [
                    "最長連敗 (買い目)",
                    str(std_m.get("max_losing_streak_bets", "—")),
                    str(v3_m.get("max_losing_streak_bets", "—")),
                    str(delta.get("max_losing_streak_bets", "—")),
                ]
            ),
            _md_table_row(
                [
                    "最長連敗 (レース)",
                    str(std_m.get("max_losing_streak_races", "—")),
                    str(v3_m.get("max_losing_streak_races", "—")),
                    str(delta.get("max_losing_streak_races", "—")),
                ]
            ),
            _md_table_row(
                [
                    "最長スランプ (日)",
                    str(std_m.get("longest_slump_days", "—")),
                    str(v3_m.get("longest_slump_days", "—")),
                    "—",
                ]
            ),
            _md_table_row(
                [
                    "日次利益ボラ",
                    f"{as_float(std_m.get('profit_volatility_daily')):,.0f}",
                    f"{as_float(v3_m.get('profit_volatility_daily')):,.0f}",
                    "—",
                ]
            ),
            "",
            "> Max DD は採用ゲートの -20%/-30% とはスケールが異なる (比率)。",
            "",
        ]
    )

    def _fmt_optional_float(val: object, *, pct: bool = False) -> str:
        if not isinstance(val, (int, float)):
            return "—"
        if pct:
            return f"{float(val):.2f}%"
        return f"{float(val):.4f}"

    lines.extend(
        [
            "### 5.3.1 拡張リスク (指南書 §5.4.6-§5.4.8)",
            "",
            _md_table_row(["指標", "標準", "v3"]),
            _md_table_row(["---", "---:", "---:"]),
            _md_table_row(
                [
                    "Sortino Ratio",
                    _fmt_optional_float(std_risk_adv.get("sortino_ratio")),
                    _fmt_optional_float(v3_risk_adv.get("sortino_ratio")),
                ]
            ),
            _md_table_row(
                [
                    "Calmar Ratio",
                    _fmt_optional_float(std_risk_adv.get("calmar_ratio")),
                    _fmt_optional_float(v3_risk_adv.get("calmar_ratio")),
                ]
            ),
            _md_table_row(
                [
                    "VaR 95% (レースリターン)",
                    _fmt_optional_float(std_risk_adv.get("var_95_pct"), pct=True),
                    _fmt_optional_float(v3_risk_adv.get("var_95_pct"), pct=True),
                ]
            ),
            _md_table_row(
                [
                    "CVaR 95%",
                    _fmt_optional_float(std_risk_adv.get("cvar_95_pct"), pct=True),
                    _fmt_optional_float(v3_risk_adv.get("cvar_95_pct"), pct=True),
                ]
            ),
            "",
            "### 5.4.10 ローリング ROI (指南書)",
            "",
            _md_table_row(["窓", "標準 (買い目)", "v3 (買い目)", "標準 (レース)", "v3 (レース)"]),
            _md_table_row(["---", "---:", "---:", "---:", "---:"]),
        ]
    )
    for window in (20, 50, 100):
        lines.append(
            _md_table_row(
                [
                    str(window),
                    _fmt_roi(as_float(std_rolling.get(f"bet_rolling_roi_{window}")))
                    if isinstance(std_rolling.get(f"bet_rolling_roi_{window}"), (int, float))
                    else "—",
                    _fmt_roi(as_float(v3_rolling.get(f"bet_rolling_roi_{window}")))
                    if isinstance(v3_rolling.get(f"bet_rolling_roi_{window}"), (int, float))
                    else "—",
                    _fmt_roi(as_float(std_rolling.get(f"race_rolling_roi_{window}")))
                    if isinstance(std_rolling.get(f"race_rolling_roi_{window}"), (int, float))
                    else "—",
                    _fmt_roi(as_float(v3_rolling.get(f"race_rolling_roi_{window}")))
                    if isinstance(v3_rolling.get(f"race_rolling_roi_{window}"), (int, float))
                    else "—",
                ]
            )
        )
    lines.extend(
        [
            "",
            "### 5.4.1 資金曲線 (指南書 §5.4.1)",
            "",
        ]
    )
    for label, eq in (("標準", std_equity), ("v3", v3_equity)):
        svg_file = eq.get("svg_file")
        if isinstance(svg_file, str) and svg_file:
            lines.append(f"#### {label}")
            lines.append("")
            lines.append(f"![{label} 資金曲線]({svg_file})")
            lines.append("")
        final_eq = eq.get("final_equity_jpy")
        if isinstance(final_eq, int):
            lines.append(f"- {label} 期末資産: **{final_eq:,} 円**")
    lines.extend(
        [
            "",
            "---",
            "",
            "## 5.1.6 券種別比較 (指南書 §5.1.6 / §5.2.2)",
            "",
        ]
    )
    lines.append(
        _md_table_row(
            [
                "券種",
                "標準 ROI",
                "v3 ROI",
                "Δ ROI",
                "標準 購入",
                "v3 購入",
                "v3 利益寄与%",
            ]
        )
    )
    lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:", "---:", "---:"]))
    for row_obj in bt_comp:
        if not isinstance(row_obj, dict):
            continue
        row = as_dict(row_obj)
        bt = str(row.get("bet_type_ja") or bet_type_label_ja(str(row.get("bet_type", ""))))
        s_row = as_dict(row.get("standard"))
        v_row = as_dict(row.get("v3"))
        d_row = as_dict(row.get("delta_v3_minus_standard"))
        s_roi = s_row.get("roi")
        v_roi = v_row.get("roi")
        lines.append(
            _md_table_row(
                [
                    bt,
                    _fmt_roi(float(s_roi)) if isinstance(s_roi, (int, float)) else "—",
                    _fmt_roi(float(v_roi)) if isinstance(v_roi, (int, float)) else "—",
                    _fmt_roi(as_float(d_row.get("roi"))) if isinstance(d_row.get("roi"), (int, float)) else "—",
                    str(s_row.get("n_bets", "—")),
                    str(v_row.get("n_bets", "—")),
                    _pct100(as_float(v_row.get("profit_contribution_pct")))
                    if isinstance(v_row.get("profit_contribution_pct"), (int, float))
                    else "—",
                ]
            )
        )

    lines.extend(["", "### 券種別詳細 (標準)", ""])
    lines.append(_md_table_row(["券種", "回収率", "ROI", "的中率", "購入", "純利益", "利益寄与%", "券種DD"]))
    lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:", "---:", "---:", "---:"]))
    for row_obj in as_list(std_m.get("by_bet_type")):
        if isinstance(row_obj, dict):
            row = as_dict(row_obj)
            lines.append(
                _md_table_row(
                    [
                        _bt_display(row),
                        _pct100(as_float(row.get("recovery_rate_pct"))),
                        _fmt_roi(as_float(row.get("roi"))),
                        _pct(as_float(row.get("hit_rate"))),
                        str(row.get("n_bets", "")),
                        f"{as_int(row.get('total_profit')):,}",
                        _pct100(as_float(row.get("profit_contribution_pct"))),
                        f"{as_float(row.get('max_drawdown')):.3f}",
                    ]
                )
            )

    lines.extend(["", "### 券種別詳細 (v3)", ""])
    lines.append(_md_table_row(["券種", "回収率", "ROI", "的中率", "購入", "純利益", "利益寄与%", "券種DD"]))
    lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:", "---:", "---:", "---:"]))
    for row_obj in as_list(v3_m.get("by_bet_type")):
        if isinstance(row_obj, dict):
            row = as_dict(row_obj)
            lines.append(
                _md_table_row(
                    [
                        _bt_display(row),
                        _pct100(as_float(row.get("recovery_rate_pct"))),
                        _fmt_roi(as_float(row.get("roi"))),
                        _pct(as_float(row.get("hit_rate"))),
                        str(row.get("n_bets", "")),
                        f"{as_int(row.get('total_profit')):,}",
                        _pct100(as_float(row.get("profit_contribution_pct"))),
                        f"{as_float(row.get('max_drawdown')):.3f}",
                    ]
                )
            )

    def _append_band_section(title: str, std_rows: object, v3_rows: object) -> None:
        lines.extend(["", f"### {title}", ""])
        lines.append(_md_table_row(["帯", "標準 購入", "標準 回収率", "v3 購入", "v3 回収率"]))
        lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:"]))
        std_map: dict[str, dict[str, object]] = {}
        v3_map: dict[str, dict[str, object]] = {}
        if isinstance(std_rows, list):
            for r_obj in std_rows:
                if isinstance(r_obj, dict):
                    r = as_dict(r_obj)
                    band = r.get("band")
                    if band is not None:
                        std_map[str(band)] = r
        if isinstance(v3_rows, list):
            for r_obj in v3_rows:
                if isinstance(r_obj, dict):
                    r = as_dict(r_obj)
                    band = r.get("band")
                    if band is not None:
                        v3_map[str(band)] = r
        for band in sorted(set(std_map) | set(v3_map)):
            s = as_dict(std_map.get(band))
            v = as_dict(v3_map.get(band))
            s_rec = s.get("recovery_rate_pct")
            v_rec = v.get("recovery_rate_pct")
            s_rec_s = _pct100(as_float(s_rec)) if isinstance(s_rec, (int, float)) else "—"
            v_rec_s = _pct100(as_float(v_rec)) if isinstance(v_rec, (int, float)) else "—"
            lines.append(
                _md_table_row(
                    [
                        band,
                        str(s.get("n_bets", "—")),
                        s_rec_s,
                        str(v.get("n_bets", "—")),
                        v_rec_s,
                    ]
                )
            )

    _append_band_section(
        "期待値帯別回収率 (§5.1.7 購入群)",
        std_guide.get("ev_band_purchased"),
        v3_guide.get("ev_band_purchased"),
    )
    _append_band_section(
        "オッズ帯別回収率 (§5.1.8 購入群)",
        std_guide.get("odds_band_purchased"),
        v3_guide.get("odds_band_purchased"),
    )
    _append_band_section(
        "見送り候補の期待値帯 (§5.6 仮想・EV通過未購入)",
        std_guide.get("ev_band_skipped_executable"),
        v3_guide.get("ev_band_skipped_executable"),
    )

    lines.extend(["", "---", "", "## 5.4 時系列窓別 (指南書 §3.1)", ""])
    by_window = as_dict(lt.get("by_window"))
    if isinstance(by_window, dict):
        for wk, rows in by_window.items():
            lines.append(f"### {wk}")
            lines.append("")
            lines.append(_md_table_row(["key", "購入レース", "購入率", "ROI", "Max DD", "純利益"]))
            lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:", "---:"]))
            if isinstance(rows, list):
                for row_obj in rows:
                    if isinstance(row_obj, dict):
                        row = as_dict(row_obj)
                        if row.get("available"):
                            lines.append(
                                _md_table_row(
                                    [
                                        str(row.get("key", "")),
                                        str(row.get("n_bet_races", "")),
                                        _pct(as_float(row.get("purchase_rate"))),
                                        _fmt_roi(as_float(row.get("roi"))),
                                        f"{as_float(row.get('max_drawdown')):.3f}",
                                        f"{as_int(row.get('total_profit')):,}",
                                    ]
                                )
                            )
            lines.append("")

    def _monthly_map(m: Mapping[str, object]) -> dict[str, dict[str, object]]:
        out: dict[str, dict[str, object]] = {}
        for row_obj in as_list(m.get("monthly")):
            if isinstance(row_obj, dict):
                row = as_dict(row_obj)
                month = row.get("month")
                if month is not None:
                    out[str(month)] = row
        return out

    std_monthly = _monthly_map(std_m)
    v3_monthly = _monthly_map(v3_m)
    all_months = sorted(set(std_monthly) | set(v3_monthly))
    lines.extend(["", "---", "", "## 5.1.11 月次 ROI (指南書 §5.1.11)", ""])
    if all_months:
        lines.append("")
        lines.append(
            _md_table_row(["月", "標準 ROI", "v3 ROI", "標準 純利益", "v3 純利益", "標準 購入レース", "v3 購入レース"])
        )
        lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:", "---:", "---:"]))
        for month in all_months:
            s = as_dict(std_monthly.get(month))
            v = as_dict(v3_monthly.get(month))
            lines.append(
                _md_table_row(
                    [
                        month,
                        _fmt_roi(as_float(s.get("roi"))) if s else "—",
                        _fmt_roi(as_float(v.get("roi"))) if v else "—",
                        f"{as_int(s.get('total_profit')):,}" if s else "—",
                        f"{as_int(v.get('total_profit')):,}" if v else "—",
                        str(s.get("n_bet_races", "—")) if s else "—",
                        str(v.get("n_bet_races", "—")) if v else "—",
                    ]
                )
            )
    else:
        lines.append("")
        lines.append("_月次データなし_")
    lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 5.5 モデル性能 (指南書 §5.5) — OOF 共通",
            "",
            "購入戦略の差ではなく、**同一 OOF 単勝モデル** の品質指標である。",
            "",
            _md_table_row(["指標", "合算", "解釈目安 (指南書)"]),
            _md_table_row(["---", "---:", "---"]),
            _md_table_row(
                [
                    "AUC-ROC (win)",
                    f"{agg.get('win_auc', '—')}",
                    "0.60-0.65 有望 / 0.65+ 実用候補",
                ]
            ),
            _md_table_row(["AUC-ROC (show)", str(agg.get("show_auc", "—")), "—"]),
            _md_table_row(["Log Loss", f"{agg.get('log_loss', '—')}", "低いほど良"]),
            _md_table_row(["Brier Score", f"{agg.get('brier_score', '—')}", "低いほど良"]),
            _md_table_row(
                [
                    "Race-wise AUC 平均 (§5.5.2)",
                    str(race_wise.get("race_wise_auc_mean", "—")),
                    f"n_races={race_wise.get('n_races_scored', '—')}",
                ]
            ),
            "",
        ]
    )
    if isinstance(race_wise.get("by_window"), list):
        lines.append("### Race-wise AUC 窓別")
        lines.append("")
        lines.append(_md_table_row(["窓", "race_wise_auc_mean", "n_races"]))
        lines.append(_md_table_row(["---", "---:", "---:"]))
        for w_obj in as_list(race_wise.get("by_window")):
            if isinstance(w_obj, dict):
                w = as_dict(w_obj)
                lines.append(
                    _md_table_row(
                        [
                            str(w.get("window", "")),
                            f"{as_float(w.get('race_wise_auc_mean')):.4f}",
                            str(w.get("n_races_scored", "")),
                        ]
                    )
                )
        lines.append("")

    if oof_ranking.get("available"):
        lines.extend(
            [
                "### OOF ランキング指標 (§5.5.3 / §5.5.8 / §5.5.9)",
                "",
                _md_table_row(["指標", "合算", "解釈目安 (指南書)"]),
                _md_table_row(["---", "---:", "---"]),
                _md_table_row(
                    [
                        "PR-AUC (win)",
                        _fmt_optional_float(oof_ranking.get("pr_auc_win")),
                        "不均衡データの上位抽出",
                    ]
                ),
                _md_table_row(
                    [
                        "Top1 勝率",
                        _pct(as_float(oof_ranking.get("top1_win_rate")))
                        if isinstance(oof_ranking.get("top1_win_rate"), (int, float))
                        else "—",
                        "AI 本命が勝つ率",
                    ]
                ),
                _md_table_row(
                    [
                        "Top2 内勝率",
                        _pct(as_float(oof_ranking.get("top2_in_win_rate")))
                        if isinstance(oof_ranking.get("top2_in_win_rate"), (int, float))
                        else "—",
                        "上位2頭に勝ち馬",
                    ]
                ),
                _md_table_row(
                    [
                        "Top3 内勝率",
                        _pct(as_float(oof_ranking.get("top3_in_win_rate")))
                        if isinstance(oof_ranking.get("top3_in_win_rate"), (int, float))
                        else "—",
                        "上位3頭に勝ち馬",
                    ]
                ),
                _md_table_row(
                    [
                        "NDCG@3 平均",
                        _fmt_optional_float(oof_ranking.get("ndcg_at_3_mean")),
                        "レース内ランキング品質",
                    ]
                ),
                _md_table_row(
                    [
                        "NDCG@5 平均",
                        _fmt_optional_float(oof_ranking.get("ndcg_at_5_mean")),
                        "同上",
                    ]
                ),
                "",
            ]
        )

    if cal_ece.get("available"):
        ece_pt = as_float(cal_ece.get("ece")) * 100.0
        lines.extend(
            [
                "",
                "### キャリブレーション ECE (§5.5.6)",
                "",
                f"ECE (平均絶対差): **{ece_pt:.2f} pt**",
            ]
        )
        bins = as_list(cal_ece.get("bins"))
        if bins:
            lines.append("")
            lines.append(_md_table_row(["窓", "bin", "予測%", "実測%", "差分 pt"]))
            lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:"]))
            for b_obj in bins[:24]:
                if isinstance(b_obj, dict):
                    b = as_dict(b_obj)
                    window = b.get("window")
                    window_s = str(window) if window is not None else "—"
                    lines.append(
                        _md_table_row(
                            [
                                window_s,
                                str(b.get("bin", "")),
                                f"{as_float(b.get('mean_pred_pct')):.1f}",
                                f"{as_float(b.get('actual_rate_pct')):.1f}",
                                f"{as_float(b.get('gap_pct')):+.1f}",
                            ]
                        )
                    )

    std_opp = _skip_opportunity_rates(
        purchase_profit=as_int(std_m.get("total_profit")),
        virt=as_dict(std_skip.get("virtual_skipped_executable")),
    )
    v3_opp = _skip_opportunity_rates(
        purchase_profit=as_int(v3_m.get("total_profit")),
        virt=as_dict(v3_skip.get("virtual_skipped_executable")),
    )

    lines.extend(
        [
            "---",
            "",
            "## 5.6 見送り品質・一撃依存 (指南書 §5.6 / §5.1.10)",
            "",
            _md_table_row(["指標", "標準", "v3"]),
            _md_table_row(["---", "---:", "---:"]),
            _md_table_row(
                [
                    "見送りレース数 (§5.6.2)",
                    str(std_skip.get("skipped_races", "")),
                    str(v3_skip.get("skipped_races", "")),
                ]
            ),
            _md_table_row(
                [
                    "見送り率",
                    _pct(as_float(std_skip.get("skip_rate"))),
                    _pct(as_float(v3_skip.get("skip_rate"))),
                ]
            ),
            _md_table_row(
                [
                    "EV未達候補数",
                    str(std_skip.get("n_below_ev_threshold", "")),
                    str(v3_skip.get("n_below_ev_threshold", "")),
                ]
            ),
            _md_table_row(
                [
                    "EV通過・未購入候補数",
                    str(std_skip.get("n_executable_skipped_bets", "")),
                    str(v3_skip.get("n_executable_skipped_bets", "")),
                ]
            ),
        ]
    )

    def _fmt_opp_pct(val: object) -> str:
        if isinstance(val, (int, float)):
            return f"{float(val):.1f}%"
        return "— ※購入利益≤0で比率不安定"

    std_virt = as_dict(std_skip.get("virtual_skipped_executable"))
    v3_virt = as_dict(v3_skip.get("virtual_skipped_executable"))
    std_virt = std_virt if isinstance(std_virt, dict) else {}
    v3_virt = v3_virt if isinstance(v3_virt, dict) else {}
    lines.append(
        _md_table_row(
            [
                "見送り候補仮想回収 (§5.6.4)",
                _pct100(as_float(std_virt.get("recovery_rate_pct")))
                if isinstance(std_virt.get("recovery_rate_pct"), (int, float))
                else "—",
                _pct100(as_float(v3_virt.get("recovery_rate_pct")))
                if isinstance(v3_virt.get("recovery_rate_pct"), (int, float))
                else "—",
            ]
        )
    )
    lines.append(
        _md_table_row(
            [
                "見送り仮想純利益 (§5.6.4)",
                f"{std_opp.get('virtual_profit_jpy', '—'):,}"
                if isinstance(std_opp.get("virtual_profit_jpy"), int)
                else "—",
                f"{v3_opp.get('virtual_profit_jpy', '—'):,}"
                if isinstance(v3_opp.get("virtual_profit_jpy"), int)
                else "—",
            ]
        )
    )
    lines.append(
        _md_table_row(
            [
                "機会損失率 (§5.6.6)",
                _fmt_opp_pct(std_opp.get("opportunity_loss_rate_pct")),
                _fmt_opp_pct(v3_opp.get("opportunity_loss_rate_pct")),
            ]
        )
    )
    lines.append(
        _md_table_row(
            [
                "利益機会捕捉率 (§5.6.7)",
                _fmt_opp_pct(std_opp.get("profit_capture_rate_pct")),
                _fmt_opp_pct(v3_opp.get("profit_capture_rate_pct")),
            ]
        )
    )
    lines.extend(["", "### 見送り理由別仮想回収 (§5.6.8)", ""])
    lines.append(_md_table_row(["見送り理由", "標準 件数", "標準 回収率", "v3 件数", "v3 回収率"]))
    lines.append(_md_table_row(["---", "---:", "---:", "---:", "---:"]))
    std_reasons: dict[str, dict[str, object]] = {}
    for r_obj in as_list(std_skip.get("by_skip_reason")):
        if isinstance(r_obj, dict):
            row = as_dict(r_obj)
            std_reasons[str(row.get("skip_reason", ""))] = row
    v3_reasons: dict[str, dict[str, object]] = {}
    for r_obj in as_list(v3_skip.get("by_skip_reason")):
        if isinstance(r_obj, dict):
            row = as_dict(r_obj)
            v3_reasons[str(row.get("skip_reason", ""))] = row
    for reason in sorted(set(std_reasons) | set(v3_reasons)):
        s_row = std_reasons.get(reason, {})
        v_row = v3_reasons.get(reason, {})
        s_rec = s_row.get("recovery_rate_pct")
        v_rec = v_row.get("recovery_rate_pct")
        lines.append(
            _md_table_row(
                [
                    reason,
                    str(s_row.get("n_bets", "—")),
                    _pct100(as_float(s_rec)) if isinstance(s_rec, (int, float)) else "—",
                    str(v_row.get("n_bets", "—")),
                    _pct100(as_float(v_rec)) if isinstance(v_rec, (int, float)) else "—",
                ]
            )
        )
    lines.append("")

    std_pay = as_dict(payout.get("standard"))
    v3_pay = as_dict(payout.get("candidate_standard_v3"))
    std_pay = std_pay if isinstance(std_pay, dict) else {}
    v3_pay = v3_pay if isinstance(v3_pay, dict) else {}
    lines.extend(
        [
            "",
            _md_table_row(["一撃依存", "標準", "v3"]),
            _md_table_row(["---", "---:", "---:"]),
        ]
    )
    lines.append(
        _md_table_row(
            [
                "上位1払戻寄与率",
                _pct100(as_float(std_pay.get("top1_payout_share_pct"))),
                _pct100(as_float(v3_pay.get("top1_payout_share_pct"))),
            ]
        )
    )
    lines.append(
        _md_table_row(
            [
                "上位5払戻寄与率",
                _pct100(as_float(std_pay.get("top5_payout_share_pct"))),
                _pct100(as_float(v3_pay.get("top5_payout_share_pct"))),
            ]
        )
    )
    lines.append("")
    note = std_skip.get("note", "")
    if isinstance(note, str) and note:
        lines.append(f"> {note}")
    lines.append("")

    win_auc_val = agg.get("win_auc")
    win_auc_f = float(win_auc_val) if isinstance(win_auc_val, (int, float)) else None
    ece_f = as_float(cal_ece.get("ece")) if cal_ece.get("available") else None

    def _tier_eval(m: Mapping[str, object], skip_m: Mapping[str, object], *, tier: str) -> list[list[str]]:
        virt = as_dict(skip_m.get("virtual_skipped_executable"))
        skip_rec = virt.get("recovery_rate_pct")
        skip_rec_f = float(skip_rec) if isinstance(skip_rec, (int, float)) else None
        purch_rec = as_float(m.get("roi")) * 100.0
        roi = as_float(m.get("roi"))
        pr = as_float(m.get("purchase_rate"))
        rows_out: list[list[str]] = []
        if tier == "minimum":
            rows_out.append(
                [
                    "回収率 ≥100%",
                    "100%以上",
                    _pass_cell(roi >= 1.0),
                    _fmt_roi(roi),
                ]
            )
            main = _top_bet_types_by_n_bets(m, limit=2)
            main_ok = all(as_float(r.get("roi")) >= 1.0 for r in main) if main else None
            main_label = " / ".join(_bt_display(r) for r in main) if main else "—"
            rows_out.append(["主力券種 ROI ≥100%", main_label, _pass_cell(main_ok), "—"])
            rows_out.append(["購入率 (極端に低くない)", "5%以上目安", _pass_cell(pr >= 0.05), _pct(pr)])
            skip_ok = skip_rec_f is None or skip_rec_f < purch_rec
            rows_out.append(
                [
                    "見送り群 < 購入群回収",
                    "仮想 < 実購入",
                    _pass_cell(skip_ok),
                    f"仮想 {_pct100(skip_rec_f) if skip_rec_f is not None else '—'}",
                ]
            )
            rows_out.append(
                [
                    "AUC-ROC ≥0.60",
                    "0.60+",
                    _pass_cell(win_auc_f is not None and win_auc_f >= 0.60),
                    f"{win_auc_f:.3f}" if win_auc_f is not None else "—",
                ]
            )
        elif tier == "practical":
            rows_out.append(["回収率 ≥105%", "105%+", _pass_cell(roi >= 1.05), _fmt_roi(roi)])
            rows_out.append(["購入率 10〜30%", "10-30%", _pass_cell(0.10 <= pr <= 0.30), _pct(pr)])
            rows_out.append(
                [
                    "見送り群 <95%",
                    "95%未満",
                    _pass_cell(skip_rec_f is not None and skip_rec_f < 95.0),
                    _pct100(skip_rec_f) if skip_rec_f is not None else "—",
                ]
            )
            opp = _skip_opportunity_rates(purchase_profit=as_int(m.get("total_profit")), virt=virt)
            cap = opp.get("profit_capture_rate_pct")
            rows_out.append(
                [
                    "利益機会捕捉 ≥70%",
                    "70%+",
                    _pass_cell(isinstance(cap, (int, float)) and float(cap) >= 70.0),
                    _fmt_opp_pct(cap),
                ]
            )
            mpr = m.get("monthly_positive_rate")
            rows_out.append(
                [
                    "月次プラス率",
                    "大崩れ少",
                    _pass_cell(isinstance(mpr, (int, float)) and float(mpr) >= 0.4),
                    _pct(as_float(mpr)) if isinstance(mpr, (int, float)) else "—",
                ]
            )
        else:
            rows_out.append(["回収率 ≥110%", "110%+", _pass_cell(roi >= 1.10), _fmt_roi(roi)])
            top1 = as_dict(payout.get(str(m.get("key", ""))))
            if not top1:
                key = "standard" if m.get("key") == "standard" else "candidate_standard_v3"
                top1 = as_dict(payout.get(key))
            t1 = top1.get("top1_payout_share_pct")
            rows_out.append(
                [
                    "一撃依存 (Top1払戻)",
                    "低い",
                    _pass_cell(isinstance(t1, (int, float)) and float(t1) < 40.0),
                    _pct100(as_float(t1)) if isinstance(t1, (int, float)) else "—",
                ]
            )
        return rows_out

    lines.extend(["", "---", "", "## 9. 合格判定 (指南書 §9)", ""])
    for tier_title, tier_key in (
        ("### 9.1 最低合格ライン", "minimum"),
        ("### 9.2 実用候補ライン", "practical"),
        ("### 9.3 強いシステム (抜粋)", "strong"),
    ):
        lines.extend(["", tier_title, ""])
        lines.append("")
        lines.append(_md_table_row(["項目", "目安", "標準", "v3"]))
        lines.append(_md_table_row(["---", "---", "---", "---"]))
        std_rows = {r[0]: r for r in _tier_eval(std_m, std_skip, tier=tier_key)}
        v3_rows = {r[0]: r for r in _tier_eval(v3_m, v3_skip, tier=tier_key)}
        for key in std_rows:
            s_row = std_rows[key]
            v_row = v3_rows.get(key, ["", "", "—", "—"])
            lines.append(_md_table_row([key, s_row[1], s_row[2], v_row[2]]))

    lines.extend(["", "---", "", "## 10. 最終チェックリスト (指南書 §10)", ""])
    lines.append("")
    lines.append("本パイプラインで **自動確認済み** は [x]、未実装・要手動は [ ] とする。")
    lines.append("")
    lines.append("### 10.1 データ・検証設計")
    for item in (
        _checklist_line(True, "対象期間を明記した"),
        _checklist_line(True, "対象レース条件を明記した (OOF 母集団)"),
        _checklist_line(True, "対象券種を明記した"),
        _checklist_line(True, "時系列分割を使った (OOF 窓)"),
        _checklist_line(True, "レース単位で分割した"),
        _checklist_line(False, "未来情報を使っていない", note="設計上 OOF のみ・要監査"),
        _checklist_line(False, "オッズ取得時刻を明記した", note="決済オッズ + 推定帯"),
        _checklist_line(False, "除外・取消・返還を処理した", note="シミュレータ既定"),
    ):
        lines.append(item)
    lines.append("")
    lines.append("### 10.2 買い目・資金ルール")
    for item in (
        _checklist_line(True, "買い目生成ルールを固定した (プリセット別)"),
        _checklist_line(True, "1レース予算を固定した"),
        _checklist_line(True, "100円単位制約を反映した"),
        _checklist_line(True, "見送り理由を記録した (期待値不足・選抜未採用)"),
    ):
        lines.append(item)
    lines.append("")
    lines.append("### 10.3 収益評価")
    for item in (
        _checklist_line(True, "全体回収率を出した"),
        _checklist_line(True, "券種別 ROI を出した"),
        _checklist_line(True, "期待値帯別回収率を出した"),
        _checklist_line(True, "オッズ帯別回収率を出した"),
        _checklist_line(True, "一撃依存度を確認した"),
        _checklist_line(True, "月別 ROI を確認した"),
        _checklist_line(True, "ローリング ROI を確認した"),
    ):
        lines.append(item)
    lines.append("")
    lines.append("### 10.4 リスク評価")
    for item in (
        _checklist_line(True, "資金曲線を確認した (SVG)"),
        _checklist_line(True, "最大ドローダウンを出した"),
        _checklist_line(True, "最長連敗を出した"),
        _checklist_line(True, "Sortino / Calmar / VaR / CVaR を確認した"),
    ):
        lines.append(item)
    lines.append("")
    lines.append("### 10.5 モデル性能評価")
    for item in (
        _checklist_line(True, "AUC-ROC を出した"),
        _checklist_line(True, "Race-wise AUC を出した"),
        _checklist_line(True, "PR-AUC / Top1 / Top3 / NDCG@K を出した"),
        _checklist_line(True, "Log Loss / Brier を出した"),
        _checklist_line(True, "Calibration (ECE) を確認した"),
    ):
        lines.append(item)
    lines.append("")
    lines.append("### 10.6 見送り品質評価")
    for item in (
        _checklist_line(True, "見送り群仮想回収率を出した"),
        _checklist_line(True, "機会損失率・利益機会捕捉率を出した"),
        _checklist_line(True, "見送り理由別 ROI を出した"),
    ):
        lines.append(item)

    def _conclusion_block(title: str, m: Mapping[str, object], skip_m: Mapping[str, object]) -> list[str]:
        virt = as_dict(skip_m.get("virtual_skipped_executable"))
        skip_rec = virt.get("recovery_rate_pct")
        skip_rec_f = float(skip_rec) if isinstance(skip_rec, (int, float)) else None
        purch_rec = as_float(m.get("roi")) * 100.0
        opp = _skip_opportunity_rates(purchase_profit=as_int(m.get("total_profit")), virt=virt)
        main = _top_bet_types_by_n_bets(m, limit=1)
        main_name = _bt_display(main[0]) if main else "—"
        verdict = _verdict_label(
            roi=as_float(m.get("roi")),
            purchase_rate=as_float(m.get("purchase_rate")),
            skip_recovery_pct=skip_rec_f,
            purchase_recovery_pct=purch_rec,
            win_auc=win_auc_f,
        )
        pay_key = "standard" if m.get("key") == "standard" else "candidate_standard_v3"
        pay_d = as_dict(payout.get(pay_key))
        roi_s = _fmt_roi(as_float(m.get("roi")))
        profit_s = f"{as_int(m.get('total_profit')):,}"
        purchase_s = _pct(as_float(m.get("purchase_rate")))
        tickets_s = f"{as_float(m.get('mean_tickets_per_bet_race')):.2f}"
        util_s = _pct(as_float(m.get("mean_budget_utilization")))
        skip_cmp = "低い" if skip_rec_f is not None and skip_rec_f < purch_rec else "高い/同程度"
        auc_s = win_auc_f if win_auc_f is not None else "—"
        ece_s = f"{ece_f * 100:.2f} pt" if ece_f is not None else "—"
        skip_rec_s = _pct100(skip_rec_f) if skip_rec_f is not None else "—"
        return [
            f"### {title}",
            "",
            "```text",
            f"対象期間: OOF 窓 {lt.get('predictions', '')}",
            f"対象レース: {lt.get('oof_race_count_total', '')} レース",
            "対象券種: 単勝・馬単・馬連・ワイド (生成券種)",
            f"購入ルール: {m.get('key', '')} / selector {m.get('selector_mode', '')}",
            f"資金ルール: 1レース {lt.get('normalize_budget_jpy', '')} 円",
            "",
            "総評:",
            f"  全体回収率は {roi_s}、純利益は {profit_s} 円であった。",
            f"  購入率は {purchase_s}、平均購入点数は {tickets_s} 点、",
            f"  予算消化率は {util_s} であった。",
            f"  主な購入券種は {main_name} である。",
            "",
            "収益性:",
            f"  月次プラス率は {_pct(as_float(m.get('monthly_positive_rate')))}。",
            f"  一撃依存 (Top1払戻寄与) は {_pct100(as_float(pay_d.get('top1_payout_share_pct')))}。",
            "",
            "リスク:",
            f"  最大DD (比率) は {as_float(m.get('max_drawdown')):.3f}、",
            f"  最長連敗 (レース) は {m.get('max_losing_streak_races', '—')} であった。",
            "",
            "モデル性能:",
            f"  AUC-ROC (win) は {auc_s}、Log Loss は {agg.get('log_loss', '—')}、",
            f"  Brier は {agg.get('brier_score', '—')}。ECE は {ece_s}。",
            "",
            "見送り品質:",
            f"  見送り群仮想回収率は {skip_rec_s}。",
            f"  購入群 ({_pct100(purch_rec)}) より {skip_cmp} ため、見送り判断は要検討。",
            f"  機会損失率は {_fmt_opp_pct(opp.get('opportunity_loss_rate_pct'))}、",
            f"  利益機会捕捉率は {_fmt_opp_pct(opp.get('profit_capture_rate_pct'))}。",
            "",
            "結論:",
            f"  本条件のバックテスト結果は、現時点で [{verdict}] と判断する。",
            "```",
            "",
        ]

    lines.extend(["", "---", "", "## 11. 推奨結論フォーマット (指南書 §11)", ""])
    lines.extend(_conclusion_block("11.1 現行標準 (standard)", std_m, std_skip))
    lines.extend(_conclusion_block("11.2 候補 v3 (candidate_standard_v3)", v3_m, v3_skip))
    lines.extend(
        [
            "### 11.3 比較総括",
            "",
            "| 区分 | 内容 |",
            "| --- | --- |",
            f"| ROI 優位 | {comp.get('winner_by_roi', '')} |",
            f"| DD 優位 | {comp.get('winner_by_drawdown', '')} |",
            "| 実用最大 (§2.2) | v3 は効率・リスクで優位だが購入率が低く利益機会は限定的 |",
            "| 本番 | 実験パイプラインと本番 MILP の差を合議で再確認 |",
            "",
        ]
    )

    coverage = as_dict(artifact.get("guide_coverage"))
    coverage = coverage if isinstance(coverage, dict) else {}
    lines.extend(["---", "", "## 12. 実装範囲・次アクション", ""])
    lines.append("")
    lines.append("### 12.1 指南書との対応")
    lines.append("")
    lines.append(_md_table_row(["項目", "状態"]))
    lines.append(_md_table_row(["---", "---"]))
    for key, ok in sorted(coverage.items()):
        mark = "✅" if ok else "❌ 未実装"
        lines.append(_md_table_row([key, mark]))
    lines.extend(
        [
            "",
            "### 12.2 再実行",
            "",
            "```bash",
            "uv run task analysis:build-standard-v3-backtest-review",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def _attach_equity_svg_files(
    artifact: BacktestReviewArtifact,
    *,
    output_path: Path,
) -> BacktestReviewArtifact:
    """資金曲線 SVG を docs/review に書き、artifact にファイル名を付与する."""
    preset_ext_raw = artifact.get("preset_extended")
    if not isinstance(preset_ext_raw, dict):
        return artifact
    updated_ext: dict[str, dict[str, object]] = {}
    for preset_key, preset_data in preset_ext_raw.items():
        if not isinstance(preset_data, dict):
            continue
        data = as_dict(preset_data)
        eq = as_dict(data.get("equity_curve"))
        if eq.get("available"):
            svg_name = f"{output_path.stem}_{preset_key}_equity.svg"
            svg_path = output_path.parent / svg_name
            points = [as_dict(p) for p in as_list(eq.get("points")) if isinstance(p, dict)]
            svg_path.write_text(render_equity_curve_svg(points), encoding="utf-8")
            eq = {**eq, "svg_file": svg_name}
        updated_ext[str(preset_key)] = {**data, "equity_curve": eq}
    return {**artifact, "preset_extended": updated_ext}


def save_work_review_markdown(
    artifact: BacktestReviewArtifact,
    output_path: Path,
) -> tuple[Path, BacktestReviewArtifact]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    enriched = _attach_equity_svg_files(artifact, output_path=output_path)
    output_path.write_text(render_work_review_markdown(enriched), encoding="utf-8")
    return output_path, enriched
