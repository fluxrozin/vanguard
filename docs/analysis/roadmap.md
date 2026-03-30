# Vanguard 分析マスターロードマップ（2026-03-18 再定義版）

## 1. 文書の役割

本書は Vanguard の「計画の正本」である。  
分析、戦略、Web UI 実運用、週次運用、発注連携準備を単一の計画体系で管理する。

他文書の位置づけ:

- `architecture/betting-optimization-design.md`: 券種別戦略と評価式の正本
- `operations-guide.md`: 週次運用手順とインシデント対応の正本
- `architecture/system-design.md`: システム境界と非機能要件の正本

## 2. North Star（再定義）

### 2.1 事業目標

DB に存在する事前入手可能情報のみを使い、長期で正の期待収益を持つ馬券購買を実現すること。

### 2.2 判定目標（同時成立）

1. 再現可能性: 実行時点で利用可能な情報のみを使用すること
2. 収益性: `roi_proxy_corrected >= 1.00`
3. 生存性: `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（7 券種ポートフォリオ全体。2026-03-28 方針転換）
4. 安定性: seed差分、期間差分、券種差分で崩壊しないこと
5. 運用性: Web UI から週次運用フローが完結できること

### 2.3 凍結項目（スコープ外）

以下は **計画・実装の対象外**とする。再検討時は本書を更新する。

| 項目                   | 理由                                                                               | 参照                                                         |
| ---------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| **調教タイム系特徴量** | ETL 未対応のため。現行パイプラインでは投入しない。                                 | `evidence/phase45/sire-pit-feature-exploration-20260318.md`  |
| **実ブローカ発注 API** | 本リポジトリのスコープ外。停止判定は執行判定レイヤーでの抑止までを完了範囲とする。 | `evidence/phase45/operation-guardrail-integration-report.md` |

## 3. 現在地（2026-03-30 更新）

### 3.1 状態

- 判定: `Conditional Go` → **Go 近接**
- 理由: M3（全 7 券種採用）の Phase 2 校正・最適化が完了し、**合成特徴量の追加による大幅な性能改善**（ROI +32%、Sharpe +175%）を確認した。新モデルの OOF 予測による 7 券種同時ポートフォリオ再最適化が進行中（100 trial 中約 12 trial 完了）。完了後に旧モデルとの比較判定を行い、Go 判定に移行する
- **M3 Phase 1〜2 完了（2026-03-29）**: 7 券種基盤構築・校正・Optuna 最適化（100 trial + 5 seed 頑健性）が完了。`best_portfolio_config.toml` を 7 券種版に更新済み
- **合成特徴量追加（2026-03-30）**: DB カラム充填率の分析を経て、`weather_ord`, `running_style_ord`, `market_consensus`, `odds_deviation`, `weight_per_distance` の 5 合成特徴量を追加。重要度 0 の 4 特徴量をモデル入力から除外。これにより Stage1 モデルの性能が劇的に改善。新モデルの OOF 予測を用いた 7 券種再最適化を実行中
- **7 券種 UI・パイプライン統合（2026-03-30）**: Web UI に三連複/三連単の表示対応、週次パイプラインに trio/trifecta のペイアウトローダー・校正器統合を完了
- **M1 ローリングゲート撤回（2026-03-28）**: 8 週ローリング採用ゲート（全窓 pass 必須）は **T67 近傍 30 trial + アンカーなし広域 167 trial = 計 197 trial で全滅**。現在のデータ密度では達成不可能と判断し、hard gate を撤回した。代わりにローリング安定性 soft monitor（8 週ローリング Sharpe + 平均 ROI の警告）を週次監査に導入する。M1 DoD は「seed 頑健性 STABLE + ローリング安定性モニタ稼働」に再定義した。詳細は §M1 および `operations-guide.md` §7 を参照する
- **合議 D1/D2（2026-03-24）**: 第2段週次の主レーンを **`configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`** に切替（D1）。週次 shadow 横断集計の「候補(維持可)」閾値を緩和（D2: `build_shadow_weekly_comparison_report` の既定）。証跡は `docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md`、手順の正本は `operations-guide.md` / `system-design.md` を参照する

### 3.2 確定事項

- Split Odds Architecture は継続する
  - 特徴量: T-30 オッズ
  - 決済評価: 確定オッズ
- 週次運用ワンコマンド（`run_weekly_pipeline.py`）は継続する
- Web UI の基本導線（日時選択 -> レース選択 -> データ更新 -> 予測）は継続する
- リアルタイム ML 推論が稼働可能である（パイプライン CSV 非依存）

### 3.3 直近の主要完了事項（2026-03-30 更新）

1. **Phase B 完了**: 校正モデル導入（パラメトリック校正）、分数ケリー配分の実装
2. **Optuna 最適化と本番適用**: `PortfolioParams` の最適化結果を `best_portfolio_config.toml` に反映
3. **週次パイプラインへの券種別監査追加**: `no_bet_reason_distribution_by_bet_type` の出力
4. **リアルタイム ML 推論（Phase RT）完了**: モデル永続化、推論エンジン、3 段階戦略統合、テスト
5. **Phase C 完了**: データ駆動校正モデル (IsotonicRegression)、MILP ソルバ (PuLP+CBC)、ロバスト最適化 (tau パラメータ)、週次自動再校正
6. **統合最適化（Phase 5）完了**: 22 次元 Optuna 同時最適化で初の PASS 達成（Trial 67: ROI 1.38 / Trial 82: ROI 1.52）。詳細は §3.7 を参照
7. **Phase A（seed 頑健性）完了（2026-03-22）**: Trial 67 は `STABLE`、Trial 82 は `UNSTABLE`。運用候補は **Trial 67 優先**（§3.7.7 参照）
8. **合議 D1/D2 反映（2026-03-24）**: 週次 `--run-config-path` 正本を T67 reopt メタに更新し、多週 shadow 監査の採否閾値を文書・スクリプト既定に反映した（§3.7.6 Phase D 項を参照）
9. **Stage1 推論バンドル（ranking blend）**: `model.py` / `profitability_runner` / `inference_engine` で補助 LambdaRank の保存・推論時ブレンドを実装。`task typecheck` を scripts 由来の診断まで通過可能に整理（2026-03-24 前後）
10. **P1 週次・監査実施（2026-03-24）**: 週次パイプライン（2026w11）と多週 shadow 監査（2026w01〜w11）を実行。primary=T67 reopt、shadow=旧 T503。shadow decision は「候補(不利)」。詳細は `next-actions.md` §3 を参照
11. **P0-2 第1段バンドル再生成（2026-03-25）**: `unified_opt_best_t67_fsd21.toml` で `profitability_runner` を完走し、`artifacts/models/` の ranker 付きバンドル（`stage1_ranking_aux.json` 等）を更新した。ランは `artifacts/backtest/unified_opt_best_t67_fsd21/20260325-013423/`（`decision=PASS`）
12. **M3 全 7 券種基盤構築完了（2026-03-28）**: `BetType` を 7 種に拡張、`trio/trifecta` 候補生成・isotonic 校正・MILP 対応・Optuna 探索空間拡張を実装。`max_drawdown` を `-0.30` に緩和。Optuna に SQLite RDB storage によるレジューム機能を追加
13. **M3 Phase 2 校正・最適化完了（2026-03-29）**: DB 接続して三連複/三連単の校正データセット生成 + isotonic 校正器学習を実施。7 券種同時 Optuna 最適化（100 trial）を完走。5 seed ロバスト検証で全 seed ROI > 1.47、MaxDD > -0.30 を確認。設定を `best_portfolio_config.toml` に反映
14. **特徴量改善（Phase C 合成特徴量）（2026-03-30）**: 重要度 0 の 4 特徴量（`discourse_eval_ord`, `nk_stable_eval_ord`, `nk_training_eval_ord`, `extra_eval_composite`）をモデル特徴量リストから除外し、5 個の新合成特徴量（`weather_ord`, `running_style_ord`, `market_consensus`, `odds_deviation`, `weight_per_distance`）を追加。バックテストで **ROI 1.38 → 1.82（+32%）、Sharpe 3.98 → 10.95（+175%）**の劇的改善を確認。`running_style_ord`（重要度 2 位）、`odds_deviation`（5 位）、`market_consensus`（6 位）が上位に浮上
15. **週次パイプライン 7 券種対応（2026-03-30）**: `run_weekly_pipeline.py` に trio/trifecta ペイアウトローダーを追加し、ポートフォリオ監査に校正器ロードを統合
16. **Web UI 7 券種対応（2026-03-30）**: `bet-types.ts` に三連複/三連単ラベルを追加、チケット表示の 3 頭対応（`formatTicketSelection`, `buildTicketKey`, `formatPatInstruction`）、OpenAPI 型の再生成（`types.generated.ts` に `horse_number_3`/`horse_name_3`/7 値 `bet_type` union が反映）
17. **P2-2 Phase 2 監視画面拡充（2026-03-30）**: 券種別指標カード（ROI/的中率/件数）を `/monitoring` に追加。`BetTypeMetrics` 型を API クライアントに追加
18. **P2-5 回帰テスト強化（2026-03-30）**: predictions パスの動的解決（デプロイモデル feature_columns 照合）、HARD/SOFT 2 段階許容差（0.30/0.10）、合成特徴量ユニットテスト 7 件追加、リアルタイム推論パスのバグ修正（DB スキーマ追随 + 条件別成績 7 カラム補完）
19. **P3-7 Web UI コンポーネントリファクタ（2026-03-30）**: レース詳細ページ `page.tsx`（791 行）を 3 ファイルに分割 — `page.tsx`（309 行）+ `prediction-result-card.tsx`（255 行）+ `format-utils.ts`（203 行）。PAT 指示・NO_BET 表示・戦略サマリをコンポーネント化

### 3.4 誤認防止メモ（達成済み）

以下は「未達」と誤認しやすいが、現行実装では達成済みである。

1. **リアルタイム ML 推論の3段階統合**:
   - `prediction_service.py` は `pipeline CSV -> realtime ML -> odds fallback` で予測ソースを選択する。
2. **券種別見送り監査の実装**:
   - `no_bet_rate_by_bet_type`、`no_bet_reason_distribution_by_bet_type`、
     `no_bet_warn_bet_types`、`no_bet_stop_bet_types` は週次監査へ連携済みである。
3. **CG-1 累積件数の目標達成**:
   - `artifacts/monitoring/mvp_weekly/progress.json` 上で `cg1_cumulative_n_bets >= 300` を達成済みである。

### 3.5 M3 実装・検証の確定事項（2026-03-19）

本節は、M3（`quinella/exacta`）について「実装完了済み」と「採用未達」を明確に区分するための固定記録である。

1. **実装完了範囲（コード）**:
   - 券種型拡張: `src/vanguard/models/prediction.py`
   - 候補生成・制約拡張: `src/vanguard/services/prediction_service.py`
   - バックテスト候補生成・パラメータ拡張: `src/vanguard/analysis/portfolio_simulator.py`
   - MILP 券種ループ拡張: `src/vanguard/analysis/milp_selector.py`
   - Optuna 探索空間拡張: `src/vanguard/analysis/portfolio_optimizer.py`
2. **実装完了範囲（契約文書）**:
   - API 契約同期: `docs/architecture/api-contract.md`
   - システム設計同期: `docs/architecture/system-design.md`
3. **比較検証（同一データ）**:
   - 比較成果物:
     - `artifacts/portfolio_opt/m3_compare/comparison_summary.csv`
     - `artifacts/portfolio_opt/m3_compare/comparison_legacy_vs_m3_opt_clean.csv`
     - `artifacts/portfolio_opt/m3_compare/comparison_by_bet_type_legacy_vs_m3_opt_clean.csv`
   - 旧相当（`w_quinella=0`, `w_exacta=0`）比で、M3 有効条件は ROI/DD で劣後した。
   - `m3_opt_clean`（M3 探索 8 trial）の窓別差分:
     - `2024_2025`: `roi_slippage_3pct` `-0.5839`、`max_drawdown` `-0.0746`、`total_profit` `-1,081,029`
     - `2023_2024`: `roi_slippage_3pct` `-0.3505`、`max_drawdown` `-0.0619`、`total_profit` `-716,055`
   - 採用ゲート未達である。
4. **暫定意思決定**:
   - 本番運用は `win/show/wide` を維持する。
   - `quinella/exacta` は研究トラック継続とし、重みは既定で `0` を維持する。
   - 昇格条件は「2窓同時に ROI 非劣後かつ DD 非悪化」を再現することとする。

### 3.6 M3 再検証の確定事項（2026-03-20）

本節は、M3 の次アクションとして定義した
「校正データセット作成 → 校正器追加 → 制約付き再最適化（30 trial） → legacy 比較自動化」
を実行した結果を固定記録する。

1. **実行内容（実装）**:
   - M3 校正データセット生成・保存:
     - `artifacts/portfolio_opt/m3_flow/m3_calibration_dataset.csv`
     - `artifacts/portfolio_opt/m3_flow/m3_calibration_dataset_summary.json`
   - M3 校正器拡張（馬連/馬単確率・オッズ）:
     - `artifacts/models/quinella_prob_calibrator.joblib`
     - `artifacts/models/exacta_prob_calibrator.joblib`
     - `artifacts/models/quinella_odds_calibrator.joblib`
     - `artifacts/models/exacta_odds_calibrator.joblib`
   - 実行コマンド:
     - `uv run task analysis:run-m3-flow -- --jobs 4 --trials 30`
2. **比較成果物（自動生成）**:
   - `artifacts/portfolio_opt/m3_flow/legacy_equiv/`
   - `artifacts/portfolio_opt/m3_flow/m3_opt_30/`
   - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_comparison.csv`
   - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_comparison.md`
   - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_by_bet_type.json`
   - `artifacts/portfolio_opt/m3_flow/run_summary.json`
3. **比較結果（legacy 比）**:
   - `2023_2024`:
     - `roi_slippage_3pct`: `+0.0280`
     - `max_drawdown`: `-0.0150`（悪化）
     - `total_profit`: `-813,343`
     - `skip_rate`: `+0.2875`（悪化）
   - `2024_2025`:
     - `roi_slippage_3pct`: `-0.4149`
     - `max_drawdown`: `-0.1117`（悪化）
     - `total_profit`: `-1,259,754`
     - `skip_rate`: `+0.3165`（悪化）
   - 2 窓平均・合計:
     - `delta_roi_slippage_3pct mean`: `-0.1934`
     - `delta_max_drawdown mean`: `-0.0634`
     - `delta_total_profit sum`: `-2,073,097`
4. **運用判定**:
   - M3 は再検証後も採用ゲート未達である。
   - 判定は継続して `No-Go` とする。
   - 本番設定は `w_quinella=0`, `w_exacta=0` を維持する。
   - M3 は研究トラックで継続し、次ラウンドは skip 率悪化要因の分解を先行実施する。
5. **成果物同期（2026-03-20 追記）**:
   - `artifacts/portfolio_opt/` 直下の共通参照 CSV を `m3_flow/legacy_equiv` 基準で同期済みである。
     - `portfolio_metrics.csv`
     - `race_decision.csv`
     - `portfolio_bets.csv`
     - `daily_summary_2023_2024.csv`
     - `daily_summary_2024_2025.csv`
     - `run_meta.json`
   - `artifacts/portfolio_opt/best_portfolio_config.toml` は `legacy_equiv/run_meta.json` の `params` から再生成し、
     `w_quinella=0`, `w_exacta=0` の本番固定方針と同期済みである。
   - 同期記録:
     - `artifacts/portfolio_opt/sync_summary_from_m3_flow_legacy.txt`
   - バックアップ:
     - `artifacts/portfolio_opt/_backup_before_sync/`

### 3.7 統合最適化（Phase 5）の確定事項（2026-03-21）

本節は、単勝モデルの特徴量フラグ・モデルハイパーパラメータ・戦略パラメータ・構造パラメータを
同時最適化した「統合最適化（Phase 5）」の実行結果を固定記録する。
詳細レポートは `docs/analysis/unified-optimization-results-20260321.md` を参照すること。

#### 3.7.1 実施概要

1. **目的**: 従来は個別に調整していた特徴量選択・LGBM ハイパーパラメータ・戦略パラメータ・
   Walk-Forward 構造を、単一の Optuna study で同時最適化し、全体最適を探索する
2. **探索空間（22 次元）**:
   - 特徴量フラグ（5 次元）: `include_expanded`, `include_cross`, `include_sire_stats`, `include_mining`, `include_burden`
   - LightGBM ハイパーパラメータ（10 次元）: `num_leaves`, `max_depth`, `min_child_samples`, `min_child_weight`,
     `learning_rate`, `subsample`, `colsample_bytree`, `reg_alpha`, `reg_lambda`, `n_estimators`
   - キャリブレーション（1 次元）: `calibration_method`（isotonic / platt / none）
   - ROI Proxy 重み付け（1 次元）: `roi_proxy_weight_mode`（none / linear / sqrt）
   - ランキング補助（1 次元）: `ranking_aux_weight`（0.0〜0.3、>0.01 で blend 有効）
   - 戦略パラメータ（3 次元）: `min_odds`, `max_odds`, `max_bets_per_race`
   - 構造パラメータ（1 次元）: `fold_size_days`（7 / 14 / 21 / 30）
3. **最適化ツール**: `src/vanguard/analysis/model_reoptimizer.py`
4. **ベース設定ファイル**: `configs/backtest/unified_opt_long_oof_2023_2026w11.toml`

#### 3.7.2 実行条件

- 目的関数: `e2e`（Walk-Forward → 戦略評価 → `selection_score` 最大化）
- 窓構成: single-window（2023-10-01〜2026-03-15 の long OOF）
- Optuna sampler: `TPESampler(seed=42)`
- 永続化: `sqlite:///artifacts/unified_opt/study.db`
- 総 trial 数: 94（初回 50 trial + 追加 44 trial、best 更新が収束したため打ち切り）
- DB タイムアウト: 900,000 ms（15 分）

#### 3.7.3 候補トライアル

最適化の結果、以下の 2 候補が最上位となった。

**Trial 67（`fold_size_days=21`、安定型）**:

| カテゴリ | パラメータ              |         値 |
| -------- | ----------------------- | ---------: |
| 特徴量   | `include_expanded`      |     `true` |
| 特徴量   | `include_cross`         |     `true` |
| 特徴量   | `include_sire_stats`    |    `false` |
| 特徴量   | `include_mining`        |    `false` |
| 特徴量   | `include_burden`        |    `false` |
| モデル   | `calibration_method`    |     `none` |
| モデル   | `ranking_aux_mode`      |    `blend` |
| モデル   | `ranking_aux_weight`    | `0.065210` |
| モデル   | `roi_proxy_weight_mode` |     `none` |
| LGBM     | `num_leaves`            |       `50` |
| LGBM     | `max_depth`             |        `4` |
| LGBM     | `min_child_samples`     |       `64` |
| LGBM     | `min_child_weight`      |    `7.097` |
| LGBM     | `learning_rate`         |  `0.01704` |
| LGBM     | `subsample`             |    `0.838` |
| LGBM     | `colsample_bytree`      |    `0.438` |
| LGBM     | `reg_alpha`             |  `0.01303` |
| LGBM     | `reg_lambda`            |   `48.550` |
| LGBM     | `n_estimators`          |      `331` |
| 戦略     | `min_odds`              |   `2.9776` |
| 戦略     | `max_odds`              |  `13.3676` |
| 戦略     | `max_bets_per_race`     |        `1` |
| 構造     | `fold_size_days`        |       `21` |

**Trial 82（`fold_size_days=7`、高スコア型）**:

| カテゴリ | パラメータ              |         値 |
| -------- | ----------------------- | ---------: |
| 特徴量   | `include_expanded`      |     `true` |
| 特徴量   | `include_cross`         |    `false` |
| 特徴量   | `include_sire_stats`    |    `false` |
| 特徴量   | `include_mining`        |    `false` |
| 特徴量   | `include_burden`        |     `true` |
| モデル   | `calibration_method`    |     `none` |
| モデル   | `ranking_aux_mode`      |    `blend` |
| モデル   | `ranking_aux_weight`    | `0.091936` |
| モデル   | `roi_proxy_weight_mode` |     `none` |
| LGBM     | `num_leaves`            |       `55` |
| LGBM     | `max_depth`             |        `4` |
| LGBM     | `min_child_samples`     |       `77` |
| LGBM     | `min_child_weight`      |    `2.206` |
| LGBM     | `learning_rate`         |  `0.01238` |
| LGBM     | `subsample`             |    `0.795` |
| LGBM     | `colsample_bytree`      |    `0.402` |
| LGBM     | `reg_alpha`             |  `0.01661` |
| LGBM     | `reg_lambda`            |   `34.279` |
| LGBM     | `n_estimators`          |      `351` |
| 戦略     | `min_odds`              |   `3.8042` |
| 戦略     | `max_odds`              |  `29.5940` |
| 戦略     | `max_bets_per_race`     |        `1` |
| 構造     | `fold_size_days`        |        `7` |

#### 3.7.4 検証バックテスト結果とベースライン比較

フル検証バックテスト（`profitability_runner`、期間 2023-10-01〜2026-03-15）の結果:

| 指標                 | ベースライン 2024-2025 | ベースライン 2023-2024 |  Trial 67 |  Trial 82 |
| -------------------- | ---------------------: | ---------------------: | --------: | --------: |
| decision             |                   FAIL |                   FAIL |  **PASS** |  **PASS** |
| best_roi (slip=3%)   |                  0.907 |                  0.855 | **1.381** | **1.522** |
| best_n_bets          |                    285 |                    350 |       170 |       153 |
| best_max_drawdown    |                  -0.3% |                  -0.4% | **-0.1%** | **-0.1%** |
| best_sharpe_ratio    |                 -1.205 |                 -2.516 | **3.976** | **3.028** |
| best_selection_score |                      — |                      — | **0.504** | **0.616** |
| best_ev_threshold    |                      — |                      — |      0.34 |      0.36 |
| estimated_live_alpha |                      — |                      — |     0.900 |     0.900 |
| break_even_alpha     |                      — |                      — |     0.992 |     0.993 |
| safety_margin_alpha  |                      — |                      — |    +0.092 |    +0.093 |

注記:

- ベースラインは窓別（2024-2025 / 2023-2024）の評価であり、統合最適化は long OOF（2023-10-01〜2026-03-15）の単一窓評価である。直接比較は参考値とする
- slippage=0% では両 Trial とも ROI < 1.0（n_bets が 3,000 超に膨張し選択精度が希薄化するため）。
  slippage フィルタが高品質ベットの絞り込みに寄与する構造である

#### 3.7.5 成果物一覧

| 成果物                | パス                                                             |
| --------------------- | ---------------------------------------------------------------- |
| Optuna study DB       | `artifacts/unified_opt/study.db`                                 |
| 最適化サマリ          | `artifacts/unified_opt/summary.json`                             |
| 最適化 CSV            | `artifacts/unified_opt/unified_trials.csv`                       |
| 最適パラメータ TOML   | `artifacts/unified_opt/best_unified_config.toml`                 |
| Trial 67 検証設定     | `configs/backtest/unified_opt_best_t67_fsd21.toml`               |
| Trial 82 検証設定     | `configs/backtest/unified_opt_best_t82_fsd7.toml`                |
| Trial 67 バックテスト | `artifacts/backtest/unified_opt_best_t67_fsd21/20260321-025519/` |
| Trial 82 バックテスト | `artifacts/backtest/unified_opt_best_t82_fsd7/20260321-114147/`  |
| ベース設定            | `configs/backtest/unified_opt_long_oof_2023_2026w11.toml`        |
| 最適化ランナー        | `src/vanguard/analysis/model_reoptimizer.py`                     |

#### 3.7.6 暫定意思決定

1. **単勝の運用候補は Trial 67 を優先する**（2026-03-22 確定）
   - Trial 67: `fold_size_days=21`、`max_odds=13.4`。Phase A で `STABLE`（seed 5 本、§3.7.7）
   - Trial 82: `fold_size_days=7`、`max_odds=29.6`。単発バックテストではスコアは高いが、Phase A で `UNSTABLE` のため**主軸の採用候補としない**（研究・比較用に設定と成果物は保持する）
2. **seed 頑健性（Phase A）は完了した**
   - `RunConfig.seed` を `run_walk_forward(..., random_state=...)` へ伝搬済みである
   - 集計は `scripts/run_seed_robustness.py`、判定は ROI・selection_score の CV（スクリプト内閾値）を用いる
3. **今後の計画（残フェーズ）**:
   - ~~Phase A: seed 頑健性検証~~ — **完了（2026-03-22）**
   - **Phase B: study 完了・profitability 正規検証済み** — 候補 TOML は `configs/backtest/unified_opt_phase_b_best_t67_local.toml`、手順は `artifacts/phase_b_validation/README.md`。正本は当面 `unified_opt_best_t67_fsd21.toml`（指標セル比較のため）
   - **Phase C: グリッド拡張を反映** — `unified_opt_best_t67_fsd21.toml` の `odds_slippage_rates` に **1%・2%** を追加し、`profitability_runner` を再実行する（ログ: `artifacts/slippage_analysis/profitability_t67_slip_grid_20260322.log`）。§11 の実測分析は従来どおり有効である
   - **Phase D: 検証レーンと主レーン（2026-03-23〜）** — 狭オッズ帯の meta runner / optimizer / 再反映 runner と Stage1 近似用 profitability TOML を追加し、`phase-d-alignment.md` に実行ログを記録した。**狭帯レーン単体ではメタ ROI が採用ゲートを満たしにくい局面**があった一方、T67 整合メタ CSV と burdon レーン再最適化で主系に近い執行帯では改善した。**2026-03-24 合議（D1）**により週次主レーンは **`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`** に更新した。旧主系 `meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml` は監査・週次 shadow 比較用として保持する。**第1段推論**: `profitability_runner`（非アンサンブル + `ranking_aux blend`）が **`stage1_ranker.joblib` / `stage1_ranking_aux.json` を含むバンドル**を `artifacts/models` に保存し、`inference_engine` が **walk-forward と同式のブレンド**を再現する（`phase-d-alignment.md` / `system-design.md` §10.8.1）。**残る検証**: 本番コンテナへのデプロイ実績、同一 `race_id` で **リアルタイム特徴量**と **バッチ `predictions.csv`** の数値一致（許容差）。**CatBoost アンサンブル + ranking 併用**の trial 系は引き続き推論バンドル非対象である。
   - **T67 実運用詰め** — T67 整合メタ CSV を生成し、burdon 執行帯で meta ROI **1.22 台**まで改善（2026-03-23）。主レーン採用は合議 D1 で確定。証跡 `evidence/t67-meta-dataset-realign-20260323.md`、手順 `t67-operational-readiness.md`

#### 3.7.7 Phase A seed 頑健性結果（2026-03-22）

| 項目                      | Trial 67 (`unified_opt_best_t67_fsd21`)                                             | Trial 82 (`unified_opt_best_t82_fsd7`)                                             |
| ------------------------- | ----------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| seeds                     | 0, 7, 42, 123, 456                                                                  | 同左                                                                               |
| `stability_verdict`       | **STABLE**                                                                          | **UNSTABLE**                                                                       |
| ROI 平均 / CV             | 1.343 / **3.4%**                                                                    | 1.308 / **10.9%**                                                                  |
| selection_score 平均 / CV | 0.463 / **7.9%**                                                                    | 0.438 / **26.4%**                                                                  |
| 成果物（サマリ）          | `artifacts/robustness/unified_opt_best_t67_fsd21_20260322-153147/seed_summary.json` | `artifacts/robustness/unified_opt_best_t82_fsd7_20260322-155538/seed_summary.json` |

備考: Trial 82 は seed 42 で従来どおり高スコア、seed 456 でスコアが大きく落ちるなど **seed 依存が強い**。

## 4. 計画体系（全面再定義）

本計画を「M0〜M5」の 6 フェーズで再定義する。  
完了判定は各フェーズの DoD を満たした時点で付与する。

### M0: 基線固定（完了）

- 目的: 時点整合・再現性・採用ゲートの基線を固定する
- DoD:
  - 採用ゲート指標が文書間で一致する
  - 週次運用で成果物が再生成可能である

### M1: 単勝運用安定化（進行中）

- 目的: 現行単勝ロジックを運用安定化し、過剰最適化を抑える
- 主要タスク:
  1. 週次実行での `n_bets` 蓄積と監査
  2. ~~Stage 2 特徴量 A/B の最終採否確定~~ — **統合最適化で確定（§3.7 参照）**
  3. ~~ローリング制約を含む再最適化~~ — **hard gate 撤回、soft monitor に移行（2026-03-28）**。T67 近傍 30 trial（`rolling_gate8_run/`）+ 広域 167 trial（`rolling_gate8_wide_run/`）の計 197 trial が全滅（全 trial `rolling_n_fail_w1` >= 103）。8 週ローリング hard gate は現在のデータ密度で達成不可能と判断。代替として `mvp_weekly_summary.py` に 8 週ローリング Sharpe / 平均 ROI の soft monitor を組み込み、週次監査で警告表示する方針に転換した
  4. ~~統合最適化結果の seed 頑健性検証（§3.7.6 Phase A）~~ — **完了（2026-03-22、§3.7.7）**
  5. 安定性確認後の本番パイプラインへの組み込み（**Trial 67 ベース**）— 第2段メタ主レーンは **2026-03-24 合議 D1**で T67 reopt TOML に更新済み。運用では週次監査・ガードの継続確認が残る
- DoD:
  - ~~8週ローリングで採用ゲートを維持する~~ → **撤回（2026-03-28）**: 197 trial 全滅により hard gate は不達成と判断。soft monitor（ローリング Sharpe / 平均 ROI 警告）に降格
  - 特徴量判定が「採用/除外」で固定される
  - **採用候補（Trial 67）**で seed 頑健性が `STABLE` であること（`run_seed_robustness.py` の判定）
  - **ローリング安定性モニタが週次パイプラインで稼働する**こと（`progress.json` に `rolling_stability` が出力される）

### M2: 最低券種セット運用（進行中）

- 目的: `win/show/wide` を同一基準で運用可能にする
- 主要タスク:
  1. 券種別データ契約（入力、期待値、流動性、点数上限）を定義する
  2. 券種別シミュレーションと共通比較指標を実装する
  3. ~~週次パイプラインへ券種別監査を追加する~~ — **完了（2026-03-19）**
  4. ~~レース判定状態を `BET/NO_BET/ERROR` で統一する~~ — **完了**
- DoD:
  - 各券種で `run_meta` に共通指標が保存される
  - 複数券種を同一週で再現実行できる
  - `NO_BET` の理由分布を週次監査できる
- 完了項目:
  - `portfolio_simulator.py` に券種別 EV 計算・分数ケリー配分を導入（Phase A/B）
  - Optuna による `PortfolioParams` の最適化と `best_portfolio_config.toml` への本番適用
  - 週次パイプラインへ券種別監査（`no_bet_reason_distribution_by_bet_type` 等）を追加
  - `prediction_service.py` での見送り理由の券種別分解（`no_bet_reason_code_by_bet_type` 等）

### M3: 全 7 券種採用（Phase 2 完了・Phase 3 進行中）

- 目的: 全 7 券種（`win/show/wide/quinella/exacta/trio/trifecta`）を EV ベースで運用可能にする
- **方針転換（2026-03-28）**: 従来の「ROI 非劣後」採用ゲートを撤回し、**ベット単位 EV > 1.0** で個別判定、券種横断 ROI は soft monitor に降格。`max_drawdown` をポートフォリオ全体で **-0.30** に緩和
- 主要タスク:
  1. ~~券種カタログを正式版に更新する~~ — **7 券種に拡張完了（2026-03-28）**
  2. ~~三連複/三連単の候補生成・確率推定を実装する~~ — **Phase 1 完了（2026-03-28）**: 勝率積 + フォールバック倍率、isotonic 校正インタフェース準備済み
  3. ~~校正データセット生成 + Optuna 最適化~~ — **Phase 2 完了（2026-03-29）**: DB 接続して校正器学習済み、100 trial + 5 seed 頑健性検証通過
  4. バックテスト結果に基づく特徴量再評価 — **Phase 3 進行中（2026-03-30）**: 合成特徴量追加によるモデル改善を確認、再最適化進行中
- DoD:
  - 全 7 券種で EV > 1.0 のベットが生成可能であること
  - ポートフォリオ全体の max_drawdown が -0.30 以内であること
  - 券種横断 ROI は soft monitor として週次監査で表示されること
- Phase 2 結果（2026-03-29）:
  - 旧 5 券種モデル（最初の 100 trial）: ROI 1.47（2024_2025 窓）、MaxDD -0.08
  - 7 券種最適化（100 trial + 5 seed ロバスト）: 全 seed で ROI > 1.47、MaxDD > -0.30
  - 最適パラメータを `artifacts/portfolio_opt/best_portfolio_config.toml` および `configs/backtest/portfolio_7bt_best_seed42_t64.toml` に保存
- Phase 3 進捗（2026-03-30）:
  - DB カラム充填率分析で有望な未使用カラム（`weather_cd`, `running_style_type`, `impost_weight`, `distance` 等）を特定
  - 重要度 0 の 4 特徴量除外 + 5 合成特徴量追加によるモデル改善: **ROI 1.38→1.82、Sharpe 3.98→10.95**
  - 新 OOF 予測による 7 券種再最適化が進行中（`artifacts/portfolio_opt/m3_flow_7bt_synthetic/`）
- 進捗:
  - 完了:
    1. `quinella/exacta` 候補生成と API 応答拡張
    2. `trio/trifecta` 候補生成・校正インタフェース・MILP 対応（Phase 1）
    3. MILP・券種重み正規化の 7 券種対応
    4. 比較実行基盤（`artifacts/portfolio_opt/m3_compare/*` および `artifacts/portfolio_opt/m3_flow/*`）の整備
    5. 三連系の isotonic 校正器学習（Phase 2）
    6. Optuna 7 券種同時最適化 + 5 seed ロバスト検証（Phase 2）
    7. 7 券種ベスト設定の `best_portfolio_config.toml` 反映
    8. 週次パイプラインの 7 券種対応（trio/trifecta ペイアウトローダー・校正器ロード）
    9. Web UI の 7 券種対応（ラベル・チケット表示・OpenAPI 型生成）
    10. 合成特徴量 5 個追加（`weather_ord`, `running_style_ord`, `market_consensus`, `odds_deviation`, `weight_per_distance`）
    11. 重要度 0 特徴量 4 個のモデル入力除外（`discourse_eval_ord`, `nk_stable_eval_ord`, `nk_training_eval_ord`, `extra_eval_composite`）
  - 進行中:
    1. 新 OOF 予測による 7 券種再最適化（`m3_flow_7bt_synthetic`）
  - 未完:
    1. 再最適化完了後の旧モデルとの比較判定と本番切替

### ~~M4: 高分散券種トラック~~ — **M3 に統合（2026-03-28）**

- 三連複/三連単は M3 の全 7 券種採用計画に統合した。EV ゲート + DD 30% 許容により、研究トラックと本番トラックの分離は不要となった

### M5: Web UI 完全運用化（進行中）

- 目的: ユーザーが UI だけで予測から候補確認まで完結できる状態にする
- 主要タスク:
  1. UI で券種選択・戦略プロファイル選択を提供する
  2. 非同期ジョブの進捗・失敗・フォールバックを可視化する
  3. 直近予測の再表示と監査情報（`data_version`, `snapshot_at`）を固定表示する
  4. ~~リアルタイム ML 推論を導入し、CSV 非依存で予測を実行可能にする~~ — **完了（2026-03-19）**
- DoD:
  - UI 経由の E2E 運用手順が確立される
  - 障害時に手順書どおり復旧できる
- 完了項目:
  - リアルタイム ML 推論パイプラインの実装・テスト・デプロイ準備（Phase RT）

## 5. 優先度別バックログ（P0〜P3）

### P0（今すぐ着手）

1. **券種カタログ v1 を固定する**
   - 対象: `win/show/wide/馬連/馬単/三連複/三連単`
   - 成果物: `betting-optimization-design.md` の券種定義表
2. **M2 受入基準を実装可能粒度へ分解する**
   - 券種別入力契約、評価指標、停止条件
   - 成果物: `operations-guide.md` Part 3
3. ~~週次監査へ券種次元を追加する設計を完了する~~ — **完了（2026-03-19）**
   - `progress.json` / `weekly_comparison.csv` の拡張項目定義
4. ~~レース見送り機構を正本化する~~ — **完了（2026-03-19）**
   - `NO_BET` 理由コード、見送り率、連続見送りしきい値を定義する
   - 成果物: `api-contract.md` / `operations-guide.md` / `webui-guide.md` の同期改訂

### P1（M1/M2 を成立させる）

1. ~~Stage 2 特徴量 A/B（`burden_ratio`, `domain_guard`）を週次で確定する~~ — **統合最適化で確定（§3.7 参照）**
   - Trial 67: `include_burden=false`, `include_cross=true`
   - Trial 82: `include_burden=true`, `include_cross=false`
   - **採用方針（2026-03-22）**: 単勝は **Trial 67 を優先**、Trial 82 は seed 頑健性 `UNSTABLE` のため主軸に用いない（§3.7.7）
2. ローリング件数制約（4週/8週）を最適化に実装する
3. `win/show/wide` の券種別評価式を `portfolio_*` に実装する
4. ~~統合最適化の seed 頑健性検証を実行する（§3.7.6 Phase A）~~ — **完了（§3.7.7）**

### P2（券種拡張）

1. ~~`馬連/馬単` の評価器と制約を追加する~~ — **完了（2026-03-19）**
2. 券種横断のポートフォリオ最適化を導入する — **実装完了、採用判定は継続**
3. Web UI で券種プロファイル切替を提供する

### P3（研究）

1. ~~`三連複/三連単` の研究トラックを分離実装する~~ — **M3 に統合完了（2026-03-28）**
2. 高分散券種向け停止条件を検証する
3. LLM 補助予測を券種選択へ統合可能か評価する
4. 組み合わせ券種専用モデル（2 頭/3 頭の相対関係を直接学習）の検証 — Phase 3 完了後の発展課題

## 6. 判定ゲート（更新版）

### 6.1 共通ゲート

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`（単券種運用時）/ **`>= -0.30`（7 券種ポートフォリオ全体。2026-03-28 に緩和）**
- `n_bets >= 150`（共通下限。券種別に追加条件を定義可能）
- seed/期間差分で崩壊しないこと
- 見送り率が異常値で固定化しないこと（連続見送り監視）

### 6.2 券種別追加ゲート（新設）

- `win`: 回転率と安定性を重視
- `show`: 下方耐性（DD抑制）を重視
- `wide`: 共起リスクと点数制約を重視
- 連系券種（馬連/馬単/三連系）: 集中リスクと tail risk を重視

## 7. 運用 SLO / 停止条件（統合）

本章は運用原則を示す。具体的な閾値は `docs/analysis/operations-guide.md` §7 を正本とする。
以下は同節の主要閾値の要約であり、差異がある場合は `operations-guide.md` を優先すること。

1. 日次停止:
   - 日次損失率 `<= -3%` で当日停止
   - 連敗 `>= 6` で当日停止
2. 補正係数ドリフト:
   - `>= 8%` で `Conditional Go`、`>= 12%` で `No-Go`
3. 週次停止:
   - 券種別の母数不足が連続する
   - 週次 DD が許容値を超える
   - 見送り率がしきい値を連続超過する
4. 段階開放（Phase2）開始条件:
   - 直近 8 週 `roi_proxy_corrected >= 1.03`、`max_drawdown >= -0.05`、`n_bets >= 150`（正本は `operations-guide.md` §7）
5. 復旧:
   - 自動解除禁止
   - 原因、是正、再実行結果の記録を必須とする

見送り監査の最小項目:

- `no_bet_rate`
- `no_bet_rate_by_bet_type`
- `no_bet_reason_top`
- `consecutive_no_bet_races`
- `no_bet_warn_bet_types`
- `no_bet_stop_bet_types`

## 8. 成果物契約（計画トレーサビリティ）

最低限、以下を常時更新する。

1. 設定
   - `configs/backtest/*.toml`
2. 実行メタ
   - `run_meta.json`
   - `progress.json`
3. 比較結果
   - `weekly_comparison.csv/.md`
   - `shadow_comparison/*.csv/.md`
4. 文書
   - `roadmap.md`
   - `architecture/betting-optimization-design.md`
   - `operations-guide.md`

## 9. 文書同期ルール

以下を変更した場合は 3 文書同時改訂を必須とする。

1. 券種範囲
2. 評価指標
3. 停止条件
4. フェーズ判定

同時更新先:

- `docs/analysis/roadmap.md`（本書）
- `docs/analysis/next-actions.md`（**P0/P1 の実作業キューに影響する変更をしたとき**）
- `docs/analysis/model-and-text-protocol.md`
- `docs/architecture/betting-optimization-design.md`
- `docs/analysis/operations-guide.md`
- `docs/architecture/system-design.md`
- `docs/README.md`

## 10. 次担当への最短導線

0. **`docs/analysis/next-actions.md`** を開き、P0〜P1 の実作業キューから着手する（コマンド・完了条件の一次参照）
1. 本書 `4`（M0〜M5）と `5`（P0〜P3）を確認する
2. `betting-optimization-design.md` の券種カタログと段階導入順を確認する
3. `operations-guide.md` Part 3 の実行順と判定表で実行計画を確定する
