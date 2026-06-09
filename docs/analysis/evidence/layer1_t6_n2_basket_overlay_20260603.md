# Phase N2: I5 OOF + basket overlay offline backtest

- generated_at: `2026-06-03T10:23:57.413185+00:00`
- source_phase: `I5`
- analysis_phase: `N2`
- input_oof: `frozen_i5`
- plan: `docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md`
- n2_verdict: `overlay_insufficient_for_d6_gate`
- diagnostic_only: `True`

## 1. Overlay universe

| metric                        | value |
| ----------------------------- | ----: |
| after_gate tickets            |  6032 |
| D6 purchased tickets          |  6032 |
| overlay universe (J3 matched) |  5416 |
| eval races                    |  3186 |
| baseline ticket ROI           | 87.9% |

## 2. D6 gate reference (I5 fixed)

| metric             | value |
| ------------------ | ----: |
| D6 ROI (I5 preset) | 87.9% |
| window min ROI     | 83.1% |

## 3. Scenario comparison

| scenario                      | ticket ROI | vs baseline | window min | purchase rate | overlap | gate proxy |
| ----------------------------- | ---------: | ----------: | ---------: | ------------: | ------: | ---------- |
| N2_D6_i5_baseline             |      87.9% |      +0.0pt |      83.1% |         37.0% |  100.0% | `False`    |
| N2_D6_i5_L2_overlay           |      67.8% |     -20.1pt |      57.3% |         35.3% |   33.8% | `False`    |
| N2_D6_i5_P1_wide_top3_overlay |      69.9% |     -18.0pt |      62.3% |         23.3% |   18.4% | `False`    |
| N2_D6_i5_L2_without_exacta    |      69.9% |     -18.0pt |      62.3% |         23.3% |   18.4% | `False`    |
| N2_D6_i5_win_only             |     100.3% |     +12.5pt |      89.7% |         29.5% |   25.2% | `False`    |
| N2_D6_i5_win_plus_wide        |      90.2% |      +2.3pt |      78.2% |         33.5% |   60.7% | `False`    |

## 4. Primary overlays — bet type stake share

### N2_D6_i5_baseline

| bet_type | stake_share |    roi |    n |
| -------- | ----------: | -----: | ---: |
| exacta   |       31.1% |  77.1% | 1877 |
| wide     |       41.3% |  88.0% | 2489 |
| win      |       27.6% | 101.4% | 1666 |

### N2_D6_i5_L2_overlay

| bet_type | stake_share |   roi |    n |
| -------- | ----------: | ----: | ---: |
| exacta   |       45.6% | 65.3% |  929 |
| wide     |       54.4% | 69.9% | 1109 |

### N2_D6_i5_P1_wide_top3_overlay

| bet_type | stake_share |   roi |    n |
| -------- | ----------: | ----: | ---: |
| wide     |      100.0% | 69.9% | 1109 |

## 5. Skipped opportunity (overlay universe)

| scenario                      | selected ROI | skipped ROI |   delta |
| ----------------------------- | -----------: | ----------: | ------: |
| N2_D6_i5_L2_overlay           |        67.8% |       99.5% | -31.7pt |
| N2_D6_i5_P1_wide_top3_overlay |            - |           - |       - |

## 6. Verdict

- n2_verdict: `overlay_insufficient_for_d6_gate`
- rationale: primary overlays below D6 baseline: L2/P1 best=P1_wide_core_top3_overlay 69.9% vs baseline 87.9% (delta -18.0pt)

## 7. Prohibition / next step

- next_step: N3 strategy-layer integrated 4-preset re-backtest
- No production TOML change.
- No portfolio replacement.
- No gate threshold adoption.
- No purchase logic change.

- 本番 TOML 変更
- portfolio 差替
- gate 閾値採用
- purchase logic 変更
- adoption 判定
- 本番 shadow run 本番化
