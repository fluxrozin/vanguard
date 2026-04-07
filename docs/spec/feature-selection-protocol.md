# 特徴量選択プロトコル（全面見直し）

## 1. 文書の目的と正本関係

本書は、Stage1（第1段・LightGBM/CatBoost 系 Walk-Forward）およびメタモデル層にわたる**特徴量の採否・縮約・再検証**を、再現可能な手順として固定する正本である。

- **特徴量列名の生成契約**（静的列の集合）: `src/vanguard/analysis/features.py` の `get_feature_columns()` を実装正本とする（概要は `docs/spec/methodology-and-metrics.md` §4 を参照）。
- **評価指標・運用監査の第一級**: `methodology-and-metrics.md` §3 を参照する。
- **テキスト由来列の列単位移行**: P4-4（`docs/spec/future-work-track.md` §6）と本プロトコルを**並行**させる。詳細は §9 を参照。
- **中長期タスク ID**: バックログ上は **P4-5** とする（`docs/guide/execution-backlog.md`、`future-work-track.md` §7）。

本プロトコルで採否が確定した場合は、`methodology-and-metrics.md` §7 の変更管理（特徴量定義・指標）に従い、関連 spec を同期すること。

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
5. **リーク境界・前走の定義・拡張の進め方**: `feature-pipeline-leak-and-prev-race.md` を参照する（本節の機械棚卸しと独立に、設計判断を固定する）。

棚卸し結果をもとに、追加候補は P4-5 の格子・ablation・リーク監査の後に `features.py` / ローダへ取り込む。

---

## 3. 事前に固定する条件（チェックリスト）

### 3.1 目的と合格条件

1. **第一級指標**（採用判定）: `roi_proxy_corrected`、`max_drawdown`、`n_bets`、下位分位・seed/期間による安定性（`methodology-and-metrics.md` §3.1）。
2. **運用監査**（併記）: `recommended_action`、`rollback_reason`、`no_bet_rate`、必要に応じ runtime 補正監査（§3.2）。
3. **合格ライン**: ベースライン（本番 TOML相当）対比で、上記のどの変化を「許容」とするかを**数値またはチェック項目**として事前に記載する。logloss 等の単一指標のみでの最終採否は行わない。

### 3.2 データ期間と分割

1. **比較に用いる `train_start` / `test_end`**: 本番採用 TOML と同一にするか、研究用に延長するかを明示する。延長する場合は**全シナリオで同一カレンダー**とする。
2. **Walk-Forward**: Stage1 は `profitability_runner` の `[period].fold_size_days` 等に従う。メタは `[period].fold_size_days` / `min_train_days` が**別パラメータ**であるため、「最終判断を Stage1 の WF で行う」「メタの WF で行う」を文書化し、**混在解釈**を避ける。

### 3.3 再現性

1. `run.seed`、採用 TOML パス、Git コミット、主要成果物パスを証跡に残す。
2. 週次ラベルと `predictions.csv` のキー整合は `export-confirmed-odds-for-predictions --strict` の運用に従う（`operations-guide.md` 系）。

---

## 4. 本番／週次に揃えるフラグ集合（Stage1）

### 4.1 原則

- **ベースライン 1 本**は、現行の Stage1 本番用 `profitability_runner` 設定（例: `configs/backtest/unified_opt_best_t67_fsd21.toml` または `unified_opt_best_t67_fsd21_stage1_export.toml`）と**同一の `[run]` / `[model]`** とする。
- 実験因子（§6）を振る際は、**ベースラインから 1 軸ずつ**ずらし、他は本番値のままにする（探索空間の爆発を防ぐ）。

### 4.2 対応表（概念）

| TOML / 設定                                                                                                | `get_feature_columns` / 処理への影響                                                                                               |
| ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `[model].include_odds`                                                                                     | オッズ関連静的列の on/off                                                                                                          |
| `[model].tier2`                                                                                            | Tier2 列群                                                                                                                         |
| `[model].include_structured_comment` / `structured_comment_ablation` / `structured_comment_keep_features`  | 構造化コメント列。ablation は `profitability_runner` 内 `_apply_structured_comment_ablation`                                       |
| `[model].include_expanded`                                                                                 | `expanded=True` 時の拡張統計列（`_EXPANDED_STATS_COLS`）                                                                           |
| `[run].include_expanded_stats` 等                                                                          | DB 結合・生成の可否（学習に列が存在する前提）                                                                                      |
| `[model].include_cross` / `include_sire_stats` / `include_synthetic` / `include_mining` / `include_burden` | 各オプション群                                                                                                                     |
| `[model].roi_proxy_weight_mode`                                                                            | `include_odds=False` のとき **`none` 以外は `odds` 列を要求**し得る（`model.py` の検証）。オッズなしシナリオでは `none` に固定する |

### 4.3 Target Encoding（現行実装の注意）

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

---

## 6. 選択手法の位置づけ

1. **木の gain / split 重要度**: 説明・デバッグ用。単独では削除根拠にしない。
2. **`importance_audit`（permutation / SHAP）**: 監査・候補抽出。fold 横断で安定して弱い列を**削除候補**とする。
3. **sklearn 参照選択子**（L1 / RFE / Boruta）: `methodology-and-metrics.md` §5.4 に従い、**参照選択子のみを理由に本番拒否しない**。投票は優先度付け用。
4. **最終採否**: Walk-Forward 上の ablation（列またはグループ）と、§3.1 の運用指標での悪化なしを必須とする。

---

## 7. メタ層（`feature_control`）

1. Stage1 シナリオごとに**入出力列が変わる**ため、`drop_columns` / `drop_prefixes` は**シナリオ別**に管理するか、存在しない列を誤って指定しない運用（生成スクリプト化）を推奨する。
2. メタの採否判断は、Stage1 で改善しても**メタで悪化**し得るため、§3.1 の指標を**メタ出力・週次サマリ**でも確認する。
3. 採用 TOML（例: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`）の `[period]` は本番整合の正本として扱い、研究比較では `test_end` を揃える。

---

## 8. 成果物と証跡

1. **Stage1**: シナリオ別の `predictions.csv` パス、採用静的列リスト + TE 列名、重要度監査ログ、ablation 結果表。
2. **メタ**: シナリオ別メタ CSV パス、`run_meta.json` または同等の要約、週次 `mvp_weekly` 相当の比較が可能ならその参照。
3. **解釈**: 高相関列の単列 ablation が相互作用を過小評価しうる旨（P4-4 の T4-5 と同趣旨）を、該当する場合は証跡に 1 行以上記載する。
4. **要約**: 節目確定後は `docs/history/results-history.md` に短い要約を、`docs/analysis/evidence/` に詳細を置く（`methodology-and-metrics.md` §6）。

---

## 9. P4-4（テキスト列単位採否）との並行

### 9.1 役割分担

- **非テキスト中心の格子**（§5）: `expanded`、オッズ、負荷・cross 等は、構造化コメントを**本番どおりグループ固定**（または `structured_comment_keep_features` で本番と同一）にして進めてよい。
- **テキスト列**: P4-4 の **T4-1 列棚卸** → **T4-2 allowlist 正本化** → **T4-3 単列 ablation コマンド**が利用可能になったら、同一 WF・同一 §3.1 指標で**段階 1（単列）→ 段階 2（少数組み合わせ）**に載せる（`methodology-and-metrics.md` §5.3）。

### 9.2 手戻り防止

テキスト列をグループ単位で大きく削ったあとに P4-4 で列単位に下ろすと、同じ列を再検証することになる。**インフラ（T4-1〜T4-3）を先行または並行**し、テキストは列プロトコルに載せるタイミングを計画する。

---

## 10. 週次運用との関係

- 特徴量変更後は `execution-backlog.md` の週次手順（primary/shadow、`recommended_action` 確認、任意で多週 shadow）に載せて監査する。
- `rollback_*` が `stop` に近い局面では、本トラックの大規模な列変更を**一時停止**する（`execution-backlog.md` P4 着手前条件）。

---

## 11. 参照ファイル一覧

| ファイル                                                      | 用途                                                                                    |
| ------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `src/vanguard/analysis/loader_merged_column_sets.py`          | ローダ SQL 最終 SELECT 列名の手動正本                                                   |
| `scripts/report_feature_inventory_loader_gap.py`              | inventory とローダ・`get_feature_columns` のギャップ CSV                                |
| `scripts/generate_p44_structured_comment_ablation_configs.py` | P4-4 単列落とし TOML 生成 (`analysis:generate-p44-structured-comment-ablation-configs`) |
| `src/vanguard/analysis/structured_comment_ablation_toml.py`   | `sc_only` 実効列正本・TOML 置換ヘルパ                                                   |
| `src/vanguard/analysis/features.py`                           | `get_feature_columns` / `build_features` / TE キー定義                                  |
| `src/vanguard/analysis/model.py`                              | `run_walk_forward`、オッズ列と ROI 重みの検証                                           |
| `src/vanguard/analysis/profitability_runner.py`               | Stage1 TOML ロード、構造化コメント ablation                                             |
| `src/vanguard/analysis/sklearn_reference_selection.py`        | 参照選択子（補助）                                                                      |
| `scripts/screening_sklearn_reference_selectors.py`            | 実行例                                                                                  |
| `docs/spec/methodology-and-metrics.md`                        | 指標・テキスト規約・sklearn 補助                                                        |
| `docs/spec/future-work-track.md`                              | P4-4 / P4-5 タスク正本                                                                  |
| `docs/guide/execution-backlog.md`                             | 週次キュー・P4 概要                                                                     |

---

## 12. 改訂履歴

| 日付       | 内容                                                                                                                                                      |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-07 | 初版（P4-5 正本として作成）                                                                                                                               |
| 2026-04-07 | T5-1 / T5-2 / P4-4 T4-1 の着手ブロックを `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md` に記録                                            |
| 2026-04-07 | T5-3 格子用 TOML（セル B〜D）を `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_*.toml` に追加。証跡 §4 に実行コマンドを記載                        |
| 2026-04-07 | §2.1 DB 棚卸しフェーズ 0、`loader_merged_column_sets.py`、`report_feature_inventory_loader_gap.py`、`analysis:report-feature-inventory-loader-gap` を追加 |
| 2026-04-07 | P4-4: `structured_comment_ablation_toml.py`、`generate_p44_structured_comment_ablation_configs.py`、§11 参照を追加                                        |
