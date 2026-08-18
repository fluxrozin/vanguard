"""AUD-26: Operator UI 本線 3 戦術の週次ベット/ROI 影集計."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog
import tomli_w

from vanguard.analysis.portfolio_simulator import PortfolioParams, load_params_from_toml
from vanguard.analysis.stage1_gap_body_temp_roi_shadow import _sum_metrics
from vanguard.models.prediction import ProRaceTactic
from vanguard.services.prediction_service import _apply_pro_race_tactic_preset

logger = structlog.get_logger()

APPROACH = "aud26_tactic_weekly_kpi"
DEFAULT_OUT_ROOT = Path("artifacts/monitoring/aud26_tactic_weekly_kpi_20260815")
DEFAULT_BASE_TOML = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
MVP_WEEKLY = Path("artifacts/monitoring/mvp_weekly")

# Operator UI 本線 3 択 (webui-guide / pro-race-tactic.ts)
UI_TACTICS: tuple[tuple[ProRaceTactic, str], ...] = (
    ("standard", "標準"),
    ("focus", "利益最大"),
    ("defensive", "別券種"),
)


def _params_to_toml_dict(params: PortfolioParams) -> dict[str, Any]:
    raw = params.model_dump(mode="python")

    def _normalize(obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: _normalize(v) for k, v in obj.items() if v is not None}
        if isinstance(obj, set):
            return sorted(str(x) for x in obj)
        if isinstance(obj, list):
            return [_normalize(v) for v in obj]
        if isinstance(obj, (str, int, float, bool)):
            return obj
        # Path 等は文字列化
        return str(obj)

    return _normalize(raw)


def write_tactic_shadow_toml(
    *,
    base_toml: Path,
    tactic: ProRaceTactic,
    out_path: Path,
) -> Path:
    """本番 base TOML に戦術プリセットを重ねた影 TOML を書く."""
    base = load_params_from_toml(base_toml)
    merged = _apply_pro_race_tactic_preset(params=base, pro_race_tactic=tactic)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        f"# shadow only — AUD-26 tactic KPI\n"
        f"# tactic={tactic}\n"
        f"# base={base_toml}\n"
        f"# production_toml_auto_apply: false\n"
    )
    body = tomli_w.dumps(_params_to_toml_dict(merged))
    out_path.write_text(header + body, encoding="utf-8")
    return out_path


def run_aud26_tactic_weekly_kpi(
    *,
    out_root: Path = DEFAULT_OUT_ROOT,
    week_labels: tuple[str, ...] = ("2026w30", "2026w31", "2026w32"),
    base_toml: Path = DEFAULT_BASE_TOML,
    tactics: tuple[tuple[ProRaceTactic, str], ...] = UI_TACTICS,
) -> dict[str, Any]:
    """週次予測を固定し、UI 3 戦術でポートフォリオ監査を影実行する."""
    out_root.mkdir(parents=True, exist_ok=True)
    if not base_toml.is_file():
        msg = f"base TOML が無い: {base_toml}"
        raise FileNotFoundError(msg)

    by_tactic: dict[str, Any] = {}
    for tactic_key, tactic_label in tactics:
        variant = f"shadow_aud26_{tactic_key}"
        toml_path = out_root / f"portfolio_{tactic_key}.toml"
        write_tactic_shadow_toml(base_toml=base_toml, tactic=tactic_key, out_path=toml_path)
        week_blocks: dict[str, Any] = {}
        for week_label in week_labels:
            week_json = json.loads((MVP_WEEKLY / f"{week_label}.json").read_text(encoding="utf-8"))
            run_meta_path = Path(str(week_json["run_meta_path"]))
            pred_path = MVP_WEEKLY / f"{week_label}_predictions_meta_week.csv"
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
                str(pred_path),
                "--portfolio-config-path",
                str(toml_path),
                "--variant-label",
                variant,
                "--no-sync-run-meta",
            ]
            logger.info("aud26_tactic_audit", week_label=week_label, tactic=tactic_key)
            subprocess.run(cmd, check=True)
            metrics_path = MVP_WEEKLY / f"{week_label}_{variant}_metrics_by_bet_type.json"
            metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
            (out_root / metrics_path.name).write_text(
                json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            week_blocks[week_label] = _sum_metrics(metrics)

        bet = sum(float(week_blocks[w]["total_bet"]) for w in week_labels)
        ret = sum(float(week_blocks[w]["total_return"]) for w in week_labels)
        nb = sum(float(week_blocks[w]["n_bets"]) for w in week_labels)
        by_tactic[tactic_key] = {
            "label": tactic_label,
            "weeks": week_blocks,
            "aggregate": {
                "n_bets": nb,
                "total_bet": bet,
                "total_return": ret,
                "roi": (ret / bet) if bet > 0 else 0.0,
            },
        }

    # 本番 (primary) 合算
    primary_weeks: dict[str, Any] = {}
    for week_label in week_labels:
        primary_path = MVP_WEEKLY / f"{week_label}_metrics_by_bet_type.json"
        primary_weeks[week_label] = _sum_metrics(json.loads(primary_path.read_text(encoding="utf-8")))
    p_bet = sum(float(primary_weeks[w]["total_bet"]) for w in week_labels)
    p_ret = sum(float(primary_weeks[w]["total_return"]) for w in week_labels)
    p_nb = sum(float(primary_weeks[w]["n_bets"]) for w in week_labels)

    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "lane_id": "AUD-26",
        "note": (
            "週次予測 CSV を固定し、Operator UI 本線 3 戦術の PortfolioParams を重ねた影監査。"
            "単体レース UI の完全再現ではない。本番 TOML 非反映。"
        ),
        "week_labels": list(week_labels),
        "base_toml": str(base_toml),
        "primary_aggregate": {
            "n_bets": p_nb,
            "total_bet": p_bet,
            "total_return": p_ret,
            "roi": (p_ret / p_bet) if p_bet > 0 else 0.0,
            "weeks": primary_weeks,
        },
        "by_tactic": by_tactic,
        "production_toml_auto_apply": False,
    }
    (out_root / "aud26_tactic_weekly_kpi.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    logger.info("aud26_tactic_weekly_kpi_complete", tactics=list(by_tactic.keys()))
    return result
