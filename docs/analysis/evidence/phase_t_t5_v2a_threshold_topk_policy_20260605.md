# Phase T T5-v2a Threshold / Top-k Policy

- generated_at: **2026-06-05**
- v2a pilot: [`phase_t_t5_v2a_positive_residual_pilot_20260605.md`](./phase_t_t5_v2a_positive_residual_pilot_20260605.md)

## 0. Verdict

| 項目              | 結果                   |
| ----------------- | ---------------------- |
| **policy design** | **policy_design_pass** |
| **推奨 policy**   | `top2_per_race`        |
| **T6-B 送客**     | **保留**               |

**要点**: v2a は拾えることを示した。次は **precision と候補数のバランス**を固定する。

## 1. v2a raw 基準

- top3 precision: **21.27%**
- top3 race recall: **63.8%**
- recall@0.5: **87.2%**

## 2. Policy sweep (eval 結合)

| policy             | precision | race recall |  lift | coverage | avg cand/race | budget OK | pass |
| ------------------ | --------: | ----------: | ----: | -------: | ------------: | --------- | ---- |
| top1_per_race      |    30.87% |       30.9% | 4.20x |   100.0% |          1.00 | Y         | N    |
| top2_per_race      |    25.00% |       50.0% | 3.40x |   100.0% |          2.00 | Y         | Y    |
| top3_per_race      |    21.27% |       63.8% | 2.89x |   100.0% |          3.00 | N         | N    |
| threshold_0.5      |    14.63% |       87.2% | 1.99x |   100.0% |          5.96 | N         | N    |
| threshold_0.6      |    16.93% |       79.4% | 2.30x |    99.8% |          4.69 | N         | N    |
| threshold_0.7      |    20.29% |       65.5% | 2.76x |    98.3% |          3.23 | N         | N    |
| threshold_0.5_top2 |    25.02% |       50.0% | 3.40x |   100.0% |          2.00 | Y         | Y    |
| threshold_0.6_top2 |    25.15% |       49.9% | 3.42x |    99.8% |          1.99 | Y         | Y    |
| band_gated_top2    |     8.35% |       16.7% | 1.14x |   100.0% |          2.00 | Y         | N    |

## 3. Calibration (policy 非依存 · v2a 継承)

- AUC delta vs implied: **+0.0108**
- ECE: **0.0553** (M4 NG 継続)

## 4. Ranking / next

- ranking: ['top1_per_race', 'threshold_0.6_top2', 'threshold_0.5_top2', 'top2_per_race', 'top3_per_race', 'threshold_0.7', 'threshold_0.6', 'threshold_0.5', 'band_gated_top2']
- passing: ['top2_per_race', 'threshold_0.5_top2', 'threshold_0.6_top2']
- next: ['v2b_residual_ranking_ablation', 'ext_a_after_policy_stable']

JSON 正本: `artifacts/monitoring/phase_t_t5_v2a_threshold_topk_policy_20260605.json`
