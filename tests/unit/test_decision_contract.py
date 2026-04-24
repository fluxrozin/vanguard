"""Decision 行スキーマ定数."""

from __future__ import annotations

from vanguard.analysis.decision_contract import (
    DECISION_ROW_KEYS,
    decision_dataset_v0_column_order,
)


def test_decision_row_keys() -> None:
    assert "race_id" in DECISION_ROW_KEYS
    assert "horse_number" in DECISION_ROW_KEYS


def test_decision_dataset_v0_column_order_unique() -> None:
    cols = decision_dataset_v0_column_order()
    assert len(cols) == len(set(cols))
