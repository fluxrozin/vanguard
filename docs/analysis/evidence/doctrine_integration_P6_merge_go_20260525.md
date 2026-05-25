# Doctrine Integration P6 — Merge GO — 2026-05-25

## 概要

加速 A1 における P6 (race_type 5 分類) の **実装 Merge GO** 証跡である。

## 実装完了項目

| 項目                                                                   | 状態 |
| ---------------------------------------------------------------------- | ---- |
| `race_type.py`: `classify_race_type` / `classify_race_type_from_df`    | 完了 |
| `PortfolioParams`: `race_type_filter_enabled` 既定 False               | 完了 |
| 候補 `race_type` 列付与 + `race_type_skip` NO_BET 理由 (filter 時のみ) | 完了 |
| `tests/unit/analysis/test_classify_race_type.py` (10 ケース)           | PASS |

## Phase 2 以降

- `race_type_filter_enabled=true` の Shadow は Gate 1 後・層 B で実施する。
