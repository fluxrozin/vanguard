# Doctrine Integration P5 — Phase 5.B 補足（OOF サンプル v0.1 vs v0.2）— 2026-05-27

## 概要

Phase 5.B 本格学習前の **OOF サンプル**で v0.1 / v0.2 LightGBM hook を走らせ、log_loss / Brier 比較 skeleton を記録した。race-meta 列は未同梱（OOF CSV に脚質・pace 列なし）。

## 実行

```bash
# 5000 行（初回）
uv run python scripts/build_decision_dataset.py \
  --predictions-path artifacts/decision_dataset/v0_2_p5_batch_20260527/oof_sample_5000.csv \
  --output-path artifacts/decision_dataset/v0_2_p5_batch_20260527/decision_v0_2.parquet \
  --include-v0-2-extras

# 15000 行拡張（2026-05-27 再実施 — baseline OOF から DB 不要サンプリング）
uv run python scripts/build_decision_dataset.py \
  --predictions-path artifacts/decision_dataset/v0_2_p5_batch_20260527/oof_sample_15000.csv \
  --output-path artifacts/decision_dataset/v0_2_p5_batch_20260527/decision_v0_2_15000.parquet \
  --include-v0-2-extras

uv run python scripts/train_decision_lgbm.py \
  --dataset-path artifacts/decision_dataset/v0_2_p5_batch_20260527/decision_v0_2_15000.parquet \
  --feature-set v0_1 \
  --metrics-path artifacts/decision_dataset/v0_2_p5_batch_20260527/metrics_v0_1_15000.json

uv run python scripts/train_decision_lgbm.py \
  --dataset-path artifacts/decision_dataset/v0_2_p5_batch_20260527/decision_v0_2_15000.parquet \
  --feature-set v0_2 \
  --metrics-path artifacts/decision_dataset/v0_2_p5_batch_20260527/metrics_v0_2_15000.json
```

## 結果（group_race_id split）

### 5000 行（n_test=1198）

| feature_set | status | log_loss   | brier_score | roc_auc | accuracy |
| ----------- | ------ | ---------- | ----------- | ------- | -------- |
| v0_1        | ok     | **0.2244** | **0.06506** | 0.830   | 0.917    |
| v0_2        | ok     | 0.2308     | 0.06539     | 0.816   | 0.921    |

### 15000 行（n_test=3744）— 2026-05-27 拡張

| feature_set | status | log_loss   | brier_score | roc_auc | accuracy |
| ----------- | ------ | ---------- | ----------- | ------- | -------- |
| v0_1        | ok     | **0.2145** | **0.06031** | 0.825   | 0.926    |
| v0_2        | ok     | 0.2182     | 0.06159     | 0.819   | 0.924    |

**解釈**: 5000 / 15000 行いずれも v0.2 が log_loss・Brier で **v0.1 より悪化**（15000 行: log_loss +0.004・Brier +0.00128）。Gate 3 の「v0.2 ≤ v0.1」は **本サンプルでは未達**。全 OOF + race-meta 同梱 batch が必要である。

Brier は `realized_profit_units > 0` ラベル・同一 group*race_id 分割で LGBM 予測確率から再計算し、`metrics*\*.json` に記録（`train_decision_lgbm.py`/`decision_train` は Brier 未出力のため手計算）。

## v0.2 列寄与（gain 上位）

- `implied_prob_normalized`, `odds_pre_race`, `rank_ratio`, `signed_kl` が非ゼロ gain

## ブロッカー

| 項目                                          | 状態                                                                                                             |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| 全 OOF parquet batch（2023_2024 + 2024_2025） | **未実施** — profitability run 再実行 + `--include-race-meta`（DB JOIN）要。多時間 DB ジョブのため本日は着手せず |
| 正式 Brier 比較スクリプト                     | **部分** — metrics JSON へ手計算で `brier_score` 追記済；`decision_train` 組み込みは未                           |
| profitability run 連結                        | OOF baseline CSV は 11 列のみ（Layer1 純粋 walk-forward 出力）                                                   |

## 次アクション

- [ ] OOF 全件 v0.2 parquet + race-meta enrichment batch（profitability run + DB — 多時間）
- [ ] `decision_train` に Brier 出力追加（metrics JSON へ）
- [x] Stage 2 Shadow 4 段階閾値スイープ（層 B・P3 Prod GO 前倒し）— [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)（FNR + replay **16/16 OK**）

## 完了（本バッチ 2026-05-27）

- [x] `artifacts/decision_dataset/v0_2_p5_batch_20260527/` 再利用（5000 行）
- [x] **OOF 15000 行拡張**（`artifacts/baseline/oof_predictions_*.csv` から stratified sample、DB 不要）
- [x] v0_1 / v0_2 学習 metrics JSON 確認（5000 + 15000）
- [x] log_loss + **Brier** 比較表の追記（metrics JSON に `brier_score` 記録）

## 参照

- [P5 prep](doctrine_integration_P5_prep_20260527.md)
