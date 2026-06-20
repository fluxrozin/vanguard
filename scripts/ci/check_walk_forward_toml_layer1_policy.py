#!/usr/bin/env python3
"""Walk-Forward TOML の Layer1 純粋レーン契約を CI で検査する (R-layer1-002)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import structlog

logger = structlog.get_logger()

_REPO = Path(__file__).resolve().parents[2]
_BACKTEST_ROOT = _REPO / "configs" / "backtest"
_TEMPLATE = _BACKTEST_ROOT / "walk_forward_layer1_pure.template.toml"


def _iter_backtest_tomls() -> list[Path]:
    if not _BACKTEST_ROOT.is_dir():
        return []
    return sorted(_BACKTEST_ROOT.rglob("*.toml"))


def _model_section(path: Path) -> dict[str, object]:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    model = raw.get("model")
    return dict(model) if isinstance(model, dict) else {}


def _as_bool(value: object, *, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    return default


def check_toml_layer1_policy(path: Path) -> list[str]:
    """1 TOML 分の違反メッセージを返す."""
    errors: list[str] = []
    rel = path.relative_to(_REPO)
    model = _model_section(path)
    include_odds = _as_bool(model.get("include_odds"), default=False)
    layer1_pure = _as_bool(model.get("layer1_pure"), default=False)
    allow_legacy = _as_bool(model.get("allow_legacy_odds_lane"), default=False)

    if include_odds and not allow_legacy:
        errors.append(f"{rel}: include_odds=true には allow_legacy_odds_lane=true が必要 (レガシー別枠の明示 opt-in)")
    if layer1_pure and include_odds:
        errors.append(f"{rel}: layer1_pure=true と include_odds=true は同時指定不可")

    stem = path.stem
    if stem.startswith("layer1_pure") and not layer1_pure:
        errors.append(f"{rel}: ファイル名が layer1_pure* だが model.layer1_pure=true でない")

    if path.name == "walk_forward_layer1_pure.template.toml":
        if not layer1_pure:
            errors.append(f"{rel}: テンプレートは layer1_pure=true 必須")
        banned = model.get("layer1_banned_features_json")
        if not (isinstance(banned, str) and banned.strip()):
            errors.append(f"{rel}: layer1_banned_features_json が未指定")

    return errors


def main() -> int:
    errors: list[str] = []
    if not _TEMPLATE.is_file():
        errors.append(f"テンプレート不在: {_TEMPLATE.relative_to(_REPO)}")

    for path in _iter_backtest_tomls():
        errors.extend(check_toml_layer1_policy(path))

    if errors:
        for err in errors:
            logger.error("walk_forward_toml_layer1_policy_failed", detail=err)
        return 1

    logger.info("walk_forward_toml_layer1_policy_ok", toml_count=len(_iter_backtest_tomls()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
