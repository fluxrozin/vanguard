# Layer1 純粋レーン: 禁止 JSON と学習列インベントリの突合（2026-04-25）

## 0. 目的

[`execution-backlog.md`](../../guide/execution-backlog.md) メインエンジニアリング軸 **(a)** および [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) **§4.3** に従い、**参照 TOML** に相当する `get_feature_columns(layer1_pure=True)` ＋ **Walk-Forward 学習列**（静的 + `get_target_encoding_columns()`）が、**既定禁止 JSON** と矛盾しないことを記録する。

## 1. 参照設定（正本 TOML）

- [`configs/backtest/layer1_pure_lane_reference.toml`](../../../configs/backtest/layer1_pure_lane_reference.toml)
- 突合に用いたフラグ（`dump_layer1_feature_inventory.py`）: `--layer1-pure --tier2 --include-target-encoding`（`include_odds=false` 相当・前走ブロックはモデル既定 `include_prev_scalar_block=true`）

## 2. 成果物パス

| 種別             | パス                                                                                                  |
| ---------------- | ----------------------------------------------------------------------------------------------------- |
| 禁止 JSON        | `configs/layer1_pure/banned_feature_columns.json`                                                     |
| インベントリ CSV | `artifacts/reports/layer1_pure_feature_inventory_20260425_reference_lane.csv`（リポジトリ追跡は任意） |

再現コマンド:

```bash
uv run python scripts/dump_layer1_feature_inventory.py \
  --layer1-pure --tier2 --include-target-encoding \
  -o artifacts/reports/layer1_pure_feature_inventory_20260425_reference_lane.csv
```

## 3. 突合結果

| 指標                          | 値                                 |
| ----------------------------- | ---------------------------------- |
| インベントリ行数（静的 + TE） | 56（static 54, target_encoding 2） |
| 禁止 `exact` 条数             | 9                                  |
| 禁止 `prefixes` 条数          | 1（`implied_`）                    |
| **学習列 ∩ 禁止（違反）**     | **0**                              |

`layer1_pure_guard.collect_layer1_pure_violations` にインベントリの `feature_name` 全件を渡して確認済み。

## 4. 補足

- **DB を要する `layer1_pure=true` のフル walk-forward**は本証跡の範囲外。学習列名集合の**静的突合**は本節で完了。
- TOML を変えて `include_expanded` / `include_cross` / 前走ブロック等を変える場合は、**同一手順で CSV を再生成**し、禁止 JSON を更新する PR とセットで突合すること。

## 5. 関連

- [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md)（メタに市場列を足す変更時のゲート）
- [`layer1_predictions_db_columns_bundle_outline_20260424.md`](layer1_predictions_db_columns_bundle_outline_20260424.md)（`predictions` DB 列同梱の設計）
- [`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md)

## 6. 改訂履歴

| 日付       | 内容          |
| ---------- | ------------- |
| 2026-04-25 | 初版（突合0） |
