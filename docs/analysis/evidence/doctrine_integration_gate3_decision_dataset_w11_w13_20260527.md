# Doctrine Integration Gate 3 — 層 B decision dataset w11–w13 — 2026-05-27

## 概要

[gate3 rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md) で **DEFERRED** だった w11–w13 の v0.2 + race-meta parquet を層 B で生成した。本番週次 JSON は非更新である。

## コマンド

```bash
OUT=artifacts/decision_dataset/v0_2_shadow_gate3_20260527
for WEEK in 2026w11 2026w12 2026w13; do
  uv run python scripts/build_decision_dataset.py \
    --predictions-path "artifacts/monitoring/mvp_weekly/${WEEK}_predictions_meta_week.csv" \
    --output-path "${OUT}/decision_${WEEK}.parquet" \
    --include-v0-2-extras --include-race-meta
done
```

## 結果

| week    | rows | cols | LightGBM v0_2 hook                     |
| ------- | ---: | ---: | -------------------------------------- |
| 2026w11 | 1038 |   25 | single_class（教師ラベルなし・想定内） |
| 2026w12 | 1013 |   25 | single_class                           |
| 2026w13 |  986 |   25 | single_class                           |

metrics: `artifacts/decision_dataset/v0_2_shadow_gate3_20260527/train_{week}_v0_2_metrics.json`

## Gate 3 rehearsal 更新

| 週      | 旧       | 新                             |
| ------- | -------- | ------------------------------ |
| w11–w13 | DEFERRED | **PASS**（parquet + スキーマ） |

**未了**: P8 未着手・P5 Phase 5.B 正式 OOF・Gate 3 正式（層 A forward 待ち）。

## 参照

- [P5 prep](./doctrine_integration_P5_prep_20260527.md)
- [gate3 rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md)
