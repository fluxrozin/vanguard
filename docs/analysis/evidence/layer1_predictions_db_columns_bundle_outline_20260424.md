# Layer1 `predictions` への DB 発走前列同梱 — 設計メモ（2026-04-24）

## 1. 目的

[`decision_layer_shadow_evaluation_20260424.md`](decision_layer_shadow_evaluation_20260424.md) **§8.6** および [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) **§1.1 (b)** に従い、**Decision 層の次のコード着手**は「Layer1 の `predictions` 契約に、発走前に観測可能な **DB 由来列**を同梱できる設計が固まった後」とする。本書は **実装 PR 前の設計境界**を 1 枚に固定する evidence である。仕様の代替ではない。

## 2. 背景（現状ギャップ）

1. **オフライン Stage1**: `profitability_runner` → `predictions.csv` は **`get_feature_columns` 由来の学習列**が中心であり、ローダが触れる列のうち **学習に載せない列**は行に残らないか、別経路のみである。
2. **Decision v0**: `decision_dataset` は `predictions` の既存列＋任意の **発走前オッズスナップショット**（`--join-odds-snapshot`）に依存する（[`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md) §1）。
3. **Walk-forward 証跡**: Decision の ROI は **現行 7 列**では walk-forward で 1.0 未満（`decision_layer_shadow_evaluation_20260424.md` §8.4）。追加信号は **発走前契約で `predictions` に載る列**から供給するのが §8.6 の前提である。

## 3. 同梱対象の定義（必須ルール）

| ルール                  | 内容                                                                                                                                                                                                                     |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **時刻**                | 対象レースの **発走前**に確定している情報のみ。`post_*`・確定配当・事後指数は **同梱しない**（`feature-selection-protocol.md` §11 と整合）。                                                                             |
| **Layer1 学習との分離** | 同梱列を **Layer1 純粋学習に混ぜるか**は別ゲート。禁止 JSON・`layer1_pure` の挙動を変える場合は [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §4.4 と合議が必要。                          |
| **メタ入力との分離**    | メタ CSV に市場由来列を足す変更は [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) のチェックリストが正本。`predictions` 同梱と **同一 PR で混線させない**（列の消費者を明示する）。 |
| **キー**                | 既存と同一の **`(race_id, horse_number, race_date)`**（またはリポジトリ正本の馬行キー）で **左結合可能**であること。                                                                                                     |

## 3.1 パイロット第 1 号（合意草案・`race_entries.odds_anomaly`）

**目的**: §8.6 の「DB 由来・発走前」を **いちばん依存の少ない列**から `predictions` 契約に載せるための **第 1 候補**を固定する（実装 PR の入力合意用。本節はコード差分の正本ではない）。

| 項目                                                   | 草案                                                                                                                                                                                                                                                                                                                                                                                                              |
| ------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **ソース**                                             | `race_entries.odds_anomaly`（JSONB）。SQL 断片は `data_loader._SQL_ODDS_SNAPSHOT_FROM_ANOMALY_TEMPLATE`（`load_odds_snapshot`）に既存。                                                                                                                                                                                                                                                                           |
| **データ導入時期**                                     | **2025 年 3 月以降**に中身が入る。それ以前の `race_date` では `odds_anomaly` 実体がなく、同梱列は**必ず欠損**（欠損率解釈は [`phase_a...`](phase_a_predictions_db_columns_bundle_20260425.md) §2.1）。                                                                                                                                                                                                            |
| **観測時刻**                                           | スナップショットキー（例: **`t6`**）に対応する `snapshots.{key}` と `snapshot_minutes_before.{key}`。発走前の事実のみ。                                                                                                                                                                                                                                                                                           |
| **`predictions` に載せる列名（案）**                   | 既存の `odds`（Stage1 由来）と混線しないよう、例: **`db_pre_race_odds`**（float）、**`db_minutes_before_snapshot`**（nullable int）、**`db_odds_snapshot_key`**（str・例 `t6`）。別案として `odds_t30_db` 等でもよいが、**メタ鎖の `odds_t30` 名と被らない**こと。                                                                                                                                                |
| **結合キー**                                           | `load_odds_snapshot` 戻りは **`race_id`, `horse_number`** のみ → `predictions` へは **`race_date` 帯**でロードしたスナップを **同一 `(race_id, horse_number)`** で左結合（`decision_dataset.load_pre_race_odds_snapshot_for_predictions` と同型）。                                                                                                                                                               |
| **Layer1 学習**                                        | `all_feature_cols` に **含めない**。WF の学習後、`predictions` DataFrame へ **列追加投影**する（**§4 (B)** `profitability` 同梱）。禁止 JSON に載る名前にしない（市場代理の `implied_*` 等を **ここから派生させない**なら学習列外のまま）。                                                                                                                                                                       |
| **Decision 消費**                                      | **実装済（2026-04-25）**: `build_decision_dataset_from_predictions` が同梱 `db_pre_race_odds` を `odds_pre_race` 供給元に用いる（`pre_race_odds_snapshot` 未指定時・タグ `predictions_bundled_*`）。スマーク数表: [`phase_a_predictions_db_columns_bundle_20260425.md`](phase_a_predictions_db_columns_bundle_20260425.md) §3.2。                                                                                 |
| **`build_decision_dataset` の `--join-odds-snapshot`** | `predictions` に **同一信号**を同梱した PR では、CLI 側の二重結合を避ける（**同梱 OR CLI 結合のどちらか**を PR で明示）。                                                                                                                                                                                                                                                                                         |
| **メタ**                                               | メタ CSV に流す場合のみ [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) §2。**Phase A ではメタ無変更**を推奨。                                                                                                                                                                                                                                                               |
| **Decision v0.1（任意・同梱後）**                      | 同梱 `db_*` 経路で `odds_pre_race` が得られたあと、**研究用**に `odds_layer1_backtest` と `log(odds_layer1) - log(odds_pre_race)`（列名 `log_odds_layer1_over_pre_race_db`）を **オプトイン**同梱できる。正本は [`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md) 項 5。`build_decision_dataset` の `--include-v0-1-extras`。Layer1 学習列・メタ鎖の別枠。 |
| **Shadow（`predictions` 直スコア）**                   | `decision_scorer.score_predictions`・`uv run task analysis:score-decision-predictions`（7/8 特徴の pickle を `auto` 判定。同梱 `db_pre_race_odds` を有効行で反映）。[`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md) §5・§6。本番 `race_decision` ルール置換ではない。                                                                                    |

次の実装 PR でやることのチェックリスト素地: §5 の各項に、この列セットを **「新列」**として追記する差分を当てはめる。

## 4. 実装タッチポイント（案）

**ラベル（採用）**: 本節の項は **(A)〜(F)** と表記する（旧メモの §2G〜§2K 等の非公式ラベルに代わる正本）。**別物**: メタ市場列追加の**合議 6 項**は [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) **§2 (A)〜(F)**（**本書の (A)〜(F) とは対応しない**。混同防止のため、メタ合議のときは**必ず**当該ファイル名を併記する）。

| ラベル | 旧非公式      | 内容                                                               |
| ------ | ------------- | ------------------------------------------------------------------ |
| (A)    | §2G           | 列メタ 1 枚（`db_*` のソース / SQL 観測箇所）                      |
| (B)    | §3J           | `profitability_runner` 同梱 → `predictions.csv`                    |
| (C)    | §2H           | `build_meta_dataset` ホワイトリスト（`db_*` はメタに**出さない**） |
| (D)    | §2I           | オフライン主レーン・API 同梱は別合議                               |
| (E)    | —             | v0.1 実装済、WF 本番既定は**別ゲート**                             |
| (F)    | §2K / Phase C | メタ/Stage1 採択**未**                                             |

実装順は合議のうえ調整するが、**依存の単方向**を崩さないこと。

- **(A)** [x] **列メタデータ**: 同梱列の **ソーステーブル・SQL 断片・観測タグ**を [`phase_a_db_pre_race_odds_column_metadata_20260425.md`](phase_a_db_pre_race_odds_column_metadata_20260425.md) に 1 枚化（`operations-guide.md` §5.0 のトレース方針と整合。§3.1 パイロットと併用）。
- **(B)** [x] **`profitability_runner` / `run_walk_forward` の出力**: `[model] bundle_db_pre_race_odds_in_predictions` が真のとき、walk-forward 後 `merge_db_pre_race_odds_snapshot_into_predictions` で **export 専用**列を左結合し、同 `predictions` を `predictions.csv` へ。禁止列通過**後**の帯、**学習特徴**は従来どおり `get_feature_columns` 系。ログ: 「`predictions` に DB 発走前オッズ列を同梱 (export 専用・学習特徴には未使用)」。
- **(C)** [x] **`build_meta_dataset`**: 出力は `output_cols` による**列ホワイトリスト**のみ。`db_pre_race_odds` / `db_minutes_before_snapshot` / `db_odds_snapshot_key` は**ホワイトリスト外**のため、メタ CSV には**出力されない**（入力 `predictions` から一時的に来ても、最終 `merged[output_cols]` で落ちる。メタ市場拡張は `meta_market_column_boundary_20260423.md` 合議 **§2 (A)〜(F)** の**別枠**）。
- **(D)** [x] **`realtime_features` / API**: 同梱 `db_*` の**主レーン**は**オフライン**の研究 Run（`profitability_runner` 終端 `predictions.csv`）とオフライン分析。`single_race_opt` 週次パイプラインや本番 API で **必ず同一列名**を揃える要件は**課していない**（要 Phase 以降・**別**接続/合議）。[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) **§2.1** の v0 / v0.1 行境界の補足と整合。
- **(E)** **decision_dataset / decision_contract**（継続）: ~~拡張スキーマ v0.1（`odds_layer1_backtest` 等、オプトイン）の列名と列順~~は **実装済**（既定の v0 ビルドは不変）。`train_decision_lgbm` / `decision_train.train_decision_lgbm` に **`--feature-set v0_1`** も**実装済**（v0.1 CSV 用）。**walk-forward 本番ライン**で LGBM を v0.1 既定にするか・`DECISION_ROW_SCHEMA` の正本切替は**別ゲート**（仕様追記・メタ列鎖と合議）。
- **(F)** **メタ入力や Stage1 学習**（未）: 同梱列をそこに載せる採否は**未**（`meta_market_column_boundary_20260423.md` および下表 **(G)〜(J)** を含む**別**ゲート）。

## 5. 着手前ゲート（チェックリスト）

**ラベル（採用）**: 下表 **(G)〜(J)**。本表は **(A)〜(F) の次段**（PR マージ前・設計/ドキュ同時更新）用。

**2026-04-25（前進）**: Layer1 参照レーン相当の **学習列名 × 禁止 JSON** の静的突合（違反 0）は [`layer1_pure_banned_inventory_alignment_20260425.md`](layer1_pure_banned_inventory_alignment_20260425.md) で完了。以下の PR 実装ゲートは **未チェック**（同梱実装・仕様追記・メタ波及が入るまで）。

- **(G)** [ ] [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) **§2 (A)〜(F)** および**該当節**を満たす（**メタ**に同梱列等を**流す**場合。メタ市場列追加用の 6 項＝**本書 (A)〜(F) ではない**）。**前進（適用外の明示）**: メタ入力 CSV の**列を増やさない**PR（本書の Phase A 同梱のみ・**§4 (C)** どおり `db_*` をメタに**書かない**）では、**(G) の満足対象外**（レビューで N/A 可、§2 全項のチェックは**不要**）。
- **(H)** [ ] [`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) §3.4（本番反映）と **§11**（リーク）に照らし、**比較期間・seed・証跡 1 枚**を先に書く。**前進（適用範囲）**: **本番・採択**や **メタ/Stage1 の列契約**を変える PR では (H) **必須**。**研究 Run 限定**で `predictions.csv` に export 専用列を同梱する**だけ**（メタ不変・本番 TOML 不変）の PR では、§3.4 は**非該当**となり得る。§11 の**観点**（発走前のみ・`post_*` 禁止）は本書 **§3** および `layer1-decision-layer-spec` **§3** の**自己参照**で足り、比較期間・**seed**は **ablation/再現実験を伴う**変更で証跡に**必須**（単なるコードパス実証のスモークは [`phase_a_predictions_db_columns_bundle_20260425.md`](phase_a_predictions_db_columns_bundle_20260425.md) 正本）。
- **(I)** [x] `layer1-decision-layer-spec.md` **§2.1**（v0 / v0.1 行スキーマと境界）を 2026-04-26 追記。§3 タイムトラベル表の列名の**詳細**は同 §2.1・`decision_contract` を正本とする。将来の本番接続 PR で再掲可。
- **(J)** [ ] T3-5 同時更新先を PR 説明に**列挙**する。雛形は**§5.1**（コピー可）。本項は「該当ファイルの**点検**を PR 本文に**貼る**」ことで満たす。ドキュ**本文**の更新はスキーマ**本拡張**・本番配線**変更**の PR 時のみ**必須**。

### 5.1 PR 同時更新の列挙テンプレ（(J)）

`predictions` の**同梱列**・**Decision/メタ境界**を変える差分のとき、PR 説明に**そのまま貼り**、該当行にチェックまたは N/A を付ける。軽微な**ユニットテストのみ**の PR では (J) も **N/A** 可（チーム方針に従う）。

| #   | パス                                                                                                        | 点検内容（例）                                                                                                         |
| --- | ----------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| 1   | [`docs/spec/system-design.md`](../../spec/system-design.md) **§4.4**・**§5**                                | Layer1 / Decision / 成果物 `predictions.csv` の境界。§5.1 の export 専用列の 1 行。                                    |
| 2   | [`docs/spec/api-and-data-contract.md`](../../spec/api-and-data-contract.md) **§7.5** 他                     | バッチ成果物・I/O 契約に**新列**が**必須**でない限り表は**任意追記**（本番 REST が `db_*` を**返す**等の**別**合議）。 |
| 3   | [`docs/spec/layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) **§2.1・§3**          | v0 / v0.1 行・タイムトラベル。                                                                                         |
| 4   | [`docs/spec/feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) **§3.4・§11**         | (H) 該当 PR のとき**必須**・それ以外 N/A 可。                                                                          |
| 5   | [`docs/guide/execution-backlog.md`](../../guide/execution-backlog.md)                                       | 本テーマのメモを**1 行**更新要否（任意）。                                                                             |
| 6   | 本書 **§4 (A)〜(F)**                                                                                        | 同梱・メタ**非**出力・レーン。                                                                                         |
| 7   | `docs/analysis/evidence/phase_a_*.md` または **Run 証跡**                                                   | 数表・TOML 断片の**前進**があれば 1 枚更新。                                                                           |
| 8   | [`docs/analysis/evidence/meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) | メタ列を**増やす**差分**のみ** (G) とセット。                                                                          |

## 6. ロールアウト案（参考）

1. **Phase A（オフラインのみ）**: 拡張 `predictions` を **研究 Run ディレクトリ限定**で生成し、`build_decision_dataset` → walk-forward で効果測定。本番 TOML・API は不変。再現コマンド・pytest 一括: [`phase_a_predictions_db_columns_bundle_20260425.md`](phase_a_predictions_db_columns_bundle_20260425.md) **§3.3**、`uv run task analysis:phase-a-b-research-unit-tests`。
2. **Phase B（Decision のみ）**: `decision_train` / `decision_scorer` / `score_decision_predictions` CLI が v0.1 特徴を**オプトイン**で読む（**実装済 2026-04-26**）。`uv run task analysis:phase-a-decision-r-d-smoke --`（`--lgbm-shadow`、併用で `--include-v0-1-extras` 時 **v0 + v0.1** 双方の LGBM+Shadow 成果物）で同梱行の試走可。Layer1 本番 weights・WF 既定接続は不変。
3. **Phase C（任意）**: メタ入力や Stage1 学習へ載せるかは **別採否**（§4 **(F)**・§5 **(G)〜(J)** のゲート）。

## 7. 関連ドキュメント

- [`decision_layer_shadow_evaluation_20260424.md`](decision_layer_shadow_evaluation_20260424.md) §8.6（着手条件）
- [`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md)
- [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §1.1・§2.1・§3・§4.4
- [`phase_a_db_pre_race_odds_column_metadata_20260425.md`](phase_a_db_pre_race_odds_column_metadata_20260425.md)（**§4 (A)**: 同梱列のソース / SQL 観測箇所 / 列名 1 枚）
- [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) **§2 (A)〜(F)**（メタ市場列**追加**の合議；本書 **§4 (A)〜(F)** とは**別**）
- [`feature-selection-protocol.md`](../../spec/feature-selection-protocol.md) §3.4・§11
- [`operations-guide.md`](../../guide/operations-guide.md) §5.0（R0〜R5）
- [`system-design.md`](../../spec/system-design.md) **§5.1 項 4**（`predictions.csv` の export 専用列の**任意**同梱）
- PR 用 **(J)** 雛形: 本書 **§5.1** の表

## 8. 改訂履歴

| 日付       | 内容                                                                                                                                                                                                                                        |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-24 | 初版（C〜E バッチの D 成果物として追加）                                                                                                                                                                                                    |
| 2026-04-25 | §5 に Layer1 禁止 JSON 突合の前進メモ（静的ゲート）を追記                                                                                                                                                                                   |
| 2026-04-26 | **§3.1** パイロット第 1 号（`odds_anomaly` スナップ・列名案・Layer1/Decision/メタの分離）を追加                                                                                                                                             |
| 2026-04-26 | §3.1 に **Decision v0.1 任意行**、§4 項 5 に v0.1 オプトイン実装の注記（本番 LGBM 配線は別）                                                                                                                                                |
| 2026-04-26 | §4 項 5: `decision_train` / `train_decision_lgbm` の v0.1 特徴**CLI 配線**を追記、WF 本番切替は別ゲートのまま                                                                                                                               |
| 2026-04-26 | §3.1: Shadow 行（`analysis:score-decision-predictions`・`decision_scorer`）を追記                                                                                                                                                           |
| 2026-04-26 | §6: Phase B の部分実装（LGBM/Scorer/スモーク `--lgbm-shadow`）を追記                                                                                                                                                                        |
| 2026-04-26 | スモーク: `analysis:phase-a-decision-r-d-smoke`、`--lgbm-shadow`+v0.1 時の LGBM+CSV 二系                                                                                                                                                    |
| 2026-04-26 | `layer1-decision-layer-spec` **§2.1** 追記に合わせ §5 ゲート 1 行を [x]、§7 リンクに §2.1                                                                                                                                                   |
| 2026-04-25 | **§4** 項 1〜4 を [x]（[G: 列メタ 1 枚](phase_a_db_pre_race_odds_column_metadata_20260425.md)・H: `build_meta_dataset` ホワイトリスト・I: オフライン主レーン）・**§2K/§4 項 6** で Phase C メタ/Stage1 を**未採択**明記。§7 に G 正本を追加 |
| 2026-04-25 | **§4 (A)〜(F)** ・**§5 (G)〜(J)** ラベル正本化。メタ合議 6 項は `meta_market_column_boundary` **§2 (A)〜(F)**（本書と非対応）を明記                                                                                                         |
| 2026-04-25 | **§5.1** (J) テンプレ 8 行 **(G)(H) 前進**（N/A 条件）。`system-design` §5.1 項 4・`api-and-data-contract` §7.5 下に**同梱列**1 行ずつ。§3.1 表「§4 項2」→ **§4 (B)**                                                                       |
| 2026-04-25 | Phase A/B: `phase_a_predictions...` **§3.3** 手順、`analysis:phase-a-b-research-unit-tests`、`test_phase_a_decision_r_d_smoke.py`（DB モック E2E）                                                                                          |
