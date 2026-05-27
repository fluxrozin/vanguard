"""Gate 2 前の Doctrine 層 B リハーサル (Plan §4.7 / runbook §0.8.2).

P3 (kl_filter_enabled) と P6 (race_type_filter_enabled) の Shadow replay を
w06-w14 標準レンジで実行する。本番 progress.json は更新しない。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

logger = structlog.get_logger()

DEFAULT_PROD_TOML = Path("configs/portfolio/budget_profile_5000_180000.toml")
DEFAULT_P3_SHADOW_TOML = Path("configs/portfolio/budget_profile_5000_180000_shadow_kl.toml")
DEFAULT_P6_SHADOW_TOML = Path("configs/portfolio/budget_profile_5000_180000_shadow_race_type_filter.toml")
DEFAULT_META_FALLBACK = Path("artifacts/portfolio_opt/soft_20260525/run_meta.json")
MVP_WEEKLY_DIR = Path("artifacts/monitoring/mvp_weekly")

# runbook §0.8.1 標準レンジ w06-w14
STRATA: dict[str, list[str]] = {
    "early": ["2026w06", "2026w07", "2026w08"],
    "gap": ["2026w09", "2026w14"],
    "mid": ["2026w10", "2026w11", "2026w12", "2026w13"],
}

MID4_WEEKS = ("2026w10", "2026w11", "2026w12", "2026w13")
N_BETS_GATE_MIN = 150


@dataclass(frozen=True)
class WeekRunResult:
    week_label: str
    variant: str
    status: str
    run_meta_path: str
    metrics_path: str | None
    portfolio_bets_path: str | None
    n_bets: int
    total_bet: float
    signed_kl_distribution: dict[str, int]
    skip_race_count: int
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


def _summarize_signed_kl(portfolio_bets_path: Path) -> dict[str, int]:
    from vanguard.analysis.doctrine_alignment import compute_signed_kl_distribution

    if not portfolio_bets_path.is_file():
        return {
            "cell_a_plus_count": 0,
            "cell_a_minus_skip_count": 0,
            "cell_b_plus_buy_count": 0,
            "cell_b_minus_fade_count": 0,
            "cell_c_plus_dream_count": 0,
            "cell_c_minus_spurious_count": 0,
        }
    df = pd.read_csv(portfolio_bets_path)
    dist = compute_signed_kl_distribution(df)
    return {str(k): int(v) if isinstance(v, (int, float)) else 0 for k, v in dist.items()}


def _summarize_skip_races(*, run_meta_path: Path) -> int:
    """race_decision.csv から race_type_skip NO_BET 件数を数える."""
    race_decision = run_meta_path.parent / "race_decision.csv"
    if not race_decision.is_file():
        return 0
    df = pd.read_csv(race_decision)
    if df.empty or "no_bet_reason" not in df.columns:
        return 0
    return int((df["no_bet_reason"].astype(str) == "race_type_skip").sum())


def _artifact_paths(*, week_label: str, variant_label: str) -> tuple[Path, Path]:
    suffix = "" if variant_label == "primary" else f"_{variant_label}"
    metrics_path = MVP_WEEKLY_DIR / f"{week_label}{suffix}_metrics_by_bet_type.json"
    bets_path = MVP_WEEKLY_DIR / f"{week_label}{suffix}_portfolio_bets.csv"
    return metrics_path, bets_path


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
    metrics_path, bets_path = _artifact_paths(week_label=week_label, variant_label=variant_label)
    if result.returncode != 0:
        combined = f"{result.stdout}\n{result.stderr}".strip()
        return WeekRunResult(
            week_label=week_label,
            variant=variant_label,
            status="FAIL",
            run_meta_path=str(run_meta_path),
            metrics_path=str(metrics_path) if metrics_path.is_file() else None,
            portfolio_bets_path=str(bets_path) if bets_path.is_file() else None,
            n_bets=0,
            total_bet=0.0,
            signed_kl_distribution={},
            skip_race_count=0,
            error=combined[-2000:],
        )
    if not metrics_path.is_file():
        return WeekRunResult(
            week_label=week_label,
            variant=variant_label,
            status="FAIL",
            run_meta_path=str(run_meta_path),
            metrics_path=None,
            portfolio_bets_path=str(bets_path) if bets_path.is_file() else None,
            n_bets=0,
            total_bet=0.0,
            signed_kl_distribution={},
            skip_race_count=0,
            error="metrics_by_bet_type.json が生成されなかった",
        )
    n_bets, total_bet = _summarize_metrics(metrics_path)
    return WeekRunResult(
        week_label=week_label,
        variant=variant_label,
        status="PASS",
        run_meta_path=str(run_meta_path),
        metrics_path=str(metrics_path),
        portfolio_bets_path=str(bets_path) if bets_path.is_file() else None,
        n_bets=n_bets,
        total_bet=total_bet,
        signed_kl_distribution=_summarize_signed_kl(bets_path),
        skip_race_count=_summarize_skip_races(run_meta_path=run_meta_path),
    )


def _evaluate_p3_diff(*, prod: WeekRunResult, p3: WeekRunResult) -> dict[str, Any]:
    n_bets_delta = prod.n_bets - p3.n_bets
    skl = p3.signed_kl_distribution
    return {
        "prod_n_bets": prod.n_bets,
        "p3_n_bets": p3.n_bets,
        "n_bets_delta": n_bets_delta,
        "cell_a_minus_skip": skl.get("cell_a_minus_skip_count", 0),
        "cell_c_minus_spurious": skl.get("cell_c_minus_spurious_count", 0),
        "cell_b_plus_buy": skl.get("cell_b_plus_buy_count", 0),
        "pass": p3.status == "PASS" and prod.status == "PASS" and n_bets_delta >= 0,
    }


def _evaluate_p6_diff(*, prod: WeekRunResult, p6: WeekRunResult) -> dict[str, Any]:
    """週次 diff。採用ゲート n_bets>=150 は mid4 合計で評価する (単週は gate1 と同様 62 件等あり得る)。"""
    n_bets_delta = prod.n_bets - p6.n_bets
    return {
        "prod_n_bets": prod.n_bets,
        "p6_n_bets": p6.n_bets,
        "n_bets_delta": n_bets_delta,
        "skip_race_count": p6.skip_race_count,
        "pass": p6.status == "PASS" and prod.status == "PASS" and n_bets_delta >= 0,
    }


def run_rehearsal(
    *,
    rehearsal_id: str,
    strata: dict[str, list[str]],
    prod_toml: Path,
    p3_shadow_toml: Path,
    p6_shadow_toml: Path,
    meta_fallback: Path,
    output_root: Path,
) -> dict[str, Any]:
    output_root.mkdir(parents=True, exist_ok=True)
    prod_variant = f"gate2_{rehearsal_id}_prod"
    p3_variant = f"gate2_{rehearsal_id}_p3_kl"
    p6_variant = f"gate2_{rehearsal_id}_p6_race_type"
    summary: dict[str, Any] = {
        "rehearsal_id": rehearsal_id,
        "generated_at": datetime.now(tz=UTC).isoformat(),
        "layer": "B",
        "prod_portfolio_toml": str(prod_toml),
        "p3_shadow_toml": str(p3_shadow_toml),
        "p6_shadow_toml": str(p6_shadow_toml),
        "variants": {"prod": prod_variant, "p3_kl": p3_variant, "p6_race_type": p6_variant},
        "strata": {},
        "p3_mid4_shadow": {"weeks": [], "pass": False},
        "p6_mid4_shadow": {"weeks": [], "pass": False},
    }

    p3_mid4_results: list[dict[str, Any]] = []
    p6_mid4_results: list[dict[str, Any]] = []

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
            p3_result = _run_week_variant(
                week_label=week_label,
                run_meta_path=run_meta_path,
                portfolio_config_path=p3_shadow_toml,
                variant_label=p3_variant,
            )
            p6_result = _run_week_variant(
                week_label=week_label,
                run_meta_path=run_meta_path,
                portfolio_config_path=p6_shadow_toml,
                variant_label=p6_variant,
            )
            week_ok = all(r.status == "PASS" for r in (prod_result, p3_result, p6_result))
            p3_diff = _evaluate_p3_diff(prod=prod_result, p3=p3_result)
            p6_diff = _evaluate_p6_diff(prod=prod_result, p6=p6_result)
            week_payload: dict[str, Any] = {
                "week_label": week_label,
                "run_meta_path": str(run_meta_path),
                "prod": prod_result.__dict__,
                "p3_shadow": p3_result.__dict__,
                "p6_shadow": p6_result.__dict__,
                "p3_diff": p3_diff,
                "p6_diff": p6_diff,
                "status": "PASS" if week_ok else "FAIL",
            }
            stratum_results.append(week_payload)
            if week_label in MID4_WEEKS:
                p3_mid4_results.append({"week_label": week_label, **p3_diff})
                p6_mid4_results.append({"week_label": week_label, **p6_diff})

        summary["strata"][stratum_name] = {
            "week_labels": week_labels,
            "weeks": stratum_results,
            "status": "PASS" if all(w["status"] == "PASS" for w in stratum_results) else "FAIL",
        }

    p3_mid4_pass = len(p3_mid4_results) >= len(MID4_WEEKS) and all(w.get("pass") for w in p3_mid4_results)
    p6_prod_total = sum(int(w.get("prod_n_bets", 0)) for w in p6_mid4_results)
    p6_shadow_total = sum(int(w.get("p6_n_bets", 0)) for w in p6_mid4_results)
    p6_mid4_pass = (
        len(p6_mid4_results) >= len(MID4_WEEKS)
        and all(w.get("pass") for w in p6_mid4_results)
        and p6_shadow_total >= N_BETS_GATE_MIN
        and p6_shadow_total >= p6_prod_total
    )
    summary["p3_mid4_shadow"] = {"weeks": p3_mid4_results, "pass": p3_mid4_pass}
    summary["p6_mid4_shadow"] = {
        "weeks": p6_mid4_results,
        "pass": p6_mid4_pass,
        "prod_n_bets_total": p6_prod_total,
        "p6_n_bets_total": p6_shadow_total,
        "n_bets_gate_min": N_BETS_GATE_MIN,
    }
    summary["status"] = (
        "PASS"
        if all(s["status"] == "PASS" for s in summary["strata"].values()) and p3_mid4_pass and p6_mid4_pass
        else "FAIL"
    )
    return summary


def _write_summary(*, summary: dict[str, Any], output_root: Path, rehearsal_id: str) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    summary_path = output_root / f"gate2_rehearsal_{rehearsal_id}.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("リハーサル集計を出力", path=str(summary_path), status=summary["status"])


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gate 2 前 Doctrine 層 B リハーサルを実行する")
    parser.add_argument(
        "--rehearsal-id",
        default=datetime.now(tz=UTC).strftime("%Y%m%d"),
        help="実行 ID (variant ラベルと出力ファイル名に使用)",
    )
    parser.add_argument(
        "--strata",
        default="early,gap,mid",
        help="実行するストラタ (カンマ区切り: early,gap,mid)",
    )
    parser.add_argument("--prod-toml", type=Path, default=DEFAULT_PROD_TOML)
    parser.add_argument("--p3-shadow-toml", type=Path, default=DEFAULT_P3_SHADOW_TOML)
    parser.add_argument("--p6-shadow-toml", type=Path, default=DEFAULT_P6_SHADOW_TOML)
    parser.add_argument("--meta-fallback", type=Path, default=DEFAULT_META_FALLBACK)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=None,
        help="集計 JSON の出力先 (既定: artifacts/portfolio_sim_shadow/gate2_rehearsal_<id>)",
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
    output_root = args.output_root or Path(f"artifacts/portfolio_sim_shadow/gate2_rehearsal_{rehearsal_id}")
    summary = run_rehearsal(
        rehearsal_id=rehearsal_id,
        strata=strata,
        prod_toml=args.prod_toml,
        p3_shadow_toml=args.p3_shadow_toml,
        p6_shadow_toml=args.p6_shadow_toml,
        meta_fallback=args.meta_fallback,
        output_root=output_root,
    )
    _write_summary(summary=summary, output_root=output_root, rehearsal_id=rehearsal_id)
    print(json.dumps({"status": summary["status"], "output_root": str(output_root)}, ensure_ascii=False))  # noqa: T201
    if summary["status"] != "PASS":
        sys.exit(1)


if __name__ == "__main__":
    main()
