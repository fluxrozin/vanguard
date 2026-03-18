"""帯域別スリッページ率の暫定推奨値を算出する."""

from __future__ import annotations

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import structlog

logger = structlog.get_logger()

BANDS: tuple[str, ...] = ("3.5-10", "10-30", "30+")


def _parse_rates(raw: str) -> dict[str, float]:
    rates: dict[str, float] = {band: 0.03 for band in BANDS}
    if not raw.strip():
        return rates
    for token in raw.split(","):
        part = token.strip()
        if not part:
            continue
        if "=" not in part:
            msg = f"rates の形式が不正: {part}"
            raise ValueError(msg)
        band, val = part.split("=", 1)
        band = band.strip()
        if band not in BANDS:
            msg = f"未知の帯域: {band}"
            raise ValueError(msg)
        rates[band] = float(val.strip())
    return rates


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="帯域別スリッページ率の暫定推奨値を算出する")
    parser.add_argument(
        "--audit-path",
        default="artifacts/correction_factor/weekly/slippage_band_audit_20260317.csv",
        help="slippage_band_audit CSV の入力パス",
    )
    parser.add_argument(
        "--base-rates",
        default="3.5-10=0.03,10-30=0.03,30+=0.03",
        help="基準スリッページ率 (例: 3.5-10=0.03,10-30=0.03,30+=0.03)",
    )
    parser.add_argument("--min-bets-per-band", type=int, default=50, help="帯域更新に必要な最小BET件数")
    parser.add_argument("--impact-to-rate-coef", type=float, default=0.50, help="ROI差分を率へ変換する係数")
    parser.add_argument(
        "--min-real-confirmed-ratio",
        type=float,
        default=0.30,
        help="率更新を許可する最小実測比率 (real_confirmed_ratio)",
    )
    parser.add_argument("--rate-min", type=float, default=0.0, help="推奨率の下限")
    parser.add_argument("--rate-max", type=float, default=0.20, help="推奨率の上限")
    parser.add_argument(
        "--run-name-regex",
        default=".*",
        help="集計対象 run_name の正規表現フィルタ (例: .*shadow_wide$)",
    )
    parser.add_argument(
        "--output-path",
        default="artifacts/correction_factor/weekly/band_slippage_calibration_latest.json",
        help="推奨率JSONの出力先",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    audit_path = Path(args.audit_path)
    if not audit_path.exists():
        msg = f"監査CSVが存在しない: {audit_path}"
        raise FileNotFoundError(msg)

    base_rates = _parse_rates(args.base_rates)
    df = pd.read_csv(audit_path)
    if df.empty:
        msg = "監査CSVが空である"
        raise ValueError(msg)

    run_name_pattern = re.compile(args.run_name_regex)
    df["run_name"] = df["run_name"].astype(str)
    df = df.loc[df["run_name"].map(lambda x: bool(run_name_pattern.search(x)))].copy()
    if df.empty:
        msg = "run_name フィルタ適用後の監査CSVが空である"
        raise ValueError(msg)

    df["band"] = df["band"].astype(str)
    df["n_bets"] = pd.to_numeric(df["n_bets"], errors="coerce").fillna(0).astype(int)
    df["slippage_impact_band"] = pd.to_numeric(df["slippage_impact_band"], errors="coerce").fillna(0.0)
    if "real_confirmed_ratio" not in df.columns:
        df["real_confirmed_ratio"] = 0.0
    df["real_confirmed_ratio"] = pd.to_numeric(df["real_confirmed_ratio"], errors="coerce").fillna(0.0)

    per_band: dict[str, dict[str, float | int | str]] = {}
    recommended_rates: dict[str, float] = {}
    for band in BANDS:
        band_df = df.loc[df["band"] == band].copy()
        total_bets = int(band_df["n_bets"].sum()) if not band_df.empty else 0
        used_rows = int((band_df["n_bets"] > 0).sum()) if not band_df.empty else 0
        weighted_impact = 0.0
        weighted_real_confirmed_ratio = 0.0
        if total_bets > 0:
            weighted_impact = float((band_df["slippage_impact_band"] * band_df["n_bets"]).sum() / total_bets)
            weighted_real_confirmed_ratio = float(
                (band_df["real_confirmed_ratio"] * band_df["n_bets"]).sum() / total_bets
            )

        base = float(base_rates[band])
        if total_bets < int(args.min_bets_per_band):
            rec = base
            decision = "keep_base_insufficient_bets"
        elif weighted_real_confirmed_ratio < float(args.min_real_confirmed_ratio):
            rec = base
            decision = "keep_base_low_real_confirmed_ratio"
        else:
            rec_raw = base + float(args.impact_to_rate_coef) * weighted_impact
            rec = float(min(float(args.rate_max), max(float(args.rate_min), rec_raw)))
            decision = "updated_from_impact"

        recommended_rates[band] = rec
        per_band[band] = {
            "base_rate": base,
            "recommended_rate": rec,
            "total_bets": total_bets,
            "rows_with_bets": used_rows,
            "weighted_slippage_impact_band": weighted_impact,
            "weighted_real_confirmed_ratio": weighted_real_confirmed_ratio,
            "decision": decision,
        }

    output = {
        "generated_at": datetime.now(UTC).isoformat(),
        "audit_path": str(audit_path),
        "parameters": {
            "min_bets_per_band": int(args.min_bets_per_band),
            "min_real_confirmed_ratio": float(args.min_real_confirmed_ratio),
            "impact_to_rate_coef": float(args.impact_to_rate_coef),
            "rate_min": float(args.rate_min),
            "rate_max": float(args.rate_max),
        },
        "recommended_rates": recommended_rates,
        "per_band": per_band,
    }

    out_path = Path(args.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("帯域別スリッページ率の暫定推奨を出力", output_path=str(out_path), recommended_rates=recommended_rates)


if __name__ == "__main__":
    main()
