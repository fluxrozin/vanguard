"""Gate 1 前の Doctrine 層 B リハーサル (Plan §4.7 / runbook §0.8)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pandas as pd
import structlog

logger = structlog.get_logger()

DEFAULT_PROD_TOML = Path("configs/portfolio/budget_profile_5000_180000.toml")
DEFAULT_SHADOW_TOML = Path("configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml")
DEFAULT_META_FALLBACK = Path(
    "artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260522-011552/run_meta.json"
)
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")

STRATA: dict[str, list[str]] = {
    "early": ["2026w06", "2026w07", "2026w08"],
    "gap": ["2026w09", "2026w14"],
    "mid": ["2026w10", "2026w11", "2026w12", "2026w13"],
    "late": ["2026w18", "2026w19", "2026w20"],
}


@dataclass(frozen=True)
class WeekRunResult:
    week_label: str
    variant: str
    status: str
    run_meta_path: str
    metrics_path: str | None
    halt_precheck_path: str | None
    portfolio_bets_path: str | None
    n_bets: int
    total_bet: float
    zone_share: dict[str, float]
    auto_halt_status: str
    error: str | None = None


def _resolve_run_meta_path(*, week_label: str, fallback: Path) -> Path:
    weekly_json = MVP_WEEKLY_DIR / f"{week_label}.json"
    if weekly_json.is_file():
        payload = json.loads(weekly_json.read_text(encoding="utf-8"))
        raw = str(payload.get("run_meta_path", "")).strip()
        if raw:
            candidate = Path(raw)
            if candidate.is_file():
                return candidate
            logger.warning("週次 JSON の run_meta が存在しない", week_label=week_label, path=str(candidate))
    if fallback.is_file():
        logger.info("run_meta フォールバックを使用", week_label=week_label, path=str(fallback))
        return fallback
    msg = f"run_meta を解決できない: week={week_label}"
    raise FileNotFoundError(msg)


def _predictions_week_path(*, week_label: str) -> Path:
    path = MVP_WEEKLY_DIR / f"{week_label}_predictions_meta_week.csv"
    if not path.is_file():
        msg = f"週次予測 CSV が存在しない: {path}"
        raise FileNotFoundError(msg)
    return path


def _run_portfolio_audit(
    *,
    week_label: str,
    run_meta_path: Path,
    portfolio_config_path: Path,
    variant_label: str,
) -> subprocess.CompletedProcess[str]:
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
        str(_predictions_week_path(week_label=week_label)),
        "--portfolio-config-path",
        str(portfolio_config_path),
        "--variant-label",
        variant_label,
        "--no-sync-run-meta",
    ]
    logger.info("portfolio-audit-only 実行", week_label=week_label, variant=variant_label)
    return subprocess.run(cmd, check=False, text=True, capture_output=True)


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _summarize_metrics(metrics_path: Path) -> tuple[int, float]:
    payload = _load_json(metrics_path)
    n_bets = 0
    total_bet = 0.0
    for value in payload.values():
        if not isinstance(value, dict):
            continue
        n_bets += int(value.get("n_bets", 0))
        total_bet += float(value.get("total_bet", 0.0))
    return n_bets, total_bet


def _summarize_zone_share(portfolio_bets_path: Path) -> dict[str, float]:
    from vanguard.analysis.portfolio_simulator import compute_zone_share

    if not portfolio_bets_path.is_file():
        return {"A": 0.0, "B": 0.0, "C": 0.0}
    df = pd.read_csv(portfolio_bets_path)
    if df.empty or "zone" not in df.columns:
        return {"A": 0.0, "B": 0.0, "C": 0.0}
    if "bet_amount" not in df.columns:
        df = df.assign(bet_amount=1.0)
    return compute_zone_share(df)


def _summarize_halt(halt_path: Path) -> str:
    if not halt_path.is_file():
        return "unknown"
    payload = _load_json(halt_path)
    return str(payload.get("status", "unknown"))


def _artifact_paths(*, week_label: str, variant_label: str) -> tuple[Path, Path, Path]:
    suffix = "" if variant_label == "primary" else f"_{variant_label}"
    metrics_path = MVP_WEEKLY_DIR / f"{week_label}{suffix}_metrics_by_bet_type.json"
    halt_path = MVP_WEEKLY_DIR / f"{week_label}{suffix}_auto_halt_precheck.json"
    bets_path = MVP_WEEKLY_DIR / f"{week_label}{suffix}_portfolio_bets.csv"
    return metrics_path, halt_path, bets_path


def _run_week_variant(
    *,
    week_label: str,
    run_meta_path: Path,
    portfolio_config_path: Path,
    variant_label: str,
) -> WeekRunResult:
    result = _run_portfolio_audit(
        week_label=week_label,
        run_meta_path=run_meta_path,
        portfolio_config_path=portfolio_config_path,
        variant_label=variant_label,
    )
    metrics_path, halt_path, bets_path = _artifact_paths(week_label=week_label, variant_label=variant_label)
    if result.returncode != 0:
        combined = f"{result.stdout}\n{result.stderr}".strip()
        return WeekRunResult(
            week_label=week_label,
            variant=variant_label,
            status="FAIL",
            run_meta_path=str(run_meta_path),
            metrics_path=str(metrics_path) if metrics_path.is_file() else None,
            halt_precheck_path=str(halt_path) if halt_path.is_file() else None,
            portfolio_bets_path=str(bets_path) if bets_path.is_file() else None,
            n_bets=0,
            total_bet=0.0,
            zone_share={"A": 0.0, "B": 0.0, "C": 0.0},
            auto_halt_status="unknown",
            error=combined[-2000:],
        )
    if not metrics_path.is_file():
        return WeekRunResult(
            week_label=week_label,
            variant=variant_label,
            status="FAIL",
            run_meta_path=str(run_meta_path),
            metrics_path=None,
            halt_precheck_path=str(halt_path) if halt_path.is_file() else None,
            portfolio_bets_path=str(bets_path) if bets_path.is_file() else None,
            n_bets=0,
            total_bet=0.0,
            zone_share={"A": 0.0, "B": 0.0, "C": 0.0},
            auto_halt_status=_summarize_halt(halt_path),
            error="metrics_by_bet_type.json が生成されなかった",
        )
    n_bets, total_bet = _summarize_metrics(metrics_path)
    return WeekRunResult(
        week_label=week_label,
        variant=variant_label,
        status="PASS",
        run_meta_path=str(run_meta_path),
        metrics_path=str(metrics_path),
        halt_precheck_path=str(halt_path) if halt_path.is_file() else None,
        portfolio_bets_path=str(bets_path) if bets_path.is_file() else None,
        n_bets=n_bets,
        total_bet=total_bet,
        zone_share=_summarize_zone_share(bets_path),
        auto_halt_status=_summarize_halt(halt_path),
    )


def _build_shadow_diff(*, prod: WeekRunResult, shadow: WeekRunResult) -> dict[str, Any]:
    from vanguard.analysis.doctrine_shadow_diff import build_staking_mode_shadow_diff

    return cast(
        dict[str, Any],
        build_staking_mode_shadow_diff(
            prod={
                "roi_proxy_corrected": 0.0,
                "max_drawdown": 0.0,
                "n_bets": prod.n_bets,
            },
            kelly_full={
                "roi_proxy_corrected": 0.0,
                "max_drawdown": 0.0,
                "n_bets": shadow.n_bets,
            },
        ),
    )


def run_rehearsal(
    *,
    rehearsal_id: str,
    strata: dict[str, list[str]],
    prod_toml: Path,
    shadow_toml: Path,
    meta_fallback: Path,
    output_root: Path,
) -> dict[str, Any]:
    output_root.mkdir(parents=True, exist_ok=True)
    prod_variant = f"rehearsal_{rehearsal_id}_prod"
    shadow_variant = f"rehearsal_{rehearsal_id}_shadow_kelly"
    summary: dict[str, Any] = {
        "rehearsal_id": rehearsal_id,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "layer": "B",
        "prod_portfolio_toml": str(prod_toml),
        "shadow_portfolio_toml": str(shadow_toml),
        "variants": {"prod": prod_variant, "shadow": shadow_variant},
        "strata": {},
    }

    for stratum_name, week_labels in strata.items():
        stratum_results: list[dict[str, Any]] = []
        for week_label in week_labels:
            run_meta_path = _resolve_run_meta_path(week_label=week_label, fallback=meta_fallback)
            prod_result = _run_week_variant(
                week_label=week_label,
                run_meta_path=run_meta_path,
                portfolio_config_path=prod_toml,
                variant_label=prod_variant,
            )
            shadow_result = _run_week_variant(
                week_label=week_label,
                run_meta_path=run_meta_path,
                portfolio_config_path=shadow_toml,
                variant_label=shadow_variant,
            )
            week_payload: dict[str, Any] = {
                "week_label": week_label,
                "run_meta_path": str(run_meta_path),
                "prod": prod_result.__dict__,
                "shadow": shadow_result.__dict__,
                "status": "PASS" if prod_result.status == "PASS" and shadow_result.status == "PASS" else "FAIL",
            }
            if prod_result.status == "PASS" and shadow_result.status == "PASS":
                week_payload["staking_mode_shadow_diff"] = _build_shadow_diff(prod=prod_result, shadow=shadow_result)
            stratum_results.append(week_payload)
        summary["strata"][stratum_name] = {
            "week_labels": week_labels,
            "weeks": stratum_results,
            "status": "PASS" if all(w["status"] == "PASS" for w in stratum_results) else "FAIL",
        }

    summary["status"] = "PASS" if all(s["status"] == "PASS" for s in summary["strata"].values()) else "FAIL"
    return summary


def _merge_summaries(*, existing: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = {
        **existing,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "strata": dict(existing.get("strata", {})),
    }
    for stratum_name, stratum in incoming.get("strata", {}).items():
        if stratum_name not in merged["strata"]:
            merged["strata"][stratum_name] = stratum
            continue
        target = merged["strata"][stratum_name]
        existing_labels = {week["week_label"] for week in target.get("weeks", [])}
        for week in stratum.get("weeks", []):
            if week["week_label"] in existing_labels:
                continue
            target.setdefault("weeks", []).append(week)
            target.setdefault("week_labels", []).append(week["week_label"])
        target["status"] = "PASS" if all(w["status"] == "PASS" for w in target.get("weeks", [])) else "FAIL"
    merged["status"] = "PASS" if all(s["status"] == "PASS" for s in merged["strata"].values()) else "FAIL"
    return merged


def _write_summary(*, summary: dict[str, Any], output_root: Path, rehearsal_id: str) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    summary_path = output_root / f"gate1_rehearsal_{rehearsal_id}.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("リハーサル集計を出力", path=str(summary_path), status=summary["status"])


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gate 1 前 Doctrine 層 B リハーサルを実行する")
    parser.add_argument(
        "--rehearsal-id",
        default=datetime.now(tz=UTC).strftime("%Y%m%d"),
        help="実行 ID (variant ラベルと出力ファイル名に使用)",
    )
    parser.add_argument(
        "--strata",
        default="early,mid,late",
        help="実行するストラタ (カンマ区切り: early,mid,late)",
    )
    parser.add_argument("--prod-toml", type=Path, default=DEFAULT_PROD_TOML)
    parser.add_argument("--shadow-toml", type=Path, default=DEFAULT_SHADOW_TOML)
    parser.add_argument("--meta-fallback", type=Path, default=DEFAULT_META_FALLBACK)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=None,
        help="集計 JSON の出力先 (既定: artifacts/portfolio_sim_shadow/gate1_rehearsal_<id>)",
    )
    parser.add_argument(
        "--merge-json",
        type=Path,
        default=None,
        help="既存 gate1_rehearsal JSON にストラタ結果をマージする",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    rehearsal_id = str(args.rehearsal_id).strip()
    selected = [s.strip() for s in str(args.strata).split(",") if s.strip()]
    unknown = [s for s in selected if s not in STRATA]
    if unknown:
        raise SystemExit(f"未知のストラタ: {unknown}")
    strata = {name: STRATA[name] for name in selected}
    output_root = args.output_root or Path(f"artifacts/portfolio_sim_shadow/gate1_rehearsal_{rehearsal_id}")
    summary = run_rehearsal(
        rehearsal_id=rehearsal_id,
        strata=strata,
        prod_toml=args.prod_toml,
        shadow_toml=args.shadow_toml,
        meta_fallback=args.meta_fallback,
        output_root=output_root,
    )
    if args.merge_json is not None:
        if not args.merge_json.is_file():
            raise SystemExit(f"merge 元 JSON が存在しない: {args.merge_json}")
        existing = _load_json(args.merge_json)
        summary = _merge_summaries(existing=existing, incoming=summary)
    _write_summary(summary=summary, output_root=output_root, rehearsal_id=rehearsal_id)
    print(json.dumps({"status": summary["status"], "output_root": str(output_root)}, ensure_ascii=False))  # noqa: T201
    if summary["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
