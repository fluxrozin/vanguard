# Phase Q Q6 — 封印窓 BT · G-Q6

- generated_at: `2026-06-04T17:02:23.155174+00:00`
- sealed: `2026-01-01` — `2026-03-31` (sealed_2026Q1)
- holdout races: **858**
- holdout OOF: `artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band/oof_predictions_sealed_2026Q1.csv`

## 1. G-Q6 判定

- verdict: **NG**
- proceed: **False**

| チェック                  | 結果                      |
| ------------------------- | ------------------------- |
| 全系合算 ROI ≥ 100%       | False                     |
| 月別 ROI ≥ 90% (片窓なし) | False                     |
| Q5 eval 破綻なし          | False                     |
| holdout 資金制約破綻なし  | True                      |
| DSR ≥ 0.5                 | True (0.6133255014606819) |
| PBO 警告なし (<50%)       | True (PBO=0.2)            |

- 標準 holdout ROI: **68.02354095144679%**

## 2. 五束 holdout 合算 ROI

| プリセット   |    ROI | pass  |
| ------------ | -----: | ----- |
| standard     | 68.02% | False |
| conservative | 78.22% | False |
| diversified  | 85.38% | False |
| aggressive   | 78.44% | False |
| gamble       | 78.62% | False |

## 3. 月別 ROI (封印窓)

| プリセット | 月      |     ROI |
| ---------- | ------- | ------: |
| 標準       | 2026-01 |  48.65% |
| 標準       | 2026-02 | 133.40% |
| 標準       | 2026-03 |  27.99% |
| 保守       | 2026-01 |  59.29% |
| 保守       | 2026-02 |  87.77% |
| 保守       | 2026-03 |  87.06% |
| 分散       | 2026-01 |  80.04% |
| 分散       | 2026-02 |  88.02% |
| 分散       | 2026-03 |  87.48% |
| 積極       | 2026-01 |  68.14% |
| 積極       | 2026-02 |  77.41% |
| 積極       | 2026-03 |  89.09% |
| 勝負       | 2026-01 |  65.52% |
| 勝負       | 2026-02 |  68.91% |
| 勝負       | 2026-03 |  99.59% |

## 4. 選択バイアス (eval 窓 · 指南書 §6.4)

- best_preset (Sharpe): `standard`
- DSR: **0.6133255014606819**
- PBO (CSCV): **0.2**

## 5. Q5 破綻 precheck (eval 窓)

- any_bankrupt: **True**
- g_q6_precheck_no_bankruptcy: **False**

## 6. 再現

```bash
uv run task analysis:run-phase-q6-holdout-batch
uv run task analysis:build-pro-preset-quint-backtest-review
```

- L1=c8 fit on eval · holdout=2026 Q1 sealed (858 races)
- eval 窓 CSV を holdout に流用していない
- Q5 破綻 precheck は eval 窓 Q5 artifact を参照
