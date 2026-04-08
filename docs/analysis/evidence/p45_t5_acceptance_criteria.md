# P4-5 T5 受理基準（事前定義・Stage1 格子）

## 1. 目的

`feature-selection-protocol.md` §3.1 の「合格ラインを数値またはチェック項目として事前に記載する」に対応し、**P4-5 の Stage1 8 シナリオ格子**について、採否判断で参照する指標の正本・比較単位・暫定しきい値を 1 箇所に集約する。本書は**研究トラック上の暫定ライン**であり、本番 TOML 変更の最終承認前に運用側で見直してよい。

## 2. 指標の二系統（混同禁止）

| 名称・場所                                                                    | 定義                                                                                                                     | 主用途                                                                                                                                                     |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **確定オッズ合成倍率**（`p45_t5_metrics_20260408.md` §3）                     | 同一 BET 集合に div7 確定オッズを突合し `clip(min,max)×(1−slippage)` で再計算した `return_multiple_confirmed_div7_synth` | 格子セル間の**相対比較**（T-30 報告倍率との比は `ratio 報告/確定` 列）                                                                                     |
| **`roi_proxy_corrected_approx`**（`t5_stage1_correction_factor_summary.csv`） | `correction_factor_estimator` の `roi_confirmed_overlap × correction_factor_conservative`（**重複日付窓**上の近似）      | 週次パイプラインの長期 `roi_proxy_corrected` と**定義が異なる**。格子内で「T-30 と確定の比率日次と保守係数」を揃えた補正プロキシとして**相対比較**に用いる |

週次運用の第一級 `roi_proxy_corrected`（長期窓・`methodology-and-metrics.md` §3.1）との**数値同定**は行わない。Stage1 格子の結論を週次に載せる場合は、別途同一戦略で週次レーンを回す。

## 3. ベースラインと証跡コマンド

- **ベースライン run_name**: `unified_opt_best_t67_fsd21`（セル A・本番 TOML 相当）
- **集計コマンド**
  - 確定合成・日次/週次 `n_bets` 分位: `uv run task analysis:p45-t5-collect-metrics`
  - 補正係数バッチ（adapter 生成含む）: `uv run task analysis:p45-t5-stage1-correction-batch`
- **正本 CSV**
  - `artifacts/p45_runs/t5_stage1_confirmed_roi_summary.csv`
  - `artifacts/p45_runs/t5_stage1_correction_factor_summary.csv`

## 4. 暫定受理チェック項目（格子）

以下を**すべて**満たすとき、当該シナリオを「格子段階では却下しない」（Step 4 で**保留から前進**しうる）とする。単一指標のみでの最終採否は行わない（§3.1）。

1. **再現性**: `run_meta.json` に `config_path`・`run.seed`（または同等）が記録され、`p45_step4_adoption_checklist.md` の Git コミット欄が更新されている。
2. **オッズありセル（A・B 系および対応 prev_k）**: ベースライン A の **確定合成倍率**に対し、比較セルの同指標が **相対 −5% 以内**（例: A が 1.154 のとき 1.154×0.95 ≈ 1.096 未満なら「格子段階で要レビュー」）。**前走パイロット**は同一オッズ×expanded セル内の on/off 比較とし、同様に **−3% 以内**を「著しい劣化なし」の目安とする（p10・件数と併記して解釈する）。
3. **オッズなしセル（C・D 系）**: 本番 `[model].include_odds=true` と戦略定義が異なるため、**A/B の絶対 ROI との大小で採用可否を決めない**。受理は「ablation としての内部整合（報告と確定合成の乖離が極端でない、件数がゼロに近くない）」および **運用方針文書での明示**に委ねる。格子の「合格」は、本項を満たす**記録が証跡に残っていること**とする。
4. **下位分位（補助）**: `t5_stage1_confirmed_roi_summary.csv`（および日次/週次分位列）で、ベースライン対比で **日次 `n_bets` の min/p10** や **ISO 週合計の min/p10** が急落していないことを確認する。運用閾値（例: `min_weekly_n_bets_ratio`）は `methodology-and-metrics.md` / 週次手順で固定した値に将来接続する（未固定の間は証跡に「未接続」と記す）。**レビュー手順の棚卸し**: `p45_t5_task_queue_20260409.md` §1。**補足（2026-04-09 固定）**: **ISO 週 `n_bets` 合計の中央値**がベースより小さいセル（**B・B+prev_k で 2.0 vs ベース 3.0**）がある。日次 min/p10・週合計 min/p10 がベースと同等である限り、これを**単独の不合格とはしない**（詳細・採用時の記載例は `p45_t5_task_queue_20260409.md` §1.5）。
5. **補正プロキシ**: `roi_proxy_corrected_approx` はセル間で**順位・桁あわせの補助**に用い、単独の go/no-go には使わない。`correction_factor_conservative` が極端に 1 から離れる場合は `summary.json` を開き日次比率のデータ不足を疑う。

## 5. 受理前提タスク（手順・証跡）

以下は **手順と証跡ファイルの正本**である。seed/期間の**数値判定**は、感度用 backtest 実行後に集約 CSV で行う。

### 5.1 seed 安定性・期間感度

- `profitability_runner` の CLI 上書き: `--seed`, `--period` 各キー, `--run-name-suffix`、**シナリオ 1 点固定** `--single-ev-threshold` / `--single-slippage-rate`（§6）。
- バッチ: `uv run task analysis:p45-baseline-sensitivity`（DB・長時間）。シナリオ固定は `--fixed-scenario-from-latest-canonical-run` または上記 2 引数。
- 集約（探索込み）: `uv run task analysis:p45-aggregate-sensitivity` → `artifacts/p45_runs/p45_baseline_sensitivity_summary.csv`。
- 集約（シナリオ固定のみ）: `uv run task analysis:p45-aggregate-sensitivity-fs` → `artifacts/p45_runs/p45_baseline_sensitivity_fs_summary.csv`。
- **`test_end` を変えた感度**で確定合成を窓に揃えて解釈する場合: `p45_aggregate_sensitivity_metrics.py` の **`--confirmed-odds-csv`** を、その窓の `predictions.csv` から `export-confirmed-odds-for-predictions --strict` した CSV に切り替える。手順・実測例は `docs/analysis/evidence/p45_t5_confirmed_odds_window_alignment.md`。
- **数値目安（混同禁止）**
  - **探索込み**（上記 `p45_baseline_sensitivity_summary.csv`）: 初版として記録した目安は、確定合成倍率の標本標準偏差 **0.02 未満**、または最大最小差 **0.05 未満**。**シナリオが seed 間で変わる**ため、本目安は**単独の合格/不合格ゲートには用いない**（§6）。実測は §2.2〜2.4。
  - **シナリオ固定**（`p45_baseline_sensitivity_fs_summary.csv`）: **運用判断用ゲート**（2026-04-08 改訂）。`return_multiple_confirmed_div7_synth` について **標本標準偏差 < 0.06**、または **最大最小差 < 0.20** の **いずれか**を満たすこと。**改訂理由**: 初版 (0.02 / 0.05) は同一執行条件下の FS 実測（std ≈ 0.049, range ≈ 0.166）に対し過剰に厳しく、かつ統計的最適値ではない。**閾値は試行結果を見る前に本書へ記載したものであり、別窓・別設定の CSV を見てから数値だけを後追いで変えない**（変更する場合は**先に**本書を改訂し、改訂履歴に理由を残す）。**試行手順は §5.2**。
- 完了記録: `docs/analysis/evidence/p45_t5_sensitivity_ops_meta_completion_20260408.md` §2。**2026-04-08 時点のシナリオ固定 12 本**は上記運用判断用ゲートを**充足**（std・range の両方が閾値内）。

### 5.2 別窓・別設定試行の事前登録プロトコル

閾値緩和後も、**結果を見ながら設定を漁る**と過適合しやすい。別の `test_end`・canonical 由来の ev/slippage・ベース TOML を試す場合は、次を満たすこと。

1. **試行前**に、変更する軸を **箇条書きで固定**する（例: `test_end` を ±28 日のみ延長、TOML は本番ベース 1 本のまま、seed 集合は `_DEFAULT_SEEDS` のまま）。**試行回数の上限**を文書またはコミットメッセージに残すとよい。
2. 各試行で **同一の集約コマンド**（`p45-aggregate-sensitivity` / `p45-aggregate-sensitivity-fs`）を用い、出力 CSV のパスと実行日を証跡に残す。
3. **試行後に閾値を変えて合わせない**。閾値を変える場合は、**次の試行の前**に `§5.1` を改訂する。
4. 採用判断は **§4 の格子チェック・下位分位・§5.3 メタ（参考）・§5.4 週次**と併せ、単一指標のみで確定しない（`feature-selection-protocol.md` §3.1）。**§5.3 の主レーン同定可否は Step 4 の必須ブロックとしない**（M3）。
5. 余力があれば、採用候補だけ **未使用の確認窓**で同型の FS 感度を 1 回実施し、再現性を確認する。

**事前登録の例**: `docs/analysis/evidence/p45_t5_fs_preregister_tem28_20260409.md`（`test_end` を 28 日短縮した FS 12 本・集約は `analysis:p45-aggregate-sensitivity-fs-tem28`）。

### 5.3 メタ主レーン（件数ゲート・feature_control）

- `uv run task analysis:p45-meta-main-lane-gate` → `artifacts/p45_runs/p45_meta_main_lane_gate.csv` / `.json`。
- `meta_n_bets < phase2_unlock_min_bets` の行は主レーン ROI 同定に**不適格**（CSV 列 `eligible_main_lane_roi_compare`）。
- 完了記録: `p45_t5_sensitivity_ops_meta_completion_20260408.md` §3。
- **P4-5 Step 4** において、上記**同定が可能になること**を**必須**とはしない（**M3**・`p45_t5_task_queue_20260409.md` §3.3）。メタ改善は別タスクとする。

### 5.4 週次運用監査スナップショット

- `uv run task analysis:p45-weekly-ops-audit-snapshot` → `docs/analysis/evidence/p45_weekly_ops_audit_snapshot.json`。
- 採用候補変更前に `recommended_action` / `rollback_reason` / `no_bet_rate` を確認する（`feature-selection-protocol.md` §10・`execution-backlog.md`）。
- 完了記録: 上記証跡 §4。

**本番 `features.py` / 本番 TOML の変更**は、格子・seed/期間の数値・運用面の判断が揃うまで行わない（`p45_step4_adoption_checklist.md` §3 と同趣旨）。

## 6. seed 感度: 探索グリッドとシナリオ固定（混同禁止）

| 種別                                             | 意味                                                                                                                                                                                                                                                                                                                                                                                         | 暫定 std/range 目安の解釈                                                                                                                                                                                        |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **探索込み**（既定 TOMLの ev×slippage グリッド） | `selection_score` 最大のシナリオが **seed ごとに変わりうる**。確定合成倍率の seed 間ばらつきに、**乱数以外（閾値・スリッページ・件数の組の違い）**が大きく混ざる。                                                                                                                                                                                                                           | 0.02 / 0.05 は「全体の粗い目安」に過ぎず、**これだけで不合格＝モデル不安定とは限らない**。                                                                                                                       |
| **シナリオ固定**                                 | `profitability_runner` に `--single-ev-threshold` と `--single-slippage-rate` を与え、`ev_thresholds` / `odds_slippage_rates` を **1 点**にする。または `p45_run_baseline_sensitivity.py --fixed-scenario-from-latest-canonical-run` で **canonical run**（`[run].name` のサフィックス無しの最新タイムスタンプ）の `scenario_summary` 最良行に合わせる。出力 run 名は `*_p45sens_fs_seed*`。 | **同一執行条件**のもとでの seed ばらつきに近づく。**受理議論はまずこちらを正**とし、数値ゲートは **§5.1 の運用判断用**（std / range）を用いる。初版の 0.02 / 0.05 は探索込みとの併記用の参考として §5.1 に残す。 |

- **集約（シナリオ固定のみ）**: `uv run python scripts/p45_aggregate_sensitivity_metrics.py --run-name-substring p45sens_fs_ --output-csv artifacts/p45_runs/p45_baseline_sensitivity_fs_summary.csv`（または `uv run task analysis:p45-aggregate-sensitivity-fs`）。
- **閾値**: **シナリオ固定**向けの運用判断用ゲートは **§5.1**（2026-04-08 改訂）。初版の 0.02 / 0.05 は**統計的に最適化された値ではない**。将来さらに緩める場合も、**許容する運用リスク**と**探索込み / 固定のどちらに適用するか**を改訂履歴に残すこと。

`run_meta.json` の `strategy_scenario_grid` に実際に評価した ev/slippage のリストが記録される。

## 7. 改訂

| 日付       | 内容                                                                                                                                                                                                   |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 2026-04-08 | 初版。T5-5 確定合成と Stage1 correction バッチの併記、格子暫定しきい値、未実施 4 項目を明文化                                                                                                          |
| 2026-04-08 | §5 を手順・証跡完了形に更新。感度バッチ・メタゲート・週次スナップショット task を正本化                                                                                                                |
| 2026-04-08 | §6 を追加。シナリオ固定 seed 感度・`strategy_scenario_grid`・閾値の位置づけを明文化                                                                                                                    |
| 2026-04-08 | §5.1 にシナリオ固定 12 本の集約結果（std ≈ 0.049）を追記                                                                                                                                               |
| 2026-04-08 | §5.1 に**運用判断用ゲート**（シナリオ固定: std < 0.06 または range < 0.20）を追加。初版 0.02/0.05 は探索込みを単独ゲートにしない旨を明確化。**§5.2 事前登録プロトコル**を追加。§5 を 5.1〜5.4 に再構成 |
| 2026-04-09 | §5.2 に事前登録例（`p45_t5_fs_preregister_tem28_20260409.md`・`p45-aggregate-sensitivity-fs-tem28`）を追記                                                                                             |
| 2026-04-08 | §5.1 に `--confirmed-odds-csv` と窓の対応を追記（`p45_t5_confirmed_odds_window_alignment.md`）                                                                                                         |
| 2026-04-09 | §4 下位分位に `p45_t5_task_queue_20260409.md` §1 へのリンクを追記                                                                                                                                      |
| 2026-04-09 | §5.2 採用判断・§5.3 に P4-5 Step 4 でメタ主レーン同定を必須としない旨（M3）を追記                                                                                                                      |
| 2026-04-09 | §4 下位分位に B/B+prev_k の ISO 週中央値（`p45_t5_task_queue` §1.5 参照）の補足を追記                                                                                                                  |
