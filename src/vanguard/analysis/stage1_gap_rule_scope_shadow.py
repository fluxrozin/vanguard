"""GAP-RULE-1: 差ゲートの適用範囲影(閾値数値は据え置き)."""

from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from vanguard.analysis.stage1_gap_body_dual_kpi_lgbm_cap import _roi_dual_verdict
from vanguard.analysis.stage1_gap_body_temp_roi_shadow import _sum_metrics

logger = structlog.get_logger()

APPROACH = "stage1_gap_rule_scope_shadow"
DEFAULT_OUT_ROOT = Path("artifacts/monitoring/stage1_gap_rule_scope_shadow_20260815")
DEFAULT_PORTFOLIO_CONFIG = Path(
    "artifacts/portfolio_opt/shadow_gap_rule_scope_20260815/best_portfolio_config_gap_scope_win.toml"
)
PROD_PORTFOLIO_CONFIG = Path("artifacts/portfolio_opt/best_portfolio_config.toml")
MVP_WEEKLY = Path("artifacts/monitoring/mvp_weekly")
DEFAULT_VARIANT = "shadow_gap_scope_win"


def run_gap_rule_scope_shadow(
    *,
    out_root: Path = DEFAULT_OUT_ROOT,
    week_labels: tuple[str, ...] = ("2026w30", "2026w31", "2026w32"),
    portfolio_config_path: Path = DEFAULT_PORTFOLIO_CONFIG,
    variant_label: str = DEFAULT_VARIANT,
    scope_bet_types: list[str] | None = None,
    work_package: str = "GR-C1",
) -> dict[str, Any]:
    """本番閾値のまま、差ゲートの券種スコープを変えた影監査を回す."""
    out_root.mkdir(parents=True, exist_ok=True)
    if not portfolio_config_path.is_file():
        msg = f"影 TOML が無い: {portfolio_config_path}"
        raise FileNotFoundError(msg)
    scope = scope_bet_types if scope_bet_types is not None else ["win"]

    week_results: dict[str, Any] = {}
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
            str(portfolio_config_path),
            "--variant-label",
            variant_label,
            "--no-sync-run-meta",
        ]
        logger.info("gap_rule_scope_audit_start", week_label=week_label, variant=variant_label)
        subprocess.run(cmd, check=True)
        metrics_path = MVP_WEEKLY / f"{week_label}_{variant_label}_metrics_by_bet_type.json"
        shadow_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        (out_root / metrics_path.name).write_text(
            json.dumps(shadow_metrics, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        primary_path = MVP_WEEKLY / f"{week_label}_metrics_by_bet_type.json"
        primary_metrics = json.loads(primary_path.read_text(encoding="utf-8"))
        week_results[week_label] = {
            "primary": _sum_metrics(primary_metrics),
            "shadow": _sum_metrics(shadow_metrics),
        }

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

    aggregate = {"primary": _agg("primary"), "shadow": _agg("shadow")}
    aggregate["delta_roi"] = aggregate["shadow"]["roi"] - aggregate["primary"]["roi"]
    aggregate["delta_n_bets"] = aggregate["shadow"]["n_bets"] - aggregate["primary"]["n_bets"]
    roi_verdict = _roi_dual_verdict(weeks=week_results, aggregate=aggregate)

    more_bets = float(aggregate["shadow"]["n_bets"]) > float(aggregate["primary"]["n_bets"])
    dual_decision = "conditional_go" if bool(roi_verdict.get("roi_pass")) and more_bets else "no_go"

    result = {
        "generated_at": datetime.now(UTC).isoformat(),
        "approach": APPROACH,
        "lane_id": "GAP-RULE-1",
        "work_package": work_package,
        "variant_label": variant_label,
        "rule": {
            "min_confidence_gap_numeric_unchanged": True,
            "production_threshold_source": str(PROD_PORTFOLIO_CONFIG),
            "confidence_gap_applies_to_bet_types": scope,
            "note": "差不足でもスコープ外券種は候補に残す。閾値 ≈0.10 は下げない。",
        },
        "portfolio_config_path": str(portfolio_config_path),
        "weeks": week_results,
        "aggregate": aggregate,
        "roi_verdict": roi_verdict,
        "more_bets_than_primary": more_bets,
        "dual_decision": dual_decision,
        "production_toml_auto_apply": False,
        "threshold_relaxation": False,
    }
    out_name = f"gap_rule_scope_result_{work_package.lower()}.json"
    (out_root / out_name).write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    # 互換: C1 は従来ファイル名も残す
    if work_package == "GR-C1":
        (out_root / "gap_rule_scope_result.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2, default=str) + "\n",
            encoding="utf-8",
        )
    logger.info(
        "gap_rule_scope_complete",
        work_package=work_package,
        dual_decision=dual_decision,
        roi_pass=roi_verdict.get("roi_pass"),
        more_bets=more_bets,
    )
    return result
