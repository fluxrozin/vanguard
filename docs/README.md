# Vanguard ドキュメントハブ（統合版）

本ディレクトリは Vanguard の設計・分析・運用に関する正本を集約する。
詳細証跡は `docs/analysis/evidence/` に分離し、最終判断は正本へ集約する。

**実作業に入るときは先に `analysis/next-actions.md` を開く。** 残タスク・コマンド・完了条件をキュー形式で固定している。**凍結項目**（調教タイム系、発注 API）は `roadmap.md` §2.3 を参照する。

## 1. 正本ドキュメント一覧

### 1.1 分析・運用プロトコル

| ファイル                                | 内容                                                       |
| --------------------------------------- | ---------------------------------------------------------- |
| `analysis/next-actions.md`              | **次に実行する実作業キュー**（優先度・コマンド・完了条件） |
| `analysis/roadmap.md`                   | 統合計画の正本（M0〜M5、P0〜P3、採用ゲート）               |
| `analysis/model-and-text-protocol.md`   | モデル選定・テキスト特徴量の運用規約                       |
| `analysis/feature-dictionary.md`        | 特徴量一覧（コード根拠付き）                               |
| `analysis/operations-guide.md`          | 週次運用手順・停止復旧・計画実行手順                       |
| `analysis/phase-d-alignment.md`         | Phase D: 正本 T67 と週次 meta / 推論の整合手順             |
| `analysis/t67-operational-readiness.md` | T67 を実運用に載せるための作業分解（メタ・推論・週次）     |

### 1.2 システムアーキテクチャ

| ファイル                                      | 内容                                   |
| --------------------------------------------- | -------------------------------------- |
| `architecture/system-design.md`               | システム全体設計・予測アルゴリズム仕様 |
| `architecture/data-platform-design.md`        | DB/ETL/データ契約の統合設計            |
| `architecture/api-contract.md`                | API 契約（現行 + WebUI実運用向け拡張） |
| `architecture/webui-guide.md`                 | WebUI 技術選定・運用手順・画面設計     |
| `architecture/betting-optimization-design.md` | 馬券購入最適化戦略の正本（戦略統合先） |

### 1.3 証跡

| ディレクトリ         | 内容                                 |
| -------------------- | ------------------------------------ |
| `analysis/evidence/` | 実験ログ・詳細結果（正本へ集約済み） |

## 2. 推奨読了順

0. **`analysis/next-actions.md`**（作業に直結する場合）
1. `analysis/roadmap.md`
2. `analysis/model-and-text-protocol.md`
3. `architecture/betting-optimization-design.md`
4. `analysis/feature-dictionary.md`
5. `analysis/operations-guide.md`
6. 必要な証跡ファイル

### 2.1 `artifacts/` と Git

- ルート `.gitignore` は `artifacts/**/*.csv` 等の拡張子で**大型の再現可能ファイル**を除外する。
- `run-weekly-shadow-batch` の `--comparison-output-dir` に渡す **`artifacts/monitoring/mvp_weekly/shadow_comparison/runs/` 配下**は、実行 ID ごとに増えるため **ディレクトリ単位でコミット対象外**とする（再現は `operations-guide.md` §4.1 のコマンドから行う）。
- 意図的にバージョン管理する成果物のみ、パスを選んでコミットする。

## 3. 開発者引継ぎショートカット

次担当者は以下の順で確認すると、現行計画（M0〜M5）を最短で再現できる。

0. **すぐ手を動かす**: `analysis/next-actions.md` の P0〜P1
1. 意思決定と最終判定:
   - `roadmap.md` の `4`（計画体系）、`5`（優先度別バックログ）
2. モデル選定詳細:
   - `model-and-text-protocol.md` の `6.13`, `6.14`, `6.15`
3. 執行運用詳細:
   - `betting-optimization-design.md` の `5A`（T-30 ロバスト最適化）、`16`（段階導入計画）
4. テキスト連携ルール:
   - `model-and-text-protocol.md` の `13`（T4.5-03同期ルール）
5. 運用前チェック判定:
   - `roadmap.md` の `7`
   - `model-and-text-protocol.md` の `12.2`, `12.3`, `12.4`
   - `betting-optimization-design.md` の `5A.6`, `18`, `19`
6. 受入運用手順:
   - `operations-guide.md` の Part 1〜Part 3
7. 監査証跡:
   - `docs/analysis/evidence/phase45/t503-e2e-expansion-report.md`
   - `docs/analysis/evidence/phase45/operation-guardrail-integration-report.md`
   - `docs/analysis/evidence/phase45/mvp-e2e-baseline.md`
   - `docs/analysis/evidence/phase45/dynamic-slippage-spec.md`
   - `docs/analysis/evidence/phase45/slippage-audit-handover-20260317.md`
   - `docs/analysis/evidence/phase45/long-training-dataset-v0-build.md`
   - `docs/analysis/evidence/phase45/dm-tm-burden-stage2-integration-20260318.md`
   - `docs/analysis/evidence/phase45/cf-ref-rebaseline-20260318.md`
   - `docs/analysis/evidence/phase45/catboost-ensemble-experiment-20260318.md`
   - `docs/analysis/evidence/phase45/sire-pit-feature-exploration-20260318.md`
   - `docs/analysis/evidence/phase45/feature-exploration-stage2-ablation-20260318.md`

最重要成果物パス:

- 本番設定（第2段・合議 D1）: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`
- 旧主レーン（監査・週次 shadow 比較用）: `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`
- 最適化（T503 系・参考）: `artifacts/meta_model_opt/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1/20260317-221759`
- 本番実行結果（T67 reopt・タイムスタンプは実行ごとに更新）: `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1/`
- 代理データ（DM/TM+burden）: `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden.csv`
- 長期学習データ: `artifacts/training_dataset_v0_2000_2025/`

## 4. 証跡参照表（サマリ）

採否の正本判断は `roadmap.md` §9 の証跡参照表を一次参照とする。
以下は主要証跡の結論一覧である。

| ID   | テーマ                               | 結論                                                                                                               | 証跡リンク                                                         |
| ---- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| E-01 | 基準線固定                           | 2窓の基準メトリクスを凍結し、再現確認を通過した。                                                                  | `evidence/phase0/edge-baseline.md`                                 |
| E-02 | フェーズ1戦略最適化                  | ROI改善と再実行再現性を確認し、採用設定を固定した。                                                                | `evidence/phase1/portfolio-optimization-report.md`                 |
| E-03 | 安定性重視の再探索                   | Sharpeは改善するが、ROI/DDのトレードオフがあり本採用はROI優先設定を維持した。                                      | `evidence/phase1/portfolio-optimization-stability-run.md`          |
| E-04 | フェーズ2損失要因分析                | `odds 5-10 × pop 4-6` などの負けドメインを特定し、ガード候補を抽出した。                                           | `evidence/phase2/loss-domain-analysis.md`                          |
| E-05 | ガード条件比較                       | `decay_odds5to10_pop4to6` が2窓同時で改善し、採用寄り候補となった。                                                | `evidence/phase2/domain-guard-ablation.md`                         |
| E-06 | フェーズ3テキスト特徴評価            | `sc_only` は一部改善するが2窓同時成立は未達。`text_all` は不採用。                                                 | `evidence/phase3/text-feature-evaluation.md`                       |
| E-07 | フェーズ4設計                        | LightGBM + calibration 再最適化CLIと成果物仕様を定義した。                                                         | `evidence/phase4/model-reoptimization-design.md`                   |
| E-08 | フェーズ4実行結果                    | logloss最適化設定はROIを悪化させ不採用とした。                                                                     | `evidence/phase4/model-reoptimization-report.md`                   |
| E-09 | フェーズ1運用規約                    | 目的関数、制約、再実行ルールを固定化した。                                                                         | `evidence/phase1/portfolio-optimization-guardrails.md`             |
| E-10 | フェーズ2→3接続検証                  | `decay_odds5to10_pop4to6` で ROI は改善し、安定性は要追加検証となった。                                            | `evidence/phase2/portfolio-optimization-domain-decay-report.md`    |
| E-11 | フェーズ0-4進捗履歴                  | 実行タスクの証跡を保持し、採否の正本はマスターロードマップへ統合済みである。                                       | `evidence/prelude/edge-optimization-plan.md`                       |
| E-12 | 初期総合報告                         | 3モード比較は未達であり、直列最適化方針へ移行した。                                                                | `evidence/prelude/backtest-detailed-report.md`                     |
| E-13 | フェーズ4.5感度検証                  | ROI Proxy重み付けで2窓ともROI改善方向を確認し、次段E2E最適化へ進む。                                               | `evidence/phase45/roi-proxy-sensitivity.md`                        |
| E-14 | フェーズ4.5 E2E分岐検証              | `sqrt` は単窓改善したが逆風窓外挿で失速し、`T4.5-03` へ移行する判断に至った。                                      | `evidence/phase45/e2e-branch-report.md`                            |
| E-15 | フェーズ4.5 T4.5-03拡張              | 補正係数推定後の再設計により同時成立解を得て、seed差分・四半期差分でも維持した。                                   | `evidence/phase45/t503-e2e-expansion-report.md`                    |
| E-16 | フェーズ4.5 運用ガード接続           | SLO閾値を設定/実装へ反映し、停止発火・停止理由・停止後抑止件数を監査可能化した。                                   | `evidence/phase45/operation-guardrail-integration-report.md`       |
| E-17 | フェーズ4.5 MVP基準ラン              | B条件で `n_bets=152` を確保し、同一コマンド2回再実行で主要指標一致を確認した。                                     | `evidence/phase45/mvp-e2e-baseline.md`                             |
| E-18 | フェーズ4.5 帯域別スリッページ仕様   | 一律3%を維持しつつ、帯域別監査仕様とCSVスキーマを定義した。                                                        | `evidence/phase45/dynamic-slippage-spec.md`                        |
| E-19 | 長期学習v0データセット再構築         | `odds_t30` 欠損時に確定オッズをフォールバックする実装へ改修し、2レーン生成を確認した。                             | `evidence/phase45/long-training-dataset-v0-build.md`               |
| E-20 | フェーズ5 二段運用統合検証           | `prefer_t30 + t60_only` で暫定候補とした。                                                                         | `evidence/phase5/two-stage-operation-simulation.md`                |
| E-21 | 動的スリッページ運用引継ぎ           | 帯域監査の実装差分、実測オッズ復旧手順、成果物パス、再実行手順を引継ぎ粒度で固定した。                             | `evidence/phase45/slippage-audit-handover-20260317.md`             |
| E-22 | DM/TM+burden Stage 2統合             | DM/TMマイニング予測+物理負荷比率をStage 2に統合し、全ゲートPassで本番昇格した。                                    | `evidence/phase45/dm-tm-burden-stage2-integration-20260318.md`     |
| E-23 | cf_ref再ベースライン化（Split Odds） | Split Odds Architecture導入によりcf=1.0（補正不要）。確定オッズ直接決済でROI=1.2127。                              | `evidence/phase45/cf-ref-rebaseline-20260318.md`                   |
| E-24 | CatBoostアンサンブル検証と撤退       | 3方式すべてでStage 2 ROI悪化し、撤退を決定。                                                                       | `evidence/phase45/catboost-ensemble-experiment-20260318.md`        |
| E-25 | 血統PiT特徴量探索とStage 1本番昇格   | 種牡馬PiT産駒成績7特徴量をStage 1に採用。`sire_distance_aptitude`がGain 6位。                                      | `evidence/phase45/sire-pit-feature-exploration-20260318.md`        |
| E-26 | 特徴量探索Step1-4（Stage2）          | カラム棚卸、単列ablation、グループablation、採用判定テーブル生成を完了し、維持/再検証/切り離し候補を定量定義した。 | `evidence/phase45/feature-exploration-stage2-ablation-20260318.md` |
| E-27 | M3（馬連/馬単）実装と比較検証同期    | 2026-03-19 時点では `legacy` 比で ROI/DD 劣後のため `No-Go` とした（履歴保持）。                                   | `analysis/model-and-text-protocol.md`                              |
| E-28 | M3再検証（校正+30trial+自動比較）    | 2026-03-20 時点では 2 窓平均で ROI/DD/skip が劣後し `No-Go` を継続した（履歴保持）。                               | `analysis/model-and-text-protocol.md`                              |
| E-29 | M3 Phase 3（合成特徴量+100trial）    | 合成特徴量追加後の 7 券種再最適化で `best_score=5.860`。旧モデル比で 2 窓とも ROI/MaxDD/利益が改善した。           | `analysis/roadmap.md` §3.3, `analysis/next-actions.md`             |
| E-30 | a4-compare（5-seed 最終確定）        | `seeds=[0,7,42,123,456]` で `STABLE`（`roi.cv=0.0103`, `selection_score.cv=0.0178`）を確認し、本番設定を昇格した。 | `analysis/operations-guide.md` O3, `analysis/next-actions.md`      |

## 5. 統合ポリシー

- 採否・ロードマップ・運用判断は `roadmap.md` を正本とする。
- 証跡ファイルは詳細ログと再現監査の参照先として保持する。
- 証跡ファイル先頭には「正本参照」の注記を付与し、重複した採否記述は正本へ集約する。
- オッズ時点の正本は `T-30 (snapshots.t6)` を維持する。
- 採用ゲート閾値（`ROI/DD/bets`）は現行値を据え置く。
- `T4.5-03` のテキスト特徴連携規約は `model-and-text-protocol.md` の「13. T4.5-03同期ルール」を正本とする。
- 運用移行判定は `roadmap.md` / `model-and-text-protocol.md` / `betting-optimization-design.md` の三点同期を必須とする。
- 運用判定ステータスは `Go 判定候補` を最新状態とする。最終 Go 判定は週次ドライラン（最新 7 券種設定）と監査値確認の完了を条件とする。
- 動的スリッページの帯域仕様は `E-18` を正本とする。
- 長期学習データ生成は `E-19` を正本参照とする。
- 週次運用実行は `operations-guide.md` のワンコマンド導線を正本とする。
- 週次比較の横断確認は `artifacts/monitoring/mvp_weekly/weekly_comparison.csv/.md` を正本とする。

## 6. 正本への証跡マージ方針

主要正本（`roadmap.md`, `model-and-text-protocol.md`, `betting-optimization-design.md`）には、証跡本文の要約を以下の粒度で常設する。

1. **意思決定要約**: 各章末に `E-xx` と結論（1行）を記載する。
2. **実行再現情報**: 主要コマンド・設定ファイル・成果物パスを記載する。
3. **判定根拠**: `ROI/DD/bets` の数値を正本側に残し、証跡は詳細ログへ限定する。

更新ルール:

- 証跡更新時は同時に `roadmap.md`、`model-and-text-protocol.md`、`betting-optimization-design.md` の証跡概要を更新する。
- 設定変更を伴う運用ルール更新時は、`configs/backtest` と `src/vanguard/analysis/meta_model_*` の実装反映記録を正本へ追記する。

### 6.1 実装反映状況（2026-03-09）

運用前チェックで定義したSLO/停止条件は、以下へ反映済みである。

- 正本記録:
  - `roadmap.md` の `7`
  - `model-and-text-protocol.md` の `12.5`
  - `betting-optimization-design.md` の `5A.7`, `14`
- 設定:
  - `configs/backtest/meta_model_optimizer_t503_proxy_long_2023_2025_v2.toml`
  - `configs/backtest/meta_model_t503_proxy_long_best63_seed{7,21,42,84,168}.toml`
- 実装:
  - `src/vanguard/analysis/meta_model_optimizer.py`
  - `src/vanguard/analysis/meta_model_runner.py`

### 6.2 実装反映状況（2026-03-18〜19）

E-22〜E-26 による本番昇格と API 統合を反映済みである。

- 現行本番設定:
  - `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`
- 変更内容:
  - E-22: DM/TM+burden Stage 2 統合で本番昇格した
  - E-23: Split Odds Architecture 導入により `correction_factor_reference = 1.0` に再ベースライン化した
  - E-25: 種牡馬 PiT 産駒成績 7 特徴量を Stage 1 に採用した
  - E-26: Stage 2 特徴量探索 Step1-4 を完了し、採用維持/再検証/切り離し候補を定量定義した
  - `betting-optimization-design.md` §17: バックテスト・API 統合アーキテクチャを完了した
  - `api-contract.md` §10.11: PortfolioParams 統合規約を制定した
- 運用 SLO 閾値の正本:
  - `operations-guide.md` §7 を一次参照とする
- M3 同期記録:
  - `model-and-text-protocol.md` §16 に M3 実装完了・比較結果・暫定運用方針を追記済み
  - `roadmap.md` §3.5 / `operations-guide.md` O3 / `betting-optimization-design.md` §16.4 と同一結論で同期済み

### 6.3 実装反映状況（2026-03-20）

E-28 による M3 再検証フローの実装と結果同期を反映済みである。

- 実行コマンド:
  - `uv run task analysis:run-m3-flow -- --jobs 4 --trials 30`
- 追加実装:
  - `analysis:run-m3-flow` タスクと `scripts/run_m3_calibration_optimization.py` を追加した
  - 馬連/馬単の校正データセット生成、校正器保存、比較レポート自動生成を一体化した
- 成果物:
  - `artifacts/portfolio_opt/m3_flow/m3_calibration_dataset.csv`
  - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_comparison.csv`
  - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_comparison.md`
  - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_by_bet_type.json`
- 判定同期:
  - `roadmap.md` §3.6 / `operations-guide.md` O3（2026-03-20） / `model-and-text-protocol.md` §16.6 を同時同期し、`No-Go` 継続を固定した

### 6.4 実装反映状況（2026-03-30）

E-29 / E-30 による M3 Phase 3 完了と a4-compare 確定を反映済みである。

- 実行内容:
  - 合成特徴量 5 個追加 + 重要度 0 特徴量 4 個除外
  - 7 券種再最適化（100 trial）
  - 旧モデル比較（2 窓）
  - 5-seed 最終頑健性（`0,7,42,123,456`）
- 主成果物:
  - `artifacts/portfolio_opt/m3_flow_7bt_synthetic/m3_opt_30/`
  - `artifacts/portfolio_opt/m3_flow_7bt_synthetic/legacy_vs_m3_comparison.csv`
  - `artifacts/robustness/unified_opt_t67_fsd21_synthetic_20260330-201829/seed_summary.json`
  - `artifacts/portfolio_opt/best_portfolio_config.toml`（昇格反映済み）
- 判定同期:
  - `roadmap.md` §3.1/§3.3/§3.8
  - `operations-guide.md` O3（2026-03-30 夜）
  - `next-actions.md` §4（P2-3/a4-compare）
  - `model-and-text-protocol.md` §16.7（E-29/E-30）

## 7. ドキュメントレビュー実施フロー

コードを読まずにレビューする場合は、以下の順で実施する。

1. `roadmap.md` で最終目的と採用判定を確認する。
2. `model-and-text-protocol.md` でモデル判定根拠と再現性結果を確認する。
3. `betting-optimization-design.md` で執行制約とリスク制御を確認する。
4. `E-15`、`E-16`、`E-17` で数値根拠・運用ガード実装・監査出力を照合する。

レビュー完了条件:

- `ROI/DD/bets` の同時成立が文書上で確認できること。
- seed差分・期間差分の再現性が記録されていること。
- `roadmap.md` / `model-and-text-protocol.md` / `betting-optimization-design.md` の結論文に矛盾がないこと。
- `Go / Conditional Go / No-Go` 判定が同一理由で記録されていること。
- 補正係数再較正、執行制約段階開放、研究トラック分離の3論点が同期済みであること。
- `8%/12%` 補正係数閾値、`-3%` 日次停止、`連敗6`、Phase2開始条件（8週 `roi>=1.03` / `max_drawdown>=-0.05` / `n_bets>=150`）が文書間で一致していること。
- `E-17` 運用期間はフォワード累積 `n_bets>=300` とオッズ帯別スリッページ実測方針が同期されていること。

### 7.1 docs 完全性チェック

`Go / Conditional Go / No-Go` 判定前に、最低限以下を満たすこと。

1. 予測アルゴ仕様:
   - `architecture/system-design.md` に現行設定・主要閾値・成果物契約が記載されていること。
2. API 契約:
   - `architecture/api-contract.md` に現行エンドポイントと拡張契約（`refresh/predict/jobs`）が記載されていること。
3. 運用ランブック:
   - `analysis/operations-guide.md` に障害分類、停止条件、復旧条件が記載されていること。
4. 正本同期:
   - 上記文書の変更時に `roadmap.md` / `README.md` が同期更新されていること。

## 8. `docs_temp` 移管対応表

| docs_temp ソース                            | 主題                           | 移管先（docs）                              | 区分      |
| ------------------------------------------- | ------------------------------ | ------------------------------------------- | --------- |
| `docs_temp/database/README.md`              | DB全体像、テーブル群、方針     | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/database/design-principles.md`   | キー戦略、正規化方針           | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/database/relationships.md`       | リレーション、ゴーストレコード | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/database/partitions.md`          | パーティション運用             | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/database/views.md`               | MV/分析VIEW                    | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/etl/README.md`                   | ETL 6フェーズ、更新ルール      | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/etl/records.md`                  | レコード別処理詳細             | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/operations/scenarios.md`         | 日次/障害時運用                | `analysis/operations-guide.md`              | 統合      |
| `docs_temp/operations/automation.md`        | 自動化設計                     | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/operations/realtime.md`          | リアルタイム取得運用           | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/development/ml-features.md`      | 特徴量定義、派生更新           | `analysis/feature-dictionary.md`            | 移管      |
| `docs_temp/development/comment-analysis.md` | コメント特徴量、抽出仕様       | `analysis/feature-dictionary.md`            | 統合      |
| `docs_temp/database/tables-auxiliary.md`    | コメント特徴テーブル契約       | `architecture/data-platform-design.md`      | 移管      |
| `docs_temp/scraping/*`                      | 外部スクレイピング実装         | `architecture/data-platform-design.md` 参照 | 保留/参照 |
| `docs_temp/admin-ui/*`                      | JVStable管理UI                 | 取り込み対象外                              | 廃止候補  |
| `docs_temp/reference/*`                     | コード値、用語集               | 取り込み対象外（必要時のみ参照）            | 保留      |

### 8.1 実装一次情報（正本優先）

`docs_temp` 由来情報を正本化する際は、以下コードを優先根拠とする。

- 特徴量: `src/vanguard/analysis/features.py`, `src/vanguard/analysis/model.py`, `src/vanguard/analysis/profitability_runner.py`
- DB依存/データ結合: `src/vanguard/analysis/data_loader.py`, `src/vanguard/repositories/race_repository.py`
- DB実在監査: `scripts/check_data_summary.py`, `scripts/stage1_data_inventory.py`

## 9. 更新時チェック

1. 正本更新時は本書の導線と整合を確認する。
2. 証跡追加時は `analysis/evidence/README.md` のフェーズ配下へ配置する。
3. ファイル名変更時は `docs` 全体のリンク切れを確認する。
4. `docs_temp` は JVStable 文脈が混在するため、Vanguard 文脈へ翻訳して移管すること。
5. 実装と差異がある記述は、`docs` 側では「参考」ではなく「未実装/要確認」と明示すること。
