# Phase T T6 — T-30 オッズ軌道特徴 (t2〜t6) Ablation

- generated_at: **2026-06-09**
- 比較: **A v2c baseline** vs **B v2c + odds_trajectory_features_t2_to_t6**
- 変更点: Layer1 軌道特徴の有無のみ (校正・プリセット・TOML・予算は固定)

## 0. Verdict

| 項目             | 結果                                                              |
| ---------------- | ----------------------------------------------------------------- |
| **verdict**      | **v2c_baseline_retained_trajectory_fail**                         |
| **promoted**     | `t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c` |
| **minimum_pass** | False                                                             |
| **ideal_pass**   | False                                                             |

## 1. T-30 契約

- prediction_cutoff: **t6**
  (30 分前)
- スナップショット: ['t2', 't3', 't4', 't5', 't6']
- **スナップ DB 開始**: **2025-01-01** (以前は欠損)
- **比較 eval 窓**: `eval_2025_01_2026_02_snapshot` (2025-01-01 〜 2026-02-28)

## 2. モデル指標 (eval)

| 指標            | baseline (A) | trajectory (B) |   delta |
| --------------- | -----------: | -------------: | ------: |
| ECE             |       0.0170 |         0.0176 | +0.0007 |
| Brier           |       0.0563 |         0.0563 | +0.0000 |
| LogLoss         |       0.2003 |         0.2005 | +0.0002 |
| ΔAUC vs implied |      +0.0135 |        +0.0133 | -0.0002 |

## 3. pro_quint ROI (eval 窓 · 3000 円正規化)

| preset | baseline | trajectory |  Δpp |
| ------ | -------: | ---------: | ---: |
| 標準   |   150.0% |     145.0% | -5.0 |
| 保守   |    92.1% |      93.8% | +1.6 |

## 4. Gates

- conservative_roi_not_worse: **True**
- ece_not_degraded: **True**
- minimum_pass: **False**

## 5. Next

- next: ['document_trajectory_fail']

JSON 正本: `artifacts/monitoring/phase_t_t6_odds_trajectory_features_t30_ablation_20260609.json`
