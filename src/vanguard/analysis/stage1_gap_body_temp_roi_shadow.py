"""GAP-BODY-1 GB-ROI: 温度尖鋭化後の週次ポートフォリオ影監査."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from vanguard.analysis.stage1_gap_body_temp_sharpen_shadow import sharpen_win_probs_temperature

logger = structlog.get_logger()

APPROACH = "stage1_gap_body_temp_roi_shadow"
DEFAULT_OUT_ROOT = Path("artifacts/monitoring/stage1_gap_body_temp_roi_shadow_20260815")
DEFAULT_PORTFOLIO_CONFIG = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
MVP_WEEKLY = Path("artifacts/monitoring/mvp_weekly")


def apply_temperature_to_predictions(
    pred_df: pd.DataFrame,
    *,
    temperature: float,
    proba_col: str = "pred_proba",
) -> pd.DataFrame:
    """レース内で pred_proba に温度尖鋭化を適用する."""
    out = pred_df.copy()
    if proba_col not in out.columns or "race_id" not in out.columns or "horse_number" not in out.columns:
        msg = "予測 CSV に race_id / horse_number / pred_proba が必要"
        raise ValueError(msg)

    new_proba = out[proba_col].astype(float).copy()
    for _, race_df in out.groupby(out["race_id"].astype(str), sort=False):
        probs: dict[int, float] = {}
        for _idx, hn_raw, p_raw in zip(
            race_df.index,
            pd.to_numeric(race_df["horse_number"], errors="coerce"),
            pd.to_numeric(race_df[proba_col], errors="coerce"),
            strict=True,
        ):
            if pd.isna(hn_raw) or pd.isna(p_raw):
                continue
            probs[int(hn_raw)] = float(p_raw)
        sharp = sharpen_win_probs_temperature(probs, temperature=temperature)
        for idx, hn_raw in zip(
            race_df.index,
            pd.to_numeric(race_df["horse_number"], errors="coerce"),
            strict=True,
        ):
            if pd.isna(hn_raw):
                continue
            hn = int(hn_raw)
            if hn in sharp:
                new_proba.loc[idx] = sharp[hn]
    out[proba_col] = new_proba
    return out


def _sum_metrics(metrics: dict[str, Any]) -> dict[str, float]:
    total_bet = 0.0
    total_return = 0.0
    n_bets = 0
    for block in metrics.values():
        if not isinstance(block, dict):
            continue
        total_bet += float(block.get("total_bet") or 0.0)
        total_return += float(block.get("total_return") or 0.0)
        n_bets += int(block.get("n_bets") or 0)
    roi = (total_return / total_bet) if total_bet > 0 else 0.0
    return {
        "n_bets": float(n_bets),
        "total_bet": total_bet,
        "total_return": total_return,
        "roi": roi,
    }


def _load_primary_metrics(week_label: str) -> dict[str, Any]:
    path = MVP_WEEKLY / f"{week_label}_metrics_by_bet_type.json"
    return json.loads(path.read_text(encoding="utf-8"))


def run_temp_roi_shadow(
    *,
    out_root: Path = DEFAULT_OUT_ROOT,
    week_labels: tuple[str, ...] = ("2026w30", "2026w31", "2026w32"),
    temperature: float = 0.80,
    portfolio_config_path: Path = DEFAULT_PORTFOLIO_CONFIG,
) -> dict[str, Any]:
    """温度適用予測で週次監査を影実行し、本番指標と比較する."""
    out_root.mkdir(parents=True, exist_ok=True)
    variant = f"shadow_temp{temperature:.2f}".replace(".", "p")
    week_results: dict[str, Any] = {}

    for week_label in week_labels:
        src = MVP_WEEKLY / f"{week_label}_predictions_meta_week.csv"
        if not src.is_file():
            msg = f"予測 CSV が無い: {src}"
            raise FileNotFoundError(msg)
        week_json = json.loads((MVP_WEEKLY / f"{week_label}.json").read_text(encoding="utf-8"))
        run_meta_path = Path(str(week_json["run_meta_path"]))
        if not run_meta_path.is_file():
            msg = f"run_meta が無い: {run_meta_path}"
            raise FileNotFoundError(msg)

        pred = pd.read_csv(src)
        sharp = apply_temperature_to_predictions(pred, temperature=temperature)
        pred_out = out_root / f"{week_label}_predictions_temp{temperature:.2f}.csv"
        sharp.to_csv(pred_out, index=False)

        cmd = [
            "uv",
            "run",
            "task",
            "analysis:rerun-portfolio-audit-week",
            "--",
            "--week-label",
            week_label,
            "--run-meta-path",
            str(run_meta_path),
            "--predictions-week-path",
            str(pred_out),
            "--portfolio-config-path",
            str(portfolio_config_path),
            "--variant-label",
            variant,
            "--no-sync-run-meta",
        ]
        logger.info("temp_roi_shadow_audit_start", week_label=week_label, temperature=temperature)
        subprocess.run(cmd, check=True)

        metrics_path = MVP_WEEKLY / f"{week_label}_{variant}_metrics_by_bet_type.json"
        if not metrics_path.is_file():
            msg = f"影 metrics が無い: {metrics_path}"
            raise FileNotFoundError(msg)
        # 影成果物を out_root にもコピー
        shadow_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        (out_root / metrics_path.name).write_text(
            json.dumps(shadow_metrics, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        primary_metrics = _load_primary_metrics(week_label)
        week_results[week_label] = {
            "predictions_path": str(pred_out),
            "shadow_metrics_path": str(metrics_path),
            "primary": _sum_metrics(primary_metrics),
            "shadow": _sum_metrics(shadow_metrics),
            "primary_week_json": {
                "n_bets": week_json.get("n_bets"),
                "roi_proxy_corrected": week_json.get("roi_proxy_corrected"),
                "no_bet_rate": week_json.get("no_bet_rate"),
            },
        }

    # 合算
    def _agg(side: str) -> dict[str, float]:
        bet = sum(float(week_results[w][side]["total_bet"]) for w in week_labels)
        ret = sum(float(week_results[w][side]["total_return"]) for w in week_labels)
        nb = sum(float(week_results[w][side]["n_bets"]) for w in week_labels)
        return {
            "n_bets": nb,
            "total_bet": bet,
            "total_return": ret,
            "roi": (ret / bet) if bet > 0 else 0.0,
        }

    primary_all = _agg("primary")
    shadow_all = _agg("shadow")
    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "lane_id": "GAP-BODY-1",
        "work_package": "GB-ROI",
        "temperature": temperature,
        "variant_label": variant,
        "week_labels": list(week_labels),
        "portfolio_config_path": str(portfolio_config_path),
        "weeks": week_results,
        "aggregate": {
            "primary": primary_all,
            "shadow": shadow_all,
            "delta_roi": shadow_all["roi"] - primary_all["roi"],
            "delta_n_bets": shadow_all["n_bets"] - primary_all["n_bets"],
            "delta_total_bet": shadow_all["total_bet"] - primary_all["total_bet"],
        },
        "production_toml_auto_apply": False,
        "temperature_prod_enable": False,
        "threshold_relaxation": False,
    }
    (out_root / "temp_roi_shadow_result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info(
        "temp_roi_shadow_complete",
        temperature=temperature,
        primary_roi=primary_all["roi"],
        shadow_roi=shadow_all["roi"],
        delta_roi=result["aggregate"]["delta_roi"],
    )
    return result
