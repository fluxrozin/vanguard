# Layer1 I3b: calibration 本検証 (LOO window holdout)

- generated_at: `2026-06-03T01:17:34.379903+00:00`
- protocol: leave_one_eval_window_out: fit on the other eval window only, apply to eval_2025H2 / eval_2026H1
- primary: I2-0 t6 Layer1 baseline

## 1. 主要指標 (primary: i2_0)

| method                       |    AUC |    ECE | NDCG@3 |  Top1 | EV単調 | D6 ROI | 採用候補 |
| ---------------------------- | -----: | -----: | -----: | ----: | ------ | -----: | -------- |
| c0_raw                       | 0.7996 | 0.0153 | 0.4773 | 29.1% | NG     |  84.2% | baseline |
| c1_platt                     | 0.7934 | 0.0229 | 0.4773 | 29.1% | NG     |  68.7% | False    |
| c2n_isotonic                 | 0.7928 | 0.0054 | 0.4738 | 29.3% | NG     |  81.3% | False    |
| c3_beta                      | 0.7936 | 0.0024 | 0.4773 | 29.1% | NG     |  79.4% | False    |
| c4_race_wise                 | 0.8049 | 0.0171 | 0.4773 | 29.1% | NG     |  84.2% | False    |
| c7_race_wise_odds_band       | 0.8035 | 0.0154 | 0.4734 | 28.5% | NG     |  85.5% | False    |
| c8_race_wise_popularity_band | 0.8028 | 0.0148 | 0.4717 | 28.2% | OK     |  87.9% | True     |

## 2. 参考 (i2_2)

| method                       |    ECE | NDCG@3 |  Top1 |
| ---------------------------- | -----: | -----: | ----: |
| c0_raw                       | 0.0146 | 0.4720 | 28.6% |
| c1_platt                     | 0.0246 | 0.4720 | 28.6% |
| c2n_isotonic                 | 0.0038 | 0.4723 | 28.2% |
| c3_beta                      | 0.0023 | 0.4720 | 28.6% |
| c4_race_wise                 | 0.0167 | 0.4720 | 28.6% |
| c7_race_wise_odds_band       | 0.0158 | 0.4669 | 28.3% |
| c8_race_wise_popularity_band | 0.0154 | 0.4676 | 28.4% |

## 3. 判定

- Platt 廃止候補: `True`
- raw D6 baseline: 84.2%
- best method (D6): `c8_race_wise_popularity_band` (87.9%)
- I5 へ (D6≈100%): `False`
- I4 へ (D6<90%): `True`
- 注記: I3b は leave-one-eval-window-out。同一窓 fit による isotonic 過学習を排除。D6>=90% 未達なら I4 (odds drift / EV 再スケール) へ。

## 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種調整
- adoption / freeze / shadow run / 本番投入
