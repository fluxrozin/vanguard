# P4-5 Step 4: 採否・spec 同期（`feature-selection-protocol.md` §8）

Step 1〜3 の数値・メタ出力が揃ったあとに記入する。単一指標（logloss のみ等）だけでの最終採否は行わない（`feature-selection-protocol.md` §3.1）。

## 1. 参照した証跡

| 項目                            | パス・コミット                                                                                                                                                                          |
| ------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Stage1 格子・prev_k 結果        | `docs/analysis/evidence/p45_stage1_grid_results_20260408.md`                                                                                                                            |
| メタ `p45_chain` 出力           | `artifacts/meta_model/p45_chain/meta_p45_*/20260408-*`（Step 3 一括実行分）                                                                                                             |
| manifest                        | `artifacts/p45_runs/latest_predictions_manifest.csv`                                                                                                                                    |
| T5-5 集計（中間）               | `docs/analysis/evidence/p45_t5_metrics_20260408.md`・`uv run task analysis:p45-t5-collect-metrics`                                                                                      |
| T5 残タスク棚卸し               | `docs/analysis/evidence/p45_t5_task_queue_20260409.md`（下位分位・週次 ROI 方針・メタ M1〜M4）                                                                                          |
| T5 受理基準（事前定義）         | `docs/analysis/evidence/p45_t5_acceptance_criteria.md`                                                                                                                                  |
| Stage1 correction バッチ        | `uv run task analysis:p45-t5-stage1-correction-batch`・`artifacts/p45_runs/t5_stage1_correction_factor_summary.csv`                                                                     |
| seed/期間・メタゲート・週次監査 | `p45_t5_sensitivity_ops_meta_completion_20260408.md`（§2.5 シナリオ固定・`p45_baseline_sensitivity_fs_summary.csv`）・`p45_weekly_ops_audit_snapshot.json`・`p45_meta_main_lane_gate.*` |
| Git                             | **a06eab1096d2a0e2a76ead95999045d4baba3c11**（Step 4 採用確定・§3/§5 初版）。`methodology-and-metrics.md` §4.3 等の T5-6 全文書同期をコミットしたら **本行を当該コミットに差し替える**  |

## 2. 判定（第一級指標）

`methodology-and-metrics.md` §3.1 に従い、ベースライン対比で許容範囲を満たすか。

| 論点                                      | 結論（採用 / 保留 / 却下） | メモ                                                                                                                                                                                                        |
| ----------------------------------------- | -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 格子 4 セル（オッズ×expanded）            | **採用: A0（セル A）**     | **`[run].name` = `unified_opt_best_t67_fsd21`**（下記 §5.1）。B・C・D は対照・ablation として証跡のみ。EV 上方探索 E1/E2 は `p45_stage1_a_explore_preregister_20260409.md` §6 で **件数優先のため見送り**。 |
| 前走順位パイロット `include_prev_k_pilot` | **今回は採用しない**       | A+prev_k は数値上は改善しうるが、本番列・T5-6 コストを伴う。**別トラック**可（`p45_stage1_grid_results_20260408.md` §2）。                                                                                  |
| メタ（シナリオ別）                        | **採用ブロックしない**     | `p45_meta_main_lane_gate.*`。**M3**（`p45_t5_task_queue_20260409.md` §3.3）。メタ改善は継続タスク。                                                                                                         |

## 3. 実装・ドキュメント同期

**T5-6（2026-04-09）**: A0 は **`configs/backtest/unified_opt_best_t67_fsd21.toml`** の `[model]`（`include_odds=true`・`include_expanded=true`・`structured_comment_ablation=sc_only` 等）と、**`get_feature_columns()` のオプション契約**が対応していることを確認した。コード変更は不要（prev_k パイロットは本番未採用）。`methodology-and-metrics.md` §4.3 に採用正本を 1 行追記した。

| 項目                                                   | 状態                                                             |
| ------------------------------------------------------ | ---------------------------------------------------------------- |
| `features.py` の `get_feature_columns` または既定 TOML | **完了**（A0 TOML と実装契約に矛盾なし）                         |
| `methodology-and-metrics.md` §4 / §7                   | **§4.3 に P4-5 採用正本を追記**（§7 の変更管理ルール自体は不変） |
| `docs/history/results-history.md` 要約                 | §6.5 済み。T5-6 完了を本コミットで追記                           |
| `loader_merged_column_sets.py`                         | 変更なし（prev_k 未採用）                                        |

## 4. 運用

- [x] `execution-backlog.md` の P4-5 チェックリストを更新し、**週次手順・shadow 監査との関係**を `feature-selection-protocol.md` §10 に沿って追記した（「P4-5 と週次運用」小節）

## 5. 採用方針（確定: 2026-04-09）

### 5.1 採用確定（A0・セル A）

| 項目         | 内容                                                                                                                                                                                                                                                                    |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `[run].name` | `unified_opt_best_t67_fsd21`                                                                                                                                                                                                                                            |
| TOML         | `configs/backtest/unified_opt_best_t67_fsd21.toml`                                                                                                                                                                                                                      |
| 根拠（要約） | 確定合成 **1.154**・`n_bets` **173**・`run_meta` **PASS**（`p45_stage1_grid_results_20260408.md` §1）。**EV グリッド探索**（`p45_stage1_a_explore_preregister_20260409.md`）では E1/E2 の合成は上がるが **件数 91/80** とゲート FAIL のため、**運用厚みで A0 を選択**。 |

### 5.2 見送った候補（記録）

| 候補         | 要点                                                                                                              |
| ------------ | ----------------------------------------------------------------------------------------------------------------- |
| **A+prev_k** | 確定合成 **1.243**。本番投入は列・ローダ要。**今回は採用しない**。                                                |
| **B**        | 確定合成 **1.430** だが件数・週次中央値・`run_meta` のトレードオフ。**今回は採用しない**。                        |
| **E1 / E2**  | `*_explore_ev_p002` / `*_explore_ev_p004`。合成は A0 より高いが **件数不足**。**今回は採用しない**（§5.1 参照）。 |

### 5.3 採用後の残タスク

1. ~~**T5-6**~~: **完了**（§3 参照）。
2. **T5-7**: **本番メタ TOML は A0 採用だけでは変更しない**。**新週到達ごと**の **`recommended_action` / `roi_proxy_corrected`** は `execution-backlog.md` P0-A・`mvp_weekly/*.json` で確認すれば足りる（`p45_t5_task_queue_20260409.md` §2.3）。カレンダー週ごとの定例「週次監査」を追加必須とはしない（`execution-backlog.md`「運用ポリシー」）。メタ TOML を差し替える場合はその**前後**で P0 相当の確認とバックテスト系の再確認を行う。
3. ~~**証跡**~~: §1 **Git** 行を更新する（採用確定は **a06eab1096d2a0e2a76ead95999045d4baba3c11**。全文書同期バンドルをコミットしたら `git rev-parse HEAD` で **本行をそのハッシュに差し替える**）。
