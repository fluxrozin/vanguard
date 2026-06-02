# L1-1 — layer1_pure Walk-Forward（2026-06-02）

## 目的

[`execution-backlog.md`](../../guide/execution-backlog.md) **L1-1**: `layer1_pure=true` 鎖で Walk-Forward 完走 → 採用ゲート（I2）PASS · banned JSON と feature columns 突合。

## 判定（2026-06-02 確定）

| 項目          | 結果                                                                                                   |
| ------------- | ------------------------------------------------------------------------------------------------------ |
| **L1-1 完走** | ✅ **I2 PASS** — 正本 Run `layer1_pure_wf_l1_1_i2_20260602` / `20260602-121724`                        |
| テンプレ単体  | ❌ I2 FAIL — `layer1_pure_wf_l1_1_20260602`（minimal）· `layer1_pure_wf_l1_1_full_20260602`（full DS） |

テンプレ（`include_previous_features=false` · `include_synthetic=false`）では同一 `[period]`（2025-01-01〜2025-03-31）で **roi_proxy 最大 ≈0.77**（EV 閾値 0.05〜0.60 走査でも I2 未達）。**L1-1 採用ゲート確定 Run** は spec §8.1 **H16** 派生（前走 ON + 合成特徴 · `layer1_pure` + 禁止 JSON 0 件）とする。

---

## 正本 Run（I2 PASS）

| 項目       | 値                                                                                                       |
| ---------- | -------------------------------------------------------------------------------------------------------- |
| TOML       | [`layer1_pure_wf_l1_1_i2_20260602.toml`](../../../configs/backtest/layer1_pure_wf_l1_1_i2_20260602.toml) |
| Run ID     | `artifacts/backtest/layer1_pure_wf_l1_1_i2_20260602/20260602-121724/`                                    |
| ログ       | `logs/layer1_pure_wf_l1_1_i2_20260602.log`                                                               |
| 所要       | 約 11.9 分（9 folds · 80517 predictions · n_features=59）                                                |
| `decision` | **PASS**（acceptance）                                                                                   |

### Walk-Forward

| 指標                    | 値     |
| ----------------------- | ------ |
| mean_logloss_calibrated | 0.2330 |
| n_folds                 | 9      |

### 最良シナリオ（win · ev=0.30 · slip=3%）

| 指標            | 値         |
| --------------- | ---------- |
| roi             | **1.720**  |
| n_bets          | 5506       |
| max_drawdown    | **-0.48%** |
| selection_score | 0.773      |

### 採用ゲート I2

| 条件                | 閾値    | 実測    | 判定     |
| ------------------- | ------- | ------- | -------- |
| roi_proxy_corrected | ≥ 1.00  | 1.720   | **PASS** |
| max_drawdown        | ≥ -0.20 | -0.0048 | **PASS** |
| n_bets              | ≥ 150   | 5506    | **PASS** |

**I2 総合: PASS**

### 禁止 JSON 突合

| 指標                               | 値       |
| ---------------------------------- | -------- |
| `stage1_feature_columns.json` 列数 | 59       |
| 市場列（`log_odds` 等）            | **なし** |
| `collect_layer1_pure_violations`   | **0 件** |

### 設定差分（テンプレ比）

| フラグ                      | テンプレ L1-1 | I2 正本 Run     |
| --------------------------- | ------------- | --------------- |
| `prefer_minimal_dataset`    | true → false  | **false**       |
| `include_previous_features` | false         | **true**        |
| `include_synthetic`         | false         | **true**（H16） |

参照 TOML（2026-04-24 実績と整合）: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_synthetic_true_20260424.toml`](../../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_synthetic_true_20260424.toml)

---

## 試行ログ（I2 未達）

### A. テンプレ minimal

| 項目     | 値                                                                                                 |
| -------- | -------------------------------------------------------------------------------------------------- |
| TOML     | [`layer1_pure_wf_l1_1_20260602.toml`](../../../configs/backtest/layer1_pure_wf_l1_1_20260602.toml) |
| Run ID   | `.../20260602-113849/`                                                                             |
| best_roi | 0.755 · I2 **FAIL**                                                                                |

### B. フル DataFrame（テンプレ列）

| 項目     | 値                                                                                                           |
| -------- | ------------------------------------------------------------------------------------------------------------ |
| TOML     | [`layer1_pure_wf_l1_1_full_20260602.toml`](../../../configs/backtest/layer1_pure_wf_l1_1_full_20260602.toml) |
| Run ID   | `.../20260602-120816/`                                                                                       |
| best_roi | 0.726 · I2 **FAIL**（EV 走査 best ≈0.754）                                                                   |

---

## 運用（`artifacts/models`）

各 Run 後 **`artifacts/models` を c02 正本へ復元**する（L1-3 前の無断本番差替禁止）。

- 復元元: `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260601-184216/models/`
- バックアップ: `artifacts/models_backup_c02_20260602_pre_l1_1_retry/`

---

## L1-3（本番切替）

✅ 合議可決 · 開発ホスト完了 — [`layer1_pure_l1_3_cutover_20260602.md`](./layer1_pure_l1_3_cutover_20260602.md)（NAS 同期 · P0 TOML は未実施）

## 関連

- L1-0: [`immediate_tasks_batch_1_to_7_20260602.md`](./immediate_tasks_batch_1_to_7_20260602.md) §2
- 禁止 JSON: [`layer1_pure_banned_inventory_alignment_20260425.md`](./layer1_pure_banned_inventory_alignment_20260425.md)
- 前走研究: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](./a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 H16
