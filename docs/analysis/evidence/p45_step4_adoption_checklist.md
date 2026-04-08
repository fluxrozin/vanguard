# P4-5 Step 4: 採否・spec 同期（`feature-selection-protocol.md` §8）

Step 1〜3 の数値・メタ出力が揃ったあとに記入する。単一指標（logloss のみ等）だけでの最終採否は行わない（`feature-selection-protocol.md` §3.1）。

## 1. 参照した証跡

| 項目                     | パス・コミット                                                                 |
| ------------------------ | ------------------------------------------------------------------------------ |
| Stage1 格子・prev_k 結果 | `docs/analysis/evidence/p45_stage1_grid_results_20260408.md`                   |
| メタ `p45_chain` 出力    | `artifacts/meta_model/p45_chain/meta_p45_*/20260408-*`（Step 3 一括実行分）     |
| manifest                 | `artifacts/p45_runs/latest_predictions_manifest.csv`                         |
| T5-5 集計（中間）        | `docs/analysis/evidence/p45_t5_metrics_20260408.md`・`uv run task analysis:p45-t5-collect-metrics` |
| T5 受理基準（事前定義）  | `docs/analysis/evidence/p45_t5_acceptance_criteria.md` |
| Stage1 correction バッチ | `uv run task analysis:p45-t5-stage1-correction-batch`・`artifacts/p45_runs/t5_stage1_correction_factor_summary.csv` |
| Git                      | 記録時点の `HEAD`（更新時は本表を書き換える）                 |

## 2. 判定（第一級指標）

`methodology-and-metrics.md` §3.1 に従い、ベースライン対比で許容範囲を満たすか。

| 論点                                      | 結論（採用 / 保留 / 却下） | メモ |
| ----------------------------------------- | -------------------------- | ---- |
| 格子 4 セル（オッズ×expanded）            | 保留                       | `p45_t5_metrics_20260408.md` §3・§6 と `p45_t5_acceptance_criteria.md` §4。確定合成・**重複窓の `roi_proxy_corrected_approx`** まで揃えた。**seed/期間・週次長期 ROI・運用閾値**は同受理基準 §5 のとおり未了。 |
| 前走順位パイロット `include_prev_k_pilot` | 保留                       | 同上。セル別差分の一次ソースは `p45_stage1_grid_results_20260408.md` §2。 |
| メタ（シナリオ別）                        | 保留                       | `t5_meta_roi_summary.csv` で `run_meta` を抽出済み。**`n_bets` が極小**のため主レーン比較は未了（`p45_t5_metrics_20260408.md` §4・受理基準 §5.3）。 |

## 3. 実装・ドキュメント同期

§2 が**保留**のため、本番コード・指標正本（`methodology-and-metrics.md` §4 / §7）の変更は行わない。採否**確定後**に T5-6 で同期する。

| 項目 | 状態 |
| ---- | ---- |
| `features.py` の `get_feature_columns` または既定 TOML | 対象外（保留中・変更なし） |
| `methodology-and-metrics.md` §4 / §7 | 対象外（保留中・変更なし） |
| `docs/history/results-history.md` 要約 | **実施済み**（§6.5 P4-5 節目として 2026-04-08 を追記） |
| `loader_merged_column_sets.py` | 対象外（ローダ列変更なし） |

## 4. 運用

- [x] `execution-backlog.md` の P4-5 チェックリストを更新し、**週次手順・shadow 監査との関係**を `feature-selection-protocol.md` §10 に沿って追記した（「P4-5 と週次運用」小節）
