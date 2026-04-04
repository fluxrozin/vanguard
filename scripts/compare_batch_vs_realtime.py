"""P0-4: バッチ predictions.csv とリアルタイム推論の pred_proba を同一レースで突合する.

DB 接続が必要である。LAN 上 PostgreSQL に接続できない場合はスキップする。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import structlog

from vanguard.services.inference_engine import predict_race

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="バッチ vs リアルタイム pred_proba 突合")
    parser.add_argument(
        "--predictions-csv",
        type=Path,
        default=Path("artifacts/backtest/unified_opt_best_t67_fsd21/20260323-190710/predictions.csv"),
        help="バッチ predictions.csv パス",
    )
    parser.add_argument(
        "--race-id",
        type=str,
        default="",
        help="突合対象 race_id。未指定時は CSV の先頭 race_id を使用",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("artifacts/validation/batch_vs_realtime_comparison.json"),
        help="結果出力先",
    )
    return parser.parse_args()


def run_comparison(
    *,
    predictions_path: Path,
    race_id: str | None = None,
) -> dict:
    """バッチ predictions とリアルタイム推論の pred_proba を突合し結果を返す.

    Args:
        predictions_path: バッチ predictions.csv のパス
        race_id: 突合対象 race_id。None 時は CSV の先頭 race_id を使用

    Returns:
        突合結果の辞書(race_id, max_abs_diff, within_1e_4 等)
    """
    if not predictions_path.exists():
        msg = f"predictions.csv が存在しない: {predictions_path}"
        raise FileNotFoundError(msg)

    df = pd.read_csv(predictions_path)
    if "race_id" not in df.columns or "horse_number" not in df.columns or "pred_proba" not in df.columns:
        msg = "predictions.csv に race_id, horse_number, pred_proba が必要"
        raise ValueError(msg)

    rid = race_id or str(df["race_id"].iloc[0])
    batch = df[df["race_id"].astype(str) == rid][["horse_number", "pred_proba"]].copy()
    if batch.empty:
        msg = f"race_id={rid} が predictions.csv に存在しない"
        raise ValueError(msg)

    logger.info("リアルタイム推論を実行", race_id=rid)
    try:
        realtime = predict_race(rid)
    except Exception:
        logger.exception("predict_race が失敗 (DB 接続不可の可能性)")
        raise

    if realtime.predictions is None:
        msg = f"predict_race が失敗した (race_id={rid}): {realtime.failure_code!r} — {realtime.failure_message}"
        raise RuntimeError(msg)

    rt_dict = {hn: prob for hn, prob in realtime.predictions}
    batch_dict = dict(zip(batch["horse_number"].astype(int), batch["pred_proba"].astype(float), strict=True))

    all_horses = sorted(set(batch_dict.keys()) | set(rt_dict.keys()))
    diffs: list[dict[str, float | int | None]] = []
    max_abs_diff = 0.0
    for hn in all_horses:
        b = batch_dict.get(hn)
        r = rt_dict.get(hn)
        if b is None or r is None:
            diffs.append({"horse_number": hn, "batch": b, "realtime": r, "abs_diff": None})
            continue
        abs_diff = abs(b - r)
        max_abs_diff = max(max_abs_diff, abs_diff)
        diffs.append(
            {
                "horse_number": hn,
                "batch": round(b, 10),
                "realtime": round(r, 10),
                "abs_diff": round(abs_diff, 10),
            }
        )

    tolerance_candidate = 1e-4 if max_abs_diff < 1e-4 else 1e-3 if max_abs_diff < 1e-3 else 1e-2

    return {
        "race_id": rid,
        "n_batch": len(batch_dict),
        "n_realtime": len(rt_dict),
        "max_abs_diff": round(max_abs_diff, 10),
        "tolerance_recommended": tolerance_candidate,
        "within_1e_4": max_abs_diff < 1e-4,
        "within_1e_3": max_abs_diff < 1e-3,
        "diffs_sample": diffs[:20],
    }


def main() -> None:
    args = _parse_args()
    result = run_comparison(predictions_path=args.predictions_csv, race_id=args.race_id or None)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info(
        "突合完了",
        race_id=result["race_id"],
        max_abs_diff=result["max_abs_diff"],
        within_1e_4=result["within_1e_4"],
        tolerance_recommended=result["tolerance_recommended"],
        output=str(args.output),
    )


if __name__ == "__main__":
    main()
