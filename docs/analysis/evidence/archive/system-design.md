# Vanguard システム設計書（統合版）

> 移行中注記: 本書の統合先は `docs/spec/system-design.md` である。最新の正本は統合先を参照すること。本書は履歴参照専用とし、更新は統合先のみで実施すること。
> 旧参照読み替え: 本書内の `docs/analysis/*` および `docs/architecture/*` 参照は履歴表記である。現行正本は以下へ読み替えること。
>
> - `docs/analysis/next-actions.md` -> `docs/guide/execution-backlog.md`
> - `docs/analysis/operations-guide.md` -> `docs/guide/operations-guide.md`
> - `docs/analysis/roadmap.md` -> `docs/guide/strategy-and-roadmap.md`
> - `docs/analysis/model-and-text-protocol.md` / `docs/analysis/feature-dictionary.md` -> `docs/spec/methodology-and-metrics.md`
> - `docs/architecture/system-design.md` -> `docs/spec/system-design.md`
> - `docs/architecture/api-contract.md` / `docs/architecture/data-platform-design.md` -> `docs/spec/api-and-data-contract.md`
> - `docs/architecture/betting-optimization-design.md` -> `docs/spec/optimization-design.md`
> - `docs/architecture/webui-guide.md` -> `docs/spec/webui-guide.md`

## 1. 文書の目的

本書は、Vanguard の全体設計を統一的に定義する正本である。  
個別実装や分析実験の前提となるシステム境界、責務分離、主要データフロー、非機能要件を明確化し、開発者交代時も同一理解で運用できる状態を維持することを目的とする。

## 2. 対象範囲

- バックエンド API（FastAPI）
- 分析・学習基盤（`src/vanguard/analysis`）
- データアクセス層（PostgreSQL）
- フロントエンド（Next.js Web UI）
- 運用基盤（Docker Compose、公開経路、監視運用）

## 3. 設計原則

1. **時点整合性優先**: 予測・評価・執行で利用する情報は、当該時点で取得可能なものに限定する。
2. **再現可能性優先**: 実験結果は設定ファイル、成果物、証跡ドキュメントで再実行可能にする。
3. **責務分離**: 予測器設計、戦略設計、運用設計を分離し、寄与分離可能な意思決定を行う。
4. **採用ゲート統制**: ROI/DD/bets の同時成立を採用条件とし、単一指標の上振れ採用を禁止する。
5. **文書同期**: 設計変更時は `analysis` 正本と `architecture` 正本を同時更新する。

## 4. 全体アーキテクチャ

```text
User
  -> Web UI (Next.js)
    -> Backend API (FastAPI)
      -> Services
        -> Analysis Modules (ML / Backtest / Optimization)
        -> Repositories (DB access)
          -> PostgreSQL
```

- Web UI は表示・操作責務に限定する。
- API はユースケース境界として振る舞い、分析モジュールをオーケストレーションする。
- 分析モジュールは CLI/API 両経路で再利用可能な実装とする。

## 5. 主要ユースケース

1. **分析実験実行**: OOF生成、最適化、評価、証跡化を行う。
2. **予測提供**: レース単位の予測結果を API 経由で UI に提供する。
3. **戦略判定**: 執行判定ロジックにより BET/NO_BET を決定する。
4. **運用監査**: 再現性、時点整合、採用判定を文書と成果物で監査する。

## 6. 採用判定ゲート（正本）

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`
- `n_bets >= 150`
- `p20_weekly_bets >= 2.0`（週次運用時）
- seed差分・期間差分で同条件を維持すること
- 注記: `T-30` 主軸運用を維持し、採用ゲート閾値は据え置く。

詳細判定は `docs/analysis/roadmap.md` を正本とする。

## 7. システム境界・責務

### 7.1 外部システム

1. PostgreSQL（同一LAN上データソース）
2. LLM API（補助予測・分析）
3. 公開経路（Cloudflare/Tunnel）
4. ユーザー端末（ブラウザ）

### 7.2 内部コンテキスト

1. Presentation（Next.js）
2. Application（FastAPI）
3. Analysis（`src/vanguard/analysis`）
4. Data Access（`repositories`, `db`）
5. Operations（Docker/運用監視）

### 7.3 依存方向

```text
UI -> API -> Analysis -> Repository -> DB
```

逆方向依存は許可しない。

## 8. API 契約方針

1. API はユースケース単位で公開する。
2. 入出力は Pydantic で検証する。
3. 破壊変更はバージョニングで管理する。
4. 長時間処理は非同期実行（`job_id` 返却）を原則とする。
5. エラーは `code/message/details` の統一形式とする。

## 9. データ設計方針

### 9.1 データ区分

1. マスタデータ
2. 時系列スナップショット
3. 学習データ（特徴量/ラベル/OOF）
4. 評価データ（バックテスト/run_meta/証跡）

### 9.2 時点整合ルール

1. オッズ正規経路は `race_entries.odds_anomaly.snapshots.t6`（発走30分前）とする。
2. T-30不足期間は確定後オッズ代理を許可するが、補正係数を必須適用する。
3. 学習・評価は Walk-Forward を基本とし、未来情報混入を禁止する。

### 9.3 セキュリティ・品質

1. 接続情報は `.env` + `BaseSettings` で管理する。
2. SQL はパラメータバインドのみ許可する。
3. 結合キー不一致行は学習対象から除外する。

### 9.4 詳細設計の参照先

本章は方針レベルを扱う。DB/ETL/データ契約の詳細は以下を正本とする。

1. `docs/spec/api-and-data-contract.md`
2. `docs/spec/optimization-design.md`

## 10. 予測アルゴリズムのアーキテクチャ（正本）

本章は `docs/analysis` 側の運用知見を、`architecture` 正本として再構成したものである。  
重複を許容し、予測アルゴリズムの設計意図、処理境界、入出力契約を
本書単体で追跡可能にすることを目的とする。

### 10.0 正本設定（固定・現行仕様）

週次運用（T-30 本線）の正本設定は以下である。

- 設定ファイル: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`（合議 D1。旧主レーン: `meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`）
- 実行名: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1`
- 主要固定値:
  - `objective = huber`
  - `threshold = -0.754451197680808`
  - `trigger_mode = race_top1`
  - `max_bets_per_race = 1`
  - `min_odds = 5.0`
  - `max_odds = 43.0`
  - `odds_slippage_rate = 0.03`
  - `correction_factor_reference = 1.0`
  - `phase2_unlock_window_weeks = 8`
  - `phase2_unlock_min_bets = 150`（Phase2 ゲート。正本は `docs/analysis/operations-guide.md` §7）

### 10.1 設計対象と到達目標

予測アルゴリズムは以下の2段構成を基本とする。

1. 第1段: 勝率推定器（確率予測）
2. 第2段: 執行判定メタモデル（期待リターン予測）

最終目的は「勝率推定」そのものではなく、以下の実運用指標を同時達成
することである。

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`
- `n_bets >= 150`
- seed差分・期間差分の再現性維持

### 10.2 第1段（勝率推定器）アーキテクチャ

#### 10.2.1 入力データと特徴量層

第1段は、DBから取得したレース・馬情報を特徴量化して学習する。

```text
DB -> build_backtest_dataframe() -> build_features() -> train dataset
```

特徴量層は以下で構成する。

1. 数値統計特徴
2. オッズ・人気関連特徴（時点整合可能な情報のみ）
3. テキスト由来特徴（`sc_only` など）

第1段の役割は、各馬の勝率を推定し OOF 予測を生成することである。  
Stage 2 の入力母集団を安定供給する。

特徴量ポリシーの一次正本は `docs/analysis/feature-dictionary.md` とする。  
変更時は `feature-dictionary.md` と本書を同時更新する。

#### 10.2.2 学習方式

学習は Walk-Forward を標準方式とする。  
任意の fold において、訓練期間より未来の情報を訓練へ混入させない。

```text
for fold in time_ordered_folds:
  train_on(past)
  predict_on(future_holdout)
  append_as_oof()
```

この結果、全期間の OOF（Out-Of-Fold）予測が得られる。

#### 10.2.3 キャリブレーション層

第1段の出力確率には校正層を適用できる。

- `none`
- `platt`
- `isotonic`

採用方式は固定しない。期間・目的関数に応じて比較し、実収益指標を
含む判定で決定する。

#### 10.2.4 第1段の出力契約

第1段の標準出力は `predictions` 系成果物である。  
最低限の契約列は以下とする。

1. `race_id`
2. `horse_number`
3. `pred_proba`
4. 学習・推論時点識別に必要な日付列（`race_date` 等）

この OOF 出力は第2段メタモデルの入力母集団となる。

### 10.3 第2段（執行判定メタモデル）アーキテクチャ

#### 10.3.1 目的

第2段は「勝つ馬」を当てるモデルではなく、
「買うべき馬券か」を判定するモデルである。  
第1段の確率予測と市場オッズの乖離を入力として、
期待リターンの真贋を学習する。

勝率予測と市場情報から、ベット候補の期待値を回帰する。  
出力 `pred_return` を執行トリガーへ変換する。

#### 10.3.2 メタデータセット構築

`build_meta_dataset.py` で第1段 OOF とオッズ情報を結合する。

主要な設計要素は以下である。

1. 結合キー: `race_id + horse_number`
2. 期待値系特徴: `implied_prob`, `confidence_gap`, `base_ev`
3. レース文脈特徴: `race_confidence_gap_max` など
4. 時点整合オッズ: `snapshots.t6` を正規経路とする

現行 Stage 2 入力データの具体パス例:
`artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden_split_odds.csv`

オッズ時点の契約:

- 特徴量は `race_entries.odds_anomaly.snapshots.t6`（T-30）を正規経路とする
- 決済は確定オッズを用いる（Split Odds Architecture）

キー契約:

- 主要結合キー: `race_id + horse_number`
- 欠損時方針: キー不整合行は学習対象から除外する。時点整合に反する列は入力から除外する。

#### 10.3.3 目的変数

第2段の主目的変数は回帰値 `target_return` とする。  
同時に監査用の二値ターゲット `is_profitable_bet` を持つ。

```text
raw_return = target_win * odds_t30 - 1.0
target_return = clip(raw_return, -1.0, clip_max)
is_profitable_bet = raw_return > 0
```

上側クリップ（Winsorize）は極端値ノイズ抑制を目的とする。

#### 10.3.4 学習と評価

モデルは `LightGBMRegressor(objective="huber")` を標準とする。  
評価は Walk-Forward を必須とし、以下を併記する。

1. 回帰評価（MAE等）
2. 順位監査（PR-AUC on `is_profitable_bet`）
3. 執行後評価（ROI/DD/bets）

本線執行要件:

- `trigger_mode = race_top1`
- `trigger_topk = 1`
- `max_bets_per_race = 1`
- オッズ帯: `min_odds = 5.0`, `max_odds = 43.0`

#### 10.3.5 執行判定層

メタモデル出力 `pred_return` を執行トリガーへ変換する。

- `absolute`（閾値超え）
- `race_top1` / `race_topk`（レース内相対順位）
- `daily_top_ratio`（日次上位比率）

この判定層は最適化対象であり、モデル本体と同時探索できる設計とする。

#### 10.3.6 現行特徴量判定（E-26 同期）

Stage 2 の特徴量探索 Step1-4（E-26）に基づく現行分類は以下である。

- 採用維持(高): `odds_confirmed`, `pred_proba_zscore_race`, `tm_score`, `tm_score_zscore`, `weight_change_rate` ほか
- 再検証: `burden_ratio`
- 切り離し候補: `domain_guard`

注記:

- 上記は Step5（週次実運用再現）前の暫定分類である
- 週次 A/B 比較により最終運用分類へ昇格する
- 詳細証跡: `docs/analysis/evidence/phase45/feature-exploration-stage2-ablation-20260318.md`

### 10.4 E2E 最適化アーキテクチャ

Vanguard は「予測精度最適化」と「収益最適化」の乖離を前提とする。  
そのため trial 内で以下を直列実行する E2E 方式を採用する。

```text
trial:
  train (WF) -> OOF/pred_return -> portfolio simulation -> objective
```

主な実装責務は以下である。

1. `model_reoptimizer.py`（第1段最適化）
2. `meta_model_optimizer.py`（第2段+執行同時最適化）
3. `portfolio_simulator.py`（財務指標算出）

目的関数は ROI 単独ではなく、必要に応じて DD/bets ペナルティ付き
統合スコアを使用する。

### 10.5 オッズガバナンスと補正係数運用

#### 10.5.1 正規評価経路

評価の正規経路は発走30分前オッズ（`snapshots.t6`）である。  
これは因果整合と監査適格性を担保するための必須条件である。

#### 10.5.2 不足期間の代理評価

T-30オッズが長期で不足する場合、確定後オッズを代理使用できる。  
ただし、以下を必須条件とする。

1. 同一 BET リストで `roi_t30` と `roi_confirmed` を比較する
2. `correction_factor` を重複期間で推定する
3. 保守係数（信頼区間下限）を採用可能とする
4. 最終判定は `roi_proxy_corrected` で行う
5. 長期学習データ生成では、`odds_t30` 実測率と代理率を分離監査し、
   `dataset_meta.json`（`rows_with_t30`, `rows_with_proxy_odds`, `effective_odds_coverage_rate`）を保存する

### 10.6 成果物とインターフェース契約

予測アルゴリズム運用における最小成果物は以下とする。

1. 実行設定（`configs/backtest/*.toml`）
2. 予測出力（OOF/推論CSV）
3. 実行メタ（`run_meta.json`）
4. 評価集計（ROI/DD/bets、seed/期間差分）
5. 証跡文書（`docs/analysis/evidence/`）

これらは相互参照可能であることを必須とする。

週次運用における成果物契約の具体パスは以下とする。  
最低限、以下の成果物を毎回生成すること。

- `artifacts/meta_model/<run_name>/<timestamp>/run_meta.json`
- `artifacts/meta_model/<run_name>/<timestamp>/predictions_meta.csv`
- `artifacts/monitoring/mvp_weekly/<week_label>_summary.json`
- `artifacts/monitoring/mvp_weekly/weekly_comparison.csv`
- `artifacts/monitoring/mvp_weekly/weekly_comparison.md`

### 10.7 変更時の影響範囲ルール

予測アルゴリズム変更時は、最低でも以下を同時更新する。

1. 本章（architecture 正本）
2. `docs/analysis/roadmap.md`
3. `docs/analysis/model-and-text-protocol.md`
4. 対応する証跡ドキュメント

以下を変更する場合は、本書を必ず更新する。

1. `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`（および監査用旧主系 TOML）の主要値
2. 採用ゲート閾値
3. Stage 2 の採用維持/再検証/切り離し分類
4. 週次標準シーケンス

同時更新先:

- `docs/analysis/roadmap.md`
- `docs/analysis/next-actions.md`（**実作業キューに影響するとき**）
- `docs/analysis/model-and-text-protocol.md`
- `docs/spec/optimization-design.md`
- `docs/analysis/feature-dictionary.md`
- `docs/README.md`

### 10.8 実装モジュール対応表（関数/CLI単位）

予測アルゴリズムに関わる主要実装と責務の対応を以下に固定する。
本表は「設計変更時にどのコードを見ればよいか」を示す一次導線である。

| レイヤ         | モジュール                                             | 主要エントリ                     | 責務                                        | 主な入出力                            |
| -------------- | ------------------------------------------------------ | -------------------------------- | ------------------------------------------- | ------------------------------------- |
| 第1段前処理    | `src/vanguard/analysis/data_loader.py`                 | `build_backtest_dataframe()`     | 学習用基礎データの抽出・整形                | DB -> DataFrame                       |
| 第1段特徴量    | `src/vanguard/analysis/features.py`                    | `build_features()`               | 第1段特徴量生成                             | DataFrame -> feature DataFrame        |
| 第1段学習      | `src/vanguard/analysis/model.py`                       | `run_walk_forward()`             | Walk-Forward学習とOOF生成                   | features -> OOF predictions           |
| 第1段最適化    | `src/vanguard/analysis/model_reoptimizer.py`           | CLI (`python -m ...`)            | 第1段ハイパーパラメータ探索                 | config -> best trial / artifacts      |
| メタデータ構築 | `src/vanguard/analysis/build_meta_dataset.py`          | CLI (`python -m ...`)            | OOFとオッズ・文脈特徴の結合                 | predictions + odds -> meta dataset    |
| 長期学習データ | `src/vanguard/analysis/build_training_dataset.py`      | CLI (`python -m ...`)            | v0契約で `train_long/gate_recent` を生成    | DB -> parquet + dataset_meta.json     |
| 補正係数推定   | `src/vanguard/analysis/correction_factor_estimator.py` | CLI (`python -m ...`)            | `roi_t30`/`roi_confirmed` 比較と係数推定    | overlap dataset -> correction factor  |
| 第2段学習      | `src/vanguard/analysis/meta_model_runner.py`           | CLI (`python -m ...`)            | Huber回帰メタモデルのWalk-Forward評価       | meta dataset -> pred_return / metrics |
| 第2段最適化    | `src/vanguard/analysis/meta_model_optimizer.py`        | CLI (`python -m ...`)            | モデル+執行トリガーのE2E同時探索            | config -> best params / run_meta      |
| 執行評価       | `src/vanguard/analysis/portfolio_simulator.py`         | `simulate_*` 系                  | BET判定後の財務指標評価                     | decision inputs -> ROI/DD/bets        |
| 戦略探索       | `src/vanguard/analysis/portfolio_optimizer.py`         | CLI (`python -m ...`)            | 戦略パラメータ探索                          | config -> selection score             |
| モデル保存     | `src/vanguard/analysis/profitability_runner.py`        | `save_model_artifacts()`         | リアルタイム推論用モデルの永続化            | WalkForwardResult -> joblib / json    |
| RT特徴量生成   | `src/vanguard/services/realtime_features.py`           | `build_single_race_features()`   | 1レース分の特徴量をDBから生成               | race_id -> feature DataFrame          |
| RT推論エンジン | `src/vanguard/services/inference_engine.py`            | `predict_race()`                 | 保存済みモデルでリアルタイム推論            | race_id -> (horse_number, prob) list  |
| 予測サービス   | `src/vanguard/services/prediction_service.py`          | `_build_prediction_payload()`    | 3段階戦略と7券種で予測を生成しAPI応答を構築 | RaceDetail -> PredictionResultPayload |
| RT用DBクエリ   | `src/vanguard/repositories/race_repository.py`         | `fetch_race_feature_data()` ほか | 1レース分の特徴量生データ取得               | race_id -> dict list                  |
| 券種別校正     | `src/vanguard/analysis/bet_type_calibrator.py`         | `train_all()` / `predict_*()`    | 複勝確率・オッズ・ワイド共起の校正          | OOF -> calibrators -> artifacts       |
| MILPソルバ     | `src/vanguard/analysis/milp_selector.py`               | `select_tickets_milp*()`         | PuLP+CBCで馬券選抜を厳密最適化              | candidates -> selected tickets        |

補足:

1. CLI実行パラメータは `configs/backtest/*.toml` を正本とする。
2. 実行ごとの監査値は `run_meta.json` を一次参照とする。
3. 章 `10.5` の時点整合ルールに反するI/O変更は禁止する。

### 10.8.1 リアルタイム推論アーキテクチャ（2026-03-19 追加）

#### 概要

従来のバッチパイプライン（CSV 参照）に加え、保存済み Stage 1 LightGBM モデルを用いた
リアルタイム推論経路を導入した。これにより、パイプライン CSV にないレースでも
DB から特徴量を生成し、ML 予測を実行可能となった。

#### データフロー

```text
[学習時（1回）]
  profitability_runner
    -> run_walk_forward() 最終fold
    -> save_model_artifacts()
    -> artifacts/models/
         stage1_model.joblib
         stage1_calibrator.joblib
         stage1_te_maps.joblib
         stage1_feature_columns.json
         (任意) stage1_ranker.joblib + stage1_ranking_aux.json  # ranking_aux blend かつ非アンサンブル時

[API リクエスト時]
  POST /api/races/{race_id}/predict
    -> prediction_service._build_prediction_payload()
       1. パイプライン CSV 検索 (predictions_meta.csv)
       2. CSV にない場合 -> リアルタイム推論:
          a. realtime_features.build_single_race_features(race_id)
             -> race_repository.fetch_race_feature_data()
             -> race_repository.fetch_entry_stats_single()
             -> race_repository.fetch_previous_races_single()
             -> race_repository.fetch_discourse_eval_single()
             -> features.build_features()
          b. inference_engine.predict_race(race_id)
             -> _load_engine() (キャッシュ付きモデルロード)
             -> _apply_target_encoding()
             -> LGBM predict_proba()
             -> (任意) LambdaRank スコアのレース内 softmax + ranking_aux 重みでブレンド
             -> _apply_calibration()
          c. prediction_service._build_realtime_candidates()
       3. モデルも未保存の場合 -> オッズ近似フォールバック
```

#### モデルアーティファクト契約

`artifacts/models/` に **最低 4 ファイル**を保存する。`ranking_aux_mode=blend` かつ **CatBoost アンサンブル無効**の学習では **補助 ranker 2 ファイル**が追加される。

| ファイル                      | 形式   | 内容                                              |
| ----------------------------- | ------ | ------------------------------------------------- |
| `stage1_model.joblib`         | joblib | LGBMClassifier（最終 fold 学習済み）              |
| `stage1_calibrator.joblib`    | joblib | キャリブレータ + 手法名の dict                    |
| `stage1_te_maps.joblib`       | joblib | Target Encoding マッピング + 全体平均             |
| `stage1_feature_columns.json` | JSON   | モデルが期待する特徴量カラム名リスト              |
| `stage1_ranker.joblib`        | joblib | （任意）LGBMRanker（補助ブレンド用）              |
| `stage1_ranking_aux.json`     | JSON   | （任意）`ranking_aux_mode` / `ranking_aux_weight` |

モデルの再生成は `profitability_runner` を実行することで行う。
Docker コンテナからは `./artifacts:/app/artifacts:ro` マウント経由で参照する。

#### 推論エンジン設計

- スレッドセーフなシングルトンキャッシュにモデルを保持する
- 初回リクエスト時に遅延ロードし、以降はキャッシュを再利用する
- `invalidate_cache()` でモデル更新時にキャッシュを無効化可能である
- モデル未保存時は `None` を返し、呼び出し元がフォールバック経路へ遷移する

#### 予測ソース優先順位

`prediction_service` は以下の 3 段階で予測ソースを選択する。

| 優先度 | ソース               | 戦略識別子               | 条件                                   |
| ------ | -------------------- | ------------------------ | -------------------------------------- |
| 1      | パイプライン CSV     | `portfolio_opt_pipeline` | `predictions_meta.csv` に race_id あり |
| 2      | リアルタイム ML 推論 | `portfolio_opt_realtime` | モデル保存済み + 特徴量生成成功        |
| 3      | オッズ近似           | `portfolio_opt_fallback` | 上記いずれも利用不可時                 |

#### 変更影響範囲

本アーキテクチャの変更時は以下を同時更新すること。

- `src/vanguard/services/inference_engine.py`
- `src/vanguard/services/realtime_features.py`
- `src/vanguard/analysis/model.py`（`ModelArtifacts` 定義）
- `src/vanguard/analysis/profitability_runner.py`（`save_model_artifacts`）
- `docs/spec/system-design.md`（本節）
- `docs/spec/api-and-data-contract.md` §10.11
- `docs/spec/optimization-design.md` §17.6

### 10.8.2 現行稼働モデル一覧（一本化）

本節は「現在どの予測モデルがどこで使われているか」を一本化して示す正本である。
詳細実装は §10.8 / §10.8.1 のモジュール対応表およびデータフローを参照すること。

| レイヤ            | モデル実体                                           | 学習/生成エントリ                                                    | 推論/利用エントリ                                                      | 主成果物                                                                             | 現行運用メモ                                                                                 |
| ----------------- | ---------------------------------------------------- | -------------------------------------------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------- |
| 第1段（馬単位）   | `LightGBMClassifier`（必要に応じ `LGBMRanker` 補助） | `src/vanguard/analysis/profitability_runner.py` (`run_walk_forward`) | `src/vanguard/services/inference_engine.py` (`predict_race`)           | `artifacts/models/stage1_model.joblib` ほか（`stage1_*`）                            | 現行主系は Trial67 系設定を使用。`ranking_aux_mode=blend` の場合のみ補助 ranker を併用する。 |
| 第2段（執行判定） | `LightGBMRegressor(objective="huber")`               | `src/vanguard/analysis/meta_model_runner.py`                         | `meta_model_runner` 出力 `predictions_meta.csv` を週次執行判定で利用   | `artifacts/meta_model/<run_name>/<timestamp>/predictions_meta.csv` / `run_meta.json` | 現行主系設定は `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` 系列である。         |
| 券種別校正        | `IsotonicRegression` 群 + ワイド共起係数             | `src/vanguard/analysis/bet_type_calibrator.py` (`train_all`)         | `src/vanguard/services/prediction_service.py` (`predict_*` 呼び出し)   | `show/quinella/exacta/trio/trifecta_*_calibrator.joblib` + `wide_cooccurrence.json`  | 7券種（`win, show, wide, quinella, exacta, trio, trifecta`）のEV算出を補助する。             |
| 券種配分最適化    | 7券種ポートフォリオ最適化パラメータ（モデル外）      | `src/vanguard/analysis/portfolio_optimizer.py`                       | `prediction_service` / `run_weekly_pipeline`（`PortfolioParams` 読込） | `artifacts/portfolio_opt/best_portfolio_config.toml`                                 | 予測器そのものではなく、EV閾値・配分重み・上限の執行パラメータを担う。                       |

補足:

1. API の予測ソース優先順位は §10.8.1 の通り、`portfolio_opt_pipeline` -> `portfolio_opt_realtime` -> `portfolio_opt_fallback` である。
2. 第1段と第2段は別モデルであり、7券種最適化は主に執行パラメータ最適化である。
3. CatBoost は実装上サポートされるが、現行主系設定では常時有効とは限らないため、採用可否は run-config と `run_meta.json` を正として判定すること。

### 10.8.3 モデル別タスクリスト（運用・改善）

本節は 10.8.2 の 3 系統モデルについて、実運用で回すタスクを固定化したチェックリストである。
週次運用時は本節を起点にし、詳細手順は `docs/analysis/operations-guide.md` を参照すること。
実行優先度・実施ログの正本は `docs/analysis/next-actions.md` とし、本節はモデル単位の責務定義として運用する。

#### `next-actions.md` との対応

| モデル系統                              | 実作業キュー（主対応）                                                               |
| --------------------------------------- | ------------------------------------------------------------------------------------ |
| A. 勝率判定モデル（第1段, Stage1）      | P0-A（新週到達後の再実行）, P1-1, P3-5, P3-6                                         |
| B. 執行判定メタモデル（第2段）          | P0-A（新週到達後の判定確認）, P1-1, P1-2, P1-4, P2-4                                 |
| C. 券種別オッズ/確率校正モデル（7券種） | P0-A（券種別実測確認）, P2-3, P3-3                                                   |
| 横断（モデル共通の運用・品質・証跡）    | P0-B（ドキュメント同期）, P1（週次監査）, P2-5（回帰テスト化）, P3（研究バックログ） |

#### A. 勝率判定モデル（第1段, Stage1）

- [x] 主系設定（Trial67 系）で OOF / run を再現可能に維持する
- [x] `artifacts/models/stage1_*` の推論バンドルを生成・更新する
- [x] `inference_engine` でリアルタイム推論可能であることを確認する
- [x] batch vs realtime の整合テストを通す
- [ ] 週次データ到達後に再学習を実行し、直近 window 指標（ROI/DD/bets）を監査する
- [ ] 必要時に特徴量追加案（P3 系）を A/B 検証へ昇格する

#### B. 執行判定メタモデル（第2段）

- [x] 主系レーン（`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1` 系）を正本として運用する
- [x] `run_weekly_pipeline` の fail-fast / 週次監査 / 推奨判定連携を維持する
- [x] future week 混入を防ぐ週次サマリ集計ロジックを適用する
- [ ] `rollback_guardrail_streak` の stop 要因を週次で分解し、連続 stop の根因を記録する
- [ ] `recommended_action != stop` の連続週を監視し、再判定条件を満たしたら次施策へ進む
- [ ] 主系・shadow の比較レポートを更新し、運用レーン切替の要否を判断する

#### C. 券種別オッズ/確率校正モデル（7券種）

- [x] 7券種（`win, show, wide, quinella, exacta, trio, trifecta`）の校正器を学習・保存する
- [x] `prediction_service` から校正器を参照し、券種別 EV 算出へ反映する
- [x] 週次パイプラインで券種別監査（`metrics_by_bet_type`, `no_bet_reason_distribution_by_bet_type`）を出力する
- [ ] 週次で校正データセットを更新し、校正器のドリフトを監視する
- [ ] `real_confirmed_ratio` の不足期間を監視し、確定オッズ到達後に再評価する
- [ ] 券種別 no-bet 閾値の再調整が必要かを定期レビューする

### 10.9 標準シーケンス（実行順）

予測アルゴリズムの標準実行順は以下とする。

```text
1) 第1段 OOF生成
   data_loader -> features -> model.run_walk_forward
2) メタデータセット構築
   build_meta_dataset
3) （必要時）補正係数推定
   correction_factor_estimator
4) 第2段 学習/最適化
   meta_model_runner or meta_model_optimizer
5) 執行評価と監査
   portfolio_simulator -> run_meta / evidence
```

例外なく、各段階で生成された成果物パスを次段へ明示入力すること。

週次運用の標準シーケンスは以下とする。

1. Stage 1 OOF 生成
2. Stage 2 メタデータセット構築
3. `meta_model_runner` 実行
4. `run_weekly_pipeline.py` による週次監査更新
5. `weekly_comparison.csv/.md` 更新

週次運用の標準コマンド（`operations-guide.md` §4 を正本とする）:

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<YYYYwWW>" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml" \
  --confirmed-odds-source "<CONFIRMED_ODDS_SOURCE_PATH>" \
  --count-for-cg1
```

`single_race_opt` の段階導入監査（`P2-7 Step5`）では、次を追加する。

```bash
uv run python scripts/run_weekly_pipeline.py \
  --week-label "<YYYYwWW>" \
  --run-config-path "<PRIMARY_TOML>" \
  --shadow-config-path "<SHADOW_TOML>" \
  --single-race-selector-mode "milp" \
  --continue-on-primary-stop
```

監査時の確認順:

1. 週次 JSON（`artifacts/monitoring/mvp_weekly/<week>.json`）の `single_race_opt_monitoring.selector_mode`
2. 同 JSON の `operation_recommendation`, `rollback_status`, `no_bet_rate`
3. `validate-single-race-shadow-guardrails` の `additional_stop_weeks`, `mean_n_bets_ratio`, `mean_no_bet_rate_delta`

最小 JSON 例（`mvp_weekly/<week>.json` の監査対象部分）:

```json
{
  "week_label": "2026w12",
  "single_race_opt_monitoring": {
    "selector_mode": "milp"
  },
  "operation_recommendation": {
    "action": "continue",
    "recommended_bet_size_scale": 1.0,
    "reason": "cf_drift_status_ok"
  },
  "rollback_status": "ok",
  "no_bet_rate": 0.12
}
```

監査上は、`selector_mode` が投入値と一致することを起点に、
同一ファイル内の運用判定（`operation_recommendation`, `rollback_status`, `no_bet_rate`）と
shadow 検証結果を突合すること。

段階導入フローの詳細証跡は
`docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md` を正本とする。

単勝バックテスト正本 Trial 67 のオッズ帯に揃えた**研究用**週次レーンは `configs/backtest/meta_model_weekly_phase_d_t67_odds_alignment.toml` 等を参照する（`docs/analysis/evidence/archive/phase-d-alignment.md`）。

### 10.10 次段MVP実行計画（完了・歴史記録）

注記: 本節（§10.10〜§10.10.6）は MVP 検証時（2026-03-09）の記録である。
§10.0 の第2段正本は **2026-03-24 合議**により `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` に更新された（以前は `meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`）。
以下は再現性監査と意思決定の経緯を参照するために保持する。

次段は「第2段メタモデルを含む E2E 評価を1本再現可能に通すこと」を
最小到達目標とする。探索規模の拡大より、再現可能な成功系の確立を優先する。

#### 10.10.1 完了条件（DoD）

次段MVPは以下をすべて満たした時点で完了とする。

1. 固定設定の E2E 実行を同一手順で2回実施し、`run_meta.json` の主要指標
   （`roi_proxy_corrected`, `max_drawdown`, `n_bets`）が許容差内で一致すること
2. 生成成果物（設定、予測出力、評価集計、証跡文書）が `10.6` の契約を満たすこと
3. 採用判定ゲート（章 `6`）を判定可能な形で証跡に明示されること
4. 実行手順が1ページ以内で記述され、担当者交代時に再実行可能であること

#### 10.10.2 今回の除外範囲（Out of Scope）

次段MVPでは以下を実施しない。

1. 新規特徴量群の大規模追加
2. LLM補助予測の本番統合
3. 全期間再学習や大規模ハイパーパラメータ探索
4. Web UI からの全自動起動連携

#### 10.10.3 直近タスク分解（7タスク）

1. 固定実行設定の確定: `configs/backtest/*.toml` のMVP設定を1本固定する
2. 第1段 OOF 再生成: 固定設定で `run_walk_forward()` を実行し成果物を確定する
3. メタデータセット固定化: `build_meta_dataset.py` の入力パスを固定し再現確認する
4. 第2段評価1本化: `meta_model_runner.py` で単一路線の評価を完走させる
5. 執行評価確定: `portfolio_simulator.py` で ROI/DD/bets を算出し `run_meta` を保存する
6. 証跡文書化: `docs/analysis/evidence/` に設定・結果・判定を1枚で記録する
7. 再実行監査: 同一設定で再実行し、差分と許容範囲を証跡に追記する

#### 10.10.4 最初に通す評価シナリオ（単一）

最初の1本は以下に固定する。

- 目的: E2E 経路の再現可能性確認
- データ範囲: 既存の検証期間から代表1期間を固定
- 判定: 章 `6` のゲート3指標を算出可能であることを最低条件とする
- 成果物: `run_meta.json`、評価CSV、証跡Markdownを必須提出物とする

#### 10.10.5 固定設定と実行コマンド

次段MVPの第2段評価は以下の単一設定に固定する。

- 固定設定: `configs/backtest/meta_model_t503_mvp_e2e_20260309.toml`
- 出力先: `artifacts/meta_model/`

標準実行コマンドは以下とする。

```bash
uv run python -m vanguard.analysis.meta_model_runner \
  --config "configs/backtest/meta_model_t503_mvp_e2e_20260309.toml" \
  --output-root "artifacts/meta_model"
```

再現性監査では同一コマンドを2回実行し、`run_meta.json` の主要指標差分を比較すること。

#### 10.10.6 MVP暫定採用候補（2026-03-09時点）

比較検証の結果、次段MVPの暫定採用候補は以下とする。

- 候補設定: `configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed.toml`
- 変更意図: 日次損失率停止を緩和し、`n_bets` 下限未達を解消する
- 実行コマンド:

```bash
uv run python -m vanguard.analysis.meta_model_runner \
  --config "configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed.toml" \
  --output-root "artifacts/meta_model"
```

暫定候補の基準値（再現実行で一致）:

1. `n_bets = 152`
2. `roi_proxy_corrected = 1.2543531886269905`
3. `max_drawdown = -0.010743415019098862`

詳細証跡は `docs/analysis/evidence/phase45/mvp-e2e-baseline.md` を参照すること。

運用判定ステータスは **Go 判定候補** とする。理由は以下である。

1. M3 7券種再最適化（100 trial）と旧モデル比較で 2 窓とも改善し、5-seed（`0,7,42,123,456`）で `STABLE` を確認したこと
2. 本番設定 `artifacts/portfolio_opt/best_portfolio_config.toml` を最新構成へ昇格反映済みであること
3. 最終 Go 判定には、最新設定での週次ドライランと監査値確認を完了する必要があること

次段の必須是正項目:

1. 最新 7 券種設定で週次ドライランを実施し、`metrics_by_bet_type` と `no_bet_reason_distribution_by_bet_type` を確認すること
2. 補正係数の週次再較正ログを保持し、`8%/12%` ドリフト閾値で縮小/停止を運用すること
3. 7 券種化後の件数分布に合わせ、見送り率・ローリング安定性の警告閾値を再調整すること

オッズ帯別スリッページ仕様の詳細は
`docs/analysis/evidence/phase45/dynamic-slippage-spec.md` を参照すること。

## 11. 実行・運用方針

1. 開発環境は WSL2 + Docker Compose とする。
2. ログは `structlog` に統一し、`print()` を禁止する。
3. 編集後は `lint/format/typecheck/test` を通過させる。
4. リリース前に ROI/DD/bets、seed差分、期間差分を再検証する。
5. 監視項目は連敗期間、DD急拡大、件数急減、補正係数急変を最小集合とする。

## 12. 関連文書

- Web UI技術構成・運用手順: `docs/spec/webui-guide.md`
- データ基盤設計（DB/ETL/契約）: `docs/spec/api-and-data-contract.md`
- 予測アルゴリズム現行仕様: 本書 §10
- API 契約仕様: `docs/spec/api-and-data-contract.md`
- モデル運用・分析運用: `docs/analysis/operations-guide.md`
- 分析正本: `docs/analysis/roadmap.md`

## 13. 変更管理ルール

以下の変更は、本書と関連設計書の更新を必須とする。

1. APIエンドポイントの追加・削除・互換性破壊
2. DBアクセス責務の変更
3. 採用ゲートや判定指標の変更
4. 公開経路や運用手順の変更
5. 分析結果の正本結論の変更

同時更新先:

- `docs/analysis/roadmap.md`
- `docs/analysis/model-and-text-protocol.md`
- `docs/spec/optimization-design.md`
- `docs/analysis/feature-dictionary.md`
- `docs/README.md`
- `docs/analysis/operations-guide.md`
- `docs/spec/system-design.md`（本書自身）

## 14. レビュー観点

1. 設計と実装の責務境界が一致しているか
2. 時点整合ルールが守られているか
3. 採用ゲートが文書間で一致しているか
4. 運用手順が再現可能か
5. 予測アルゴリズム章の入出力契約が成果物と一致しているか

## 15. Web UI 実運用設計（固定）

### 15.1 運用導線

完成後の実運用では、利用者は Web UI から以下の順で操作する。

1. 日付選択
2. レース選択
3. 出馬表確認
4. 任意で最新データ取得
5. 予測実行と馬券候補確認

この導線は `docs/spec/webui-guide.md` Part 3 を正本とする。

### 15.2 アプリケーション境界

Web UI 主導運用では、API 境界を以下の 2 系統に分割する。

1. 参照系（同期）
   - `races/dates`, `races`, `races/{race_id}`
2. 実行系（非同期）
   - `races/{race_id}/refresh`, `races/{race_id}/predict`, `jobs/{job_id}`

実行系はジョブ ID を返却し、UI はポーリングまたは SSE で状態追跡する。

### 15.3 フォールバック設計

最新データ更新が失敗しても、直近成功データで予測を継続可能とする。
ただし、以下を必須とする。

1. `fallback_used` を API 返却に含める
2. UI 上でフォールバック実行を明示する
3. `data_version` と `snapshot_at` を保存し、監査可能にする

### 15.3.1 分前バケット・オッズ帯補正（UI 実行時）

UI 実行時の予測は、発走予定時刻と API サーバ時刻（JST）との差分から
`computed_minutes_before` を算出し、利用可能スナップショットから
`applied_minutes_before` を決定する。

補正係数は `VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE`（TOML 文字列）または
`VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH`（TOML ファイルパス）で制御する。
両方を指定した場合は `*_PATH` を優先する。
本仕様では `f(n, odds_band)` を以下で実装する。

1. 分前バケット判定:
   - `t30`: `applied_minutes_before <= t30_max_minutes`
   - `t60`: `t30_max_minutes < applied_minutes_before <= t60_max_minutes`
   - その他: `default`
2. 補正パラメータ:
   - `odds_factor`: オッズ倍率
   - `slippage_scale`: ベース `odds_slippage_rate` への倍率
3. オッズ帯（`odds_band`）:
   - `lt3_5`, `3_5_10`, `10_30`, `30_plus`
4. フォールバック規則:
   - 帯別キー未定義 -> バケット共通キー
   - バケット共通キー未定義 -> `default_*`

設定例（TOML 文字列）:

```toml
t30_max_minutes = 45
t60_max_minutes = 75

default_odds_factor = 1.0
default_slippage_scale = 1.0

t30_odds_factor = 1.0
t30_slippage_scale = 1.0
t60_odds_factor = 0.97
t60_slippage_scale = 1.10

# 帯別上書き（任意）
t60_odds_factor_band_10_30 = 0.92
t60_slippage_scale_band_10_30 = 1.20
```

監査上の必須項目:

1. API ログに `runtime_minute_bucket`, `runtime_odds_factor`, `runtime_slippage_rate` を残す
2. API 応答に `computed_minutes_before`, `applied_minutes_before` を含める
3. UI は `computed_minutes_before <= 0` を `発走超過` として明示する

運用初期値ポリシー（P2-8 Step6, 2026-03-31）:

1. runtime 補正 profile の初期値は `configs/runtime_correction/baseline.toml` とする
2. 推奨 profile は replay 指標（`mean_roi_runtime` 最大化）で選定する
3. ただし `mean_n_bets_ratio_vs_baseline >= 0.5` をガードレールとする
4. `t60/default` 帯のカバレッジ増加時に再評価する

運用チェック（最小セット）:

1. `VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH=configs/runtime_correction/baseline.toml` を標準値とする
2. 週次 JSON の `runtime_correction_monitoring.profile_name=baseline` を確認する
3. 週次 JSON の `runtime_correction_monitoring.runtime_data_available=true` を確認する
4. 週次 JSON の `operation_recommendation.action` が前週比で悪化しないことを確認する
5. `runtime_minute_bucket_ratios` の `t60/default` 比率が増えた場合は replay 評価を再実行する

### 15.4 非機能要件（UI 実運用）

Web UI 運用では最低限次を満たす。

1. 予測実行中の二重送信防止
2. タイムアウト時の再試行導線
3. 画面再訪時の直近予測復元
4. 主要メトリクス（成功率、遅延、フォールバック率）の週次監査
5. 券種プロファイル（`win/show/wide/quinella/exacta/trio/trifecta`）を UI と実行設定で一致させる
6. 見送り監査は券種別指標（`no_bet_rate_by_bet_type`）まで取得し、停止判断に使えること

### 15.5 計画同期ルール（再定義）

Web UI 実運用設計は、`docs/analysis/roadmap.md` の M0〜M5 に同期する。

1. M2: `win/show/wide` の UI 選択と結果表示
2. M3: `win/show/wide/quinella/exacta/trio/trifecta` の 7 券種 API 応答・見送り監査を統合運用する
3. M4: M3 に統合済み（高分散券種を研究トラック分離しない）
4. M5: UI 単独で運用導線が閉じる状態を完成条件とする

### 15.6 参照先

1. 画面導線・状態遷移: `docs/spec/webui-guide.md`
2. 実行系 API 契約: `docs/spec/api-and-data-contract.md` §10
3. 週次監査運用: `docs/analysis/operations-guide.md`
