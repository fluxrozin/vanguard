# Doctrine Integration P3 — Merge GO — 2026-05-25

## 概要

加速トラック A1 における P3 (signed KL x Zone 6 マス) の **実装 Merge GO** 証跡である。層 B 9 週バッチの完走は `uv run task analysis:run-doctrine-merge-go-batch` で別途記録する。

## 実装完了項目

| 項目                                                                  | 状態 |
| --------------------------------------------------------------------- | ---- |
| `zone.py`: `implied_probability` / `signed_kl` / `kl_zone_multiplier` | 完了 |
| `PortfolioParams`: `kl_filter_enabled` 既定 False                     | 完了 |
| `attach_signed_kl_columns_to_candidates` / `_apply_kl_zone_ev_scale`  | 完了 |
| `decision_dataset_v0_2_column_order()`                                | 完了 |
| `banned_feature_columns.json`: signed_kl 系 3 列                      | 完了 |
| `tests/unit/analysis/test_signed_kl.py` (12+ ケース)                  | PASS |
| `tests/unit/analysis/test_attach_signed_kl.py`                        | PASS |

## 層 B（未実行時は本節を更新）

- [x] `analysis:run-doctrine-merge-go-batch` 完走 (`merge_go_ready=true`) — [batch](../../artifacts/monitoring/doctrine_layer_a/merge_go_batch_20260525.json)
- [x] P3 Shadow (`kl_filter_enabled=true`) 4 週相当 (中期 w10–w13) — [shadow_4w](./doctrine_integration_P3_shadow_4w_20260527.md)

## Prod GO / Gate 2

- [x] 本番 `kl_filter_enabled=true` — **2026-05-27 Prod GO 可決** — [prod go](./doctrine_integration_P3_prod_go_20260527.md) / [minutes](./doctrine_integration_gate2_p3_council_minutes_20260527.md)
- [ ] Gate 2 正式 — Cell A- 事後・Zone Brier（G2-P3-2/3 waiver・forward 待ち）
