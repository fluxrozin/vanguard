# Phase L0.3: L1/L2 shadow run stability review

- generated_at: `2026-06-03T04:01:20.378886+00:00`
- plan: `docs/history/plans/phase-remediation/v33_phase_l_shadow_run_design.md`
- l02_evidence: `artifacts/monitoring/t6_native_ev_production_shadow_run_design_20260603.json`
- l02_complete: `True`

## Disclaimer

> This is not adoption. This is not production activation. This does not change gate, bet composition, stake sizing, or purchase logic.
> 本診断は adoption / 本番投入ではない。gate・券種構成・stake sizing・実購入ロジックは変更していない。

## 1. Scenario 位置づけ (L0.3 固定)

| scenario                        | role          | verdict                                 |
| ------------------------------- | ------------- | --------------------------------------- |
| L0_baseline_shadow              | `baseline`    | `monitor_only`                          |
| L1_wide_core_top3_shadow        | `comparator`  | `keep_as_simple_shadow_baseline`        |
| L2_combined_conservative_shadow | `primary`     | `primary_shadow_run_candidate`          |
| L3_wide_core_top1_sensitivity   | `sensitivity` | `sensitivity_only_due_to_thin_coverage` |

## 2. L1 vs L2 比較軸

| 軸                     | L1     | L2               | 観点                             |
| ---------------------- | ------ | ---------------- | -------------------------------- |
| roi_delta_vs_l0        | 0.9%   | 1.0%             | ほぼ同等、L2 やや上              |
| max_drawdown           | -17.8% | -17.8%           | 同等                             |
| skipped_delta          | 1.0%   | 4.6%             | L2 優位                          |
| mean_stake_utilization | 91.7%  | 67.0%            | L1 は厚い、L2 は抑制的           |
| worst_rolling_roi      | 17.9%  | 21.0%            | L1/L2 とも L0.2 floor 以上       |
| tickets_per_race       | 2.75   | 3.35748031496063 | L1 は wide 中心で薄い、L2 は複合 |

- L1: 補助ワイド型 · 解釈容易性高
- L2: 保守 basket 型 · 次段階 shadow-run 主候補
- note: L2 ROI 改善幅は大きくない; primary_shadow_run_candidate は adoption ではない

## 3. L2 bet-type share (ticket / stake / profit / payout)

- wide: ticket 63.7% · stake 63.7% · profit 64.1% · payout 63.7%

| bet_type | ticket | stake | profit | payout |
| -------- | ------ | ----- | ------ | ------ |
| exacta   | 25.0%  | 24.9% | 30.8%  | 23.6%  |
| quinella | 11.4%  | 11.4% | 5.1%   | 12.8%  |
| wide     | 63.7%  | 63.7% | 64.1%  | 63.7%  |

## 4. worst rolling ROI (L1 vs L2)

- L1 worst rolling ROI: 17.9%
- L2 worst rolling ROI: 21.0%
- L2 not worse than L1: `True`

## 5. L2 exacta outlier check

- top1 hit profit share: -6.5%
- top3 hit profit share: -18.2%
- outlier_driven: `False` · passed: `True`

## 6. L0.4 進行可否

- ready_for_l04: `True` (9/9 checks)
- note: ready_for_l04 does not mean adoption

- l02_evidence_complete: `True`
- l2_primary_candidate_fixed: `True`
- l1_comparator_retained: `True`
- l3_sensitivity_maintained: `True`
- l2_wide_not_dominating_profit: `True`
- l2_skipped_not_degraded: `True`
- l2_drawdown_not_worse_than_l0: `True`
- l2_exacta_not_outlier_driven: `True`
- no_adoption_verdict: `True`

## 7. Phase L 暫定整理

- primary: `L2_combined_conservative_shadow`
- comparator: `L1_wide_core_top3_shadow`
- sensitivity: `L3_wide_core_top1_sensitivity`
- baseline: `L0_baseline_shadow`
- adoption: `not_approved`
- next_step: `L04_phase_l_conclusion_freeze`

## 8. 禁止 (継続)

- adoption / production activation
- gate / slice / top-k / stake budget 変更
- verdict 閾値の後付け調整
