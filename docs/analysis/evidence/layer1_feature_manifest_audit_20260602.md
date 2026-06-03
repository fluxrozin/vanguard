# Layer1 feature manifest 監査

E1-short の `future_information=conditional_pass` 根拠を機械的に示す。

## E1-short 根拠

E1-short: pred_proba は legacy Layer1 walk-forward のまま。baseline TOML で include_odds=true のため odds/popularity 系特徴量が Layer1 学習に含まれる。購入判断 odds のみ t6 化済みだが pred_proba 生成入力の未来情報リスクは残る。§10.1 future_information=conditional_pass。E1b-full (use_pre_race_odds_t6_for_layer1) が必要。

**E1b-full 必須**: `True`

profitability_runner.ModelConfig.use_pre_race_odds_t6_for_layer1=true で walk-forward OOF を再生成し baseline_t6 を E1b-full 凍結する

## 窓別 manifest

| 窓        | include_odds | layer1_pure | odds 特徴量 | popularity 特徴量 | legacy odds 由来 |
| --------- | ------------ | ----------- | ----------- | ----------------- | ---------------- |
| 2023_2024 | True         | False       | True        | True              | True             |
| 2024_2025 | True         | False       | True        | True              | True             |

## odds / popularity 列

### 2023_2024 (profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024_v1)

- config: `configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024.toml`
- odds 列: `ability_vs_market, extra_eval_vs_market, extra_eval_x_odds_rank, implied_prob, log_odds, odds_rank_ratio, popularity`
- popularity 列: `popularity`
- Layer1 特徴量数: 61

### 2024_2025 (profitability_estimation_stage2_operation_neutral_hold_v52_2024_2025_v1)

- config: `configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v52_2024_2025.toml`
- odds 列: `ability_vs_market, extra_eval_vs_market, extra_eval_x_odds_rank, implied_prob, log_odds, odds_rank_ratio, popularity`
- popularity 列: `popularity`
- Layer1 特徴量数: 61
