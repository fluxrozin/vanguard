# 次アクション（実作業キュー）

## 1. 本書の位置づけ

**ドキュメントを開いたあと、すぐ手を動かすための正本**である。  
背景・判断理由は `roadmap.md`、手順の詳細は `operations-guide.md` 等に分離している。**作業の優先順位とコマンド**は本書を一次参照とする。

- **更新ルール**: タスクを完了したら該当項のチェックを更新し、必要なら `roadmap.md` §3 の「現在地」へ要約を反映する。
- **品質ゲート**: Python 変更後は `uv run task quality`（または `quality-cycle.mdc` の最小セット）を回す。

---

## 2. いま着手する（P0）

以下は **前提が揃っていればその日のうちに実行可能**な項目である。

### P0-1. 第1段モデルの本番（コンテナ）反映 — 完了（2026-03-24）

| 項目     | 内容                                                                                                                                                                                                        |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 目的     | `inference_engine` が **ranking 補助ブレンド**込みで推論できるよう、`artifacts/models/` を実行環境に載せる。                                                                                                |
| 実施結果 | `VANGUARD_MODELS_DIR=/app/artifacts/models`、`./artifacts` マウント済み。API 再ビルド・再起動後に `POST /api/races/202307150312/predict` で ML 経路が選ばれ、ログに `ranking_aux_enabled=True` を確認した。 |
| 完了条件 | `POST /api/races/{race_id}/predict`（または同等）で ML 経路が選ばれ、ログに ranking ブレンド有効が出る／エラーにならない。                                                                                  |
| 参照     | `docs/architecture/system-design.md` §10.8.1、`docs/analysis/phase-d-alignment.md`                                                                                                                          |

### P0-2. 第1段バンドル再生成（profitability）— 完了（2026-03-25）

| 項目     | 内容                                                                                                                                                                                                                                              |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 目的     | 正本 T67 設定で walk-forward 完走し、`artifacts/models/` に **ranker 付きバンドル**を書き出す。                                                                                                                                                   |
| 前提     | LAN 上 PostgreSQL に接続可能（`profitability_runner` が DB を参照する）。                                                                                                                                                                         |
| 手順     | `uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/unified_opt_best_t67_fsd21.toml`                                                                                                                               |
| 実施結果 | `profitability_runner` 完走。ログに「補助 ranker を保存」を確認。`artifacts/models/stage1_ranking_aux.json` および `stage1_ranker.joblib` 等を更新。ラン出力: `artifacts/backtest/unified_opt_best_t67_fsd21/20260325-013423/`。`decision=PASS`。 |
| 完了条件 | ログに「補助 ranker を保存」相当が出る。`artifacts/models/stage1_ranking_aux.json` が存在する。                                                                                                                                                   |
| 参照     | `docs/analysis/t67-operational-readiness.md` トラック B                                                                                                                                                                                           |

### P0-3. オフライン整合の確認（テスト）— 完了（2026-03-24）

| 項目     | 内容                                                                                                                                  |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| 目的     | `predictions.csv` 上のブレンド式と設定重みが一致することを自動検証する。                                                              |
| 実施結果 | `uv run pytest tests/unit/test_realtime_inference.py -k ranking_blend_matches_saved_predictions_csv -q` が **pass** した。            |
| 完了条件 | テストが **skip されず pass** する。成果物が無い環境では skip となるため、CI では別途アーティファクト載せか、本項は手動ゲートとする。 |
| 参照     | `tests/unit/test_realtime_inference.py`                                                                                               |

### P0-4. 同一レースの数値突合（バッチ vs リアルタイム）— 完了（2026-03-24）

| 項目     | 内容                                                                                                                            |
| -------- | ------------------------------------------------------------------------------------------------------------------------------- |
| 目的     | **バッチ `predictions.csv`** と **`predict_race`（DB 特徴量）** の `pred_proba` を同一 `race_id` で比較し、許容差を文書化する。 |
| 実施結果 | `scripts/compare_batch_vs_realtime.py` で突合実施。race_id=202307150312 で **max_abs_diff=0.07** を観測。                       |
| 許容差   | **暫定 1e-1（0.1）**。特徴量欠損・談話評価列名差あり。厳格一致（1e-4）は未達。                                                  |
| 証跡     | `docs/analysis/evidence/batch-vs-realtime-comparison-20260324.md`                                                               |
| 参照     | `docs/analysis/phase-d-alignment.md`、`src/vanguard/services/realtime_features.py`                                              |

### P0-5. リポジトリ状態の整理 — 完了（2026-03-24）

| 項目     | 内容                                                                                                                                   |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| 目的     | 変更をレビュー可能な単位でコミットし、`.gitignore` 方針と整合させる。                                                                  |
| 実施結果 | 作業ツリーはクリーン。`shadow_comparison/runs/` は `.gitignore` で除外済み。P0-4・P1 関連の変更は直前のコミット（9dd3144）に含まれる。 |
| 完了条件 | 意図した差分のみが残り、コミットメッセージ規約（`.cursorrules`）に従う。                                                               |
| 参照     | `docs/README.md` §2.1                                                                                                                  |

### P0-6. 品質サイクル（変更がある場合）

| 項目     | 内容                                                                                                             |
| -------- | ---------------------------------------------------------------------------------------------------------------- |
| 手順     | `uv run task quality`（時間がない場合は `uv run task lint`、`uv run task typecheck`、`uv run task test` の順）。 |
| 完了条件 | いずれも成功する。                                                                                               |
| 参照     | `.cursor/rules/quality-cycle.mdc`                                                                                |

---

## 3. 週次・監査（P1）

運用カレンダーに沿って実施する。**詳細コマンドはすべて `operations-guide.md` を正とする。**

| ID   | 作業                 | コマンド例（正本は operations-guide）                                              | 完了条件の目安                                       |
| ---- | -------------------- | ---------------------------------------------------------------------------------- | ---------------------------------------------------- |
| P1-1 | 週次パイプライン     | `uv run task analysis:run-weekly-pipeline` + `--run-config-path` に T67 reopt TOML | `run_meta.json` / `mvp_weekly` 更新                  |
| P1-2 | 多週 shadow 監査     | `uv run task analysis:run-weekly-shadow-batch`（§4.1）                             | `--comparison-output-dir` 配下に `summary.md`        |
| P1-3 | メタ再学習が必要な週 | `uv run task analysis:meta-model-run -- --config <TOML>`                           | 新 `run_meta.json` で `phase2_unlock_ready` 等を確認 |
| P1-4 | 合議・閾値の確認     | `build_shadow_weekly_comparison-report` の `decision` 列                           | D2 閾値の解釈は `operations-guide.md` §4.1           |

**P1 実施済み（2026-03-24）**:

- **P1-1**: 週次パイプライン（2026w11）を実行。primary まで完走し `mvp_weekly/2026w11.json` を更新。`rollback_guardrail_streak` により `recommended_action: stop` で運用停止。メタモデル run・フィルタ・補正・サマリはすべて完了。
- **P1-2**: 2026w01〜w11 の多週 shadow 監査を実行。primary=T67 reopt、shadow=旧 T503。出力先: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w01_w11/summary.md`。shadow 側の decision は **候補(不利)**（合議 D2 閾値）。

参照: `docs/analysis/operations-guide.md` Part 1、`docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md`

---

## 4. 計画バックログ（P2・スプリント単位）

**すぐ終わらない**が、ロードマップ上の次ブロックである。着手時は `roadmap.md` §4〜§5 と本書の ID をチケットにコピーする。

| ID   | 内容                                                                                                                   | 参照                                             |
| ---- | ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| P2-1 | **M1**: ~~ローリング制約を含む再最適化~~ → ローリング安定性 soft monitor（Sharpe / 平均 ROI 警告）に転換（2026-03-28） | `roadmap.md` M1                                  |
| P2-2 | **Web UI**: 週次運用フローの UI 完結（現状 CLI 正本）                                                                  | `roadmap.md` North Star、`webui-guide.md`        |
| P2-3 | **M3**: 全 7 券種採用（EV ゲート + DD 30%）— Phase 1〜2 完了、Phase 3（合成特徴量 + 再最適化）進行中（2026-03-30）     | `roadmap.md` M3                                  |
| P2-4 | **推論**: CatBoost アンサンブル + ranking 併用 trial のバンドル設計                                                    | `model.py` 保存条件、`phase-d-alignment.md`      |
| P2-5 | **回帰テスト化**: バッチ `predictions.csv` とリアルタイム推論の数値突合を許容差付きで検証し、回帰テストとして固定する  | `t67-operational-readiness.md` §運用上の残タスク |

**P2-3 Phase 1〜2 完了(2026-03-29)**:

- **Phase 1（基盤構築）**: `BetType` を 7 種に拡張、`trio/trifecta` 候補生成（勝率積 + フォールバック倍率）、isotonic 校正インタフェース、MILP 対応、Optuna 探索空間拡張を実装。`max_drawdown` を `-0.30` に緩和
- **Phase 2（校正・最適化）**: DB 接続して三連複/三連単の校正データセット生成・isotonic 校正器学習を実施。Optuna 100 trial（SQLite RDB storage でレジューム可能）+ 5 seed ロバスト検証を完走。全 seed ROI > 1.47、MaxDD > -0.30 を確認。最適設定を `best_portfolio_config.toml` に反映
- **インフラ統合**: 週次パイプライン（`run_weekly_pipeline.py`）に trio/trifecta ペイアウトローダー・校正器ロードを追加。Web UI に三連複/三連単ラベル・3 頭チケット表示・PAT 操作説明を追加。OpenAPI 型を再生成

**P2-3 Phase 3 進行中(2026-03-30)**:

- **特徴量改善**: DB カラム充填率分析 → 重要度 0 の 4 特徴量除外（`discourse_eval_ord`, `nk_stable_eval_ord`, `nk_training_eval_ord`, `extra_eval_composite`）+ 5 合成特徴量追加（`weather_ord`, `running_style_ord`, `market_consensus`, `odds_deviation`, `weight_per_distance`）
- **モデル再学習結果**: バックテストで **ROI 1.38→1.82（+32%）、Sharpe 3.98→10.95（+175%）**を確認。`running_style_ord` が重要度 2 位に浮上
- **7 券種再最適化**: 新 OOF 予測による再最適化を `nohup` で実行中（`artifacts/portfolio_opt/m3_flow_7bt_synthetic/`、100 trial、約 12 trial 完了）。完了後に旧モデルとの比較判定を実施予定
- 設定ファイル: `configs/backtest/unified_opt_t67_fsd21_synthetic.toml`（`include_synthetic = true`）
- OOF 予測: `artifacts/baseline/oof_predictions_2024_2025_synthetic.csv` / `oof_predictions_2023_2024_synthetic.csv`

**P2-5 強化完了(2026-03-30)**:

- predictions パスの動的解決（デプロイモデルの `feature_columns` と照合して一致するランを自動選択）
- HARD/SOFT 2 段階許容差を導入（HARD 0.30 / SOFT 0.10）
- 合成特徴量の計算検証ユニットテスト 7 件を追加（`tests/unit/test_synthetic_features.py`）
- リアルタイム推論パスのバグ修正: `discourse_evaluation` → `kb_discourse_evaluation` DB スキーマ追随、条件別成績 7 カラムの補完追加
- pandas 4 互換対応: `select_dtypes(include=["object", "string"])`

**P2-2 Phase 2 完了(2026-03-30)**:

- 券種別指標カード（`BetTypeMetricsCard`）を `/monitoring` に追加。7 券種の件数・ROI・的中率をテーブル形式で表示。ROI 値に応じたカラーリング（緑/黄/赤）
- API クライアント型に `BetTypeMetrics` / `latest_metrics_by_bet_type` を追加

**P2-2 Phase 1 着手済み(2026-03-24)**: 週次運用状況の読取専用 UI を追加。API: `GET /api/monitoring/weekly/progress`、`GET /api/monitoring/weekly/latest`。フロントエンド: `/monitoring` ページで CG1 進捗・直近推奨アクションを表示。パイプライン実行は引き続き CLI 正本。

**P2-2 Phase 1.5 着手済み(2026-03-24)**: `/monitoring` に実行コマンドセクションを追加。週次パイプライン・多週 shadow 監査のコマンドを直近週から算出した次週で表示し、コピーボタンでクリップボードにコピー可能。

**P2-1 着手済み(2026-03-25)**: ローリング採用ゲートを統合最適化に組み込んだ。`compute_rolling_acceptance_penalty`（`profitability_runner`）で月曜アンカーの連続 N 週窓ごとに `_judge_acceptance` を適用し、窓の件数下限は `[acceptance] rolling_min_bets` または `min_bets` の評価期間への比例。`model_reoptimizer` では `--rolling-gate-weeks N`（`e2e` + `--single-window`、既定 0）。事後検証: `uv run task analysis:check-rolling -- ...`。テスト: `tests/unit/test_rolling_acceptance.py`。

**P2-1 8 週ゲート study 実行(2026-03-28)**: T67 近傍（`--anchor-config unified_opt_best_t67_fsd21.toml --relative-span 0.2`）で `--rolling-gate-weeks 8` 付き 30 trial を実行した。**全 trial で `rolling_n_fail_w1` >= 103（133 窓中）であり、DoD（`rolling_n_fail_w1=0`）は未達**。best trial（#2）: `n_bets=346`、`roi3=1.086`、`selection_score=0.267`、`rolling_n_fail=103`。T67 近傍 ±20% の探索ではローリング 8 週ゲートを満たすパラメータ領域が存在しないことを確認した。成果物: `artifacts/unified_opt/rolling_gate8_run/`（`summary.json`、`unified_trials.csv`、`best_unified_config.toml`）、`artifacts/unified_opt/study_rolling_gate8.db`。実行コマンド:

```bash
uv run task analysis:model-reopt -- \
  --config-2024-2025 configs/backtest/unified_opt_long_oof_2023_2026w11.toml \
  --objective-mode e2e --single-window --rolling-gate-weeks 8 \
  --trials 30 --anchor-config configs/backtest/unified_opt_best_t67_fsd21.toml \
  --relative-span 0.2 \
  --storage "sqlite:///artifacts/unified_opt/study_rolling_gate8.db" \
  --study-name unified_optimization_rolling_gate8 \
  --output-root artifacts/unified_opt/rolling_gate8_run
```

事後検証（ベースライン T67 `predictions.csv` に対する 8 週 strict）でも `rolling_n_fail=111` で終了コード 1 を確認済み。

**P2-1 8 週ゲート広域探索(2026-03-28)**: アンカーなし広域探索（`--trials 200`、アンカーなし）を実行。167 trial 完了時点でプロセスが落ちた（OOM またはシステム要因）。**167 trial すべてでスコアが負（全 trial fail）**。近傍探索 30 trial と合わせて計 197 trial が全滅であり、8 週ローリング hard gate は現在のデータ密度で達成不可能と確定した。成果物: `artifacts/unified_opt/rolling_gate8_wide_run/`。

**P2-1 方針転換(2026-03-28)**: 8 週ローリング hard gate を撤回し、以下の soft monitor に降格した。

- **8 週ローリング Sharpe < 0.0** → 警告
- **8 週ローリング平均 ROI < 0.85** → 警告
- 警告 3 週連続 → 手動レビュー推奨（自動停止はしない）

実装: `mvp_weekly_summary.py` に `_compute_rolling_stability()` を追加し、`progress.json` の各エントリに `rolling_stability` キーを出力する。M1 DoD は「seed 頑健性 STABLE + ローリング安定性モニタ稼働」に再定義した。詳細は `roadmap.md` M1 および `operations-guide.md` §7 を参照する。

**P2-2 Phase 2 削除(2026-03-28)**: 週次パイプラインの API 起動機能を削除した。週次パイプラインは DB 接続・重い分析処理を伴うため開発機（WSL2）の CLI で実行するのが前提であり、NAS 上の Docker コンテナ（Web UI 配信・予測 API 専用）で動かす意味がない。UI は**閲覧専用**（進捗表示 + 実行コマンドのコピー）に徹する方針とした。削除対象: `src/vanguard/models/monitoring_job.py`、`src/vanguard/services/monitoring_job_service.py`、API ジョブエンドポイント（`POST /api/monitoring/jobs/weekly-pipeline`、`GET /api/monitoring/jobs/{job_id}`）、`ApiSettings.monitoring_jobs_enabled`、フロントエンドのジョブ起動 UI・ポーリングロジック、対応テスト 3 件。

---

## 5. 証跡連携バックログ（P3・研究・将来検討）

証跡にのみ記載されていた項目を本書で管理する。着手時は参照証跡を確認すること。

| ID   | 内容                                                                                                                                                                      | 参照                                                              |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| P3-1 | 母父（dam_sire_cd）の PiT 集計                                                                                                                                            | `evidence/phase45/sire-pit-feature-exploration-20260318.md` §11   |
| P3-2 | 距離区分の精緻化（JRA グレード別距離区分）                                                                                                                                | 同上 §11                                                          |
| P3-3 | 30+ オッズ帯のスリッページ率更新（実運用データ蓄積後）                                                                                                                    | `evidence/phase45/dynamic-slippage-spec.md`                       |
| P3-4 | DB 全カラム探索の第2波（`race_entry_stats` 326 列集約、血統適性スコア、敗因解消フラグ）                                                                                   | `evidence/phase45/dm-tm-burden-stage2-integration-20260318.md` §8 |
| P3-5 | 蒸留・単一モデル化（案2）— ブレンド後を 1 本の LGBM で近似                                                                                                                | `t67-operational-readiness.md` §B-2                               |
| P3-6 | アンサンブル有効 trial の推論バンドル（別設計が必要）                                                                                                                     | 同上 §運用上の残タスク                                            |
| P3-7 | Web UI 未実装項目の実装状況確認・一覧化（`DataRefreshPanel`、`PredictionPanel`、`StrategySummary`、`no_bet_reason_label_by_bet_type` 表示、`reference_tickets` 表示など） | `webui-guide.md` Part 3                                           |

**P3-7 完了(2026-03-24)**: `docs/analysis/evidence/webui-implementation-status-20260324.md` に一覧化。表示項目はほぼ実装済み。DataRefreshPanel/PredictionPanel/StrategySummary は未抽出だが機能は page 内にあり、リファクタ対象。

**凍結項目**（スコープ外）: 調教タイム系特徴量、実ブローカ発注 API。`roadmap.md` §2.3 を参照する。

---

## 6. クイックコマンド索引

| やりたいこと       | コマンド                                                 |
| ------------------ | -------------------------------------------------------- |
| 型チェック         | `uv run task typecheck`                                  |
| テスト             | `uv run task test`                                       |
| メタ runner        | `uv run task analysis:meta-model-run -- --config <path>` |
| 週次 shadow バッチ | `uv run task analysis:run-weekly-shadow-batch -- ...`    |
| Markdown Lint      | `uv run task docs:lint`                                  |

---

## 7. 関連ドキュメント（読む順）

1. **本書**（実作業キュー）— いま何をするか
2. `roadmap.md` — なぜその優先度か、M0〜M5
3. `operations-guide.md` — 週次・停止・コマンド詳細
4. `t67-operational-readiness.md` — T67 メタ・推論の作業分解
5. `system-design.md` §10 — アルゴリズム・推論契約
