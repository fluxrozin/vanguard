# Phase N3: I5 integrated 4-preset strategy counterfactual

- generated_at: `2026-06-03T10:31:09.610500+00:00`
- source_phase: `I5`
- analysis_phase: `N3`
- input_oof: `frozen_i5`
- plan: `docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md`
- n3_verdict: `win_focus_signal_found_but_gate_unmet`
- diagnostic_only: `True`

## 1. N2 fixed conclusion (N3 premise)

- L2/P1 rejected for D6 remediation: `True`
- win-only sensitivity only: `True`
- Phase M L2 slice unchanged: `True`
- summary: L2/P1 overlay is insufficient for D6 gate remediation. Do not promote L2/P1 overlay to production strategy. Win-only signal is real but sensitivity-only because gate proxy remains false.

## 2. I5 4-preset snapshot (current)

| preset   |   ROI | window min | purchase rate |   max DD | D6 gate proxy |
| -------- | ----: | ---------: | ------------: | -------: | ------------- |
| standard | 58.8% |      56.7% |         41.0% | -1309.8% | `None`        |
| v3       | 84.7% |      82.9% |         63.7% | -1348.3% | `None`        |
| D3       | 88.8% |      86.0% |         25.9% |  -215.4% | `None`        |
| D6       | 87.9% |      83.1% |         37.0% |  -295.8% | `False`       |

- portfolio ROI (4 preset sum): **80.9%**
- preset ROI spread: 30.0pt

## 3. D6 gate reference (I5 fixed)

| metric          |   value |
| --------------- | ------: |
| D6 ROI          |   87.9% |
| window min ROI  |   83.1% |
| gate all passed | `False` |

## 4. Scenario comparison

| scenario                               | role                     | D6/cf ROI | window min | purchase rate | gate proxy | sensitivity |
| -------------------------------------- | ------------------------ | --------: | ---------: | ------------: | ---------- | ----------- |
| N3_i5_current_4preset                  | baseline                 |     87.9% |      83.1% |         37.0% | `False`    | `False`     |
| N3_i5_d6_baseline_only                 | d6_reference             |     87.9% |      83.1% |         37.0% | `False`    | `False`     |
| N3_i5_win_focus_sensitivity            | sensitivity              |    100.3% |      89.7% |         29.5% | `None`     | `True`      |
| N3_i5_win_plus_wide_sensitivity        | sensitivity              |     90.2% |      78.2% |         33.5% | `None`     | `True`      |
| N3_i5_no_l2_overlay                    | n2_conclusion_fixed      |     87.9% |          - |             - | `None`     | `False`     |
| N3_i5_preset_rebalanced_counterfactual | counterfactual_portfolio |     90.2% |          - |             - | `False`    | `False`     |

## 5. Preset rebalanced counterfactual (D6 → win+wide)

- D6 baseline ROI: 87.9%
- D6 counterfactual ROI: 90.2%
- delta: +2.3pt
- portfolio ROI after rebalance: 81.5%

## 6. No L2 overlay (N2 fixed)

- L2 overlay ROI: 67.8% (delta -20.1pt vs D6 baseline)
- P1 overlay ROI: 69.9%
- L2 skipped ROI: 99.5%

## 7. Verdict

- n3_verdict: `win_focus_signal_found_but_gate_unmet`
- rationale: win_focus ROI 100.3% >= 100% だが gate proxy False (window min 89.72791798107255% < 90.0% 等). 単独採用不可 · sensitivity only.

## 8. Prohibition / next step

- next_step: N4 D6 gate re-evaluation → E5 可否
- No production TOML change.
- No portfolio replacement.
- No gate threshold adoption.
- No purchase logic change.
- Phase M L2 slice definition unchanged.

- 本番 TOML 変更
- portfolio 差替
- gate 閾値採用
- selector 採用
- 券種構成本番変更
- 実購入ロジック変更
- adoption 判定
- Phase M L2 slice 定義変更
