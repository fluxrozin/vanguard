# Phase J3.0: bet-type native EV score diagnostics

- generated_at: `2026-06-03T02:35:21.624949+00:00`
- plan: `docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md`

## 1. bet_type 候補シェア

- total: 37643
- wide_dominates: `True`

| bet_type |     n | share |
| -------- | ----: | ----: |
| win      |  5517 | 14.7% |
| wide     | 24840 | 66.0% |
| exacta   |  5908 | 15.7% |
| quinella |  1378 |  3.7% |

## 2. score 方向性 (higher_is_better)

- legend: True: decile/funnel は高スコア=上位として解釈。False: raw prob / market 参照系。EV gap/ratio 系のみ単調性評価に使う。

| bet_type | score                              | higher_is_better |
| -------- | ---------------------------------- | ---------------- |
| win      | win_ev_gap                         | `True`           |
| win      | win_ev_ratio                       | `True`           |
| win      | win_logit_gap                      | `True`           |
| win      | win_rank_gap                       | `True`           |
| win      | win_favorite_overbet_penalty_score | `True`           |
| win      | win_longshot_distortion_score      | `True`           |
| wide     | wide_joint_place_prob              | `False`          |
| wide     | wide_market_implied_pair_prob      | `False`          |
| wide     | wide_ev_gap                        | `True`           |
| wide     | wide_ev_ratio                      | `True`           |
| wide     | wide_structure_adjusted_ev         | `True`           |
| wide     | wide_fav_mid_only_score            | `True`           |
| wide     | wide_no_long_long_score            | `True`           |
| wide     | wide_odds_band_score               | `True`           |
| exacta   | exacta_first_prob                  | `False`          |
| exacta   | exacta_second_prob                 | `False`          |
| exacta   | exacta_ordered_joint_prob          | `False`          |
| exacta   | exacta_market_pair_prob            | `False`          |
| exacta   | exacta_ordered_ev_gap              | `True`           |
| exacta   | exacta_ordered_ev_ratio            | `True`           |
| exacta   | exacta_reverse_penalty             | `True`           |
| exacta   | exacta_favorite_head_score         | `False`          |
| exacta   | exacta_upset_head_score            | `False`          |
| exacta   | exacta_formation_score             | `True`           |
| quinella | quinella_joint_top2_prob           | `False`          |
| quinella | quinella_market_pair_prob          | `False`          |
| quinella | quinella_ev_gap                    | `True`           |
| quinella | quinella_ev_ratio                  | `True`           |
| quinella | quinella_rank_spread_score         | `True`           |
| quinella | quinella_popularity_mismatch_score | `False`          |

## 3. J3.0 sanity check

- passed: `True`
- diagnosed: 30/30
- bottom_decile_anomaly_ratio: 0.26666666666666666
- issues: none

## 4. J3.0 framework status

- `j3_0_bet_type_share_reported`: `True`
- `j3_0_bottom_decile_anomaly_detection`: `True`
- `j3_0_complete`: `True`
- `j3_0_decile_diagnostics`: `True`
- `j3_0_diagnosed_score_count`: `30`
- `j3_0_funnel_diagnostics`: `True`
- `j3_0_registered_score_count`: `30`
- `j3_0_score_registry_complete`: `True`
- note: J3.1以降は券種別深掘り。J3.0はフレームワークと全候補の初回診断。

## 5. 券種別 score 診断サマリ

### win

| score                              | ↑better | 逆転 |    D10 |     D1 | top30選別 | bottom異常 |
| ---------------------------------- | ------- | ---: | -----: | -----: | --------- | ---------- |
| win_ev_gap                         | `True`  |    4 |  86.8% | 101.7% | NG        | OK         |
| win_ev_ratio                       | `True`  |    4 |  96.9% |  70.1% | OK        | NG         |
| win_logit_gap                      | `True`  |    5 |  84.0% |  87.0% | OK        | OK         |
| win_rank_gap                       | `True`  |    4 | 111.7% |  71.9% | OK        | NG         |
| win_favorite_overbet_penalty_score | `True`  |    5 |  81.2% | 105.1% | NG        | OK         |
| win_longshot_distortion_score      | `True`  |    6 |  52.4% | 180.5% | NG        | OK         |

### wide

| score                         | ↑better | 逆転 |    D10 |    D1 | top30選別 | bottom異常 |
| ----------------------------- | ------- | ---: | -----: | ----: | --------- | ---------- |
| wide_joint_place_prob         | `False` |    3 |  90.6% | 67.7% | OK        | NG         |
| wide_market_implied_pair_prob | `False` |    4 |  86.6% | 63.4% | OK        | NG         |
| wide_ev_gap                   | `True`  |    5 |  94.1% | 78.9% | OK        | NG         |
| wide_ev_ratio                 | `True`  |    3 |  89.6% | 84.0% | OK        | NG         |
| wide_structure_adjusted_ev    | `True`  |    4 |  90.8% | 77.2% | OK        | NG         |
| wide_fav_mid_only_score       | `True`  |    5 | 104.5% | 79.7% | OK        | NG         |
| wide_no_long_long_score       | `True`  |    5 |  92.7% | 88.2% | OK        | NG         |
| wide_odds_band_score          | `True`  |    4 |  94.3% | 76.0% | OK        | NG         |

### exacta

| score                      | ↑better | 逆転 |   D10 |    D1 | top30選別 | bottom異常 |
| -------------------------- | ------- | ---: | ----: | ----: | --------- | ---------- |
| exacta_first_prob          | `False` |    4 | 74.1% | 62.7% | OK        | NG         |
| exacta_second_prob         | `False` |    5 | 83.5% | 69.5% | OK        | NG         |
| exacta_ordered_joint_prob  | `False` |    4 | 93.7% | 62.8% | OK        | NG         |
| exacta_market_pair_prob    | `False` |    4 | 90.0% | 54.1% | OK        | NG         |
| exacta_ordered_ev_gap      | `True`  |    3 | 95.7% | 66.7% | OK        | NG         |
| exacta_ordered_ev_ratio    | `True`  |    3 | 75.8% | 55.6% | NG        | NG         |
| exacta_reverse_penalty     | `True`  |    5 | 93.4% | 74.7% | OK        | NG         |
| exacta_favorite_head_score | `False` |    5 | 95.0% | 87.9% | OK        | NG         |
| exacta_upset_head_score    | `False` |    0 |  0.0% |  0.0% | OK        | NG         |
| exacta_formation_score     | `True`  |    3 | 93.7% | 46.7% | OK        | NG         |

### quinella

| score                              | ↑better | 逆転 |    D10 |    D1 | top30選別 | bottom異常 |
| ---------------------------------- | ------- | ---: | -----: | ----: | --------- | ---------- |
| quinella_joint_top2_prob           | `False` |    4 |  92.8% | 93.4% | NG        | OK         |
| quinella_market_pair_prob          | `False` |    4 |  98.3% | 80.4% | OK        | NG         |
| quinella_ev_gap                    | `True`  |    4 |  53.1% | 71.9% | NG        | OK         |
| quinella_ev_ratio                  | `True`  |    4 |  43.7% | 84.6% | NG        | OK         |
| quinella_rank_spread_score         | `True`  |    3 | 104.8% | 90.1% | OK        | NG         |
| quinella_popularity_mismatch_score | `False` |    6 |  53.6% | 80.1% | NG        | OK         |

## 6. 禁止 (継続)

- D6_t6 gate 設計
- EV 帯閾値チューニング
- 券種構成確定
- 実購入ロジック変更
- adoption 更新
- freeze / shadow run / 本番投入
