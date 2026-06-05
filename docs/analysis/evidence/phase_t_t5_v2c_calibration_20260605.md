# Phase T T5-v2c — Calibration (v2a promoted)

- generated_at: **2026-06-05**
- v2a pilot: [`phase_t_t5_v2a_positive_residual_pilot_20260605.md`](./phase_t_t5_v2a_positive_residual_pilot_20260605.md)
- policy: [`phase_t_t5_v2a_threshold_topk_policy_20260605.md`](./phase_t_t5_v2a_threshold_topk_policy_20260605.md)

## 0. Verdict

| 項目            | 結果                                                        |
| --------------- | ----------------------------------------------------------- |
| **v2c verdict** | **v2c_pass_t_x1_ready**                                     |
| **candidate**   | `t5_ft_pure_core_positive_residual_v2a_top2_calibrated_v2c` |
| **method**      | platt                                                       |
| **T-X1 再判定** | **PASS**                                                    |
| **T6-B**        | **保留**                                                    |

**要点**: 候補抽出は **detection_score_raw (top2)** を維持し、**calibrated_score** で ECE/Brier を改善する。

## 1. Calibration metrics

| 指標      |     raw | calibrated |
| --------- | ------: | ---------: |
| ECE       |  0.0553 | **0.0141** |
| Brier     |  0.0612 |     0.0583 |
| AUC delta | +0.0108 |    +0.0107 |

## 2. Top2 detection (raw score 維持)

- precision: **25.00%** (baseline 25.00%)
- race recall: **50.0%**
- lift: **3.40x**

## 3. Rank / overlap diagnostic

- spearman(raw, calibrated): **0.899**
- top2 Jaccard overlap: **49.6%**
- identical races: **30.3%**

## 4. Gates

- ece_improved: **True** · m4: **True**
- top2_ok: **True** · overlap_ok: **False**
- next: ['ext_a_preflight', 't6_b_preflight_after_t_x1']

JSON 正本: `artifacts/monitoring/phase_t_t5_v2c_calibration_20260605.json`
