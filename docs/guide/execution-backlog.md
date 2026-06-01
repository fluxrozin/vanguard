# 実行バックログ（統合版）

## 目次

- [今週の優先タスク](#今週の優先タスク)
- [Doctrine Integration 週次キュー（W1–W4）](#doctrine-integration-週次キューw1w4)
- [実行コマンド](#実行コマンド)
- [完了条件](#完了条件)
- [残課題](#残課題)
- [過去の実施ログ・証跡リンク](#過去の実施ログ証跡リンク)

---

## 今週の優先タスク

**Doctrine Integration（2026-06-02 更新）**: **C#25 案 C** — [Prod GO 合議可決](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md) · WSL 技術確認 **完了** · NAS `.env` **未反映**（運用責任者が C25-GO-1 実施）。**DB 待ち**: **`2026w23`**。

**マルチユーザー + 自動予測（2026-05-30 更新）**: **Phase 0 Gate 0 PASS** · **Phase 5 条件付き GO** · **PLAY owner 回帰 PASS**（[batch 1–6 §2](../analysis/evidence/data_wait_batch_1_to_6_20260530.md)）。**残**: 自動予測初回 `success` / t6 retry（**開催日**）· P17 Stage 5 **4b** 本番旧 API ログ（**w23 到達後**）。正本: [`multi-user-auto-predict-plan.md`](../../work/plan/multi-user-auto-predict-plan.md) · [`operations-guide.md`](operations-guide.md) §5.9–§5.10。

**オッズ時点パイプライン（2026-05-31 合議・2026-06-01 運用締め）**: 設計正本 [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md)。**段階 0〜3（C・D2・D3）完了**。**段階 4（E）Sprint 1〜3 完了**（2026-06-01）— 研究レーンのみ・**本番 Stage1 / Meta 配線は No-Go**（[`otp_e_trajectory_sprint3_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md)）。

| ID      | 段階         | 内容                                                                                       | 完了条件（要約）                                                                                                                                                                                                   |
| ------- | ------------ | ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| OTP-C   | **C**        | 観測契約統一 — `OddsObservation` 配線（`prediction_service` → Meta live / ポートフォリオ） | **完了**（2026-05-31）                                                                                                                                                                                             |
| OTP-D2  | **D 段階 2** | τ 特徴 — `append_meta_minutes_before_features`・メタ CSV・Meta live・replay ストラット     | **完了**（2026-05-31）。ゲート: replay・分単位集計で許容範囲と判定                                                                                                                                                 |
| OTP-D3  | **D 段階 3** | Meta 再学習・本番主系化（Decision 層はスコープ外）                                         | **完了（開発ホスト）**（2026-06-01）— Run `.../20260601-015515/`・`artifacts/models/meta_*`。運用締め: [`otp_ops_recommended_sequence_20260601.md`](../analysis/evidence/otp_ops_recommended_sequence_20260601.md) |
| OTP-E   | **E 段階 4** | 軌道特徴 R&D                                                                               | **Sprint 3 完了・本番 No-Go** — [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md) · `analysis:otp-e-trajectory-sprint3`                          |
| OTP-OPS | **運用**     | 別ホスト同期・P0 w22・replay 再掲                                                          | **NAS 同期完了**（2026-06-01）。**P0 w22 完走**（2026-06-01）— [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md)                                                                         |

**証跡索引（OTP）**:

| 用途                       | パス                                                                                                                                                                                                                                                                                                               |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| D3 ゲート・§7.1 残差       | [`otp_d3_tau_phase_d_20260601.md`](../analysis/evidence/otp_d3_tau_phase_d_20260601.md)                                                                                                                                                                                                                            |
| 運用締め・完了判定         | [`otp_ops_recommended_sequence_20260601.md`](../analysis/evidence/otp_ops_recommended_sequence_20260601.md)                                                                                                                                                                                                        |
| 週次メモ（残差 R-τ-1〜5）  | `artifacts/monitoring/mvp_weekly/weekly_memo_otp_d3_known_residuals_20260601.md`                                                                                                                                                                                                                                   |
| replay 粗ストラタ          | `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_otp_d2_20260531.json`                                                                                                                                                                                                                                  |
| replay Post-D3             | `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_w19_w21_post_d3_20260601.json`                                                                                                                                                                                                                         |
| OTP-E Sprint 1             | [`otp_e_trajectory_sprint1_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint1_20260601.md)                                                                                                                                                                                                                |
| OTP-E Sprint 2 (IC w19-21) | [`otp_e_trajectory_sprint2_ic_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint2_ic_w19_w21_20260601.md) · `artifacts/monitoring/otp_e/trajectory_sprint2_ic_w19_w21.json` · 週カレンダー補足 [`otp_e_trajectory_sprint2_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint2_20260601.md) |
| OTP-E Sprint 3             | [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md) · `artifacts/monitoring/otp_e/trajectory_sprint3_w19_w21.json`                                                                                                                                 |
| OTP-E 週カレンダー         | `src/vanguard/analysis/otp_e_week_calendar.py`（Sprint 2 補助）                                                                                                                                                                                                                                                    |
| Sprint 2 holdout CSV       | `artifacts/monitoring/otp_e/_sprint2_holdout_predictions.csv`（**Git 除外**・Sprint 3 再生成可）                                                                                                                                                                                                                   |
| replay 分単位              | `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_by_minute_20260531.json`                                                                                                                                                                                                                               |
| 実装履歴                   | [`results-history.md`](../history/results-history.md) §6.24                                                                                                                                                                                                                                                        |

運用の二系統（週次 t6 vs 本番 τ）は [`operations-guide.md`](operations-guide.md) §5.0.0.4。API 契約は [`api-and-data-contract.md`](../spec/api-and-data-contract.md) §4.7.2。P0 / Doctrine データ待ちプローブ正本は `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（`uv run task analysis:probe-doctrine-forward-weeks`）。

本書は実行順と完了条件の正本とする。背景方針は `docs/guide/strategy-and-roadmap.md`、運用手順の詳細は `docs/guide/operations-guide.md` を参照すること。**Layer1 純粋レーン**（Meta/Decision 境界・`layer1_pure`・禁止列 JSON・棚卸し手順）の正本は [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md)（補助: `scripts/dump_layer1_feature_inventory.py`（`uv run task analysis:dump-layer1-feature-inventory`、`--layer1-pure` で学習列に揃える）、既定禁止リスト・テンプレ `configs/layer1_pure/banned_feature_columns*.json`、参照 TOML `configs/backtest/layer1_pure_lane_reference.toml`、Decision 行スキーマ・v0 ビルド `src/vanguard/analysis/decision_contract.py` / `decision_dataset.py`（`uv run task analysis:build-decision-dataset-schema`、`scripts/build_decision_dataset.py --predictions-path ... --output-path ... [--join-odds-snapshot t6] [--include-v0-1-extras]`）、学習スタブ `decision_stub_train.py`（`uv run task analysis:train-decision-stub -- --dataset-path ... [--feature-set v0_1]`）・LightGBM `decision_train.py`（`uv run task analysis:train-decision-lgbm -- --dataset-path ... [--feature-set v0_1]`）・Shadow スコア `decision_scorer`（`uv run task analysis:score-decision-predictions -- --predictions-path ... --model-path ... --output-path ...`））。

### メインエンジニアリング軸（Layer1 / Decision）

**ロードマップ上の現在地（2026-06-01 更新）**: 詳細は [`strategy-and-roadmap.md`](strategy-and-roadmap.md#現在地2026-06-01-更新) を正本とする。**P0-A `2026w22` 完走**（2026-06-01）。**Doctrine 層 A** — W1 `2026w23` は **DB 0 行で保留**（`w1_ready=false`）。**P17 Stage 4 リリース済**（2026-05-27）· Stage 5 観察継続中。層 B 主要 Phase は checklist §0.1 どおり **Merge GO 済**。Gate 1 正式は層 A forward 2 週 PASS 後。**次の主系は Doctrine W1 週次（w23 到達後）**。

**Layer1 / Decision 履歴（2026-04-29 以前）**: 週次 P0-A `2026w21` は **2026-05-25** 実施済（`mvp_weekly/2026w21.json`）。A2 前走 ON 研究（H1–H72）は **2026-04-29 打ち切り** — 再開は合議で明示するまで着手しない。以下の H 系列ログは **履歴参照**である。

**優先リソースの正本**は **Layer1（能力）と Decision（買い判断）の分離**（[`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md) **§1.1**）とする。着手の目安は次のとおりである。(a) 禁止 JSON の棚卸し・`layer1_pure=true` 検証ランで学習列を固定する。(b) Decision のデータ契約（§3）と実装境界を evidence に起こしてからコードへ進む。(c) Meta 入力に市場列を増やす場合は仕様 §3 と [`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) のチェックリストで合議する。**2026-04-25 前進**: (a) の **参照 TOML 相当の静的突合**（禁止 JSON ∩ 学習列インベントリ＝違反 0）を [`layer1_pure_banned_inventory_alignment_20260425.md`](../analysis/evidence/layer1_pure_banned_inventory_alignment_20260425.md) に記録。(c) の準備として同証跡と [`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) §5 を同期。Decision スキーマ CLI `analysis:build-decision-dataset-schema` を再実行し JSON 正本と一致を確認。

- **主軸の進め方（2026-04-26）**: **Layer1** — 当面の資源配分どおり、**新仮説 1 本＝証跡 1 枚**（[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.5・[`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §6）。**H26**（`ranking_aux` 0.1375）・**H27**（H20 同型 + **`roi_proxy_weight_mode=linear`**・logloss **大きく悪化**）・**H28**（同型 + **`roi_proxy_weight_mode=sqrt`**・H20 より悪化・**H27 より緩和**）・**H29**（同型 + **`calibration_method=platt`**・H20 の **`isotonic`** より校正 logloss **悪化**・`mean_logloss_calibrated≈0.2364`）・**H30**（同型 + **`calibration_method=none`**・集約は素 logloss **`mean_logloss_calibrated≈0.2299`** と一致・ROI は H20 より悪化・`decision` **FAIL**）・**H31**（同型 + **`ensemble=true`**（LGBM+CatBoost）・`mean_logloss_calibrated≈0.2317`（H20 0.2336 より改善）・ROI プロキシ `run_meta` **≈0.785** も **`min_roi` 未満**・`decision` **FAIL**）・**H32**（H31 同型 + **`ensemble_lgbm_weight=0.75`**・**≈0.2324**・H31 より logloss/ROI 悪化）・**H33**（H32 同型 + **`ensemble_lgbm_weight=0.85`**・**≈0.2298**・H31・H32 より logloss 改善・ROI **≈0.741**・`decision` **FAIL**）・**H34**（H33 同型 + **`calibration_method=none`**・**≈0.2276**・H33 より logloss 改善・ROI **≈0.714**・`decision` **FAIL**・P4-1 で **0.25 案は未採用**）まで §8.1 に記録済み。**H35**（H34 同型 + **`ensemble_include_xgboost=true`**・XGBoost 三脚・P4-1）は **2026-04-27** スモークで **`mean_logloss_calibrated≈0.2295`**（H34 **0.2276** より悪化）・ROI **`run_meta` ≈0.588**（H34 **≈0.714** より悪化）・`decision` **FAIL**を §8.1 行 30・[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.31 に記録済み。**H36**（H35 同型 + **`ranking_aux_mode=none`**）は **2026-04-28** スモークで **`mean_logloss_calibrated≈0.2310`**（H35 より悪化）・**ROI 理由列 0.560**（H35 より悪化）・`decision` **FAIL**を §8.1 行 31・同証跡 §3.32 に記録済み。**ローカル `DB_*` が `127.0.0.1` のときは `.env` の LAN が上書きされる**ため、再現時は **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD`** を前置して **`uv run task analysis:a2-h35-layer1-smoke`** / **`analysis:a2-h36-layer1-smoke`** とする。~~**次は別次元の仮説を一文で定め**…~~ — **2026-04-29 に A2 は打ち切り**（新規は上掲打ち切り項）。主系は **新週 P0**。

- **Decision / `predictions` 同梱（設計正本: [`layer1_predictions_db_columns_bundle_outline_20260424.md`](../analysis/evidence/layer1_predictions_db_columns_bundle_outline_20260424.md) §3.1）**:
  - [x] **Phase A** — 研究 Run の `predictions.csv` に `db_pre_race_odds` / `db_minutes_before_snapshot` / `db_odds_snapshot_key` を**オプトイン**同梱（`profitability_runner` 終端・学習特徴外）。**実装・列仕様・結合テストの成否**は [`phase_a_predictions_db_columns_bundle_20260425.md`](../analysis/evidence/phase_a_predictions_db_columns_bundle_20260425.md) を正本とする。**TOML 断片**（`[model]` ・既存 TOML に追記可）:

    ```toml
    [model]
    bundle_db_pre_race_odds_in_predictions = true
    # db_pre_race_odds_snapshot_key = "t6"  # 省略時は t6
    ```

  - **次（R&D）**: **`build_decision_dataset_from_predictions` が v0 列（`odds_pre_race` 等）に同梱 `db_*` を反映**（実装済）。[`phase_a_predictions_db_columns_bundle_20260425.md`](../analysis/evidence/phase_a_predictions_db_columns_bundle_20260425.md) **§3.2** に 2026-04-25 の**欠損率・短窓 profitability・スタブ比較**を採数済み。`uv run task analysis:phase-a-decision-r-d-smoke --`（`scripts/phase_a_decision_r_d_smoke.py`・`--include-v0-1-extras` ・`--lgbm-shadow` で v0 / v0.1 LGBM+`decision_scorer` まで）で同鎖を再採可。~~**先の段階**: 行スキーマ本拡張（v0.1 監査 + 対数差）~~は **オプトイン実装済**（[`layer1_decision_data_contract_outline_20260423.md`](../analysis/evidence/layer1_decision_data_contract_outline_20260423.md) 項 5 ・`build_decision_dataset` の `--include-v0-1-extras` ・`analysis:train-decision-stub` ・`analysis:train-decision-lgbm` の `--feature-set v0_1` ・スモーク `phase_a_decision_r_d_smoke --include-v0-1-extras`）。**以降**: `decision_train` の**本番パイプライン**組み込み（walk-forward・しきい値）・メタ列鎖（[`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) ゲート）。**前進（2026-04-25）**: 再現手順 **§3.3**、オフライン/Decision 周辺 **一括 pytest** `uv run task analysis:phase-a-b-research-unit-tests`、R&D スモーク E2E（DB マージ**モック**）`tests/unit/test_phase_a_decision_r_d_smoke.py`。

  - **注（2026-04-25）**: 同梱列の**列メタ 1 枚**（[`phase_a_db_pre_race_odds_column_metadata_20260425.md`](../analysis/evidence/phase_a_db_pre_race_odds_column_metadata_20260425.md)）を記録。`build_meta_dataset` は **`output_cols` ホワイトリスト**のため同梱 `db_pre_race_odds` 等は**メタ CSV に含まれない**（`profitability` → `predictions` 経路の主消費は **Decision 鎖**）。**オフライン**を主レーンとし、API / `single_race_opt` で同スキーマを**必須**とする要件は**未**（[`layer1_predictions_db_columns_bundle_outline_20260424.md`](../analysis/evidence/layer1_predictions_db_columns_bundle_outline_20260424.md) **§4 (A)〜(D)**・**§5 (G)~(J)**・`layer1-decision-layer-spec` §2.1。メタ市場列 6 項の合議は [`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) **§2 (A)~(F)**＝**本表の (A)〜(F) とは非対応**）。

- **注（2026-04-24）**: Decision 層（LightGBM・`simulate_window` のプリフィルタ引数・walk-forward 追試）の結論は [`decision_layer_shadow_evaluation_20260424.md`](../analysis/evidence/decision_layer_shadow_evaluation_20260424.md) **§8.6** に従い、**本番で `decision_score_threshold > 0` を有効化しない**（引数は将来用に温存）。**当面の資源配分の正本は Layer1**（上記 (a)・本書「P0 以外タスク」項 1 の新仮説 ablation・`feature-selection-protocol.md` §6）とする。Decision の次のコード着手は **DB 由来の発走前特徴を `predictions` 契約で同梱できる設計が固まった後**とし、合議は §3 と [`meta_market_column_boundary_20260423.md`](../analysis/evidence/meta_market_column_boundary_20260423.md) を満たすこと。

下記 **ワークストリーム A**（特徴・本番近似メタ）は **本主軸を侵害しない（リーク・目的関数の混線を増やさない）範囲**での検証・運用鎖とする。

### ワークストリーム A（特徴・本番近似メタ）— おすすめ着手順

**正本**: [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md) §8.5、[`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §10。おすすめの順序は次のとおりである。(1) 新週は本書 P0-A / P0-B.1（データ到達・`test_end`・strict 確定オッズ）を先に片付ける。(2) Stage1 またはメタ入力列を変えるときは `feature-selection-protocol.md` §8〜10 と [`p45_step4_adoption_checklist.md`](../analysis/evidence/p45_step4_adoption_checklist.md) §H を参照し、`profitability_runner` → `build_meta_dataset` → `analysis:meta-model-run` の鎖で版を揃える。(3) 列単位の本番近似 ablation が必要なら本書「詳細実験コマンド索引」の `analysis:p44-ablation-meta-chain` と [`methodology-and-metrics.md`](../spec/methodology-and-metrics.md) §5.3.2。(4) 多週 shadow は設定変更後・新週初回・調査時に限定する（`operations-guide.md` §3.6）。

- **注（待機中・2026-04-23）**: (3) のメタ鎖 fair 本走（`n_jobs=11`）・A0 同梱 12 本完走・フェーズ 0 棚卸し、および (4) **多週 shadow 軽量**（`2026w06`〜`w14`・`shadow_comparison/runs/20260423_2026w06_w14_judgment`）の記録は [`p51_workstream_a_ops_rerun_20260423.md`](../analysis/evidence/p51_workstream_a_ops_rerun_20260423.md) §3.2。次の正攻法は **(1) 新週到達後 P0**。(4) の **ゲート込み**（`--run-weekly-summary` 等）は必要時のみ `operations-guide.md` §3.6.3。
- **注（2026-04-24）**: ワークストリーム A の **Layer1 純粋レーン本番近似 DataFrame** について、`include_optional_joins` と拡張統計・血統・コース等の結合を切り離した修正と、フル期間 R1 再採（列 73・`mean_logloss_calibrated≈0.2369`）は [`a2_optional_joins_and_missing_cols_trace_20260424.md`](../analysis/evidence/a2_optional_joins_and_missing_cols_trace_20260424.md) および [`p51_workstream_a_ops_rerun_20260423.md`](../analysis/evidence/p51_workstream_a_ops_rerun_20260423.md) **§3.4.2** を正本とする。A2 仮説 1/3/5 の個別証跡は同ディレクトリの `a2_hypothesis*_20260424.md`。
- **注（2026-04-23）**: **`include_previous_features=true`**（前走スカラー最小セット）のフル期間 R1・メタ鎖（§7: strict / partial long / **`v1_w13` クローン** / **c02 正本ベースライン** `v1_w13_offline_baseline_compare` / **同一キー c02** §7.9 / **80517 行同一窓** §7.10）は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md)・`p51_workstream_a_ops_rerun` **§3.4.3**（§7.8〜§7.10 横並び）。
- **注（2026-04-24）**: 前走 ON の **正本マージ判断**は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) **§8.5**（正本は前走 OFF 維持・週次メタは c02 維持）。**P0 待機中**の研究前進は本書 **「P0 以外の前進キュー」** を参照。
- **注（2026-04-24）**: 研究仮説 **H1〜H62** の個別結果・CSV 突合は [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) を正本とする。§8.1 ablation の採否は上記 §8.5。

### 運用ポリシー（新週到達とバックテスト）

- **ゲートとして必須なのは「新週データ到達後」の一巡**である。対象 ISO 週の `confirmed_odds` / `meta_dataset` が揃い、本番レーンをその週で進める場合は **P0-A**（`run-weekly-pipeline` と `mvp_weekly/<week>.json`・`recommended_action` / `rollback_reason` 確認）を完了すること。
- **必須としないこと**: 新週が**未到達**のまま、カレンダー週の区切りだけを理由に同じ週ラベルでパイプラインを繰り返すこと、または研究・検証のたびに週次パイプラインを唯一の正とすること。
- **新週以外の検証**: 仕様比較・採否・感度・格子は **`profitability_runner`、感度バッチ、walk-forward、必要時のみの多週 shadow** など**バックテスト系**を主とする（`operations-guide.md` §3.6・本書「詳細実験コマンド索引」）。
- **`recommended_action != stop`**: 運用を継続する限り、**データが進んだ各新週**の P0 結果で `stop` への連鎖がないことを確認する。新週未到達週に「監査のためだけに週次パイプラインを必須」とはしない。
- 変更後は `uv run task quality` を実行すること

### P0 以外の前進キュー（P0 待機中に進められるもの・2026-04-24）

**週次パイプライン（P0-A / P0-B.1）や新週 `confirmed_odds` の延長は本節の対象外**とする。それ以外でキューに残っていた横断作業のうち、次を **同期済み**と記録する。**進行順**は下記 **チェックリスト（1→2→3）** に従うこと。

| 領域               | 状態                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | 正本・次手                                                                                                                                                                                 |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A2 前走 ON 研究    | **§8.1 表は行 65 まで**完走したうえで **2026-04-29 に打ち切り**（H8〜**H72**。**H73+ は着手しない**。仮説整理は **H1〜H62**・[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md)。**H45** は **2026-04-28**・**H63〜H72** は **2026-04-29** まで記録）                                                                                                                                                                                                     | [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.5。**次の主系は新週 P0**（本書 P0-A / P0-B.1）。**A2 再開は合議後のみ** |
| 仕様横断           | **棚卸し完了（2026-04-24）** — `layer1-decision-layer-spec` §4.4、`feature-selection-protocol` §4.2・§8 項 5、`strategy-and-roadmap`、`results-history` §6.15、`p51_workstream` §3.4.4、`future-work-track` §8.5、`p51_p5_1` §8 が **H1〜H62** を指すよう整合（**2026-04-24** 棚卸し・**2026-04-25** H25 / **H31** / **H32** 追記・**2026-04-26** H26–H30 / **H33** / **H34** 追記・**2026-04-27** **H35** ・**2026-04-28** **H36** / **H37** / **H38** / **H39** / **H40** / **H41** / **H42** / **H43** / **H44** / **H45** スモーク数値） | 変更時のみ差分更新                                                                                                                                                                         |
| P1〜P3・P2-7 Step5 | 既存「残課題」節のとおり。オンデマンド                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | 変更時のみ evidence 更新                                                                                                                                                                   |

**棚卸しメモ（P0 外・本節の範囲）**: **(1) A2** は §8.1 行 1〜65（表の追加行）および **仮説表 H1〜H62**（[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md)）＋**手動再現 H63〜H72**（[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1）で記録まで完結し、**2026-04-29 に研究レーン打ち切り**（追加行・`H73+` は**当面書かない**）。**H46** 行 41 は **2026-04-28** LAN スモークで数値同期済み。**(2) 仕様横断**は上表のリンク集合で相互参照可能な状態とした（新週 P0 には依存しない）。**(3) P1〜P3** は新週到達・運用監査（P0/P1）と切り離し、**着手はオンデマンド**。

#### 進行順チェックリスト（本キューの正本）

1. **A2 前走 ON 研究**（上表 1 行目）— **証跡まで完了のうえ打ち切り**（仮説表 **H1〜H62**・§8.1 行1〜65・**H45** は **2026-04-28** まで・**H63〜H72** は **2026-04-29** まで。**H73+ は書かない**）。
2. **仕様横断**（上表 2 行目）— **完了**（2026-04-24 棚卸し・索引 H1〜H62 整合（**2026-04-25** H25 / **H31** / **H32**・**2026-04-26** H26–H30 / **H33** / **H34**・**2026-04-27** **H35**・**2026-04-28** **H36** / **H37** / **H38** / **H39** / **H40** / **H41** / **H42** / **H43** / **H44** / **H45** 含む））。
3. **P1〜P3・P2-7 Step5**（上表 3 行目）— **オンデマンド**（本書「残課題」・インシデント・設定変更駆動。**空実行は不要**）。

**2026-04-29 時点**: 1〜2 は満た済み（A2 は §8.1 **行 65** まで数値証跡化（**H63〜H72** は **2026-04-29**）。仮説表は **H1〜H62** のまま）。H31・H32 は **2026-04-25** 追記・**H33/H34** は **2026-04-26**・**H35** は **2026-04-27**・**H36** / **H37** / **H38** / **H39** / **H40** / **H41** / **H42** / **H43** / **H44** / **H45** は **2026-04-28**。3 は**待機**（次の着手トリガは **P0**。A2 新仮説 ablation は**打ち切り済み**）。**2026-04-27** に本節「P0 以外タスク」推奨着手順 **1→5 の監査**を実施済み（下記 **2026-04-27（P0 外・推奨着手順 1→5 監査）** 項）。**2026-04-28** に **H36** / **H37** / **H38** / **H39** / **H40** / **H41** / **H42** / **H43** / **H44** / **H45** 完走を反映（下記 **2026-04-28（P0 外・推奨着手順 1→5 消化）** ・**2026-04-28（P0 外・Layer1・H37）** ・**2026-04-28（P0 外・Layer1・H38）** ・**2026-04-28（P0 外・Layer1・H39）** ・**2026-04-28（P0 外・Layer1・H40）** ・**2026-04-28（P0 外・Layer1・H41）** ・**2026-04-28（P0 外・Layer1・H42）** ・**2026-04-28（P0 外・Layer1・H43）** ・**2026-04-28（P0 外・Layer1・H44）** ・**2026-04-28（P0 外・Layer1・H45）** 項）。上表に行を増やすときは本チェックリストの番号と整合させること。

### P0 以外タスク（本書全体・推奨着手順）

上記 **進行順チェックリスト 1〜2** を満たしたあと、**新週 P0 に依存しない**作業を進めるときの **目安順**である（上から安全に着手しやすい）。**必須の週次ゲートではない**。

1. ~~**新仮説 ablation**（Layer1 純粋・前走 ON 研究レーン）~~ — **2026-04-29 に A2 は打ち切り**（上掲 **`2026-04-29（P0 外・A2 前走 ON 研究レーン打ち切り）`**）。参照だけする場合は [`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §6 と [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) **§8.5**。
2. **フェーズ0棚卸しの再実行**（特徴パイプライン変更時のみ）: `uv run task analysis:report-feature-inventory-loader-gap`（[`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §2.1）。**着手条件**: `data_loader` / `loader_merged_column_sets.py` / `get_feature_columns()` のいずれかを変えた **同一 PR または直後のコミット**。
3. **P3 任意検証**（開催日カード前半 vs 後半）: [`race_number_intraday_performance_verification_plan_20260422.md`](../analysis/evidence/race_number_intraday_performance_verification_plan_20260422.md)。**着手条件**: DB と `predictions.csv` が揃い、分析目的が明確なとき（本番週次と混同しない）。
4. **T6-10 順4〜6**（FT / NODE / TabNet ペア脚）: [`p51_t6_10_pair_leg_screening_runs_20260423.md`](../analysis/evidence/p51_t6_10_pair_leg_screening_runs_20260423.md) §5 **当面保留**。再開は主軸に余白ができたときに合議。
5. **P1〜P3 本線・P2-7 Step5 の運用追記**: 本書「残課題」および **新週到達後の P0/P1**。空実行はしない（上記チェックリスト 3 行目と同趣旨）。

**正本の位置づけ**: ワークストリーム A の狭いキュー（上表）は **完了済み**である。本節は **次に何を「P0 以外」で取り得るか**の索引であり、**すべてを毎回回すものではない**。

**2026-04-24 一括前進（本節 1〜5）**: **(1) 新仮説**として **H18**（`include_expanded`・[`a2_prev_research_...`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.14・[`a2_prev_scalars_...`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 13）を実走・文書同期。**(2) 特徴パイプライン無変更**のもと **`analysis:report-feature-inventory-loader-gap` を再実行**し `artifacts/feature_exploration/p45_*.csv` を更新（差分追跡用）。**(3) P3**（開催日カード検証）の主集計は [`race_number_intraday_verification_results_20260422.md`](../analysis/evidence/race_number_intraday_verification_results_20260422.md) §5.8 等で **§0 拡張まで完了**（[`race_number_intraday_performance_verification_plan_20260422.md`](../analysis/evidence/race_number_intraday_performance_verification_plan_20260422.md) §0）。**空再実行は不要**。**(4) T6-10**は証跡どおり **当面保留**。**(5) P1〜P3 本線**は **オンデマンド**（変更なし）。

**2026-04-24 照合（本節 1〜5・漏れ確認）**: 上記 1〜5 を**欠落なく**突き合わせた。**(1)** H18 まで文書・実走済み。**(2)** `uv run task analysis:report-feature-inventory-loader-gap` を **再実行**（当日・終了コード 0・`p45_feature_inventory_vs_loader_all_tables.csv` 等を更新）。**(3)** P3 は主集計・§0 拡張が既存証跡で完結のため**追加作業なし**。**(4)** T6-10 は**保留**（合議まで着手しない）。**(5)** 本線追記は**新週 P0 到達後**等のトリガ待ち（空実行はしない）。**→ 着手可能な P0 外待ちは消化済み**；次は **新仮説**（本節 推奨着手順 1）または **P0**（新週到達後）。

**2026-04-24（追・P0 外タスクを推奨順 1→5 で実行）**: **(1)** 新仮説 **H19**（`interval_days` のみ学習列 + `include_prev_k_pilot=true`）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.15・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 14 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_interval_only_prev_k_pilot_smoke_h19_interval_only_prev_k_pilot_20260424/20260424-171615/`）。**(2)** 本バッチでは `data_loader` / `get_feature_columns` を変更していないため [`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §2.1 の**着手条件を満たさず**、`analysis:report-feature-inventory-loader-gap` は**再実行しない**（前掲照合 (2) の成果物を正本とする）。**(3)** P3・**(4)** T6-10・**(5)** 本線は上掲どおり**追加作業なし / 保留 / P0 待ち**。

**2026-04-24（再々・P0 外推奨順 1→5 をユーザー依頼で一括消化）**: **(1)** 新仮説 **H20**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.15`）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.16・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 15 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_smoke_h20_ranking_aux_blend_20260424/20260424-173424/`・**mean_logloss_calibrated=0.2336**）。**(2)** [`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §2.1 に従い **`uv run task analysis:report-feature-inventory-loader-gap` を再実行**（終了コード 0・`artifacts/feature_exploration/p45_feature_inventory_vs_loader_all_tables.csv` 等を更新）。**(3) P3**（開催日カード前半 vs 後半）— [`race_number_intraday_verification_results_20260422.md`](../analysis/evidence/race_number_intraday_verification_results_20260422.md) §8 および [`race_number_intraday_performance_verification_plan_20260422.md`](../analysis/evidence/race_number_intraday_performance_verification_plan_20260422.md) の計画正本どおり、**本ラウンドでは追加集計なし**（完了扱い）。**(4) T6-10** 順4〜6（FT / NODE / TabNet ペア脚）— [`p51_t6_10_pair_leg_screening_runs_20260423.md`](../analysis/evidence/p51_t6_10_pair_leg_screening_runs_20260423.md) §5 **当面保留**のため**実行せず**（主軸・計算コストの方針を維持）。**(5) P1〜P3 本線**— **新週 P0 到達後**のトリガ待ち・空の運用追記は行わない。**付記**: `profitability_runner` は **`artifacts/models/stage1_ranking_aux.json` 等を上書きしうる**。ローカル検証後、他ジョブや `tests/unit/test_realtime_inference.py` の前提を壊した場合は **`git restore artifacts/models/stage1_ranking_aux.json artifacts/models/stage1_feature_columns.json`** 等で戻す（本セッション H20 直後に実施済み）。

**2026-04-24（再々々・P0 外推奨順 1→5）**: **(1)** 新仮説 **H21**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.10`・H20 の weight 感度）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.17・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 16 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w010_smoke_h21_ranking_aux_blend_w010_20260424/20260424-184757/`・**mean_logloss_calibrated=0.2340**）。**(2)** `data_loader` / `get_feature_columns` を本バッチで変更していないため [`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §2.1 の**着手条件未満**とし、`analysis:report-feature-inventory-loader-gap` は**再実行しない**（直前「再々」バッチ (2) の成果物を正本とする）。**(3) P3**・**(4) T6-10**・**(5) 本線**は上掲どおり**追加作業なし / 保留 / P0 待ち**。**付記**: H21 直後も **`git restore artifacts/models/stage1_ranking_aux.json artifacts/models/stage1_feature_columns.json`** を実施済み。

**2026-04-24（再々々々・P0 外推奨順 1→5）**: **(1)** 新仮説 **H22**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.20`・weight 感度高側）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.18・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 17 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w020_smoke_h22_ranking_aux_blend_w020_20260424/20260424-190735/`・**mean_logloss_calibrated=0.2327**）。**(2)** 特徴パイプライン無変更のため §2.1 **着手条件未満**、`analysis:report-feature-inventory-loader-gap` は**再実行しない**。**(3) P3**・**(4) T6-10**・**(5) 本線**は**追加なし / 保留 / P0 待ち**。**付記**: H22 直後 **`git restore artifacts/models/stage1_ranking_aux.json artifacts/models/stage1_feature_columns.json`** 実施済み。

**2026-04-24（再々々々々・P0 外推奨順 1→5）**: **(1)** 新仮説 **H23**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.05`・weight 感度最低側）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.19・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 18 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w005_smoke_h23_ranking_aux_blend_w005_20260424/20260424-194227/`・**mean_logloss_calibrated=0.2344**）。**(2)** 特徴パイプライン無変更のため §2.1 **着手条件未満**、`analysis:report-feature-inventory-loader-gap` は**再実行しない**。**(3) P3**・**(4) T6-10**・**(5) 本線**は**追加なし / 保留 / P0 待ち**。**付記**: H23 直後 **`git restore`** 同上。

**2026-04-24（H24・P0 外・`ranking_aux` 補間）**: **H24**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.175`）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.20・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 19 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0175_smoke_h24_ranking_aux_blend_w0175_20260424/20260424-200603/`・**mean_logloss_calibrated=0.2334**・ROI プロキシ ≈0.596）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0175_20260424.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0175_20260424.toml)。**付記**: 追跡済み `artifacts/models/stage1_feature_columns.json` / `stage1_ranking_aux.json` は **`git restore`** 済み。

**2026-04-25（P0 外推奨順 1→5・ユーザー依頼で一括消化）**: **(1)** 新仮説 **H25**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.125`・H21–H20 補間）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.21・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 20 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0125_smoke_h25_ranking_aux_blend_w0125_20260425/20260424-205930/`・**mean_logloss_calibrated=0.2339**・ROI プロキシ ≈0.687）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_20260425.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_20260425.toml)。**付記**: H25 直後 **`git restore artifacts/models/stage1_ranking_aux.json artifacts/models/stage1_feature_columns.json`** を実施済み。**(2)** 特徴パイプライン無変更のため [`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §2.1 **着手条件未満**、`analysis:report-feature-inventory-loader-gap` は**再実行しない**。**(3) P3**・**(4) T6-10**・**(5) 本線**は**追加なし / 保留 / P0 待ち**。

**2026-04-26（P0 外・主軸 A・H26）**: **H26**（`ranking_aux_mode=blend`・`ranking_aux_weight=0.1375`・H25–H20 中点）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.22・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 21 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w01375_smoke_h26_ranking_aux_blend_w01375_20260426/20260425-011555/`・**mean_logloss_calibrated=0.2338**・ROI プロキシ ≈0.635）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_20260426.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_20260426.toml)。**付記**: 直後 **`git restore`** で `artifacts/models/stage1_model.joblib` / `stage1_calibrator.joblib` / `stage1_te_maps.joblib` / `stage1_feature_columns.json` / `stage1_ranker.joblib` 等の canonical を戻した。

**2026-04-26（P0 外・主軸 A・H27）**: **H27**（H20 と同型の `ranking_aux` blend 0.15 + **`roi_proxy_weight_mode=linear`**）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.23・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 22 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_smoke_h27_roi_proxy_linear_20260426/20260425-013328/`・**mean_logloss_calibrated=0.2463**（H20 の 0.2336 より悪化）・ROI プロキシ ≈0.657）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_20260426.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_linear_20260426.toml)。**付記**: 直後 **`git restore`** で canonical `artifacts/models/stage1_*` を戻した。

**2026-04-26（P0 外・主軸 A・H28）**: **H28**（H20 と同型の `ranking_aux` blend 0.15 + **`roi_proxy_weight_mode=sqrt`**）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.24・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 23 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_smoke_h28_roi_proxy_sqrt_20260426/20260425-014957/`・**mean_logloss_calibrated=0.2403**・`mean_logloss_raw=0.2441`・H20（0.2336）より悪化・**H27（0.2463）より改善**・ROI プロキシ **scenario_summary** ≈0.858・`decision` **FAIL**）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_20260426.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_roi_proxy_sqrt_20260426.toml)。**付記**: 直後 **`git restore artifacts/models/`** で canonical を戻した。

**2026-04-26（P0 外・主軸 A・H29）**: **H29**（H20 と同型の `ranking_aux` blend 0.15 + **`calibration_method=platt`**・`roi_proxy_weight_mode=none`）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.25・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 24 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_calib_platt_smoke_h29_calib_platt_20260426/20260425-023140/`・**mean_logloss_calibrated=0.2364**・`mean_logloss_raw=0.2315`・H20 **`isotonic`**（0.2336）より校正 logloss **悪化**・ROI **scenario_summary** ≈0.713・`decision` **FAIL**）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_platt_20260426.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_platt_20260426.toml)。**付記**: 直後 **`git restore artifacts/models/`** で canonical を戻した。

**2026-04-26（P0 外・主軸 A・H30）**: **H30**（H20 と同型の `ranking_aux` blend 0.15 + **`calibration_method=none`**・`roi_proxy_weight_mode=none`）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.26・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 25 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_calib_none_smoke_h30_calib_none_20260426/20260425-033525/`・**mean_logloss_calibrated=0.2299**・`mean_logloss_raw=0.2299`（校正オフのため一致）・ROI **`run_meta` / scenario_summary** ≈0.569・`decision` **FAIL**）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_none_20260426.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_calib_none_20260426.toml)。**付記**: 直後 **`git restore artifacts/models/`** で canonical を戻した。

**2026-04-25（P0 外・主軸 A・H31）**: **H31**（H20 と同型の `ranking_aux` blend 0.15 + **`ensemble=true`**（既定 LGBM+CatBoost）・`calibration_method=isotonic`・`roi_proxy_weight_mode=none`）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.27・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 26 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_smoke_h31_ensemble_20260426/20260425-072042/`・**mean_logloss_calibrated=0.2317**・`mean_logloss_raw=0.2296`・H20（0.2336）より校正 logloss **改善**・ROI 不足 **`run_meta` ≈0.785**（H20 ≈0.619 より高いが `min_roi` 未満）・`decision` **FAIL**）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_20260426.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_20260426.toml)。**付記**: 直後 **`git restore artifacts/models/`** で canonical を戻した。

**2026-04-25（P0 外・主軸 A・H32）**: **H32**（H31 同型 + **`ensemble_lgbm_weight=0.75`**。**0.25 案**は P4-1 検証で LGBM 重み＜CatBoost となり **TOML 不採用**）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.28・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 27 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_smoke_h32_ensemble_lgbm_w075_20260426/20260425-074353/`・**mean_logloss_calibrated=0.2324**・H31（0.2317）より悪化・ROI **`run_meta` ≈0.693**・`decision` **FAIL**）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_20260426.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_20260426.toml)。**付記**: 直後 **`git restore artifacts/models/`** 済み。

**2026-04-26（P0 外推奨順 1）**: **H33**（H32 同型 + **`ensemble_lgbm_weight=0.85`**）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.29・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 28 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_smoke_h33_ensemble_lgbm_w085_20260426/20260426-143008/`・**mean_logloss_calibrated=0.2298**・H32・H31 より logloss 改善・ROI **`run_meta` ≈0.741**・`decision` **FAIL**）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_20260426.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_20260426.toml)。**(2) 棚卸し** `analysis:report-feature-inventory-loader-gap` は**特徴パイプライン未変更**のため**実施せず**（§2.1 着手条件未満）。(3) **P3** 開催日カード検証は証跡完結のため**追加なし**。(4) **T6-10 保留**。(5) **本線**は P0 待ち。

**2026-04-26（P0 外推奨順 1・継続）**: **H34**（H33 同型 + **`calibration_method=none`**）をスモーク実走し、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.30・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 29 に記録（`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_smoke_h34_ensemble_lgbm_w085_calib_none_20260426/20260426-144523/`・**mean_logloss_calibrated=0.2276**・H33 より logloss 改善・ROI **`run_meta` ≈0.714**・`decision` **FAIL**）。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_20260426.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_20260426.toml)。**(2) 棚卸し** `analysis:report-feature-inventory-loader-gap` は**特徴パイプライン未変更**のため**実施せず**（§2.1 着手条件未満）。(3) **P3** 開催日カード検証は証跡完結のため**追加なし**。(4) **T6-10 保留**。(5) **本線**は P0 待ち。

**2026-04-26（P0 外・主軸 A・H35・準備のみ）**: **H35**（H34 同型 + **`ensemble_include_xgboost=true`**）の TOML と `load_config` テストを追加（§3.31・§8.1 行 30 の枠）。**数値スモーク**は **下記 2026-04-27** 項で完走済み（本項は履歴）。

**2026-04-27（P0 外・主軸 A・H35・スモーク完走）**: **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h35-layer1-smoke`** で **LAN PostgreSQL**（`.env`）に接続し完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_none_xgb_smoke_h35_ensemble_xgb_20260426/20260427-003800/`。**mean_logloss_calibrated=0.2295**（H34 0.2276 より悪化）・**ROI `run_meta` ≈0.588**（H34 ≈0.714 より悪化）・`decision` **FAIL**。証跡は [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.31・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 30。**付記**: シェルだけ `uv run task ...` すると **`127.0.0.1:5432` connection refused**（ローカル `DB_*` 上書き）で失敗することがある。

**2026-04-28（P0 外・推奨着手順 1→5 消化）**: **(1) 新仮説** **H36**（H35 同型 + **`ranking_aux_mode=none`**・`ranking_aux` 補助ブレンドの効果分離）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h36-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux_smoke_h36_no_ranking_aux_20260428/20260427-024534/`。**mean_logloss_calibrated=0.2310**（H35 **0.2295** より悪化）・**ROI 理由列 0.560**（H35 **≈0.588** より悪化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux_20260428.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ensemble_lgbm_w085_calib_none_xgb_no_ranking_aux_20260428.toml)。証跡は [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.32・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 31。**(2) 特徴パイプライン無変更**のため [`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §2.1 **着手条件未満** — **`analysis:report-feature-inventory-loader-gap` は再実行しない**。**(3) P3** 開催日カード・**(4) T6-10** ・**(5) 本線**は上掲照合と同じく**据え置き**（完結/保留/P0 待ち）。**付記**: スモーク直後 `artifacts/models/stage1_*`（canonical）を他ジョブ汚染しないよう **`git restore`** で戻す。

**2026-04-28（P0 外・Layer1・H37）**: **H37**（H35 三脚同型 + **`ranking_aux_weight=0.10`**・補助 blend 強度の感度）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h37-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w010_ensemble_lgbm_w085_calib_none_xgb_smoke_h37_blend_w010_xgb_20260429/20260428-134540/`。**mean_logloss_calibrated=0.2299**（H35 **0.2295** よりわずかに悪化）・**ROI 理由列 0.604**（H35 **≈0.588** より改善）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w010_ensemble_lgbm_w085_calib_none_xgb_20260429.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w010_ensemble_lgbm_w085_calib_none_xgb_20260429.toml)。証跡 [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) §3.33・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 32。

**2026-04-28（P0 外・Layer1・H38）**: **H38**（H35 三脚同型 + **`ranking_aux_weight=0.125`**・**H37**（0.10）と **H35**（0.15）の補間）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h38-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0125_ensemble_lgbm_w085_calib_none_xgb_smoke_h38_blend_w0125_xgb_20260429/20260428-135959/`。**mean_logloss_calibrated=0.2297**（H35 **0.2295** よりわずかに悪化・**H37** **0.2299** より改善）・**ROI 理由列 0.598**（H35 **≈0.588** より改善・**H37** **0.604** より劣化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_ensemble_lgbm_w085_calib_none_xgb_20260429.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0125_ensemble_lgbm_w085_calib_none_xgb_20260429.toml)。証跡 §3.34・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 33。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H39）**: **H39**（H35 三脚同型 + **`ranking_aux_weight=0.1375`**・**H38**（0.125）と **H35**（0.15）の**算術中点**・単一 LGBM **H26** と同値だが母体は別軸）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h39-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w01375_ensemble_lgbm_w085_calib_none_xgb_smoke_h39_blend_w01375_xgb_20260430/20260428-141002/`。**mean_logloss_calibrated=0.2296**（H35 **0.2295** よりわずかに悪化・**H38** **0.2297** より改善）・**ROI 理由列 0.590**（H35 **≈0.588** よりわずかに改善・**H38** **0.598**・**H37** **0.604** より劣化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_ensemble_lgbm_w085_calib_none_xgb_20260430.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01375_ensemble_lgbm_w085_calib_none_xgb_20260430.toml)。証跡 §3.35・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 34。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H40）**: **H40**（H35 三脚同型 + **`ranking_aux_weight=0.1125`**・**H37**（0.10）と **H38**（0.125）の**算術中点**）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h40-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w01125_ensemble_lgbm_w085_calib_none_xgb_smoke_h40_blend_w01125_xgb_20260501/20260428-141943/`。**mean_logloss_calibrated=0.2298**（H35 **0.2295** よりわずかに悪化・**H37** **0.2299** より改善・**H38** **0.2297** よりわずかに悪化）・**ROI 理由列 0.600**（**H37** **0.604** より劣化・**H38** **0.598** より僅かに改善）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01125_ensemble_lgbm_w085_calib_none_xgb_20260501.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w01125_ensemble_lgbm_w085_calib_none_xgb_20260501.toml)。証跡 §3.36・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 35。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H41）**: **H41**（H35 三脚同型 + **`ranking_aux_weight=0.13125`**・**H38**（0.125）と **H39**（0.1375）の**算術中点**）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h41-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w013125_ensemble_lgbm_w085_calib_none_xgb_smoke_h41_blend_w013125_xgb_20260502/20260428-142838/`。**mean_logloss_calibrated=0.2297**（**H38 と同値**・H39 **0.2296** よりわずかに悪化）・**ROI 理由列 0.597**（**H38** **0.598** より僅かに劣化・**H39** **0.590** より改善）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w013125_ensemble_lgbm_w085_calib_none_xgb_20260502.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w013125_ensemble_lgbm_w085_calib_none_xgb_20260502.toml)。証跡 §3.37・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 36。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H42）**: **H42**（H35 三脚同型 + **`ranking_aux_weight=0.14375`**・**H39**（0.1375）と **H35**（0.15）の**算術中点**）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h42-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014375_ensemble_lgbm_w085_calib_none_xgb_smoke_h42_blend_w014375_xgb_20260503/20260428-143723/`。**mean_logloss_calibrated=0.2296**（**H39 と同値**）・**ROI 理由列 0.588**（**H35** と同値・**H39** **0.590** より僅かに劣化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014375_ensemble_lgbm_w085_calib_none_xgb_20260503.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014375_ensemble_lgbm_w085_calib_none_xgb_20260503.toml)。証跡 §3.38・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 37。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H43）**: **H43**（H35 三脚同型 + **`ranking_aux_weight=0.15`** 固定 + **`calibration_method=isotonic`** の [model] 別次元）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h43-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h43_calib_isotonic_xgb_20260504/20260428-144813/`。**mean_logloss_calibrated=0.2327**（H35 **0.2295** より悪化）・**ROI 理由列 0.676**（H35 **0.588** より改善）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_xgb_20260504.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_xgb_20260504.toml)。証跡 §3.39・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 38。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H44）**: **H44**（H43 同型 + **`ensemble_lgbm_weight=0.75`** の [model] 別次元）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h44-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_calib_isotonic_xgb_smoke_h44_lgbm_w075_calib_isotonic_xgb_20260505/20260428-155108/`。**mean_logloss_calibrated=0.2327**（H43 と同値）・**ROI 理由列 0.646**（H43 **0.676** より悪化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_calib_isotonic_xgb_20260505.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w075_calib_isotonic_xgb_20260505.toml)。証跡 §3.40・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 39。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H45）**: **H45**（H43 同型 + **`ensemble_lgbm_weight=0.95`** の [model] 別次元）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h45-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w095_calib_isotonic_xgb_smoke_h45_lgbm_w095_calib_isotonic_xgb_20260506/20260428-160826/`。**mean_logloss_calibrated=0.2333**（H43 **0.2327** より悪化）・**ROI 理由列 0.651**（H43 **0.676** より悪化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w095_calib_isotonic_xgb_20260506.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w095_calib_isotonic_xgb_20260506.toml)。証跡 §3.41・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 40。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H46）**: **H46**（H43 同型 + **`calibration_method=platt`** の [model] 別次元）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h46-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_platt_xgb_smoke_h46_calib_platt_xgb_20260507/20260428-162735/`。**mean_logloss_calibrated=0.2364**（H43 **0.2327** より悪化）・**ROI 理由列 0.713**（H43 **0.676** より改善）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_platt_xgb_20260507.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_platt_xgb_20260507.toml)。証跡 §3.42・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 41。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H47）**: **H47**（H43 同型 + **`ranking_aux_weight=0.146875`** の [model] 再微調整）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h47-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0146875_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h47_blend_w0146875_calib_isotonic_xgb_20260508/20260428-164012/`。**mean_logloss_calibrated=0.2328**（H43 **0.2327** より僅かに悪化）・**ROI 理由列 0.666**（H43 **0.676** より悪化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0146875_ensemble_lgbm_w085_calib_isotonic_xgb_20260508.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0146875_ensemble_lgbm_w085_calib_isotonic_xgb_20260508.toml)。証跡 §3.43・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 42。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H48）**: **H48**（H43 同型 + **`ranking_aux_weight=0.153125`** の [model] 再微調整）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h48-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h48_blend_w0153125_calib_isotonic_xgb_20260509/20260428-165003/`。**mean_logloss_calibrated=0.2326**（H43 **0.2327** より僅かに改善）・**ROI 理由列 0.658**（H43 **0.676** より悪化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_isotonic_xgb_20260509.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_isotonic_xgb_20260509.toml)。証跡 §3.44・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 43。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H49）**: **H49**（H43 同型 + **`ensemble_include_xgboost=false`** の [model] 別次元）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h49-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_no_xgb_smoke_h49_no_xgb_calib_isotonic_20260510/20260428-170924/`。**mean_logloss_calibrated=0.2328**（H43 **0.2327** より僅かに悪化）・**ROI 理由列 0.656**（H43 **0.676** より悪化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_no_xgb_20260510.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_ensemble_lgbm_w085_calib_isotonic_no_xgb_20260510.toml)。証跡 §3.45・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 44。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H50）**: **H50**（H43 同型 + **`ranking_aux_weight=0.14875`** の [model] 再微調整・Optuna 提案手動検証）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h50-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014875_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h50_blend_w014875_calib_isotonic_xgb_20260511/20260428-185240/`。**mean_logloss_calibrated=0.2328**（H43 **0.2327** より僅かに悪化）・**ROI 理由列 0.676**（H43 と同値）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014875_ensemble_lgbm_w085_calib_isotonic_xgb_20260511.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w014875_ensemble_lgbm_w085_calib_isotonic_xgb_20260511.toml)。証跡 §3.46・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 45。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H51）**: **H51**（H43 同型 + **`ranking_aux_weight=0.15366176145774935`** の [model] 再微調整・Optuna 再現提案点手動検証）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h51-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015366176_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h51_blend_w015366176_calib_isotonic_xgb_20260512/20260428-193307/`。**mean_logloss_calibrated=0.2326**（H43 **0.2327** より僅かに改善）・**ROI 理由列 0.657**（H43 **0.676** より悪化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015366176_ensemble_lgbm_w085_calib_isotonic_xgb_20260512.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015366176_ensemble_lgbm_w085_calib_isotonic_xgb_20260512.toml)。証跡 §3.47・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 46。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H52）**: **H52**（H48 同型 + **`ensemble_lgbm_weight=0.80`** の [model] 別次元）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h52-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w080_calib_isotonic_xgb_smoke_h52_blend_w0153125_lgbm_w080_calib_isotonic_xgb_20260513/20260428-195229/`。**mean_logloss_calibrated=0.2325**（H48 **0.2326** より僅かに改善）・**ROI 理由列 0.599**（H48 **0.658** より悪化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w080_calib_isotonic_xgb_20260513.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w080_calib_isotonic_xgb_20260513.toml)。証跡 §3.48・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 47。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H53）**: **H53**（H48 同型 + **`ensemble_lgbm_weight=0.90`** の [model] 別次元）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h53-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w090_calib_isotonic_xgb_smoke_h53_blend_w0153125_lgbm_w090_calib_isotonic_xgb_20260514/20260428-200147/`。**mean_logloss_calibrated=0.2330**（H48 **0.2326** より悪化）・**ROI 理由列 0.651**（H48 **0.658** より悪化）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w090_calib_isotonic_xgb_20260514.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w090_calib_isotonic_xgb_20260514.toml)。証跡 §3.49・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 48。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H54）**: **H54**（H48 同型 + **`calibration_method=platt`** の [model] 別次元）を **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:a2-h54-layer1-smoke`** で完走。**`run_dir`**: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_platt_xgb_smoke_h54_blend_w0153125_calib_platt_xgb_20260515/20260428-201330/`。**mean_logloss_calibrated=0.2364**（H48 **0.2326** より悪化）・**ROI 理由列 0.713**（H48 **0.658** より改善）・`decision` **FAIL**。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_platt_xgb_20260515.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w0153125_ensemble_lgbm_w085_calib_platt_xgb_20260515.toml)。証跡 §3.50・[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 49。**付記**: **`git restore artifacts/models/`** で canonical を戻す。

**2026-04-28（P0 外・Layer1・H56 方針切替）**: **手動総当たりを停止**し、`analysis:a2-layer1-gated-optuna`（`trials=40`）でゲート付き局所探索へ移行。実行成果物は `artifacts/unified_opt/layer1_local_search_gated/20260428-203756/`（`best_trial=22`・`ranking_aux_weight=0.15335265883971566`・`best_value=-661.4013134330979`）。上位候補は trial **22 / 3 / 8 / 35 / 34** を昇格対象とし、以降は **上位 3〜5 trial のみ**を手動再現（H 番号付与）する。

**2026-04-28（P0 外・Layer1・H57）**: H56 昇格 trial22（`ranking_aux_weight=0.15335265883971566`）を `analysis:a2-h57-layer1-smoke` で完走。`mean_logloss_calibrated=0.2326`・ROI 理由列 0.657・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015335265884_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h57_blend_w015335265884_calib_isotonic_xgb_20260516/20260428-211046/`。

**2026-04-28（P0 外・Layer1・H58）**: H56 昇格 trial3（`ranking_aux_weight=0.153980438`）を `analysis:a2-h58-layer1-smoke` で完走。`mean_logloss_calibrated=0.2326`・ROI 理由列 0.666・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015398043800_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h58_blend_w015398043800_calib_isotonic_xgb_20260517/20260428-211725/`。

**2026-04-28（P0 外・Layer1・H59）**: H56 昇格 trial8（`ranking_aux_weight=0.15401726673`）を `analysis:a2-h59-layer1-smoke` で完走。`mean_logloss_calibrated=0.2326`・ROI 理由列 0.657・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015401726673_ensemble_lgbm_w085_calib_isotonic_xgb_smoke_h59_blend_w015401726673_calib_isotonic_xgb_20260518/20260428-212404/`。

**2026-04-28（P0 外・Layer1・H60 方針）**: `calibration_method=platt` 固定側でも **ゲート付き局所探索**を実施（`analysis:a2-layer1-gated-optuna-platt`・`trials=40`）。成果物: `artifacts/unified_opt/layer1_local_search_gated_platt/20260428-214053/`。`best_trial=11`・`ranking_aux_weight=0.14502773509739147`・`best_value=0.2393409800381529`。同値トップは trial **11 / 16 / 26 / 31 / 33 / 39**（いずれも `roi3_best=1.051176`・penalty 0）であり、次段の手動再現候補とする。

**2026-04-29（P0 外・Layer1・H60）**: H60 方針 platt 昇格 trial11（`ranking_aux_weight=0.1450277350973914`）を `analysis:a2-h60-layer1-smoke` で完走。`mean_logloss_calibrated=0.2364`・ROI 理由列 0.716・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014502773510_ensemble_lgbm_w085_calib_platt_xgb_smoke_h60_blend_w014502773510_calib_platt_xgb_20260519/20260428-235431/`。

**2026-04-29（P0 外・Layer1・H61）**: H60 方針 platt 昇格 trial16（`ranking_aux_weight=0.1451198514976578`）を `analysis:a2-h61-layer1-smoke` で完走。`mean_logloss_calibrated=0.2364`・ROI 理由列 0.716・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014511985150_ensemble_lgbm_w085_calib_platt_xgb_smoke_h61_blend_w014511985150_calib_platt_xgb_20260520/20260429-001336/`。

**2026-04-29（P0 外・Layer1・H62）**: H60 方針 platt 昇格 trial26（`ranking_aux_weight=0.1450685971463634`）を `analysis:a2-h62-layer1-smoke` で完走。`mean_logloss_calibrated=0.2364`・ROI 理由列 0.716・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w014506859715_ensemble_lgbm_w085_calib_platt_xgb_smoke_h62_blend_w014506859715_calib_platt_xgb_20260521/20260429-002008/`。

**2026-04-29（P0 外・Layer1・H63 方針）**: `calibration_method=platt` 固定で **モデル+戦略同時探索**（`ranking_aux_weight` + `ev_threshold`）を `analysis:a2-layer1-gated-optuna-strategy-platt`（`trials=20`）で実施。成果物: `artifacts/unified_opt/layer1_local_search_gated_strategy_platt/20260429-011433/`。`best_trial=15`・`ranking_aux_weight=0.1557757057321263`・`ev_threshold=0.32744919863906014`・`best_value=0.2435072334980805`。昇格候補 trial **15 / 18 / 17 / 4 / 11** は §8.1 行 **56〜60**（**H63〜H67**）で手動再現済み。**第2帯 R2**（`...-strategy-platt-r2`）昇格 **14 / 3 / 10 / 12 / 11** は §8.1 行 **61〜65**（**H68〜H72**）で手動再現済み。

**2026-04-29（P0 外・Layer1・H63 第2帯 R2 定義）**: 初回 best 近傍に探索域を絞り `seed=43` で再探索する `analysis:a2-layer1-gated-optuna-strategy-platt-r2`（`trials=15`・`ranking_aux` 0.152〜0.160・`ev_threshold` 0.31〜0.335・`study-name=layer1_local_search_gated_strategy_platt_h63_r2`）を `pyproject.toml` に追加。完走後の `summary.json` / `trials.csv` は `artifacts/unified_opt/layer1_local_search_gated_strategy_platt/<YYYYMMDD-HHMMSS>/` に出力される。**同日**、LAN DB 到達環境で実行を開始した（trial あたり数十分 ×15 の長時間ジョブである）。

**2026-04-29（P0 外・Layer1・H63 第2帯 R2 完了）**: `analysis:a2-layer1-gated-optuna-strategy-platt-r2` が完走。成果物: `artifacts/unified_opt/layer1_local_search_gated_strategy_platt/20260429-115200/`。`best_trial=14`・`ranking_aux_weight=0.157059255067218`・`ev_threshold=0.32625951366384764`・`best_value=0.2613604749908716`・`roi3_best=1.078907435508346`。上位候補は trial **14 / 3 / 10 / 12 / 11** とし、従来ルールどおり上位 3〜5 trial のみ手動昇格対象とする。

**2026-04-29（P0 外・Layer1・H63）**: H63 方針昇格 trial15（**`ranking_aux_weight=0.1557757057321263`**・**`strategy.ev_thresholds=[0.3274491986390601]`**）を `analysis:a2-h63-layer1-smoke` で完走。`mean_logloss_calibrated=0.2363`・ROI 理由列 0.718・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015577570573_ev0p3274491986390601_ensemble_lgbm_w085_calib_platt_xgb_smoke_h63_strategy_platt_trial15_20260522/20260429-093128/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015577570573_ev0p3274491986390601_ensemble_lgbm_w085_calib_platt_xgb_20260522.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015577570573_ev0p3274491986390601_ensemble_lgbm_w085_calib_platt_xgb_20260522.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 56。

**2026-04-29（P0 外・Layer1・H64）**: H63 方針昇格 trial18（**`ranking_aux_weight=0.1599207293631829`**・**`strategy.ev_thresholds=[0.3388912410314886]`**）を `analysis:a2-h64-layer1-smoke` で完走。`mean_logloss_calibrated=0.2363`・ROI 理由列 0.711・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015992072936_ev0p3388912410314886_ensemble_lgbm_w085_calib_platt_xgb_smoke_h64_strategy_platt_trial18_20260523/20260429-095645/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015992072936_ev0p3388912410314886_ensemble_lgbm_w085_calib_platt_xgb_20260523.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015992072936_ev0p3388912410314886_ensemble_lgbm_w085_calib_platt_xgb_20260523.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 57。

**2026-04-29（P0 外・Layer1・H65）**: H63 方針昇格 trial17（**`ranking_aux_weight=0.1597035231980097`**・**`strategy.ev_thresholds=[0.3382853341015034]`**）を `analysis:a2-h65-layer1-smoke` で完走。`mean_logloss_calibrated=0.2363`・ROI 理由列 0.711・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015970352320_ev0p3382853341015034_ensemble_lgbm_w085_calib_platt_xgb_smoke_h65_strategy_platt_trial17_20260524/20260429-102036/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015970352320_ev0p3382853341015034_ensemble_lgbm_w085_calib_platt_xgb_20260524.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015970352320_ev0p3382853341015034_ensemble_lgbm_w085_calib_platt_xgb_20260524.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 58。

**2026-04-29（P0 外・Layer1・H66）**: H63 方針昇格 trial4（**`ranking_aux_weight=0.15401672517614812`**・**`strategy.ev_thresholds=[0.32496870933552546]`**）を `analysis:a2-h66-layer1-smoke` で完走。`mean_logloss_calibrated=0.2364`・ROI 理由列 0.717・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015401672518_ev0p32496870933552546_ensemble_lgbm_w085_calib_platt_xgb_smoke_h66_strategy_platt_trial4_20260527/20260429-105122/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015401672518_ev0p32496870933552546_ensemble_lgbm_w085_calib_platt_xgb_20260527.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015401672518_ev0p32496870933552546_ensemble_lgbm_w085_calib_platt_xgb_20260527.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 59。

**2026-04-29（P0 外・Layer1・H67）**: H63 方針昇格 trial11（**`ranking_aux_weight=0.1538894943695223`**・**`strategy.ev_thresholds=[0.32647838408953656]`**）を `analysis:a2-h67-layer1-smoke` で完走。`mean_logloss_calibrated=0.2364`・ROI 理由列 0.718・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015388949437_ev0p32647838408953656_ensemble_lgbm_w085_calib_platt_xgb_smoke_h67_strategy_platt_trial11_20260528/20260429-111608/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015388949437_ev0p32647838408953656_ensemble_lgbm_w085_calib_platt_xgb_20260528.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015388949437_ev0p32647838408953656_ensemble_lgbm_w085_calib_platt_xgb_20260528.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 60。

**2026-04-29（P0 外・Layer1・H68）**: H63 第2帯 R2 昇格 trial14（**`ranking_aux_weight=0.157059255067218`**・**`strategy.ev_thresholds=[0.32625951366384764]`**）を `analysis:a2-h68-layer1-smoke` で完走。`mean_logloss_calibrated=0.2363`・ROI 理由列 0.717・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015705925507_ev0p32625951366384764_ensemble_lgbm_w085_calib_platt_xgb_smoke_h68_strategy_platt_r2_trial14_20260529/20260429-195021/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015705925507_ev0p32625951366384764_ensemble_lgbm_w085_calib_platt_xgb_20260529.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015705925507_ev0p32625951366384764_ensemble_lgbm_w085_calib_platt_xgb_20260529.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 61。

**2026-04-29（P0 外・Layer1・H69）**: H63 第2帯 R2 昇格 trial3（**`ranking_aux_weight=0.1573287217047842`**・**`strategy.ev_thresholds=[0.3235290553070851]`**）を `analysis:a2-h69-layer1-smoke` で完走。`mean_logloss_calibrated=0.2363`・ROI 理由列 0.716・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015732872170_ev0p3235290553070851_ensemble_lgbm_w085_calib_platt_xgb_smoke_h69_strategy_platt_r2_trial3_20260530/20260429-201617/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015732872170_ev0p3235290553070851_ensemble_lgbm_w085_calib_platt_xgb_20260530.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015732872170_ev0p3235290553070851_ensemble_lgbm_w085_calib_platt_xgb_20260530.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 62。

**2026-04-29（P0 外・Layer1・H70）**: H63 第2帯 R2 昇格 trial10（**`ranking_aux_weight=0.15732819205921603`**・**`strategy.ev_thresholds=[0.32200737363765375]`**）を `analysis:a2-h70-layer1-smoke` で完走。`mean_logloss_calibrated=0.2363`・ROI 理由列 0.715・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015732819206_ev0p32200737363765375_ensemble_lgbm_w085_calib_platt_xgb_smoke_h70_strategy_platt_r2_trial10_20260531/20260429-204125/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015732819206_ev0p32200737363765375_ensemble_lgbm_w085_calib_platt_xgb_20260531.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015732819206_ev0p32200737363765375_ensemble_lgbm_w085_calib_platt_xgb_20260531.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 63。

**2026-04-29（P0 外・Layer1・H71）**: H63 第2帯 R2 昇格 trial12（**`ranking_aux_weight=0.15718468808778158`**・**`strategy.ev_thresholds=[0.32262883807507425]`**）を `analysis:a2-h71-layer1-smoke` で完走。`mean_logloss_calibrated=0.2363`・ROI 理由列 0.715・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015718468809_ev0p32262883807507425_ensemble_lgbm_w085_calib_platt_xgb_smoke_h71_strategy_platt_r2_trial12_20260601/20260429-210407/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015718468809_ev0p32262883807507425_ensemble_lgbm_w085_calib_platt_xgb_20260601.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015718468809_ev0p32262883807507425_ensemble_lgbm_w085_calib_platt_xgb_20260601.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 64。

**2026-04-29（P0 外・Layer1・H72）**: H63 第2帯 R2 昇格 trial11（**`ranking_aux_weight=0.15749236796912788`**・**`strategy.ev_thresholds=[0.3218652669013102]`**）を `analysis:a2-h72-layer1-smoke` で完走。`mean_logloss_calibrated=0.2363`・ROI 理由列 0.715・`decision` FAIL。`run_dir`: `artifacts/backtest/layer1_pure_lane_reference_full_dataset_prev_on_ranking_aux_blend_w015749236797_ev0p3218652669013102_ensemble_lgbm_w085_calib_platt_xgb_smoke_h72_strategy_platt_r2_trial11_20260602/20260429-212946/`。TOML: [`layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015749236797_ev0p3218652669013102_ensemble_lgbm_w085_calib_platt_xgb_20260602.toml`](../../configs/backtest/layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_w015749236797_ev0p3218652669013102_ensemble_lgbm_w085_calib_platt_xgb_20260602.toml)。証跡: [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 65。

**2026-04-29（P0 外・A2 前走 ON 研究レーン打ち切り）**: **連番 ablation（`H73+`）・新規 Optuna・新規 `_prev_on` スモークの追加は当面行わない**。証跡は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 **行 65 まで固定**し、採否の記録は同証跡 **§8.5** を正本とする（本項追記に合わせて更新済み）。**優先リソースは新週 P0**（本書 **P0-A / P0-B.1**）。当該研究の再開は**別途合議**。

**2026-04-28（P0 外・推奨順 1→5・一括）**: **(1)** 上掲 **H45**。**(2)** 特徴パイプライン無変更のため `analysis:report-feature-inventory-loader-gap` は**再実行しない**。**付帯**: **`analysis:check-backtest-data-readiness`** 終了コード 0。**(3) P3**（開催日カード・証跡完結のため追加集計なし）・**(4) T6-10**（保留）・**(5) 本線**（P0 待ち）は従来どおり。

**2026-04-27（P0 外・推奨着手順 1→5 監査・ユーザー依頼で一括消化）**: **※2026-04-28 追記** — 当該**監査日**時点（2026-04-27）の **(1)** において **H36** は未着手であった。以降、**H36** は上掲 **2026-04-28** 項で完走済み。**進行順チェックリスト** 1〜2 は満た済み（上掲・当時点）。本項で **本節「P0 以外タスク」推奨着手順 1〜5** を欠落なく監査した（履歴のまま**残す**）。**（当時）(1) 新仮説 ablation**: **H36** は未着手であった。H35 まで §8.1・§3.x で数値同期済みであり、[`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §6 の**着手条件**（仮説を一文で固定し TOML 差分・スモーク窓でよいと判断したとき）を満たす **H36 の仮説文**が本バッチでは与えられていないため、**実走は行わない**（空の ablation はしない）。**(2) フェーズ0棚卸し**: `data_loader` / `loader_merged_column_sets.py` / `get_feature_columns()` を本バッチで変更していないため §2.1 **着手条件未満**とし **`uv run task analysis:report-feature-inventory-loader-gap` は再実行しない**。**(3) P3**（開催日カード）— 証跡完結のため**追加集計なし**。**(4) T6-10**— [`p51_t6_10_pair_leg_screening_runs_20260423.md`](../analysis/evidence/p51_t6_10_pair_leg_screening_runs_20260423.md) §5 **当面保留**のため**実行しない**。**(5) P1〜P3 本線**— **新週 P0 到達後**のトリガ待ち・空の運用追記は行わない。**付帯（P0 週次とは独立の健全性）**: **`env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD uv run task analysis:check-backtest-data-readiness`** を実行し **終了コード 0**（`artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv`・2025-01-01〜2025-12-31・`weeks_missing` 空・必須列 null 閾値内）。

### 開発スピード優先の本番デプロイ（週次監査の省略）

**意図**: コンテナ・API を早く本番相当環境（例: NAS 上の `docker compose`）へ載せ、**P0-A（`run-weekly-pipeline`）や `check-weekly-operation-status` をデプロイ直前に回さない**運用を明示する。

- **CI/CD の事実**: `.github/workflows/ci.yml` / `cd.yml` は **週次監査を実行しない**。デプロイの成否は品質ジョブ・SSH・起動後ヘルスチェックに依存する。
- **省略してよいもの**: 当該デプロイの直前に、**新週到達を待たず**に週次パイプライン・週次ヘルスチェックを完了すること（開発・検証サイクルの短縮用）。
- **省略してはならないもの（最低限）**:
  - main への取り込み前の **品質ゲート**（`uv run task quality` 相当。CI が PR/push で実行する）
  - デプロイ後の **API ヘルス**（CD 内の `curl` 等。手動デプロイ時も同等を確認する）
  - **本番 `.env` の認証・ドキュメント**（`VANGUARD_INTERNAL_AUTH_SECRET` 必須・`VANGUARD_API_DOCS_ENABLED=0` 推奨。`operations-guide.md` §5.0.0.3）
  - **`artifacts/models`（`stage1_*`・`meta_*`）・ポートフォリオ TOML・環境変数**を変えたときの整合と **`docker compose restart api`**（`operations-guide.md` §5.1）
- **リスク**: `mvp_weekly`・補正係数・`recommended_action` が「最新週の運用正本」とずれたままになる。**実資金・対外向けの厳密運用**に切り替える前に、到達済み新週で **P0-A を埋め戻す**こと。多モデル受入（`check-weekly-operation-status`）は `operations-guide.md` §3.8 を参照。

### P0-A 新週到達後トラック（最優先）

手順の**正本**は [`operations-guide.md`](operations-guide.md) **§3.1.1** である。本節はチェックリストと当週テンプレ（P0-B.1）を保持する。

- [x] **到達**: `confirmed_odds` / `meta_dataset` / DB に対象週データがあること（`p0_ready` または `load_race_entries`）— **2026w22** 完走（2026-06-01）
- [x] **整合（R1 前・必須）**: §3.1.1.1 の **4 TOML** の `[period].test_end` を対象 `week-label` の **ISO 週末日**に延長し、4 ファイルが **同一日付**であること（`grep test_end`）。**`TEST_END` 環境変数だけでは不十分** — **2026-05-31**
- [x] **R1**: c02 / stepe `profitability_runner` — Run `20260601-184216` / `20260601-200850`
- [x] **R0**: `analysis:export-confirmed-odds-for-predictions --strict` で `full_confirmed_odds_p0a_<week>_test_end_*.csv` を更新
- [x] **R2**: `build_meta_dataset`（primary / shadow）
- [x] **R4**: `analysis:run-weekly-pipeline` を実行する
- [x] **判定**: `mvp_weekly/<week>.json` の `recommended_action` / `rollback_reason` を確認する — **shrink** / `rollback_roi_streak_warn`
- [x] **監査**: `race_decision.csv` と券種別 no-bet 理由の分布を確認する — **BET=47**・**NO_BET=1**
- [x] **事後**: Stage1/Meta 更新後: `analysis:audit-prediction-source-divergence` でリアルタイムとパイプライン CSV の乖離を記録する（`operations-guide.md` §5.0.0.2・§5.2.2）— `prediction_source_divergence_20260601_p0a_w22.json`

### P0-B 新週待機中トラック（先行着手）

全項目完了済み（相互参照維持・rollback 基準行・次週テンプレ更新・スナップショット手順・連系補助 CSV 検証）。**2026w21** の P0-A は **2026-05-25** 実施済み。**2026w22** の P0-A は **2026-06-01** 実施済み。次週の P0-B.1 プレースホルダは **2026w23** とする。

**2026-05-25 完走**: [`scripts/ops/p0a_w21_full_chain.sh`](../../scripts/ops/p0a_w21_full_chain.sh) で R1→R4 一巡。ログ `logs/p0a_w21_20260525_rerun.log`。証跡 [`p0a_w21_prep_20260525.md`](../analysis/evidence/p0a_w21_prep_20260525.md)・[`results-history.md`](../history/results-history.md) §6.21。

**2026-06-01 完走（2026w22）**: 同スクリプト（`WEEK_LABEL=2026w22`・`TEST_END=2026-05-31`）。ログ `logs/p0a_w22_20260601_retry.log`。証跡 [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md)・[`results-history.md`](../history/results-history.md) §6.26。

#### P0-B.1 次週実行テンプレート（プレースホルダ）

現在のプレースホルダ週は **2026w23** である（ISO: 2026-06-01〜06-07 · 週末日 **`2026-06-07`**）。前週 **2026w22** の P0-A は **2026-06-01** 実施済み（証跡: `mvp_weekly/2026w22.json`・確定オッズ正本 `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w22_test_end_20260531.csv`・[`results-history.md`](../history/results-history.md) §6.26）。

**プレースホルダ更新時**（次週へ進むたび）に **同時更新**すること: 下表 · P0-B.2 完了行（実施後）· `operations-guide.md` §3.1.1.3 の例 · 4 TOML の `[period].test_end`（Git コミット）。

| 項目                      | 値                                                                                                                                                                                           |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `week-label`              | `2026w23`                                                                                                                                                                                    |
| ISO 週                    | 2026-06-01 〜 **2026-06-07**（週末日 = `TEST_END`）                                                                                                                                          |
| primary `run-config-path` | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`                                                                                                                |
| shadow `run-config-path`  | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`                                                                                                     |
| 確定オッズ（現行正本）    | 全鎖完走後: `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w23_test_end_20260607.csv`（`--strict`・`missing_keys=0`）。**R4 単体**では前週パスを `--confirmed-odds-source` に使わない |

**`[period].test_end` 延長対象（4 TOML・R1 前に同一日付）** — 詳細は [`operations-guide.md`](operations-guide.md) §3.1.1.1:

| #   | パス                                                                                                                    |
| --- | ----------------------------------------------------------------------------------------------------------------------- |
| 1   | `configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml` |
| 2   | `configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml`                                                   |
| 3   | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`                                           |
| 4   | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`                                |

**2026w23 向け `test_end`**: **`2026-06-07`**（到達後に 4 ファイルを同一日付へ延長）。環境変数 `TEST_END` **だけ**では R1/R4 は旧端のまま動く — TOML 更新が必須（障害例: [`operations-guide.md`](operations-guide.md) §7.1）。

```bash
# 全鎖（推奨）— 4 TOML を test_end=2026-06-07 に延長したうえで実行（w23 DB 到達後）
WEEK_LABEL=2026w23 TEST_END=2026-06-07 WEEK_PROBE_START=2026-06-01 WEEK_PROBE_END=2026-06-07 \
  bash scripts/ops/p0a_w21_full_chain.sh 2>&1 | tee logs/p0a_w23_$(date +%Y%m%d).log
```

```bash
# 週次パイプラインのみ（R1/R2/strict export 完了後・test_end 整合済み前提）
uv run task analysis:run-weekly-pipeline -- \
  --week-label "2026w23" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w23_test_end_20260607.csv" \
  --count-for-cg1

# 週次ヘルスチェック → スナップショット保存（待機中・異常週も JSON 残す）
uv run task analysis:check-weekly-operation-status -- \
  --week-label "2026w23" \
  --output-json "artifacts/monitoring/mvp_weekly/status_snapshots/$(date +%Y%m%d)_p0b_2026w23_check_weekly_operation_status.json" \
  --no-fail-on-check
```

- **補助スクリプト（データ到達後）**: [`scripts/ops/p0a_w21_full_chain.sh`](../../scripts/ops/p0a_w21_full_chain.sh)（**推奨・全鎖** · `WEEK_LABEL` / `TEST_END` / プローブ日付で週を差し替え · **TOML 4 本の事前延長は手動**）· [`scripts/ops/p0a_w17_when_ready.sh`](../../scripts/ops/p0a_w17_when_ready.sh)（R4 のみ · `CONFIRMED_ODDS` 要設定）
- **手順正本**: [`operations-guide.md`](operations-guide.md) §3.1.1（全鎖）· §3.2（R4 単体）· §7.1（`test_end` 不一致）

#### P0-B.2 rollback / 推奨アクション記録（手動追記）

| 記録日     | week_label | recommended_action | rollback_reason          | status  | メモ                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ---------- | ---------- | ------------------ | ------------------------ | ------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-04 | 2026w13    | shrink             | rollback_roi_streak_warn | warn    | progress.json 由来。補正 NaN 週あり                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| 2026-04-07 | 2026w14    | shrink             | rollback_roi_streak_warn | warn    | P0-A 完了。補正 NaN。`overall_ok=false`（drift NG・件数低位）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-04-07 | 2026w14    | shrink             | rollback_roi_streak_warn | warn    | P0-B 継続監視。`stop` 非再発を確認                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 2026-04-11 | 2026w14    | shrink             | rollback_roi_streak_warn | warn    | 待機中再スナップショット。`stop` ではない                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| 2026-04-16 | 2026w15    | shrink             | rollback_roi_streak_warn | warn    | P0-A 実施。`overall_ok=true`。確定オッズ strict・欠損 0                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| 2026-04-21 | 2026w16    | continue           | rollback_status_ok       | ok      | P0-A。`test_end` 延長〜 Stage1（c02・stepe）・メタ CSV・strict 確定オッズ・週次一巡。`check-weekly-operation-status`: `overall_ok=true`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| 2026-04-23 | 2026w17    | —                  | —                        | pending | （履歴）当時 `progress.json` に **2026w17 未登録**。**2026-04-28** に P0-A 完遂（下記行）。                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2026-04-24 | 2026w16    | continue           | rollback_status_ok       | ok      | 新週未到達の待機中に **前週成果物の再確認**。`mvp_weekly/2026w16.json`: `operation_recommendation.action=continue`・`reason=cf_drift_status_ok`・`cf_drift_status=ok`。`progress.json`: `latest_rollback_reason=rollback_status_ok`。次週実行は `scripts/ops/p0a_w17_when_ready.sh`（`CONFIRMED_ODDS` 要設定）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| 2026-04-28 | 2026w17    | continue           | rollback_status_ok       | ok      | P0-A。`test_end=2026-04-26`・c02/stepe **profitability**・`build_meta_dataset`（**partial fallback**）・strict `full_confirmed_odds_p0a_2026w17_test_end_20260426.csv`・`run-weekly-pipeline`・`artifacts/models` の `stage1_*` 同期・`docker compose restart api`。`results-history` §6.17。`check-weekly-operation-status`: `overall_ok=true`。**別ホスト本番**: `operations-guide.md` §5.1.3 項 3〜4（`VANGUARD_MODELS_DIR`・再起動）**確認済**（同日）。                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 2026-05-06 | 2026w18    | shrink             | rollback_roi_streak_warn | warn    | P0-A。`test_end=2026-05-03` へ延長し c02/stepe **profitability**・strict `full_confirmed_odds_p0a_2026w18_test_end_20260503.csv`・`build_meta_dataset`（primary/shadow とも **partial fallback**）・`meta_model_runner`（primary/shadow）・`run-weekly-pipeline` を一巡。`mvp_weekly/2026w18.json`: `recommended_action=shrink`、`rollback_reason=rollback_roi_streak_warn`。`check-weekly-operation-status`: `overall_ok=false`（`n_bets_not_too_low` と `cf_drift_rate_not_exceeded`）。                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| 2026-05-13 | 2026w19    | continue           | rollback_status_ok       | ok      | P0-A。`test_end=2026-05-10` へ延長し c02/stepe **profitability**（c02 Run `.../20260513-175610/`・stepe Run `.../20260513-180547/`）・strict `full_confirmed_odds_p0a_2026w19_test_end_20260510.csv`（`missing_keys=0`）・`build_meta_dataset`（primary/shadow とも **partial fallback**）・`run-weekly-pipeline`・券種校正再学習。`mvp_weekly/2026w19.json`: `recommended_action=continue`、`rollback_reason=rollback_status_ok`。`check-weekly-operation-status`: `overall_ok=true`。`race_decision.csv`: **BET=72**・**NO_BET=0**。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260513_p0b_2026w19_check_weekly_operation_status.json`。primary メタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260513-183327/`。**別ホスト本番**の `artifacts/models` 同期・`docker compose restart api` は運用側で実施すること（`operations-guide.md` §5.1.3）。                                                                                                                                             |
| 2026-05-22 | 2026w20    | continue           | rollback_status_ok       | ok      | P0-A。`test_end=2026-05-17` へ延長し c02/stepe **profitability**（c02 Run `.../20260521-211407/`・stepe Run `.../20260521-231024/`）・strict `full_confirmed_odds_p0a_2026w20_test_end_20260517.csv`（`missing_keys=0`）・`build_meta_dataset`（primary/shadow とも **partial fallback**・メタ CSV **134499** 行）・`run-weekly-pipeline`・券種校正再学習。`mvp_weekly/2026w20.json`: `recommended_action=continue`、`rollback_reason=rollback_status_ok`。`check-weekly-operation-status`: `overall_ok=true`。週次 `n_bets`=**5**。`race_decision.csv`: **BET=72**・**NO_BET=0**。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260522_p0b_2026w20_check_weekly_operation_status.json`。primary メタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260522-011552/`。**別ホスト本番**の `artifacts/models` 同期・`docker compose restart api` は運用側で実施すること（`operations-guide.md` §5.1.3）。                                                                                                |
| 2026-05-25 | 2026w21    | continue           | rollback_status_ok       | ok      | P0-A。`test_end=2026-05-24` へ延長。全鎖 `p0a_w21_full_chain.sh`（c02 Run `.../20260525-222850/` `decision=PASS`・stepe Run `.../20260525-224622/`）・strict `full_confirmed_odds_p0a_2026w21_test_end_20260524.csv`（`missing_keys=0`）・メタ CSV **135570** 行。`mvp_weekly/2026w21.json`: `recommended_action=continue`・補正 NaN 週。`check-weekly-operation-status`: `overall_ok=false`（`cf_drift_rate` NaN）。週次 `n_bets`=**2**。`race_decision.csv`: **BET=72**・**NO_BET=0**。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260525_p0b_2026w21_check_weekly_operation_status.json`。primary メタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260525-233600/`。**別ホスト本番**の `artifacts/models` 同期・`docker compose restart api` は運用側で実施すること（`operations-guide.md` §5.1.3）。                                                                                                                                                                                          |
| 2026-06-01 | 2026w22    | shrink             | rollback_roi_streak_warn | warn    | P0-A。`test_end=2026-05-31` へ延長（初回 TOML 未同期で Step 4 失敗→再実行完走）。全鎖 `p0a_w21_full_chain.sh`（c02 Run `.../20260601-184216/` `decision=PASS`・stepe Run `.../20260601-200850/`）・strict `full_confirmed_odds_p0a_2026w22_test_end_20260531.csv`・メタ CSV **136275** 行。`mvp_weekly/2026w22.json`: `operation_recommendation.action=shrink`。`check-weekly-operation-status`: `overall_ok=false`（`cf_drift_rate` NaN）。週次 `n_bets`=**2**。`race_decision.csv`: **BET=47**・**NO_BET=1**。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260601_p0b_2026w22_check_weekly_operation_status.json`。primary メタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260601-221724/`。乖離監査 `prediction_source_divergence_20260601_p0a_w22.json`（`warnings=[]`）。証跡 [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md)。**別ホスト本番**の `artifacts/models` 同期・`docker compose restart api` は運用側で実施すること（`operations-guide.md` §5.1.3）。 |

P0-A 実施記録（2026w14・2026w15）と 2026w14 運用フォロー記録は本書末尾「詳細実施ログ」に移動した。

#### P0-B.3 任意項目の採用方針（合意済みデフォルト）

以下は **コード変更なし**の運用解釈として固定する。仕様を変える場合は本節と `operations-guide.md` §3.7.1 を同時更新すること。

1. **補正係数が NaN の週**（`roi_confirmed=0` 等）: **補正対象外**とみなす。前週係数の暗黙適用や 0 への丸めはしない。UI・集計では null/N/A 表示を前提とする。
2. **ゲート付き shadow**（`operations-guide.md` §3.6.3）: **設定変更直後・新週初回・インシデント調査時**に限り実施する。**平常監査は §3.6.2 の軽量バッチで足りる**とする（毎週の必須化はしない）。

### M6 フォロー（手続完了・運用チェックリストとの関係）

#### M6 手続・ゲート

- **P0-A の `[ ]`**: **新週データ到達後にのみ**実施するテンプレートである。未到達週にチェックを付けないのが正しい。手順正本は [`operations-guide.md`](operations-guide.md) §3.1.1
- **新週到達**: 2026w16 は **2026-04-21**、**2026w17** は **2026-04-28**、**2026w18** は **2026-05-06**、**2026w19** は **2026-05-13**、**2026w20** は **2026-05-22**、**2026w21** は **2026-05-25**、**2026w22** は **2026-06-01** に P0-A 実施済み（`results-history` §6.17〜§6.21・§6.26）。次 placeholder は **2026w23**（P0-B.1）
- **T5-8**: ゲート記録手続と M3 位置づけを [`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §1 に固定済み
- **T3-5**: `strategy-and-roadmap.md` の正本同期ルール。P4-3 トラックの「未完了タスク」ではない
- **週次アンサンブル比率セレクタ**: P4-1 ではスコープ外。再開時の索引は同証跡 §2

#### P4-4 関連

- **単列 TOML**: `profitability_runner` **11 本完走**（[`p44_sc_ablation_profitability_full_run_20260410.md`](../analysis/evidence/p44_sc_ablation_profitability_full_run_20260410.md)）。実走後は `artifacts/models` が最終ランで上書きされる点に注意
- **段階 2（組み合わせ 3 本）**: 実走・数値集約は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)。本番 Stage1 比較は同証跡 §4
- **c02 追加探索（2026-04-19）**: (A) `sc_equipment_change` 落とし、(B) `include_prev_k_pilot = true` いずれも現行 c02 より劣化。**c02 列構成は当面維持**。証跡: [`feature_exploration_c02_20260419.md`](../analysis/evidence/feature_exploration_c02_20260419.md)
- **c02 採用（§3.4）**: 進行記録 [`p44_c02_adoption_section34_20260411.md`](../analysis/evidence/p44_c02_adoption_section34_20260411.md)。本番主レーンメタ（E）は c02 メタ CSV。`build_meta_dataset` の `--config` は c02 `high_n_cell` TOML。Stage1 ゲート再現 TOML 正本は `configs/backtest/p44_stage2_high_n_cell/*_ev030_slip003.toml`。感度 TOML は `p44_stage2_ev_threshold_low_extend/`・`p44_stage2_min_odds_sensitivity/`・`p44_stage2_slippage_extend/`・`p44_stage2_gate_explore/` を参照

#### 3 脚・アンサンブル研究

- **3 脚（LGBM+XGB+Cat）**: Stage A/B 完走（2026-04-16〜17）。脚数切り分け実験で **logloss は脚数によらず不変**（0.2055〜0.2057）。**棚上げ**。再開条件: 新特徴・新モデル追加時（[`ensemble_leg_isolation_plan_20260419.md`](../analysis/evidence/ensemble_leg_isolation_plan_20260419.md) §9–§10）
- **P5-1（異種モデルアンサンブル）**: GBDT 族の多様性不足を踏まえ、異なる帰納バイアスのモデルで OOF スタッキングを研究。PyTorch 導入済み。正本: `future-work-track.md` §8・**§8.5**。**完了**: b3 正本再実行・`ensemble_diverse_meta_c` 感度・Phase B **単系脚 b3→b2→b1** 実走と集計（[`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md) §5・2026-04-21）、[`future-work-track.md` §8.6](../spec/future-work-track.md)。**次（詳細計画）**: [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md) — **主軸は特徴・本番近似メタ（ワークストリーム A）**、P5-1 は仮説付き限定実験・任意 **b4**（事前ゲートあり）。**ワークストリーム B1（D2 の Ridge / ET 単脚切除）**: **2026-04-21 実走完了**（[`p51_b1_d2_leg_removal_ablation_20260421.md`](../analysis/evidence/p51_b1_d2_leg_removal_ablation_20260421.md) §6–§7）。**B2（D2 の meta_c 0.5/0.1）**: 同日実走完了（[`p51_b2_d2_meta_c_sensitivity_20260421.md`](../analysis/evidence/p51_b2_d2_meta_c_sensitivity_20260421.md)）。**B3（D2 の ridge_c 0.5/2.0）**: 同日実走完了（[`p51_b3_d2_ridge_c_sensitivity_20260421.md`](../analysis/evidence/p51_b3_d2_ridge_c_sensitivity_20260421.md)）。**b4 全科**（[`diverse_b4_ridge_et_mlp_all_phase_b.toml`](../../configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml)）: 事前ゲート・起動記録 [`p51_b4_run_gate_and_launch_20260421.md`](../analysis/evidence/p51_b4_run_gate_and_launch_20260421.md)（2026-04-21 `profitability_runner` 起動・**長時間**・完了後に同証跡 §5 へ `run_dir` 等を追記）。Phase A 対照は [`p51_sequential_d2_c02_and_config_20260419.md`](../analysis/evidence/p51_sequential_d2_c02_and_config_20260419.md)。**T6-10 ペア脚（LGBM + 単一異種）**: 計画 [`p51_pairwise_leg_screening_plan_20260422.md`](../analysis/evidence/p51_pairwise_leg_screening_plan_20260422.md)。**2026-04-23** — TOML 3 本・優先度順 1〜3（ridge / extra_trees / mlp）実走・順 4〜6 打ち切り: [`p51_t6_10_pair_leg_screening_runs_20260423.md`](../analysis/evidence/p51_t6_10_pair_leg_screening_runs_20260423.md)

---

## Doctrine Integration 週次キュー（W1–W4）

**正本**: [`work/plan/doctrine-integration-plan.md`](../../work/plan/doctrine-integration-plan.md) §7.2、[`doctrine-integration-runbook.md`](../../work/plan/doctrine-integration-runbook.md)、[`doctrine-integration-checklist.md`](../../work/plan/doctrine-integration-checklist.md)

**起算**: W1 = **2026-06-01**（月）。Gate 1 合議 = **W4（2026-06-22 週）**。

### 毎週の推奨実行順（層 A）

1. **本番週次** — `configs/portfolio/budget_profile_5000_180000.toml`（`staking_mode=fractional_kelly`・`kelly_fraction=0.125`）
2. **Shadow Kelly** — `budget_profile_5000_180000_shadow_kelly_full.toml` + `--variant-label shadow_kelly_full`
3. **P1 差分 JSON** — `scripts/run_shadow_kelly.sh` または `compare_shadow_kelly_week.py`
4. **auto-halt / P13** — `YYYYwWW_auto_halt_precheck.json` と週次 JSON 内 `doctrine_alignment`
5. **zone_share**（W1–W2）— `uv run task analysis:summarize-doctrine-zone-share`（観測専用）

**禁止**: 層 B replay で本番 `progress.json` を上書きしない（runbook §0.8.2）。

### W1–W4 タスク分解

| 週     | 日付目安                   | Phase / ゲート                | 必須作業                                                | 完了条件                          | 消化       |
| ------ | -------------------------- | ----------------------------- | ------------------------------------------------------- | --------------------------------- | ---------- |
| **W1** | 2026-06-01〜 (**2026w23**) | P1 Shadow 開始 / P7 / P2 観測 | prod + shadow 週次・P13 初回・zone_share 出力           | Shadow ROI が prod ±5% 内（記録） | ⏳ DB 0 件 |
| **W2** | 2026-06-08〜 (**2026w24**) | P4 Baseline 確認              | 週次継続・P4 forward は **α=0.0 記録のみ**              | Optuna Baseline ±2% 内（層 B 済） | ⏳ DB 0 件 |
| **W3** | 2026-06-15〜 (**2026w25**) | P1 半移行準備                 | Shadow 4 週集計・⅛ Kelly 合議                           | 採用ゲート 4 週 PASS 判定         | ⏳ DB 0 件 |
| **W4** | 2026-06-22〜 (**2026w26**) | **Gate 1 セッション B** / P13 | 三者合議（w23–w24 連続2週 PASS 後）・doctrine_alignment | Gate 1 checklist §3.1 PASS        | ⏳ DB 0 件 |

### 層 B follow-up キュー消化（2026-05-28 更新）

DB 待ち以外で着手可能だった follow-up を消化した。

| タスク                                    | 状態 | 証跡                                                                                                                                                                                                                                                                                     |
| ----------------------------------------- | ---- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P4 Hard Optuna 50t + 層 B replay + gate10 | ✅   | [hard bounded](../analysis/evidence/doctrine_integration_P4_hard_bounded_20260528.md)（gate10 **未達**・Firm 維持） / [methodology](../analysis/evidence/doctrine_integration_P4_portfolio_opt_methodology_20260528.md)                                                                  |
| P10 §5.10.4 DECISION READ 01-04           | ✅   | [decision read](../analysis/evidence/doctrine_integration_P10_decision_read_20260527.md)                                                                                                                                                                                                 |
| P13 思想整合 UI（ダッシュボード統合）     | ✅   | `/pro#doctrine-alignment` · Dev `/dev/pro` 週次タブ · `V2DoctrineAlignmentPanel` — [evidence](../analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md) · [webui-guide §9.12.7](../spec/webui-guide.md#9127-p13-思想整合doctrine_alignmentの載せ方)（2026-05-28） |
| 正本同期 `system-design.md` §5.1 器分離   | ✅   | [§5.1](../spec/system-design.md#51-成果物契約)                                                                                                                                                                                                                                           |
| Storybook 導入 + 3 コンポーネント stories | ✅   | [storybook](../analysis/evidence/doctrine_integration_P17_storybook_20260527.md)                                                                                                                                                                                                         |
| P3 Prod GO（kl_filter 本番 ON）           | ✅   | [prod go](../analysis/evidence/doctrine_integration_P3_prod_go_20260527.md) / [minutes](../analysis/evidence/doctrine_integration_gate2_p3_council_minutes_20260527.md)                                                                                                                  |

### C#25 BetTypeSpec — 実装キュー（2026-06-01 · spec 完了）

**正本**: Plan §5.1.6 · [`optimization-design.md`](../spec/optimization-design.md) §10.8.2–§10.8.3 · checklist §4.29 · [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)

| 段階      | 内容                                                              | 状態 | 完了条件                                                                                                                                                                                                                          |
| --------- | ----------------------------------------------------------------- | ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 合議      | C#25 案 A 可決                                                    | ✅   | [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)                                                                                                                             |
| spec      | optimization / webui / glossary / system-design / operations 転記 | ✅   | 本節 + checklist §4.29                                                                                                                                                                                                            |
| 実装      | `bet_type_spec.py` + `_compute_bet_amount(bet_type=...)`          | ✅   | `tests/unit/analysis/test_bet_type_spec.py` · `tests/unit/services/test_prediction_service_bet_type_spec.py`                                                                                                                      |
| 層 B      | replay v1 / v1.1 再 replay                                        | ✅   | [v1 FAIL](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_20260602.md) · [v1.1 FAIL](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md) · **OFF 維持**                             |
| 改定合議  | v1 FAIL 後 **案 B 可決**（v1.1）                                  | ✅   | [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_v1_1_council_minutes_20260602.md)                                                                                                                        |
| 案 C 合議 | **採用可決**（投入経路）                                          | ✅   | [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) · v1.1 のみ ON は **否決**                                                                                         |
| 案 C      | 予算中立化 + 層 B replay                                          | ✅   | [design](../analysis/evidence/doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md) · [layer B PASS](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)                      |
| staging   | env 反映 + PAT 観察                                               | ⏳   | [staging](../analysis/evidence/doctrine_integration_bet_type_spec_staging_20260602.md) env **完了** · PAT **w23 まで**                                                                                                            |
| prod GO   | 三者合議 + NAS 反映                                               | ⏳   | [minutes](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md) **可決** · NAS `.env` **未反映** · [evidence](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) |

**Gate 1（層 A）不要**。R#21 完全整合は **実装 + 層 B PASS** 後。

起動: `uv run task web:storybook`（port 6006）。ビルド: `uv run task web:storybook:build`。

### P4 ポートフォリオ最適化 — 改善バックログ（2026-05-28・未着手）

層 B gate10 未達の根因整理: [methodology](../analysis/evidence/doctrine_integration_P4_portfolio_opt_methodology_20260528.md)。**本番 TOML 置換の前提にはしない**。

| ID       | 内容                                          | 状態 |
| -------- | --------------------------------------------- | ---- |
| P4-OPT-1 | `mvp_weekly` holdout 窓を objective に追加    | ✅   |
| P4-OPT-2 | OOF top-K → replay で gate10 連動 best 選定   | ✅   |
| P4-OPT-3 | Hard 段階の bounds 内 doctrine 常時ペナルティ | ✅   |
| P4-OPT-4 | trial 1 / 36 / Firm の横並び replay 監査      | ✅   |

### Dev UI follow-up キュー（2026-05-28 完了）

正本: [`webui-guide.md` §9.11](../spec/webui-guide.md#911-dev-ui--閲覧専用デバッグ-ui) · 性能ダッシュボードは [`§9.12`](../spec/webui-guide.md#912-性能ダッシュボードperformance-dashboard) / [`performance-dashboard-design.md`](../spec/performance-dashboard-design.md)。**vessel ではない** PRO 閲覧専用 UI。ライト本文 + 黒ヘッダー/フッター。`VANGUARD_DEV_UI_ENABLED=1` 時のみ `/dev/*` 到達可。モバイル不可。`/pro` から導線なし。

| 段階   | 内容                                                                             | 状態 |
| ------ | -------------------------------------------------------------------------------- | ---- |
| Dev-0  | env + middleware + `DevLayoutShell`                                              | ✅   |
| Dev-1  | `/dev/pro/race/[id]` + 内部数値パネル + readOnly                                 | ✅   |
| Dev-2  | `/dev/pro` + `/dev/pro/races` + `/dev/pro/performance`                           | ✅   |
| Dev-3  | settings preview / predictions / doctrine                                        | ✅   |
| Dev-4  | API debug フィールド（任意・サーバー側ゲート）                                   | ✅   |
| Perf-0 | 性能ダッシュボード設計正本（`performance-dashboard-design.md` + §9.12）          | ✅   |
| Perf-1 | Dev `/dev/pro/performance` — 券種別・ローリング・traceability（既存 weekly API） | ✅   |
| Perf-2 | `performance_dashboard.json` + Dev タブ UI（MVP）                                | ✅   |
| Perf-3 | Pro ホーム要約カード（verdict のみ）                                             | ✅   |

正本: [`performance-dashboard-design.md`](../spec/performance-dashboard-design.md) · [`webui-guide.md` §9.12](../spec/webui-guide.md#912-性能ダッシュボードperformance-dashboard) · 実装証跡 [`doctrine_integration_P17_performance_dashboard_impl_20260528.md`](../analysis/evidence/doctrine_integration_P17_performance_dashboard_impl_20260528.md)

Perf-4 完了（2026-05-28）— [impl](../analysis/evidence/doctrine_integration_Perf4_impl_20260528.md)。Perf-5（競馬場×距離・4プリセット BT）は次四半期候補。**再生成**: `uv run task analysis:build-performance-dashboard`（週次パイプライン完了時も自動実行）。

### 週次コマンド（プレースホルダ `YYYYwWW`）

```bash
# 1. 本番
uv run task analysis:run-weekly-pipeline -- \
  --week-label YYYYwWW \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000.toml

# 2. Shadow Kelly
uv run task analysis:rerun-portfolio-audit-week -- \
  --week-label YYYYwWW \
  --run-meta-path <primary 週次 JSON の run_meta_path> \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml \
  --variant-label shadow_kelly_full \
  --no-sync-run-meta

# 3. 一括（preflight + prod + shadow + 差分 + Gate1 進捗）
bash scripts/run_doctrine_layer_a_weekly.sh YYYYwWW
```

詳細: [doctrine_integration_W1_ops_readiness_20260525.md](../analysis/evidence/doctrine_integration_W1_ops_readiness_20260525.md)

### PR / ブランチ

| 項目           | 状態                                                                                                                                                                               |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| マージ済 PR    | `#1` P1 ⅛ Kelly（2026-05-25）/ `#2` W0 follow-up（2026-05-26）/ `#3` P17 Stage 1 API（2026-05-26）/ `#4` P17 Stage 2 frontend（2026-05-26 `@26ec025`）→ `main`                     |
| 次 PR 候補     | P0 w22・Doctrine W1 週次（DB 到達後）/ Gate 1 セッション B                                                                                                                         |
| チェックリスト | [doctrine-integration-checklist.md](../../work/plan/doctrine-integration-checklist.md) — **P4 Hard 層 B 2026-05-28**（gate10 未達・Firm 維持）/ P10 READ / P13 UI / **P3 Prod GO** |

### P17 Stage 3 試用 kickoff（DB 不要）

**PR #4 マージ済**（2026-05-26 `@26ec025`）。正本: runbook §17 Stage 3 / [kickoff evidence](../analysis/evidence/doctrine_integration_P17_stage3_trial_kickoff_20260526.md)。

| 区分 | 確認内容                                                                                                               |
| ---- | ---------------------------------------------------------------------------------------------------------------------- |
| 起動 | `docker compose up` → legacy ヘッダー「v2 UI（試用）」または `/v2` 直アクセス                                          |
| PRO  | セッション宣言 → ダッシュボード（shrink / auto-halt）→ レース詳細（理由ラベル）→ 設定（mutation preview 2 段階ガード） |
| PLAY | セッション開始・残額 → レース予測（`session_mode=play`）→ 設定（読み取り専用）                                         |
| 分離 | `uv run pytest tests/unit/test_play_session_isolation.py -v` を PASS                                                   |
| 完了 | 1 週試用後 `P17_ux_review_<yyyymmdd>.md` を起票（運用責任者 1 名以上）                                                 |

### データ到達待ち（2026-06-01 プローブ・正本 JSON 更新済）

**機械可読正本**: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（`generated_at` 反映のためリポジトリにコミットすること）。

| キュー      | 週      | DB 出走行                                             | 次アクション                                                                                            |
| ----------- | ------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| P0-B.1      | 2026w22 | **705 行**（2026-05-25〜05-31） — **2026-06-01 完走** | [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md) · `mvp_weekly/2026w22.json` |
| Doctrine W1 | 2026w23 | **0 件**（2026-06-02 プローブ） — 実行保留            | [`p0a_w23_prep_20260602.md`](../analysis/evidence/p0a_w23_prep_20260602.md) · `w1_ready=true` 後層 A    |

### 関連 evidence（W0 完了分）

- Gate 1 リハーサル: [doctrine_integration_gate1_rehearsal_20260525.md](../analysis/evidence/doctrine_integration_gate1_rehearsal_20260525.md)
- P4 方針（Baseline 固定）: [doctrine_integration_P4_policy_council_20260525.md](../analysis/evidence/doctrine_integration_P4_policy_council_20260525.md)
- §10 延期日程: [doctrine_integration_s10_deferred_council_schedule_20260525.md](../analysis/evidence/doctrine_integration_s10_deferred_council_schedule_20260525.md)
- P16 Stage 0 ラベル: [doctrine_integration_P16_stage0_labels_20260525.md](../analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md)
- Gate 1 セッション A: [doctrine_integration_gate1_council_minutes_20260525.md](../analysis/evidence/doctrine_integration_gate1_council_minutes_20260525.md)
- 層 A forward 進捗: [doctrine_integration_gate1_forward_20260525.md](../analysis/evidence/doctrine_integration_gate1_forward_20260525.md)
- forward 週マップ復帰: [doctrine_integration_forward_week_revert_20260525.md](../analysis/evidence/doctrine_integration_forward_week_revert_20260525.md)
- P17 着手: [doctrine_integration_P17_kickoff_minutes_20260525.md](../analysis/evidence/doctrine_integration_P17_kickoff_minutes_20260525.md)
- P17 Stage 0a: [doctrine_integration_P17_stage0a_inventory_20260526.md](../analysis/evidence/doctrine_integration_P17_stage0a_inventory_20260526.md)
- P17 Stage 0b 可決: [doctrine_integration_P17_stage0b_council_minutes_20260526.md](../analysis/evidence/doctrine_integration_P17_stage0b_council_minutes_20260526.md)
- P17 Stage 1 API: [doctrine_integration_P17_stage1_api_20260526.md](../analysis/evidence/doctrine_integration_P17_stage1_api_20260526.md)
- P17 Stage 2 frontend: [doctrine_integration_P17_stage2_frontend_20260526.md](../analysis/evidence/doctrine_integration_P17_stage2_frontend_20260526.md)
- P17 Stage 3 kickoff: [doctrine_integration_P17_stage3_trial_kickoff_20260526.md](../analysis/evidence/doctrine_integration_P17_stage3_trial_kickoff_20260526.md)
- P17 v3.0 ビジュアル方針: [doctrine_integration_P17_visual_design_policy_20260526.md](../analysis/evidence/doctrine_integration_P17_visual_design_policy_20260526.md)
- P0/w23 データ待ち: [doctrine_integration_p0_w22_data_wait_20260526.md](../analysis/evidence/doctrine_integration_p0_w22_data_wait_20260526.md)
- OTP 運用締め（2026-06-01）: [otp_ops_recommended_sequence_20260601.md](../analysis/evidence/otp_ops_recommended_sequence_20260601.md) · OTP-D3: [otp_d3_tau_phase_d_20260601.md](../analysis/evidence/otp_d3_tau_phase_d_20260601.md)
- OTP-E Sprint 1–3（2026-06-01）: [sprint1](../analysis/evidence/otp_e_trajectory_sprint1_20260601.md) · [sprint2 IC](../analysis/evidence/otp_e_trajectory_sprint2_ic_w19_w21_20260601.md) · [sprint3](../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md) · 設計 §7.2 [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md)
- P8 Phase 8.A–B: [distance_change_signed](../analysis/evidence/doctrine_integration_P8_distance_change_signed_20260527.md) / [kickoff prep](../analysis/evidence/doctrine_integration_P8_kickoff_prep_20260527.md)
- P9 Phase 1 本学習: [phase1](../analysis/evidence/doctrine_integration_P9_phase1_20260527.md)
- P14 PL ベンチ: [benchmark](../analysis/evidence/doctrine_integration_P14_pl_shadow_benchmark_20260527.md)
- P5 Stage 2: [stage2 sweep](../analysis/evidence/doctrine_integration_P5_stage2_shadow_sweep_20260527.md) / [FNR layer B](../analysis/evidence/doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)
- P10 DECISION READ: [decision read](../analysis/evidence/doctrine_integration_P10_decision_read_20260527.md)
- P13 UI: `/pro#doctrine-alignment` + Dev `/dev/pro` 週次タブ — [dashboard integration](../analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md)（専用ルート廃止 2026-05-28）
- Storybook: [storybook](../analysis/evidence/doctrine_integration_P17_storybook_20260527.md)

---

## 実行コマンド

| 用途                           | コマンド                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 品質一括                       | `uv run task quality`                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 型チェック                     | `uv run task typecheck`                                                                                                                                                                                                                                                                                                                                                                                                                    |
| テスト                         | `uv run task test`                                                                                                                                                                                                                                                                                                                                                                                                                         |
| 週次実行（primary + shadow）   | `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --count-for-cg1`                                                                                                                                       |
| 週次判定確認                   | `uv run task analysis:check-weekly-operation-status -- --week-label "<YYYYwWW>"`（スナップショットのみ: `--output-json <path> --no-fail-on-check`）                                                                                                                                                                                                                                                                                        |
| 予測ソース乖離監査             | `uv run task analysis:audit-prediction-source-divergence -- --predictions-meta-path "<predictions_meta.csv>" [--max-races 100] --output-path "artifacts/monitoring/prediction_source_divergence_<YYYYMMDD>.json"`（手順・閾値: `operations-guide.md` §5.2.2。Stage1/Meta 更新後・新週 P0 完了後）                                                                                                                                          |
| 帯別スリッページ再キャリブ     | `uv run task analysis:calibrate-band-slippage -- --audit-path "<slippage_band_audit.csv>" [--run-name-regex "<re>"] [--min-bets-per-band 30] --output-path "<json>"`（手順・正本 CSV 例: [`slippage-30plus-recalibration-20260330.md`](../analysis/evidence/phase45/slippage-30plus-recalibration-20260330.md) §6）                                                                                                                        |
| 多週 shadow 監査               | `operations-guide.md` §3.6（`--comparison-output-dir`、長期 `WEEKS`、運用ゲート付き例）。`uv run task analysis:run-weekly-shadow-batch -- ...`                                                                                                                                                                                                                                                                                             |
| メタ再学習                     | `uv run task analysis:meta-model-run -- --config <TOML>`                                                                                                                                                                                                                                                                                                                                                                                   |
| P4-4 メタ鎖（本番近似）        | `uv run task analysis:p44-ablation-meta-chain -- [--dry-run] [--fair-compare] [--include-baseline]`（`methodology-and-metrics.md` §5.3.2 段階 1b・[`p44_sc_ablation_meta_proximate_20260411.md`](../analysis/evidence/p44_sc_ablation_meta_proximate_20260411.md)・段階 2 横断は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)）                                           |
| P4-4 段階 2 TOML 生成          | `uv run task analysis:generate-p44-stage2-combination-configs`（`configs/backtest/generated_p44_sc_ablation_stage2/manifest.csv`）                                                                                                                                                                                                                                                                                                         |
| P4-4 ポートフォリオ プロキシ   | `uv run task analysis:p44-portfolio-from-predictions -- --predictions <predictions.csv> --output-dir <dir> [--split-date <YYYY-MM-DD>]`（8 券種・[`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) §3・§3.2）                                                                                                                                                                  |
| 単レース決済・連系補助         | `uv run task analysis:export-settlement-payouts-supplement -- --predictions-path <predictions.csv> --output-path <combo.csv>` → `analysis:single-race-opt-experiments` に `--with-settlement --settlement-payouts-csv <combo.csv>`（詳細は `optimization-design.md` §6.3）                                                                                                                                                                 |
| MVP 週次サマリ再生成           | `uv run python scripts/mvp_weekly_summary.py --week-label "<YYYYwWW>" --run-meta-path <run_meta.json> --correction-summary-path <summary.json> [--count-for-cg1] [--metrics-by-bet-type-path <json>] [--progress-path ...]`。**直前週の** `mvp_weekly/<week>.json` の `run_meta_path` / `correction_summary_path` を流用するとよい（[`local_ops_closure_batch_20260411.md`](../analysis/evidence/local_ops_closure_batch_20260411.md) §2） |
| progress 週範囲スライス        | `uv run task analysis:extract-progress-entries-by-week -- --input-path <progress.json> --output-path <out.json> [--week-from <YYYYwWW>] [--week-to <YYYYwWW>]`（guardrail 比較週の揃え・[`local_ops_closure_batch_20260411.md`](../analysis/evidence/local_ops_closure_batch_20260411.md) §4）                                                                                                                                             |
| shadow 週次比較レポート再集計  | `uv run task analysis:build-shadow-weekly-comparison-report`（`*_shadow_comparison.csv` から `summary.md` / `summary.csv` を再生成）                                                                                                                                                                                                                                                                                                       |
| OTP τ replay（Post-D3）        | `uv run task analysis:runtime-profile-replay`（成果物例: `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_w19_w21_post_d3_20260601.json`）                                                                                                                                                                                                                                                                                      |
| OTP-E 軌道プローブ（単レース） | `uv run task analysis:otp-e-trajectory-probe -- <race_id> [--tau-minutes 29]`                                                                                                                                                                                                                                                                                                                                                              |
| OTP-E IC バッチ（w19–21）      | `uv run task analysis:otp-e-trajectory-ic-w19-w21`                                                                                                                                                                                                                                                                                                                                                                                         |
| OTP-E Sprint 3 一括            | `uv run task analysis:otp-e-trajectory-sprint3`（holdout 無し: `--regenerate-join`）                                                                                                                                                                                                                                                                                                                                                       |

### 詳細実験コマンド索引（archive 完全転記）

運用正本の可読性を保ちながら、archive 由来の再現コマンド識別子を欠落なく保持するための索引である。

```bash
# 週次・監査
uv run task analysis:calibrate-band-slippage -- --audit-path <slippage_band_audit.csv> --run-name-regex "<re>" --min-bets-per-band 30 --output-path <json>
uv run task analysis:audit-prediction-source-divergence -- --predictions-meta-path <predictions_meta.csv> --max-races 100 --output-path artifacts/monitoring/prediction_source_divergence_<YYYYMMDD>.json
uv run task analysis:check-backtest-data-readiness -- --config <TOML>
uv run task analysis:build-shadow-weekly-comparison-report -- --week-from <YYYYwWW> --week-to <YYYYwWW>
uv run python scripts/mvp_weekly_summary.py --week-label <YYYYwWW> --run-meta-path <run_meta.json> --correction-summary-path <summary.json> --count-for-cg1
uv run task analysis:extract-progress-entries-by-week -- --input-path <progress.json> --output-path <sliced.json> --week-from <YYYYwWW> --week-to <YYYYwWW>
uv run task analysis:build-shadow-weekly-comparison-report
# validate-single-race-shadow-guardrails: 既定 --min-n-bets-ratio 0.5。採用ラインは本書 P2-7.1
uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path <primary_progress.json> --shadow-progress-path <shadow_progress.json> --week-from <YYYYwWW> --week-to <YYYYwWW> --output-json <path> [--no-fail-on-check]
uv run task analysis:single-race-opt-experiments -- --config <TOML>
uv run python scripts/check_weekly_operation_status.py --week-label <YYYYwWW>
uv run python scripts/run_weekly_pipeline.py --week-label <YYYYwWW> --run-config-path <primary.toml> --shadow-config-path <shadow.toml>

# P4-1（旧 P2-4 含む）/ P3-4 探索
uv run task analysis:screening-ensemble
# 3 脚 Stage A 粗スクリーニング（LGBM 重み × Cat 副系シェア、T1-5 外はスキップ）— 詳細は p41_three_leg_backtest_plan_20260411.md §3 フェーズ 1
uv run task analysis:screening-ensemble -- --include-xgboost --lgbm-weights 0.7 0.8 0.9 0.92 0.94 0.96 0.98 --catboost-share-grid 0.3 0.5 0.7 --output-dir artifacts/feature_exploration/ensemble_screening_3leg
# 3 脚 profitability 格子 TOML 生成（`configs/backtest/generated_ensemble_three_leg/*.toml` は gitignore・manifest は同ディレクトリ）
uv run task analysis:generate-ensemble-three-leg-configs -- --strategy-1x1
uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/ensemble_three_leg/unified_opt_best_t67_fsd21_three_leg_phase0_w090_s050.toml --output-root artifacts/backtest
# 順次パイプライン (phase0 / screening / generate / phase2 を --steps で指定。既定は screening,generate。--dry-run でコマンドのみ)
uv run task analysis:ensemble-three-leg-pipeline -- --dry-run --steps phase0,screening,generate,phase2
uv run task analysis:ensemble-three-leg-pipeline -- --steps screening,generate
# phase2: 先に generate 後、`--phase2-limit 3` などで manifest 先頭から profitability_runner を連続実行
uv run python scripts/run_ensemble_three_leg_pipeline.py --steps phase2 --phase2-limit 3 --output-root artifacts/backtest
# phase2 再開: 先頭 N 行をスキップして残りだけ実行 (--phase2-limit -1 で offset 以降すべて)
uv run python scripts/run_ensemble_three_leg_pipeline.py --steps phase2 --phase2-offset 3 --phase2-limit -1 --output-root artifacts/backtest
# PASS 6 セルのみ本番相当戦略グリッドで phase2（出力先 manifest は別ディレクトリ）
uv run python scripts/generate_ensemble_three_leg_profitability_configs.py --output-dir configs/backtest/generated_ensemble_three_leg_pass_full_strategy --only-run-names unified_opt_best_t67_fsd21_3leg_w094_s070 unified_opt_best_t67_fsd21_3leg_w092_s050 unified_opt_best_t67_fsd21_3leg_w094_s050 unified_opt_best_t67_fsd21_3leg_w090_s030 unified_opt_best_t67_fsd21_3leg_w096_s050 unified_opt_best_t67_fsd21_3leg_w094_s030
uv run python scripts/run_ensemble_three_leg_pipeline.py --steps phase2 --phase2-limit -1 --manifest configs/backtest/generated_ensemble_three_leg_pass_full_strategy/manifest.csv --output-root artifacts/backtest
uv run python scripts/screening_meta_single_columns.py --config <TOML> --candidate-columns-csv <csv> --candidate-field column_name --output-dir <out_dir>
uv run python scripts/screening_meta_feature_groups.py --config <TOML> --output-dir <out_dir>
uv run python scripts/build_feature_selection_decision_table.py --input-dir <out_dir> --output-path <table.csv>
uv run python scripts/screening_sklearn_reference_selectors.py --train-end-date <YYYY-MM-DD> --output-dir <out_dir>

# P3-5 / P3-6 蒸留・可変重み
uv run python scripts/run_p3_5_distillation_baseline.py
uv run python scripts/evaluate_p3_5_distillation_acceptance.py
uv run python scripts/run_p3_5_predictions_redesign.py --predictions-path <predictions.csv> --seed <seed> --output-dir <out_dir>
uv run python scripts/select_p3_6_dynamic_blend_weight.py --report-json <report.json> --output-json <dynamic_weight_selection.json>
uv run python scripts/validate_single_race_shadow_guardrails.py --primary-progress-path <primary_progress.json> --shadow-progress-path <shadow_progress.json> --output-json <validation.json>
uv run python scripts/run_single_race_opt_experiments.py --config <TOML>

# P4-4 単列 ablation → メタ鎖（本番近似・DB 要・長時間）
uv run task analysis:p44-ablation-meta-chain -- --dry-run
uv run task analysis:p44-ablation-meta-chain -- --fair-compare
uv run task analysis:generate-p44-stage2-combination-configs
uv run python scripts/p44_run_ablation_meta_chain.py --manifest configs/backtest/generated_p44_sc_ablation_stage2/manifest.csv --include-baseline --fair-compare
uv run task analysis:p44-portfolio-from-predictions -- --predictions <predictions.csv> --output-dir artifacts/portfolio_opt/p44_proxy/<label>
uv run task analysis:p44-portfolio-from-predictions -- --predictions <predictions.csv> --output-dir artifacts/portfolio_opt/p44_proxy_split20250401/<label> --split-date 2025-04-01

# 最適化・分析補助
uv run task analysis:run-m3-flow -- --jobs 4 --trials 30
uv run python scripts/run_m3_calibration_optimization.py --config <TOML>
uv run python scripts/analyze_slippage.py --predictions <predictions.csv> --output-dir <out_dir>
uv run python scripts/evaluate_runtime_profile_replay.py --config <profile.toml> --week-from <YYYYwWW> --week-to <YYYYwWW>
uv run task analysis:check-rolling -- --config <TOML> --predictions <predictions.csv> --window-weeks 8 --strict
uv run python scripts/run_seed_robustness.py --config <TOML>
```

## 完了条件

### P0（新週到達後）

1. `weekly_summary` と `progress.json` が対象週で更新されること
2. `traceability.data_range` が対象週を指し、`monitoring_status=ok` を維持すること
3. `recommended_action` が `continue` または `shrink` であること（`stop` でないこと）
4. `rollback_reason` が `*_streak` の stop 系へ再遷移していないこと

### P1（監査・深化・オンデマンド）

カレンダー週ごとに以下 4 作業を**すべて完了することを義務付けない**。新週到達ごとの **P0** が運用ゲートの正である。以下は**メタ再学習・設定変更・合議・インシデント調査**など、必要になったときに実施する（多週比較の正本はバックテスト・shadow バッチのいずれかでよい）。

1. 週次パイプラインに相当する更新が必要な場合の primary/shadow 実行（通常は P0 に包含）
2. 多週 shadow または履歴レンジにわたる比較（`operations-guide.md` §3.6）
3. メタ再学習（スケジュールまたは変更駆動）
4. 閾値/合議確認

完了の目安:

1. 実施した作業に対応する成果物（`mvp_weekly/<week>.json`、`shadow_comparison/summary.md`、`run_meta.json` 等）が更新されていること
2. 監査結果で NG がある場合は理由を記録し、次の新週または再実行の条件を明記すること

#### P1 作業と完了判定（参照）

| ID   | 作業                     | 完了判定（実施した場合）                  |
| ---- | ------------------------ | ----------------------------------------- |
| P1-1 | 新週パイプライン（運用） | P0 と同様に `mvp_weekly/<week>.json` 更新 |
| P1-2 | 多週 shadow 監査         | `shadow_comparison/summary.md` 更新       |
| P1-3 | メタ再学習               | 新しい `run_meta.json` 生成               |
| P1-4 | 閾値/合議確認            | 集約比較の判定列更新                      |

## 残課題

### P2（運用強化）

- `P2-4`: **P4-1 に統合**（旧タイトル: CatBoost アンサンブル推論バンドル設計）。CatBoost 単脚の切り分けログは本書「詳細実施ログ」内の **P2-4** 見出しを参照。今後の実装・比率最適化・XGB 追加は `docs/spec/future-work-track.md` §3 の **T1-x** のみを正本とする
- `P2-6`: **`single_race_opt` 運用仕上げ（完了・2026-04-11 正本同期）**。実装・プリセット外部化・監査ログは完了済みである。手順・Step チェックの転記は `docs/analysis/evidence/archive/next-actions.md` §P2-6（全 Step 済）および `docs/analysis/evidence/single-race-mode-integration-20260331.md`。`operations-guide.md`（単体モード監査・**§5.2.1** Step5 guardrail）と `docs/spec/webui-guide.md`（`strategy_mode`・プリセット正本）と矛盾しないことを正本とする
- `P2-7`: **専用予測モデル再最適化 — Step1〜4・オフライン検証は完了**。残るのは **Step5（段階導入の運用証跡）**のみである。実装・コマンド・週次 JSON 記録の正本は `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md`。**新週ごとの必須化はしない**が、`milp` 等を評価するときは下記 **P2-7.1** を実施し、判定を 1 行でも evidence に残す
- `P2-8`: UI 分前バケット + オッズ帯補正の運用化（完了）

#### P2-7.1 Step5 運用チェックリスト（`single_race_opt` 段階導入）

**目的**: `long_horizon` への副作用なく、`selector_mode`（例: `milp`）の効果を週次成果物で追跡する。`P0-A` の週次パイプラインと**同じ `week-label`**でよい。

**全 5 項目完了済み（2026-04-16）**。milp 試行 → greedy 復元 → 再整合を実施。証跡: [`step5_shadow_milp_audit_20260416.md`](../analysis/evidence/step5_shadow_milp_audit_20260416.md)、[`p27_item3_single_race_service_readiness_20260416.md`](../analysis/evidence/p27_item3_single_race_service_readiness_20260416.md)。guardrails `overall_ok=true`。

**採用ライン（合議推奨・2026-04-11）**

- **ゲートに使う progress**: 同一 `week-label` の **`run-weekly-pipeline` で生成した primary / shadow** の `progress`（累積 JSON の任意突合はオフライン記録用に限定）。
- **数値**: `validate_single_race_shadow_guardrails.py` の **`--min-n-bets-ratio` 既定は `0.5`**（P3-6・Step5-4 と整合）。より厳しい実験線は `--min-n-bets-ratio 0.8` を明示する。
- **週次の過小化**: 複数週では Step5-4 どおり `--min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2` を付与する。
- **導入週**: `milp` 検証時は `--require-dynamic-blend-monitoring`・`--dynamic-monitoring-from-week`・`--expected-selector-mode milp` をテンプレに従い付与する（`next-actions.md` §P3-5 Step5-4）。
- **厳格ゲート**: `overall_ok=false` でブロックする運用では **`--no-fail-on-check` を付けない**。オフライン・履歴 JSON だけの突合は `--no-fail-on-check` で JSON を残す。

```bash
# 例: P0-B.1 の week-label / TOML をそのまま流用（selector のみ追加）
uv run task analysis:run-weekly-pipeline -- \
  --week-label "2026w16" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w15_test_end_20260412.csv" \
  --single-race-selector-mode milp \
  --count-for-cg1
```

#### P2 再開条件（共通）

1. `rollback_*_streak` が stop 条件へ再遷移していないこと
2. 運用を再開する各**新週**の P0 で `recommended_action != stop` であること（未到達週の空実行は不要）

### P3（研究）

- `P3-3`: **30+ オッズ帯スリッページ再調整（トラック完了・2026-04-11）**。主レーン week_only 監査 w11–w14 を統合し `calibrate-band-slippage` で再評価、`30+` は **`0.03` 維持**（母数不足）。証跡: `docs/analysis/evidence/phase45/slippage-30plus-recalibration-20260330.md` §6。帯別以外の切り口では `analyze_slippage.py`（本書「詳細実験コマンド索引」）を参照する
- `P3-4`: 全カラム探索 **第2波バッチは完了**（2026-03-31 実施）。**結論**: shadow では主系との差分がほぼなく、13 週比較では再現性不足のため**主系昇格は保留・現状維持**とする。詳細は本書「詳細実施ログ」**P3-4** および `docs/analysis/evidence/phase45/full-column-wave2-t67-20260331.md`。**再開**は新仮説・特徴・週レンジ・合議で別途切り出す
- `P3-5`: **運用採用ラインは完了**（`teacher_aux_blend + dynamic weight` の週次接続・監査は **P3-6 完了**に含む）。**当初スコープの「単一モデルで primary 相当を全面再現」**は未達であり、pure-student 純化は **No-Go** とした。**補助分類器依存の追加削減**は任意の研究ペンディング（詳細ログは本書 **P3-5**、`docs/analysis/evidence/archive/next-actions.md` §P3-5）
- `P3-6`: 可変重み + 監査強化（完了）

#### P3 重点監視

- 本番運用は **`teacher_aux_blend + dynamic weight`（P3-6）** を正とし、pure-student 系は採用しない
- `P3-6` は `mean_n_bets_ratio >= 0.5` と `additional_stop_weeks <= 0` を監査基準とする
- `P3-5` の「単一モデル純化」を再開するときは `next-actions.md` §P3-5 の再開条件に従う

#### P3 任意検証: 開催日カード前半 vs 後半の的中・回収

- **仮説**: 同一開催日で **1〜6R 付近**が **7R 以降**より的中率・回収率が高い、という体感の有無を **オフライン**で切り分ける（市場ベースライン / モデル校正 / 運用ポリシー別）。
- **計画正本**: [`race_number_intraday_performance_verification_plan_20260422.md`](../analysis/evidence/race_number_intraday_performance_verification_plan_20260422.md)（`race_number` 定義、交絡、M0〜M2、統計、既存 [`scripts/niche_market_analysis.py`](../../scripts/niche_market_analysis.py) との関係）。
- **初回集計（2026-04-22）**: [`scripts/analyze_intraday_race_card_performance.py`](../../scripts/analyze_intraday_race_card_performance.py) を c02 主軸近似・D2 異種の `predictions.csv` に適用。要約: [`race_number_intraday_verification_results_20260422.md`](../analysis/evidence/race_number_intraday_verification_results_20260422.md)（`artifacts/analysis/race_card_intraday/`）。**C1/C2（DB `grade_cd` のみ）**は `--with-grade-from-db`・成果物 `.../20260421-102151_grade/`（同結果 MD §4）。**C1 再検証（netkeiba 補完 grade）**は `--fill-grade-from-netkeiba-name`・`.../*_nk_grade_fill/`（同 MD §5）。**フェーズ S**は DB 結合時に **`s1_favorite_chi2_stratified.csv`**（同 MD §5.5）。**M2**は **`--include-m2-from-run-dir`** または **`--m2-bets-detail`**（`bets_detail` / `portfolio_bets`、**`--m2-bet-type-filter`** 任意、同 MD §5.6–§5.7）。**計画 §7 クロージャ**は同 MD **§8**（級の事前対比は **`grade_primary_contrasts.json`**・§8.3）。

### P4（中長期・設計拡張）

**詳細タスクの正本は `docs/spec/future-work-track.md`** とする。P0〜P3 が安定運用を阻害しないタイミングで切り出す。

| ID     | 概要                                                                                                                                                                                                                                                                             |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `P4-1` | LightGBM 主軸の **XGBoost・CatBoost アンサンブル**と **オフライン合成比率探索**（**2026-04-11 トラック完了**・`future-work-track.md` §3.3。週次自動セレクタはスコープ外。**旧 P2-4 を包含**）                                                                                    |
| `P4-2` | **JRA 8 券種**を設計中心に据えた推奨・ポートフォリオ・API 契約（**2026-04-11 トラック完了**・`future-work-track.md` §4.3。ゲート数値は [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md)）（§4） |
| `P4-3` | **再学習プロトコル**の明確化・チェックリスト正本化・バッチ実行の容易化（**2026-04-11 トラック完了**・`future-work-track.md` §5.4。**T3-5** は M6 横断の継続義務）（§5）                                                                                                          |
| `P4-4` | テキスト関連特徴を **グループ一括ではなく列単位**で採否（**2026-04-11 トラック完了**・`future-work-track.md` §6.3・[`p44_p45_p4_track_closure_20260411.md`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md)）（§6）                                                   |
| `P4-5` | Stage1 + メタの **特徴量選択全面見直し**（**2026-04-11 トラック完了**・`future-work-track.md` §7.3。**T5-8** は任意・M3。正本: `feature-selection-protocol.md`）（§7）                                                                                                           |

#### P4-2 運用拡張: 主力券種選定（T2-8）

正本は `future-work-track.md` **§4.4** とし、本節は実行順チェックリストを持つ。

- [x] **T2-8a データ固定**: `p44_proxy_split20250401`（baseline / drop / c01 / c02 / c03）を固定（証跡: `p42_t2_8_primary_bet_type_selection_20260426.md`）
- [x] **T2-8b 券種別 KPI 集計**: 初回として観測券種（win / quinella / exacta）の `roi_on_stake`・`n_bets`・`hit_rate`・`profit` を算出（同証跡 §4）
- [x] **T2-8c 期間分割再現性**: `early/late` 集計を実施し、初回判定を作成（同証跡 §4.2, §5）
- [x] **T2-8d 判定表作成**: 採用/保留/除外を 8 券種で固定（初版。未観測 5 券種は母数不足保留）（同証跡 §5, §6）
- [x] **T2-8e 二層ウェイト案**: 暫定案（主力 `exacta` 0.82、探索層合計 0.18）を作成（同証跡 §6）
- [x] **T2-8f 昇降格ルール**: 4 週再評価・連続 2 回条件を文書化（同証跡 §8）
- [x] **T2-8g 同期更新**: `strategy-and-roadmap.md` 同期済み、`api-and-data-contract.md` / `optimization-design.md` は契約変更なしで追記不要と判定（同証跡 §9）

追記（2026-04-26）:

- 暫定ウェイト比較 run を 1 本追加し、`p44_proxy_split20250401_weightpilot/stage2_c02` を作成した（同証跡 §11）。
- 結果は `exacta` 単一集中となり、探索層の約定維持が次課題である（`allocation_zero` の因果分解を継続）。
- `race_decision.csv` の比較で、pilot は `allocation_zero` が `wide` 以外（`trio` / `win` / `trifecta` / `quinella`）にも拡散することを確認した（同証跡 §12）。

**判定しきい値（初版）**:

- `n_bets >= 400`（母数ゲート）
- `roi_on_stake >= 1.00` かつ `roi_slippage_3pct >= 1.00`（収益ゲート）
- `early/late` で ROI 符号一致（安定ゲート）

**実行コマンド（再利用）**:

```bash
# 1) predictions.csv から 8 券種ポートフォリオを再生成（必要時）
uv run task analysis:p44-portfolio-from-predictions -- \
  --predictions <predictions.csv> \
  --output-dir <output_dir> \
  --split-date <YYYY-MM-DD>

# 2) 券種フィルタ付き M2 詳細（例: 単勝）
uv run python scripts/analyze_intraday_race_card_performance.py \
  --predictions <predictions.csv> \
  --output-dir <output_dir> \
  --m2-bets-detail <portfolio_bets.csv> \
  --m2-bet-type-filter win
```

**記録先**:

- 新規証跡 1 本（例: `docs/analysis/evidence/p42_t2_8_primary_bet_type_selection_YYYYMMDD.md`）
- 進行記録は本書の進行順チェックリストへ追記する

#### T2-8v2: L1 / L2 分離再実施

正本は `future-work-track.md` **§4.4**（手順・トラック）および [`p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) とする。**数値・L2a ゲートの正本**は当該 p42 の **§5.1.2** のみとする（§5.1 の v2.0 表は履歴対照）。v1 証跡（執行中心）は [`p42_t2_8_primary_bet_type_selection_20260426.md`](../analysis/evidence/p42_t2_8_primary_bet_type_selection_20260426.md) である。**注（2026-04-26）**: 予算帯 **5k/18 万** 正本と **max_bet=800/2.1 万** 旧仮定の `portfolio_bets`・KPI 差分は、同一証跡 **§5.1.1**・**§9.4** に併記する。**L2c 試行方針**の改訂議論は `future-work-track` **§4.4.4 項7** と p42 **§7.1a** を正とする。

**注（2026-04-27）**: 5k/18 万 L2a で `trifecta` のみ `portfolio_bets` が **0 行**となる**主因**は、L1 候補欠落ではなく、`type_cap = int(max_bet_per_race * w_trifecta)` が **56 円**となり、MILP の券種別上限と **100 円単位**の組合せで**正の採択が構造的不可能**になることである（証跡 **§9.4.2**）。

**注（2026-04-28）**: T2-8v2 合議の**横断突合**（`p42` **§5** ）により、本節・`future-work-track` §4.4 ・`strategy-and-roadmap`（二層運用）との間に**食い違いはない**。**推奨案として可決**する。

**次回再評価（目安）**: T2-8f の **4 週間隔**に従い、**前回**証跡一括の起点に **+4 週**で L2a 再集計（`portfolio_bets` 再生成 → p42 §5.1.2 突合 → `gzip` で `tests/fixtures/t2_8_l2a/p44_t2_8v2_l1l2_aligned_20260426_budget5k_portfolio_bets.csv.gz` → `uv run task t2-8-l2a-gate-check-ci`）を**予定**する（週次運用に合わせ前後可）。**目安日（2026-04-28 起点）**: **2026-05-26** 前後。**中間確認**（P44 再実走**なし**・現行 `artifacts/.../portfolio_bets.csv` と CI 凍結の整合）: `uv run task t2-8-l2a-periodic-smoke`。**実行（2026-04-28・P0-A 2026w17 完了後）**: 当該タスク **緑**（KPI md 再生成・enforce 対象 `exacta` / `show` / `trio` ゲート通過・`print_milp_bet_type_caps` 完了）。**注（2026-04-28）**: 合議可決**後**の **生 `w_trifecta` 引上げ**・P44 再走・`gzip` 差し替えは**実施済**（`p42` 改訂**§10** ・`best_portfolio_config.toml` ）。

**CI ゲート**: `uv run task t2-8-l2a-gate-check-ci`（凍結 `portfolio_bets.csv.gz`）。ローカル artifacts 正本パスは `uv run task t2-8-l2a-gate-check-budget5k`。**券別 MILP 上限 (円) 診断**（`type_cap` と 100 円単位: p42 §9.4.2）: `uv run task t2-8-milp-type-caps` 。**正本 budget5k のバイト一致再現**と **L2c0** 対照（`--clear-milp-min-spend`）: `p42` **§7.1b** 。

- [x] **T2-8h** L1 候補抽出/集計の手順を固定（`scripts/run_t2_8_l1_candidate_summary.py`）
- [x] **T2-8i** 固定 `predictions.csv` で L1 表を作成（成果物: `artifacts/analysis/t2_8_l1/c02_best_20260426/l1_summary_*.csv`）
- [x] **T2-8j** 同一 `predictions.csv` で L2a/L2b を併記（`p44_proxy_split20250401/stage2_c02` と `p44_proxy_split20250401_weightpilot/stage2_c02`）
- [x] **T2-8k** v2 判定表（採用/保留/除外/追加実験）を確定し、v1 との差分を一文で説明する（証跡 §5.1）
- [x] **T2-8k 改** 予算正本 5k/18 万 L2a 一表（§5.1.2・ゲート。v2.1 主軸4券: `exacta` / `show` / `trio` 核 + `wide` 第4）
- [x] **T2-8l** 本番反映の要否を確定（v2.0 §5.2 反映なし。§5.1.2 追補後も本番TOML即差分は出さぬ。次L2c）
- [x] **L2c 試作（硬下限+ソフト+正本+併走）** `milp_min_spend_jpy_by_bet_type` / モード / 2 段再解 / `milp_cbc_time_limit_sec`（`milp_selector` ・`best_portfolio_config.toml` 0 掲示・`p42` §8.4 ）。**券別厳密**`roi_slippage_3pct` 列・集計は実装済（証跡再数値は項7）
- [x] **ポートフォリオ MILP 運用**（CBC/貪欲フォールバック）: `optimization-design.md` **§9.4.1**。**単体レース MILP 週次 (項5)**: 証跡 `step5_shadow_milp_audit_20260416.md`（P2-7.1 型; `run-weekly-pipeline` ・`--single-race-selector-mode milp` ・`operations-guide` ）
- [x] **L2a 再実走 + L2c 円試行 + スリッページ代理 + 週次MILP手順**（p42 §7.1a・§5.1.3・§7.2 ・成果物 `artifacts/analysis/t2_8_l2a_kpi_rerun_*` ・`t2_8_l2a_slippage_proxy_l2c_20260426.md` ）
- [x] **T2-8m** 5k/18 万 L2a における `trifecta` 0 行の原因を p42 **§9.4.2** に確定（`type_cap` が 100 円未満・MILP 単位制約）
- [x] **T2-8m 続** 生 `w_trifecta` 調整（合議可決後）・P44 `budget5k` 再実走・KPI/証跡/CI 凍結 `portfolio_bets.gz` 更新（**2026-04-28** ・`p42` **§9.4.2 (7)** ）
- [x] **L2c 円（合議確定）** `show`/`wide` **各 200 円**（hard）を**当面維持**と確定（**2026-04-29** ・`p42` **§7.1a** ・`future-work-track` §4.4.4 項7 ）。TOML 差分**な**し

### P5（異種モデルアンサンブル研究）

**詳細タスクの正本は `docs/spec/future-work-track.md` §8** とする。

| ID     | 概要                                                                                                                                                                                                                                                                                 |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `P5-1` | **異種モデルアンサンブル**（LGBM + Ridge + ExtraTrees + MLP の OOF スタッキング）。GBDT 族のアンサンブルが logloss 不変のため、**異なる帰納バイアス**のモデルで多様性を確保する。Phase A（基盤検証）→ B（NN 高度化）→ C（時系列特徴抽出）の段階実施。正本: `future-work-track.md` §8 |

**P5-1 前進メモ（2026-04-19 更新）**: 実装に **`ensemble_diverse_meta_c` / `ensemble_diverse_ridge_c`** と **`SimpleImputer` 系欠損処理**を追加。**D1 / D2 / c02 異種レーン完走** — 集約 [`p51_sequential_d2_c02_and_config_20260419.md`](../analysis/evidence/p51_sequential_d2_c02_and_config_20260419.md)。Phase B Layer1（**`ft_transformer` / `node` / `tabnet`**）実装済み。TOML: `diverse_b1_*_ft`・`diverse_b2_*_node`・`diverse_b3_*_tabnet`・全科 `diverse_b4_ridge_et_mlp_all_phase_b.toml`。実走順の正本: [`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md)。脚縮小例 `diverse_d1_extra_trees_only.toml` は実走済み（ET-only 証跡は順次ドキュメント参照）。

**P5-1 詳細前進計画（2026-04-21）**: 主軸を特徴・本番近似メタへ再優先した手続の正本 — [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md)（`future-work-track.md` §8.5）。**ペア脚（T6-10）計画（2026-04-22）**: [`p51_pairwise_leg_screening_plan_20260422.md`](../analysis/evidence/p51_pairwise_leg_screening_plan_20260422.md)。**T6-10 順 4〜6（FT/NODE/TabNet ペア）は当面保留**（証跡 §5: [`p51_t6_10_pair_leg_screening_runs_20260423.md`](../analysis/evidence/p51_t6_10_pair_leg_screening_runs_20260423.md)）。

**P4 前進メモ（2026-04-10〜11）** — 全トラック **2026-04-11 完了**。`future-work-track.md` を更新済み。

- **P4-1**: トラック完了（§3.3・[`p41_p4_1_track_closure_20260411.md`](../analysis/evidence/p41_p4_1_track_closure_20260411.md)）。方針 T1-1: [`p41_t1_xgboost_adoption_memo_20260410.md`](../analysis/evidence/p41_t1_xgboost_adoption_memo_20260410.md)
- **P4-2**: トラック完了（§4.3・[`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md)）。枠連実装英覧: [`api-and-data-contract.md`](../spec/api-and-data-contract.md) §5.3.2。本番 `w_frame_quinella = 0.12` 反映済み
- **P4-3**: トラック完了（§5.4）。R0〜R5 は [`operations-guide.md`](operations-guide.md) §5.0。**T3-5** は M6 横断の継続義務
- **P4-4**: トラック完了（§6.3・[`p44_p45_p4_track_closure_20260411.md`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md)）。T4-4〜T6 は [`methodology-and-metrics.md`](../spec/methodology-and-metrics.md) §5.3.2〜5.3.4。要約: [`results-history.md`](../history/results-history.md) §6.6
- **P4-5**: トラック完了（§7.3）。**T5-8** は任意

#### P4-5（特徴量選択）作業チェックリスト

詳細・根拠・TE 注意事項は **`docs/spec/feature-selection-protocol.md`** を正本とする。

**T5-0〜T5-7 全項目完了済み**（A0 採用確定 2026-04-09、本番メタ TOML 差替え 2026-04-10）。採用チェックリスト: [`p45_step4_adoption_checklist.md`](../analysis/evidence/p45_step4_adoption_checklist.md)。格子結果: [`p45_stage1_grid_results_20260408.md`](../analysis/evidence/p45_stage1_grid_results_20260408.md)。前後比較: [`p45_a0_section34_progress_20260410.md`](../analysis/evidence/p45_a0_section34_progress_20260410.md) §H.1。メタ入力変更時は同 §H.2 に従う。

#### P4-5 と週次運用（`feature-selection-protocol.md` §10）

- **本番レーン**: **新週到達後**の primary / shadow・`recommended_action` は本書「運用ポリシー」「現在地サマリ」「2026-04 追補」に従う。多週 shadow は必要時（`feature-selection-protocol.md` §10・`operations-guide.md` §3.6）。
- **P4-5 実験**: Stage1 格子・prev_k・`p45_chain` メタは **`docs/analysis/evidence/p45_stage1_grid_results_20260408.md`** と **`p45_step4_adoption_checklist.md`** を正本とし、本番 TOML へ取り込むまで週次パイプラインの入力に混ぜない。
- **rollback 注意**: `rollback_*` が `stop` に近い局面では、大規模な列変更（本トラックの採用確定まで）を一時停止する（§10・P4 着手前条件）。
  P4-4 並行タスク（T4-1〜T4-3）完了済み。母集団固定・TOML 正本・ablation configs 生成と実行を実施。証跡: [`p45_p44_feature_work_plan_20260407.md`](../analysis/evidence/p45_p44_feature_work_plan_20260407.md) §3、`methodology-and-metrics.md` §5.3.1。

#### P4 着手前の推奨条件

1. 運用を継続する各**新週**で `recommended_action` が連続で `stop` に落ちていないこと（未到達週の空監査は不要）
2. 主レーン TOML と確定オッズの版が記録済みであること
3. トラックごとに `future-work-track.md` のタスク ID（T1-x … T5-x）を issue または execution-backlog 詳細ログへ紐付けること（P4-5 / P4-4 着手ブロック例: `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md`）

## 過去の実施ログ・証跡リンク

2026-04-11 時点の現在地サマリ、2026-04 追補（実施済み・残タスク）、P0-A 実施記録（2026w14/w15）、P2-4〜P3-6 の詳細実施ログ、証跡リンク一覧は [`archived-logs.md`](../history/archived-logs.md) に移動した。
