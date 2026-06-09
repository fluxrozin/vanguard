# Phase M: shadow run observation (20260605)

- generated_at: `2026-06-05T06:38:05.508200+00:00`
- approach: `t6_native_ev_shadow_run_execution` / `t6_native_ev_shadow_run_execution_v1`
- plan: `docs/history/plans/phase-remediation/v34_phase_m_shadow_run_execution_design.md`
- pre_race: `artifacts/shadow_run/pre_race/t6_native_ev_shadow_tickets_20260605.json`

## Disclaimer

> This is not adoption. This is not production activation. This does not change gate, bet composition, stake sizing, or purchase logic.
> 本実行設計は adoption / 本番投入ではない。gate・券種構成・stake sizing・実購入ロジックは変更していない。
> **not adoption** · **no purchase logic change** · **no production activation**

## 1. operational verdict

- m04_verdict: `initial_shadow_run_operationally_valid`
- adoption: `not_approved`
- production_activation: `not_approved`
- purchase_logic_change: `none`
- gate_change: `none`
- stake_sizing_change: `none`
- scenario_definition_change: `none`
- next_step: `continue_shadow_observation_or_return_to_P0_track`

Phase M observation run completed. L2/L1/L3/L0 were executed in non-purchase shadow mode. No purchase logic was connected.

## 2. pre-race summary

- input_data_hash: `1afd1b2561d04aff8454509e1ba11dae906e790c159b2787504c041acf3cd759`
- scenario_definition_hash: `392b4819ff3ee5f77df5a45f3b1725840440c95eaaecc8cfe61022f51f1a3c48`
- n_shadow_tickets: 57558
- tickets_by_scenario: {'L0_baseline_shadow': 37643, 'L1_wide_core_top3_shadow': 6787, 'L2_combined_conservative_shadow': 10660, 'L3_wide_core_top1_sensitivity': 2468}

## 3. post-race comparison

| scenario                        | role        | ticket ROI |  Δ L0 | n_tickets | n_races |
| ------------------------------- | ----------- | ---------: | ----: | --------: | ------: |
| L0_baseline_shadow              | baseline    |      80.9% | +0.0% |     37643 |    3183 |
| L1_wide_core_top3_shadow        | comparator  |      82.2% | +1.3% |      6787 |    2468 |
| L2_combined_conservative_shadow | primary     |      82.1% | +1.2% |     10660 |    3175 |
| L3_wide_core_top1_sensitivity   | sensitivity |      87.7% | +6.7% |      2468 |    2468 |

## 4. M0.4 audit flags

| flag                                 | value |
| ------------------------------------ | ----- |
| pre_race_generated_before_settlement | True  |
| pre_race_artifact_exists             | True  |
| settlement_reads_pre_race_artifact   | True  |
| all_purchase_executed_false          | True  |
| scenario_hash_consistent             | True  |
| input_hash_present                   | True  |
| scenario_count_expected              | True  |
| ticket_id_deterministic              | True  |
| settlement_join_coverage_pct         | 100.0 |
| settlement_join_coverage_ok          | True  |

- settlement_join_coverage: 100.0%
- m04_operationally_valid: True

## 5. operational checks

- passed: 7/7 · all_passed=True

| check_id                 | passed | detail                                                                           |
| ------------------------ | ------ | -------------------------------------------------------------------------------- |
| non_purchase_guaranteed  | True   | {"n_tickets": 57558}                                                             |
| pre_race_audit_fields    | True   | {"phase": "M_pre_race"}                                                          |
| reproducibility          | True   | {"available": true, "passed": true, "n_original": 57558, "n_regenerated": 575... |
| l2_stability_vs_l0       | True   | {"l2_roi_delta_vs_baseline": 0.012269142126641541, "floor": -0.05}               |
| l2_coverage              | True   | {"n_races": 3175, "n_tickets": 10660, "min_races": 10}                           |
| outlier_explainability   | True   | {"top1_hit_profit_share": 0.0, "max_abs_share": 0.85}                            |
| operability_report_ready | True   | {"settled_rows": 57558}                                                          |

## 6. 禁止 (継続)

- 実購入しない
- IPAT / Playwright / 投票連携しない
- gate を変更しない
- 券種構成を変更しない
- stake sizing を最適化しない
- L1/L2/L3 の slice 定義を変更しない
- ROI を見て閾値を調整しない
- adoption / production activation 判定を出さない
