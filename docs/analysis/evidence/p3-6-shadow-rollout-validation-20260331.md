# P3-6 Step4 shadow 導入検証テンプレート整備（2026-03-31）

> 証跡区分: 研究トラック（P3-6 Step4 準備）  
> 参照: `docs/analysis/evidence/p3-6-pipeline-integration-20260331.md`

## 1. 目的

`P3-6 Step4`（primary/shadow 並走 PoC）を安全に進めるため、  
`recommended_action` 連鎖と可変重み監査を同時に評価できる検証テンプレートを整備すること。

## 2. 実装

`scripts/validate_single_race_shadow_guardrails.py` に以下を追加した。

1. 可変重み監査オプション:
   - `--require-dynamic-blend-monitoring`
   - `--min-dynamic-selection-coverage`
   - `--min-selected-roi-delta`
2. selector mode 一致確認:
   - `--expected-selector-mode`
3. 出力拡張:
   - `dynamic_selection_coverage`
   - `mean_selected_roi_delta`
   - `selector_mode_match_ratio`
   - 週別の `shadow_dynamic_selection_available` / `shadow_selected_weight` / `shadow_selected_roi_delta`

## 3. テスト

`tests/unit/test_weekly_scripts.py` に 2 ケースを追加した。

1. 可変重み監査 + selector mode 一致で PASS するケース
2. selection 欠落 + selector mode 不一致で FAIL するケース

実行:

- `uv run pytest tests/unit/test_weekly_scripts.py -k "validate_single_race_shadow_guardrails_with_dynamic_blend"`

結果:

- `2 passed`

## 4. Step4 実行テンプレート（更新版）

1. 週次並走:
   - `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --continue-on-primary-stop --single-race-selector-mode milp --dynamic-blend-report-path "artifacts/models/p3_5_predictions_redesign/<ts>/redesign_report.json"`
2. guardrail 検証:
   - `uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path "artifacts/monitoring/mvp_weekly/progress.json" --shadow-progress-path "artifacts/monitoring/mvp_weekly/progress.json" --week-from "<YYYYwWW>" --week-to "<YYYYwWW>" --require-dynamic-blend-monitoring --expected-selector-mode milp --output-json "artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_<YYYYwWW>.json"`

補足:

- 単週検証テンプレートでは同一 progress を指定し、追加チェック（dynamic/selector 記録）の成立可否確認を主眼とする。
- 複数週検証では primary と shadow を分離出力した progress を入力し、`additional_stop_weeks` と `mean_n_bets_ratio` の回帰劣化を確認する。

## 5. 単週 PoC 実施結果（2026w13）

1. 実行:
   - `uv run task analysis:run-weekly-pipeline -- --week-label 2026w13 --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml --shadow-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml --continue-on-primary-stop --single-race-selector-mode milp --dynamic-blend-report-path artifacts/models/p3_5_predictions_redesign/20260331-102502/redesign_report.json`
2. 主要出力:
   - `artifacts/monitoring/mvp_weekly/2026w13.json`
   - `artifacts/monitoring/mvp_weekly/2026w13_dynamic_weight_selection.json`
   - `artifacts/monitoring/mvp_weekly/shadow_comparison/2026w13_shadow_comparison.csv`
3. 確認:
   - `2026w13.json` に `dynamic_blend_monitoring.selection_available=true` と `selected_weight=0.3` を記録した。
   - `2026w13_shadow_comparison.csv` では shadow の `delta_n_bets_vs_primary=-1`、`delta_roi_proxy_corrected_vs_primary=0.0` であった。
4. 補助検証:
   - `uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path artifacts/monitoring/mvp_weekly/progress.json --shadow-progress-path artifacts/monitoring/mvp_weekly/progress.json --week-from 2026w13 --week-to 2026w13 --require-dynamic-blend-monitoring --expected-selector-mode milp --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_2026w13_p36.json`
   - 結果: `overall_ok=true`、`dynamic_selection_coverage=1.0`、`selector_mode_match_ratio=1.0`。
