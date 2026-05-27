# Doctrine Integration P5 — 全 OOF batch（v0_2_pre_off 拡張）— 2026-05-27

## 概要

[全 OOF batch（初回）](./doctrine_integration_P5_oof_full_batch_20260527.md) に続き、`--include-pre-off-extras` で Pre-Off 列（`body_weight_today_z` / `odds_flow_signed`）を同梱した decision dataset を構築し、`v0_2_pre_off` / `v0_2_race_meta_pre_off` feature_set の LightGBM を同一 race_id グループ分割で学習した。

## 実行

```bash
uv run python scripts/run_p5_oof_full_batch.py \
  --output-root artifacts/decision_dataset/v0_2_p5_oof_full_pre_off_20260527
```

正本サマリ: `artifacts/decision_dataset/v0_2_p5_oof_full_pre_off_20260527/p5_oof_full_batch_summary.json`

## 結果（combined test split）

| feature_set            | log_loss | brier_score | roc_auc | vs ベース |
| ---------------------- | -------- | ----------- | ------- | --------- |
| v0_2                   | 0.2045   | 0.05795     | 0.8395  | —         |
| v0_2_pre_off           | 0.2045   | 0.05795     | 0.8395  | **同等**  |
| v0_2_race_meta         | 0.2042   | 0.05789     | 0.8402  | —         |
| v0_2_race_meta_pre_off | 0.2042   | 0.05789     | 0.8402  | **同等**  |

**Pre-Off 追加列の差分（負=改善）**

| 比較                                     | log_loss Δ | brier Δ |
| ---------------------------------------- | ---------- | ------- |
| v0_2_pre_off vs v0_2                     | 0.0        | 0.0     |
| v0_2_race_meta_pre_off vs v0_2_race_meta | 0.0        | 0.0     |

## 解釈

- Pre-Off 列追加後も log_loss / Brier / roc_auc が **完全一致** — Gate 3 §3.3.1「v0.2 入力 LightGBM の OOF Brier が v0.1 より改善 or 同等」の **pre_off 拡張版も同等** と判定する。
- `body_weight_today_z` / `odds_flow_signed` の feature importance gain は **0.0** — OOF baseline CSV に直前オッズ・当日馬体重の時系列が不足しており、列は存在するが学習寄与なし。本番 Pre-Off 配線（scorer 側 0.20 cap）は [P11 connect](./doctrine_integration_P11_pre_off_connect_20260527.md) で別途担保。
- `decision_train.py` に `v0_2_pre_off` / `v0_2_race_meta_pre_off` feature_set を追加済。FNR Shadow は `--feature-set v0_2_pre_off` で再実行可能。

## Gate / 本番

- [x] Phase 5.B 全 OOF Brier（v0_2 / v0_2_race_meta — 初回 batch）
- [x] Phase 5.B pre_off feature_set 学習 + Brier 同等確認（本証跡）
- [ ] 本番 threshold>0 配線 — P3 Prod GO **充足済**・**P5 合議待ち**
- [ ] P5 Stage 2 / Stage 3（層 A forward）

## 参照

- [全 OOF batch（初回）](./doctrine_integration_P5_oof_full_batch_20260527.md)
- [P11 Pre-Off connect](./doctrine_integration_P11_pre_off_connect_20260527.md)
- `scripts/run_p5_oof_full_batch.py` / `src/vanguard/analysis/decision_train.py`
