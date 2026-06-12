#!/usr/bin/env python3
"""docs/spec 内 ``PRO / PLAY`` 残存の CI 検査 (PR-P2-2 / PLAY grep CI)."""

from __future__ import annotations

from pathlib import Path

import structlog

logger = structlog.get_logger()

NEEDLE = "PRO / PLAY"

# 同一行にいずれかが含まれる場合のみ許可 (歴史資料・廃止注記)
ALLOWED_LINE_MARKERS: tuple[str, ...] = (
    "廃止",
    "obsolete",
    "歴史",
    "Frozen supplement",
    "凍結",
    "legacy",
    "Stage 0b",
)


def find_violations(spec_root: Path) -> list[tuple[str, int, str]]:
    violations: list[tuple[str, int, str]] = []
    for path in sorted(spec_root.rglob("*.md")):
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if NEEDLE not in line:
                continue
            if any(marker in line for marker in ALLOWED_LINE_MARKERS):
                continue
            rel = path.as_posix()
            violations.append((rel, lineno, line.strip()))
    return violations


def main() -> int:
    repo = Path(__file__).resolve().parents[2]
    spec_root = repo / "docs" / "spec"
    violations = find_violations(spec_root)
    if violations:
        for rel, lineno, text in violations:
            logger.error(
                "PRO / PLAY without obsolete marker",
                path=rel,
                line=lineno,
                text=text[:120],
            )
        logger.error(
            "docs/spec PRO / PLAY residual check failed",
            count=len(violations),
            hint="add 廃止/歴史/凍結 marker on same line or remove phrase",
        )
        return 1
    logger.info("docs/spec PRO / PLAY residual check OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
