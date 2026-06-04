# Phase Q Q2: L1 校正第2ラウンド (pro_quint 正本 OOF)

## 目的

pro_preset_quint 長期 BT で残った**低確率帯の予測過大**と**期待値(ERI) 1.25 以上帯の回収率逆転**を、第1ラウンド (I3/I3b) を踏まえた post-hoc 校正で改善できるか検証する。

- generated_at: `2026-06-04T15:15:57.503011+00:00`
- protocol: leave_one_eval_window_out on pro_quint baseline OOF (2023_2024 / 2024_2025). 2026 Q1 holdout untouched.

## 1. 第1ラウンド baseline 引用

| ラウンド   | 正本                                                                               |                代表 ECE (i2_0) | 採用候補                 |
| ---------- | ---------------------------------------------------------------------------------- | -----------------------------: | ------------------------ |
| I3 探索    | [`layer1_t6_i3_calibration_20260603.md`](./layer1_t6_i3_calibration_20260603.md)   |                  1.53 pt (raw) | c8 race+pop (同一窓 fit) |
| I3b 本検証 | [`layer1_t6_i3b_calibration_20260603.md`](./layer1_t6_i3b_calibration_20260603.md) | 1.53 pt → **1.48 pt** (c8 LOO) | c8 · D6 87.9%            |

Q2 の **before** は pro*quint 正本 OOF (`artifacts/baseline/oof_predictions*\*.csv`) の raw である。

## 2. 校正ビン before / after (5 分位 · 全馬行)

| bin | before 予測% | before 実測% | before gap |
| --- | -----------: | -----------: | ---------: |
| 1   |         3.95 |         0.85 |      -3.10 |
| 2   |         4.42 |         2.37 |      -2.05 |
| 3   |         4.92 |         3.44 |      -1.48 |
| 4   |         5.84 |         8.36 |      +2.52 |
| 5   |        19.31 |        21.75 |      +2.43 |

### after: `c2n_isotonic`

| bin | after 予測% | after 実測% | after gap | Δabs gap |
| --- | ----------: | ----------: | --------: | -------: |
| 1   |        0.88 |        0.94 |     +0.06 |    -3.04 |
| 2   |        2.37 |        3.09 |     +0.72 |    -1.32 |
| 3   |        6.06 |        3.51 |     -2.55 |    +1.07 |
| 4   |        9.25 |        9.35 |     +0.10 |    -2.42 |
| 5   |       22.11 |       21.71 |     -0.39 |    -2.04 |

### after: `c3_beta`

| bin | after 予測% | after 実測% | after gap | Δabs gap |
| --- | ----------: | ----------: | --------: | -------: |
| 1   |        4.02 |        1.01 |     -3.01 |    -0.10 |
| 2   |        4.43 |        2.11 |     -2.33 |    +0.28 |
| 3   |        4.93 |        3.65 |     -1.27 |    -0.20 |
| 4   |        5.78 |        8.21 |     +2.43 |    -0.09 |
| 5   |       17.60 |       21.77 |     +4.17 |    +1.74 |

### after: `c_low_proba_band`

| bin | after 予測% | after 実測% | after gap | Δabs gap |
| --- | ----------: | ----------: | --------: | -------: |
| 1   |        1.98 |        0.87 |     -1.11 |    -1.99 |
| 2   |        2.66 |        2.95 |     +0.29 |    -1.76 |
| 3   |        3.94 |        2.96 |     -0.98 |    -0.50 |
| 4   |        5.83 |        8.25 |     +2.41 |    -0.11 |
| 5   |       19.31 |       21.75 |     +2.43 |    +0.00 |

### after: `c7_race_wise_odds_band`

| bin | after 予測% | after 実測% | after gap | Δabs gap |
| --- | ----------: | ----------: | --------: | -------: |
| 1   |        1.62 |        0.99 |     -0.63 |    -2.47 |
| 2   |        2.22 |        1.35 |     -0.88 |    -1.17 |
| 3   |        3.20 |        2.66 |     -0.54 |    -0.94 |
| 4   |        7.08 |        9.20 |     +2.12 |    -0.40 |
| 5   |       25.04 |       22.57 |     -2.47 |    +0.04 |

### after: `c8_race_wise_popularity_band`

| bin | after 予測% | after 実測% | after gap | Δabs gap |
| --- | ----------: | ----------: | --------: | -------: |
| 1   |        1.67 |        0.93 |     -0.74 |    -2.36 |
| 2   |        2.31 |        1.49 |     -0.82 |    -1.23 |
| 3   |        3.29 |        2.93 |     -0.36 |    -1.11 |
| 4   |        6.91 |        8.74 |     +1.83 |    -0.69 |
| 5   |       24.72 |       22.67 |     -2.05 |    -0.39 |

## 3. 主要指標サマリー

| method                       |     ECE |   低ビン(1–3)平均 gap |                AUC | EV単調 |
| ---------------------------- | ------: | --------------------: | -----------------: | ------ |
| c0_raw                       | 2.32 pt |  2.210013631745267 pt |  0.796402601195796 | NG     |
| c2n_isotonic                 | 0.76 pt | 1.1094108268255056 pt | 0.7890810519243184 | NG     |
| c3_beta                      | 2.64 pt |  2.202858408052157 pt | 0.7947819989202659 | NG     |
| c_low_proba_band             | 1.45 pt | 0.7937118355249438 pt | 0.7916985818316983 | NG     |
| c7_race_wise_odds_band       | 1.33 pt | 0.6829566868737471 pt | 0.8182169973638068 | NG     |
| c8_race_wise_popularity_band | 1.16 pt | 0.6428378217570989 pt | 0.8158180959147358 | NG     |

## 4. pro_quint BT · G-Q2 (標準 preset · ERI 1.25+ 帯)

| method                       | 標準合算 ROI | ERI 1.25+ 回収% | G-Q2 |
| ---------------------------- | -----------: | --------------: | ---- |
| c0_raw                       |       90.94% |          84.26% | —    |
| c2n_isotonic                 |       93.36% |          70.83% | NG   |
| c3_beta                      |       89.38% |          73.14% | NG   |
| c_low_proba_band             |       86.83% |          66.43% | NG   |
| c8_race_wise_popularity_band |      108.55% |          97.07% | PASS |

**G-Q2 総合判定: PASS**

- 採用候補 (PASS 時のみ): `c8_race_wise_popularity_band`
- 正本 pro_quint ERI 1.25+ baseline: **84.26%**

### 判定理由

- `ece_improved_vs_baseline`: True
- `ece_target_0_8pt`: False
- `low_bins_gap_improved`: True
- `low_bins_gap_target_0_5pt`: False
- `eri_125_roi_improved_vs_pro_quint_raw`: True
- `eri_125_inversion_resolved`: False
- `win_auc_preserved_note`: True

## 5. artifact パス

| 種別                                           | パス                                                                                          |
| ---------------------------------------------- | --------------------------------------------------------------------------------------------- |
| JSON                                           | `artifacts/monitoring/phase_q_q2_calibration_20260604.json`                                   |
| evidence                                       | `docs/analysis/evidence/phase_q_q2_calibration_20260604.md`                                   |
| OOF root                                       | `artifacts/baseline_q2_calibrated`                                                            |
| OOF `c0_raw` / 2023_2024                       | `artifacts/baseline_q2_calibrated/c0_raw/oof_predictions_2023_2024.csv`                       |
| OOF `c0_raw` / 2024_2025                       | `artifacts/baseline_q2_calibrated/c0_raw/oof_predictions_2024_2025.csv`                       |
| OOF `c2n_isotonic` / 2023_2024                 | `artifacts/baseline_q2_calibrated/c2n_isotonic/oof_predictions_2023_2024.csv`                 |
| OOF `c2n_isotonic` / 2024_2025                 | `artifacts/baseline_q2_calibrated/c2n_isotonic/oof_predictions_2024_2025.csv`                 |
| OOF `c3_beta` / 2023_2024                      | `artifacts/baseline_q2_calibrated/c3_beta/oof_predictions_2023_2024.csv`                      |
| OOF `c3_beta` / 2024_2025                      | `artifacts/baseline_q2_calibrated/c3_beta/oof_predictions_2024_2025.csv`                      |
| OOF `c_low_proba_band` / 2023_2024             | `artifacts/baseline_q2_calibrated/c_low_proba_band/oof_predictions_2023_2024.csv`             |
| OOF `c_low_proba_band` / 2024_2025             | `artifacts/baseline_q2_calibrated/c_low_proba_band/oof_predictions_2024_2025.csv`             |
| OOF `c7_race_wise_odds_band` / 2023_2024       | `artifacts/baseline_q2_calibrated/c7_race_wise_odds_band/oof_predictions_2023_2024.csv`       |
| OOF `c7_race_wise_odds_band` / 2024_2025       | `artifacts/baseline_q2_calibrated/c7_race_wise_odds_band/oof_predictions_2024_2025.csv`       |
| OOF `c8_race_wise_popularity_band` / 2023_2024 | `artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band/oof_predictions_2023_2024.csv` |
| OOF `c8_race_wise_popularity_band` / 2024_2025 | `artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band/oof_predictions_2024_2025.csv` |

## 6. 次の工程 (Q3)

1. 採用 OOF (`c8` LOO) を L3–L4 中間 BT の入力に固定し、執行層変更と効果を分離する。
2. 全馬行 EV 帯の単調性は依然 **NG** — L3–L4 側の検証を継続する。
3. 封印窓 (2026 Q1) は未使用のまま Q6 で別途 BT する。

## 7. 禁止 (継続)

- 本番 TOML / flag 変更
- 2026 Q1 holdout チューニング
- Stage1 特徴量行列の全面再設計
- adoption / freeze / 本番投入
