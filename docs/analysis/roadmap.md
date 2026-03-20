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
3. 生存性: `max_drawdown >= -0.20`
4. 安定性: seed差分、期間差分、券種差分で崩壊しないこと
5. 運用性: Web UI から週次運用フローが完結できること

## 3. 現在地（2026-03-19 更新）

### 3.1 状態

- 判定: `Conditional Go`
- 理由: 予測・評価の基盤は成立し、リアルタイム推論経路も完成したが、
  券種戦略は単勝中心であり、券種拡張の評価実績蓄積が未完である

### 3.2 確定事項

- Split Odds Architecture は継続する
  - 特徴量: T-30 オッズ
  - 決済評価: 確定オッズ
- 週次運用ワンコマンド（`run_weekly_pipeline.py`）は継続する
- Web UI の基本導線（日時選択 -> レース選択 -> データ更新 -> 予測）は継続する
- リアルタイム ML 推論が稼働可能である（パイプライン CSV 非依存）

### 3.3 直近の主要完了事項（2026-03-19）

1. **Phase B 完了**: 校正モデル導入（パラメトリック校正）、分数ケリー配分の実装
2. **Optuna 最適化と本番適用**: `PortfolioParams` の最適化結果を `best_portfolio_config.toml` に反映
3. **週次パイプラインへの券種別監査追加**: `no_bet_reason_distribution_by_bet_type` の出力
4. **リアルタイム ML 推論（Phase RT）完了**: モデル永続化、推論エンジン、3 段階戦略統合、テスト
5. **Phase C 完了**: データ駆動校正モデル (IsotonicRegression)、MILP ソルバ (PuLP+CBC)、ロバスト最適化 (tau パラメータ)、週次自動再校正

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
  2. Stage 2 特徴量 A/B の最終採否確定
  3. ローリング制約を含む再最適化
- DoD:
  - 8週ローリングで採用ゲートを維持する
  - 特徴量判定が「採用/除外」で固定される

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

### M3: 券種拡張（進行中: 実装完了・ゲート未達）

- 目的: `馬連/馬単` を段階導入し、ポートフォリオ最適化へ接続する
- 主要タスク:
  1. 券種カタログを正式版に更新する（対象/除外理由付き）
  2. 券種別のリスク上限（点数、流動性、連敗耐性）を定義する
  3. ポートフォリオ最適化を「券種横断」の目的関数へ更新する
- DoD:
  - 券種横断で `ROI/DD/回転率` を比較できる
  - Phase Gate で Go/No-Go 判定ができる
- 進捗:
  - 完了:
    1. `quinella/exacta` 候補生成と API 応答拡張
    2. MILP・Optuna の券種拡張
    3. 比較実行基盤（`artifacts/portfolio_opt/m3_compare/*` および `artifacts/portfolio_opt/m3_flow/*`）の整備
  - 未完:
    1. ROI/DD 採用ゲート達成
    2. Web UI の券種切替導線の本番接続

### M4: 高分散券種トラック（新設）

- 目的: `三連複/三連単` を研究トラックとして導入可否判断する
- 主要タスク:
  1. 高分散券種専用の評価軸（tail risk, bet concentration）を追加する
  2. 本番トラックと研究トラックを完全分離する
  3. 採用条件を厳格化する（最低母数、週次安定性、停止条件）
- DoD:
  - 本番影響なしで研究評価が実行可能である
  - 採否が証跡付きで判断できる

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

1. Stage 2 特徴量 A/B（`burden_ratio`, `domain_guard`）を週次で確定する
2. ローリング件数制約（4週/8週）を最適化に実装する
3. `win/show/wide` の券種別評価式を `portfolio_*` に実装する

### P2（券種拡張）

1. ~~`馬連/馬単` の評価器と制約を追加する~~ — **完了（2026-03-19）**
2. 券種横断のポートフォリオ最適化を導入する — **実装完了、採用判定は継続**
3. Web UI で券種プロファイル切替を提供する

### P3（研究）

1. `三連複/三連単` の研究トラックを分離実装する
2. 高分散券種向け停止条件を検証する
3. LLM 補助予測を券種選択へ統合可能か評価する

## 6. 判定ゲート（更新版）

### 6.1 共通ゲート

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`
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
   - 直近 8 週 `roi_proxy_corrected >= 1.03`、`max_drawdown >= -0.05`、`n_bets >= 250`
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
- `docs/analysis/model-and-text-protocol.md`
- `docs/architecture/betting-optimization-design.md`
- `docs/analysis/operations-guide.md`
- `docs/architecture/system-design.md`
- `docs/README.md`

## 10. 次担当への最短導線

1. 本書 `4`（M0〜M5）と `5`（P0〜P3）を確認する
2. `betting-optimization-design.md` の券種カタログと段階導入順を確認する
3. `operations-guide.md` Part 3 の実行順と判定表で実行計画を確定する
