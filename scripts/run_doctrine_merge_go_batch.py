"""加速トラック A1: 層 B Merge GO バッチ (runbook §0.9.2).

Gate 1 rehearsal (portfolio-audit) と P1 中期4週の Shadow 差分評価を実行する。
`run-weekly-shadow-batch` は meta-model TOML 用のため、Doctrine P1 には rehearsal 経路を使う。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()

MID4_WEEKS = ("2026w10", "2026w11", "2026w12", "2026w13")
P1_SHADOW_N_BETS_DIFF_PCT_MAX = 10.0


def _run_gate1_rehearsal(*, dry_run: bool) -> tuple[int, Path | None]:
    cmd = ["uv", "run", "python", "scripts/run_doctrine_gate1_rehearsal.py"]
    logger.info("gate1 rehearsal 開始", cmd=" ".join(cmd))
    if dry_run:
        return 0, None
    proc = subprocess.run(cmd, check=False)
    out = Path("artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/gate1_rehearsal_20260525.json")
    if not out.is_file():
        candidates = sorted(Path("artifacts/portfolio_sim_shadow").glob("gate1_rehearsal_*/gate1_rehearsal_*.json"))
        out = candidates[-1] if candidates else None
    return int(proc.returncode), out


def _evaluate_p1_mid4(rehearsal_json: Path) -> dict[str, Any]:
    """rehearsal JSON の mid ストラタから P1 Shadow 4週相当を評価する."""
    payload = json.loads(rehearsal_json.read_text(encoding="utf-8"))
    mid_weeks = payload.get("strata", {}).get("mid", {}).get("weeks", [])
    week_results: list[dict[str, Any]] = []
    pass_count = 0
    for week in mid_weeks:
        if week.get("week_label") not in MID4_WEEKS:
            continue
        diff = week.get("staking_mode_shadow_diff") or {}
        n_bets_diff = float(diff.get("n_bets_diff_pct", 999.0))
        ok = week.get("status") == "PASS" and n_bets_diff <= P1_SHADOW_N_BETS_DIFF_PCT_MAX
        if ok:
            pass_count += 1
        week_results.append(
            {
                "week_label": week.get("week_label"),
                "status": week.get("status"),
                "n_bets_diff_pct": n_bets_diff,
                "pass": ok,
            }
        )
    required = len(MID4_WEEKS)
    return {
        "weeks": week_results,
        "pass_weeks": pass_count,
        "required_weeks": required,
        "pass": pass_count >= required and len(week_results) >= required,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Doctrine 加速 A1 層 B Merge GO バッチ")
    parser.add_argument("--dry-run", action="store_true", help="コマンドを表示のみ")
    args = parser.parse_args()
    stamp = datetime.now(UTC).strftime("%Y%m%d")
    summary_path = Path(f"artifacts/monitoring/doctrine_layer_a/merge_go_batch_{stamp}.json")

    rc_rehearsal, rehearsal_json = _run_gate1_rehearsal(dry_run=args.dry_run)
    p1_mid4: dict[str, Any] = {"pass": False, "reason": "rehearsal_not_run"}
    if rehearsal_json is not None and rehearsal_json.is_file():
        p1_mid4 = _evaluate_p1_mid4(rehearsal_json)
        p1_mid4["rehearsal_json"] = str(rehearsal_json)

    merge_go_ready = rc_rehearsal == 0 and bool(p1_mid4.get("pass"))
    summary = {
        "generated_at": datetime.now(UTC).isoformat(),
        "layer": "B",
        "method": "gate1_rehearsal_portfolio_audit",
        "mid4_weeks": list(MID4_WEEKS),
        "exit_codes": {"gate1_rehearsal": rc_rehearsal},
        "p1_mid4_shadow": p1_mid4,
        "merge_go_ready": merge_go_ready,
        "note": "9週バッチは run-weekly-shadow-batch ではなく rehearsal 3ストラタで代替",
    }
    if not args.dry_run:
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        logger.info("サマリ保存", path=str(summary_path), merge_go_ready=merge_go_ready)

    return 0 if merge_go_ready else 1


if __name__ == "__main__":
    sys.exit(main())
