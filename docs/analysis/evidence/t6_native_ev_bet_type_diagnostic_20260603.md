# Phase J2: bet-type aware EV diagnostics

- generated_at: `2026-06-03T02:01:11.858471+00:00`

## 1. bet_type x score_decile (edge_ratio_raw)

| bet_type | EV単調 | 逆転数 | D10 ROI | D1 ROI | n_bets(全体) |
| -------- | ------ | -----: | ------: | -----: | -----------: |
| win      | NG     |      4 |   96.9% |  70.1% |         5517 |
| wide     | NG     |      5 |   89.3% |  84.1% |        24840 |
| exacta   | NG     |      5 |   43.5% |  55.0% |         5908 |
| quinella | NG     |      5 |   53.1% |  76.8% |         1378 |

## 2. 単勝専用 score 単調性

- 全体 ROI: 86.3% / hit=14.7%

| score                     | EV単調 | 逆転数 |
| ------------------------- | ------ | -----: |
| edge_ratio_raw            | NG     |      4 |
| edge_diff_raw             | NG     |      4 |
| logit_edge_raw            | NG     |      5 |
| model_prob_raw            | NG     |      5 |
| field_norm_market_prob_t6 | NG     |      4 |

## 3. ワイド専用診断

- 全体 ROI: 81.3% / hit=13.4%
- score decile 単調性: NG

| structure |   ROI |   hit |    n |
| --------- | ----: | ----: | ---: |
| fav+fav   | 82.4% | 26.9% | 6573 |
| fav+long  | 84.2% |  6.1% | 2179 |
| fav+mid   | 80.9% | 12.8% | 8840 |
| long+long | 77.8% |  2.8% | 4865 |
| mid+mid   | 83.9% |  6.3% | 2383 |

## 4. 馬単 pair score 診断

- 全体 ROI: 72.6%

| pair score               | EV単調 | 逆転数 |
| ------------------------ | ------ | -----: |
| exacta_edge_ratio_pair   | NG     |      4 |
| exacta_score_ordered_mul | NG     |      4 |
| pair_edge_ratio_product  | NG     |      4 |
| pair_rank_score          | NG     |      5 |
| score_edge_ratio_raw     | NG     |      5 |

## 5. top10/20/30/50 funnel (edge_ratio_raw)

| stage | remaining ROI | excluded ROI | 逆転 |
| ----- | ------------: | -----------: | ---- |
| top10 |         79.3% |        81.2% | OK   |
| top20 |         81.2% |        81.0% | NG   |
| top30 |         83.0% |        80.2% | NG   |
| top50 |         82.8% |        79.3% | NG   |

## 6. 券種別見送り仮想回収

| bet_type |   all | top30 decile | bottom30 decile |
| -------- | ----: | -----------: | --------------: |
| exacta   | 72.6% |        73.1% |           65.4% |
| quinella | 91.3% |        83.6% |           89.5% |
| wide     | 81.3% |        85.4% |           78.6% |
| win      | 86.3% |        84.8% |          129.3% |

## 7. 判定

- 単勝のみ単調性: `False` ([])
- ワイド全域弱い: `True`
- 馬単 pair score 改善: `False`
- 推奨分岐: `layer1_ev_score_back_to_drawing_board`

全券種共通 edge score は不十分。券種別 EV スコアへ分岐。単勝のみ単調性 → 単勝基準 EV 再設計。ワイド全域弱い → 厚み担当降格候補。馬単 pair score のみ改善 → pair 専用設計。
