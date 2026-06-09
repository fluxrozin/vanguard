# Phase N4: D6 gate re-evaluation · Phase N closure

- generated_at: `2026-06-03T10:34:47.308609+00:00`
- source_phase: `I5`
- analysis_phase: `N4`
- input_oof: `frozen_i5`
- plan: `docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md`
- n4_verdict: `d6_gate_recheck_failed`
- e5_reopen: `not_approved`
- adoption: `not_approved`
- production_activation: `not_approved`
- phase_n_closure: `phase_n_closed_ng`
- diagnostic_only: `True`

## 1. Phase N summary (N0–N4)

| step    | verdict                                 |
| ------- | --------------------------------------- |
| N0      | `consensus_fixed`                       |
| N1      | `funnel_inversion_detected`             |
| N2      | `overlay_insufficient_for_d6_gate`      |
| N3      | `win_focus_signal_found_but_gate_unmet` |
| N4      | `d6_gate_recheck_failed`                |
| closure | `phase_n_closed_ng`                     |

## 2. D6 gate re-check (I5 frozen unified)

- I5 gate artifact all_passed: `False`
- N4 re-check all_passed: `False`

| metric              | minimum              |   value | passed |
| ------------------- | -------------------- | ------: | ------ |
| compliance_passed   | true                 |    1.00 | `PASS` |
| D6 ROI (%)          | >= 100 (理想 >= 105) |   87.86 | `NG`   |
| D6 購入率 (%)       | >= 5                 |   37.01 | `PASS` |
| D6 窓別 ROI         | 片窓 90% 未満なし    |   83.09 | `NG`   |
| D6 Max DD vs v3 (%) | v3 より悪化しない    | -295.78 | `PASS` |
| D6 ROI 理想 (%)     | >= 105 (参考)        |   87.86 | `NG`   |

## 3. N4 judgment table (required)

| target                | status              | detail                                                                                                         |
| --------------------- | ------------------- | -------------------------------------------------------------------------------------------------------------- |
| I5 current D6         | `gate_ng`           | ROI 87.9% · window min 83.1% · gate all passed=False                                                           |
| N3 win_focus          | `sensitivity_only`  | ROI 100.3% (OK=True) · window min 89.7% (OK=False) · ROI >= 100% だが window min < 90% のため sensitivity only |
| N3 win+wide           | `gate_ng`           | ROI 90.2% < 100% · window min 78.2%                                                                            |
| L2/P1 overlay         | `excluded`          | N2/N3 固定除外 · L2 67.8% · P1 69.9% · skipped=99.5292564892213%                                               |
| 4 preset portfolio    | `no_pass_candidate` | portfolio ROI 80.9% · N3 verdict=win_focus_signal_found_but_gate_unmet · pass candidate=False                  |
| E5 reopen             | `not_approved`      | D6 gate 未達 · N3 counterfactual に valid pass candidate なし                                                  |
| adoption              | `not_approved`      | Phase N 正式クローズ NG · freeze / 本番反映不可                                                                |
| production activation | `not_approved`      | 本番 TOML / portfolio / 購入ロジック変更なし                                                                   |

## 4. N2 fixed premise

- L2/P1 overlay is insufficient for D6 gate remediation. Do not promote L2/P1 overlay to production strategy. Win-only signal is real but sensitivity-only because gate proxy remains false.

## 5. Conclusion

- N4 verdict: d6_gate_recheck_failed
- I5 D6 remains below the D6 adoption gate.
- N3 counterfactuals did not produce a valid pass candidate.
- Win-focus signal reached ROI >= 100% but failed the window-min criterion and remains sensitivity-only.
- L2/P1 overlays remain rejected for D6 remediation.
- E5 reopening is not approved.
- No production TOML change.
- No portfolio replacement.
- No gate threshold adoption.
- No selector adoption.
- No bet composition production change.
- No purchase logic change.

- rationale: I5 D6 gate re-check NG (ROI 87.9%, window min 83.1%). N3 verdict=win_focus_signal_found_but_gate_unmet. No valid E5 pass candidate.

## 6. Next lanes (outside Phase N)

- P0 / Doctrine W1 (w23 DB 到達後)
- 新 selector 設計 / preset 再設計の上位方針検討
- Phase M 日次 shadow 継続 (定義変更なし)

## 7. Prohibition (continued)

- 本番 TOML 変更
- portfolio 差替
- gate 閾値採用
- selector 採用
- 券種構成本番変更
- 実購入ロジック変更
- adoption 判定
- 本番 shadow run 本番化
- Phase M L2 slice 定義変更
