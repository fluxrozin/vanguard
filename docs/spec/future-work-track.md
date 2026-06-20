# 中長期作業トラック（タスク正本）

## 1. 文書の目的

本書は、モデル・券種・運用プロトコル・特徴量方針の**中長期拡張**を、実装可能なタスク粒度に分解した正本である。直近の週次キューは `docs/guide/execution-backlog.md` の P0〜P3 を優先し、本書のトラックは **P4** として同バックログから参照する。

**横断する技術主軸**は [`layer1-decision-layer-spec.md`](layer1-decision-layer-spec.md)（Layer1 / Decision 分離・`layer1_pure`）とする。P4/P5 で特徴や Layer1 脚を増やすときは、当該仕様の禁止リスト・タイムトラベル境界を**先に**満たすこと。**Meta 入力に市場由来列を足す**変更は [`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) を満たすこと。

**Decision 層の本番化**（`portfolio_simulator` の `decision_score_threshold > 0`）は、walk-forward で ROI>1.0 が再現可能になるまで**保留**とする。追加実験の正本は [`decision_layer_shadow_evaluation_20260424.md`](../analysis/evidence/decision_layer_shadow_evaluation_20260424.md) **§8.5〜§8.6**。**当面は Layer1 主軸**（新仮説 ablation・`layer1_pure` 検証。`docs/guide/execution-backlog.md` のメインエンジニアリング軸）に資源を戻す。Decision の次の着手は **DB 由来の発走前特徴を `predictions` 経路に同梱できる契約が固まったとき**とし、タイムトラベル境界は仕様 §3 と上記市場列チェックリストで合議する。

戦略上の位置づけは `docs/guide/strategy-and-roadmap.md` の **M6** を参照すること。

## 2. トラックと ID 対応

| トラック | バックログ ID | 概要                                                                                                                 |
| -------- | ------------- | -------------------------------------------------------------------------------------------------------------------- |
| 1        | P4-1          | LightGBM を主軸とした XGBoost・CatBoost とのアンサンブル、**合成比率の最適化**を含む                                 |
| 2        | P4-2          | **JRA 8 券種すべて**を設計の中心に据えた推奨・最適化・データ契約                                                     |
| 3        | P4-3          | **再学習プロトコル**の明確化とバッチ化の容易化                                                                       |
| 4        | P4-4          | テキスト関連特徴量を**グループ一括ではなく列単位**で採否する運用（**2026-04-11 トラック完了**・§6.3）                |
| 5        | P4-5          | Stage1 + メタの**特徴量選択全面見直し**（**2026-04-11 トラック完了**・§7.3。正本は `feature-selection-protocol.md`） |
| 6        | P5-1          | **異種モデルアンサンブル**（LGBM + 線形 + バギング木 + NN による OOF スタッキング）（§8）                            |

---

## 3. トラック 1（P4-1）: 多モデルアンサンブルと割合最適化

### 3.0a T1-1 方針メモ（2026-04-10・証跡）

- **証跡**: [`docs/analysis/evidence/p41_t1_xgboost_adoption_memo_20260410.md`](../analysis/evidence/p41_t1_xgboost_adoption_memo_20260410.md)（ライセンス・依存・見積り・推奨着手順）。
- **状態**: **T1-1 文書化済み**。**`pyproject.toml` に `xgboost` は追加済み**。**T1-3**: [`p41_t1_3_ensemble_design_20260411.md`](../analysis/evidence/p41_t1_3_ensemble_design_20260411.md)。**T1-4**: [`p41_t1_4_ratio_optimization_20260411.md`](../analysis/evidence/p41_t1_4_ratio_optimization_20260411.md)。**T1-5（一部）**: `[model]` の **`ModelConfig` 検証**（LGBM 重み ≧ 各副系・`_ensemble_tree_weights` 整合）を実装済み。**T1-2（ブレンド）**: `ensemble_include_xgboost` 等は実装済み。**T1-6**: `save_model_artifacts` が `stage1_tree_ensemble.json` と副系 `joblib` を出力し、`inference_engine` が同一重みでツリー加重→補助 rank ブレンド→キャリブの順で適用する（2026-04-07。**`ranking_aux` オン時は従来どおり推論用 `ModelArtifacts` を出さない経路が残る**）。**T1-7 / T1-8**: [`p41_t1_7_t1_8_acceptance_gate_20260407.md`](../analysis/evidence/p41_t1_7_t1_8_acceptance_gate_20260407.md) と `operations-guide.md` **§3.8** で `check_weekly_operation_status` に接続済み（2026-04-07）。**OOF スタッキング（T1-3 第二候補）**: `run_walk_forward` の `ensemble_oof_stacking` と `[model]` の `ensemble_oof_stacking` / `ensemble_oof_stacking_inner_splits`（2026-04-07）。fold 内日付ブロック OOF→ロジスティックメタ。**T1-6 推論バンドルは出さない**（`tree_ensemble_blend=None`）。
- **P4-1 トラック**: **完了**（2026-04-11・**§3.3**・[`p41_p4_1_track_closure_20260411.md`](../analysis/evidence/p41_p4_1_track_closure_20260411.md)）。週次比率セレクタはスコープ外（延期の索引: [`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §2）。

### 3.0 旧 P2-4（CatBoost 単脚）との関係

- **P2-4** で実施したのは **LGBM + CatBoost の 2 モデル**に限定された切り分け（`ensemble_mode=blend` / `independent`、重み感度 StepD/E、週次 shadow 比較）と、**推論バンドル非保存**（`ranking_aux` 併用時の制約）の記録である。
- **前向きの計画・タスク ID は P4-1 に統合**する。CatBoost は **3 モデル構成の一脚**として扱い、**XGBoost 追加**と **LGBM / XGB / CB の比率最適化**を同一トラックで設計する。
- P2-4 の数値・Step ログの正本は `docs/guide/execution-backlog.md` の「詳細実施ログ（P2-4）」節と、`docs/analysis/evidence/archive/next-actions.md` 等のアーカイブとする。新規作業は **T1-x** のみを追うこと。

### 3.1 背景と現状差分

- 現状: `src/vanguard/analysis/model.py` 等で **LightGBM** が主。**CatBoost** は `ensemble=True` 時に加重ブレンドまたは `independent` モードで併用可能。`scripts/screening_ensemble.py` 等で重みスクリーニングの先例あり。
- **XGBoost**: 依存は **`pyproject.toml` にあり**。**オフライン Walk-Forward** は `stage1_classifier="xgboost"` で第1段を XGB に切り替え可能（`profitability_runner` `[model]`）。**リアルタイム推論**は `stage1_model.joblib` が `predict_proba` 互換であれば従来どおり読み込める。
- 本トラックでは **LGBM を主モデル**としつつ、XGBoost・CatBoost を副系とする **3 モデル構成**と、**LGBM / XGB / CB の合成比率（および必要ならメタ層・スタッキング）をオフラインで探索・評価できる**ことをゴールとする（**週次自動セレクタは §3.3 でスコープ外**）。

### 3.2 タスク一覧（実施順の目安）

1. ~~**T1-1 依存と契約**~~: **文書化済み**（§3.0a・`p41_t1_xgboost_adoption_memo_20260410.md`）。`pyproject.toml` への追加は **T1-2 と同 PR または直後**でよい。
2. ~~**T1-2 学習 API（ブレンド）**~~: `run_walk_forward` に **`stage1_classifier` / `xgboost_params` / `ensemble_include_xgboost` / `ensemble_catboost_share_of_secondary`** を実装済み（2026-04-11）。~~**OOF スタッキング**~~: **`ensemble_oof_stacking`** 実装済み（2026-04-07・`model.py` / `[model]` TOML）。
3. ~~**T1-3 合成仕様（第一候補）**~~: **単純加重ブレンド**を第一候補とし、重み定義・スタッキング時の OOF 必須を [`p41_t1_3_ensemble_design_20260411.md`](../analysis/evidence/p41_t1_3_ensemble_design_20260411.md) に記録済み。
4. ~~**T1-4 比率最適化（方針）**~~: Optuna/グリッドを主・週次セレクタは将来。Stage A/B の役割を [`p41_t1_4_ratio_optimization_20260411.md`](../analysis/evidence/p41_t1_4_ratio_optimization_20260411.md) と `methodology-and-metrics.md` §2.3 に記録済み。
5. ~~**T1-5 設定正本（制約）**~~: `[model]` は既存キー（`ensemble_lgbm_weight`、`ensemble_catboost_share_of_secondary`、`xgboost_params` 等）を正とし、**LGBM ≧ 副系**を `profitability_runner.ModelConfig` で検証済み。
6. ~~**T1-6 推論バンドル**~~: **`ranking_aux` オフ**の blend 学習時、`ModelArtifacts` に副系と `TreeEnsembleBlendConfig` を載せ、`save_model_artifacts` が `stage1_tree_ensemble.json`・`stage1_catboost_model.joblib`・（`w_xgb>0` 時）`stage1_xgboost_model.joblib` を出力する。`inference_engine` が読み込み、**ツリー加重 → 補助 rank ブレンド → キャリブ**の順で適用する（2026-04-07）。**P2-4 由来の制約**: **`ranking_aux` とアンサンブル併用時は引き続き推論用アーティファクトを生成しない**（`model.py` の警告どおり）。
7. ~~**T1-7 受入ゲート**~~: **`check_weekly_operation_status`** と `operations-guide.md` **§3.8** で接続済み（2026-04-07）。
8. ~~**T1-8 証跡**~~: [`p41_t1_7_t1_8_acceptance_gate_20260407.md`](../analysis/evidence/p41_t1_7_t1_8_acceptance_gate_20260407.md) を正本とする（2026-04-07）。

### 3.3 P4-1 トラック完了（2026-04-11）

- **完了定義**: §3.2 の **T1-1〜T1-8** に加え、**合成比率の探索**を **オフライン**（`[model]` の `ensemble_*` を変えた `profitability_runner`、および必要に応じ `scripts/screening_ensemble.py`）で実施する**手順が正本化されている**状態をもって **P4-1 トラック完了**とする。詳細・コマンド索引は [`p41_p4_1_track_closure_20260411.md`](../analysis/evidence/p41_p4_1_track_closure_20260411.md) を参照する。
- **スコープ外（本トラックでは完了としない）**: **週次パイプライン上の比率自動セレクタ**（本番での週ごとの重み自動切替）。必要なら **M6-1 の第二イテレーション**または新バックログ項目で設計する（T1-7 とセットで別途合議が前提である）。

### 3.4 任意研究: 3 脚オフライン大規模バックテスト

- **状態**: **2026-04-16** Stage A + Stage B（戦略 1×1・21 セル）を実走済み。**2026-04-17** Stage B 1×1 で PASS の 6 セルについて **本番相当 `[strategy]` グリッド**の `profitability_runner` まで **完走**した（`EXIT_CODE:0`・結果表は [`p41_three_leg_backtest_plan_20260411.md`](../analysis/evidence/p41_three_leg_backtest_plan_20260411.md) §5.1）。
- **2026-04-19 脚数切り分け（スパイン A + B）**: 同一特徴量で **ensemble 系だけを変えた**レーンを 2 スパインで実行。**スパイン A（`sc_only`）**: `mean_logloss_calibrated` は 3 レーンとも 0.2055〜0.2056 で**差なし**。ROI は A0=1.007 / A1=0.959 / A2=1.110 と戦略上の差のみ。**スパイン B（c02）**: B0=1.135 / B2=1.142 で ROI +0.7pp の微増に留まり、Sharpe はむしろ低下（1.599→1.507）。**結論**: 脚を足しても予測精度（logloss）は改善せず、本番 c02 列では ROI/Sharpe の改善も事実上ゼロである。**3 脚研究は棚上げ**とする。再開条件は新特徴・新モデル追加時（[`ensemble_leg_isolation_plan_20260419.md`](../analysis/evidence/ensemble_leg_isolation_plan_20260419.md) §9–§10）。
- **索引**: `docs/guide/execution-backlog.md` の M6 フォロー。

---

## 4. トラック 2（P4-2）: 8 券種中心の推奨システム

### 4.0a T2-1 データ調査（枠連・着手記録）

- **証跡**: [`docs/analysis/evidence/p42_t2_frame_quinella_db_survey_20260410.md`](../analysis/evidence/p42_t2_frame_quinella_db_survey_20260410.md)（`payouts.payout_type` の実測・**枠連 = `quinella_bracket`** 同定、既存ローダギャップ）。
- **状態**: **払戻キーは確定**（2026-04-10 DB スキャン）。**枠連オッズの格納先は確定**（同一証跡 §3）。**T2-2 / T2-3 / T2-5（コア）**は実装・本番反映済みである。**本番 `w_frame_quinella`** は **2026-04-11** `best_portfolio_config.toml` に反映済み。**`bet_recommendation_score` は API 上 8 券種対応済み**（§4.2・`api-and-data-contract.md` §5.7）。**T2-4b（オフライン）のコア**は **2026-04-11** — `portfolio_optimizer` の Optuna 探索に枠連次元を追加し、`portfolio_trials.csv` に窓×券種の `n_bets`/`roi` user*attr を付与、`portfolio_repro_runner` が CSV から全平面キーを復元する（`tests/unit/test_portfolio_optimizer_t2_4b.py`）。~~**T2-7**~~: **完了**（[`p42_t2_7_frame_quinella_monitoring_closure_20260411.md`](../analysis/evidence/p42_t2_7_frame_quinella_monitoring_closure_20260411.md)）。~~**T2-6b**~~: **完了**（当面帯維持と変更手順の正本化、[`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md)・**§4.3**）。**P4-2 トラック**は **§4.3** に従い **2026-04-11** **完了**とする。**T2-4b 文書**は **2026-04-11** に主要正本（`optimization-design.md`・`methodology-and-metrics.md`・`system-design.md`・`strategy-and-roadmap.md` 補足・`p42*\*`）を 8 `BetType` に整合済みとする（`docs/analysis/evidence/archive/**` は歴史として据え置き）。**既存 Optuna study をレジュームする場合\*\*は探索空間変更に注意すること。

### 4.1 背景と現状差分

- JRA の発売 8 券種のうち、API の `BetType` は **8 値**（`frame_quinella` を含む）。**枠連の購入候補生成**（`portfolio_simulator`・オッズ結合）は **T2-3 実装済み**。**本番** `best_portfolio_config.toml` では **2026-04-11** に **`w_frame_quinella > 0`** を採用した（詳細は `api-and-data-contract.md` §5.3）。
- `docs/spec/optimization-design.md` §4.1 は **2026-04-10** 時点で**コード・契約と整合**するよう更新済みである（API 8 券種・枠連の実装位置・当面の運用主軸・**T2-6**（ラベル）/ ~~**T2-6b**~~（数値の変更手順は **2026-04-11** [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) に固定）との関係を明示）。**`bet_recommendation_score`** は **2026-04-11** に **8 券種・枠連写像込みで正本化済み**である。**T2-4b のオフラインコア**（`portfolio_optimizer` / `portfolio_repro_runner`）は **2026-04-11** に **8 券種対称**で実装済みである。**T2-4b 文書**は **2026-04-11** に主要正本で 8 `BetType` 表記へ整合済みである（§4.0a）。

### 4.2 タスク一覧

1. ~~**T2-1 データ調査**~~: **完了（払戻＋オッズ同定）**（§4.0a・`p42_*` §1〜§3）。枠連払戻・枠連オッズはいずれも DB 上 **`quinella_bracket`**。
2. ~~**T2-2 契約**~~: **型・列挙・見送りコード・評価突合せまで実装済み**（`BetType=frame_quinella`・`FRAME_QUINELLA_EV_BELOW_THRESHOLD`・`prediction_evaluation_service` の `quinella_bracket` 分離・`api-and-data-contract.md`）。~~**`w_frame_quinella` 本番採用**~~: **2026-04-11** `best_portfolio_config.toml` 反映済み。
3. ~~**T2-3 推論・校正**~~: **完了**（2026-04-11 正本整理）。**`portfolio_simulator` の枠連候補**・**`load_quinella_bracket_odds`**・**`simulate_window(..., quinella_bracket_odds=...)`**・週次 **`load_quinella_bracket_odds_for_prediction_dataframe`**・オフライン **`load_quinella_bracket_odds_for_prediction_csvs`** 経由の `simulate_windows` 連携まで実装済み。欠損ペアは単勝由来近似にフォールバックする。~~**任意拡張（枠連専用 Isotonic）**~~: **P4-2 では閉鎖** — 枠連 EV は **`predict_quinella_*` フォールバック**で生成済み（`bet_type_calibrator.py` / `portfolio_simulator`）。週次 `train_all` への枠連専用分岐は**将来研究**とする。
4. ~~**T2-4 最適化設計**~~: **完了** — ~~**§4.1・§6.3 を実装整合**~~（2026-04-10）。~~**`bet_recommendation_score`（API 総合スコア）**~~: **完了**（2026-04-11・`prediction_service._compute_bet_recommendation_rating`・`api-and-data-contract.md` §5.7・`optimization-design.md` §4.1）。~~**T2-4b（オフライン 8 券種対称のコア）**~~: **完了**（2026-04-11・`portfolio_optimizer`・`portfolio_repro_runner`・`tests/unit/test_portfolio_optimizer_t2_4b.py`）。~~**T2-4b（正本 spec 用語）**~~: **主要完了**（2026-04-11・§4.0a 参照）。
5. ~~**T2-5 バックテスト・決済（コア）**~~: **完了**（2026-04-11）。**`load_quinella_bracket_payouts`**・単体レース実験の **`quinella_bracket`** 補助 CSV 説明は実装済み（`p42_*` §3.3）。~~**任意の残り（M3 データセット枠連列）**~~: **P4-2 では閉鎖**（§4.2 項目 3 と同旨。`build_m3_calibration_dataset` は馬番ペア前提のままとし、枠連は §3 の推論経路で扱う）。
6. ~~**T2-6 採用ゲート（ラベル・文書同期）**~~: **完了**（2026-04-11）。`strategy-and-roadmap.md` の North Star・採用ゲートを **8 `BetType`・本番枠連重みあり**に同期済みである。~~**T2-6b（ゲート数値）**~~: **完了**（2026-04-11）— 当面 **`-0.20` / `-0.30`** 維持と、変更時の合議・spec 同期手順を [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) に固定した。
7. ~~**T2-7 証跡**~~: **完了**（2026-04-11）— 個票ファイルは**不要**とし、**`results-history.md` §6.3** と週次 **`metrics_by_bet_type.frame_quinella`**・**§3.6 多週 shadow** を正本とする（[`p42_t2_7_frame_quinella_monitoring_closure_20260411.md`](../analysis/evidence/p42_t2_7_frame_quinella_monitoring_closure_20260411.md)）。

### 4.3 P4-2 トラック完了（2026-04-11）

- **完了定義**: §4.2 の **T2-1〜T2-7** および **T2-6b**（ゲート数値の運用手順正本化）を満たした状態をもって **P4-2 トラック完了**とする。
- **スコープ外（既に閉鎖済み）**: 枠連専用 `train_all` / M3 データセット拡張は §4.2 項目 3・5 のとおり **P4-2 では扱わない**。

### 4.4 8券種の主力選定・二層運用プロトコル（運用拡張）

**位置づけ**: API/契約/最適化の **8 券種対称設計は維持**しつつ、運用上は v2.1 主軸4券（`exacta` / `show` / `trio` / `wide` 。証跡 [`p42` §5.1.2](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) ）と**非主軸4券**（`win` / `quinella` / `frame_quinella` / `trifecta` ）の二層に、TOML 上の**生`w` 合計**比（主軸4券の和 : 非主軸4券の和）を **0.7 : 0.3**（2026-04-26 合議）とする方針。詳細は**§4.4.3** 。

**証跡上の合議・数値正本**: T2-8v2 の券種合議および L2a の数値・ゲートは、上記 `p42` 証跡の **§5.1.2** を正とする（同証跡 §5.1 の v2.0 表は履歴対照のみである）。

**推奨可決（2026-04-28）**: 本節と `p42` **§5.1.2** ・**§5.3** ・`strategy-and-roadmap.md`（二層運用 v2.1）・`execution-backlog` T2-8v2 を**横断突合**し、合議内容の**食い違いは認められない**。**推奨案として可決**する（記録の正本は `p42` **§5** 冒頭）。

**狙い**: 全券種混在での解釈ノイズを抑え、券種昇降格を再現可能な定量判定に固定すること。

#### 4.4.1 判定単位と入力

- **評価単位**: `PredictionTicket.bet_type`（8 値）
- **L1 入力（執行非依存）**: 券種候補の母集団（`ev_adj` 等を含む候補行。抽出方法は T2-8v2 正本に従う）
- **L2 入力（執行依存）**: `portfolio_bets.csv`（`race_id`, `bet_amount`, `profit`, `is_hit`, `bet_type`）
- **補助入力**: `race_decision.csv`（`allocation_zero` 等） / `portfolio_metrics.csv` / `run_meta.json`
- **比較窓**: `early/late`（既定 split）に加え、必要時は月次または四半期を併記する

#### 4.4.1a 層分離（L1 / L2）

- **L1（価値推定）**: 予算・MILP 採択前の候補母集団で、券種の相対比較を行う
- **L2（執行）**: 予算制約と MILP 選抜を通した約定母集団で、実現性能を行う
- **禁止**: L2 の `allocation_zero` 等の失敗を、単独で L1 の優劣の根拠にしない

#### 4.4.2 券種別指標と採用ゲート

##### 4.4.2.1 L1（候補母集団）

券種 `b` について、少なくとも次を出す（詳細手順: [`p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md)）。

- `n_candidates_b`
- `ev_adj` の分位点（P10, P50, P90 など）
- `n_races_with_candidates_b`

**ゲート例（仮。合議で固定）**

1. 候補母数の枯渇ではない（`n_races_with_candidates` が小さすぎない）
2. 価値分布が極端に悪い券種を除外候補へ送る

##### 4.4.2.2 L2（約定母集団）

券種 `b` ごとに次を算出し、L2 判定を行う（v1 と同系統。ただし L2a/L2b/L2c の**感度表**必須）。

- `roi_on_stake_b = sum(profit_b) / sum(bet_amount_b)`
- `hit_rate_b = sum(is_hit_b) / n_bets_b`
- `n_bets_b`（最低母数）
- `max_drawdown_b`
- `roi_slippage_3pct_b`（3% スリッページ条件）

**採用ゲート（L2 初版）**:

1. **母数ゲート**: `n_bets_b >= N_min`（既定 400、運用で合議変更）
2. **収益ゲート**: `roi_on_stake_b >= 1.00` かつ `roi_slippage_3pct_b >= 1.00`
3. **安定ゲート**: `early/late` の双方で ROI の符号が同一、かつ片側崩壊（極端 DD）なし

> 注記: しきい値は初期値であり、変更時は `strategy-and-roadmap.md` の正本同期ルールに従うこと。

#### 4.4.3 二層ウェイト配分と昇降格

- v2.1: TOML 上の生`w` において、主軸4券（`exacta` / `show` / `trio` / `wide` ）の和と、非主軸4券（`win` / `quinella` / `frame_quinella` / `trifecta` ）の和の比を 0.7 : 0.3（2026-04-26 合議）とする。`_normalize_weights` 適用後、8 券の生`w` の和は 1 に正規化され、0.7/0.3 という数が正規化後の層分比と厳密一致するとは限らない。TOML 作成では層別和比 0.7:0.3 を満足するよう調整し、`p42` 証跡と併照する。
- v1 仮置の層比（0.80〜0.90 / 0.10〜0.20）は、v2.1 上記 0.7:0.3 方針へ段階的に置き換える（履歴併記可）。
- 主軸4票内・非主軸4票内の券別内分比は、KPI・L1/L2・`p42` を併照のうえ合議する。
- 昇格条件: 非主軸券が連続評価2回で主軸下位を上回る（収益・安定ゲート双方）
- 降格条件: 主軸券が連続評価2回で収益ゲート未達、または DD 劣化が継続
- 据え置き条件: 優位差なし（統計的有意差なし、または母数不足）

#### 4.4.6 Doctrine P4 Optuna penalty と v2.1 整合（Plan §5.4.3）

`doctrine_penalty`（α 段階）が Firm（α≥0.10）以上に昇格する際は、本節 v2.1 二層（主軸4:非主軸4 = **0.7:0.3**）および `DOCTRINE_BOUNDS` 券種上下限との**矛盾有無**を合議で確認する。

| 段階           | 手順                                                                                                                               |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Soft（α=0.05） | Gate 1 で見送り確定（2026-05-25）。現行 v2.1 と矛盾なし                                                                            |
| Firm / Hard    | 新 Optuna 最良解が v2.1 層比を崩す場合、(a) penalty 境界調整 (b) v2.1 改訂合議 (c) α を Firm に留める のいずれかを evidence に記録 |
| ロールバック   | ROI 劣化時は Hard→Firm→Soft→0（`operations-guide.md` §5.8）                                                                        |

正本 penalty 式: [`optimization-design.md`](optimization-design.md) §10.4。

#### 4.4.4 実行タスク（T2-8）

**T2-8v1（執行中心・2026-04-26 実施）**

**進捗**: **T2-8a〜T2-8g まで一連の作業を実施**し、仮想予算/重み配分の影響（`allocation_zero` 等）が混ざりうることを記録した。証跡: [`p42_t2_8_primary_bet_type_selection_20260426.md`](../analysis/evidence/p42_t2_8_primary_bet_type_selection_20260426.md)。

1. ~~**T2-8a データ固定**~~: **完了（v1）** — `p44_proxy_split20250401` の 5 条件（baseline / drop / c01 / c02 / c03）を固定
2. ~~**T2-8b KPI 集計**~~: **完了（v1）** — 券種別 `portfolio_bets` 集計
3. ~~**T2-8c 判定表作成**~~: **完了（v1 初回）** — 観測 3 券種中心の整理
4. ~~**T2-8d ウェイト案**~~: **完了（v1 暫定）** — `exacta` 主力 0.82 案など（同証跡）
5. ~~**T2-8e 昇降格ルール正本化**~~: **完了（v1 初版）** — 4 週再評価・連続 2 回（同証跡）
6. ~~**T2-8f 比較 run**~~: **完了（v1）** — 暫定ウェイトの追試（同証跡 §11）
7. ~~**T2-8g 原因分解**~~: **完了（v1）** — `race_decision` ベースの `allocation_zero` 比較（同証跡 §12）

**T2-8v2（L1/L2 分離・本番品質向け再実施）**

**正本**: [`p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md)

1. ~~**T2-8h L1 抽出基盤**~~: **完了（v2.0）** — `scripts/run_t2_8_l1_candidate_summary.py` を追加（候補構築は `portfolio_simulator` と同系統）
2. ~~**T2-8i L1 集計の実走**~~: **完了（v2.0・主軸 1 本）** — c02 `predictions.csv` × `best_portfolio_config.toml`（証跡 v2 §8）
3. ~~**T2-8j L2 感度表**~~: **完了（v2.0・L2a/L2b）** — 同一 `predictions.csv`・`split-date=2025-04-01` で併記。**L1 厳密整合**の L2a 正本は `p44_t2_8v2_l1l2_aligned_20260426`（証跡 v2 **§1.3・§9**）。旧 `p44_proxy_split20250401/stage2_c02` は枠番未付帯の**履歴**とし、L2b は `p44_proxy_split20250401_weightpilot/stage2_c02`
4. ~~**T2-8k 合議**~~: **完了（v2.0）** — v2 判定表・v1 との一文差分を証跡 **§5.1** に確定
5. ~~**T2-8k 改**~~: **候補表 完了** — 予算正本 5k/18 万 L2a **単一**の券種KPI 表。証跡 **§5.1.2**（v2.1 主軸4券: 核3 `exacta` / `show` / `trio` ＋第4 `wide` 。TOML 直結は §5.2 どおり**未**）
6. ~~**T2-8l 仕様同期**~~: **完了（v2.0・反映なし）** — 証跡 **§5.2**（保留券種は L2c・候補空は調査優先）。§5.1.2 追補後**も** 即差分**な**し
7. **v2.1 残り / L2c**: 実装・本番 TOML 掲載・P44 感度再出し（p42 **§7.1a**）・`odds_adj/raw` **代理**（§5.1.3）まで**実施済** (2026-04-26) 。**券別厳密**`roi_slippage_3pct` は `portfolio_simulator._settle_tickets` の `payout_slip_3pct` / `profit_slip_3pct` および `t2_8_l2a_bet_kpi` / `aggregate_t2_8_l2a_bet_type_kpis.py` で**実装済**（2026-04-26）。**証跡表の再数値固定**は p42 **§5.1.2** 表と **CI 凍結入力**（`tests/fixtures/t2_8_l2a/*.csv.gz`・`task t2-8-l2a-gate-check-ci`）で**同期**（**2026-04-28** 再更新: 生 `w_trifecta=0.02` 等・p42 **§9.4.2 (7)** ）。**L2c 円**（`[milp_min_spend_jpy_by_bet_type]` の **`show`/`wide` 各 200 円**・hard）は **2026-04-29** に**維持で合議確定**（p42 **§7.1a** ）。**次回の額・モード変更**は **T2-8f の 4 週目安**の L2a 定期再評価の枠で行い、そのときは **gzip 差し替え**と **`t2-8-l2a-gate-check-ci`** を**必ず**回す。**L2c0 対照**は本番 TOML を触らず `run_p44_portfolio_from_predictions.py` の **`--clear-milp-min-spend`**（p42 **§7.1a** 手順1）で再出しできる。**5k/18 万**正本 `portfolio_bets` の **MD5 一致**再現と、生 `w_trifecta` 引上げ**後**の L2c0 数値対照は p42 **§7.1b**（**2026-04-29** 同定）を参照

**補足（2026-04-26）**: v1 で観測した `allocation_zero` 拡散は、**L2 制約（特に券種予算）**の影響が大きい。v2 では L1/L2 の結論の混在を防ぐ。契約改定の要否は v2 合議後に再判定する。

**補足（2026-04-27）**: 予算正本 5k/18 万 L2a で `trifecta` のみ `portfolio_bets` が **0 行**となる**主因**は、生 `w_trifecta` が小さく `int(max_bet_per_race * w)` が **100 円未満**となり、ポートフォリオ MILP（`milp_selector._solve_milp_dataframe`）の **100 円単位**制約下で**執行不能**になることである。L1 上は候補が存在する（`p42` **§8.2**・**§9.4.2**）。**合議外**の改修案は生 `w_trifecta` の引上げまたは購入単位・定式の見直しであり、`[milp_min_spend_jpy_by_bet_type]`（**下限**）だけでは当該事象を解消できない（同 **§9.4.2**）。**補足（2026-04-28）**: 合議可決に基づき**本番 TOML**（生 `w_trifecta=0.02` 等）と P44 正本**再**実走で **約**定>0 を**実現**（`p42` **§9.4.2 (7)** ）。

#### 4.4.5 完了定義

- L1（候補母集団）の券種比較表が証跡に固定されていること
- L2（約定母集団）の券種比較表が、**少なくとも L2a/L2b** の感度表として証跡に固定されていること
- 8 券種の**最終**判定表（採用/保留/除外）が、L1/L2 の整合を説明可能な形で固定されていること
- 次回再評価日と昇降格ルールが `execution-backlog.md` に記録されていること
- 本番反映が必要な場合は、`best_portfolio_config.toml` 等の**反映可能な**提案（差分方針）が提示されていること

---

## 5. トラック 3（P4-3）: 再学習プロトコル明確化とバッチ化

### 5.1 背景と現状差分

- 要素は `operations-guide.md` §5.1（Stage1 再生成・校正・デプロイ・キャッシュ破棄）および `strategy-and-roadmap.md` トラック A〜D に分散している。
- **モデル更新時に「何をどの順で実行し、どのファイルが正本か」**が一文で追えないと迷いが生じる。単一エントリポイント（ラッパー）は **T3-2** で当面見送りであるが、**失敗時の再開**は **T3-3** の先頭ログと **§5.0.4** のトレース手順で支援する。

### 5.2 再学習プロトコル（R0〜R5）

**チェックリストの正本は `docs/guide/operations-guide.md` §5.0** に昇格済み（P4-3 / **T3-1 完了**）。下表は概要の転記であり、コマンド例・注意の更新は §5.0 に従うこと。

| 段  | 内容                                                                                                   | 主成果物                                | リーク・整合注意                                                                   |
| --- | ------------------------------------------------------------------------------------------------------ | --------------------------------------- | ---------------------------------------------------------------------------------- |
| R0  | 前提: `period.test_end`・`predictions.csv` キー・確定オッズ CSV の版を固定                             | TOML・パス一覧                          | `export-confirmed-odds-for-predictions --strict`                                   |
| R1  | Stage1: `profitability_runner`（walk-forward・TE fold 内のみ）                                         | `predictions.csv`, `stage1_*`           | オッズは t6 正本                                                                   |
| R2  | メタ入力: `build_meta_dataset`                                                                         | メタ CSV, `confirmed_missing=0`         | R1 の `predictions` と同一キー集合                                                 |
| R3  | メタ学習: `meta_model_run` / optimizer                                                                 | `run_meta.json`, `predictions_meta.csv` | 第1段列との整合                                                                    |
| R4  | 週次系: `run_weekly_pipeline`（校正再フィット含む）                                                    | `mvp_weekly/*.json` 等                  | primary/shadow 設定の明示                                                          |
| R5  | デプロイ: `VANGUARD_MODELS_DIR` 同期（`stage1_*`・**`meta_*`**）・**API 再起動またはキャッシュ無効化** | 稼働確認                                | §5.1.1・§5.1.3。`inference_engine` と **`meta_inference_engine`** のキャッシュ破棄 |

### 5.3 タスク一覧

1. ~~**T3-1 フロー図**~~: **完了**（`operations-guide.md` §5.0.1〜5.0.2）。
2. ~~**T3-2 単一ラッパー案**~~: **決定済み** — **`analysis:retrain-stack` は当面追加しない**。理由・将来引数案は **§5.0.3** を参照する。
3. ~~**T3-3 冪等性**~~: **完了**（2026-04-11）。R1 `profitability_runner.run`・R2 `build_meta_dataset.main`・R3 `meta_model_runner.run`・R4 `run_weekly_pipeline.main` の**先頭**に、段 ID（`phase`）と主要入出力パスを structlog で出力する。
4. ~~**T3-4 版管理**~~: **完了**（2026-04-11）。トレース手順と Run ディレクトリ規約は **`operations-guide.md` §5.0.4** を正本とする。
5. **T3-5 レビュー（継続義務）**: ワンショット完了型ではない。**券種・指標・停止条件・ポートフォリオ重み**に触れる変更のたびに `strategy-and-roadmap.md` の**正本同期ルール**に従い、関連 spec（`api-and-data-contract.md`・`optimization-design.md` 等）を同時更新する。チェック項目の一覧索引は [`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §3 を参照する。

### 5.4 P4-3 トラック完了（2026-04-11）

- **完了定義**: **T3-1**（§5.0 チェックリスト）・**T3-2**（ラッパー見送りの決定と §5.0.3 記録）・**T3-3**（先頭 structlog）・**T3-4**（§5.0.4 版管理）が揃った状態をもって **P4-3 トラック完了**とする。
- **T3-5** は P4-3 の「未完了タスク」ではなく、**M6 横断のドキュメント継続義務**である。以後も §5.3 のとおり変更時に正本を同期する。

### 5.5 追補: Meta live 推論（リアルタイム経路・2026-05-26）

#### 5.5.1 背景

週次パイプラインは **Stage1 → Meta → Portfolio** である一方、リアルタイム API 経路は長期間 **Stage1 のみ** で Portfolio に渡しており、採用ゲート正本（`predictions_meta.csv`）と PRO 当日正本（`POST /api/races/{race_id}/predict`）の数値乖離の主因であった。予測正本の二層整理と UI 可視化は `operations-guide.md` §5.0・`webui-guide.md` §3.2.1 を正本とする。

#### 5.5.2 実装状態（完了）

| 要素                 | 正本                                                                                    |
| -------------------- | --------------------------------------------------------------------------------------- |
| Meta live 推論       | `src/vanguard/services/meta_inference_engine.py`・`meta_live_features.py`               |
| 派生特徴量           | `src/vanguard/analysis/meta_feature_derivation.py`                                      |
| R3 完了時デプロイ    | `meta_deployment.persist_meta_deployment_artifacts` → `VANGUARD_MODELS_DIR` の `meta_*` |
| リアルタイム配線     | `prediction_service._build_realtime_candidates`（Stage1 後に Meta 調整を試行）          |
| 推論バンドル契約     | `system-design.md` §9.3                                                                 |
| API 内部パイプライン | `api-and-data-contract.md` §6.2                                                         |

**後方互換**: `meta_model.joblib` / `meta_feature_columns.json` / `meta_feature_fill_values.json` のいずれかが無い場合、Meta live はスキップされ Stage1 のみで続行する。

#### 5.5.3 継続運用

- R3 再実行または Meta 更新後は R5 で **`meta_*` を `stage1_*` とセットで同期**し、API を再起動する（`operations-guide.md` §5.1.1）。
- Stage1/Meta 更新後および新週 P0 完了後は **`analysis:audit-prediction-source-divergence`** でリアルタイムとパイプライン CSV の乖離を記録する（`operations-guide.md` §5.2.2・`execution-backlog.md` 実行コマンド表）。
- パイプライン CSV 経路（API 候補 · 週次 sim / Gate）は **`pred_proba_deploy` を優先**し、欠損時のみ **`pred_proba`（Stage1 OOF）** へフォールバックする（`VANGUARD_PIPELINE_USE_DEPLOY_PROBA` · `VANGUARD_WEEKLY_USE_DEPLOY_PROBA` · 既定 `1`）。Meta R3 学習入力は **OOF のみ**。DL-C1 正本: [`pipeline_stage1_deploy_rescore_entry_20260613.md`](../analysis/evidence/pipeline_stage1_deploy_rescore_entry_20260613.md) §18。**完全一致は設計上保証しない**（τ/t6 · 特徴量経路の差）。

---

## 6. トラック 4（P4-4）: テキスト特徴量の列単位採否

### 6.1 背景と意図

- **「独立」の意味**: 統計的な列間独立の仮定ではなく、**有効・無効の判断単位を「テキスト関連のグループ一括」から「列（特徴）ごと」へ下げる**ことである。
- 現状: `get_feature_columns()` の `include_structured_comment` / `include_structured_comment_split` や `structured_comment_ablation` で **グループ単位**のオンオフが中心。
- ゴール: `sc_*` / `ta_*` / `kb_*` / `nk_*` 等を、**可能な限り 1 列ずつ** walk-forward 等のプロトコル上で採否できるようにする（組み合わせ爆発は短リスト・段階探索で制御する）。

### 6.2 タスク一覧

1. ~~**T4-1 列棚卸**~~: **完了**（2026-04-11）。DB 全列は `artifacts/feature_exploration/feature_column_inventory*.csv`。**テキスト由来・学習母集団の正本**は [`p45_p44_feature_work_plan_20260407.md`](../analysis/evidence/p45_p44_feature_work_plan_20260407.md) §3（`sc_only` 時 §3.3 の **11 列**が段階 1）。コード定数は `features.py` の `_STRUCTURED_COMMENT_COLS` 等。ローダ SQL 変更時は `feature-selection-protocol.md` §2.1 の棚卸しを再実行する。
2. **T4-2 設定拡張**: **完了 (正本化済み)**。`structured_comment_keep_features` と `custom` モードの契約は `methodology-and-metrics.md` §5.3.1 を参照する。
3. ~~**T4-3 スクリプト（段階 1）**~~: **完了**（2026-04-11）。`uv run task analysis:generate-p44-structured-comment-ablation-configs` が正本（`sc_*` 単列落とし TOML・`manifest.csv`）。各 TOML に `profitability_runner` を掛ける。**役割分担**: **Stage1 列単位 ablation**は本ジェネレータ＋`profitability_runner`。**メタ入力の単列探索**は `docs/guide/execution-backlog.md` 索引の `screening_meta_single_columns.py`（T67 メタ TOML 前提）を正とする。
4. ~~**T4-4 探索順序**~~: **完了** — `methodology-and-metrics.md` **§5.3.2**。
5. ~~**T4-5 解釈注意**~~: **完了** — 証跡テンプレ [`p44_t4_ablation_screening_template_20260410.md`](../analysis/evidence/p44_t4_ablation_screening_template_20260410.md)・**§5.3.3**。
6. ~~**T4-6 受入**~~: **完了** — `methodology-and-metrics.md` **§5.3.4**（§3.1・§5.1 との整合）。

### 6.3 P4-4 トラック完了（2026-04-11）

- **完了定義**: §6.2 の **T4-1〜T4-6** を満たした状態をもって **P4-4 トラック完了**とする（列単位 ablation の**手順・ジェネレータ・受入規約**の正本化まで。全単列の実走採否は DB 要の**継続実験**とし、インフラ完了と切り離す）。**11 本 TOML の `load_config` 妥当性**は CI（`test_p45_profitability_toml_load.py`）で担保する（[`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §4）。
- **単列 11 本の実走記録（任意の継続実験の一環）**: **2026-04-10** に `profitability_runner` を完走し、数値サマリを [`p44_sc_ablation_profitability_full_run_20260410.md`](../analysis/evidence/p44_sc_ablation_profitability_full_run_20260410.md) に集約した（本番採否は §5.3.4・段階 2 を経ること）。
- **本番近似メタ鎖（段階 1b）**: **2026-04-10** に `analysis:p44-ablation-meta-chain -- --fair-compare` を完走。集約は [`p44_sc_ablation_meta_proximate_20260411.md`](../analysis/evidence/p44_sc_ablation_meta_proximate_20260411.md)（`methodology-and-metrics.md` §5.3.2）。
- **段階 2・baseline fair メタ・ポートフォリオ プロキシ（継続実験の記録）**: **2026-04-10〜11** に固定 3 組の `profitability_runner`、メタ鎖（`--include-baseline --fair-compare`）、代表 3 条件の `analysis:p44-portfolio-from-predictions` を実施。集約は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)。**`min_bets=150` 維持時の Stage1 再現 TOML 正本**は **`configs/backtest/p44_stage2_high_n_cell/`**（`methodology-and-metrics.md` §5.3.2・§5.3.4 項 5）。
- **根拠の要約**: [`p44_p45_p4_track_closure_20260411.md`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md) §2。
- **2026-04-19 c02 ベースの追加探索**: 本番 c02（9 sc 列）から (A) `sc_equipment_change` を追加で落とす、(B) `include_prev_k_pilot = true` の 2 変更を検証。いずれも **logloss は不変**（0.2056〜0.2057）だが **ROI は −8〜10pp の劣化**であった。段階 1（`sc_only`）で有望だった変更が **c02 の列組み合わせでは逆効果**であり、列間相互作用の大きさを示した。**現行 c02 が最適**であり、列構成は当面維持が妥当。証跡: [`feature_exploration_c02_20260419.md`](../analysis/evidence/feature_exploration_c02_20260419.md)。**残タスク（任意）**: 異なる列の組み合わせ落とし・非 sc 系新特徴・expanded/odds 格子の再検証は、新仮説が立った場合に着手する。

---

## 7. トラック 5（P4-5）: 特徴量選択の全面見直し（Stage1 + メタ）

### 7.1 背景と意図

- **スコープ**: 第1段（`get_feature_columns` / `build_features` / Walk-Forward）と第2段（メタ入力 CSV・`[feature_control]`）の**両方**で、採否と縮約を再整理する。
- **本番整合**: ベースラインは現行 `profitability_runner` 本番 TOML（`[run]` / `[model]`）と一致させ、**オッズ特徴の on/off** および **`include_expanded` の再検証**を必須格子とする（詳細は `docs/spec/feature-selection-protocol.md`）。
- **P4-4 との関係**: テキスト由来列は列単位プロトコル（§6）へ移行する。**非テキストの格子**と **P4-4 インフラ先行**を並行させ、手戻りを減らす。

### 7.2 タスク一覧

直近キューでの **Step 4 採用（A0）** まで完了している。詳細・証跡は `docs/guide/execution-backlog.md` の **P4-5 作業チェックリスト**および `docs/spec/feature-selection-protocol.md` を正本とする。

1. ~~**T5-0 DB 棚卸し (フェーズ 0)**~~: **完了**（`execution-backlog`・`p45_p44_feature_work_plan_20260407.md`・`feature-selection-protocol.md` §2.1）。
2. ~~**T5-1 正本読み合わせ**~~: **完了**（[`p45_p44_feature_work_plan_20260407.md`](../analysis/evidence/p45_p44_feature_work_plan_20260407.md) §1）。
3. ~~**T5-2 ベースライン固定**~~: **完了**（同ファイル §2）。
4. ~~**T5-3 格子 Stage1**~~: **完了**（4 セル + prev_k、`p45_stage1_grid_results_20260408.md`・`p45_stage1_grid_and_prev_k_runbook.md`）。
5. ~~**T5-4 メタ鎖**~~: **完了**（`p45_run_step3_meta_chain` / `artifacts/meta_model/p45_chain/`）。
6. ~~**T5-5 採否ルール適用**~~: **完了**（**A0** 採用確定、`p45_step4_adoption_checklist.md`・`p45_t5_metrics_20260408.md`）。
7. ~~**T5-6 実装・doc 同期**~~: **完了**（`p45_step4_adoption_checklist.md` §3・`methodology-and-metrics.md` §4.3）。
8. ~~**T5-7 週次監査**~~: **完了**（2026-04-10）— 本番 primary の **`[data] input_path`** を P45 A0 メタ CSV に差し替え、`meta_model_runner` 再実行・前後比較を [`p45_a0_section34_progress_20260410.md`](../analysis/evidence/p45_a0_section34_progress_20260410.md) **§H.1** に記録（`execution-backlog.md`）。
9. ~~**T5-8 メタ主レーン（件数ゲート・任意）**~~: **手続・位置づけ完了**（2026-04-10）。ゲート記録は `uv run task analysis:p45-meta-main-lane-gate` → `artifacts/p45_runs/p45_meta_main_lane_gate.json`（当時 `n_eligible=0`・`feature_control_match=True`）。**Step 4（M3）では主レーン ROI 同定を必須としない**・**P4-5 トラック完了条件に含めない**方針は変更なし（`p45_t5_task_queue_20260409.md` §3.3）。詳細・任意研究の扱いは [`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §1。

### 7.3 P4-5 トラック完了（2026-04-11）

- **完了定義**: §7.2 の **T5-0〜T5-7** を満たした状態をもって **P4-5 トラック完了**とする。**T5-8** は **完了条件に含めない**が、**ゲート記録手続と M3 位置づけ**は項 9 および [`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §1 で固定済みである。
- **根拠の要約**: [`p44_p45_p4_track_closure_20260411.md`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md) §3。

---

## 8. トラック 6（P5-1）: 異種モデルアンサンブル

### 8.1 背景と動機

**2026-04-19** の脚数切り分け実験で、LGBM / CatBoost / XGBoost の 3 種 GBDT は **`mean_logloss_calibrated` が 0.2055〜0.2057 で横並び**であり、脚数・重み・列セットを変えても予測精度が改善しないことが確定した（[`ensemble_leg_isolation_plan_20260419.md`](../analysis/evidence/ensemble_leg_isolation_plan_20260419.md) §9–§10）。

原因は **同じ勾配ブースティング決定木（GBDT）族のため帰納バイアスが同一であり、同じ方向に間違える**ことで多様性が生まれないためである。P4-1 の GBDT アンサンブルは**棚上げ**とする。

次の研究として、**異なる学習パラダイム**のモデルを Layer 1 に加え、OOF スタッキングで統合する方式を探索する。

### 8.2 設計（Layer 1 + Layer 2）

**Layer 1（多様性確保）**:

| モデル                         | 帰納バイアス             | ライブラリ   | 多様性（vs LGBM）                |
| ------------------------------ | ------------------------ | ------------ | -------------------------------- |
| **LightGBM**（既存・主力）     | ブースティング木         | lightgbm     | ベースライン                     |
| **Ridge / LogisticRegression** | 線形                     | scikit-learn | 高                               |
| **ExtraTrees**                 | バギング木               | scikit-learn | 中〜高                           |
| **MLP**（PyTorch）             | ニューラル               | torch        | 最高                             |
| **FT-Transformer**（簡略脚）   | Attention + 列間相互作用 | torch        | 高（MLP と異なる帰納バイアス）   |
| **NODE-lite (`node`)**         | ソフト浅い木アンサンブル | torch        | 高（MLP/線形とは異なる routing） |
| **TabNet-lite (`tabnet`)**     | 逐次特徴注意 + 段階変換  | torch        | 高（特徴選択風の帰納バイアス）   |

**Layer 2（メタ学習器）**: LogisticRegression（既存の OOF スタッキング実装を拡張。メタに LGBM を使うと過学習しやすいため線形が安全）。

**CatBoost / XGBoost は Layer 1 から外す**（LGBM と予測相関が高すぎるため）。

### 8.3 段階的な実施計画

**実装・バックテスト成果物の整理**（異種スタックの合成方式、メタ係数 CSV、inner OOF、脚別 logloss・相関など）は **本書 §8.6** を参照する。**脚選抜・メタ正則化・ROI 比較・特徴への移行の推奨順**は同節に記載する。

#### Phase A — 基盤検証（LGBM + 線形 + バギング + MLP）

1. ~~**T6-1 相関測定**~~: **完了** — 脚切り分けスパイン A の A0/A1/A2 `predictions.csv` について Pearson/Spearman。**`pred_proba` はいずれも ρ ≳ 0.9996**。証跡: [`p51_t6_1_gbdt_leg_prediction_correlation_20260419.md`](../analysis/evidence/p51_t6_1_gbdt_leg_prediction_correlation_20260419.md)。再現: `scripts/compute_gbdt_leg_prediction_correlation.py`
2. ~~**T6-2 実装（Ridge / ExtraTrees）**~~: **`run_walk_forward`** に `_fit_diverse_oof_stack_logistic` / `_outer_diverse_probability_matrix` 経由で追加（**2026-04-19**）
3. ~~**T6-3 実装（MLP）**~~: **`_DiverseTorchMLP`**・inner/outer 学習ループを追加（Phase A 設計どおり。**2026-04-19**）
4. ~~**T6-4 実装（OOF スタッキング拡張）**~~: GBDT 用 `_fit_ensemble_oof_stack_logistic` と別系統の **`_fit_diverse_oof_stack_logistic`**（LGBM + 指定異種脚の OOF → `LogisticRegression` メタ）（**2026-04-19**）
5. ~~**T6-5 設定キー追加**~~: **`profitability_runner.ModelConfig`** に `ensemble_diverse_models` / `ensemble_diverse_stacking` / `ensemble_diverse_oof_inner_splits` / `extra_trees_params` / `mlp_params`（**2026-04-19**）。サンプル TOML: `configs/backtest/diverse_ensemble/diverse_d1_ridge_et.toml`
6. ~~**T6-6 実験**~~: **D1 / D2 / c02 異種レーンを完走**（**2026-04-19**）。要約: [`p51_sequential_d2_c02_and_config_20260419.md`](../analysis/evidence/p51_sequential_d2_c02_and_config_20260419.md)（D1 詳細は [`p51_t6_6_diverse_d1_backtest_20260419.md`](../analysis/evidence/p51_t6_6_diverse_d1_backtest_20260419.md)）。**コード**: `ensemble_diverse_meta_c` / `ensemble_diverse_ridge_c`・`SimpleImputer` 系欠損処理。
7. ~~**T6-7 証跡**~~: **完了（2026-04-19）**。脚のみ（ET）は [`p51_sequential_d2_c02_and_config_20260419.md`](../analysis/evidence/p51_sequential_d2_c02_and_config_20260419.md) §3.1。**結果**: `mean_logloss_calibrated` **0.2135**（D1 と同水準）、1×1 ROI **0.357** / `n_bets` **46**（D1 の **0.586** / **84** より悪化）→ Ridge 削除は logloss を救わず賭けプロキシを損ねる。**Phase A 本番ゲート**（§8.3 採否判断）は **logloss 改善なしのため Phase B を「主レーンに自動昇格」させない**。並行して **Phase B 研究レーン**（本番ゲート外）で続行可。
8. ~~**Phase B（研究レーン）Layer1: FT-Transformer**~~: **実装済み（2026-04-19）**。`ensemble_diverse_models` に **`ft_transformer`** を追加可能。各特徴をトークン化し `TransformerEncoder` で列間相互作用を学習（`_DiverseFtTransformer`）。**MLP 脚との併用可**。設定例: [`configs/backtest/diverse_ensemble/diverse_b1_ridge_et_mlp_ft.toml`](../../configs/backtest/diverse_ensemble/diverse_b1_ridge_et_mlp_ft.toml)、ハイパーは `[model].ft_transformer_params`。
9. ~~**Phase B Layer1: NODE-lite (`node`)**~~: **実装済み**。ソフト深さ2木のアンサンブル（`_DiverseNodeLite`）。論文 NODE（ODST+entmax）の完全版ではないが木様 routing で MLP/FT と異なるバイアス。設定例: [`configs/backtest/diverse_ensemble/diverse_b2_ridge_et_mlp_node.toml`](../../configs/backtest/diverse_ensemble/diverse_b2_ridge_et_mlp_node.toml)、`[model].node_params`。
10. ~~**Phase B Layer1: TabNet-lite (`tabnet`)**~~: **実装済み**。逐次ステップで特徴次元へのソフト注意と変換を積む `_DiverseTabNetLite`（Attentive Transformer を簡略化。**本家 TabNet の Feature Transformer / sparsemax ではない**）。設定例: [`configs/backtest/diverse_ensemble/diverse_b3_ridge_et_mlp_tabnet.toml`](../../configs/backtest/diverse_ensemble/diverse_b3_ridge_et_mlp_tabnet.toml)、`[model].tabnet_params`。
11. **T6-8 Phase B 実走（研究レーン）**: **推奨順・TOML 索引・集計表の正本**は [`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md) §5。**単系脚 b3→b2→b1 と D2 対照は完走（2026-04-19〜21）** — logloss は横ばい・いずれも FAIL。**次の詳細計画**: [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md)（§8.5）。摘要: **特徴・本番近似メタを主軸**とし P5-1 は限定実験。**ワークストリーム B1（D2 の Ridge / ExtraTrees 単脚切除）**は **2026-04-21 実走完了**（加重 logloss・ROI は D2 と同帯またはわずかに悪化、受入 FAIL）。証跡: [`p51_b1_d2_leg_removal_ablation_20260421.md`](../analysis/evidence/p51_b1_d2_leg_removal_ablation_20260421.md)。**ワークストリーム B2 の D2 部分**（`ensemble_diverse_meta_c` 0.5/0.1・b3 は T6-9 済）も **同日実走完了**。証跡: [`p51_b2_d2_meta_c_sensitivity_20260421.md`](../analysis/evidence/p51_b2_d2_meta_c_sensitivity_20260421.md)。**ワークストリーム B3**（`ensemble_diverse_ridge_c` 0.5/2.0・Phase B の `diverse_b3_*` とは別）も **同日実走完了**。証跡: [`p51_b3_d2_ridge_c_sensitivity_20260421.md`](../analysis/evidence/p51_b3_d2_ridge_c_sensitivity_20260421.md)。**任意の**全科 b4 は[`diverse_b4_ridge_et_mlp_all_phase_b.toml`](../../configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml)・計算最重・前進計画の事前ゲートあり。
12. **T6-9 b3 メタ正則化感度・診断正本化（2026-04-19 完了）**: 同一スパインで `ensemble_diverse_meta_c` を **1.0 / 0.5 / 0.1** 比較（`mean_logloss_calibrated`・折平均メタ係数・1×1 ROI・脚切除と D2 差分）。証跡: [`p51_b3_tabnet_meta_c_sensitivity_20260419.md`](../analysis/evidence/p51_b3_tabnet_meta_c_sensitivity_20260419.md)。正本 b3（`meta_c=1.0`）は現行コードで再実行し、診断成果物の参照先を `artifacts/backtest/diverse_b3_ridge_et_mlp_tabnet/20260419-144623/` に揃えた（旧タイムスタンプは診断未出力世代）。索引・次手の正本は本書 §8.6。
13. **T6-10 ペア脚スクリーニング**: 多脚スタックではメタが冗長脚を圧縮し **帰属が曖昧**になりやすいため、**`ensemble_diverse_models` を長さ 1** にした **LGBM + 単一異種脚** の Walk-Forward で周辺 logloss・inner OOF 相関・メタ係数を先に切り出す。手順・優先度・打ち切り条件・多脚へ戻す基準の正本: [`p51_pairwise_leg_screening_plan_20260422.md`](../analysis/evidence/p51_pairwise_leg_screening_plan_20260422.md)。**T6-10b（TOML）**・**T6-10c 順 1〜3（ridge / extra_trees / mlp）実走**は **2026-04-23** 完了（証跡: [`p51_t6_10_pair_leg_screening_runs_20260423.md`](../analysis/evidence/p51_t6_10_pair_leg_screening_runs_20260423.md)）。**順 4〜6（FT / NODE / TabNet ペア）は当面実走せず**（同証跡 §5）。以降はワークストリーム A（特徴・本番近似メタ）優先。

#### Phase B — NN アーキテクチャ高度化（研究レーン・本番昇格は §8.3 採否）

**位置づけ**: Phase A で logloss が伸びなかった場合でも、**Attention / ツリー型 NN など脚を増やしてメタが拾える相補性**があるかを検証する。**主レーン・\_acceptance PASS を前提としない**。

- ~~**FT-Transformer（簡略実装）**~~: **`ft_transformer` 脚**として実装済み（上記項 8）。MLP と独立した脚としてスタックに載せ、`mlp` と同時指定で組み合わせ実験が可能。
- ~~**NODE-lite (`node`)**~~: **`node` 脚**として実装済み（上記項 9）。Popov et al. の完全版ではないが浅いソフト木アンサンブルで追加の多様性を付与する。
- ~~**TabNet-lite (`tabnet`)**~~: **`tabnet` 脚**として実装済み（上記項 10）。逐次特徴注意（§8.2 表）。

#### Phase C — 時系列・構造的多様性（Phase A-B で不十分な場合）

- **GRU / LSTM**: 馬ごとの過去 N 走を系列入力し、潜在状態を特徴量として LGBM に供給。**データパイプライン（`build_backtest_dataframe`）の改修が必要**
- **Temporal Fusion Transformer**: 時系列 + 既知未来変数の分離。データ規模（14 万行）に対して容量過剰のリスクあり

#### 採否判断の基準

- **主レーンへの Phase B 載せ替え**: Phase A の T6-6 で `mean_logloss_calibrated` が改善した場合、または **研究レーン**で Phase B 脚を含んだスタックが **再現性ある形で** logloss / 戦略プロキシを改善した場合に検討する（単発の ROI ノイズは不十分）。
- **Phase B 研究レーンの実行**: 上記を満たさなくても **`ft_transformer` / `node` / `tabnet` 等はバックテスト設定だけで試せる**。本番ゲート・自動昇格とは切り離す。
- logloss が不変だが ROI が改善した場合は、3 脚実験と同じ「閾値噛み合わせ」か脚間相関の低さに起因する安定的改善かを判定する
- **何をやっても logloss が動かない場合**: モデルではなく**特徴量の問題**と判断し、新しい情報源（ペース予測・馬体重変化率等）の追加に焦点を移す

### 8.4 GBDT 族が効かなかった理由の記録

以下は本トラックの動機となった調査・実験の知見である。

1. **GBDT 族（LGBM / Cat / XGB）は同じ残差学習のため予測相関が極めて高い** → 多様性ゼロ → アンサンブル効果なし
2. **効果的なアンサンブルの鍵は「帰納バイアスの異なるモデルを混ぜる」こと** — 線形（全体構造を滑らかに捉える）、バギング木（バリアンス抑制）、NN（連続的表現・高次相互作用）
3. **スタッキングのメタ学習器は線形モデルが安全** — Layer 2 に LGBM を使うと過学習リスクが高い
4. **競馬特有の考慮**: ランキング問題（`ranking_aux` 既存）、オッズという集合知の活用、時系列的なコンディション変化

### 8.5 主軸の再優先と詳細前進計画（2026-04-21）

Phase B 完走・D2 再実行（**inner OOF 脚間相関が高い**）を踏まえ、**Layer1 拡張（脚の量産）を主作業とせず**、**本番近似の特徴・メタ・`feature-selection-protocol` を主軸**、P5-1 を**仮説付きの限定実験**に留める方針を、手続・ゲート・索引付きで固定した。

**AlphaImpact ブログ照合（2026-06-19）との関係**: [`paper_benchmark_alphaimpact_blog_2017_20260619.md`](../analysis/evidence/paper_benchmark_alphaimpact_blog_2017_20260619.md) §J にて、ブログ NN 系列（AI-NN）の再優先度を **P2 以下 · 本トラック参照のみ** に固定した。PageRank / NMF の Layer1 ablation も FAIL 完走 — **P5-1 から NN 脚の新規起票は不要**。

- **正本（詳細）**: [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md)（ワークストリーム A/B/C、やること・やらないこと、 b4 事前ゲート、マイルストーン）
- **補助**: 本書 §8.6（診断ガイド・脚・メタ・特徴の推奨順）
- **ペア脚（LGBM + 単一異種）スクリーニング**: §8.3 項 13（T6-10）・[`p51_pairwise_leg_screening_plan_20260422.md`](../analysis/evidence/p51_pairwise_leg_screening_plan_20260422.md)
- **ワークストリーム A（オフライン・2026-04-26）**: Layer1 純粋レーンで仮説 5/1/3 を反映、`include_optional_joins` 切り離し、フル期間 R1 再採。経路正本: [`a2_optional_joins_and_missing_cols_trace_20260424.md`](../analysis/evidence/a2_optional_joins_and_missing_cols_trace_20260424.md)。個別仮説: `a2_hypothesis{1,3,5}_*_20260424.md`。オペ証跡: [`p51_workstream_a_ops_rerun_20260423.md`](../analysis/evidence/p51_workstream_a_ops_rerun_20260423.md) §3.4.2。前走スカラー ON の R1・メタ鎖: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md)。採否: 同 **§8.5**。**研究仮説 H1〜H34**: [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) を正本とする。**次手**: **P0 最優先**。**P0 待機中**は [`execution-backlog.md`](../guide/execution-backlog.md) **「P0 以外の前進キュー」**。
- **P0 以外前進キュー（棚卸し・2026-04-26）**: 上記 A2 の **§8.1 既定プール〜H34**までを [`execution-backlog.md`](../guide/execution-backlog.md) に **完了状態**で記録。仕様横断リンク（本節・§8 項 5・§6.15・§3.4.4・§8 索引）は **H1〜H34** で整合。**次バッチの目安順**は同書 **「P0 以外タスク（本書全体・推奨着手順）」**。

### 8.6 異種スタック（P5-1）診断ガイド

本節は旧 `diverse-ensemble-diagnostics.md` を統合したものである。`ensemble_diverse_stacking=true` と `ensemble_diverse_models` を使った Walk-Forward / `profitability_runner` の成果物の読み方と、実装の要点の整理。**本番ゲート PASS を前提としない研究レーン**の前提で記す。Phase B 実走順・索引は [`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md)。

#### 8.6.1 実装の要点（合成・前処理）

**GBDT アンサンブルと異種スタックは別系統**:

| 設定                                           | 合成の仕方                                                                                                        |
| ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `ensemble=true`、`ensemble_oof_stacking=false` | **固定加重ブレンド**（`ensemble_lgbm_weight` 等）                                                                 |
| `ensemble=true`、`ensemble_oof_stacking=true`  | **日付ブロック inner OOF** → **`LogisticRegression` メタ**                                                        |
| `ensemble_diverse_stacking=true`（異種）       | **常に** inner OOF → **`LogisticRegression` メタ**（`C=ensemble_diverse_meta_c`）。`ensemble=true` と同時指定不可 |

- **メタ学習器**: `LogisticRegression`（`solver=lbfgs`, L2 正則化）。校正はメタ出力のあと。
- **列セット**: TE 済み `all_feature_cols` は共通。Ridge/MLP/FT/NODE/TabNet は `_impute_missing_as_train_mean` + 脚別 `StandardScaler`。ExtraTrees は欠損補完のみ。

#### 8.6.2 成果物一覧

出力先: `artifacts/backtest/<run.name>/<タイムスタンプ>/`

**テスト折**: `predictions.csv`（`pred_leg_<name>` 含む）、`diverse_leg_logloss_by_fold.csv`、`diverse_leg_logloss_mean.json`、`diverse_leg_roi_at_best_scenario.csv`、`report.md`。

**メタ係数**: `diverse_meta_by_fold.csv`、`diverse_meta_coef_mean.json`、`run_meta.json`。

**Inner OOF**: `diverse_inner_oof_predictions.csv`、`diverse_inner_oof_leg_correlation_{pearson,spearman}.csv`。

#### 8.6.3 指標の読み分け

| 指標               | 意味                                                                           |
| ------------------ | ------------------------------------------------------------------------------ |
| **脚別 logloss**   | テスト折の**周辺二値** logloss。最終 `pred_proba` の logloss とは別            |
| **メタ係数**       | ロジスティックの重み。`ensemble_diverse_meta_c` で変わる                       |
| **inner OOF 相関** | 多様性の目安。**0.95 付近**ならアンサンブル効果は期待しにくい                  |
| **脚別 ROI**       | 格子の最良シナリオ閾値を固定し各 `pred_leg_*` を `pred_proba` に見立てて再評価 |

#### 8.6.4 推奨する作業の優先順（研究レーン）

**第1段（脚の選抜 × メタ正則化）**: `diverse_meta_by_fold.csv` で符号安定性確認 → 脚間相関チェック → `ensemble_diverse_meta_c` を下げる or 脚を外す → `profitability_runner` 再実行。

**第2段（ROI 評価）**: 期間・特徴スパイン・`[strategy]` グリッドはベースランと同一にし、改善が単発ノイズかを見る。

**第3段（特徴・欠損・TE）**: 第1〜2段で `mean_logloss_calibrated` がベースに届かない場合、§8.3 末尾のとおり特徴側へ移る。

#### 8.6.5 Phase B・メタ `C` 感度（要約・2026-04-21）

- D2 と b3/b2/b1 を同一スパインで走らせた結果、**校正 logloss はほぼ横ばい**。**ROI はいずれもゲート FAIL**。
- TabNet 脚は `C` を小さくするほどメタ係数が 0 に近づく。
- 詳細: [`p51_b3_tabnet_meta_c_sensitivity_20260419.md`](../analysis/evidence/p51_b3_tabnet_meta_c_sensitivity_20260419.md)、[`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md) §5。
- 前進計画: [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md)。

---

## 9. 証跡と文書同期

0. **P0 以外の前進キュー**の消化順・完了記録は [`execution-backlog.md`](../guide/execution-backlog.md) **「P0 以外の前進キュー」**の **進行順チェックリスト**を正本とする（2026-04-26: 手順 1〜2 完了・3 オンデマンド待機）。**推奨着手順 1〜5** の**欠落照合**（棚卸し再実行・P3 既完・T6-10 保留・等）は同書の 2026-04-24〜2026-04-26 記録を正本とする。**次に取り得る P0 外タスクの目安順**は同書 **「P0 以外タスク（本書全体・推奨着手順）」**を参照する。
1. 各トラックで採否が決まったら `docs/analysis/evidence/` に 1 枚サマリを置き、本書の該当節にリンクを追記する。P4-5 の節目要約は `docs/spec/feature-selection-protocol.md`（全体）・§12 改訂履歴および `docs/history/results-history.md` を参照する。
2. トラック 2 で券種を増減する場合、 `strategy-and-roadmap.md` の **正本同期ルール**（券種範囲）に従い、`api-and-data-contract.md`・`optimization-design.md`・`system-design.md` を同時更新する。
3. トラック 3 の R0〜R5 は **`operations-guide.md` §5.0** へ昇格済みである。本書 §5.2 は概要転記のみとする。
4. トラック 6（P5-1）は **PyTorch 導入済み**を前提とする。異種モデルの追加に伴い `model.py` / `profitability_runner.py` の変更が発生するため、変更後は `uv run task quality` を通すこと。前進計画の正本は **§8.5** および [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md) を参照する。
