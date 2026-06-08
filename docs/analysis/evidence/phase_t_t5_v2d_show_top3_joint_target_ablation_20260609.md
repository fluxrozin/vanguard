# Phase T T5-v2d — Show/Top3 Joint Target Ablation

- generated_at: **2026-06-08**
- proxy NG 診断:
  [`phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md`](./phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md)
- band v2d (NG):
  [`phase_t_t5_v2d_band_conditional_residual_ablation_20260609.md`](./phase_t_t5_v2d_band_conditional_residual_ablation_20260609.md)

## 0. Verdict

| 項目                   | 結果                                                                   |
| ---------------------- | ---------------------------------------------------------------------- |
| **ablation verdict**   | **show_top3_promoted**                                                 |
| **promoted candidate** | `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c` |
| **top2 hypothesis**    | **True**                                                               |
| **scope**              | eval 窓のみ · holdout 適応禁止                                         |

**要点**: win + show + top3 の positive residual を多タスク学習し、
Core 複勝/ワイド 整合の **top2 捕捉率** 改善を検証する。

## 1. Comparison (top2_per_race · eval 結合)

| 指標            |   show/top3 |   EXT-A |   delta |
| --------------- | ----------: | ------: | ------: |
| precision       |  **25.42%** |  25.13% | +0.29pp |
| race recall     |   **50.8%** |   50.3% | +0.57pp |
| lift            |   **3.46x** |   3.42x |   +0.04 |
| ΔAUC vs 市場    | **+0.0113** | +0.0108 | +0.0004 |
| ECE             |  **0.0140** |  0.0139 | +0.0001 |
| top2 勝ち捕捉   |   **50.8%** |   50.3% | +0.57pp |
| top2 複勝圏捕捉 |   **83.8%** |   83.0% | +0.81pp |

## 2. Gates

- show_top3_pass: **True**
- show_top3_beats_ext_a: **True**
- winner_in_top2_gain: **False**
- show_in_top2_gain: **True**

## 3. Next

- promoted: `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c` + `top2_per_race`
- next: ['t6_proxy_doctrine_bt_recheck', 'document_show_top3_promotion']

JSON 正本: `artifacts/monitoring/phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.json`
