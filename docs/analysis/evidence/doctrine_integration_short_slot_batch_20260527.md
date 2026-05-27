# Doctrine Integration — 短スロット一括実行 — 2026-05-27

## 概要

「すぐにできて長時間不要」な作業を **順番に** 実行した証跡である。Layer1 スモーク（各 ~7–8 分）・層 A 週次・Gate 2 リハーサル一括は **意図的に除外**。

## 1. プローブ・監視

| #   | コマンド                                            | 結果                                                                             | exit |
| --- | --------------------------------------------------- | -------------------------------------------------------------------------------- | ---- |
| 1   | `uv run task analysis:probe-doctrine-forward-weeks` | `w1_ready: false`, `db_ready_count: 0`                                           | 2    |
| 2   | `uv run task analysis:probe-p6-skip-races`          | `any_skip: false` → `artifacts/monitoring/doctrine_p6/p6_skip_probe_latest.json` | 0    |
| 3   | `uv run task analysis:monitor-p17-stage5`           | PLAY pytest **2 passed**; HTTP **000**（API/Frontend 未起動）; forward 同 1      | 2    |

### forward probe（再掲）

```json
{
  "db_ready_count": 0,
  "first_db_ready_week": null,
  "w1_ready": false
}
```

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

## 2. 単体テスト・P9 dry-run

| #   | コマンド                                                                       | 結果                                                        |
| --- | ------------------------------------------------------------------------------ | ----------------------------------------------------------- |
| 4   | `pytest tests/unit/analysis/test_loss_reason.py test_prev_loss_features.py -q` | **11 passed**                                               |
| 5   | `pytest tests/unit/analysis/test_race_meta.py -q`                              | **3 passed**                                                |
| 6   | `train_race_meta.py --dry-run`（2024 年）                                      | `artifacts/race_meta/phase1/race_meta_phase1_20260527.json` |

## 3. HTTP（Docker 未起動）

| エンドポイント                         | HTTP    |
| -------------------------------------- | ------- |
| `/api/predictions/single-race-options` | **000** |
| `/pro`                                 | **000** |

`docker compose up -d` 後に `monitor-p17-stage5` または個別 `curl` で再確認する。

## 4. 文書・設定（実行ゼロ）

| #   | 作業                    | 成果物                                                                                                         |
| --- | ----------------------- | -------------------------------------------------------------------------------------------------------------- |
| 7   | 残り 5 one-hot 用 TOML  | `configs/backtest/layer1_pure_P10_prev_loss_{trouble,normal,position,track_bias,condition}_only_20260527.toml` |
| 8   | taskipy スモーク登録    | `analysis:p10-prev-loss-{trouble,normal,position,track-bias,condition}-smoke`                                  |
| 9   | Gate 2 準備テンプレ更新 | [gate2 formal prep](doctrine_integration_gate2_formal_prep_20260527.md) #8                                     |
| 10  | P17 監視ログ追記        | [P17 monitor](doctrine_integration_P17_stage5_monitor_20260527.md)                                             |

### race-meta banned prefix

`configs/layer1_pure/banned_feature_columns.json` に `pace_scenario_prob_` / `track_bias_pred_` は **P9 Phase 2 prep 済** — 本バッチでは変更なし。

## 未実施（長時間・ブロック）

| 作業                                       | 理由                                 |
| ------------------------------------------ | ------------------------------------ |
| P10 残り 5 列 Layer1 スモーク              | 各 ~7–8 分（TOML・タスクのみ準備済） |
| `run_doctrine_layer_a_weekly.sh` / P0 週次 | w22/w23 DB 0 行                      |
| `run_doctrine_gate2_rehearsal.py`          | 層 B 一括・長時間                    |
| P9 `train_race_meta` 本学習                | 全期間 DB ロード                     |

## 追記（2026-05-27T17:48 — Docker 起動中）

| 項目                                           | 結果                                                   |
| ---------------------------------------------- | ------------------------------------------------------ |
| monitor-p17-stage5                             | legacy **410×2**・front **200×3**・pytest **2 passed** |
| 単体 P10+P9                                    | **14 passed**                                          |
| phase-a-b-research-unit-tests                  | **42 passed**                                          |
| P9 dry-run + decision schema                   | OK                                                     |
| P10 counts TOML + `p10-prev-loss-counts-smoke` | 追加                                                   |
| P10 発火率（2024-01〜02）                      | pace **2.85%** — pace ablation 証跡に追記              |

## 追記（2026-05-27 完了タスク）

| 項目                   | 成果物                                                                                                           |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------- |
| P10 Gate 2 #8 合議     | 案 B 可決 — [minutes](doctrine_integration_gate2_p10_council_minutes_20260527.md)                                |
| counts-only 採用案メモ | [adoption](doctrine_integration_P10_counts_only_layer1_adoption_20260527.md)                                     |
| checklist 同期         | `doctrine-integration-checklist.md` §3.2.1 #8 / §4.17e / P10 ダッシュボード                                      |
| 本番 legacy 410        | [prod verify](doctrine_integration_P17_prod_legacy_410_verify_20260527.md)（smoke 正本 410・未認証 curl CF 302） |

## 参照

- [execution-backlog](../../guide/execution-backlog.md)
- [P10 pace ablation](doctrine_integration_P10_prev_loss_pace_ablation_20260527.md)
