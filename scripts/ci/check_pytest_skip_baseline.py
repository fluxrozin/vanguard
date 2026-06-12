#!/usr/bin/env python3
"""pytest.skip() 呼び出し数の CI ベースライン検査 (M-22 / TC-M3)."""

from __future__ import annotations

import re
from pathlib import Path

import structlog

logger = structlog.get_logger()

# 2026-06-12 時点の tests/ 全体。新規 skip 追加時は意図を evidence に残してから更新する。
BASELINE_SKIP_COUNT = 38


def count_pytest_skips(tests_root: Path) -> int:
    pattern = re.compile(r"pytest\.skip\s*\(")
    total = 0
    for path in tests_root.rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        total += len(pattern.findall(text))
    return total


def main() -> int:
    repo = Path(__file__).resolve().parents[2]
    tests_root = repo / "tests"
    count = count_pytest_skips(tests_root)
    if count > BASELINE_SKIP_COUNT:
        logger.error(
            "pytest.skip baseline exceeded",
            count=count,
            baseline=BASELINE_SKIP_COUNT,
        )
        return 1
    logger.info("pytest.skip baseline OK", count=count, baseline=BASELINE_SKIP_COUNT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
