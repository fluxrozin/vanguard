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

| feature_set | status | log_loss   | roc_auc | accuracy |
| ----------- | ------ | ---------- | ------- | -------- |
| v0_1        | ok     | **0.2244** | 0.830   | 0.917    |
| v0_2        | ok     | 0.2308     | 0.816   | 0.921    |

**解釈**: 5000 行サンプルでは v0.2 Zone/signed KL 列追加が log_loss を **+0.006 悪化**。本番 Brier 比較は全 OOF + race-meta 同梱 batch が必要である。

## v0.2 列寄与（gain 上位）

- `implied_prob_normalized`, `odds_pre_race`, `rank_ratio`, `signed_kl` が非ゼロ gain

## ブロッカー

| 項目                                          | 状態                                                           |
| --------------------------------------------- | -------------------------------------------------------------- |
| 全 OOF parquet batch（2023_2024 + 2024_2025） | **未実施** — DB/race-meta enrichment 要                        |
| 正式 Brier 比較スクリプト                     | **未実装** — log_loss を暫定 proxy                             |
| profitability run 連結                        | OOF baseline CSV は 11 列のみ（Layer1 純粋 walk-forward 出力） |

## 次アクション

- [ ] OOF 全件 v0.2 parquet + race-meta enrichment batch
- [ ] `decision_train` に Brier 出力追加
- [ ] P3 Prod GO 後 Stage 2 Shadow 4 段階閾値スイープ

## 参照

- [P5 prep](doctrine_integration_P5_prep_20260527.md)
