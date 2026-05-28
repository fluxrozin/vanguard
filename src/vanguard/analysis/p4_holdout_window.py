"""P4-OPT-1: mvp_weekly 予測 CSV を holdout 窓用に結合する."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import structlog

from vanguard.analysis.data_loader import load_race_entries

logger = structlog.get_logger()

MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")
DEFAULT_HOLDOUT_WEEKS: tuple[str, ...] = ("2026w10", "2026w11", "2026w12", "2026w13")
HOLDOUT_WINDOW_LABEL = "holdout_mid4"


def _normalize_prediction_keys(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "race_id" in out.columns:
        out["race_id"] = out["race_id"].astype(str)
    if "horse_number" in out.columns:
        out["horse_number"] = pd.to_numeric(out["horse_number"], errors="coerce").astype("Int64")
    return out


def normalize_mvp_weekly_for_portfolio_sim(df: pd.DataFrame) -> pd.DataFrame:
    """mvp_weekly 予測を portfolio_simulator が要求する列構成へ正規化する."""
    if df.empty:
        return df
    out = df.copy()
    if "odds" not in out.columns:
        if "odds_confirmed" in out.columns:
            out["odds"] = pd.to_numeric(out["odds_confirmed"], errors="coerce")
        elif "odds_t30" in out.columns:
            out["odds"] = pd.to_numeric(out["odds_t30"], errors="coerce")

    needs_post_position = "post_final_position" not in out.columns or out["post_final_position"].isna().any()
    needs_odds = "odds" not in out.columns or pd.to_numeric(out["odds"], errors="coerce").isna().any()
    if (needs_post_position or needs_odds) and "race_date" in out.columns:
        race_day = pd.to_datetime(out["race_date"], errors="coerce").dt.date
        valid_days = race_day.dropna()
        if len(valid_days) > 0:
            try:
                db_df = load_race_entries(
                    start_date=valid_days.min().isoformat(),
                    end_date=valid_days.max().isoformat(),
                    statement_timeout_ms=120_000,
                )
            except Exception:
                logger.warning("holdout 週の DB 補完に失敗したため target_win フォールバックへ", exc_info=True)
                db_df = pd.DataFrame()
            if not db_df.empty:
                supplement = db_df[
                    [
                        "race_id",
                        "horse_number",
                        "odds",
                        "post_final_position",
                        "popularity",
                    ]
                ].rename(
                    columns={
                        "odds": "odds_actual",
                        "post_final_position": "post_final_position_actual",
                        "popularity": "popularity_actual",
                    }
                )
                out = _normalize_prediction_keys(out)
                supplement = _normalize_prediction_keys(supplement)
                out = out.merge(supplement, on=["race_id", "horse_number"], how="left")
                odds_actual = pd.to_numeric(out.get("odds_actual"), errors="coerce")
                if "odds" in out.columns:
                    out["odds"] = pd.to_numeric(out["odds"], errors="coerce").fillna(odds_actual)
                else:
                    out["odds"] = odds_actual
                pos_actual = pd.to_numeric(out.get("post_final_position_actual"), errors="coerce")
                if "post_final_position" in out.columns:
                    out["post_final_position"] = pd.to_numeric(out["post_final_position"], errors="coerce").fillna(
                        pos_actual
                    )
                else:
                    out["post_final_position"] = pos_actual
                if "popularity" not in out.columns:
                    out["popularity"] = pd.to_numeric(out.get("popularity_actual"), errors="coerce")

    if "post_final_position" not in out.columns:
        out["post_final_position"] = float("nan")
    if "target_win" in out.columns:
        target_win = pd.to_numeric(out["target_win"], errors="coerce").fillna(0.0)
        fallback_pos = pd.Series(99.0, index=out.index)
        fallback_pos[target_win >= 1.0] = 1.0
        out["post_final_position"] = pd.to_numeric(out["post_final_position"], errors="coerce").fillna(fallback_pos)

    if "target_win" not in out.columns:
        out["target_win"] = (pd.to_numeric(out["post_final_position"], errors="coerce") == 1).astype(int)

    if "odds" in out.columns:
        out["odds"] = pd.to_numeric(out["odds"], errors="coerce")
    if "post_final_position" in out.columns:
        out["post_final_position"] = pd.to_numeric(out["post_final_position"], errors="coerce")

    return out


def predictions_path_for_week(*, week_label: str, mvp_weekly_dir: Path = MVP_WEEKLY_DIR) -> Path:
    """週次 canonical 予測 CSV パスを返す."""
    path = mvp_weekly_dir / f"{week_label}_predictions_meta_week.csv"
    if not path.is_file():
        msg = f"週次予測 CSV が存在しない: {path}"
        raise FileNotFoundError(msg)
    return path


def build_holdout_predictions_csv(
    *,
    week_labels: list[str],
    output_path: Path,
    mvp_weekly_dir: Path = MVP_WEEKLY_DIR,
) -> Path:
    """複数週の mvp_weekly 予測を 1 つの holdout CSV に結合する."""
    if not week_labels:
        msg = "week_labels が空である"
        raise ValueError(msg)
    frames: list[pd.DataFrame] = []
    for week_label in week_labels:
        path = predictions_path_for_week(week_label=week_label, mvp_weekly_dir=mvp_weekly_dir)
        week_df = normalize_mvp_weekly_for_portfolio_sim(pd.read_csv(path))
        frames.append(week_df)
        logger.info("holdout 週を読み込み", week_label=week_label, path=str(path), rows=len(week_df))
    combined = pd.concat(frames, ignore_index=True)
    if {"race_id", "horse_number"}.issubset(combined.columns):
        combined = combined.drop_duplicates(subset=["race_id", "horse_number"], keep="last")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(output_path, index=False)
    logger.info(
        "holdout 予測 CSV を出力",
        output=str(output_path),
        weeks=week_labels,
        rows=len(combined),
    )
    return output_path


def resolve_holdout_predictions_path(
    *,
    week_labels: list[str],
    cache_dir: Path,
    mvp_weekly_dir: Path = MVP_WEEKLY_DIR,
) -> Path:
    """holdout 結合 CSV を cache_dir に生成または再利用する."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    slug = "_".join(week_labels)
    output_path = cache_dir / f"holdout_{slug}_predictions_meta_week.csv"
    if output_path.is_file():
        logger.info("holdout キャッシュを再利用", path=str(output_path))
        return output_path
    return build_holdout_predictions_csv(
        week_labels=week_labels,
        output_path=output_path,
        mvp_weekly_dir=mvp_weekly_dir,
    )
