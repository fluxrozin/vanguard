# Doctrine Integration P5 — FNR Shadow（v0_2 / v0_2_race_meta）— 2026-05-27

## 概要

signed KL + Zone 入力の `v0_2` / `v0_2_race_meta` feature_set で w10–w13 の FNR を再集計した。[Stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) 残タスク（v0_2 FNR 再評価）の完走である。

## 実行

```bash
uv run python scripts/run_p5_fnr_shadow_layer_b.py \
  --feature-set v0_2 \
  --output-dir artifacts/decision_dataset/p5_fnr_shadow_v0_2_20260527 \
  --oof-predictions-path artifacts/decision_dataset/v0_2_p5_oof_full_pre_off_20260527/oof_predictions_combined.csv

uv run python scripts/run_p5_fnr_shadow_layer_b.py \
  --feature-set v0_2_race_meta \
  --output-dir artifacts/decision_dataset/p5_fnr_shadow_v0_2_race_meta_20260527 \
  --oof-predictions-path artifacts/decision_dataset/v0_2_p5_oof_full_pre_off_20260527/oof_predictions_combined.csv
```

正本:

- `artifacts/decision_dataset/p5_fnr_shadow_v0_2_20260527/p5_fnr_shadow_summary.json`
- `artifacts/decision_dataset/p5_fnr_shadow_v0_2_race_meta_20260527/p5_fnr_shadow_summary.json`

## 結果（thr ≤ 0.10 — Gate 3 基準）

### v0_2

| week    | bet races | FNR @0.05 | FNR @0.10 |
| ------- | --------- | --------- | --------- |
| 2026w10 | 39        | 0%        | 0%        |
| 2026w11 | 56        | 0%        | 0%        |
| 2026w12 | 53        | 0%        | 0%        |
| 2026w13 | 54        | 0%        | 0%        |

### v0_2_race_meta

| week    | bet races | FNR @0.05 | FNR @0.10 |
| ------- | --------- | --------- | --------- |
| 2026w10 | 39        | 0%        | 0%        |
| 2026w11 | 56        | 0%        | 0%        |
| 2026w12 | 53        | 0%        | 0%        |
| 2026w13 | 54        | 0%        | 0%        |

**thr ≤ 0.10 で全週 FNR < 5% — PASS**

## FNR feature_set 完走状況

| feature_set            | thr≤0.10 | 証跡                                                                    |
| ---------------------- | -------- | ----------------------------------------------------------------------- |
| v0_1                   | PASS     | [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) |
| v0_2                   | PASS     | 本証跡                                                                  |
| v0_2_race_meta         | PASS     | 本証跡                                                                  |
| v0_2_pre_off           | PASS     | [FNR pre_off](./doctrine_integration_P5_fnr_pre_off_20260527.md)        |
| v0_2_race_meta_pre_off | PASS     | 同上                                                                    |

## 参照

- [全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md)
- [Stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)
