"""runtime 補正プロファイルの週次 replay 比較を行う."""

from __future__ import annotations

import argparse
import json
import math
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import cast

import pandas as pd
import structlog

logger = structlog.get_logger()


@dataclass(frozen=True)
class RuntimeProfileConfig:
    name: str
    path: Path
    t30_max_minutes: int
    t60_max_minutes: int
    values: dict[str, float]


@dataclass(frozen=True)
class ReplayMetrics:
    n_bets: int
    n_hits: int
    hit_rate: float
    total_bet: int
    total_return: int
    total_profit: int
    roi_runtime: float
    mean_runtime_odds_factor: float
    mean_runtime_slippage_scale: float
    late_ratio: float


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="runtime 補正プロファイルの週次 replay 比較を実行する")
    parser.add_argument("--week-labels", required=True, help="比較対象週 (例: 2026w11,2026w12,2026w13)")
    parser.add_argument(
        "--runtime-profile-path",
        action="append",
        default=[],
        help="runtime 補正プロファイル TOML パス。複数指定可",
    )
    parser.add_argument(
        "--weekly-dir",
        default="artifacts/monitoring/mvp_weekly",
        help="週次 JSON と predictions_week.csv のルートディレクトリ",
    )
    parser.add_argument(
        "--output-path",
        default="artifacts/monitoring/mvp_weekly/runtime_profile_replay_summary.json",
        help="集約 JSON 出力先",
    )
    parser.add_argument("--fixed-bet-amount", type=int, default=100, help="replay 時の固定ベット額")
    return parser.parse_args()


def _resolve_odds_band(odds: float) -> str:
    if odds < 3.5:
        return "lt3_5"
    if odds < 10.0:
        return "3_5_10"
    if odds < 30.0:
        return "10_30"
    return "30_plus"


def _bucket_for_minutes(applied_minutes_before: int | None, profile: RuntimeProfileConfig) -> str:
    if applied_minutes_before is None:
        return "default"
    if applied_minutes_before <= profile.t30_max_minutes:
        return "t30"
    if applied_minutes_before <= profile.t60_max_minutes:
        return "t60"
    return "default"


def _applied_minutes_stratum(applied_minutes_before: int | None) -> str:
    """τ ストラット用の粗い分前ビン (Phase D 評価)."""
    if applied_minutes_before is None:
        return "unknown"
    if applied_minutes_before <= 0:
        return "at_or_after_post"
    if applied_minutes_before <= 15:
        return "le_15"
    if applied_minutes_before <= 30:
        return "16_30"
    if applied_minutes_before <= 45:
        return "31_45"
    return "gt_45"


def _to_float(value: object, *, default: float) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _to_int(value: object, *, default: int) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return int(float(raw))
        except ValueError:
            return default
    return default


def _load_profile(path: Path) -> RuntimeProfileConfig:
    payload_raw = tomllib.loads(path.read_text(encoding="utf-8"))
    payload = {str(k): _to_float(v, default=0.0) for k, v in payload_raw.items()}
    t30_max = _to_int(payload_raw.get("t30_max_minutes"), default=45)
    t60_max = _to_int(payload_raw.get("t60_max_minutes"), default=75)
    if t30_max <= 0:
        t30_max = 45
    if t60_max <= t30_max:
        t60_max = max(75, t30_max + 1)
    return RuntimeProfileConfig(
        name=path.stem,
        path=path,
        t30_max_minutes=t30_max,
        t60_max_minutes=t60_max,
        values=payload,
    )


def _resolve_runtime_adjustments(
    *,
    odds_t30: float,
    applied_minutes_before: int | None,
    profile: RuntimeProfileConfig,
) -> tuple[float, float, str]:
    bucket = _bucket_for_minutes(applied_minutes_before, profile)
    band = _resolve_odds_band(odds_t30)

    def key(name: str) -> str:
        return f"{bucket}_{name}"

    band_odds_factor = profile.values.get(f"{key('odds_factor')}_band_{band}")
    band_slippage_scale = profile.values.get(f"{key('slippage_scale')}_band_{band}")
    bucket_odds_factor = profile.values.get(key("odds_factor"))
    bucket_slippage_scale = profile.values.get(key("slippage_scale"))
    default_odds_factor = profile.values.get("default_odds_factor", 1.0)
    default_slippage_scale = profile.values.get("default_slippage_scale", 1.0)

    odds_factor = float(
        band_odds_factor
        if band_odds_factor is not None
        else (bucket_odds_factor if bucket_odds_factor is not None else default_odds_factor)
    )
    slippage_scale = float(
        band_slippage_scale
        if band_slippage_scale is not None
        else (bucket_slippage_scale if bucket_slippage_scale is not None else default_slippage_scale)
    )
    return odds_factor, slippage_scale, bucket


def _select_bets(
    eval_df: pd.DataFrame,
    *,
    trigger_mode: str,
    trigger_topk: int,
    trigger_daily_top_ratio: float,
    max_bets_per_race: int,
    threshold: float,
) -> pd.DataFrame:
    base = eval_df[
        (eval_df["odds_runtime_adj"] >= eval_df["min_odds"]) & (eval_df["odds_runtime_adj"] <= eval_df["max_odds"])
    ].copy()
    candidates = base if trigger_mode == "daily_top_ratio" else base[base["pred_return"] > threshold].copy()

    if trigger_mode == "race_top1":
        return (
            candidates.sort_values(["race_id", "pred_return"], ascending=[True, False])
            .groupby("race_id", as_index=False, group_keys=False)
            .head(1)
            .copy()
        )
    if trigger_mode == "race_topk":
        topk = min(max(1, int(trigger_topk)), max(1, int(max_bets_per_race)))
        return (
            candidates.sort_values(["race_id", "pred_return"], ascending=[True, False])
            .groupby("race_id", as_index=False, group_keys=False)
            .head(topk)
            .copy()
        )
    if trigger_mode == "daily_top_ratio":
        ratio = float(max(1e-4, min(1.0, float(trigger_daily_top_ratio))))
        ranked = candidates.sort_values(["race_date", "pred_return"], ascending=[True, False]).copy()
        ranked["daily_rank"] = ranked.groupby("race_date").cumcount() + 1
        ranked["daily_count"] = ranked.groupby("race_date")["race_id"].transform("count")
        ranked["daily_cut"] = (ranked["daily_count"] * ratio).apply(lambda x: int(max(1, math.ceil(float(x)))))
        bets = ranked[ranked["daily_rank"] <= ranked["daily_cut"]].copy()
        return (
            bets.sort_values(["race_id", "pred_return"], ascending=[True, False])
            .groupby("race_id", as_index=False, group_keys=False)
            .head(max(1, int(max_bets_per_race)))
            .copy()
        )
    return (
        candidates.sort_values(["race_id", "pred_return"], ascending=[True, False])
        .groupby("race_id", as_index=False, group_keys=False)
        .head(max(1, int(max_bets_per_race)))
        .copy()
    )


def _mean_expected_minus_realized(bets: pd.DataFrame, *, fixed_bet_amount: int) -> float | None:
    """期待リターンと実現リターンの差の平均 (円/100円ベット相当)."""
    if bets.empty:
        return None
    bet_amount = int(max(1, fixed_bet_amount))
    if "pred_return" in bets.columns and "raw_return" in bets.columns:
        expected = pd.to_numeric(bets["pred_return"], errors="coerce")
        realized = pd.to_numeric(bets["raw_return"], errors="coerce")
        return float((expected - realized).mean() * bet_amount)
    if "base_ev" in bets.columns and "raw_return" in bets.columns:
        odds = pd.to_numeric(bets.get("odds_t30"), errors="coerce").fillna(0.0)
        pred = pd.to_numeric(bets.get("pred_proba"), errors="coerce").fillna(0.0)
        expected_return = pred * odds - 1.0
        realized = pd.to_numeric(bets["raw_return"], errors="coerce")
        return float((expected_return - realized).mean() * bet_amount)
    return None


def _metrics_by_stratum(
    bets: pd.DataFrame,
    *,
    column: str,
    label_fn: object,
    fixed_bet_amount: int,
) -> dict[str, dict[str, object]]:
    """列値ごとに replay 指標を集計する."""
    if bets.empty or column not in bets.columns:
        return {}
    out: dict[str, dict[str, object]] = {}
    labels = bets[column].map(label_fn)
    for label in sorted({str(v) for v in labels.dropna().unique()}):
        mask = labels == label
        subset = bets.loc[mask].copy()
        metrics = _compute_metrics(subset, fixed_bet_amount=fixed_bet_amount)
        payload: dict[str, object] = asdict(metrics)
        emr = _mean_expected_minus_realized(subset, fixed_bet_amount=fixed_bet_amount)
        if emr is not None:
            payload["mean_expected_minus_realized_profit_jpy"] = emr
        out[label] = payload
    return out


def _compute_metrics(bets: pd.DataFrame, *, fixed_bet_amount: int) -> ReplayMetrics:
    if bets.empty:
        return ReplayMetrics(
            n_bets=0,
            n_hits=0,
            hit_rate=0.0,
            total_bet=0,
            total_return=0,
            total_profit=0,
            roi_runtime=0.0,
            mean_runtime_odds_factor=0.0,
            mean_runtime_slippage_scale=0.0,
            late_ratio=0.0,
        )

    def _mean_col(name: str) -> float:
        if name not in bets.columns:
            return 0.0
        return float(pd.to_numeric(bets[name], errors="coerce").fillna(0.0).mean())

    bet_amount = int(max(1, fixed_bet_amount))
    hits = (pd.to_numeric(bets["target_win"], errors="coerce").fillna(0).astype(int) == 1).astype(int)
    payout = hits * bet_amount * pd.to_numeric(bets["odds_runtime_adj"], errors="coerce").fillna(0.0)
    total_bet = int(len(bets) * bet_amount)
    total_return = int(payout.sum())
    n_hits = int(hits.sum())
    late_mask = pd.Series(False, index=bets.index)
    if "computed_minutes_before" in bets.columns:
        late_mask = pd.to_numeric(bets["computed_minutes_before"], errors="coerce").fillna(1e9) <= 0
    elif "applied_minutes_before" in bets.columns:
        late_mask = pd.to_numeric(bets["applied_minutes_before"], errors="coerce").fillna(1e9) <= 0
    return ReplayMetrics(
        n_bets=len(bets),
        n_hits=n_hits,
        hit_rate=float(n_hits / len(bets)),
        total_bet=total_bet,
        total_return=total_return,
        total_profit=int(total_return - total_bet),
        roi_runtime=float(total_return / total_bet) if total_bet > 0 else 0.0,
        mean_runtime_odds_factor=_mean_col("runtime_odds_factor"),
        mean_runtime_slippage_scale=_mean_col("runtime_slippage_scale"),
        late_ratio=float(late_mask.mean()) if len(bets) > 0 else 0.0,
    )


def _evaluate_week_profile(
    *,
    week_label: str,
    profile: RuntimeProfileConfig,
    weekly_dir: Path,
    fixed_bet_amount: int,
) -> dict[str, object]:
    weekly_json = json.loads((weekly_dir / f"{week_label}.json").read_text(encoding="utf-8"))
    correction_summary_path = Path(str(weekly_json["correction_summary_path"]))
    correction = json.loads(correction_summary_path.read_text(encoding="utf-8"))
    predictions_path = weekly_dir / f"{week_label}_predictions_meta_week.csv"
    df = pd.read_csv(predictions_path).copy()
    df["min_odds"] = float(correction.get("min_odds", 1.1))
    df["max_odds"] = float(correction.get("max_odds", 80.0))
    base_slippage = float(correction.get("slippage_rate", 0.03))

    odds_factors: list[float] = []
    slippage_scales: list[float] = []
    buckets: list[str] = []
    runtime_odds_adj: list[float] = []

    for _, row in df.iterrows():
        odds_t30 = _to_float(row.get("odds_t30"), default=0.0)
        applied_minutes = _to_int(row.get("applied_minutes_before"), default=-999_999)
        applied_minutes_opt = applied_minutes if applied_minutes > -999_000 else None
        odds_factor, slippage_scale, bucket = _resolve_runtime_adjustments(
            odds_t30=odds_t30,
            applied_minutes_before=applied_minutes_opt,
            profile=profile,
        )
        odds_factors.append(odds_factor)
        slippage_scales.append(slippage_scale)
        buckets.append(bucket)
        effective_slippage = max(0.0, min(0.99, base_slippage * slippage_scale))
        odds_runtime_adj = max(0.0, odds_t30) * odds_factor * (1.0 - effective_slippage)
        runtime_odds_adj.append(odds_runtime_adj)

    df["runtime_odds_factor"] = odds_factors
    df["runtime_slippage_scale"] = slippage_scales
    df["runtime_bucket"] = buckets
    df["odds_runtime_adj"] = runtime_odds_adj
    applied_strata: list[str] = []
    for _, row in df.iterrows():
        applied_minutes = _to_int(row.get("applied_minutes_before"), default=-999_999)
        applied_minutes_opt = applied_minutes if applied_minutes > -999_000 else None
        applied_strata.append(_applied_minutes_stratum(applied_minutes_opt))
    df["applied_minutes_stratum"] = applied_strata

    bets = _select_bets(
        df,
        trigger_mode=str(correction.get("trigger_mode", "absolute")),
        trigger_topk=_to_int(correction.get("trigger_topk"), default=1),
        trigger_daily_top_ratio=_to_float(correction.get("trigger_daily_top_ratio"), default=0.05),
        max_bets_per_race=_to_int(correction.get("max_bets_per_race"), default=1),
        threshold=_to_float(correction.get("threshold"), default=0.0),
    )
    metrics = _compute_metrics(bets, fixed_bet_amount=fixed_bet_amount)
    bucket_counts = (
        {str(k): int(v) for k, v in bets["runtime_bucket"].value_counts(dropna=False).to_dict().items()}
        if not bets.empty
        else {"t30": 0, "t60": 0, "default": 0}
    )
    overall_payload = asdict(metrics)
    emr_overall = _mean_expected_minus_realized(bets, fixed_bet_amount=fixed_bet_amount)
    if emr_overall is not None:
        overall_payload["mean_expected_minus_realized_profit_jpy"] = emr_overall

    return {
        "week_label": week_label,
        "profile_name": profile.name,
        "profile_path": str(profile.path),
        "base_slippage_rate": base_slippage,
        "metrics": overall_payload,
        "runtime_bucket_counts_selected": bucket_counts,
        "metrics_by_runtime_bucket": _metrics_by_stratum(
            bets,
            column="runtime_bucket",
            label_fn=str,
            fixed_bet_amount=fixed_bet_amount,
        ),
        "metrics_by_applied_minutes_stratum": _metrics_by_stratum(
            bets,
            column="applied_minutes_stratum",
            label_fn=str,
            fixed_bet_amount=fixed_bet_amount,
        ),
    }


def main() -> None:
    args = _parse_args()
    week_labels = [x.strip() for x in str(args.week_labels).split(",") if x.strip()]
    if not week_labels:
        msg = "--week-labels は1件以上指定すること"
        raise SystemExit(msg)
    profile_paths = [Path(p) for p in args.runtime_profile_path]
    if not profile_paths:
        msg = "--runtime-profile-path を1件以上指定すること"
        raise SystemExit(msg)
    profiles = [_load_profile(path) for path in profile_paths]
    weekly_dir = Path(args.weekly_dir)
    output_path = Path(args.output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, object]] = []
    for week_label in week_labels:
        for profile in profiles:
            rows.append(
                _evaluate_week_profile(
                    week_label=week_label,
                    profile=profile,
                    weekly_dir=weekly_dir,
                    fixed_bet_amount=int(args.fixed_bet_amount),
                )
            )

    by_profile: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        by_profile.setdefault(str(row["profile_name"]), []).append(row)

    profile_summary: dict[str, dict[str, float | int]] = {}
    for profile_name, items in by_profile.items():
        roi_values: list[float] = []
        n_bets_values: list[int] = []
        for item in items:
            metrics_obj = item.get("metrics")
            if not isinstance(metrics_obj, dict):
                continue
            metrics = cast(dict[str, object], metrics_obj)
            roi_values.append(_to_float(metrics.get("roi_runtime"), default=0.0))
            n_bets_values.append(_to_int(metrics.get("n_bets"), default=0))
        profile_summary[profile_name] = {
            "weeks": len(items),
            "mean_roi_runtime": float(sum(roi_values) / len(roi_values)) if roi_values else 0.0,
            "mean_n_bets": float(sum(n_bets_values) / len(n_bets_values)) if n_bets_values else 0.0,
            "min_n_bets": min(n_bets_values) if n_bets_values else 0,
        }

    baseline_summary = profile_summary.get("baseline")
    baseline_mean_n_bets = (
        _to_float(baseline_summary.get("mean_n_bets"), default=0.0) if baseline_summary is not None else 0.0
    )
    for profile_name in profile_summary:
        mean_n_bets = _to_float(profile_summary[profile_name].get("mean_n_bets"), default=0.0)
        if baseline_mean_n_bets > 0:
            profile_summary[profile_name]["mean_n_bets_ratio_vs_baseline"] = mean_n_bets / baseline_mean_n_bets
        else:
            profile_summary[profile_name]["mean_n_bets_ratio_vs_baseline"] = 0.0

    sorted_profiles = sorted(
        profile_summary.items(),
        key=lambda kv: (
            float(kv[1]["mean_roi_runtime"]),
            float(kv[1]["mean_n_bets_ratio_vs_baseline"]),
        ),
        reverse=True,
    )
    guardrail_floor = 0.5
    recommended_profile = "baseline"
    for profile_name, stats in sorted_profiles:
        if _to_float(stats.get("mean_n_bets_ratio_vs_baseline"), default=0.0) >= guardrail_floor:
            recommended_profile = profile_name
            break

    payload = {
        "week_labels": week_labels,
        "profiles": [str(p.path) for p in profiles],
        "results": rows,
        "profile_summary": profile_summary,
        "ranking_by_mean_roi_runtime": [name for name, _stats in sorted_profiles],
        "recommended_profile": recommended_profile,
        "recommendation_policy": {
            "objective": "mean_roi_runtime 最大化",
            "n_bets_guardrail_floor": guardrail_floor,
            "n_bets_reference_profile": "baseline",
        },
    }
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("runtime 補正 profile replay 比較を出力", output_path=str(output_path), rows=len(rows))


if __name__ == "__main__":
    main()
