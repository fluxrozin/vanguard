# P2-7.1 Step5 監査（多週 shadow + milp 試行）— 2026-04-16

## 目的

`execution-backlog.md` の **P2-7.1** に沿い、(1) ゲート付き多週 shadow の再実行、(2) `single_race_opt` の **`milp` 週次試行**と guardrail JSON 出力、(3) 運用正本の `progress.json` / `2026w15.json` を **greedy ベースラインへ復元**する。

## 1. 多週 shadow（2026w06〜w15）

- **コマンド**: `analysis:run-weekly-shadow-batch`（`--iso-year 2026`・`--week-from 6`・`--week-to 15`・`--confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w15_test_end_20260412.csv`）
- **出力先**: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w06_w15_audit_20260416/`（`summary.md`・`summary.csv`・`detail_all_weeks.csv`）
- **ログ**: `artifacts/p45_runs/shadow_batch_2026w06_w15_20260416.log`

## 2. milp 週次試行（2026w15）

- **事前バックアップ**: `artifacts/p45_runs/progress_greedy_before_milp_20260416.json`・`mvp_weekly_2026w15_greedy_before_milp_20260416.json`
- **実行**: `analysis:run-weekly-pipeline`・`--week-label 2026w15`・`--single-race-selector-mode milp`・`--confirmed-odds-source` 同上・`--count-for-cg1`
- **ログ**: `artifacts/p45_runs/run_weekly_pipeline_2026w15_milp_20260416.log`
- **`mvp_weekly/2026w15.json`**: 試行後に `single_race_opt_monitoring.selector_mode=milp` を確認済み

## 3. `validate-single-race-shadow-guardrails`

| 出力 JSON                                                                 | 範囲         | 主な引数                                                                                |
| ------------------------------------------------------------------------- | ------------ | --------------------------------------------------------------------------------------- |
| `artifacts/p45_runs/validate_single_race_milp_w06_w15_20260416.json`      | 2026w06〜w15 | `--min-weekly-n-bets-ratio 0.5`・`--max-low-n-bets-ratio-weeks 2`・`--no-fail-on-check` |
| `artifacts/p45_runs/validate_single_race_milp_w15_selector_20260416.json` | 2026w15 のみ | `--expected-selector-mode milp`・`--no-fail-on-check`                                   |

いずれも **`overall_ok=true`**（一次ソースは各 JSON）。

## 4. 正本の復元と週次成果物の再整合

試行後、まず `artifacts/monitoring/mvp_weekly/progress.json` および `artifacts/monitoring/mvp_weekly/2026w15.json` を **§2 の greedy バックアップで上書き復元**した。続け **`run-weekly-pipeline` を milp なし（既定 selector）で 2026w15 を再実行**し、`2026w15_predictions_meta_week.csv`・`run_meta_path`・`progress.json` のエントリを **同一 greedy 週次**に揃えた（ログ: `artifacts/p45_runs/run_weekly_pipeline_2026w15_greedy_realign_20260416.log`）。復元直後の JSON だけでは週次 CSV と `run_meta` の参照が milp 試行のまま残りうるためである。

## 5. 改訂履歴

| 日付       | 内容     |
| ---------- | -------- |
| 2026-04-16 | 初版作成 |
