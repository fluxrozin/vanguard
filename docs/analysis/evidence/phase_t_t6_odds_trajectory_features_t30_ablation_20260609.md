# Phase T T6 — T-30 オッズ軌道特徴 (t2〜t6) Ablation

- generated_at: **2026-06-19**
- 比較: **A v2c baseline** vs **B v2c + odds_trajectory_features_t2_to_t6**
- 変更点: Layer1 軌道特徴の有無のみ (校正・プリセット・TOML・予算は固定)

## 0. Verdict

| 項目             | 結果             |
| ---------------- | ---------------- |
| **verdict**      | **preflight_ng** |
| **promoted**     | ``               |
| **minimum_pass** | None             |
| **ideal_pass**   | None             |

## 1. T-30 契約

- prediction_cutoff: **t6**
  (30 分前)
- スナップショット: ['t2', 't3', 't4', 't5', 't6']
- **スナップ DB 開始**: **2025-01-01** (以前は欠損)
- **比較 eval 窓**: `eval_2025_01_2026_02_snapshot` (2025-01-01 〜 2026-02-28)

## 2. モデル指標 (eval)

| 指標            | baseline (A) | trajectory (B) |   delta |
| --------------- | -----------: | -------------: | ------: |
| ECE             |       0.0000 |         0.0000 | +0.0000 |
| Brier           |       0.0000 |         0.0000 | +0.0000 |
| LogLoss         |       0.0000 |         0.0000 | +0.0000 |
| ΔAUC vs implied |      +0.0000 |        +0.0000 | +0.0000 |

## 3. pro_quint ROI (eval 窓 · 3000 円正規化)

| preset | baseline | trajectory |  Δpp |
| ------ | -------: | ---------: | ---: |
| 標準   |     0.0% |       0.0% | +0.0 |
| 保守   |     0.0% |       0.0% | +0.0 |

## 4. Gates

- conservative_roi_not_worse: **None**
- ece_not_degraded: **None**
- minimum_pass: **None**

## 5. Next

- next: None

JSON 正本: `artifacts/monitoring/phase_t_t6_odds_trajectory_features_t30_ablation_20260609.json`
