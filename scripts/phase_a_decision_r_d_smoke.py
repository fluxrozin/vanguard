"""Phase A 同梱列の R&D スモーク: DB マージ -> 欠損集計 -> Decision v0 x2 -> スタブ学習比較.

``profitability`` の全再学習の代わりに、既存 ``predictions.csv`` に
``merge_db_pre_race_odds_snapshot_into_predictions`` を掛けた上でパイプラインを検証する
(同梱ロジックは本番と同じ `decision_dataset` 経路).
任意で **Decision v0.1** 列 (``--include-v0-1-extras``) も併採し、
``decision_stub_train`` の ``feature_set=v0_1`` 比較用メトリクスを JSON に載せる。
``--lgbm-shadow`` で **LGBM** を同梱 Decision 行に学習 (v0) → pickle 保存 →
同じ ``predictions`` (db 同梱) に ``decision_score`` を付与。``--include-v0-1-extras`` と併用時は
**v0.1 特徴**で追加学習 (``decision_lgbm_bundled_v0_1.pkl``) と ``predictions_with_decision_score_v0_1.csv`` も出す。

Usage:
  uv run python scripts/phase_a_decision_r_d_smoke.py \\
    --predictions-path artifacts/backtest/.../predictions.csv \\
    --output-dir artifacts/analysis/phase_a_r_d_smoke/20260425 \\
    [--min-race-date 2025-03-01] [--include-v0-1-extras] [--lgbm-shadow]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from time import time

import pandas as pd

from vanguard.analysis.decision_dataset import (
    build_decision_dataset_from_predictions,
    merge_db_pre_race_odds_snapshot_into_predictions,
)
from vanguard.analysis.decision_scorer import score_predictions
from vanguard.analysis.decision_stub_train import train_decision_logistic_stub
from vanguard.analysis.decision_train import train_decision_lgbm
from vanguard.exceptions import DbConnectionError

_DB_COLS = ("db_pre_race_odds", "db_minutes_before_snapshot", "db_odds_snapshot_key")


def _lgbm_shadow_bundled(
    args: argparse.Namespace,
    stats: dict[str, object],
    *,
    decision_df: pd.DataFrame,
    pred_for_scoring: pd.DataFrame,
    use_v0_1: bool,
) -> None:
    """同梱 Decision 行に LGBM → pickle → ``merged`` 行の Shadow スコア."""
    if use_v0_1:
        fs: str = "v0_1"
        pkl = args.output_dir / "decision_lgbm_bundled_v0_1.pkl"
        csv = "predictions_with_decision_score_v0_1.csv"
        metrics_key = "lgbm_metrics_bundled_v0_1"
        pkl_key = "lgbm_bundled_v0_1_pickle_path"
        out_key = "predictions_with_decision_score_v0_1_path"
        err_key = "lgbm_shadow_v0_1_error"
    else:
        fs = "v0"
        pkl = args.output_dir / "decision_lgbm_bundled_v0.pkl"
        csv = "predictions_with_decision_score.csv"
        metrics_key = "lgbm_metrics_bundled"
        pkl_key = "lgbm_bundled_pickle_path"
        out_key = "predictions_with_decision_score_path"
        err_key = "lgbm_shadow_error"
    try:
        m = train_decision_lgbm(
            decision_df,
            test_size=0.25,
            random_state=42,
            min_rows=8,
            model_output_path=pkl,
            feature_set=fs,  # type: ignore[arg-type]
        )
        stats[metrics_key] = m
        if m.get("status") == "ok" and pkl.is_file():
            scored = score_predictions(pred_for_scoring, pkl, feature_set=fs, threshold=0.5)
            p_sc = args.output_dir / csv
            scored.to_csv(p_sc, index=False)
            stats[pkl_key] = str(pkl)
            stats[out_key] = str(p_sc)
    except (OSError, ValueError) as e:
        stats[err_key] = f"{type(e).__name__}: {e}"


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Phase A: merge DB + Decision stub 比較")
    p.add_argument("--predictions-path", type=Path, required=True, help="既存 predictions.csv (race_date 必須)")
    p.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/analysis/phase_a_r_d_smoke/latest"),
    )
    p.add_argument(
        "--snapshot-key",
        default="t6",
        help="load_odds_snapshot の snapshot キー",
    )
    p.add_argument(
        "--db-statement-timeout-ms",
        type=int,
        default=None,
        help="DB 文タイムアウト (ms)。未指定はクライアント既定",
    )
    p.add_argument(
        "--min-race-date",
        default=None,
        metavar="YYYY-MM-DD",
        help="この日付以降の race_date の行だけ使う (例: 2025-03-01)。odds_anomaly 導入後帯の濃度確認用",
    )
    p.add_argument(
        "--include-v0-1-extras",
        action="store_true",
        help=(
            "v0.1 列 (odds_layer1_backtest, log_odds_layer1_over_pre_race_db) 付きの "
            "Decision CSV も出し、スタブを v0_1 でも評価する"
        ),
    )
    p.add_argument(
        "--lgbm-shadow",
        action="store_true",
        help=(
            "LGBM を同梱行に学習し pickle + decision_score 付与 (v0)。"
            "--include-v0-1-extras と併用で v0.1 用も同様 (追加 pickle/CSV)"
        ),
    )
    return p.parse_args()


def main() -> None:
    args = _parse_args()
    if not args.predictions_path.is_file():
        sys.stderr.write(f"見つかりない: {args.predictions_path}\n")
        sys.exit(1)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    t_start = time()
    pred = pd.read_csv(args.predictions_path)
    n_input = len(pred)
    for c in ("race_id", "horse_number", "race_date", "pred_proba", "odds", "target_win", "win_payout"):
        if c not in pred.columns:
            sys.stderr.write(f"必須列がない: {c} (列 {list(pred.columns)[:20]}...)\n")
            sys.exit(1)

    min_rd = args.min_race_date
    if min_rd:
        rd = pd.to_datetime(pred["race_date"], errors="coerce")
        cutoff = pd.Timestamp(min_rd)
        m = rd >= cutoff
        pred = pred.loc[m].copy()
        if pred.empty:
            sys.stderr.write(f"min-race-date={min_rd} のあと 0 行。入力 {n_input} 行\n")
            sys.exit(1)

    try:
        t_merge0 = time()
        merged = merge_db_pre_race_odds_snapshot_into_predictions(
            pred,
            snapshot_key=args.snapshot_key,
            statement_timeout_ms=args.db_statement_timeout_ms,
        )
        t_merge_s = round(time() - t_merge0, 2)
    except (OSError, ValueError, DbConnectionError) as e:
        err = f"{type(e).__name__}: {e}"
        payload = {
            "status": "db_merge_failed",
            "error": err,
            "n_prediction_rows": len(pred),
            "seconds_elapsed": round(time() - t_start, 2),
        }
        (args.output_dir / "phase_a_r_d_smoke.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        sys.stderr.write(f"DB マージ失敗 (証跡 JSON に記録): {err}\n")
        sys.exit(2)

    pred_only = pred.drop(columns=[c for c in _DB_COLS if c in pred.columns], errors="ignore").copy()
    n = len(merged)
    dbo = pd.to_numeric(merged["db_pre_race_odds"], errors="coerce")
    stats: dict[str, object] = {
        "status": "ok",
        "n_rows_input": n_input,
        "min_race_date_filter": min_rd,
        "n_rows": n,
        "n_db_pre_race_odds_nonnull": int(dbo.notna().sum()),
        "n_db_pre_race_odds_positive": int((dbo > 0.0).sum()),
        "rate_db_pre_race_odds_null": float(dbo.isna().mean()) if n else 1.0,
        "snapshot_key_effective": str(merged["db_odds_snapshot_key"].iloc[0]) if n else None,
        "source_predictions_csv": str(args.predictions_path),
        "seconds_db_merge_elapsed": t_merge_s,
    }
    merged_path = args.output_dir / "predictions_with_db_bundle.csv"
    merged.to_csv(merged_path, index=False)
    stats["predictions_with_db_bundle_path"] = str(merged_path)

    ds_bundled = build_decision_dataset_from_predictions(merged, snapshot_label=args.snapshot_key)
    p_b = args.output_dir / "decision_v0_bundled.csv"
    ds_bundled.to_csv(p_b, index=False)
    stats["decision_v0_bundled_path"] = str(p_b)

    ds_baseline = build_decision_dataset_from_predictions(pred_only, odds_snapshot_id="smoke_stage1_odds_only")
    p0 = args.output_dir / "decision_v0_stage1_odds_baseline.csv"
    ds_baseline.to_csv(p0, index=False)
    stats["decision_v0_baseline_path"] = str(p0)

    m_b = train_decision_logistic_stub(ds_bundled, test_size=0.25, random_state=42, min_rows=8)
    m_0 = train_decision_logistic_stub(ds_baseline, test_size=0.25, random_state=42, min_rows=8)
    stats["stub_metrics_bundled"] = m_b
    stats["stub_metrics_baseline"] = m_0

    ds1_b: pd.DataFrame | None = None
    if args.include_v0_1_extras:
        ds1_b = build_decision_dataset_from_predictions(
            merged, snapshot_label=args.snapshot_key, include_v0_1_extras=True
        )
        p1b = args.output_dir / "decision_v0_1_bundled.csv"
        ds1_b.to_csv(p1b, index=False)
        stats["decision_v0_1_bundled_path"] = str(p1b)
        ds1_0 = build_decision_dataset_from_predictions(
            pred_only,
            odds_snapshot_id="smoke_stage1_odds_only",
            include_v0_1_extras=True,
        )
        p1_0 = args.output_dir / "decision_v0_1_stage1_odds_baseline.csv"
        ds1_0.to_csv(p1_0, index=False)
        stats["decision_v0_1_baseline_path"] = str(p1_0)
        m1_b = train_decision_logistic_stub(ds1_b, test_size=0.25, random_state=42, min_rows=8, feature_set="v0_1")
        m1_0 = train_decision_logistic_stub(ds1_0, test_size=0.25, random_state=42, min_rows=8, feature_set="v0_1")
        stats["stub_metrics_bundled_v0_1"] = m1_b
        stats["stub_metrics_baseline_v0_1"] = m1_0

    if args.lgbm_shadow:
        _lgbm_shadow_bundled(
            args,
            stats,
            decision_df=ds_bundled,
            pred_for_scoring=merged,
            use_v0_1=False,
        )
        if args.include_v0_1_extras and ds1_b is not None:
            _lgbm_shadow_bundled(
                args,
                stats,
                decision_df=ds1_b,
                pred_for_scoring=merged,
                use_v0_1=True,
            )

    stats["seconds_total_elapsed"] = round(time() - t_start, 2)

    (args.output_dir / "phase_a_r_d_smoke.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    _brief_keys = (
        "status",
        "n_rows_input",
        "min_race_date_filter",
        "n_rows",
        "rate_db_pre_race_odds_null",
        "seconds_db_merge_elapsed",
    )
    brief = {k: stats[k] for k in stats if k in _brief_keys}
    sys.stdout.write(json.dumps(brief, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
