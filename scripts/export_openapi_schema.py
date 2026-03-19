"""FastAPI の OpenAPI スキーマを JSON 出力する."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import structlog

from vanguard.main import app

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OpenAPI スキーマを JSON として出力する")
    parser.add_argument(
        "--output-path",
        default="artifacts/openapi/openapi.json",
        help="出力先 JSON パス",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    output_path = Path(args.output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    schema = app.openapi()
    output_path.write_text(
        json.dumps(schema, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("OpenAPI スキーマを出力", output_path=str(output_path))


if __name__ == "__main__":
    main()
