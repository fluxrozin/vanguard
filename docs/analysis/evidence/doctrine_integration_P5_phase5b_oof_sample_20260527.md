# Doctrine Integration P5 — Phase 5.B 補足（OOF サンプル v0.1 vs v0.2）— 2026-05-27

## 概要

Phase 5.B 本格学習前の **OOF サンプル 5000 行**で v0.1 / v0.2 LightGBM hook を走らせ、log_loss 比較 skeleton を記録した。race-meta 列は未同梱（OOF CSV に脚質・pace 列なし）。

## 実行

```bash
uv run python scripts/build_decision_dataset.py \
  --predictions-path artifacts/decision_dataset/v0_2_p5_batch_20260527/oof_sample_5000.csv \
  --output-path artifacts/decision_dataset/v0_2_p5_batch_20260527/decision_v0_2.parquet \
  --include-v0-2-extras

uv run python scripts/train_decision_lgbm.py \
  --dataset-path artifacts/decision_dataset/v0_2_p5_batch_20260527/decision_v0_2.parquet \
  --feature-set v0_1 \
  --metrics-path artifacts/decision_dataset/v0_2_p5_batch_20260527/metrics_v0_1.json

uv run python scripts/train_decision_lgbm.py \
  --dataset-path artifacts/decision_dataset/v0_2_p5_batch_20260527/decision_v0_2.parquet \
  --feature-set v0_2 \
  --metrics-path artifacts/decision_dataset/v0_2_p5_batch_20260527/metrics_v0_2.json
```

## 結果（group_race_id split, n_test=1198）

| feature_set | status | log_loss   | brier_score | roc_auc | accuracy |
| ----------- | ------ | ---------- | ----------- | ------- | -------- |
| v0_1        | ok     | **0.2244** | **0.06506** | 0.830   | 0.917    |
| v0_2        | ok     | 0.2308     | 0.06539     | 0.816   | 0.921    |

**解釈**: 5000 行サンプルでは v0.2 が log_loss **+0.006**・Brier **+0.00033** とともに悪化。Gate 3 の「v0.2 ≤ v0.1」は **本サンプルでは未達**。全 OOF + race-meta 同梱 batch が必要である。

Brier は `realized_profit_units > 0` ラベル・同一 group_race_id 分割で LGBM 予測確率から再計算（2026-05-27 追記）。

## v0.2 列寄与（gain 上位）

- `implied_prob_normalized`, `odds_pre_race`, `rank_ratio`, `signed_kl` が非ゼロ gain

## ブロッカー

| 項目                                          | 状態                                                             |
| --------------------------------------------- | ---------------------------------------------------------------- |
| 全 OOF parquet batch（2023_2024 + 2024_2025） | **未実施** — DB/race-meta enrichment 要                          |
| 正式 Brier 比較スクリプト                     | **部分** — 本証跡で手計算済み；`decision_train` への組み込みは未 |
| profitability run 連結                        | OOF baseline CSV は 11 列のみ（Layer1 純粋 walk-forward 出力）   |

## 次アクション

- [ ] OOF 全件 v0.2 parquet + race-meta enrichment batch
- [ ] `decision_train` に Brier 出力追加（metrics JSON へ）
- [ ] P3 Prod GO 後 Stage 2 Shadow 4 段階閾値スイープ

## 完了（本バッチ 2026-05-27）

- [x] `artifacts/decision_dataset/v0_2_p5_batch_20260527/` 再利用（5000 行）
- [x] v0_1 / v0_2 学習 metrics JSON 確認
- [x] log_loss + **Brier** 比較表の追記

## 参照

- [P5 prep](doctrine_integration_P5_prep_20260527.md)
