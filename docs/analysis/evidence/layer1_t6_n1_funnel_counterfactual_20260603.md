# Phase N1: D6 funnel counterfactual (frozen I5 OOF)

- generated_at: `2026-06-03T10:00:33.501518+00:00`
- source_phase: `I5`
- analysis_phase: `N1`
- input_oof: `frozen_i5`
- plan: `docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md`
- n1_verdict: `funnel_inversion_detected`
- diagnostic_only: `True`

## 1. D6 gate reference (I5 fixed)

| metric          |   value |
| --------------- | ------: |
| D6 ROI (I5)     |   87.9% |
| window min ROI  |   83.1% |
| gate all passed | `False` |

## 2. Funnel stage counterfactual

| stage                    | passed_n | passed_roi | excluded_n | excluded_roi | inversion (pt) | excluded > passed |
| ------------------------ | -------: | ---------: | ---------: | -----------: | -------------: | ----------------- |
| all_candidates           |    40579 |      81.1% |          0 |         0.0% |          -81.1 | no                |
| ev_threshold_pass        |    36014 |      81.0% |       4565 |        82.5% |           +1.5 | YES               |
| after_low_odds_exclusion |    19564 |      80.3% |      16450 |        81.8% |           +1.5 | YES               |
| after_weak_ev_exclusion  |    15906 |      82.2% |       3658 |        72.1% |          -10.1 | no                |
| after_gate               |     6032 |      87.1% |       9874 |        79.1% |           -7.9 | no                |
| selector_adopted         |     6032 |      87.1% |       9874 |        79.1% |           -7.9 | no                |
| purchased                |     6032 |      87.9% |          0 |         0.0% |          -87.9 | no                |

- purchase_rate (race): 0.37028894472361806

## 3. Window stability

| window      | stage                    | passed_roi | excluded_roi | inversion (pt) |
| ----------- | ------------------------ | ---------: | -----------: | -------------: |
| eval_2025H2 | all_candidates           |      82.7% |         0.0% |          -82.7 |
| eval_2026H1 | all_candidates           |      79.6% |         0.0% |          -79.6 |
| eval_2025H2 | ev_threshold_pass        |      82.8% |        81.8% |           -0.9 |
| eval_2026H1 | ev_threshold_pass        |      79.1% |        83.1% |           +4.0 |
| eval_2025H2 | after_low_odds_exclusion |      82.4% |        83.2% |           +0.9 |
| eval_2026H1 | after_low_odds_exclusion |      78.2% |        80.2% |           +2.0 |
| eval_2025H2 | after_weak_ev_exclusion  |      81.2% |        87.8% |           +6.6 |
| eval_2026H1 | after_weak_ev_exclusion  |      83.1% |        58.2% |          -24.9 |
| eval_2025H2 | after_gate               |      81.4% |        81.1% |           -0.3 |
| eval_2026H1 | after_gate               |      93.8% |        77.4% |          -16.4 |
| eval_2025H2 | selector_adopted         |      81.4% |        81.1% |           -0.3 |
| eval_2026H1 | selector_adopted         |      93.8% |        77.4% |          -16.4 |
| eval_2025H2 | purchased                |      83.1% |         0.0% |          -83.1 |
| eval_2026H1 | purchased                |      93.5% |         0.0% |          -93.5 |

## 4. Bet type (purchased stage)

| bet_type |    n | stake_share |    roi |
| -------- | ---: | ----------: | -----: |
| wide     | 2489 |       41.1% |  88.0% |
| exacta   | 1877 |       33.0% |  77.1% |
| win      | 1666 |       25.9% | 101.4% |

## 5. Selector inversion (bought vs skipped)

- bought_roi: 87.86026501462743%
- skipped_roi: 0.0%
- inversion_pt: -87.86026501462743
- skipped_beats_bought: `False`

## 6. Questions (Q1-Q4)

- **Q1**: weak EV exclusion は、利益候補を落としていないか -> `True`
  - aggregate: excluded ROI 72.06670311645708% vs passed 82.16081981642147% (inversion -10.094116699964388pt); window inversions at weak_ev: 1
- **Q2**: gate は、通すべき候補より落とした候補のほうが高ROIになっていないか -> `False`
  - after_gate: excluded ROI 79.149280939842% vs passed 87.0905172413793% (inversion -7.941236301537302pt)
- **Q3**: selector は、購入候補より見送り候補のほうが高ROIになっていないか -> `False`
  - purchased stage に skipped ticket 0 件 (I5 系列). gate-failed pool ROI 79.149280939842% vs purchased 87.86026501462743% (selector skip counterfactual 不可).
- **Q4**: D6 の不振は bet_type 構成、特に wide 過多で説明できるか -> `False`
  - wide stake_share 41.1% · wide ROI 87.98994553833263% (purchased stage bet_type breakdown on frozen I5 OOF)

## 7. Verdict

- n1_verdict: `funnel_inversion_detected`
- diagnostic_only: `True`

> D6 failure is not fully explained by Layer1 score quality.
> Funnel-level inversion was evaluated on frozen I5 OOF.
> No production TOML change.
> No gate threshold adoption.
> No selector adoption.
> No bet composition change.
> No purchase logic change.

- next_step: **N2 I5 OOF + J3/K/L basket overlay offline backtest**

### 禁止 (継続)

- 本番 TOML 変更
- portfolio 差替
- gate 閾値採用
- selector 採用
- 券種構成本番変更
- 実購入ロジック変更
- adoption 判定
- 閾値 grid 最適化 (counterfactual diagnostic only)
