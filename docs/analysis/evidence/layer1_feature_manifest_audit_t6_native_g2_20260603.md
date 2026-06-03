# Layer1 feature manifest 監査

E1b-full: 全窓で `use_pre_race_odds_t6_for_layer1=true` かつ legacy odds 由来特徴量なし。§10.1 future_information は G2 設計監査で合格。

## E1b-full 状態

全 baseline 窓で `legacy_odds_derived_features_present=false`。
pred_proba 生成入力は pre-race t6 観測のみの前提。
正本: `docs/analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md`

**E1b-full 必須**: `False`

## 窓別 manifest

| 窓          | include_odds | layer1_pure | t6 Layer1 | odds 特徴量 | popularity 特徴量 | legacy odds 由来 |
| ----------- | ------------ | ----------- | --------- | ----------- | ----------------- | ---------------- |
| eval_2025H2 | True         | False       | True      | True        | True              | False            |
| eval_2026H1 | True         | False       | True      | True        | True              | False            |

## odds / popularity 列

### eval_2025H2 (profitability_t6_native_wf_eval_2025H2_v52_v1)

- config: `configs/backtest/profitability_t6_native_wf_eval_2025H2_v52.toml`
- odds 列: `ability_vs_market, extra_eval_vs_market, extra_eval_x_odds_rank, implied_prob, log_odds, odds_rank_ratio, popularity`
- popularity 列: `popularity`
- Layer1 特徴量数: 61

### eval_2026H1 (profitability_t6_native_wf_eval_2026H1_v52_v1)

- config: `configs/backtest/profitability_t6_native_wf_eval_2026H1_v52.toml`
- odds 列: `ability_vs_market, extra_eval_vs_market, extra_eval_x_odds_rank, implied_prob, log_odds, odds_rank_ratio, popularity`
- popularity 列: `popularity`
- Layer1 特徴量数: 61
