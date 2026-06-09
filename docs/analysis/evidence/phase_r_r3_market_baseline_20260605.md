# Phase R R3 — 市場オッズ baseline

- generated_at: `2026-06-04T23:43:10.839428+00:00`
- plan: [`v37_phase_r_l1_pipeline_rebuild.md`](../../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)
- R2: [`phase_r_r2_holdout_failure_decomposition_20260605.md`](./phase_r_r2_holdout_failure_decomposition_20260605.md)

## 1. G-R3 判定

- verdict: **PASS**

## 2. Baseline 定義 (固定)

| key                | 定義                                                             |
| ------------------ | ---------------------------------------------------------------- |
| `fav1_win`         | 1番人気単勝 · レースあたり固定 3000 円                           |
| `implied_top1_win` | レース内 implied prob (1/odds 正規化) 1位の単勝 · 3000 円/レース |
| `implied_top3_win` | implied prob 上位3頭に均等配分 (1000 円 x 3) · 単勝              |

- stake_per_race_jpy: **3000**

## 3. モデル vs baseline (pro_quint 標準)

| 窓            | baseline         | baseline ROI | model ROI |    delta | model > baseline |
| ------------- | ---------------- | -----------: | --------: | -------: | ---------------- |
| 2023_2024     | fav1_win         |       80.45% |   100.92% | +20.46pt | Yes              |
| 2023_2024     | implied_top1_win |       79.98% |   100.92% | +20.94pt | Yes              |
| 2023_2024     | implied_top3_win |       78.22% |   100.92% | +22.70pt | Yes              |
| 2024_2025     | fav1_win         |       82.93% |   101.07% | +18.14pt | Yes              |
| 2024_2025     | implied_top1_win |       82.97% |   101.07% | +18.10pt | Yes              |
| 2024_2025     | implied_top3_win |       81.38% |   101.07% | +19.69pt | Yes              |
| sealed_2026Q1 | fav1_win         |       73.64% |    68.02% |  -5.61pt | No               |
| sealed_2026Q1 | implied_top1_win |       73.64% |    68.02% |  -5.61pt | No               |
| sealed_2026Q1 | implied_top3_win |       78.01% |    68.02% |  -9.98pt | No               |

## 4. 人気帯比較 (診断 Q1 · sealed_2026Q1)

| 人気帯 | 市場単勝 ROI |    model 購入 ROI |               delta |
| ------ | -----------: | ----------------: | ------------------: |
| 1      |       73.11% | 35.81803005008347 |  -37.29256902825754 |
| 2-3    |       79.69% |  96.9838056680162 |   17.28895498742832 |
| 4-6    |       80.24% | 49.79662986635677 |  -30.44749421747359 |
| 7-9    |       72.33% |               0.0 |    -72.334131752008 |
| 10+    |      110.60% |               0.0 | -110.59967198188605 |

## 5. model が market を上回れない帯

- **1**: model 35.8% vs market 73.1% (-37.3pt)
- **4-6**: model 49.8% vs market 80.2% (-30.4pt)
- **7-9**: model 0.0% vs market 72.3% (-72.3pt)
- **10+**: model 0.0% vs market 110.6% (-110.6pt)

## 6. 注意

- baseline は単勝固定 · レース 3000 円 (pro_quint race_budget 整合)。
- sealed_2026Q1 は診断専用 · 採用 GO/NO-GO 不可。
- pro_quint 標準は複合券種 · baseline は単勝のみのため直接比較は参考値。
- 診断 Q1 で model < market の人気帯: 1, 4-6, 7-9, 10+

JSON 正本: `artifacts/monitoring/phase_r_r3_market_baseline_20260605.json`
