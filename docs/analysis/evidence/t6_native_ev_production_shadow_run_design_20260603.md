# Phase L: production-like shadow run design

- generated_at: `2026-06-03T03:53:05.881761+00:00`
- plan: `docs/history/plans/phase-remediation/v33_phase_l_shadow_run_design.md`
- phase: `L02_full_bt_shadow_run_design`
- run_mode: `full_bt` (n_tickets=37643)

## Disclaimer

> This is not adoption. This is not production activation. This does not change gate, bet composition, stake sizing, or purchase logic.
> 本診断は adoption / 本番投入ではない。gate・券種構成・stake sizing・実購入ロジックは変更していない。

## 1. 横断比較

| scenario                        | role        | ticket ROI | Δ L0 | race recovery | stake util | max DD | worst roll | skip Δ | t/race            |
| ------------------------------- | ----------- | ---------- | ---- | ------------- | ---------- | ------ | ---------- | ------ | ----------------- |
| L0_baseline_shadow              | baseline    | 81.0%      | —    | 82.4%         | 82.2%      | -19.1% | 46.9%      | —      | 11.82626453031731 |
| L1_wide_core_top3_shadow        | primary     | 81.9%      | 0.9% | 82.6%         | 91.7%      | -17.8% | 17.9%      | 1.0%   | 2.75              |
| L2_combined_conservative_shadow | primary     | 82.0%      | 1.0% | 82.3%         | 67.0%      | -17.8% | 21.0%      | 4.6%   | 3.35748031496063  |
| L3_wide_core_top1_sensitivity   | sensitivity | 87.6%      | 6.6% | 87.7%         | 100.0%     | -13.2% | 13.6%      | 7.8%   | 1.0               |

## 2. scenario 詳細

### L0_baseline_shadow

- role: `baseline`
- stake utilization: mean 82.2% (budget 12 units/race)
- drawdown: max -19.1% · losing streak 26 races · cumulative profit -7182.5 units
- rolling_50_races: worst 46.9% · latest 67.4%
- rolling_100_races: worst 54.8% · latest 83.4%
- rolling_250_races: worst 68.4% · latest 84.1%
- skipped opportunity: selected 81.0% · skipped — · Δ —
- bet-type contribution:
  - exacta: profit share 22.4% · ROI 72.6%
  - quinella: profit share 1.7% · ROI 91.3%
  - wide: profit share 65.3% · ROI 81.3%
  - win: profit share 10.6% · ROI 86.3%
- window ROI spread: 0.2%

### L1_wide_core_top3_shadow

- role: `primary`
- stake utilization: mean 91.7% (budget 3 units/race)
- drawdown: max -17.8% · losing streak 27 races · cumulative profit -1207.3 units
- rolling_50_races: worst 17.9% · latest 59.9%
- rolling_100_races: worst 40.6% · latest 93.1%
- rolling_250_races: worst 62.6% · latest 87.0%
- skipped opportunity: selected 81.9% · skipped 80.9% · Δ 1.0%
- bet-type contribution:
  - wide: profit share 100.0% · ROI 81.9%
- window ROI spread: 3.1%

### L2_combined_conservative_shadow

- role: `primary`
- stake utilization: mean 67.0% (budget 5 units/race)
- drawdown: max -17.8% · losing streak 20 races · cumulative profit -1903.1999999999998 units
- rolling_50_races: worst 21.0% · latest 59.0%
- rolling_100_races: worst 37.7% · latest 85.1%
- rolling_250_races: worst 57.4% · latest 89.5%
- skipped opportunity: selected 82.0% · skipped 77.4% · Δ 4.6%
- bet-type contribution:
  - exacta: profit share 30.8% · ROI 77.7%
  - quinella: profit share 5.1% · ROI 92.0%
  - wide: profit share 64.1% · ROI 81.9%
- window ROI spread: 2.1%

### L3_wide_core_top1_sensitivity

- role: `sensitivity`
- stake utilization: mean 100.0% (budget 1 units/race)
- drawdown: max -13.2% · losing streak 38 races · cumulative profit -304.39999999999986 units
- rolling_50_races: worst 13.6% · latest 89.8%
- rolling_100_races: worst 27.6% · latest 102.8%
- rolling_250_races: worst 49.8% · latest 75.2%
- skipped opportunity: selected 87.6% · skipped 79.8% · Δ 7.8%
- bet-type contribution:
  - wide: profit share 100.0% · ROI 87.6%
- window ROI spread: 2.3%

## 4. L0.2 full BT sanity check

- l02_complete: `True` (14/14 checks)
- note: diagnostic only; l02_complete does not mean adoption

| check                           | passed | detail                                                                                                                   |
| ------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------ |
| full_bt_mode                    | `True` | {"max_races_per_window": 0, "n_tickets_in_frame": 37643}                                                                 |
| disclaimer_present              | `True` | {"en": true}                                                                                                             |
| no_adoption_verdict             | `True` | {"scanned_keys": ["adoption_verdict", "production_activation", "shadow_verdict"]}                                        |
| schema_completeness             | `True` | ok                                                                                                                       |
| k_slice_reproduction            | `True` | [{"k_scenario": "K0_baseline", "l_scenario": "L0_baseline_shadow", "k_n_tickets": 37643, "l_n_tickets": 37643, "k_tic... |
| l1_roi_improvement_vs_l0        | `True` | {"roi_delta_vs_baseline": 0.008779737345567917}                                                                          |
| l2_roi_improvement_vs_l0        | `True` | {"roi_delta_vs_baseline": 0.009915272012280818}                                                                          |
| l1_drawdown_not_worse_than_l0   | `True` | {"l0_max_drawdown": -0.19071540525462902, "l1_max_drawdown": -0.17751583910416976}                                       |
| l2_drawdown_not_worse_than_l0   | `True` | {"l0_max_drawdown": -0.19071540525462902, "l2_max_drawdown": -0.17833958724202625}                                       |
| l2_wide_not_dominating          | `True` | {"wide_profit_share": 0.6414347492501918, "max_allowed": 0.7}                                                            |
| l1_skipped_not_inverted         | `True` | {"selected_minus_skipped": 0.009535454537949017}                                                                         |
| l2_skipped_not_inverted         | `True` | {"selected_minus_skipped": 0.04649978751732964}                                                                          |
| rolling_roi_no_extreme_collapse | `True` | {"L1_wide_core_top3_shadow": {"worst_rolling_roi": 0.17925925925925928, "floor": 0.1, "passed": true}, "L2_combined_c... |
| window_roi_spread_acceptable    | `True` | {"L1_wide_core_top3_shadow": {"roi_spread_across_windows": 0.030988988971970666, "max_allowed": 0.15}, "L2_combined_c... |

## 5. 禁止 (継続)

- adoption / production activation
- gate 閾値変更
- score / top-k 再探索
- 券種構成の本番変更
- stake sizing 最適化
- 実購入ロジック変更
