# Layer1 I2: multi-stage comparison (I2-0 / I2-1 / I2-2)

- generated_at: `2026-06-02T22:01:04.481776+00:00`
- i2_0: current_t6_market_features (baseline)
- i2_1: race-relative t6 market features (4 cols)
- i2_2: I2-1 + rank/popularity t6

## 1. モデル性能

| 指標        |   i2_0 |   i2_1 |   i2_2 |
| ----------- | -----: | -----: | -----: |
| AUC-ROC     | 0.7934 | 0.7953 | 0.7961 |
| PR-AUC      | 0.2522 | 0.2516 | 0.2546 |
| Log Loss    | 0.2297 | 0.2305 | 0.2299 |
| Brier       | 0.0623 | 0.0625 | 0.0623 |
| ECE (Platt) | 0.0237 | 0.0252 | 0.0249 |

### ランキング

| 指標   |   i2_0 |   i2_1 |   i2_2 |
| ------ | -----: | -----: | -----: |
| NDCG@3 | 0.4773 | 0.4750 | 0.4720 |
| NDCG@5 | 0.5465 | 0.5470 | 0.5439 |
| Top1   | 0.2906 | 0.2888 | 0.2859 |
| Top3   | 0.6139 | 0.6124 | 0.6077 |

### Race-wise AUC / market importance share

- **i2_0**: race_wise_auc=0.7905, market_share=0.0963
- **i2_1**: race_wise_auc=0.7900, market_share=0.1549
- **i2_2**: race_wise_auc=0.7880, market_share=0.1504

## 2. Δ vs I2-0 (baseline)

| stage |  AUC Δ | PR-AUC Δ | Log Loss Δ | Brier Δ |
| ----- | -----: | -------: | ---------: | ------: |
| i2_1  | 0.0019 |  -0.0006 |     0.0008 |  0.0002 |
| i2_2  | 0.0027 |   0.0024 |     0.0002 |  0.0001 |

## 3. calibration (raw / Platt)

### i2_0

- **eval_2025H2**: ECE raw=0.0195 -> calibrated=0.0229
- **eval_2026H1**: ECE raw=0.0176 -> calibrated=0.0220

### i2_1

- **eval_2025H2**: ECE raw=0.0207 -> calibrated=0.0254
- **eval_2026H1**: ECE raw=0.0169 -> calibrated=0.0239

### i2_2

- **eval_2025H2**: ECE raw=0.0194 -> calibrated=0.0256
- **eval_2026H1**: ECE raw=0.0171 -> calibrated=0.0243

## 4. I2-2 追加 feature importance

### eval_2025H2

- `t6_favorite_gap`: importance=306.6667, rank=19
- `field_relative_implied_prob_t6`: importance=218.3333, rank=27
- `t6_top3_prob_share`: importance=213.0000, rank=29
- `t6_market_entropy`: importance=212.3333, rank=30
- `odds_rank_ratio_t6`: importance=9.0000, rank=65
- `popularity_t6`: importance=6.6667, rank=66

### eval_2026H1

- `t6_favorite_gap`: importance=336.6000, rank=17
- `t6_top3_prob_share`: importance=235.6000, rank=26
- `t6_market_entropy`: importance=228.0000, rank=27
- `field_relative_implied_prob_t6`: importance=218.2000, rank=30
- `odds_rank_ratio_t6`: importance=8.6000, rank=65
- `popularity_t6`: importance=7.6000, rank=66

## 5. odds 帯別 calibration (I2-2)

| 帯       |     n | win_rate | mean_pred |     gap |    AUC |
| -------- | ----: | -------: | --------: | ------: | -----: |
| 10〜20   |  9138 |     5.6% |    0.0535 |  0.0027 | 0.5377 |
| 20+      | 21747 |     1.3% |    0.0426 | -0.0300 | 0.6119 |
| 3.0〜5.0 |  3311 |    22.9% |    0.1593 |  0.0699 | 0.5210 |
| 5.0〜10  |  7707 |    12.1% |    0.0794 |  0.0412 | 0.5418 |
| 〜3.0    |  1864 |    38.4% |    0.3449 |  0.0387 | 0.5522 |

## 6. 判定 (I2-2)

- **推奨**: I3 calibration へ進む (I2-2 は限定改善)
- AUC Δ (I2-2 vs I2-0): 0.0027
- PR-AUC Δ (I2-2 vs I2-0): 0.0024
- NDCG@3: I2-0=0.4773, I2-1=0.4750, I2-2=0.4720

## 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種調整
- adoption / freeze / shadow run / 本番投入
