# 特徴パイプライン・リーク境界・前走データ（実装方針）

## 1. 目的と正本関係

本書は、**学習用 DataFrame に載る列**のうち、**リーク境界**・**前走の定義**・**今後の拡張の進め方**をコードと矛盾なく固定するための補助正本である。

- **モデルが読む列の正本**: `src/vanguard/analysis/features.py` の `get_feature_columns()`。
- **結合・SQL の正本**: `src/vanguard/analysis/data_loader.py`、ローダ出力列リストは `loader_merged_column_sets.py`。
- **特徴採否の手順**: `feature-selection-protocol.md`（P4-5）。
- **DB ビュー・テーブル定義**: `docs_jvstable/database/views.md`、`docs_jvstable/database/tables-*.md`。

実装を変えたら、本書の該当節を**同じ PR で更新**すること。

---

## 2. 列の三区分

混同を防ぐため、出走馬×レース行について次の三つに分けて考える。

| 区分                                      | 例                                                            | モデル特徴に入れるか             |
| ----------------------------------------- | ------------------------------------------------------------- | -------------------------------- |
| **A. ロードのみ**（結合・デバッグ・中間） | 結合キー、ローダ内部で使ったが `get_feature_columns` に無い列 | 原則いいえ                       |
| **B. ターゲット・事後評価用**             | `post_final_position` → `target_win` / `target_show`          | いいえ（ラベル・バックテスト用） |
| **C. 学習特徴**                           | `get_feature_columns()` が返す列 + Target Encoding 列         | はい                             |

`_SQL_RACE_ENTRIES` では当該レースの `post_*` を**ロードしている**が、**C（学習特徴）には載せない**（現行方針）。新規列を追加するときは **A/B/C のどれか**を必ず決めてから載せる。

---

## 3. 当該レースの `post_*` と DM 関連

- **着順・走破タイム・指数・コーナー通過順など**の当該レース `post_*` は **B** とみなし、**C には載せない**（現行方針）。
- **`post_dm_*` 一式**（`post_dm_time`, `post_dm_rank`, `post_dm_error_plus`, `post_dm_error_minus`, `post_dm_type` 等）: `race_entries` 上はいずれも**成績データとともに確定・同期される事後列**である（`docs_jvstable/database/tables-races.md`、`docs_jvstable/overview/data-sources.md` の「事後情報」区分）。**いずれも C には含めない**。学習用 `_SQL_RACE_ENTRIES` およびリアルタイム用 `fetch_race_feature_data` の SQL では **`post_dm_*` は SELECT しない**（必要なら `dm_mining_predictions` 由来の事前列を用いる）。
- **レース前の DM 情報を特徴に使う場合**: `dm_mining_predictions` の **`dm_time` / `dm_error_*` を秒変換した列**（`include_mining` 時の `_MINING_COLS` の `dm_time_sec` 等）を用い、`prediction_phase` の運用を仕様で固定する。

---

## 4. 前走データの定義と実装メモ

### 4.1 「前走」の意味

**前走**とは、人間が思う「カレンダー上の直前の登録」とは限らず、次で定義される。

1. 行の元はビュー `v_horse_previous_races`（定義は `docs_jvstable/database/views.md`）。
2. **出走取消・発走除外・競走除外**（`exception_cd` がビューで除外されるもの）はビューに**出てこない**。したがって `prev_rank = 1` は「ビューに載る走のうち、対象レース日より前で最新」の意味である。
3. ローダの `_SQL_PREVIOUS_RACES` は `vhp.race_date < target.race_date` で時系列境界を切り、`ROW_NUMBER() ... ORDER BY vhp.race_date DESC, vhp.race_id DESC` で順位付けする。

### 4.2 対象レース（target）側のフィルタ

`target` は `race_entries` から `data_division = '7'` 等で抜いており、**ビュー側（確定+速報）と区分が完全一致しない**場合がある。速報のみの期間の `post_*` 欠損などはデータ品質として別途扱う。

### 4.3 実装状況（`data_loader._SQL_PREVIOUS_RACES`）

1. **`ROW_NUMBER` のタイブレーク**: `ORDER BY vhp.race_date DESC, vhp.race_id DESC` を適用済みである（同一 `race_date` の並びを決定する）。
2. **ビューとの同期**: `docs_jvstable/database/views.md` の `v_horse_previous_races` に揃え、主要スカラーに加え **`prev_odds_anomaly`**、談話列（**`prev_kb_discourse_evaluation`**, **`prev_nk_stable_evaluation`**, **`prev_nk_training_evaluation`**）、LLM 構造化 JSONB（**`prev_kb_stable_comment_features`**, **`prev_nk_stable_comment_features`**, **`prev_kb_training_analysis_features`**）を SELECT している。
3. **`interval_days`**: 学習特徴に含まれる `interval_days` は **対象レース行の `race_entries.interval_days`** である（ETL / `derived_columns` の「前走確定日→当該レース日」。`docs_jvstable/development/ml-features.md` §interval_days）。マージ前走の `vhp.interval_days` は **`prev_interval_days`** としてロードされ、前走の「前走からの間隔」であり、**学習ホワイトリストには含めない**。ROW_NUMBER のタイブレークは `v_horse_previous_races` と「直前の確定走」の解釈で ETL と一致する前提である。
4. **`get_feature_columns()`**: 談話・JSONB などの `prev_*` 多列は**デフォルトの学習ホワイトリストには含めない**。`prev_odds_anomaly` については `build_features` が `prev_oa_*` 数値パイロット列を付与する（`get_feature_columns` 対象外、ablation 用）。その他 JSONB を数値化する場合も同様に ablation を別途行う。

### 4.3.1 前走 JSONB / 談話列のパース方針（正本は docs_jvstable）

ローダは **生の JSONB（または文字列）を DataFrame の object 列に載せるだけ**とする。キー意味・スキーマは次を正本とする。

| 列名                                                             | 型の目安        | 正本ドキュメント                                                                                                                                                                                                                                                                                                                                                  |
| ---------------------------------------------------------------- | --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `prev_odds_anomaly`                                              | `dict` / `None` | **JSON 構造の正本**: `docs_jvstable/operations/realtime.md` §6.1〜6.3（8 特徴量キー、`snapshots.t1`〜`t6`、`snapshot_minutes_before`、フォールバック時は `type` のみ等）。列の意味づけは `docs_jvstable/database/tables-races.md`、`docs_jvstable/database/naming.md`。当該レース行からの切り出し例は `data_loader` の `_SQL_ODDS_SNAPSHOT_FROM_ANOMALY_TEMPLATE` |
| `prev_kb_discourse_evaluation` 等                                | `str` / `None`  | `docs_jvstable/database/tables-races.md`（`race_entries_extra`）、`docs_jvstable/database/naming.md`（談話評価）                                                                                                                                                                                                                                                  |
| `prev_*_comment_features` / `prev_kb_training_analysis_features` | `dict` / `None` | `docs_jvstable/database/tables-auxiliary.md` §10（`analysis_result`、`target_column` 別）。既存の当該レース用特徴は `_SQL_STRUCTURED_COMMENT_FEATURES` で同じ JSON キーをフラット化しているため、前走を特徴に使うときは**同じキー解釈**で列を増やすか、JSON をそのまま後段で処理する                                                                              |

プロンプト改訂で JSON のキーが増減しうるため、**必須キー前提のパース**は避け、`dict.get` と欠損許容とする。

### 4.4 前走に `post_*` を含めてよいか

**よい。** それらは「過去のレースの確定情報」であり、対象レースより前の日付に紐づく限り、**当該レースの予測特徴としてリークではない**。ローダ結合キー `horse_cd` + `target_race_date`（＝対象の `race_date`）を誤らないこと。

---

## 5. 複数走の「生」列を特徴に入れる場合

- **一括で全列×5 走は避け**、少数列から段階導入する（着順・距離・馬場・斤量・間隔など）。
- 列名は **`prev{k}_*`** のように、**対象レースより前**であることが分かる規約にする。
- **有効走数**（0〜5）のような列を検討する（欠損パターンの情報）。
- 導入後は `feature-selection-protocol.md` に従い、既存の **1 走前 `prev_*`・Tier2 要約・`race_entry_stats`** との重複を踏まえて ablation・相関監査を行う。
- **パイロット実装**: `load_prev_k_position_pilot` が `prev1_position`〜`prev5_position` と `prev_runs_available_5` を `build_backtest_dataframe` に結合する（`loader_merged_column_sets.PREV_K_POSITION_PILOT_COLUMNS`）。**本番既定では `get_feature_columns` に含めない**（`include_prev_k_pilot=False`）。実験時は `profitability_runner` の `[model].include_prev_k_pilot` で有効化し、格子・ablation 合格後に既定 True 化または静的タプルへ昇格する（`feature-selection-protocol.md` §2.2・§4.2）。

---

## 6. `race_entry_stats` の騎手・調教師・細粒度着回数など

ドキュメント上、当該テーブルは**出走時点スナップショット**である（`docs_jvstable/database/tables-auxiliary.md`）。

**段階導入の手順（1 PR または連続 PR でこの順を守る）**

1. **候補の選定と棚卸し**: `feature-selection-protocol.md` §2.1（フェーズ 0）。`p45_race_entry_stats_inventory_vs_loader_res.csv` で `referenced_as_res_column=false` の列から、リーク・重複のない候補を絞る。
2. **重複整理**: 既存 `_SQL_ENTRY_STATS` / `_SQL_EXPANDED_STATS` の派生列・`build_features` 生成列と意味が重なるものは、先に統合方針を決めてから列を増やす。
3. **SQL でローダに載せる**: `data_loader.py` の該当 CTE の**最外側 SELECT**に列を追加する。`_SQL_EXPANDED_STATS` 側が適切ならそちらに載せ、ベース統計は `_SQL_ENTRY_STATS` に載せる。
4. **ローダ出力正本の同期**: `loader_merged_column_sets.py` の `ENTRY_STATS_LOADER_OUTPUT_COLUMNS` または `EXPANDED_STATS_LOADER_OUTPUT_COLUMNS` を、最終 SELECT の列名と**同一**に更新する（モジュール先頭コメントの手順）。
5. **DataFrame のみの段階（任意）**: 学習用 DataFrame に列が乗るが、`get_feature_columns()` にまだ入れないパターンもある（前走パイロット列と同様）。このときは本書 §2 の A/B/C を明記し、`p45_loader_columns_not_in_model_allowlist.csv` で期待どおりか確認する。
6. **モデル投入**: `features.py` の該当タプル（例: `_HORSE_STATS_COLS` / `_EXPANDED_STATS_COLS`）へ**少数列ずつ**追加する。あわせて `feature-selection-protocol.md` §3〜§6 の格子・ablation・合格条件で採否を決める。

**設計上の制約**

- **次元**: 距離帯・馬場・競馬場別の列は爆発しやすい。**解釈可能な集約**（率・スタート数）を優先する。
- **`jockey_cd` / `trainer_cd`**: 生 ID の大量投入より、TE や集約特徴との役割分担を決める。

---

## 7. 棚卸しツールとの関係

`uv run task analysis:report-feature-inventory-loader-gap` の出力:

- **`p45_feature_inventory_vs_loader_all_tables.csv`**: inventory の**全テーブル**行に対し、`data_loader.py` 内での参照の有無（エイリアス・`_SQL_*` ブロックベース）。
- **`p45_race_entry_stats_inventory_vs_loader_res.csv`**: `race_entry_stats` 限定の従来形式（`referenced_as_res_column`）。
- **`p45_loader_columns_not_in_model_allowlist.csv`**: ローダにあってモデル正本に無い列。**採否の進め方**は `feature-selection-protocol.md` §2.2 を正本とする（すべてを特徴に足すわけではない）。

機械照合の限界（サブクエリで `FROM race_entries` かつエイリアス無しの列など）は `src/vanguard/analysis/inventory_loader_reference.py` で **`_SQL_PREVIOUS_RACES` 内の `target` サブクエリ**を抽出し、`race_entries` の未修飾列名を照合する。

---

## 8. 実装チェックリスト（優先度の目安）

| 優先 | 内容                                                            | 状態                                                                                 |
| ---- | --------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| 高   | 前走 SQL の `ROW_NUMBER` タイブレーク                           | 対応済み                                                                             |
| 高   | `post_dm_*`（`post_dm_time` 等含む）を C に載せない方針を明文化 | 対応済み                                                                             |
| 中   | `features.py` 先頭から本書へのリンク                            | 対応済み                                                                             |
| 中   | 前走 SELECT とビュー（スカラー + JSONB・談話）                  | 対応済み                                                                             |
| 低   | `interval_days` と前走定義の整合検証                            | 文書化済み（§4.3）                                                                   |
| 低   | 5 走生列パイロット、`race_entry_stats` 大量列、inventory 拡張   | パイロット・inventory 対応済み（`race_entry_stats` の大量列追加は段階導入のまま §6） |
| 低   | 前走 JSONB を `build_features` で数値化するかの ablation        | `prev_oa_*` パイロット列あり（採否は ablation）                                      |
