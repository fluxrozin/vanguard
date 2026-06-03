# Layer1 I1b: legacy_odds vs t6_odds 同一窓 WF 比較

- generated_at: `2026-06-02T20:16:53.781882+00:00`
- legacy manifest: `artifacts/baseline_t6_native/legacy_odds/baseline_t6_native_legacy_odds_metrics.json`
- t6 manifest: `artifacts/baseline_t6_native/full/baseline_t6_native_full_metrics.json`

## 比較定義

- **legacy_odds**: legacy_odds WF (use_pre_race_odds_t6_for_layer1=false, race_entries.odds Layer1 入力)
- **t6_odds**: t6_odds WF (use_pre_race_odds_t6_for_layer1=true, snapshots.t6 Layer1 入力)

## 1. モデル性能 (t6 - legacy)

| 指標     | legacy |     t6 | Δ (t6-legacy) |
| -------- | -----: | -----: | ------------: |
| AUC-ROC  | 0.8059 | 0.7934 |       -0.0125 |
| PR-AUC   | 0.2654 | 0.2522 |       -0.0132 |
| Log Loss | 0.2278 | 0.2297 |        0.0019 |
| Brier    | 0.0619 | 0.0623 |        0.0004 |
| ECE      | 0.0253 | 0.0237 |             — |

### ランキング指標

| 指標   | legacy |     t6 |
| ------ | -----: | -----: |
| NDCG@3 | 0.4878 | 0.4773 |
| NDCG@5 | 0.5572 | 0.5465 |
| Top1   | 0.2944 | 0.2906 |
| Top3   | 0.6277 | 0.6139 |

- Race-wise AUC mean: legacy=0.7991, t6=0.7905

## 2. market 系 feature importance

- mean market share: legacy=10.0%, t6=9.6%, Δ=-0.0035

### eval_2025H2 rank 変化

| feature                | legacy rank | t6 rank |   Δ |
| ---------------------- | ----------: | ------: | --: |
| log_odds               |          20 |      22 |   2 |
| implied_prob           |          27 |      28 |   1 |
| odds_rank_ratio        |          54 |      54 |   0 |
| ability_vs_market      |          51 |      50 |  -1 |
| popularity             |          50 |      51 |   1 |
| extra_eval_vs_market   |          19 |      21 |   2 |
| extra_eval_x_odds_rank |          31 |      27 |  -4 |

### eval_2026H1 rank 変化

| feature                | legacy rank | t6 rank |   Δ |
| ---------------------- | ----------: | ------: | --: |
| log_odds               |          19 |      20 |   1 |
| implied_prob           |          26 |      28 |   2 |
| odds_rank_ratio        |          54 |      54 |   0 |
| ability_vs_market      |          51 |      50 |  -1 |
| popularity             |          50 |      53 |   3 |
| extra_eval_vs_market   |          20 |      21 |   1 |
| extra_eval_x_odds_rank |          31 |      27 |  -4 |

## 3. 解釈

- **primary_hypothesis**: `D_mixed_or_unclear`
- **D** 混合要因 (I2/I3 で再検証): market share 判定が閾値内。性能 ΔAUC=-0.01247784039290134。

## 4. calibration (WF fold Platt)

### legacy_odds

- **eval_2025H2**: ECE raw=0.0190 → calibrated=0.0245
- **eval_2026H1**: ECE raw=0.0169 → calibrated=0.0237

### t6_odds

- **eval_2025H2**: ECE raw=0.0195 → calibrated=0.0229
- **eval_2026H1**: ECE raw=0.0176 → calibrated=0.0220

## 次ステップ

- **I2**: t6 market features を Layer1 pipeline に接続 (レース内相対特徴量優先)
