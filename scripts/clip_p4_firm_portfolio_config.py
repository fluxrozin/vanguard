"""P4 Firm raw best の w_exacta を DOCTRINE_BOUNDS 内に clip する."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


def clip_w_exacta(*, source: Path, dest: Path, max_w_exacta: float = 0.30) -> float:
    """best_portfolio_config.toml の w_exacta を上限で clip し dest に書き出す."""
    text = source.read_text(encoding="utf-8")
    match = re.search(r"^w_exacta\s*=\s*([0-9.eE+-]+)\s*$", text, flags=re.MULTILINE)
    if not match:
        msg = f"w_exacta 行が見つからない: {source}"
        raise ValueError(msg)
    raw = float(match.group(1))
    clipped = min(raw, max_w_exacta)
    new_line = f"w_exacta = {clipped}"
    new_text = re.sub(r"^w_exacta\s*=.*$", new_line, text, count=1, flags=re.MULTILINE)
    header = "# clipped by clip_p4_firm_portfolio_config.py (DOCTRINE_BOUNDS w_exacta_max)\n"
    if not new_text.startswith("# clipped"):
        new_text = header + new_text
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(new_text, encoding="utf-8")
    return clipped


def main() -> None:
    parser = argparse.ArgumentParser(description="P4 Firm TOML の w_exacta を clip する")
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("artifacts/portfolio_opt/firm_20260527/best_portfolio_config.toml"),
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=Path("artifacts/portfolio_opt/firm_20260527/best_portfolio_config_clipped.toml"),
    )
    parser.add_argument("--max-w-exacta", type=float, default=0.30)
    args = parser.parse_args()
    clipped = clip_w_exacta(source=args.source, dest=args.dest, max_w_exacta=args.max_w_exacta)
    print(f"clipped w_exacta={clipped} -> {args.dest}")  # noqa: T201


if __name__ == "__main__":
    main()
