"""progress.json から週ラベル範囲で entries のみ抽出する (guardrail 比較の前処理用)."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import structlog

logger = structlog.get_logger()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="mvp_weekly の progress.json から entries を週範囲で抽出する",
    )
    parser.add_argument("--input-path", required=True, type=Path, help="入力 progress.json")
    parser.add_argument("--output-path", required=True, type=Path, help="出力 JSON (entries のみ)")
    parser.add_argument("--week-from", default="", help="含む開始週 (YYYYwWW)。空なら下限なし")
    parser.add_argument("--week-to", default="", help="含む終了週 (YYYYwWW)。空なら上限なし")
    return parser.parse_args()


def _week_in_range(label: str, week_from: str, week_to: str) -> bool:
    w = label.strip()
    if week_from and w < week_from:
        return False
    return not (week_to and w > week_to)


def main() -> None:
    args = _parse_args()
    inp = Path(args.input_path)
    if not inp.is_file():
        msg = f"入力が存在しない: {inp}"
        raise FileNotFoundError(msg)

    data = json.loads(inp.read_text(encoding="utf-8"))
    raw_entries = data.get("entries", [])
    if not isinstance(raw_entries, list):
        msg = "entries が配列ではない"
        raise ValueError(msg)

    week_from = str(args.week_from).strip()
    week_to = str(args.week_to).strip()

    filtered: list[object] = []
    for item in raw_entries:
        if not isinstance(item, dict):
            continue
        wl = str(item.get("week_label", "")).strip()
        if not wl:
            continue
        if _week_in_range(wl, week_from, week_to):
            filtered.append(item)

    out = {
        "generated_at": datetime.now(UTC).isoformat(),
        "source_input_path": str(inp),
        "week_from": week_from or None,
        "week_to": week_to or None,
        "entries": filtered,
    }
    out_path = Path(args.output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(
        "progress entries を抽出",
        output_path=str(out_path),
        n_entries=len(filtered),
        week_from=week_from or None,
        week_to=week_to or None,
    )


if __name__ == "__main__":
    main()
