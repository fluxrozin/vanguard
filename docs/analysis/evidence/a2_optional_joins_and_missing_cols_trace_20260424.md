# A2 (b)(c): 欠損列の経路整理と採否の次手（2026-04-24）

## 1. 追跡結果（なぜ `prev_*` / 条件別統計が欠けていたか）

| 現象                                  | 原因（正本）                                                                                                                                                                                       |
| ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `prev_position` 等が欠損              | `[run].include_previous_features=false` のとき `build_backtest_dataframe` は前走マージを行わない（`data_loader.py` §5）。`layer1_pure_lane_reference.toml` は **意図的に false**。                 |
| `horse_condition_show_rate` 等が欠損  | 以前は `include_expanded_stats=true` でも **`include_optional_joins=false` のとき拡張統計の `merge` がスキップ**されていた（同ブロック内にあったため）。血統・コース物理も同様にスキップされ得た。 |
| `build_features` の「欠損特徴量」ログ | `expanded` 判定が `_EXPANDED_STATS_COLS` 全体を見ており、**常に生成される** `condition_vs_overall` 等で真になり、`include_expanded=false` のホワイトリストとログが不整合だった（`features.py`）。  |

## 2. コード変更（(b) の是正）

1. **`features.py`**: `expanded` は **`_EXPANDED_STATS_MERGE_SOURCE_COLS`**（`load_expanded_stats` 由来列のみ）の存在で決定。`_EXPANDED_STATS_COLS` は従来どおり `get_feature_columns(expanded=True)` 用の並びを維持。
2. **`data_loader.py`**: `include_optional_joins` は **談話・構造化コメント**のみに限定。`include_expanded_stats` / `include_bloodline_features` / `include_course_features` / `include_mining_predictions` は **各フラグのみ**で結合。docstring を更新。

## 2.1 スモーク確認（DB 接続環境・2026-04-24）

`layer1_pure_lane_reference_prefer_full_dataset.toml`・CLI で期間短縮（WF は日数不足で失敗したが、DataFrame 構築〜`build_features` まで到達）:

- **DataFrame**: `columns=73`（修正前の同一設定では **59** 付近だったログと比較して拡張統計・血統・コースが乗った）。
- **欠損特徴ログ**: `missing=['prev_position', 'prev_last_3f', 'prev_speed_nishida']` のみ（**前走オフの TOML どおり**）。条件別統計列は欠損リストから消えた。

### 2.2 フル期間 R1（ローダー修正後・本番近似 DataFrame）

`layer1_pure_lane_reference_prefer_full_dataset.toml`・TOML 正本 `[period]`・`--run-name-suffix _r1_fullperiod_loader_decouple_20260424`:

| 項目                        | 値                                                                                                                                                          |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 実行ディレクトリ            | `artifacts/backtest/layer1_pure_lane_reference_full_dataset_r1_fullperiod_loader_decouple_20260424/20260423-201159/`                                        |
| DataFrame 列数              | 73（6910 レース / 94288 行）                                                                                                                                |
| `build_features`            | `n_features=80`、`null_rate=9.0%`、欠損ログは **上記 `prev_*` のみ**                                                                                        |
| WF 学習列                   | 各 fold `n_features=53`（静的特徴・プロトコルどおり）                                                                                                       |
| **mean_logloss_calibrated** | **0.2369**（`mean_logloss_raw=0.2363`、`n_folds=9`）                                                                                                        |
| 比較                        | 仮説 3 フル DataFrame R1（`hyp3_full_ds` / `mean_logloss_calibrated≈0.2370`）と **実質同一**（ローダー結合の欠落修正は logloss 上は大きな差を出していない） |
| `run_meta.json`             | `decision=FAIL`（例: ROI 不足 `0.726 < 1.030`）                                                                                                             |

## 3. (c) 採否・プロトコル上の次手

- **主指標**: 引き続き `mean_logloss_calibrated`（[`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) §4.1・[`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md)）。
- **ローダー修正後の再採 R1**: §2.2 済み。拡張統計・血統・コースはフラグどおり結合済み；**ゲート指標は前回フル DS ラインと同水準**。
- **前走を足す場合**: `include_previous_features=true` は **リーク境界**（[`feature-selection-protocol.md` §11](../../spec/feature-selection-protocol.md#11-リーク境界と前走データ)）を確認のうえ別証跡で切る。

## 4. 関連オペ文書

- バックログ・前進計画からの索引: [`p51_workstream_a_ops_rerun_20260423.md`](p51_workstream_a_ops_rerun_20260423.md) **§3.4.2**（再現コマンド・成果物パス）、**§3.4.3**（前走 ON 対照）、[`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) §8、`docs/spec/future-work-track.md` §8.5、`docs/guide/execution-backlog.md` ワークストリーム A 注。

## 5. 改訂履歴

| 日付       | 内容                                                                                                     |
| ---------- | -------------------------------------------------------------------------------------------------------- |
| 2026-04-24 | §4 関連オペ文書・§5 改訂履歴の番号振り（`p51` / `future-work-track` / `execution-backlog` への逆リンク） |
| 2026-04-24 | §2.2 フル期間 R1（loader decouple 後）の採数・`run_meta` 追記                                            |
| 2026-04-24 | 初版（追跡・data_loader / features 修正・プロトコル索引）                                                |
| 2026-04-23 | §4 逆リンクに `p51` §3.4.3（前走 ON）を追記                                                              |
