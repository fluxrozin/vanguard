# Doctrine Integration P9 — Phase 2 Decision 配線設計 — 2026-05-27

## 概要

Plan §5.9 Phase 2 / runbook §9 の **Decision READ 01/02 配線設計**を起票する。P5 本番 parquet 書き出し・LightGBM 学習済みモデル接続は Phase 2 実装 PR で行う（本 PR は設計 + スケルトンのみ）。

## 設計契約

### per-horse Layer1 因果方向保護

- race-meta 出力（`pace_scenario_prob_*`・`track_bias_pred_*`）は **Layer1 入力禁止**
- `configs/layer1_pure/banned_feature_columns.json` に prefix 追加済:
  - `pace_scenario_prob_`
  - `track_bias_pred_`

### Decision v0.2 拡張列

`decision_contract.py` に以下を追加:

| 列                                             | 定数 / 関数                                                                            |
| ---------------------------------------------- | -------------------------------------------------------------------------------------- |
| `pace_scenario_prob_SUPER_HIGH` … `SUPER_SLOW` | `pace_scenario_prob_column(label)`                                                     |
| `pace_controller_strength`                     | `PACE_CONTROLLER_STRENGTH_COLUMN`                                                      |
| 列順ヘルパ                                     | `decision_race_meta_column_order()` / `decision_dataset_v0_2_race_meta_column_order()` |

### 配線スケルトン

`src/vanguard/analysis/decision_race_meta_wiring.py`:

| 関数                                       | 責務                                          |
| ------------------------------------------ | --------------------------------------------- |
| `race_meta_prediction_to_decision_columns` | `predict_race_meta` → Decision 行 dict        |
| `flatten_race_meta_for_decision_row`       | レース特徴量 → 行 broadcast 用列              |
| `compute_decision_read_01_delta`           | 差し × HIGH > 0.50 → +0.04                    |
| `compute_decision_read_02_delta`           | controller > 0.80 × SUPER_SLOW > 0.30 → -0.05 |

Plan §5.9.3 の閾値は定数として凍結（Phase 2 本番配線時に P5 scorer から呼び出し）。

## 単体テスト

```bash
uv run pytest tests/unit/test_decision_contract.py -v
```

- 8 ケース PASS（race-meta 列順・READ 01/02 delta・flatten）

## 未了（Phase 2 本番 PR）

- [x] `predict_race_meta` への学習済み pickle 接続 — [Phase 2 evidence](doctrine_integration_P9_phase2_20260527.md)
- [x] `decision_dataset.py` ビルダから race-meta JOIN
- [ ] P5 Decision 学習特徴量への列追加
- [ ] Gate 3: DECISION READ 01/02 のスコア寄与 Shadow 評価

## 参照

- [Brier ablation](doctrine_integration_P9_brier_ablation_20260527.md)
- [Phase 1 evidence](doctrine_integration_P9_phase1_20260527.md)
- Plan §5.9.3 / runbook §9 Phase 2
