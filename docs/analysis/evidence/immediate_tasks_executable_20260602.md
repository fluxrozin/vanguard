# 即時実行可能タスク一括 — 2026-06-02（セッション）

[`comprehensive_review_repo_head_20260602.md`](../analysis/evidence/comprehensive_review_repo_head_20260602.md) follow-up のうち **DB 待ち（w23）以外**を順次実行した。

## 1. 日次プローブ + P17 Stage 5 監視

| コマンド                                            | 結果                                                                                                    |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `uv run task analysis:probe-doctrine-forward-weeks` | ✅ JSON 更新 · `p0_ready=true`（w22 705 行）· `w1_ready=false`（w23–w26 0 行）                          |
| `uv run task analysis:probe-p6-skip-races`          | ✅ `any_skip=false`                                                                                     |
| `bash scripts/monitor_p17_stage5.sh`                | ✅ Legacy 410 pytest 3 passed · PLAY 4 passed · `/pro`/`/play` 307 · `/legacy` 200 · **4b は w23 待ち** |

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

## 2. w23 向け 4 TOML `test_end` 先行延長

**到達前準備**（R1/R4 は **未実行** — w23 DB 0 行）。

| #   | パス                                                                                                                    | `test_end`     |
| --- | ----------------------------------------------------------------------------------------------------------------------- | -------------- |
| 1   | `configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml` | **2026-06-07** |
| 2   | `configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml`                                                   | **2026-06-07** |
| 3   | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`                                           | **2026-06-07** |
| 4   | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`                                | **2026-06-07** |

## 3. L1-1 layer1_pure Walk-Forward

| 項目               | 結果                                                                             |
| ------------------ | -------------------------------------------------------------------------------- |
| WF 9 folds         | ✅ 完走 — [`layer1_pure_wf_l1_1_20260602.md`](./layer1_pure_wf_l1_1_20260602.md) |
| I2 採用ゲート      | ❌ **FAIL**（roi=0.755 < 1.00）— L1-1 完了条件の一部未達                         |
| banned JSON 突合   | ✅ 0 violations                                                                  |
| `artifacts/models` | ✅ c02 正本へ **復元済**（Run 後の上書きを巻き戻し）                             |

## 4. BetTypeSpec PAT + P4-OPT 監査

| 項目                                                 | 結果                           |
| ---------------------------------------------------- | ------------------------------ |
| `app:verify-bet-type-spec-staging --require-enabled` | ✅ `all_pass=true`             |
| `analysis:p4-opt-gate10-audit`                       | ✅ `status: PASS`（約 7.1 分） |

## 5. 品質ゲート

| コマンド                                                 | 結果                                                         |
| -------------------------------------------------------- | ------------------------------------------------------------ |
| `uv run task quality:backend`                            | ✅ lint · format · type · **1223 passed**                    |
| `uv run pytest -n0 -k "layer1_pure or adoption_gate" -q` | ✅ **67 passed**                                             |
| `uv run task web:build`                                  | セッション末尾で `npm --prefix frontend run build` 実行 — ✅ |

## 判定

| タスク                | 状態                 |
| --------------------- | -------------------- |
| 日次プローブ + P17 4a | ✅                   |
| w23 TOML 先行延長     | ✅                   |
| L1-1                  | ⚠️ **WF ✅ · I2 ❌** |
| BetTypeSpec PAT       | ✅                   |
| P4-OPT 監査           | ✅                   |
| 品質ゲート            | ✅                   |

**DB 到達後（変更なし）**: P0-A w23 全鎖 · Doctrine W1 · C25-GO-2 · P17 4b

---

## 追記（2026-06-02 後続セッション）

| タスク                | 状態                                                                                                                         |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 日次プローブ + P17 4a | ✅（probe `w1_ready=false` → monitor **exit 2** は想定内）                                                                   |
| w23 週次ステータス    | ✅ 待機 JSON — `status_snapshots/20260602_w23_waiting_db_not_ready.json`（`check-weekly-operation-status` は週未登録で不可） |
| L1 P0 w23 先行準備    | ✅ — [`l1_p0_w23_prep_20260602.md`](./l1_p0_w23_prep_20260602.md) · `p0a_l1_w23_when_ready.sh` · L1 preflight **ready**      |
