# 予測ソース乖離監査 — 2026w24 / 2026w25 — 2026-06-23

P0-A 完走後の **deploy 基準** 乖離監査（`operations-guide.md` §5.2.2）。

## サマリ

| 週      | predictions_meta_deploy                                                                             | n_audited | mean_l1 | top_match | failures | warnings |
| ------- | --------------------------------------------------------------------------------------------------- | --------- | ------- | --------- | -------- | -------- |
| 2026w24 | `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260623-004318/predictions_meta_deploy.csv` | 100       | ≈0      | **1.0**   | 0%       | **[]**   |
| 2026w25 | `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260623-081036/predictions_meta_deploy.csv` | 100       | ≈0      | **1.0**   | 0%       | **[]**   |

## JSON 正本

- w24: [`prediction_source_divergence_2026w24_20260623_deploy.json`](../../../artifacts/monitoring/prediction_source_divergence_2026w24_20260623_deploy.json)
- w25: [`prediction_source_divergence_2026w25_20260623_deploy.json`](../../../artifacts/monitoring/prediction_source_divergence_2026w25_20260623_deploy.json)

## コマンド

```bash
uv run task analysis:audit-prediction-source-divergence -- \
  --predictions-meta-path artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260623-004318/predictions_meta_deploy.csv \
  --max-races 100 --stage1-source deploy --warn-l1 0.05 --warn-top-match-rate 0.90 \
  --output-path artifacts/monitoring/prediction_source_divergence_2026w24_20260623_deploy.json

uv run task analysis:audit-prediction-source-divergence -- \
  --predictions-meta-path artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260623-081036/predictions_meta_deploy.csv \
  --max-races 100 --stage1-source deploy --warn-l1 0.05 --warn-top-match-rate 0.90 \
  --output-path artifacts/monitoring/prediction_source_divergence_2026w25_20260623_deploy.json
```

## 判定

**PASS** — Phase 4 deploy 閾値内 · 版ずれ疑いなし。
