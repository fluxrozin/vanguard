#!/usr/bin/env python3
"""T2-8v2 L1: `predictions.csv` から MILP 前の券種別候補母集団を集計する.

`portfolio_simulator._simulate_window_one_race` と同じ手順で候補 DataFrame を構築し、
`bet_type` 別に `ev_adj` の分位点と候補数を出力する。執行(MILP)は行わない。

Examples:
    uv run python scripts/run_t2_8_l1_candidate_summary.py \\
      --predictions path/to/predictions.csv \\
      --params-toml artifacts/portfolio_opt/best_portfolio_config.toml \\
      --output-dir artifacts/analysis/t2_8_l1/run \\
      --split-date 2025-04-01
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import structlog

from vanguard.analysis.bet_type_calibrator import (
    BetTypeCalibrators,
    load_calibrators,
    predict_show_odds,
)
from vanguard.analysis.data_loader import (
    load_quinella_bracket_odds_for_prediction_csvs,
    merge_bracket_numbers_into_predictions_dataframe,
)
from vanguard.analysis.portfolio_simulator import (
    PortfolioParams,
    _build_frame_quinella_candidates,
    _build_quinella_exacta_candidates,
    _build_single_candidates,
    _build_trio_trifecta_candidates,
    _build_wide_candidates,
    _nested_quinella_bracket_odds,
    _prepare_predictions,
    load_params_from_toml,
)

logger = structlog.get_logger()


def _build_race_candidates(
    *,
    race_df: pd.DataFrame,
    params: PortfolioParams,
    calibrators: BetTypeCalibrators | None,
    qb_nested: dict[str, dict[tuple[int, int], float]],
    race_id: object,
) -> pd.DataFrame:
    qb_map = qb_nested.get(str(race_id), {})
    qb_for_race: dict[tuple[int, int], float] | None = qb_map if qb_map else None
    candidates = [
        _build_single_candidates(race_df, params, bet_type="win", calibrators=calibrators),
        _build_single_candidates(race_df, params, bet_type="show", calibrators=calibrators),
        _build_wide_candidates(race_df, params, calibrators=calibrators),
        _build_frame_quinella_candidates(race_df, params, calibrators=calibrators, qb_odds_by_pair=qb_for_race),
        _build_quinella_exacta_candidates(race_df, params, calibrators=calibrators),
        _build_trio_trifecta_candidates(race_df, params, calibrators=calibrators),
    ]
    if not any(not c.empty for c in candidates):
        return pd.DataFrame()
    return pd.concat([c for c in candidates if not c.empty], ignore_index=True)


def _summarize_candidates(candidates: pd.DataFrame) -> pd.DataFrame:
    if candidates.empty or "bet_type" not in candidates.columns:
        return pd.DataFrame(
            columns=[
                "bet_type",
                "n_candidates",
                "n_races_with_candidates",
                "ev_p10",
                "ev_p50",
                "ev_p90",
                "p_hit_p50",
            ]
        )
    if "ev_adj" not in candidates.columns:
        msg = "候補 DataFrame に ev_adj 列が無い"
        raise ValueError(msg)
    if "race_id" not in candidates.columns:
        msg = "候補 DataFrame に race_id 列が無い"
        raise ValueError(msg)

    def _q(series: pd.Series, q: float) -> float:
        return float(series.quantile(q))

    rows: list[dict[str, object]] = []
    for bet_type, grp in candidates.groupby("bet_type", sort=True):
        ev = pd.to_numeric(grp["ev_adj"], errors="coerce")
        ph = pd.to_numeric(grp.get("p_hit", pd.Series(dtype=float)), errors="coerce")
        rows.append(
            {
                "bet_type": str(bet_type),
                "n_candidates": len(grp),
                "n_races_with_candidates": int(grp["race_id"].nunique()),
                "ev_p10": _q(ev, 0.10),
                "ev_p50": _q(ev, 0.50),
                "ev_p90": _q(ev, 0.90),
                "p_hit_p50": float(ph.median()) if not ph.empty else float("nan"),
            }
        )
    return pd.DataFrame(rows).sort_values("bet_type", ignore_index=True)


def _write_summary(path: Path, summary: pd.DataFrame) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(path, index=False, encoding="utf-8")
    logger.info("L1 summary を出力", path=str(path), rows=len(summary))


def _effective_show_odds(
    o_win: np.ndarray,
    params: PortfolioParams,
    calibrators: BetTypeCalibrators | None,
) -> np.ndarray:
    """_build_single_candidates (show) と同じ補正後の推定複勝オッズ."""
    p_show = predict_show_odds(
        calibrators,
        o_win,
        fallback_slope=params.show_odds_slope,
        fallback_intercept=params.show_odds_intercept,
    )
    p_show = np.atleast_1d(np.asarray(p_show, dtype=np.float64))
    o_win_64 = np.asarray(o_win, dtype=np.float64)
    if bool(params.use_linear_show_odds_when_floored) and p_show.size == o_win_64.size:
        linear = np.maximum(1.1, o_win_64 * float(params.show_odds_slope) + float(params.show_odds_intercept))
        p_show = np.where(p_show <= 1.1001, linear, p_show)
    return p_show


def _l1_diagnostics(
    prepared: pd.DataFrame,
    params: PortfolioParams,
    calibrators: BetTypeCalibrators | None,
) -> dict[str, object]:
    """L1 サマリに券種が出ない理由の切り分け用。 portfolio_simulator と同じ定義に従う."""
    o_win = pd.to_numeric(prepared["odds"], errors="coerce").to_numpy(dtype=float, copy=True)
    show_raw = _effective_show_odds(o_win, params, calibrators)
    s_min = float(params.min_odds_show)
    s_max = float(params.max_odds_show)
    in_show_band = (show_raw >= s_min) & (show_raw <= s_max)
    bcol = prepared.get("bracket_number", pd.Series(dtype="float64"))
    has_bracket = "bracket_number" in prepared.columns
    n_bn_nonnull = int(pd.to_numeric(bcol, errors="coerce").notna().sum()) if has_bracket else 0
    w_fq = float(params.w_frame_quinella)
    fq: dict[str, object] = {
        "w_frame_quinella": w_fq,
        "bracket_number_column_present": has_bracket,
        "n_rows_with_bracket_notna": n_bn_nonnull,
        "use_linear_show_odds_when_floored": bool(params.use_linear_show_odds_when_floored),
    }
    if w_fq <= 0.0:
        fq["candidates_built"] = False
        fq["reason"] = "w_frame_quinella <= 0 のため枠連候補を生成しない (portfolio_simulator 準拠)"
    elif not has_bracket:
        fq["candidates_built"] = False
        fq["reason"] = "bracket_number 列が predictions に無い (枠代表ペア列挙不可)"
    else:
        fq["candidates_built"] = True
        fq["reason"] = "列と重みの前提は満たす (以降は各ペアの EV 閾値等で落ちる可能性あり)"

    return {
        "show": {
            "min_odds_show": s_min,
            "max_odds_show": s_max,
            "n_horse_rows_in_show_odds_band": int(in_show_band.sum()),
            "show_odds_from_win_odds": {
                "min": float(show_raw.min()) if show_raw.size else None,
                "max": float(show_raw.max()) if show_raw.size else None,
            },
        },
        "frame_quinella": fq,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument(
        "--params-toml",
        type=Path,
        default=Path("artifacts/portfolio_opt/best_portfolio_config.toml"),
    )
    parser.add_argument("--models-dir", type=Path, default=Path("artifacts/models"))
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--split-date",
        default=None,
        help="指定時は race_date 前後で early/late の追加サマリも出力する (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--write-candidates-csv",
        action="store_true",
        help="全候補の巨大 CSV を出力する (既定はサマリのみ)",
    )
    parser.add_argument(
        "--no-enrich-bracket-from-db",
        action="store_true",
        help="DB から bracket_number を付帯しない (オフライン時)",
    )
    args = parser.parse_args()

    root = args.repo_root.resolve()
    pred_path = args.predictions if args.predictions.is_absolute() else root / args.predictions
    params_path = args.params_toml if args.params_toml.is_absolute() else root / args.params_toml
    models_dir = args.models_dir if args.models_dir.is_absolute() else root / args.models_dir
    out_dir = args.output_dir if args.output_dir.is_absolute() else root / args.output_dir

    if not pred_path.is_file():
        msg = f"predictions が見つからない: {pred_path}"
        raise FileNotFoundError(msg)

    params = load_params_from_toml(params_path) if params_path.is_file() else PortfolioParams()
    calibrators = load_calibrators(models_dir)

    df = pd.read_csv(pred_path)
    if not args.no_enrich_bracket_from_db:
        try:
            df = merge_bracket_numbers_into_predictions_dataframe(df, statement_timeout_ms=300_000)
        except Exception:
            logger.warning("枠番付帯に失敗。列なしのまま継続", exc_info=True)
    prepared = _prepare_predictions(df)

    qb_odds_df = None
    try:
        qb_odds_df = load_quinella_bracket_odds_for_prediction_csvs(
            (pred_path,),
            statement_timeout_ms=120_000,
        )
    except Exception:
        logger.warning("枠連オッズのロードに失敗したため近似で継続", exc_info=True)

    qb_nested = _nested_quinella_bracket_odds(qb_odds_df)

    all_parts: list[pd.DataFrame] = []
    for race_id, race_df in prepared.groupby("race_id", sort=False):
        rc = _build_race_candidates(
            race_df=race_df,
            params=params,
            calibrators=calibrators,
            qb_nested=qb_nested,
            race_id=race_id,
        )
        if rc.empty:
            continue
        rc = rc.copy()
        rc["race_id"] = race_id
        all_parts.append(rc)

    candidates = pd.concat(all_parts, ignore_index=True) if all_parts else pd.DataFrame()
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "predictions": str(pred_path.resolve()),
        "params_toml": str(params_path.resolve()) if params_path.is_file() else None,
        "models_dir": str(models_dir.resolve()),
        "n_races_input": int(prepared["race_id"].nunique()),
        "n_candidate_rows": len(candidates),
        "enrich_bracket_from_db": (not args.no_enrich_bracket_from_db),
        "l1_diagnostics": _l1_diagnostics(prepared, params, calibrators),
    }
    (out_dir / "l1_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.write_candidates_csv and not candidates.empty:
        candidates_path = out_dir / "l1_candidates_all.csv"
        candidates.to_csv(candidates_path, index=False, encoding="utf-8")
        logger.info("候補 CSV を出力", path=str(candidates_path), rows=len(candidates))

    summary_all = _summarize_candidates(candidates)
    _write_summary(out_dir / "l1_summary_all.csv", summary_all)

    if args.split_date is not None:
        split = pd.Timestamp(args.split_date)
        rd = pd.to_datetime(prepared["race_date"], errors="coerce")
        early_ids = set(prepared.loc[rd < split, "race_id"].astype(str).unique().tolist())
        late_ids = set(prepared.loc[rd >= split, "race_id"].astype(str).unique().tolist())
        if not candidates.empty:
            cand_early = candidates.loc[candidates["race_id"].astype(str).isin(early_ids)].copy()
            cand_late = candidates.loc[candidates["race_id"].astype(str).isin(late_ids)].copy()
        else:
            cand_early = candidates
            cand_late = candidates
        _write_summary(out_dir / "l1_summary_early.csv", _summarize_candidates(cand_early))
        _write_summary(out_dir / "l1_summary_late.csv", _summarize_candidates(cand_late))

    logger.info("T2-8 L1 集計完了", output=str(out_dir.resolve()))


if __name__ == "__main__":
    main()
