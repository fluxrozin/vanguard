# DL-C1 PR-DLC-4 — P0 ops 配線

## 要点

- **目的**: 新週 P0 全鎖で deploy 再スコア + 乖離監査を自動実行できるようにする。
- **判定**: **完了** — 共通 lib + 3 本の `p0a_*.sh` + `run-weekly-pipeline` R4 内 deploy + `operations-guide` 更新。**週次 sim / Gate の deploy 正本**は PR-DLC-5（[`entry` §18](./pipeline_stage1_deploy_rescore_entry_20260613.md)）。

| 項目         | 値             |
| ------------ | -------------- |
| generated_at | 2026-06-13     |
| status       | **`complete`** |
| lane_id      | **DL-C1**      |

---

## 1. 追加・変更ファイル

| 種別         | パス                                                                                                                          |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| 共通 lib     | [`scripts/ops/lib/dlc1_p0_steps.sh`](../../../scripts/ops/lib/dlc1_p0_steps.sh)                                               |
| R4 内 deploy | [`scripts/run_weekly_pipeline.py`](../../../scripts/run_weekly_pipeline.py) `_run_deploy_rescore_if_enabled`                  |
| P0 配線      | [`p0a_w21_full_chain.sh`](../../../scripts/ops/p0a_w21_full_chain.sh) Step 6.5（R4 後 · 監査）                                |
| P0 配線      | [`p0a_l1_w23_when_ready.sh`](../../../scripts/ops/p0a_l1_w23_when_ready.sh) Step 6（R4 後 · 監査）                            |
| P0 配線      | [`p0a_w17_when_ready.sh`](../../../scripts/ops/p0a_w17_when_ready.sh) R4 後                                                   |
| バックフィル | [`dlc1_refresh_weekly_stage1.sh`](../../../scripts/ops/dlc1_refresh_weekly_stage1.sh) · task `ops:dlc1-refresh-weekly-stage1` |
| スパイク     | [`dlc1_deploy_spike_100.sh`](../../../scripts/ops/dlc1_deploy_spike_100.sh) · task `ops:dlc1-deploy-spike-100`                |
| 運用正本     | [`operations-guide.md`](../../guide/operations-guide.md) §3.1.1.2 · §5.0.0.2 · §5.2.2 · §5.4.1                                |
| 設定例       | [`.env.example`](../../../.env.example) `VANGUARD_PIPELINE_USE_DEPLOY_PROBA` · `VANGUARD_WEEKLY_USE_DEPLOY_PROBA`             |

---

## 2. deploy 再スコアの実行位置

| 段                       | 内容                                                                                            |
| ------------------------ | ----------------------------------------------------------------------------------------------- |
| **R4 内**                | `meta-model-run` 直後 · 週次 filter **前** — `predictions_meta_deploy.csv` 生成（primary のみ） |
| **P0 Step 6.5（R4 後）** | 乖離監査 OOF + deploy（`dlc1_run_post_meta_steps` または `dlc1_run_divergence_audit_only`）     |

1. `analysis:rescore-predictions-meta-deploy` — `--resume` · 全 `race_id`（R4 内で実行済みの場合は監査のみ）
2. 乖離監査 OOF — `--stage1-source oof`
3. 乖離監査 deploy — `--stage1-source deploy` · Phase 4 閾値

**省略**: `SKIP_DLC1=1`

---

## 3. 検証

| 検証                 | 結果                                                                                                                     |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| 100 レーススパイク   | [`pipeline_stage1_deploy_rescore_spike_100_20260613.md`](./pipeline_stage1_deploy_rescore_spike_100_20260613.md) PASS    |
| `bash -n` シェル構文 | p0a 3 本 + lib + spike + refresh                                                                                         |
| Gate deploy 正本     | PR-DLC-5 — `VANGUARD_WEEKLY_USE_DEPLOY_PROBA` 既定 1 · [`entry` §18](./pipeline_stage1_deploy_rescore_entry_20260613.md) |

---

## 4. 運用メモ

- 全件再スコアは CSV 行数に比例して時間がかかる。中断時は **`--resume`** で再開する。
- `.env` に `VANGUARD_PIPELINE_USE_DEPLOY_PROBA=1` · `VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1`（いずれも既定）を維持する。
- **cutover 前の週**は `uv run task ops:dlc1-refresh-weekly-stage1`（§18 · `operations-guide` §5.2.2）。
- OOF に戻すときのみ両フラグを `0`（ロールバック · `operations-guide` §5.2.2）。

正本起票: [`pipeline_stage1_deploy_rescore_entry_20260613.md`](./pipeline_stage1_deploy_rescore_entry_20260613.md)
