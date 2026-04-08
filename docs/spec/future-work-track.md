# 中長期作業トラック（タスク正本）

## 1. 文書の目的

本書は、モデル・券種・運用プロトコル・特徴量方針の**中長期拡張**を、実装可能なタスク粒度に分解した正本である。直近の週次キューは `docs/guide/execution-backlog.md` の P0〜P3 を優先し、本書のトラックは **P4** として同バックログから参照する。

戦略上の位置づけは `docs/guide/strategy-and-roadmap.md` の **M6** を参照すること。

## 2. トラックと ID 対応

| トラック | バックログ ID | 概要                                                                                              |
| -------- | ------------- | ------------------------------------------------------------------------------------------------- |
| 1        | P4-1          | LightGBM を主軸とした XGBoost・CatBoost とのアンサンブル、**合成比率の最適化**を含む              |
| 2        | P4-2          | **JRA 8 券種すべて**を設計の中心に据えた推奨・最適化・データ契約                                  |
| 3        | P4-3          | **再学習プロトコル**の明確化とバッチ化の容易化                                                    |
| 4        | P4-4          | テキスト関連特徴量を**グループ一括ではなく列単位**で採否する運用                                  |
| 5        | P4-5          | Stage1 + メタの**特徴量選択全面見直し**（実験格子・証跡・正本は `feature-selection-protocol.md`） |

---

## 3. トラック 1（P4-1）: 多モデルアンサンブルと割合最適化

### 3.0 旧 P2-4（CatBoost 単脚）との関係

- **P2-4** で実施したのは **LGBM + CatBoost の 2 モデル**に限定された切り分け（`ensemble_mode=blend` / `independent`、重み感度 StepD/E、週次 shadow 比較）と、**推論バンドル非保存**（`ranking_aux` 併用時の制約）の記録である。
- **前向きの計画・タスク ID は P4-1 に統合**する。CatBoost は **3 モデル構成の一脚**として扱い、**XGBoost 追加**と **LGBM / XGB / CB の比率最適化**を同一トラックで設計する。
- P2-4 の数値・Step ログの正本は `docs/guide/execution-backlog.md` の「詳細実施ログ（P2-4）」節と、`docs/analysis/evidence/archive/next-actions.md` 等のアーカイブとする。新規作業は **T1-x** のみを追うこと。

### 3.1 背景と現状差分

- 現状: `src/vanguard/analysis/model.py` 等で **LightGBM** が主。**CatBoost** は `ensemble=True` 時に加重ブレンドまたは `independent` モードで併用可能。`scripts/screening_ensemble.py` 等で重みスクリーニングの先例あり。
- **XGBoost は未導入**（依存・学習・推論経路なし）。
- 本トラックでは **LGBM を主モデル**としつつ、XGBoost・CatBoost を副系とする **3 モデル構成**と、**LGBM / XGB / CB の合成比率（および必要ならメタ層・スタッキング）を最適化対象に含める**ことをゴールとする。

### 3.2 タスク一覧（実施順の目安）

1. **T1-1 依存と契約**: `pyproject.toml` に XGBoost を追加する方針決定。ライセンス・推論レイテンシ・メモリ見積りを記録する。
2. **T1-2 学習 API**: `run_walk_forward`（または後継モジュール）に XGBoost 学習分岐を追加。`ensemble` フラグを **多モデルモード**へ拡張する設計案を文書化してから実装する。
3. **T1-3 合成仕様**: 単純加重ブレンド（2 重みまたは 3 重み・和が 1）と、スタッキング（fold 内 OOF メタ学習）のどちらを第一候補とするか決定。リーク防止（メタは必ず OOF）を明記する。
4. **T1-4 比率最適化**: Optuna / グリッド / 週次セレクタのいずれで **比率を探索するか**を決める。目的関数は Stage A（logloss 等）と Stage B（ROI 代理・`selection_score`）のどちらを主とするか、`methodology-and-metrics.md` と整合させる。
5. **T1-5 設定正本**: `configs/backtest/*.toml` の `ModelConfig` 拡張（`xgb_params`、`ensemble_weights` 等）。既定は **LGBM 重みが最大**になる制約を設ける。
6. **T1-6 推論バンドル**: `inference_engine`・`stage1_*` 出力に XGBoost・CatBoost 各モデルとブレンド重みを含める（**P2-4 で確定した「アンサンブル併用時はバンドル未保存」等の制約**を T1-6 設計で踏まえ、多モデル時の保存方針を改めて決める）。`operations-guide.md` §5.1 の成果物表を更新する。
7. **T1-7 受入ゲート**: P2-4 StepE と同様、週次 `recommended_action`・`n_bets` 下限・`mean_n_bets_ratio` 等の監査テンプレに接続する。
8. **T1-8 証跡**: `docs/analysis/evidence/` に実験 1 枚（重み探索範囲・採用値・却下理由）を残す。

---

## 4. トラック 2（P4-2）: 8 券種中心の推奨システム

### 4.1 背景と現状差分

- JRA の発売 8 券種（単勝・複勝・**枠連**・馬連・ワイド・馬単・三連複・三連単）のうち、現行 API の `BetType` は **7 種**（`src/vanguard/models/prediction.py`）。**枠連に相当する券種が未登録**である。
- `docs/spec/optimization-design.md` §4.1 は **`win` / `show` / `wide` / `quinella` / `exacta` を主対象**とし、連系は tail risk 優先としている。本トラックでは設計の**中心を 8 券種すべて**に移し、EV・制約・推奨スコア・ポートフォリオを **同等の第一級**として再定義する（連系のリスク制約は維持しつつ、優先度表現を「副次一括」から変更する）。

### 4.2 タスク一覧

1. **T2-1 データ調査**: DB `payouts`・オッズ・既存 `data_loader` ローダで **枠連**をどのキーで表現するか確定する。欠損・過去期間カバレッジを記録する。
2. **T2-2 契約**: OpenAPI・`PredictionTicket`・`NoBetReasonCode`・フロント `bet-types` に **第 8 券種**を追加。命名（例: `frame_quinella` / 内部 DB 名との対応表）を `api-and-data-contract.md` に書く。
3. **T2-3 推論・校正**: 枠連の確率・オッズ近似が必要なら、券種校正バンドル（`load_calibrators`）と `portfolio_simulator` の列を拡張する。
4. **T2-4 最適化設計**: `optimization-design.md` §4 を全面更新。**8 券種すべて**を目的関数・制約・監査に明示。`bet_recommendation_score` の合成（`prediction_service`）を 8 券種前提で再検討する。
5. **T2-5 バックテスト・決済**: `export_settlement_payouts_supplement` の `payout_type` 網羅、`run_single_race_opt_experiments` の決済整合を確認する。
6. **T2-6 採用ゲート**: `strategy-and-roadmap.md` の「7 券種」表記を **8 券種**へ移行する際の `max_drawdown` 閾値等を再合議する。
7. **T2-7 証跡**: 移行前後の shadow 複数週比較を evidence に保存する。

---

## 5. トラック 3（P4-3）: 再学習プロトコル明確化とバッチ化

### 5.1 背景と現状差分

- 要素は `operations-guide.md` §5.1（Stage1 再生成・校正・デプロイ・キャッシュ破棄）および `strategy-and-roadmap.md` トラック A〜D に分散している。
- **モデル更新時に「何をどの順で実行し、どのファイルが正本か」**が一文で追えないと迷いが生じる。バッチ化（単一エントリポイント、引数規約、失敗時の再開）も未統一である。

### 5.2 再学習プロトコル（正本ドラフト）

以下を **チェックリスト**として `operations-guide.md` へ昇格させることをゴールとする。現時点では本節をドラフト正本とする。

| 段  | 内容                                                                       | 主成果物                                | リーク・整合注意                                 |
| --- | -------------------------------------------------------------------------- | --------------------------------------- | ------------------------------------------------ |
| R0  | 前提: `period.test_end`・`predictions.csv` キー・確定オッズ CSV の版を固定 | TOML・パス一覧                          | `export-confirmed-odds-for-predictions --strict` |
| R1  | Stage1: `profitability_runner`（walk-forward・TE fold 内のみ）             | `predictions.csv`, `stage1_*`           | オッズは t6 正本                                 |
| R2  | メタ入力: `build_meta_dataset`                                             | メタ CSV, `confirmed_missing=0`         | R1 の `predictions` と同一キー集合               |
| R3  | メタ学習: `meta_model_run` / optimizer                                     | `run_meta.json`, `predictions_meta.csv` | 第1段列との整合                                  |
| R4  | 週次系: `run_weekly_pipeline`（校正再フィット含む）                        | `mvp_weekly/*.json` 等                  | primary/shadow 設定の明示                        |
| R5  | デプロイ: `VANGUARD_MODELS_DIR` 同期・**API 再起動またはキャッシュ無効化** | 稼働確認                                | §5.1.3 既存                                      |

### 5.3 タスク一覧

1. **T3-1 フロー図**: R0〜R5 を Mermaid または表で `operations-guide.md` に追加する。
2. **T3-2 単一ラッパー案**: `uv run task analysis:retrain-stack` のような **taskipy エントリ**の要否を決め、引数（config パス・出力ルート・スキップ段）を設計する。
3. **T3-3 冪等性**: 途中失敗時に再実行可能なよう、各段の入力・出力パスをログ先頭に出す規約をコードへ反映する。
4. **T3-4 版管理**: `run_meta.json` の `data_version`・Git コミット・採用 TOML パスを 1 行で追える `artifacts/` レイアウト規約を文書化する。
5. **T3-5 レビュー**: 変更が券種・指標・停止条件に触れる場合は `strategy-and-roadmap.md` の正本同期ルールに従う。

---

## 6. トラック 4（P4-4）: テキスト特徴量の列単位採否

### 6.1 背景と意図

- **「独立」の意味**: 統計的な列間独立の仮定ではなく、**有効・無効の判断単位を「テキスト関連のグループ一括」から「列（特徴）ごと」へ下げる**ことである。
- 現状: `get_feature_columns()` の `include_structured_comment` / `include_structured_comment_split` や `structured_comment_ablation` で **グループ単位**のオンオフが中心。
- ゴール: `sc_*` / `ta_*` / `kb_*` / `nk_*` 等を、**可能な限り 1 列ずつ** walk-forward 等のプロトコル上で採否できるようにする（組み合わせ爆発は短リスト・段階探索で制御する）。

### 6.2 タスク一覧

1. **T4-1 列棚卸**: DB 棚卸しは `artifacts/feature_exploration/feature_column_inventory*.csv` を参照する。**学習に入る派生特徴名の正本**は `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md` §3（本番 `sc_only` 時は §3.3 の 11 列が段階 1 母集団）とする。コード定数は `features.py` の `_STRUCTURED_COMMENT_COLS` 等である。
2. **T4-2 設定拡張**: **完了 (正本化済み)**。`structured_comment_keep_features` と `custom` モードの契約は `methodology-and-metrics.md` §5.3.1 を参照する。
3. **T4-3 スクリプト**: **段階 1 用ジェネレータを正本化**。`uv run task analysis:generate-p44-structured-comment-ablation-configs` で `sc_*` 単列落とし TOML と `manifest.csv` を生成し、各ファイルに `profitability_runner` を掛ける。`screening_meta_single_columns.py` 等との役割分担が必要になったら本項に追記する。
4. **T4-4 探索順序**: 列数が多いため、**段階 1: 単列スクリーニング → 段階 2: 上位列の組み合わせ**の順を `methodology-and-metrics.md` に明記する。
5. **T4-5 解釈注意**: 列間相関が高い場合、単列 ablation は相互作用を過小評価しうる旨を **証跡テンプレ**に 1 行必須とする。
6. **T4-6 受入**: 2 窓以上・seed 複数での運用ゲートを既存テキストプロトコル（`methodology-and-metrics.md` §5）と整合させる。

---

## 7. トラック 5（P4-5）: 特徴量選択の全面見直し（Stage1 + メタ）

### 7.1 背景と意図

- **スコープ**: 第1段（`get_feature_columns` / `build_features` / Walk-Forward）と第2段（メタ入力 CSV・`[feature_control]`）の**両方**で、採否と縮約を再整理する。
- **本番整合**: ベースラインは現行 `profitability_runner` 本番 TOML（`[run]` / `[model]`）と一致させ、**オッズ特徴の on/off** および **`include_expanded` の再検証**を必須格子とする（詳細は `docs/spec/feature-selection-protocol.md`）。
- **P4-4 との関係**: テキスト由来列は列単位プロトコル（§6）へ移行する。**非テキストの格子**と **P4-4 インフラ先行**を並行させ、手戻りを減らす。

### 7.2 タスク一覧

1. **T5-0 DB 棚卸し (フェーズ 0)**: `uv run task analysis:report-feature-inventory-loader-gap` を実行し、`artifacts/feature_exploration/p45_*.csv` を確認する。`data_loader.py` の `_SQL_ENTRY_STATS` / `_SQL_EXPANDED_STATS` を変えたら `loader_merged_column_sets.py` を同時更新する（`feature-selection-protocol.md` §2.1）。
2. **T5-1 正本読み合わせ**: `feature-selection-protocol.md` のチェックリスト（期間・指標・TE 現状）を満たす実験計画書を 1 枚 `docs/analysis/evidence/` に置く。
3. **T5-2 ベースライン固定**: 採用中 Stage1 TOML を「ベースライン A」として記録（パス・主要フラグ・`test_end`）。
4. **T5-3 格子 Stage1**: `include_odds` × `include_expanded` の最低 4 セルで `profitability_runner` を実行し、WF 指標・任意で `importance_audit` を保存する。
5. **T5-4 メタ鎖**: 各セルで R2（`build_meta_dataset`）→ R3（`meta_model_run`）を同一 `test_end` で実行。`feature_control` をシナリオ別に整理する。
6. **T5-5 採否ルール適用**: `methodology-and-metrics.md` §3.1 に基づき採否。sklearn 参照選択子は §5.4 どおり補助に限定する。
7. **T5-6 実装・doc 同期**: 採用結果を `features.py` の docstring（`expanded` の記述等）、`methodology-and-metrics.md` §4、必要なら `api-and-data-contract.md` と整合させる。
8. **T5-7 週次監査**: 変更採用後、execution-backlog の週次・shadow 手順で `recommended_action` を確認する。
9. **T5-8 メタ主レーン（件数ゲート）**: 現状 `meta_n_bets` が `phase2_unlock_min_bets` 未満のため主レーン ROI 同定は不適格（証跡 `p45_meta_main_lane_gate.*`）。**P4-5 Step 4 ではこの同定を必須としない**（**M3**・`p45_t5_task_queue_20260409.md` §3.3）。改善は任意: メタ入力拡張・研究用 `[operations]`・`p45_chain` 外評価など（同書 §3.2〜3.4）。

---

## 8. 証跡と文書同期

1. 各トラックで採否が決まったら `docs/analysis/evidence/` に 1 枚サマリを置き、本書の該当節にリンクを追記する。P4-5 の節目要約は `docs/spec/feature-selection-protocol.md`（全体）・§12 改訂履歴および `docs/history/results-history.md` を参照する。
2. トラック 2 で券種を増減する場合、 `strategy-and-roadmap.md` の **正本同期ルール**（券種範囲）に従い、`api-and-data-contract.md`・`optimization-design.md`・`system-design.md` を同時更新する。
3. トラック 3 のチェックリストが確定したら、本書 §5.2 を `operations-guide.md` へ移し、本書は「概要＋リンク」のみに縮小してよい。
