# 特徴量選択プロトコル（全面見直し）

## 目次

- [1. 文書の目的と正本関係](#1-文書の目的と正本関係)
- [2. スコープ](#2-スコープ)
- [3. 事前に固定する条件（チェックリスト）](#3-事前に固定する条件チェックリスト)
- [4. 本番／週次に揃えるフラグ集合（Stage1）](#4-本番週次に揃えるフラグ集合stage1)
- [5. 実験格子（必須シナリオ）](#5-実験格子必須シナリオ)
- [6. 選択手法の位置づけ](#6-選択手法の位置づけ)
- [7. メタ層（feature_control）](#7-メタ層feature_control)
- [8. 成果物と証跡](#8-成果物と証跡)
- [9. P4-4（テキスト列単位採否）との並行](#9-p4-4テキスト列単位採否との並行)
- [10. 週次運用との関係](#10-週次運用との関係)
- [11. リーク境界と前走データ](#11-リーク境界と前走データ)
- [12. 参照ファイル一覧](#12-参照ファイル一覧)
- [13. 改訂履歴](#13-改訂履歴)

---

## 1. 文書の目的と正本関係

本書は、Stage1（第1段・LightGBM/CatBoost 系 Walk-Forward）およびメタモデル層にわたる**特徴量の採否・縮約・再検証**を、再現可能な手順として固定する正本である。

- **特徴量列名の生成契約**（静的列の集合）: `src/vanguard/analysis/features.py` の `get_feature_columns()` を実装正本とする（概要は `docs/spec/methodology-and-metrics.md` §4 を参照）。
- **評価指標・運用監査の第一級**: `methodology-and-metrics.md` §3 を参照する。
- **テキスト由来列の列単位移行**: P4-4（`docs/spec/future-work-track.md` §6）と本プロトコルを**並行**させる。詳細は §9 を参照。
- **中長期タスク ID**: バックログ上は **P4-5** とする（`docs/guide/execution-backlog.md`、`future-work-track.md` §7）。
- **メタ入力への市場由来列追加**（`build_meta_dataset` 出力列・`[feature_control]` 等）: 着手前に [`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) と [`layer1-decision-layer-spec.md`](layer1-decision-layer-spec.md) §3 を満たす。

本プロトコルで採否が確定した場合は、`methodology-and-metrics.md` §7 の変更管理（特徴量定義・指標）に従い、関連 spec を同期すること。

- **本番への一貫反映**の完了定義は **§3.4** を正本とする（コード・Stage1・メタ鎖・推論バンドル・運用ゲート・文書）。

---

## 2. スコープ

| 層         | 対象                                                                 | 正本・操作面                                                                                                                                            |
| ---------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Stage1** | `build_features()` が生成する列 + Walk-Forward 内 Target Encoding 列 | `profitability_runner` の TOML（`[run]` / `[model]`）および `run_walk_forward()` の引数。`get_feature_columns()` の各 `include_*` / `expanded`          |
| **メタ**   | メタ学習入力 CSV の列                                                | 各 `meta_model*.toml` の `[feature_control]`（`drop_columns` / `drop_prefixes`）、およびメタ用データセット生成（`build_meta_dataset` 等）の入力スキーマ |

**両層を同一プロジェクトとして扱う理由**: Stage1 の出力列が変わるとメタ入力の列集合が変わるため、**シナリオ（オッズあり/なし・expanded 等）ごとに** R1→R2→R3 の鎖（`future-work-track.md` §5.2 の R 表）を揃えて比較する。

### 2.1 DB 情報をフルに活かすための棚卸し (フェーズ 0)

`race_entry_stats` 等の**物理カラム**は inventory 上は数百あるが、学習 DataFrame に載るのは `data_loader.py` の SQL が参照・派生した列に限られる。さらに `get_feature_columns()` が**モデル投入のホワイトリスト**であるため、「DB にあるがモデルに入っていない」は**設計上の常態**である。

1. **DB 候補の一覧**: `artifacts/feature_exploration/feature_column_inventory.csv`（または shortlist）。
2. **ローダが物理列を触っているか（テーブル横断）**: `uv run task analysis:report-feature-inventory-loader-gap`（実体は `scripts/report_feature_inventory_loader_gap.py`）。**全テーブル**の突き合わせは `p45_feature_inventory_vs_loader_all_tables.csv`（`referenced_in_loader_sql` / `loader_match_detail`）。`race_entry_stats` のみ従来形式で掘る場合は `p45_race_entry_stats_inventory_vs_loader_res.csv` の `referenced_as_res_column=false` を優先する。
3. **ローダ出力列がモデル正本に含まれるか**: 同コマンドの `p45_loader_output_vs_get_feature_columns.csv`。`p45_loader_columns_not_in_model_allowlist.csv` は **結合キー (`race_id`, `horse_cd`)・生カウント・中間列**が並ぶことが多く、すべてが「追加すべき特徴」ではない。
4. **SQL 最終 SELECT 列名の正本**: `src/vanguard/analysis/loader_merged_column_sets.py`（`_SQL_ENTRY_STATS` / `_SQL_EXPANDED_STATS` を変更したら同ファイルを必ず同期する）。
5. **リーク境界・前走の定義・拡張の進め方**: 本書 §11 を参照する（本節の機械棚卸しと独立に、設計判断を固定する）。
6. **再実行タイミング**: `data_loader.py` の `_SQL_*`、`loader_merged_column_sets.py`、`get_feature_columns()`、またはパイロット列定義（例: `PREV_K_POSITION_PILOT_COLUMNS`）を変えたら、本コマンドを**同じ PR または直後のコミット**で再実行し、生成 CSV をリポジトリに含めるか、証跡として `docs/analysis/evidence/` に実行日・コミットハッシュと行数サマリを残す。
7. **直近の証跡例**: `docs/analysis/evidence/p45-inventory-loader-gap-rerun-20260407.md`（再実行のたびに日付付きファイルを追加してよい）。

**フェーズ 0 の完了条件**: 次を満たすこと。

1. 手順 1 の inventory 入力が存在し、手順 2〜3 のコマンドがエラーなく終了し、4 種類の出力 CSV が生成されること。
2. 手順 6 に従い、**実行日・コミットハッシュと行数サマリ**を `docs/analysis/evidence/` に残すこと（`artifacts/**/*.csv` は `.gitignore` のため、リポジトリに CSV を置かない運用でもよい）。
3. 手順 3 の `p45_loader_columns_not_in_model_allowlist.csv` について、**§2.2 の三区分**で解釈が文書化され、列集合の変更があれば CSV を再生成し §2.2 を更新すること。

完了後の追加候補の取り込みは、格子・ablation・リーク監査の後に `features.py` / ローダへ進める（§5 以降）。

### 2.2 `p45_loader_columns_not_in_model_allowlist.csv` の解釈（採否の進め方）

本 CSV は「ローダが DataFrame に載せているが、`get_feature_columns(全オプションオン)+TE` に含まれない列」の一覧である。**行が出たからといってすべてをモデルに足すことはしない**。典型は次の三区分である。

| 区分                         | 例（概念）                                                                                        | モデルへの扱い                                                                                                                                               |
| ---------------------------- | ------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **結合キー・識別子**         | `race_id`, `horse_cd`                                                                             | **投入しない**（高基数・目的外）。結合・デバッグ・ラベル付け用。                                                                                             |
| **派生率と冗長な生・中間列** | `horse_running_style_*` 生カウント、`horse_total_wins`、`jockey_*_wins`、`trainer_career_wins` 等 | 多くは **率・`horse_total_prize_log`・脚質確率** 等で既に要約済み。**原則追加しない**。追加を検討する場合は仮説を立て、§6 の単列 ablation で効くか確認する。 |
| **意図的パイロット**         | `prev1_position`〜`prev5_position`, `prev_runs_available_5`                                       | 本書 §11 のとおり **ホワイトリスト外**。採用は格子・ablation 合格後に `get_feature_columns` へ段階追加する。                                                 |

上記は 2026-04-07 時点の 17 件（`p45-inventory-loader-gap-rerun-20260407.md`）のレビューに基づく運用方針である。列集合が変わったら CSV を再生成し、区分が増えた場合は本節を更新する。

---

## 3. 事前に固定する条件（チェックリスト）

### 3.0 Walk-Forward と Target Encoding（実装前提の固定）

以下は `src/vanguard/analysis/model.py` の `run_walk_forward` に合わせた**比較の前提**である。変更した場合は本節と `methodology-and-metrics.md` を同期すること。

1. **TE とテスト**: 各 fold で Target Encoding の統計は**当該 fold の学習期間の行のみ**から計算し、テスト期間に適用する（テストのラベルは TE に使わない）。
2. **TE とキャリブレーション**: `calibration_method != "none"` のとき、学習期間を日付で fit / calib に分割する場合、TE の統計は **fit 側の行のみ**から計算する。キャリブレーション用ホールドアウトのラベルは TE 統計に**含めない**。
3. **過去数値との比較**: 上記 2. を満たす実装へ修正したコミットより**前**の Stage1 の logloss 等と、修正後の数値を**厳密な同一線上の比較**として扱わない。特徴選択・本番ベースラインの更新は、**同一 TOML での再計測**を新しい基準とする。
4. **`FoldResult.n_train`**: 分類器に渡す **fit 行数**を表す（学習期間カレンダー上の全日・全行数とは一致しない場合がある）。

### 3.1 目的と合格条件

1. **第一級指標**（採用判定）: `roi_proxy_corrected`、`max_drawdown`、`n_bets`、下位分位・seed/期間による安定性（`methodology-and-metrics.md` §3.1）。
2. **運用監査**（併記）: `recommended_action`、`rollback_reason`、`no_bet_rate`、必要に応じ runtime 補正監査（§3.2）。
3. **合格ライン**: ベースライン（本番 TOML相当）対比で、上記のどの変化を「許容」とするかを**数値またはチェック項目**として事前に記載する。logloss 等の単一指標のみでの最終採否は行わない。Walk-Forward 実装の更新（§3.0）のあとは、比較用ベースラインを**再計測した値**に置き換える。
4. **P4-5 Stage1 格子の事前定義例**: `docs/analysis/evidence/p45_t5_acceptance_criteria.md`（確定合成倍率と `correction_factor_estimator` 由来プロキシの区別、暫定しきい値、seed/メタ/運用の未実施項目）。

### 3.2 データ期間と分割

1. **比較に用いる `train_start` / `test_end`**: 本番採用 TOML と同一にするか、研究用に延長するかを明示する。延長する場合は**全シナリオで同一カレンダー**とする。
2. **Walk-Forward**: Stage1 は `profitability_runner` の `[period].fold_size_days` 等に従う。メタは `[period].fold_size_days` / `min_train_days` が**別パラメータ**であるため、「最終判断を Stage1 の WF で行う」「メタの WF で行う」を文書化し、**混在解釈**を避ける。

### 3.3 再現性

1. `run.seed`、採用 TOML パス、Git コミット、主要成果物パスを証跡に残す。
2. 週次ラベルと `predictions.csv` のキー整合は `export-confirmed-odds-for-predictions --strict` の運用に従う（`operations-guide.md` 系）。

### 3.4 本番反映チェックリスト（固定）

特徴量選択を**本番運用に一貫反映**するときの完了定義である。**§3.1 の合格条件**を満たしたうえで、以下を**上から順に**完了する。採否の最終記録は Step 4 様式でよい（`docs/analysis/evidence/p45_step4_adoption_checklist.md` を流用・別名で複製してもよい）。

**進行記録の例（A0・§3.4 順）**: `docs/analysis/evidence/p45_a0_section34_progress_20260410.md`（A〜G のチェックを証跡に追記していく）。

#### A. 着手前（必ず先に固定する）

- [ ] **合格ライン**を数値またはチェック項目として文書化した（§3.1。単一指標のみでの最終採否は行わない）
- [ ] **比較期間**（`train_start` / `test_end`）と **seed**、**採用候補の Stage1 TOML パス**を証跡に書いた（§3.2・§3.3）
- [ ] **本番に載せるセル／シナリオ**（例: 格子セル A のみ、prev_k 追加可否）を一文で決めた（§5）

#### B. コード・ローダ・TOML

- [ ] **`get_feature_columns()` / `build_features()`** と **`[model]`** が意図する列集合に一致している（§4）
- [ ] `data_loader` / **`loader_merged_column_sets.py`** を変更した場合は **§2.1** の棚卸し（`analysis:report-feature-inventory-loader-gap`）と解釈文書を更新した
- [ ] 採用 **Stage1 TOML** を正本として保存し、`load_config` または既存の TOML 検証で**破綻がない**ことを確認した
- [ ] **`[period]`** が本番意図と一致している（メタの `fold_size_days` 等は Stage1 と別パラメータである旨を混同していない。§3.2）

#### C. Stage1 学習成果物

- [ ] **`profitability_runner`** を採用 TOMLで完走し、**`predictions.csv`（および Run メタ）のパス**を証跡に記した（§8）
- [ ] 推論バンドル用に **`unified_opt_*_stage1_export.toml` 等**が必要なら、**`operations-guide.md` §5.1** の手順で **Stage1 エクスポート**を再生成した

#### D. メタ鎖（データセット → 学習）

- [ ] **`build_meta_dataset`**（またはプロジェクト標準のメタ入力生成）を、**上記 Stage1 出力**に合わせて実行し、メタ CSV のパスを固定した
- [ ] **`meta_model_runner`**（必要なら **`meta_model_optimizer`**）を、採用する **メタ TOML** で実行し、**`run_meta.json`** または同等の要約を得た
- [ ] メタ TOML の **`[data] input_path`**、**`[feature_control]`**（`drop_*`）が、**実在列**と矛盾しない（§7）
- [ ] メタの **`[period].test_end`** と Stage1・確定オッズ・週次の **`week-label`** 整合を **R1 前**に確認した（4 TOML 同一日付 · [`operations-guide.md`](../guide/operations-guide.md) §3.1.1.1 · `export-confirmed-odds-for-predictions --strict`）
- [ ] メタ入力に **オッズ・人気・インプライド等の市場由来列**を新設・変更する場合は [`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) を満たした（`layer1-decision-layer-spec.md` §3・`build_meta_dataset` の Split Odds 前提）

#### E. 推論バンドル（本番コンテナ・API）

- [ ] **`VANGUARD_MODELS_DIR`**（既定 `artifacts/models`）に **`stage1_model.joblib`** 等、**§5.1 契約どおり**のファイルを配置した（`system-design.md` §9.3）
- [ ] バックエンドの **キャッシュ再起動**等、**`operations-guide.md`** にあるデプロイ後確認を行った
- [ ] **`best_portfolio_config.toml`** 等、券種・ポートフォリオ側を**独立に**変えた場合は、その変更も記録した（メタと混同しない）。**枠連**（`w_frame_quinella`・閾値・オッズ帯）を含む。**反映後**は **`prediction_service` の `_portfolio_params_cache`** のため **API 再起動**が必要な場合がある（`operations-guide.md` O3・`api-and-data-contract.md` §5.3）

#### F. 運用ゲート

- [ ] **新週到達後**に本番レーンを進める場合は **`operations-guide.md` §3.1.1**（全鎖）と **`execution-backlog.md` P0-A**（`run-weekly-pipeline`、`mvp_weekly`、`recommended_action`）を確認した（同書「運用ポリシー」）
- [ ] 設定変更直後に **多週 shadow** や感度を回すかどうかを決め、実施した場合は出力パスを証跡に残した（§10・`operations-guide.md` §3.6）

#### G. 文書・変更管理

- [ ] **`methodology-and-metrics.md` §4 / §7** の該当箇所（特徴量定義・採用判定・変更管理）を更新した（§7 と §3.4 の整合）
- [ ] **`docs/history/results-history.md`** §6 に要約行を追記した
- [ ] 主レーンの **`run-config-path` 例**を変えた場合は **`operations-guide.md` §5.4.2** および **`execution-backlog.md`** のコマンド例を同期した

---

## 4. 本番／週次に揃えるフラグ集合（Stage1）

### 4.1 原則

- **ベースライン 1 本**は、現行の Stage1 本番用 `profitability_runner` 設定（例: `configs/backtest/unified_opt_best_t67_fsd21.toml` または `unified_opt_best_t67_fsd21_stage1_export.toml`）と**同一の `[run]` / `[model]`** とする。
- 実験因子（§6）を振る際は、**ベースラインから 1 軸ずつ**ずらし、他は本番値のままにする（探索空間の爆発を防ぐ）。

### 4.2 対応表（概念）

| TOML / 設定                                                                                                | `get_feature_columns` / 処理への影響                                                                                                                                                                                                |
| ---------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `[model].include_odds`                                                                                     | オッズ関連静的列の on/off                                                                                                                                                                                                           |
| `[model].tier2`                                                                                            | Tier2 列群                                                                                                                                                                                                                          |
| `[model].include_structured_comment` / `structured_comment_ablation` / `structured_comment_keep_features`  | 構造化コメント列。ablation は `profitability_runner` 内 `_apply_structured_comment_ablation`                                                                                                                                        |
| `[model].include_expanded`                                                                                 | `expanded=True` 時の拡張統計列（`_EXPANDED_STATS_COLS`）                                                                                                                                                                            |
| `[run].include_expanded_stats` 等                                                                          | DB 結合・生成の可否（学習に列が存在する前提）                                                                                                                                                                                       |
| `[model].include_cross` / `include_sire_stats` / `include_synthetic` / `include_mining` / `include_burden` | 各オプション群                                                                                                                                                                                                                      |
| `[model].include_prev_k_pilot`                                                                             | 前走順位パイロット列（`loader_merged_column_sets.PREV_K_POSITION_PILOT_COLUMNS`）。**`[run].include_previous_features = true` と併用**すること（列が無いときは WF 側で黙ってスキップされる）                                        |
| `[model].include_interval_days`                                                                            | `include_prev_scalar_block=true` のとき **`interval_days` を学習ホワイトリストに含めるか**（既定 `true`。`false` は前走3列のみ・§8.1 H8）。`include_prev_scalar_block=false` のときは無視され `interval_days` のみが残る            |
| `[model].include_prev_position` / `include_prev_last_3f` / `include_prev_speed_nishida`                    | `include_prev_scalar_block=true` のとき **`prev_position` 等をホワイトリストに含めるか**（いずれも既定 `true`。いずれかを `false` にすると **当該 1 列のみ**除外・§8.1 H9〜H11 等）。`include_prev_scalar_block=false` のときは無視 |
| `[model].roi_proxy_weight_mode`                                                                            | `include_odds=False` のとき **`none` 以外は `odds` 列を要求**し得る（`model.py` の検証）。オッズなしシナリオでは `none` に固定する                                                                                                  |

### 4.3 Target Encoding（現行実装の注意）

- TE とキャリブ分割のリーク境界は **§3.0** を正本とする。
- `run_walk_forward` は `get_target_encoding_columns()` を**引数なし**で呼び出し、fold 内では `compute_target_encoding(...)` を用いる。
- 現行の `compute_target_encoding` は内部で `get_target_encoding_keys(expanded=False)` を使用する（血統拡張 TE は**この関数経路では常にオフ**）。`include_expanded=True` は主として**静的の拡張統計列**の追加として解釈される。TE キーを `expanded` に連動させる変更を行う場合は、本書と `methodology-and-metrics.md` を更新し、証跡を残す。

---

## 5. 実験格子（必須シナリオ）

以下を**最低限の比較単位**とする。命名は証跡ディレクトリと一致させる。

| 軸             | 水準                                                       | 備考                                                                                                      |
| -------------- | ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| **オッズ特徴** | `include_odds=True` / `False`                              | オッズなしでは §4.2 のとおり `roi_proxy_weight_mode` を整合させる                                         |
| **expanded**   | 本番値（多くの現行 TOML では `true`） / `false` での再検証 | `features.py` docstring と本番 TOML の差は**再検証で解消**を狙う。結論後は docstring・§4.3 の整合を見直す |

**推奨**: 上記 2 軸で少なくとも **4 セル**（オッズ × expanded）の Stage1 結果を揃えたうえで、メタ鎖（データセット再生成→学習）を同一 `test_end` で繰り返す。

**設定ファイル対応（本番ベースライン系）**: セル A〜D と `profitability_runner` のパス対応は `docs/analysis/evidence/p45_stage1_grid_and_prev_k_runbook.md` §1 を正本とする（セル A は `configs/backtest/unified_opt_best_t67_fsd21.toml`、セル B〜D は `unified_opt_best_t67_fsd21_p45_cell_*.toml`）。詳細な実験計画表は `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md` §1.3 も参照する。

**前走順位パイロットの ablation（任意・§6）**: 各セルでベースライン対 `[model].include_prev_k_pilot=true` の対照 TOML を `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_*_prev_k_pilot.toml` に置く（一覧は `p45_stage1_grid_and_prev_k_runbook.md` §2）。結果の転記テンプレは `docs/analysis/evidence/p45_stage1_grid_results_template.md`（記入例: `docs/analysis/evidence/p45_stage1_grid_results_20260408.md`）。

---

## 6. 選択手法の位置づけ

1. **木の gain / split 重要度**: 説明・デバッグ用。単独では削除根拠にしない。
2. **`importance_audit`（permutation / SHAP）**: 監査・候補抽出。fold 横断で安定して弱い列を**削除候補**とする。
3. **sklearn 参照選択子**（L1 / RFE / Permutation Importance）: `methodology-and-metrics.md` §5.4 に従い、**参照選択子のみを理由に本番拒否しない**。投票は優先度付け用。
4. **最終採否**: Walk-Forward 上の ablation（列またはグループ）と、§3.1 の運用指標での悪化なしを必須とする。
5. **Layer1 純粋レーン（H56+）の運用**: 手動 1 本ずつ ablation を連番で増やす方式は停止し、**ゲート付き局所探索**を既定とする。手順は (a) `analysis:a2-layer1-gated-optuna` で局所探索、(b) 上位 3〜5 trial のみを手動検証へ昇格、(c) 連続 2 バッチで採否改善が無い軸は凍結、(d) 証跡の必須同期対象は「昇格 trial のみ」とする。

### 6.1 Doctrine Integration 合議 #7 — A2 棄却項目の再挑戦条件（2026-05-25 確定）

Plan §10 #7 / 合議議事録 [`doctrine_integration_s10_council_minutes_20260525.md`](../analysis/evidence/doctrine_integration_s10_council_minutes_20260525.md) に基づき、以下を **P5-1 異種モデル ensemble 研究完了まで凍結**とする。

| 棄却項目                              | 根拠                                                | 再挑戦条件                                         |
| ------------------------------------- | --------------------------------------------------- | -------------------------------------------------- |
| `roi_proxy_weight_mode=linear`        | A2 H27 スモークで H20 より悪化                      | P5-1 完了 + Walk-Forward ablation で §3.1 悪化なし |
| `roi_proxy_weight_mode=sqrt`          | A2 H28 スモークで H20 より悪化                      | 同上                                               |
| 人気帯 weighted loss の Layer1 再導入 | A2 棄却歴・H1〜H72 研究レーン打ち切り（2026-04-29） | 同上                                               |

**規律**: 上記は Doctrine Integration 期間中の Layer1 / Stage1 変更 PR でブロッカーとする。解除は合議 + `execution-backlog.md` 更新を要する。

### 6.2 暗黙知 10 特徴量の ablation 要件（P8・Plan §5.8）

1. **1 列ずつ**追加（同時複数追加禁止）
2. 各列: Walk-Forward → SHAP 方向 → Brier 比較 → evidence 1 枚
3. iii・iv（調教タイム系）は合議 #6 まで **着手禁止**
4. ix `odds_flow_signed` は Decision v0.2 のみ（Layer1 禁止列 JSON に `exact` 追加）
5. 四半期 SHAP 方向逆転検出時は Plan §9 ロールバック手順

### 6.3 敗因タクソノミー 6 値（P10）

`LOSS_REASON_CODES` 6 値の one-hot / 3 走集計は §3.1 採用ゲートを満たす ablation 証跡必須。SHAP 方向は Vol.II §05 と整合すること。

---

## 7. メタ層（`feature_control`）

1. Stage1 シナリオごとに**入出力列が変わる**ため、`drop_columns` / `drop_prefixes` は**シナリオ別**に管理するか、存在しない列を誤って指定しない運用（生成スクリプト化）を推奨する。
2. メタの採否判断は、Stage1 で改善しても**メタで悪化**し得るため、§3.1 の指標を**メタ出力・週次サマリ**でも確認する。
3. 採用 TOML（例: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`）の `[period]` は本番整合の正本として扱い、研究比較では `test_end` を揃える。
4. **市場由来列をメタ入力に足す**変更は、[`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) のチェックリストと `layer1-decision-layer-spec.md` §3 をレビューに添付する。既存の **Split Odds**（`odds_t30` 系の特徴 vs `--confirmed-odds-source` 時の決済）と **別目的の列**であることを PR 本文で明示する。

---

## 8. 成果物と証跡

1. **Stage1**: シナリオ別の `predictions.csv` パス、採用静的列リスト + TE 列名、重要度監査ログ、ablation 結果表。
2. **メタ**: シナリオ別メタ CSV パス、`run_meta.json` または同等の要約、週次 `mvp_weekly` 相当の比較が可能ならその参照。
3. **解釈**: 高相関列の単列 ablation が相互作用を過小評価しうる旨（P4-4 の T4-5 と同趣旨）を、該当する場合は証跡に 1 行以上記載する。
4. **要約**: 節目確定後は `docs/history/results-history.md` に短い要約を、`docs/analysis/evidence/` に詳細を置く（`methodology-and-metrics.md` §6）。
5. **Layer1 純粋・前走 ON（P0 外の研究）**: §8.1 相当の Stage1 差分・メタ行恒等・シード感度・**前走スカラー3列の単列除外（H9〜H11）**・**負荷ブロック除外（H12）**・**Tier2 除外（H13）**・**クロス ON（H14）**・**種牡 PiT ON（H15・`include_sire_stats=true`）**・**合成 ON（H16・`include_synthetic=true`・禁止列下で市場系2列は学習外）**・**マイニング ON（H17・`include_mining_predictions`+`include_mining`）**・**expanded ON（H18・`include_expanded`）**・**interval のみ + `prev_k` パイロット（H19・`include_prev_scalar_block=false` かつ `include_prev_k_pilot=true`）**・**LambdaRank 補助ブレンド（H20・`ranking_aux_mode=blend` と正の `ranking_aux_weight`・`ensemble=false`）**・**同ブレンドの weight 感度（H21〜H26）**・**三脚系（H35〜H62）**・**戦略単点の手動再現（H63〜H72・`strategy.ev_thresholds` 単一点）**などは、仮説の一次整理は [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md)（**H1〜H62**）を参照し、**数値表と採否**は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md)（**§8.1 表**）**§8.5** と [`layer1-decision-layer-spec.md`](layer1-decision-layer-spec.md) §4.4 を正本とする。**H56〜H72 まで §6-5 に沿いゲート付き探索→手動再現を実施**。**2026-04-29 に A2 研究レーンを打ち切り**、`H73+` の追記・新規 ablation は**当面行わない**（再開は合議・[`execution-backlog.md`](../guide/execution-backlog.md)）。キュー上の横断同期は [`execution-backlog.md`](../guide/execution-backlog.md) **「P0 以外の前進キュー」**を正本とする。

---

## 9. P4-4（テキスト列単位採否）との並行

### 9.1 役割分担

- **非テキスト中心の格子**（§5）: `expanded`、オッズ、負荷・cross 等は、構造化コメントを**本番どおりグループ固定**（または `structured_comment_keep_features` で本番と同一）にして進めてよい。
- **テキスト列**: P4-4 の **T4-1 列棚卸** → **T4-2 allowlist 正本化** → **T4-3 単列 ablation コマンド**が利用可能になったら、同一 WF・同一 §3.1 指標で**段階 1（単列）→ 段階 2（少数組み合わせ）**に載せる（`methodology-and-metrics.md` §5.3）。

### 9.2 手戻り防止

テキスト列をグループ単位で大きく削ったあとに P4-4 で列単位に下ろすと、同じ列を再検証することになる。**インフラ（T4-1〜T4-3）を先行または並行**し、テキストは列プロトコルに載せるタイミングを計画する。

---

## 10. 週次運用との関係

**開発姿勢（2026-06-08）**: **本番運用なし** — 週次 P0-A は **開発の必須ゲートにしない**（[`development-posture.md`](../guide/development-posture.md)）。

- 特徴量を本番へ載せる前の検証は **Stage1/メタのバックテスト・感度・格子**を主とする（本書 §3〜§7）。**本番運用再開後**に本番レーンを更新するときは `execution-backlog.md` P0-A（primary/shadow、`recommended_action` 確認）をゲートとする。カレンダー週ごとの定例「週次監査」だけを追加の必須とはしない（同書「運用ポリシー」）。
- 任意で、設定変更直後や合議時に多週 shadow を回す（`operations-guide.md` §3.6）。
- `rollback_*` が `stop` に近い局面では、本トラックの大規模な列変更を**一時停止**する（`execution-backlog.md` P4 着手前条件）。

---

## 11. リーク境界と前走データ

本節は旧 `feature-pipeline-leak-and-prev-race.md` を統合したものである。**学習用 DataFrame に載る列**のうち、**リーク境界**・**前走の定義**・**今後の拡張の進め方**をコードと矛盾なく固定する。実装を変えたら、本節を**同じ PR で更新**すること。

- **モデルが読む列の正本**: `src/vanguard/analysis/features.py` の `get_feature_columns()`
- **結合・SQL の正本**: `src/vanguard/analysis/data_loader.py`、ローダ出力列リストは `loader_merged_column_sets.py`
- **DB ビュー・テーブル定義**: `docs_jvstable/database/views.md`、`docs_jvstable/database/tables-*.md`

### 11.1 列の三区分

混同を防ぐため、出走馬×レース行について次の三つに分けて考える。

| 区分                                      | 例                                                            | モデル特徴に入れるか             |
| ----------------------------------------- | ------------------------------------------------------------- | -------------------------------- |
| **A. ロードのみ**（結合・デバッグ・中間） | 結合キー、ローダ内部で使ったが `get_feature_columns` に無い列 | 原則いいえ                       |
| **B. ターゲット・事後評価用**             | `post_final_position` → `target_win` / `target_show`          | いいえ（ラベル・バックテスト用） |
| **C. 学習特徴**                           | `get_feature_columns()` が返す列 + Target Encoding 列         | はい                             |

`_SQL_RACE_ENTRIES` では当該レースの `post_*` を**ロードしている**が、**C（学習特徴）には載せない**（現行方針）。新規列を追加するときは **A/B/C のどれか**を必ず決めてから載せる。

### 11.2 当該レースの `post_*` と DM 関連

- **着順・走破タイム・指数・コーナー通過順など**の当該レース `post_*` は **B** とみなし、**C には載せない**（現行方針）。
- **`post_dm_*` 一式**（`post_dm_time`, `post_dm_rank`, `post_dm_error_plus`, `post_dm_error_minus`, `post_dm_type` 等）: `race_entries` 上はいずれも**成績データとともに確定・同期される事後列**である。**いずれも C には含めない**。学習用 `_SQL_RACE_ENTRIES` およびリアルタイム用 `fetch_race_feature_data` の SQL では **`post_dm_*` は SELECT しない**（必要なら `dm_mining_predictions` 由来の事前列を用いる）。
- **レース前の DM 情報を特徴に使う場合**: `dm_mining_predictions` の **`dm_time` / `dm_error_*` を秒変換した列**（`include_mining` 時の `_MINING_COLS` の `dm_time_sec` 等）を用い、`prediction_phase` の運用を仕様で固定する。

### 11.3 前走データの定義と実装メモ

**前走**とは、人間が思う「カレンダー上の直前の登録」とは限らず、次で定義される。

1. 行の元はビュー `v_horse_previous_races`（定義は `docs_jvstable/database/views.md`）。
2. **出走取消・発走除外・競走除外**（`exception_cd` がビューで除外されるもの）はビューに**出てこない**。したがって `prev_rank = 1` は「ビューに載る走のうち、対象レース日より前で最新」の意味である。
3. ローダの `_SQL_PREVIOUS_RACES` は `vhp.race_date < target.race_date` で時系列境界を切り、`ROW_NUMBER() ... ORDER BY vhp.race_date DESC, vhp.race_id DESC` で順位付けする。

**対象レース（target）側のフィルタ**: `target` は `race_entries` から `data_division = '7'` 等で抜いており、**ビュー側（確定+速報）と区分が完全一致しない**場合がある。

**実装状況（`data_loader._SQL_PREVIOUS_RACES`）**:

1. **`ROW_NUMBER` のタイブレーク**: `ORDER BY vhp.race_date DESC, vhp.race_id DESC` を適用済みである。
2. **ビューとの同期**: 主要スカラーに加え **`prev_odds_anomaly`**、談話列、LLM 構造化 JSONB を SELECT している。
3. **`interval_days`**: 学習特徴に含まれる `interval_days` は **対象レース行の `race_entries.interval_days`** である。マージ前走の `vhp.interval_days` は **`prev_interval_days`** としてロードされ、**学習ホワイトリストには含めない**。
4. **`get_feature_columns()`**: 談話・JSONB などの `prev_*` 多列は**デフォルトの学習ホワイトリストには含めない**。

**前走に `post_*` を含めてよいか**: **よい。** それらは「過去のレースの確定情報」であり、対象レースより前の日付に紐づく限り、**リークではない**。

### 11.4 複数走の「生」列を特徴に入れる場合

- **一括で全列×5 走は避け**、少数列から段階導入する（着順・距離・馬場・斤量・間隔など）。
- 列名は **`prev{k}_*`** のように、**対象レースより前**であることが分かる規約にする。
- **有効走数**（0〜5）のような列を検討する（欠損パターンの情報）。
- 導入後は本書 §3〜§6 に従い ablation・相関監査を行う。
- **パイロット実装**: `load_prev_k_position_pilot` が `prev1_position`〜`prev5_position` と `prev_runs_available_5` を結合する。**本番既定では `get_feature_columns` に含めない**（`include_prev_k_pilot=False`）。

### 11.5 `race_entry_stats`（CK）と `data_division` のリーク境界

JV-Data の **CK（出走別着度数）** は **レース後に配信** されるが、格納値は **出走時点のスナップショット**（番組表時点の本年・累計着回数）である。`docs_jvstable/database/tables-auxiliary.md` §4 を正本とする。

| 層                             | 役割                                        | Vanguard / jvstable                                                                                             |
| ------------------------------ | ------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `race_entries.data_division`   | 同じ馬行の **確定度**（`7` = 確定寄り成績） | SE は monotonic merge（`7` 確定後に `2` 再送でも `7` 維持）。`post_*` は区分ランクが上がったときのみ更新        |
| `race_entry_stats`             | 騎手・調教師等の **事前統計**               | CK は UPSERT 再投入あり。意味論は「出走時点固定」。機械的な確定後非更新ルールは SE ほど docs に明示されていない |
| `data_loader._SQL_ENTRY_STATS` | 学習結合                                    | **`re.data_division = '7'`** の行のみと結合（速報区分との結合を避ける）                                         |

**消費側の前提**: `jockey_year_win_rate` 等は CK スナップショット由来であり、**当該レースの着順を含まない**ことは JV CK のフィールド意味と jvstable 設計意図に依存する。再 ETL で数値が変わる場合は `updated_at` 等の監査が必要（jvstable `loaders/stats.py` で要確認）。

### 11.6 `race_entry_stats` の段階導入手順

1. **候補の選定と棚卸し**: 本書 §2.1（フェーズ 0）。`p45_race_entry_stats_inventory_vs_loader_res.csv` で候補を絞る。
2. **重複整理**: 既存 `_SQL_ENTRY_STATS` / `_SQL_EXPANDED_STATS` の派生列と統合方針を決める。
3. **SQL でローダに載せる**: `data_loader.py` の該当 CTE に列を追加する。
4. **ローダ出力正本の同期**: `loader_merged_column_sets.py` を更新する。
5. **DataFrame のみの段階（任意）**: 学習用 DataFrame に列が乗るが `get_feature_columns()` にまだ入れないパターン。
6. **モデル投入**: `features.py` の該当タプルへ**少数列ずつ**追加し、本書 §3〜§6 で採否を決める。

### 11.7 棚卸しツールとの関係

`uv run task analysis:report-feature-inventory-loader-gap` の出力:

- **`p45_feature_inventory_vs_loader_all_tables.csv`**: inventory 全テーブルに対するローダ参照有無
- **`p45_race_entry_stats_inventory_vs_loader_res.csv`**: `race_entry_stats` 限定の従来形式
- **`p45_loader_columns_not_in_model_allowlist.csv`**: ローダにあってモデル正本に無い列（採否は本書 §2.2 を正本）

### 11.8 実装チェックリスト

| 優先 | 内容                                           | 状態       |
| ---- | ---------------------------------------------- | ---------- |
| 高   | 前走 SQL の `ROW_NUMBER` タイブレーク          | 対応済み   |
| 高   | `post_dm_*` を C に載せない方針を明文化        | 対応済み   |
| 中   | `features.py` 先頭から本書へのリンク           | 対応済み   |
| 中   | 前走 SELECT とビュー（スカラー + JSONB・談話） | 対応済み   |
| 低   | `interval_days` と前走定義の整合検証           | 文書化済み |
| 低   | 5 走生列パイロット、`race_entry_stats` 大量列  | 段階導入中 |

### 11.9 Pre-Off チャネル時間軸規律（P11・Plan §5.11）

Decision 層のみが読む Pre-Off 列（`body_weight_today_z`・`odds_flow_signed` 等）は **Layer1 学習行列に載せない**。`DecisionInputContract.assert_legal_input` で post-race 列混入を拒否する。

- 直前情報の Decision スコア寄与上限: **0.20**
- Layer1 と逆方向の単一ソース flow は boost/penalty しない（警戒読み）
- 複数ソース一致時のみ強い boost/penalty を許す

正本: [`layer1-decision-layer-spec.md`](layer1-decision-layer-spec.md) §3.1。

---

## 12. 参照ファイル一覧

| ファイル                                                                        | 用途                                                                                                                                                                                                                        |
| ------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/vanguard/analysis/loader_merged_column_sets.py`                            | ローダ SQL 最終 SELECT 列名の手動正本                                                                                                                                                                                       |
| `scripts/report_feature_inventory_loader_gap.py`                                | inventory とローダ・`get_feature_columns` のギャップ CSV                                                                                                                                                                    |
| `scripts/generate_p44_structured_comment_ablation_configs.py`                   | P4-4 単列落とし TOML 生成 (`analysis:generate-p44-structured-comment-ablation-configs`)                                                                                                                                     |
| `src/vanguard/analysis/structured_comment_ablation_toml.py`                     | `sc_only` 実効列正本・TOML 置換ヘルパ                                                                                                                                                                                       |
| `src/vanguard/analysis/features.py`                                             | `get_feature_columns` / `build_features` / TE キー定義                                                                                                                                                                      |
| `src/vanguard/analysis/model.py`                                                | `run_walk_forward`、オッズ列と ROI 重みの検証                                                                                                                                                                               |
| `src/vanguard/analysis/profitability_runner.py`                                 | Stage1 TOML ロード、構造化コメント ablation                                                                                                                                                                                 |
| `src/vanguard/analysis/sklearn_reference_selection.py`                          | 参照選択子（補助）                                                                                                                                                                                                          |
| `scripts/screening_sklearn_reference_selectors.py`                              | 実行例                                                                                                                                                                                                                      |
| `docs/spec/methodology-and-metrics.md`                                          | 指標・テキスト規約・sklearn 補助。**本番反映の完了定義**は本書 **§3.4** と §7 が相互参照                                                                                                                                    |
| `docs/spec/future-work-track.md`                                                | P4-4 / P4-5 タスク正本                                                                                                                                                                                                      |
| `docs/guide/execution-backlog.md`                                               | 週次キュー・P4 概要                                                                                                                                                                                                         |
| `docs/analysis/evidence/p45_stage1_grid_and_prev_k_runbook.md`                  | §5 格子の TOML 対応表・前走パイロット ablation・実行例                                                                                                                                                                      |
| `docs/analysis/evidence/p45_stage1_grid_results_template.md`                    | Stage1 実行後の指標・`predictions` パス記入用テンプレ                                                                                                                                                                       |
| `docs/analysis/evidence/p45_stage1_grid_results_20260408.md`                    | Stage1 格子・prev_k・メタパスを記録した証跡例（2026-04-08）                                                                                                                                                                 |
| `docs/analysis/evidence/p45_step4_adoption_checklist.md`                        | Step 4 採否・spec 同期チェックリスト                                                                                                                                                                                        |
| `docs/analysis/evidence/meta_market_column_boundary_20260423.md`                | メタ入力に市場由来列を足す前の境界チェックリスト（`build_meta_dataset` Split Odds・`layer1-decision-layer-spec.md` §3）                                                                                                     |
| `docs/analysis/evidence/p45_a0_section34_progress_20260410.md`                  | §3.4 本番反映チェックリストの**進行記録**（A0 前提・A〜G を順に埋める例）                                                                                                                                                   |
| `scripts/run_p45_steps_1_and_2.sh`                                              | Step 1〜2 一括（`analysis:p45-stage1-grid-and-prevk`）                                                                                                                                                                      |
| `scripts/p45_run_step3_meta_chain.py`                                           | Step 3 メタ鎖（`analysis:p45-meta-from-latest-grid`）                                                                                                                                                                       |
| `scripts/p45_collect_t5_decision_metrics.py`                                    | T5-5 中間集計（`analysis:p45-t5-collect-metrics`）・Stage1 確定オッズ合成とメタ `run_meta` 抽出                                                                                                                             |
| `scripts/p45_build_stage1_adapter_predictions.py`                               | Stage1 `predictions.csv` → `correction_factor_estimator` 用 adapter CSV（バッチから呼び出し）                                                                                                                               |
| `scripts/p45_run_stage1_correction_factor_batch.py`                             | 上記＋補正係数一括・`t5_stage1_correction_factor_summary.csv`（`analysis:p45-t5-stage1-correction-batch`）                                                                                                                  |
| `scripts/p45_run_baseline_sensitivity.py`                                       | seed/期間感度用 profitability 連続実行（`analysis:p45-baseline-sensitivity`）。`--fixed-scenario-from-latest-canonical-run` で ev/slippage 1 点固定。`--seed-test-end-shift-days` で seed 別窓（`*_p45sens_fs_tem28_*` 等） |
| `scripts/p45_aggregate_sensitivity_metrics.py`                                  | 感度 run の確定合成倍率集約（`analysis:p45-aggregate-sensitivity` / `analysis:p45-aggregate-sensitivity-fs` / `analysis:p45-aggregate-sensitivity-fs-tem28`）                                                               |
| `docs/analysis/evidence/p45_t5_fs_preregister_tem28_20260409.md`                | §5.2 に基づく別窓（test_end −28 日）FS 試行の事前登録例                                                                                                                                                                     |
| `docs/analysis/evidence/p45_stage1_a_explore_preregister_template.md`           | A ベース設定探索の事前登録雛形                                                                                                                                                                                              |
| `docs/analysis/evidence/p45_stage1_a_explore_preregister_20260409.md`           | A ベース EV グリッド探索（+0.02 / +0.04）の事前登録例。`p45_collect_t5_decision_metrics.py --extra-stage1-run-names`                                                                                                        |
| `docs/analysis/evidence/p45_t5_confirmed_odds_window_alignment.md`              | 感度集約の `--confirmed-odds-csv` と test_end・strict export の揃え方                                                                                                                                                       |
| `docs/analysis/evidence/p45_t5_task_queue_20260409.md`                          | T5-5 残り（下位分位・週次 ROI 方針）と T5-8 メタの次アクション棚卸し                                                                                                                                                        |
| `scripts/p45_meta_main_lane_gate.py`                                            | メタ件数ゲート・feature_control 記録（`analysis:p45-meta-main-lane-gate`）                                                                                                                                                  |
| `scripts/p45_record_weekly_ops_audit.py`                                        | 週次運用監査 JSON スナップショット（`analysis:p45-weekly-ops-audit-snapshot`）                                                                                                                                              |
| `docs/analysis/evidence/p45_t5_acceptance_criteria.md`                          | P4-5 格子の受理基準（§3.1 合格ラインの具体例）                                                                                                                                                                              |
| `docs/analysis/evidence/p45_t5_sensitivity_ops_meta_completion_20260408.md`     | seed/メタゲート/週次の完了記録                                                                                                                                                                                              |
| `docs/guide/operations-guide.md` §5.1.4                                         | B-1（`stage1_export`・ranking 補助オフ）から B-2（本番同等・`ranking_aux_mode=blend`＋ranker/aux）への**移行チェックリスト**（コマンド順・最短と整合の分岐）                                                                |
| `docs/guide/operations-guide.md` §5.0                                           | P4-3 **R0〜R5** 全スタック再学習チェックリスト（**T3-1**）。**`analysis:retrain-stack` 見送り**（**T3-2**・§5.0.3）                                                                                                         |
| `docs/spec/methodology-and-metrics.md` §5.3.2〜§5.3.4                           | P4-4 **T4-4〜T6**（探索順序・証跡必須行・受入ゲート）                                                                                                                                                                       |
| `docs/analysis/evidence/p44_t4_ablation_screening_template_20260410.md`         | 構造化コメント単列 ablation の**証跡テンプレ**（T4-5 必須 1 行・結果表）                                                                                                                                                    |
| `docs/analysis/evidence/p42_t2_frame_quinella_db_survey_20260410.md`            | P4-2 **T2-1** 枠連・`payouts` / ローダ調査（DB 実測は SQL 追記欄）                                                                                                                                                          |
| `docs/analysis/evidence/p42_t2_7_frame_quinella_monitoring_closure_20260411.md` | P4-2 **T2-7** 枠連本番後の監査を週次・多週正本で完結する旨（個票不要）                                                                                                                                                      |
| `docs/analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md`    | P4-2 **T2-6b** 採用ゲート `max_drawdown` 帯の当面維持と変更時合議・spec 同期手順（P4-2 トラック完了の根拠）                                                                                                                 |
| `docs/spec/api-and-data-contract.md` §5.3 / §5.3.2                              | 8 券種・枠連の契約・`best_portfolio_config.toml`・P4-2 実装進捗の英覧（本書 §3.4 E と横断）                                                                                                                                 |
| `docs/analysis/evidence/p41_t1_xgboost_adoption_memo_20260410.md`               | P4-1 **T1-1** XGBoost 方針・ライセンス・見積り（実装は T1-2〜）                                                                                                                                                             |
| `docs/analysis/evidence/p41_p4_1_track_closure_20260411.md`                     | P4-1 **トラック完了**定義・オフライン比率探索のコマンド索引（週次セレクタはスコープ外）                                                                                                                                     |
| `docs/analysis/evidence/p44_p45_p4_track_closure_20260411.md`                   | P4-4 / P4-5 **トラック完了**の根拠（T4 単列実走は継続実験・**T5-8** は任意）                                                                                                                                                |
| `docs/analysis/evidence/m6_followup_closure_20260410.md`                        | **M6 フォロー**（T5-8 手続固定・週次比率セレクタ索引・T3-5 チェック一覧・P4-4 単列 TOML の CI 範囲）                                                                                                                        |
| `docs/analysis/evidence/p44_sc_ablation_profitability_full_run_20260410.md`     | P4-4 単列 ablation **11 本**の `profitability_runner` 実走サマリ（`artifacts/models` 上書き注意）                                                                                                                           |
| `docs/analysis/evidence/p44_sc_ablation_meta_proximate_20260411.md`             | P4-4 単列 ablation の **メタ鎖**（`analysis:p44-ablation-meta-chain`・`fair_compare` 時の比較注意）                                                                                                                         |
| `docs/analysis/evidence/p44_stage2_baseline_portfolio_20260411.md`              | P4-4 **段階 2（組み合わせ 3 本）**・**本番 baseline との Stage1 比較（§4）**・**`--include-baseline` fair メタ**・**8 券種ポートフォリオ プロキシ**の実走集約                                                               |
| `docs/analysis/evidence/p44_c02_adoption_section34_20260411.md`                 | P4-4 **c02 採用**の **`feature-selection-protocol.md` §3.4** 進行（A〜D・メタ鎖）。マニフェスト `configs/backtest/p44_c02_adoption_meta_manifest.csv`                                                                       |

---

## 13. 改訂履歴

| 日付       | 内容                                                                                                                                                                                                                                                                                                                         |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-07 | 初版（P4-5 正本として作成）                                                                                                                                                                                                                                                                                                  |
| 2026-04-07 | T5-1 / T5-2 / P4-4 T4-1 の着手ブロックを `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md` に記録                                                                                                                                                                                                               |
| 2026-04-07 | T5-3 格子用 TOML（セル B〜D）を `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_*.toml` に追加。証跡 §4 に実行コマンドを記載                                                                                                                                                                                           |
| 2026-04-07 | §2.1 DB 棚卸しフェーズ 0、`loader_merged_column_sets.py`、`report_feature_inventory_loader_gap.py`、`analysis:report-feature-inventory-loader-gap` を追加                                                                                                                                                                    |
| 2026-04-07 | P4-4: `structured_comment_ablation_toml.py`、`generate_p44_structured_comment_ablation_configs.py`、§11 参照を追加                                                                                                                                                                                                           |
| 2026-04-07 | §2.1 にフェーズ 0 完了条件を追記。証跡 `p45-inventory-loader-gap-rerun-20260407.md` を完了記録として更新                                                                                                                                                                                                                     |
| 2026-04-07 | §5 に格子 TOML 正本参照と前走パイロット ablation を追記。`p45_stage1_grid_and_prev_k_runbook.md`・`unified_opt_best_t67_fsd21_p45_cell_a_prev_k_pilot.toml` を追加                                                                                                                                                           |
| 2026-04-07 | セル B〜D の `*_prev_k_pilot.toml`・`p45_stage1_grid_results_template.md`・`test_p45_profitability_toml_load.py` を追加。runbook §2 を全セル対応に更新                                                                                                                                                                       |
| 2026-04-07 | Step 1〜4 用スクリプト・`analysis:p45-*`・`p45_step4_adoption_checklist.md`・runbook §5 を追加                                                                                                                                                                                                                               |
| 2026-04-08 | §5・§11 に `p45_stage1_grid_results_20260408.md`（記入済み証跡）を参照追加                                                                                                                                                                                                                                                   |
| 2026-04-08 | T5-5 中間集計: `p45_collect_t5_decision_metrics.py`・`analysis:p45-t5-collect-metrics`・証跡 `p45_t5_metrics_20260408.md` を §11 に追加                                                                                                                                                                                      |
| 2026-04-08 | T5-5 拡張: Stage1 `daily_summary` 由来の日次・ISO 週次 `n_bets` 分位、メタ `scenario_summary` の `meta_scenario_max_n_bets` を同スクリプトに追加                                                                                                                                                                             |
| 2026-04-08 | Stage1 `correction_factor_estimator` バッチ（`p45_run_stage1_correction_factor_batch.py`・`analysis:p45-t5-stage1-correction-batch`）、証跡 `p45_t5_acceptance_criteria.md`、§3.1・§11 参照を追加                                                                                                                            |
| 2026-04-08 | seed/期間感度・メタゲート・週次スナップショット用スクリプトと `analysis:p45-baseline-sensitivity` 等、完了記録 `p45_t5_sensitivity_ops_meta_completion_20260408.md` を §11 に追加                                                                                                                                            |
| 2026-04-08 | シナリオ固定 seed 感度 (`--single-ev-threshold` / `--fixed-scenario-from-latest-canonical-run`)、`p45-aggregate-sensitivity-fs`、`p45_t5_acceptance_criteria.md` §6 を追記                                                                                                                                                   |
| 2026-04-08 | 受理基準 `p45_t5_acceptance_criteria.md` §5.1 にシナリオ固定向け運用判断用ゲート（std < 0.06 または range < 0.20）と §5.2 事前登録プロトコルを追記                                                                                                                                                                           |
| 2026-04-09 | `p45_run_baseline_sensitivity.py` に `--seed-test-end-shift-days`、事前登録 `p45_t5_fs_preregister_tem28_20260409.md`、`analysis:p45-aggregate-sensitivity-fs-tem28` を §11 に追加                                                                                                                                           |
| 2026-04-08 | `p45_t5_confirmed_odds_window_alignment.md`・`analysis:p45-export-confirmed-odds-fs-tem28-ref-seed42`・`analysis:p45-aggregate-sensitivity-fs-tem28-window-aligned` を §11 に追加                                                                                                                                            |
| 2026-04-09 | `p45_t5_task_queue_20260409.md`（T5-5/T5-8 棚卸し）を §11 に追加                                                                                                                                                                                                                                                             |
| 2026-04-09 | T5-5b 採用の主根拠・T5-8 **M3**（Step 4 でメタ主レーン必須としない）を `p45_t5_task_queue_20260409.md`・受理基準 §5.3 に反映                                                                                                                                                                                                 |
| 2026-04-09 | Step 4 採用の**仮推奨（セル A）**・T5-6/7 次タスクを `p45_step4_adoption_checklist.md` §5 に記載。`execution-backlog.md` T5-5・`results-history.md` §6.5 を更新                                                                                                                                                              |
| 2026-04-09 | A ベース EV 探索 TOML 2 本・事前登録 `p45_stage1_a_explore_preregister_20260409.md`。`p45_collect_t5_decision_metrics.py` に `--extra-stage1-run-names` を追加                                                                                                                                                               |
| 2026-04-09 | **T5-6 完了**: `methodology-and-metrics.md` §4.3 に A0 正本を追記。`execution-backlog.md` T5-6 を [x]。T5-7 はメタ TOML 差し替え時の週次再確認に限定                                                                                                                                                                         |
| 2026-04-07 | §10: ゲート必須は**新週到達後の P0-A**。カレンダー週定例の週次監査を追加必須としない方針を `execution-backlog.md`「運用ポリシー」・`operations-guide.md` §1・`strategy-and-roadmap.md` P0/P1 と整合                                                                                                                          |
| 2026-04-07 | **§3.4 本番反映チェックリスト（固定）**を追加。`methodology-and-metrics.md` §7・§8.5 から相互参照                                                                                                                                                                                                                            |
| 2026-04-10 | A0 向け §3.4 進行記録 `p45_a0_section34_progress_20260410.md` を追加（A・B 完了、C〜G は実行テンプレート）                                                                                                                                                                                                                   |
| 2026-04-10 | 同証跡を更新: **C・D** 実施（既存 Stage1 完走を正本、`build_meta_dataset`・`meta_model_runner` の成果物パスを記録）                                                                                                                                                                                                          |
| 2026-04-10 | 同証跡・`results-history.md` §6.5: **E**（Stage1 export・`artifacts/models`・api 再起動）を記録                                                                                                                                                                                                                              |
| 2026-04-10 | B-1→B-2 移行の具体手順を `operations-guide.md` §5.1.4 に追加。`strategy-and-roadmap.md` トラック B を更新。§11 に参照行を追加                                                                                                                                                                                                |
| 2026-04-10 | A0 証跡 `p45_a0_section34_progress_20260410.md` に **§E-2（B-2）**・§F（P0-A 除外・任意 shadow）・§G 完了・§H（T5-7 不要）を追記。`results-history.md` §6.5 に B-2 行を追加                                                                                                                                                  |
| 2026-04-10 | 同証跡 **§F**: P0-A **2026w14** を記録。**§H**: `p45_t5_task_queue_20260409.md` §2.3 と T5-7 を対応付け（未差し替え時 / 差し替え時）。`execution-backlog.md` T5-7 行を証跡へリンク                                                                                                                                           |
| 2026-04-10 | P4-3〜P4-1 前進: `operations-guide.md` §5.0、`methodology-and-metrics.md` §5.3.2〜4、証跡 `p44_*` / `p42_*` / `p41_*`。§11 参照行追加。`execution-backlog.md` P4 メモ・`future-work-track.md` 更新                                                                                                                           |
| 2026-04-10 | `p42_*` に **DB 実測**（枠連 = `quinella_bracket`）。`execution-backlog.md` P0-B.1 を **2026w15** に更新。`p44_*` テンプレに `n_configs=11` 再生成メモ                                                                                                                                                                       |
| 2026-04-11 | 枠連本番反映: §3.4 E に `w_frame_quinella`・`_portfolio_params_cache`・API 再起動を追記。§11 に `api-and-data-contract.md` §5.3 / §5.3.2 を追加。`future-work-track.md` T2-6 / T2-7 を現状に合わせて整理                                                                                                                     |
| 2026-04-11 | **T2-7 完了**: `p42_t2_7_frame_quinella_monitoring_closure_20260411.md` を §11 に追加                                                                                                                                                                                                                                        |
| 2026-04-11 | **T2-6b 完了・P4-2 トラック完了**: `p42_t2_6b_adoption_gate_numeric_closure_20260411.md` を §11 に追加。**P4-3 トラック完了**（`future-work-track.md` §5.4）を `execution-backlog.md`・`results-history.md` §6.6 と整合                                                                                                      |
| 2026-04-11 | **P4-1 トラック完了**: `p41_p4_1_track_closure_20260411.md`・`future-work-track.md` §3.3・`analysis:screening-ensemble` を §11 / バックログと整合                                                                                                                                                                            |
| 2026-04-11 | **P4-4 / P4-5 トラック完了**: `p44_p45_p4_track_closure_20260411.md`・`future-work-track.md` §6.3・§7.3。`execution-backlog.md`・`results-history.md` §6.6・`strategy-and-roadmap.md` M6-4/5 を更新。§11 に証跡行を追加                                                                                                      |
| 2026-04-10 | **T5-7 完了**: 本番 `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` の `input_path` を P45 A0 メタ CSV に差し替え、`meta_model_runner` 再実行。`p45_a0_section34_progress_20260410.md` §H.1・`future-work-track.md` §7.2 を更新                                                                                 |
| 2026-04-10 | **M6 フォロー**: `m6_followup_closure_20260410.md`（T5-8 手続・週次比率セレクタ索引・T3-5 チェック一覧・P4-4 単列 TOML の CI）。`future-work-track.md` §5.3・§6.3・§7.2/§7.3・`execution-backlog.md`・`strategy-and-roadmap.md`・`results-history.md` §6.6 を整合。`test_p45_profitability_toml_load.py` に P4-4 11 本を追加 |
| 2026-04-10 | P4-4 単列 ablation **11 本**の `profitability_runner` 実走: `p44_sc_ablation_profitability_full_run_20260410.md`。§11 参照行追加。`m6_followup_closure_20260410.md` §4・`execution-backlog.md` M6 節を更新                                                                                                                   |
| 2026-04-11 | P4-4 **メタ鎖**（本番近似）: `scripts/p44_run_ablation_meta_chain.py`・`analysis:p44-ablation-meta-chain`・`p44_sc_ablation_meta_proximate_20260411.md`。`methodology-and-metrics.md` §5.3.2・`execution-backlog.md` を更新                                                                                                  |
| 2026-04-11 | P4-4 **段階 2・baseline fair・ポートフォリオ プロキシ**: `p44_stage2_baseline_portfolio_20260411.md`・`analysis:generate-p44-stage2-combination-configs`・`analysis:p44-portfolio-from-predictions`。§11 参照行・`methodology-and-metrics.md` §5.3.2 を更新                                                                  |
| 2026-04-11 | P4-4 **c02 採用進行**（§3.4 A〜D）: `p44_c02_adoption_section34_20260411.md`・`p44_c02_adoption_meta_manifest.csv`・`results-history.md` §6.7。§11 参照行追加                                                                                                                                                                |
| 2026-04-11 | P4-4 **c02 採用完了**（§3.4 E〜G）: `artifacts/models`・主レーン `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` の `input_path`（c02 メタ CSV）・strict 確定オッズ・`methodology-and-metrics.md` §4.3・`operations-guide.md` §5.4.2。証跡 §E〜G                                                                |
| 2026-04-11 | P4-4 **shadow（stepe）再整合**: 証跡 `p44_c02_adoption_section34_20260411.md` §H・`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml` 先頭コメント・`execution-backlog.md`・`results-history.md` §6.7・`operations-guide.md` §5.4.2                                                                      |
| 2026-04-23 | **Meta 市場列境界**: `meta_market_column_boundary_20260423.md` を §1・§3.4 D・§7・§11 に接続                                                                                                                                                                                                                                 |
| 2026-04-24 | §8 に **Layer1 純粋・前走 ON（P0 外）** の証跡正本（`a2_prev_research_*`・§8.5）を追記                                                                                                                                                                                                                                       |
| 2026-04-24 | §4.2: `[model].include_interval_days`（H8・前走3列のみ）を対応表に追記                                                                                                                                                                                                                                                       |
| 2026-04-24 | §4.2: `[model].include_prev_position` / `include_prev_last_3f` / `include_prev_speed_nishida`（§8.1 H9〜H11・1 列 ablation）を対応表に追記                                                                                                                                                                                   |
| 2026-04-24 | §8 項 5: H1〜H11・単列3本完了・`execution-backlog`「P0 以外の前進キュー」への索引を追記                                                                                                                                                                                                                                      |
| 2026-04-23 | §8 項 5: **H12**（`include_burden=false`・§8.1 行 7）・**H1〜H12** 表記                                                                                                                                                                                                                                                      |
| 2026-04-23 | §8 項 5: **H13**（`tier2=false`・§8.1 行 8）・**H1〜H13** 表記                                                                                                                                                                                                                                                               |
| 2026-04-23 | §8 項 5: **H14**（`include_cross=true`・§8.1 行 9）・**H1〜H14** 表記                                                                                                                                                                                                                                                        |
| 2026-04-24 | §8 項 5: **H15**（`include_sire_stats=true`・§8.1 行 10）・**H1〜H15** 表記                                                                                                                                                                                                                                                  |
| 2026-04-24 | §8 項 5: **H16**（`include_synthetic=true`・§8.1 行 11）・**H1〜H16** 表記                                                                                                                                                                                                                                                   |
| 2026-04-24 | §8 項 5: **H17**（マイニング・§8.1 行 12）・**H1〜H17** 表記                                                                                                                                                                                                                                                                 |
| 2026-04-24 | §8 項 5: **H18**（`include_expanded`・§8.1 行 13）・**H1〜H18** 表記                                                                                                                                                                                                                                                         |
