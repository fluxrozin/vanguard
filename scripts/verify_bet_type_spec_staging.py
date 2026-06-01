#!/usr/bin/env python3
"""BetTypeSpec 案 C staging 検証 — env 読込とレース中立化のスモーク."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TextIO

import pandas as pd
import structlog

from vanguard.analysis.bet_type_spec import (
    apply_bet_type_spec_race_stake_profile,
    is_bet_type_spec_budget_neutral_enabled,
    is_bet_type_spec_enabled,
)
from vanguard.config import settings_api

logger = structlog.get_logger()


@dataclass(frozen=True, slots=True)
class CheckResult:
    """1 検証項目."""

    name: str
    passed: bool
    detail: str


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="BetTypeSpec staging 検証")
    p.add_argument(
        "--require-enabled",
        action="store_true",
        help="SPEC=1 かつ NEUTRAL=1 を必須とする (staging 投入後の確認)",
    )
    p.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="結果 JSON の出力先 (省略時は stdout のみ)",
    )
    return p.parse_args()


def _check_env_flags(*, require_enabled: bool) -> list[CheckResult]:
    spec_raw = os.getenv("VANGUARD_BET_TYPE_SPEC", "")
    neutral_raw = os.getenv("VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL", "")
    spec_on = is_bet_type_spec_enabled()
    neutral_on = is_bet_type_spec_budget_neutral_enabled()
    results = [
        CheckResult(
            name="settings_api_bet_type_spec",
            passed=settings_api.bet_type_spec == spec_on,
            detail=f"settings_api.bet_type_spec={settings_api.bet_type_spec} runtime={spec_on}",
        ),
        CheckResult(
            name="settings_api_budget_neutral",
            passed=settings_api.bet_type_spec_budget_neutral == neutral_on,
            detail=(
                f"settings_api.bet_type_spec_budget_neutral={settings_api.bet_type_spec_budget_neutral} "
                f"runtime={neutral_on}"
            ),
        ),
        CheckResult(
            name="env_spec_raw",
            passed=True,
            detail=f"VANGUARD_BET_TYPE_SPEC={spec_raw!r}",
        ),
        CheckResult(
            name="env_neutral_raw",
            passed=True,
            detail=f"VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL={neutral_raw!r}",
        ),
    ]
    if require_enabled:
        results.append(
            CheckResult(
                name="staging_flags_on",
                passed=spec_on and neutral_on,
                detail=f"spec_on={spec_on} neutral_on={neutral_on}",
            )
        )
    return results


def _check_race_neutral_smoke() -> CheckResult:
    tickets = pd.DataFrame(
        {
            "bet_type": ["win", "show", "wide"],
            "bet_amount": [2000, 2000, 1000],
        }
    )
    if not is_bet_type_spec_enabled():
        return CheckResult(
            name="race_neutral_smoke",
            passed=True,
            detail="SPEC=OFF のためスキップ",
        )
    out = apply_bet_type_spec_race_stake_profile(
        tickets,
        kelly_max_bet_per_ticket=10_000,
        max_bet_per_race=10_000,
    )
    total_in = int(tickets["bet_amount"].sum())
    total_out = int(out["bet_amount"].sum())
    changed = bool((out["bet_amount"].values != tickets["bet_amount"].values).any())
    passed = total_out == total_in and changed
    return CheckResult(
        name="race_neutral_smoke",
        passed=passed,
        detail=f"total_in={total_in} total_out={total_out} shape_changed={changed}",
    )


def run_verify(*, require_enabled: bool) -> dict[str, object]:
    checks = _check_env_flags(require_enabled=require_enabled)
    checks.append(_check_race_neutral_smoke())
    all_pass = all(c.passed for c in checks)
    payload: dict[str, object] = {
        "generated_at": datetime.now(UTC).isoformat(),
        "require_enabled": require_enabled,
        "all_pass": all_pass,
        "checks": [asdict(c) for c in checks],
    }
    return payload


def main() -> None:
    args = _parse_args()
    payload = run_verify(require_enabled=bool(args.require_enabled))
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output_json is not None:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(text, encoding="utf-8")
        logger.info("検証結果を出力", path=str(args.output_json), all_pass=payload["all_pass"])
    else:
        _write_stdout(text)
    if not payload["all_pass"]:
        raise SystemExit(1)


def _write_stdout(text: str, *, stream: TextIO | None = None) -> None:
    out = stream if stream is not None else sys.stdout
    out.write(text)
    if not text.endswith("\n"):
        out.write("\n")
    out.flush()


if __name__ == "__main__":
    main()
