"""統合最適化候補の seed 頑健性検証.

指定した TOML 設定ファイルに対し、複数の seed で profitability_runner を実行し、
主要指標(ROI, selection_score, Sharpe, n_bets, max_drawdown)の安定性を評価する。

CV(変動係数)が 15% 以下であれば安定と判定する。
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import statistics
from datetime import datetime
from pathlib import Path

import structlog

from vanguard.analysis.profitability_runner import load_config
from vanguard.analysis.profitability_runner import run as run_profitability

logger = structlog.get_logger()

DEFAULT_SEEDS = [0, 7, 42, 123, 456]


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="seed 頑健性検証")
    parser.add_argument("--config", required=True, type=Path, help="検証対象の backtest TOML 設定ファイル")
    parser.add_argument(
        "--seeds",
        default=",".join(str(s) for s in DEFAULT_SEEDS),
        help="profitability_runner を実行する seed(カンマ区切り。空にすると実行のみスキップ)",
    )
    parser.add_argument(
        "--collect-from-existing-seeds",
        default="",
        help=(
            "再実行せず artifacts/backtest の最新 run から指標だけ取り込む seed(カンマ区切り)。"
            "例: PC 落ち後に 0,7,42 は済み・123,456 だけ走らせる場合は "
            "--seeds 123,456 --collect-from-existing-seeds 0,7,42"
        ),
    )
    parser.add_argument(
        "--backtest-root",
        type=Path,
        default=Path("artifacts/backtest"),
        help="profitability_runner の出力ルート(既定: artifacts/backtest)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/robustness"),
        help="検証結果の出力ディレクトリ",
    )
    return parser.parse_args()


def _parse_seeds(raw: str) -> list[int]:
    return [int(s.strip()) for s in raw.split(",") if s.strip()]


def _create_seed_config(base_config_path: Path, seed: int, output_dir: Path) -> Path:
    """ベース設定の seed と name を差し替えた一時 TOML を生成する."""
    content = base_config_path.read_text(encoding="utf-8")

    content = re.sub(r"^(seed\s*=\s*)\d+", rf"\g<1>{seed}", content, flags=re.MULTILINE)
    content = re.sub(
        r'^(name\s*=\s*)"([^"]*)"',
        rf'\1"\2_seed{seed}"',
        content,
        count=1,
        flags=re.MULTILINE,
    )

    seed_config_path = output_dir / f"config_seed{seed}.toml"
    seed_config_path.write_text(content, encoding="utf-8")
    return seed_config_path


def _extract_best_scenario(run_dir: Path) -> dict[str, float | int | str]:
    """run_meta.json と scenario_summary.csv から best シナリオの指標を抽出する."""
    run_meta_path = run_dir / "run_meta.json"
    scenario_path = run_dir / "scenario_summary.csv"

    result: dict[str, float | int | str] = {}

    if run_meta_path.exists():
        meta = json.loads(run_meta_path.read_text(encoding="utf-8"))
        result["decision"] = meta.get("decision", "UNKNOWN")
        estimated_live_alpha = meta.get("estimated_live_alpha")
        break_even_alpha = meta.get("break_even_alpha")
        result["estimated_live_alpha"] = float(estimated_live_alpha) if estimated_live_alpha is not None else 0.0
        result["break_even_alpha"] = float(break_even_alpha) if break_even_alpha is not None else 0.0

    if scenario_path.exists():
        with scenario_path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            best_score = -999.0
            for row in reader:
                score = float(row.get("selection_score", -999))
                if score > best_score:
                    best_score = score
                    result["roi"] = float(row["roi"])
                    result["n_bets"] = int(row["n_bets"])
                    result["max_drawdown"] = float(row["max_drawdown"])
                    result["sharpe_ratio"] = float(row["sharpe_ratio"])
                    result["selection_score"] = score
                    result["ev_threshold"] = float(row["ev_threshold"])
                    result["slippage_rate"] = float(row["slippage_rate"])
                    result["hit_rate"] = float(row["hit_rate"])

    return result


def _find_latest_run_dir(base_output_root: Path, run_name: str) -> Path:
    """profitability_runner が生成する最新の実行ディレクトリを探す."""
    run_root = base_output_root / run_name
    if not run_root.exists():
        msg = f"実行ディレクトリが見つからない: {run_root}"
        raise FileNotFoundError(msg)
    candidates = sorted(p for p in run_root.iterdir() if p.is_dir())
    if not candidates:
        msg = f"実行ディレクトリが空である: {run_root}"
        raise FileNotFoundError(msg)
    return candidates[-1]


def _compute_cv(values: list[float]) -> float:
    """変動係数(CV)を計算する。平均が 0 に近い場合は inf を返す."""
    if len(values) < 2:
        return 0.0
    mean = statistics.mean(values)
    if abs(mean) < 1e-10:
        return float("inf")
    return statistics.stdev(values) / abs(mean)


def _summary_metric(summary: dict[str, object], group: str, key: str, *, default: float = 0.0) -> float:
    group_data = summary.get(group)
    if not isinstance(group_data, dict):
        return default
    group_data_map = {str(k): v for k, v in group_data.items()}
    value = group_data_map.get(key)
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            return default
    return default


def _write_detail_csv(detail_rows: list[dict[str, float | int | str]], detail_path: Path) -> None:
    if not detail_rows:
        return
    fieldnames = list(detail_rows[0].keys())
    for row in detail_rows[1:]:
        for k in row:
            if k not in fieldnames:
                fieldnames.append(k)
    with detail_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(detail_rows)


def _build_summary(
    ok_rows: list[dict[str, float | int | str]],
    *,
    config_path: Path,
    timestamp: str,
    seeds_run: list[int],
    seeds_collected: list[int],
) -> dict[str, object]:
    roi_values = [float(r["roi"]) for r in ok_rows]
    score_values = [float(r["selection_score"]) for r in ok_rows]
    sharpe_values = [float(r["sharpe_ratio"]) for r in ok_rows]
    nbets_values = [float(r["n_bets"]) for r in ok_rows]
    dd_values = [float(r["max_drawdown"]) for r in ok_rows]

    summary: dict[str, object] = {
        "config": str(config_path),
        "n_seeds": len(ok_rows),
        "seeds": [int(r["seed"]) for r in ok_rows],
        "seeds_run": seeds_run,
        "seeds_collected_from_existing": seeds_collected,
        "timestamp": timestamp,
        "roi": {
            "mean": statistics.mean(roi_values),
            "std": statistics.stdev(roi_values),
            "min": min(roi_values),
            "max": max(roi_values),
            "cv": _compute_cv(roi_values),
        },
        "selection_score": {
            "mean": statistics.mean(score_values),
            "std": statistics.stdev(score_values),
            "min": min(score_values),
            "max": max(score_values),
            "cv": _compute_cv(score_values),
        },
        "sharpe_ratio": {
            "mean": statistics.mean(sharpe_values),
            "std": statistics.stdev(sharpe_values),
            "min": min(sharpe_values),
            "max": max(sharpe_values),
            "cv": _compute_cv(sharpe_values),
        },
        "n_bets": {
            "mean": statistics.mean(nbets_values),
            "std": statistics.stdev(nbets_values),
            "min": min(nbets_values),
            "max": max(nbets_values),
            "cv": _compute_cv(nbets_values),
        },
        "max_drawdown": {
            "mean": statistics.mean(dd_values),
            "std": statistics.stdev(dd_values),
            "min": min(dd_values),
            "max": max(dd_values),
        },
    }

    roi_cv = _summary_metric(summary, "roi", "cv")
    score_cv = _summary_metric(summary, "selection_score", "cv")
    if roi_cv < 0.10 and score_cv < 0.10:
        summary["stability_verdict"] = "STABLE"
    elif roi_cv < 0.15 and score_cv < 0.15:
        summary["stability_verdict"] = "CAUTION"
    else:
        summary["stability_verdict"] = "UNSTABLE"

    return summary


def main() -> None:
    args = _parse_args()
    seeds_run = _parse_seeds(args.seeds)
    seeds_collect = _parse_seeds(args.collect_from_existing_seeds)
    backtest_root: Path = args.backtest_root

    overlap = set(seeds_run) & set(seeds_collect)
    if overlap:
        msg = f"--seeds と --collect-from-existing-seeds に同一 seed が含まれる: {sorted(overlap)}"
        raise ValueError(msg)

    all_seeds = sorted(set(seeds_run) | set(seeds_collect))
    if not all_seeds:
        msg = "--seeds と --collect-from-existing-seeds のいずれかに少なくとも 1 件の seed が必要である"
        raise ValueError(msg)

    config_path: Path = args.config
    output_dir: Path = args.output_dir
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    sweep_dir = output_dir / f"{config_path.stem}_{timestamp}"
    sweep_dir.mkdir(parents=True, exist_ok=True)

    logger.info(
        "seed 頑健性検証を開始",
        config=str(config_path),
        seeds_run=seeds_run,
        seeds_collect_from_existing=seeds_collect,
        all_seeds=all_seeds,
        output=str(sweep_dir),
        backtest_root=str(backtest_root),
    )

    detail_rows: list[dict[str, float | int | str]] = []

    for seed in all_seeds:
        seed_config = _create_seed_config(config_path, seed, sweep_dir)
        cfg = load_config(seed_config)
        run_name = cfg.run.name

        if seed in seeds_collect:
            logger.info("seed を既存 run から取り込み", seed=seed, run_name=run_name)
            try:
                run_dir = _find_latest_run_dir(backtest_root, run_name)
                metrics = _extract_best_scenario(run_dir)
                if "selection_score" not in metrics:
                    msg = "scenario_summary.csv から指標を取得できない"
                    raise ValueError(msg)
                metrics["seed"] = seed
                metrics["status"] = "OK"
                metrics["source"] = "existing"
                metrics["run_dir"] = str(run_dir)
                detail_rows.append(metrics)
                logger.info(
                    "seed 取り込み完了",
                    seed=seed,
                    roi=metrics.get("roi"),
                    selection_score=metrics.get("selection_score"),
                    run_dir=str(run_dir),
                )
            except Exception:
                logger.exception("seed の既存 run 取り込みに失敗", seed=seed)
                detail_rows.append({"seed": seed, "status": "FAILED", "source": "existing"})
            continue

        logger.info("seed 実行開始", seed=seed)
        try:
            run_profitability(seed_config, output_root=backtest_root)
        except Exception:
            logger.exception("seed 実行失敗", seed=seed)
            detail_rows.append({"seed": seed, "status": "FAILED", "source": "run"})
            continue

        run_dir = _find_latest_run_dir(backtest_root, run_name)
        metrics = _extract_best_scenario(run_dir)
        metrics["seed"] = seed
        metrics["status"] = "OK"
        metrics["source"] = "run"
        metrics["run_dir"] = str(run_dir)
        detail_rows.append(metrics)

        logger.info(
            "seed 実行完了",
            seed=seed,
            roi=metrics.get("roi"),
            selection_score=metrics.get("selection_score"),
            sharpe=metrics.get("sharpe_ratio"),
            n_bets=metrics.get("n_bets"),
        )

    detail_path = sweep_dir / "seed_detail.csv"
    _write_detail_csv(detail_rows, detail_path)

    ok_rows = sorted(
        (r for r in detail_rows if r.get("status") == "OK"),
        key=lambda r: int(r["seed"]),
    )
    if len(ok_rows) >= 2:
        summary = _build_summary(
            ok_rows,
            config_path=config_path,
            timestamp=timestamp,
            seeds_run=seeds_run,
            seeds_collected=seeds_collect,
        )

        summary_path = sweep_dir / "seed_summary.json"
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

        roi_cv = _summary_metric(summary, "roi", "cv")
        score_cv = _summary_metric(summary, "selection_score", "cv")
        logger.info(
            "seed 頑健性検証完了",
            verdict=summary["stability_verdict"],
            roi_mean=f"{_summary_metric(summary, 'roi', 'mean'):.4f}",
            roi_cv=f"{roi_cv:.4f}",
            score_mean=f"{_summary_metric(summary, 'selection_score', 'mean'):.4f}",
            score_cv=f"{score_cv:.4f}",
            detail_path=str(detail_path),
            summary_path=str(summary_path),
        )
    else:
        logger.warning("成功した seed 実行が 2 件未満のため、サマリを生成できない", n_ok=len(ok_rows))

    shutil.copy2(config_path, sweep_dir / "base_config.toml")


if __name__ == "__main__":
    main()
