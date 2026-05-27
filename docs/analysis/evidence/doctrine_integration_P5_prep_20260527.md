# Doctrine Integration P5 — 準備（Phase 5.A / 5.B skeleton）— 2026-05-27

## 概要

runbook §5 Phase 5.A（v0.2 列本書き出し）および Phase 5.B（v0.2 LightGBM 学習 hook）の **準備実装**を完了した。P3 Prod GO は **2026-05-27 充足済**。本番 Decision 配線（Stage 3 threshold>0）は **P5 本番着手判定合議 + Gate 3 正式**後とする。

## 実装内容

| 項目            | パス / コマンド                                                                                                 |
| --------------- | --------------------------------------------------------------------------------------------------------------- |
| v0.2 列計算     | `decision_dataset.py`: `compute_v0_2_doctrine_columns`, `attach_v0_2_doctrine_columns_to_decision_dataset`      |
| ビルダ拡張      | `build_decision_dataset_from_predictions(..., include_v0_2_extras=True, include_race_meta=True)`                |
| Parquet export  | `scripts/build_decision_dataset.py --include-v0-2-extras --include-race-meta --output-path *.parquet`           |
| 週次 CSV 正規化 | `decision_read_shadow.normalize_weekly_predictions_for_decision`（`odds_t30`→`odds`, `odds_rank`→`popularity`） |
| LightGBM v0_2   | `decision_train.py` `feature_set=v0_2` + `scripts/train_decision_lgbm.py --feature-set v0_2`                    |
| 単体テスト      | `tests/unit/test_decision_dataset_v0_2.py`                                                                      |

## v0.2 列（Plan §5.5.2）

`rank_ratio` / `zone_label` / `implied_prob_normalized` / `signed_kl` / `kl_zone_multiplier` — ラベル直前に配置。race-meta 列は P9 Phase 2 配線どおりラベル直前（`decision_dataset_v0_2_race_meta_column_order`）。

## 検証コマンド

```bash
# スキーマ JSON
uv run task analysis:build-decision-dataset-schema

# 層 B 週次 predictions → v0.2+race-meta parquet（Shadow）
uv run python scripts/build_decision_dataset.py \
  --predictions-path artifacts/monitoring/mvp_weekly/2026w10_predictions_meta_week.csv \
  --output-path artifacts/decision_dataset/v0_2_shadow_20260527/decision_w10.parquet \
  --include-v0-2-extras --include-race-meta

# LightGBM skeleton（教師ラベル欠損時は single_class で終了 — 想定内）
uv run python scripts/train_decision_lgbm.py \
  --dataset-path artifacts/decision_dataset/v0_2_shadow_20260527/decision_w10.parquet \
  --feature-set v0_2 \
  --metrics-path artifacts/decision_dataset/v0_2_shadow_20260527/train_w10_v0_2_metrics.json
```

## 検証結果

| チェック                        | 結果                                                                                        |
| ------------------------------- | ------------------------------------------------------------------------------------------- |
| `test_decision_dataset_v0_2.py` | **PASS**（4 tests）                                                                         |
| w10 parquet 書き出し            | **PASS** — 666 rows × 25 cols                                                               |
| v0_2 LightGBM hook              | **single_class**（週次 CSV に `win_payout` 教師なし — OOF 学習は profitability run 連結後） |
| P3 Prod GO                      | **充足済**（2026-05-27）— [prod go](./doctrine_integration_P3_prod_go_20260527.md)          |

## ブロッカー / 依存

- **P3 Prod GO**: **充足済**（2026-05-27）。本番 `decision_score_threshold > 0` は **P5 本番着手判定合議**待ち（Shadow replay は [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) で **16/16 OK**）

## 次アクション

- [x] 全 OOF batch（57,186 行）— [全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md)
- [x] FNR 層 B 集計（thr ≤ 0.10）— [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)
- [x] Stage 2 Shadow TOML + portfolio replay — [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)
- [x] ROI / DD / n_bets 三採用ゲート集計 — [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)（層 B mid4 **gate 未達**・層 A 再評価待ち）
- [x] 不一致レース事後解析 — [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md)（層 B 完了）

## 参照

- runbook §5.3 Phase 5.A / 5.B
- [P9 Phase 2](doctrine_integration_P9_phase2_20260527.md)（race-meta JOIN）
