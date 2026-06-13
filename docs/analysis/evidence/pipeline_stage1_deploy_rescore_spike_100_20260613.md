# DL-C1 PR-DLC-3 — deploy 再スコア 100 レーススパイク

## 要点

- **目的**: `pred_proba_deploy` 列で UI リアルタイム推論との Stage1 乖離が Phase 4 目標内に収まるか確認する。
- **判定**: **PASS** — deploy 基準 mean L1 **0.016** · 本命一致 **98%** · リアルタイム失敗 **0%**。
- **比較**: 同一 100 レースで OOF 基準は mean L1 **0.624** · 本命一致 **43%**（既知の版ずれ相当）。

| 項目          | 値                                     |
| ------------- | -------------------------------------- |
| generated_at  | 2026-06-13                             |
| status        | **`complete`** — PR-DLC-3 スパイク完走 |
| lane_id       | **DL-C1**                              |
| experiment_id | `pipeline_stage1_deploy_rescore`       |

---

## 1. 実行条件

| 項目           | 値                                                                                                                                 |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| 入力 CSV       | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260601-221724/predictions_meta.csv`（P0-A w22 正本） |
| deploy 出力    | 同 Run 配下 `predictions_meta_deploy.csv`                                                                                          |
| 再スコア上限   | **100 レース**（先頭 `race_id` 順 · resume で 3+97）                                                                               |
| モデル         | `artifacts/models/`（本番 L1-3 配置）                                                                                              |
| DB             | LAN PostgreSQL 到達（`predict_race` 100/100 成功）                                                                                 |
| 実行スクリプト | `uv run task ops:dlc1-deploy-spike-100` → [`dlc1_deploy_spike_100.sh`](../../../scripts/ops/dlc1_deploy_spike_100.sh)              |
| ログ           | `artifacts/monitoring/dlc1_deploy_spike_20260613.log`                                                                              |

---

## 2. 再スコア結果

| 指標                 | 値                            |
| -------------------- | ----------------------------- |
| `n_races_scored`     | 97                            |
| `n_races_skipped`    | 3                             |
| `n_races_failed`     | **0**                         |
| `n_rows_with_deploy` | 1374                          |
| failures JSON        | `rescore_failures.json`（空） |

---

## 3. 乖離監査（100 レース）

| 基準   | Stage1 列           | mean L1   | 本命一致 | RT 失敗 | warnings | 出力 JSON                                                                                                                                          |
| ------ | ------------------- | --------- | -------- | ------- | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| OOF    | `pred_proba`        | 0.624     | 43%      | 0%      | あり     | [`prediction_source_divergence_20260613_oof_baseline.json`](../../../artifacts/monitoring/prediction_source_divergence_20260613_oof_baseline.json) |
| deploy | `pred_proba_deploy` | **0.016** | **98%**  | 0%      | **なし** | [`prediction_source_divergence_20260613_deploy.json`](../../../artifacts/monitoring/prediction_source_divergence_20260613_deploy.json)             |

Phase 4 閾値（deploy）: mean L1 **< 0.05** · 本命一致 **> 0.90** · RT 失敗 **< 0.10** — **すべて PASS**。

---

## 4. 解釈

- OOF 列は walk-forward モデル出力のため、**現行デプロイモデル**との L1 大は設計上想定内である（起票 §1.1 · 版ずれ時 L1≈0.67 参照）。
- deploy 列は **`inference_engine.predict_race` と同一経路**のため、デプロイ同士の残差のみが監査対象となり L1≈0.02 前後に収束した。
- 100 レースは CSV 先頭順（`20260207*` 系）であり、週次 P0 対象週とは一致しない。**版整合 w22 再現ではない**が、DL-C1 機構検証としては十分である。

---

## 5. 実装メモ（スパイク中修正）

- `read_pipeline_predictions_csv(..., merge_sibling_deploy=False)` を監査 CLI の既定とし、OOF 比較が sibling deploy 列に汚染されないよう修正した。
- 監査 CLI に `--stage1-source oof|deploy|auto` を追加。

---

## 6. 完走記録（PR-DLC-4〜5）

| PR       | 内容                                     | 状態                                                                                      |
| -------- | ---------------------------------------- | ----------------------------------------------------------------------------------------- |
| PR-DLC-3 | integration スパイク + evidence          | ✅ 本書                                                                                   |
| PR-DLC-4 | P0 ops 配線 · R4 内 deploy               | ✅ [`ops_wiring`](./pipeline_stage1_deploy_rescore_ops_wiring_20260613.md)                |
| PR-DLC-5 | 週次 sim deploy 正本 · バックフィル task | ✅ [`entry` §18](./pipeline_stage1_deploy_rescore_entry_20260613.md) · Gate 合議 即時可決 |

正本起票: [`pipeline_stage1_deploy_rescore_entry_20260613.md`](./pipeline_stage1_deploy_rescore_entry_20260613.md)
