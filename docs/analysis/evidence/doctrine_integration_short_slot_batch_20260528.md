# Doctrine Integration — 短スロット一括実行（優先度 A）— 2026-05-28

## 概要

推奨フロー（日次監視 → P4 Hard 層 B）の着手証跡である。forward 未到達のため層 A は未実行。

## 1. プローブ・監視

| #   | コマンド                                            | 結果                                   | exit |
| --- | --------------------------------------------------- | -------------------------------------- | ---- |
| 1   | `uv run task analysis:probe-doctrine-forward-weeks` | `w1_ready: false`, `db_ready_count: 0` | 2    |
| 2   | `uv run task analysis:probe-p6-skip-races`          | `any_skip: false`                      | 0    |
| 3   | `uv run task analysis:check-doctrine-w1-preflight`  | `ready: true`, `w1_week: 2026w23`      | 0    |

### forward probe

```json
{
  "db_ready_count": 0,
  "first_db_ready_week": null,
  "w1_ready": false
}
```

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

## 2. 層 B 着手（同日）

| 作業           | コマンド / 出力                                                                                                                              |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| P4 Hard Optuna | `uv run python -m vanguard.analysis.portfolio_optimizer --doctrine-alpha-stage hard --enforce-doctrine-bounds-sampling --trials 50 --jobs 4` |
| 出力ルート     | `artifacts/portfolio_opt/hard_20260528/`                                                                                                     |
| ログ           | `logs/p4_hard_optuna_20260528.log`                                                                                                           |
| 完了後         | Shadow replay（firm_bounded vs hard）→ [P4 Hard evidence](./doctrine_integration_P4_hard_bounded_20260528.md)（Optuna 完走後に起票）         |

## 解釈

- w23–w26 DB **0 行** — 層 A weekly は未実行（正しい）
- P6 SKIP 週なし
- W1 preflight **PASS** — DB 到達後に `bash scripts/run_doctrine_layer_a_weekly.sh 2026w23`
- P0 w22（5/25–5/31）は週末反映待ち — [P0 data wait](./doctrine_integration_p0_w22_data_wait_20260526.md)

## 追記（2026-05-28 — Optuna 中断・再開）

| 項目     | 値                                                                                                                                                           |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 中断時   | **36/50** trial 完了（`optuna_study.db` のみ・`best_portfolio_config.toml` 未出力）                                                                          |
| 再開     | 同一 `--output-root` + `--trials 50` → `remaining=14`（`load_if_exists=True`）                                                                               |
| 再開 #2  | **約 1 分で再中断** — DB は COMPLETE **36** / RUNNING **8** のまま（`best_portfolio_config.toml` 未出力）                                                    |
| エラー   | `UpdateFinishedTrialError`（trial 48–51）— 手動 FAIL した trial を `--jobs 4` が再利用し `set_user_attr` が失敗                                              |
| 復旧     | `--trials 36 --jobs 1` で **best 書き出しのみ**（COMPLETE 36 件・best score **≈0.389**）— `artifacts/portfolio_opt/hard_20260528/best_portfolio_config.toml` |
| 残り 14  | 新規 study 推奨（`--jobs 1`）または 36 件で層 B 先行可                                                                                                       |
| 50t 完走 | **COMPLETE 50**（`--jobs 1`・FAIL 16 件削除後）— best trial **36** OOF ≈1.056                                                                                |
| 層 B     | replay **PASS** / gate10 **未達**（50t best）— [P4 Hard evidence](./doctrine_integration_P4_hard_bounded_20260528.md)                                        |
| 合議     | **Firm bounded 維持**（Hard 本番置換なし）                                                                                                                   |
| 手法     | [portfolio opt methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)                                                                 |
| ログ     | `logs/p4_hard_optuna_20260528.log`（追記）                                                                                                                   |

## 3. 結論（2026-05-28 クローズ）

- 短スロット目標（プローブ + P4 Hard 層 B）は **証跡まで完了**
- Gate 4 #1（Hard ROI 非悪化）は **層 B 未達** — 正式判定は forward 待ちだが、**本番 Hard 採用は不要**
- 次のコード改善は P4-OPT-1〜4（[methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)）— 合議優先度待ち

## 参照

- [short slot 20260527b](./doctrine_integration_short_slot_batch_20260527b.md)
- [gate4 formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)
- [portfolio opt methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)
- [execution-backlog §Doctrine](../../docs/guide/execution-backlog.md#doctrine-integration-週次キューw1w4)
