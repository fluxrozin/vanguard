# Doctrine Integration P5 — FNR Shadow（v0_2_pre_off 拡張）— 2026-05-27

## 概要

[v0_1 FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) に続き、`v0_2_pre_off` / `v0_2_race_meta_pre_off` feature_set で w10–w13 の FNR を再集計した。

## 実行

```bash
uv run python scripts/run_p5_fnr_shadow_layer_b.py \
  --feature-set v0_2_pre_off \
  --output-dir artifacts/decision_dataset/p5_fnr_shadow_pre_off_20260527 \
  --oof-predictions-path artifacts/decision_dataset/v0_2_p5_oof_full_pre_off_20260527/oof_predictions_combined.csv

uv run python scripts/run_p5_fnr_shadow_layer_b.py \
  --feature-set v0_2_race_meta_pre_off \
  --output-dir artifacts/decision_dataset/p5_fnr_shadow_race_meta_pre_off_20260527 \
  --oof-predictions-path artifacts/decision_dataset/v0_2_p5_oof_full_pre_off_20260527/oof_predictions_combined.csv
```

正本:

- `artifacts/decision_dataset/p5_fnr_shadow_pre_off_20260527/p5_fnr_shadow_summary.json`
- `artifacts/decision_dataset/p5_fnr_shadow_race_meta_pre_off_20260527/p5_fnr_shadow_summary.json`

## 実装修正

週次スコアリングで v0_2+ feature_set を扱うため、`run_p5_fnr_shadow_layer_b.py` の `_score_predictions` を `build_decision_dataset_from_predictions` + `_prepare_feature_matrix` 経路に拡張した。

## 結果（thr ≤ 0.10 — Gate 3 基準）

### v0_2_pre_off

| week    | bet races | FNR @0.05 | FNR @0.10 |
| ------- | --------- | --------- | --------- |
| 2026w10 | 39        | 0%        | 0%        |
| 2026w11 | 56        | 0%        | 0%        |
| 2026w12 | 53        | 0%        | 0%        |
| 2026w13 | 54        | 0%        | 0%        |

### v0_2_race_meta_pre_off

| week    | bet races | FNR @0.05 | FNR @0.10 |
| ------- | --------- | --------- | --------- |
| 2026w10 | 39        | 0%        | 0%        |
| 2026w11 | 56        | 0%        | 0%        |
| 2026w12 | 53        | 0%        | 0%        |
| 2026w13 | 54        | 0%        | 0%        |

**thr ≤ 0.10 で全週 FNR < 5% — PASS**（v0_1 と同等）

## 解釈

- pre_off 列追加後も低閾値 FNR は v0_1 / v0_2 と整合
- thr=0.20 以上は Shadow 探索用（本番候補外）— v0_1 証跡と同様

## 参照

- [pre_off OOF batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md)
- [FNR layer B v0_1](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)
