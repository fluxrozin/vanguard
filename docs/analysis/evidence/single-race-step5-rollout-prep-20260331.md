# single_race_opt 段階導入準備 詳細記録（2026-03-31）

## 1. 本記録の目的

本記録は、`single_race_opt` の段階導入（`P2-7 Step5`）に向けて、
2026-03-31 時点で完了した実装・検証・運用導線を詳細に残すための正本である。

以下を対象範囲とする。

1. モード統合（`P2-6`）で確定した責務分離
2. 全方位最適化 第1ラウンド（`P2-7 Step1-4`）の結果
3. 段階導入の運用証跡を残す実装（`P2-7 Step5` 事前準備）

## 2. 背景整理（なぜ Step5 が必要か）

`single_race_opt` は単体レース期待利益を最適化するため、`long_horizon` と目的が異なる。
そのため、採用判定は次の 2 層で分離する必要がある。

1. **単体性能**: `objective_score` / `expected_profit_p10` / 採択件数が改善しているか
2. **副作用**: `long_horizon` の週次運用（`stop` 連鎖、`n_bets` 急落）を悪化させないか

Step5 はこの 2 層を実運用 shadow で継続観測し、
採用/非採用を evidence として確定するためのフェーズである。

## 3. ここまでの実装詳細

### 3.1 `P2-6`（モード統合）で固定した事項

1. 目的関数分離:
   - `long_horizon`: 生存性優先
   - `single_race_opt`: 単体期待利益優先
2. 予算分離:
   - `single_race_max_bet_per_race` を単体モード正本とし、`max_bet_per_race` と独立
3. UI 導線:
   - `single_race_opt` 選択時のみ詳細オプションを表示
   - `保守 / 標準 / 攻め` プリセットを API 供給
4. ログ標準化:
   - `selector_mode`, `objective_score`, `expected_profit_*`, `concentration_share`, `gate_reasons`

### 3.2 `P2-7 Step1-4` の実装と成果物

1. objective/gate 設定化:
   - `PortfolioParams.single_race_objective_*`
   - `PortfolioParams.single_race_gate_*`
2. selector 切替:
   - `VANGUARD_SINGLE_RACE_SELECTOR_MODE` で `greedy/milp` 切替
3. 実験マトリクス:
   - `scripts/run_single_race_opt_experiments.py`
   - 成果物: `artifacts/backtest/single_race_opt_experiments_20260331.json`
4. 候補再スコア:
   - 成果物: `artifacts/backtest/single_race_opt_reopt_candidates_20260331.json`
5. shadow ガードレール検証:
   - `scripts/validate_single_race_shadow_guardrails.py`
   - 成果物: `artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_20260331.json`

### 3.3 `P2-7 Step5` 事前準備（本ラウンドで追加）

段階導入では「今週どの selector を使って監査したか」を週次成果物へ残す必要がある。
このため、次を追加した。

1. `scripts/run_weekly_pipeline.py`
   - `--single-race-selector-mode`（`"" | "greedy" | "milp"`）を追加
   - `analysis:mvp-weekly-summary` 呼び出しへ引数伝播
2. `scripts/mvp_weekly_summary.py`
   - `--single-race-selector-mode` を追加
   - 週次 JSON へ `single_race_opt_monitoring.selector_mode` を保存
3. テスト
   - `tests/unit/test_weekly_scripts.py` に引数解釈・週次 JSON 記録の検証を追加

## 4. Step5 実行手順（運用テンプレート）

### 4.1 週次パイプライン実行

```bash
uv run python scripts/run_weekly_pipeline.py \
  --week-label 2026w12 \
  --run-config-path <primary.toml> \
  --shadow-config-path <shadow.toml> \
  --single-race-selector-mode milp \
  --continue-on-primary-stop
```

### 4.2 週次成果物での確認項目

`artifacts/monitoring/mvp_weekly/<week>.json` を確認し、最低限次を満たすこと。

1. `single_race_opt_monitoring.selector_mode` が投入値と一致する
2. `operation_recommendation.action` の推移が監査可能である
3. `no_bet_rate`, `rollback_status`, `guardrail_triggered` が欠落していない

### 4.3 shadow 副作用の定例確認

```bash
uv run task analysis:validate-single-race-shadow-guardrails -- \
  --primary-progress-path <primary_progress.json> \
  --shadow-progress-path <shadow_progress.json> \
  --output-json <report.json>
```

判定では `additional_stop_weeks`, `mean_n_bets_ratio`,
`mean_no_bet_rate_delta` を継続監視すること。

## 5. 本ラウンドの品質確認

以下を実行し、全て成功した。

1. `uv run ruff check scripts/mvp_weekly_summary.py scripts/run_weekly_pipeline.py tests/unit/test_weekly_scripts.py`
2. `uv run pytest tests/unit/test_weekly_scripts.py -k "parse_args_continue_on_primary_stop or weekly_summary_includes_metrics_by_bet_type"`
3. `uv run task docs:lint`

## 6. 残課題（Step5 完了まで）

1. 次週実データで `single_race_opt + selector_mode=milp` を shadow 導入する
2. `validate-single-race-shadow-guardrails` を週次継続し、閾値逸脱の有無を確認する
3. 採用/非採用判定を `E-30` および `next-actions.md` へ反映する

## 7. 参照関係

1. モード統合記録:
   - `docs/analysis/evidence/single-race-mode-integration-20260331.md`
2. 全方位最適化 第1ラウンド:
   - `docs/analysis/evidence/single-race-opt-deep-optimization-20260331.md`
3. 実行計画と進捗:
   - `docs/analysis/next-actions.md`（`P2-7 Step5`）
4. 運用手順:
   - `docs/analysis/operations-guide.md` §13.4
