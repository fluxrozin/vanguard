# Doctrine Integration P5 — 全 OOF batch（Phase 5.B）— 2026-05-27

## 概要

`artifacts/baseline/oof_predictions_2023_2024.csv` と `oof_predictions_2024_2025.csv` を結合し、**57,186 行**の decision dataset を `--include-v0-2-extras --include-race-meta` で構築した。続けて v0_1 / v0_2 / v0_2_race_meta の LightGBM を同一 race_id グループ分割で学習し、log_loss・Brier を比較した。

## 実行

```bash
uv run python scripts/run_p5_oof_full_batch.py
```

正本サマリ: `artifacts/decision_dataset/v0_2_p5_oof_full_20260527/p5_oof_full_batch_summary.json`

## 結果（combined test split）

| feature_set    | log_loss | brier_score | roc_auc |
| -------------- | -------- | ----------- | ------- |
| v0_1           | 0.2049   | 0.05805     | 0.8395  |
| v0_2           | 0.2045   | 0.05795     | 0.8395  |
| v0_2_race_meta | 0.2042   | 0.05789     | 0.8402  |

**対 v0_1 の差分（負=改善）**

| 比較                   | log_loss Δ | brier Δ  |
| ---------------------- | ---------- | -------- |
| v0_2 vs v0_1           | −0.00037   | −0.00010 |
| v0_2_race_meta vs v0_1 | −0.00068   | −0.00016 |
| v0_2_race_meta vs v0_2 | —          | −0.00006 |

## 解釈

- 15k 行サンプルでは v0_2 が v0_1 より劣化していたが、**全 OOF + race-meta 同梱**では v0_2 / v0_2_race_meta ともに log_loss・Brier が改善した。
- `decision_dataset.py` の `starter_count` NaN 対策を追加（OOF CSV に欠損があるレースで race-meta JOIN が落ちないようにした）。

## 未完了（Gate / 本番）

- [x] `false_negative_rate < 5%` Shadow 確認 — [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)
- [x] pre_off feature_set 学習 — [pre_off batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md)
- [ ] 本番 threshold>0 配線 — [Stage3 pack](./doctrine_integration_P5_stage3_council_pack_20260528.md) 配布済・**G4-P5-D1 合議待ち**（層 A 4 週）
- [ ] P5 Stage 2 / Stage 3（層 A forward）

## 参照

- [5.B sample](./doctrine_integration_P5_phase5b_oof_sample_20260527.md)
- [prep](./doctrine_integration_P5_prep_20260527.md)
- `scripts/run_p5_oof_full_batch.py`
