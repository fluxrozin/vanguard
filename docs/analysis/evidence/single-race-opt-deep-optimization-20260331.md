# single_race_opt 全方位最適化 第1ラウンド（2026-03-31）

## 1. 目的

`single_race_opt` の最適化余地を、以下 4 軸で同時に検証した。

1. objective/gate の設定化
2. CatBoost/rank 系アンサンブル重みの比較
3. 貪欲 vs MILP 選抜比較
4. `long_horizon` 側ガードレールへの副作用確認

## 2. 実装変更

### 2.1 objective/gate 設定化

- `PortfolioParams` に単体モード用 objective/gate パラメータを追加した。
  - `single_race_objective_*`
  - `single_race_gate_*`
  - `single_race_selector_mode`
- `single_race_optimizer` の戻り値を拡張し、以下監査指標を保持する。
  - `expected_profit_sum`
  - `expected_profit_median`
  - `expected_profit_p10`
  - `ticket_count`
  - `concentration_share`
  - `gate_passed`, `gate_reasons`

### 2.2 選抜方式の追加

- `optimize_single_race_tickets_milp` を追加した。
- `prediction_service` で `VANGUARD_SINGLE_RACE_SELECTOR_MODE` により `greedy` / `milp` を切替可能にした。

### 2.3 プリセット係数の外部化

- `VANGUARD_SINGLE_RACE_PRESET_PROFILE` (TOML 文字列) を追加した。
- `get_single_race_option_presets()` の係数を環境変数で上書き可能にした。

### 2.4 監査ログの標準化

- `single_race_opt` 実行時に、制約・objective・gate 状態を構造化ログへ出力するようにした。

## 3. 実験コマンド

### 3.1 モデル/アンサンブル/選抜方式マトリクス

```bash
uv run python scripts/run_single_race_opt_experiments.py \
  --predictions "artifacts/backtest/unified_opt_p24_stepc_catboost_independent_2025/20260331-100944/predictions.csv" \
               "artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_2025/20260331-111713/predictions.csv" \
  --lgbm-weights "1.0,0.98,0.95,0.90" \
  --selector-modes "greedy,milp" \
  --max-races 300 \
  --output-json "artifacts/backtest/single_race_opt_experiments_20260331.json"
```

### 3.2 long_horizon 側ガードレール比較

```bash
uv run python scripts/validate_single_race_shadow_guardrails.py \
  --primary-progress-path "artifacts/monitoring/mvp_weekly/primary_opscheck/progress_primary_opscheck.json" \
  --shadow-progress-path "artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json" \
  --week-from 2026w06 \
  --week-to 2026w13 \
  --min-n-bets-ratio 0.6 \
  --output-json "artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_20260331.json"
```

## 4. 結果要約

### 4.1 マトリクス結果（300 race）

成果物: `artifacts/backtest/single_race_opt_experiments_20260331.json`

- StepC 系（independent）:
  - `lgbm_weight=1.0` が最良（`mean_objective_score=634.7055`）
  - 重みを 0.98/0.95/0.90 に下げると `mean_objective_score` は低下した
- StepE 系（blend w098）:
  - 指定重み帯では指標差がほぼ同一で、明確な優位差は確認できなかった
- 選抜方式:
  - 今回の制約セットでは `greedy` と `milp` の集計値は同値であった
  - ただしユニットテストで反例ケースを固定し、`milp` が `greedy` を上回る条件が存在することを確認した

### 4.1b 再最適化候補順位（StepA〜StepE）

成果物: `artifacts/backtest/single_race_opt_reopt_candidates_20260331.json`

- mean objective 上位:
  1. `stepa_rank_only_2025` = `634.705`
  2. `stepc_catboost_independent_2025` = `634.705`
  3. `stepe_catboost_blend_w098_2025` = `633.565`
- 下位分位（p10）優位:
  - `stepd_catboost_blend_w090_2025` が `p10=361.490`
  - `stepe_catboost_blend_w098_w13` が `p10=358.902`
- 判定:
  - 平均最適化では `stepa/stepc` が優位
  - 下位分位重視では `stepd(w090)`/`stepe(w13)` が候補
  - 採用は Step5（実運用 shadow）で最終判定する

### 4.2 ガードレール検証（w06-w13）

成果物: `artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_20260331.json`

- `overall_ok=true`
- `additional_stop_weeks=-6`（candidate 側で stop 週が減少）
- `mean_n_bets_ratio=0.6458`（しきい値 0.6 を満たす）
- `mean_no_bet_rate_delta=0.0`

## 5. 採否と次アクション

### 5.1 採用済み

1. objective/gate 設定化
2. selector 切替（`greedy`/`milp`）
3. プリセット係数外部化
4. 監査ログ標準化
5. 実験・ガードレール検証スクリプト導入

### 5.2 継続（未完）

1. `P2-7 Step5`: 単体モード限定の段階導入と週次監査の継続
2. 段階導入の実施要領と証跡仕様は
   `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md` を参照する
