# Phase R R4 — L1 校正第3ラウンド · 特徴量監査

- generated_at: `2026-06-05T00:17:10.223775+00:00`
- plan: [`v37_phase_r_l1_pipeline_rebuild.md`](../../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)

## 1. G-R4 判定

- overall_verdict: **NG**
- best_method: **なし (c8 温存)**
- baseline: **c8_baseline** (Q2 `c8_race_wise_popularity_band`)

## 2. Lineage

- I5 OOF: `i2_0`
- Q2 採用: `c8_race_wise_popularity_band`
- R4 fit 窓: eval のみ · holdout 除外

## 3. 特徴量監査

- market_stage: **i2_0**
- t6_native 列数: **12**

## 4. 校正第3候補

| method                    | 定義                                                  |
| ------------------------- | ----------------------------------------------------- |
| `c8_baseline`             | Q2 採用 c8 再現 (LOO eval · 第3ラウンド baseline)     |
| `c9_favorite1_band_scale` | race-wise + 1番人気帯スケール (R2/R3 1番人気弱点対応) |
| `c10_c8_isotonic_stack`   | c8 後 isotonic スタック (LOO holdout)                 |
| `c11_low_proba_then_c8`   | 低確率ビン帯別 + c8 人気帯 (LOO holdout)              |

## 5. 指標 (eval 窓 LOO)

| method                  |    ECE | low-bin gap pt | ERI 1.25+ % | eval ROI | G-R4     |
| ----------------------- | -----: | -------------: | ----------: | -------: | -------- |
| c8_baseline             | 0.0116 |           0.64 |        97.1 |   101.0% | baseline |
| c9_favorite1_band_scale | 0.0115 |           1.50 |        88.8 |    89.9% | NG       |
| c10_c8_isotonic_stack   | 0.0008 |           0.10 |        70.6 |    83.2% | NG       |
| c11_low_proba_then_c8   | 0.0098 |           0.24 |        92.1 |   109.5% | NG       |

## 6. 注意

- 校正 fit は eval 2023_2024 + 2024_2025 のみ (R1 waiver remediation)。
- sealed_2026Q1/Q2 は fit に含めない。
- validation ROI 100% 超は採用根拠にならない (R-G4 明文化)。
- G-R4 NG — R5 は c8_baseline 温存で再接続 BT

JSON 正本: `artifacts/monitoring/phase_r_r4_l1_rebuild_20260605.json`
