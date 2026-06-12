#!/usr/bin/env python3
"""CD が CI 成功後のみ起動する構成か検査する (B-4 / 09 §G-6)."""

from __future__ import annotations

import re
from pathlib import Path

import structlog

logger = structlog.get_logger()

_REQUIRED_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"workflow_run:", "workflow_run トリガー"),
    (r"workflows:\s*\[\s*[\"']CI[\"']\s*\]", "CI ワークフロー依存"),
    (r"github\.event\.workflow_run\.conclusion\s*==\s*['\"]success['\"]", "CI 成功条件"),
    (r"github\.event\.workflow_run\.head_sha", "CI 検証コミット checkout"),
)


def main() -> int:
    repo = Path(__file__).resolve().parents[2]
    cd_path = repo / ".github/workflows/cd.yml"
    text = cd_path.read_text(encoding="utf-8")
    missing: list[str] = []
    for pattern, label in _REQUIRED_PATTERNS:
        if not re.search(pattern, text, flags=re.MULTILINE):
            missing.append(label)
    if missing:
        logger.error("cd workflow CI gate incomplete", missing=missing, path=str(cd_path))
        return 1
    logger.info("cd workflow CI gate OK", path=str(cd_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
