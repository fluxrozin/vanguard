# Phase J: t6-native EV 再設計診断

- generated_at: `2026-06-03T01:49:19.155199+00:00`

## J0. I4 結論 (固定)

- raw + drift 補正では EV 単調性は回復しない。 drift 補正は settlement との相関が高く leak risk high。 expected_settlement_odds は本線 EV に採用しない。

## J1/J2. score decile 別 ROI (馬単位・単勝フラット)

### probability: raw

| score                        | EV単調 | 逆転数 | D10 ROI | D1 ROI |
| ---------------------------- | ------ | -----: | ------: | -----: |
| edge_diff                    | NG     |      5 |   80.5% |  80.4% |
| edge_ratio                   | NG     |      3 |   85.4% |  59.5% |
| logit_edge                   | NG     |      3 |   78.7% |  60.9% |
| model_rank_minus_market_rank | NG     |      3 |   79.2% |  61.3% |
| edge_x_market_entropy        | NG     |      4 |   79.5% |  79.8% |
| edge_x_favorite_gap          | NG     |      5 |   81.7% |  80.1% |

### probability: c8

| score                        | EV単調 | 逆転数 | D10 ROI | D1 ROI |
| ---------------------------- | ------ | -----: | ------: | -----: |
| edge_diff                    | NG     |      6 |   83.1% |  79.2% |
| edge_ratio                   | NG     |      4 |   85.1% |  62.5% |
| logit_edge                   | NG     |      3 |   85.6% |  61.0% |
| model_rank_minus_market_rank | NG     |      3 |   73.9% |  62.1% |
| edge_x_market_entropy        | NG     |      5 |   82.4% |  80.0% |
| edge_x_favorite_gap          | NG     |      5 |   84.1% |  80.5% |

### probability: blend

| score                        | EV単調 | 逆転数 | D10 ROI | D1 ROI |
| ---------------------------- | ------ | -----: | ------: | -----: |
| edge_diff                    | NG     |      5 |   81.2% |  80.0% |
| edge_ratio                   | NG     |      4 |   83.0% |  59.6% |
| logit_edge                   | NG     |      4 |   84.8% |  61.0% |
| model_rank_minus_market_rank | NG     |      3 |   75.7% |  62.6% |
| edge_x_market_entropy        | NG     |      5 |   81.4% |  79.5% |
| edge_x_favorite_gap          | NG     |      5 |   83.4% |  80.6% |

## J3. bet_type × score decile

| bet_type | n_bets |   ROI | hit_rate |
| -------- | -----: | ----: | -------: |
| exacta   |   1696 | 71.2% |     7.0% |
| quinella |    153 | 78.2% |    29.4% |
| wide     |  14954 | 78.0% |    12.3% |
| win      |   1945 | 88.7% |    12.8% |

- 全候補 ROI: 78.5%
- score 上位30% ROI: 82.0%
- score 下位30% ROI: 68.8%

## J4. old D6 funnel vs new score funnel

### old D6 (I4 E0)

- 弱EV除外 逆転: NG
- gate 逆転: NG
- 購入 ROI: 84.2%

### new score funnel (edge_ratio_raw)

| stage                 | remaining ROI | excluded ROI |
| --------------------- | ------------: | -----------: |
| all_candidates        |         81.0% |            — |
| score_top70           |         81.0% |            — |
| score_top50           |         81.0% |       101.8% |
| score_top30           |         81.2% |        78.8% |
| after_odds_band_guard |         79.8% |        82.9% |
| selected_proxy        |         93.2% |        77.0% |

## J5. EV スコア候補採否

- 単調性あり候補数: 0
- D6_t6 再設計へ進む: `False`
- 単調性確認後の preset 再設計: `False`

単調性確認前は D6_t6 再設計に進まない。
