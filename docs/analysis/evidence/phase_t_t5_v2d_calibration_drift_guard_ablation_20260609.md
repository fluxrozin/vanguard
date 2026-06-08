# Phase T T5-v2d — Calibration Drift Guard Ablation

- generated_at: **2026-06-08**
- base model: **`t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c`** (raw OOF 固定 · 再学習なし)
- show/top3 ablation:
  [`phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.md`](./phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.md)

## 0. Verdict

| 項目                     | 結果                                                                                   |
| ------------------------ | -------------------------------------------------------------------------------------- |
| **ablation verdict**     | **drift_guard_promoted**                                                               |
| **promoted calibration** | **`band_foldwise_platt`**                                                              |
| **promoted candidate**   | `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_cal_drift_guard_top2_calibrated_v2d` |
| **scope**                | eval 窓 Platt 再 fit のみ · proxy 月次再校正禁止                                       |

**要点**: show/top3 raw OOF に対し、校正レイヤだけを ablation する。
proxy 月次 ECE は**監視のみ** (holdout 適応禁止)。

## 1. 校正方式比較 (eval 結合)

| method              |    ECE | ΔECE vs baseline | pass | ECE改善 |
| ------------------- | -----: | ---------------: | ---- | ------- |
| foldwise_platt      | 0.0140 |          -0.0000 | True | False   |
| eval_lomo_platt     | 0.0136 |          -0.0004 | True | True    |
| band_foldwise_platt | 0.0006 |          -0.0134 | True | True    |

**best method**: `band_foldwise_platt` · ECE **0.0006**

## 2. proxy 月次 ECE 監視 (best · 参考のみ)

| 月      |    ECE | M4   |
| ------- | -----: | ---- |
| 2024-03 | 0.0020 | True |
| 2024-04 | 0.0038 | True |
| 2024-05 | 0.0037 | True |
| 2024-06 | 0.0040 | True |
| 2024-07 | 0.0031 | True |

## 3. Gates (best)

- method_pass: **True**
- ece_improved: **True**
- m_rules_pass: **True**

## 4. Next

- next: ['t6_proxy_show_top3_recheck_with_drift_guard_cal', 'document_drift_guard_promotion']

JSON 正本: `artifacts/monitoring/phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.json`
