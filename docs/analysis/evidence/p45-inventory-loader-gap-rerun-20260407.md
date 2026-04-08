# P4-5 棚卸し CSV 再生成記録（2026-04-07）

`uv run task analysis:report-feature-inventory-loader-gap` の実行結果のスナップショットである。特徴選択**フェーズ 0（§2.1）の機械棚卸しは本記録の時点で完了**とする。正本は **生成物 CSV**（ローカル `artifacts/feature_exploration/`）と本書、および `docs/spec/feature-selection-protocol.md` §2.1 / §2.2 である。

## 実行条件

| 項目              | 値                                                           |
| ----------------- | ------------------------------------------------------------ |
| 実行日 (ローカル) | 2026-04-07                                                   |
| 最終再実行ログ    | `2026-04-07T19:10:33` 頃（`P4-5 棚卸しレポートを出力`）      |
| inventory 入力    | `artifacts/feature_exploration/feature_column_inventory.csv` |
| Git（実行時）     | `80e7a1b`（再現時は `git rev-parse HEAD` で差し替え）        |

## 出力ファイルと行数

| ファイル                                           | 内容メモ                                                                                             |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `p45_feature_inventory_vs_loader_all_tables.csv`   | 全テーブル行 560 + ヘッダ 1（計 561 行）                                                             |
| `p45_race_entry_stats_inventory_vs_loader_res.csv` | `race_entry_stats` 限定 330 + ヘッダ 1（計 331 行）                                                  |
| `p45_loader_output_vs_get_feature_columns.csv`     | ローダ出力（entry + expanded + prev_k パイロット等）とモデル正本の対応（39 行 + ヘッダ 1、計 40 行） |
| `p45_loader_columns_not_in_model_allowlist.csv`    | ローダにあって `get_feature_columns(全オン)+TE` に無い列（17 件 + ヘッダ 1、計 18 行）               |

ログ上の `loader_columns_not_in_allowlist=17` はデータ行数である。

## フェーズ 0 完了の根拠（チェックリスト）

| 項目                                                                                                  | 状態                                                              |
| ----------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| §2.1 手順 1: `feature_column_inventory.csv` が入力として存在する                                      | あり（`artifacts/feature_exploration/`）                          |
| §2.1 手順 2〜3: 4 種類の P45 CSV が `analysis:report-feature-inventory-loader-gap` で生成される       | 上表のとおり再生成済み                                            |
| §2.1 手順 4: `loader_merged_column_sets.py` がローダ SQL 列名と同期している                           | コード正本として維持（変更時は同コマンドで再実行）                |
| §2.1 手順 5: リーク・前走は `feature-pipeline-leak-and-prev-race.md` で参照可能                       | 別 spec で固定                                                    |
| §2.1 手順 6: 実行日・コミット・行数サマリを証跡に残す                                                 | 本書（`artifacts/**/*.csv` は `.gitignore` のためコミット対象外） |
| §2.2: `p45_loader_columns_not_in_model_allowlist.csv` の解釈（三区分・17 件の扱い）が文書化されている | `feature-selection-protocol.md` §2.2 および下表                   |

## 次アクション（フェーズ 0 以降）

フェーズ 0 は**機械棚卸しと解釈の固定**までである。以降はプロトコル §5（格子）・§6（ablation）・`feature-pipeline-leak-and-prev-race.md` §6 に従い、候補を絞り・追加可否を判断する。

- `p45_race_entry_stats_inventory_vs_loader_res.csv` で `referenced_as_res_column=false` を優先し、追加候補を洗う。
- `p45_loader_columns_not_in_model_allowlist.csv` の列は**結合キー・中間列・意図的パイロット**が混在するため、そのまま特徴追加とはみなさない（§2.2）。

## 17 件の採否方針（合意済み）

`p45_loader_columns_not_in_model_allowlist.csv` に当時含まれていた列について、**そのまま `get_feature_columns` に足さない**方針とした。正本は `docs/spec/feature-selection-protocol.md` §2.2。

| 列名                                                            | 区分               | 理由                                                               |
| --------------------------------------------------------------- | ------------------ | ------------------------------------------------------------------ |
| `race_id`, `horse_cd`                                           | 識別子             | モデル特徴にしない。                                               |
| `horse_running_style_front`, `stalker`, `closer`, `finisher`    | 冗長（生カウント） | 脚質は `horse_front_runner_prob` 等で要約済み。追加なら ablation。 |
| `horse_total_prize`                                             | 冗長               | 拡張 ON 時は `horse_total_prize_log` が正。                        |
| `horse_total_wins`                                              | 冗長               | `horse_win_rate` とスタート数で表現可能。                          |
| `jockey_career_wins`, `jockey_year_wins`, `trainer_career_wins` | 冗長               | 各種 win_rate と starts で表現。                                   |
| `prev1_position`〜`prev5_position`, `prev_runs_available_5`     | パイロット         | 仕様どおりホワイトリスト外。採用は ablation・格子のあと。          |

## 備考（Git）

`artifacts/**/*.csv` は `.gitignore` 対象である。リポジトリにバイナリ相当のスナップショットを残す必要がある場合は、別パスへエクスポートするか、CI で本コマンドを再実行する。
