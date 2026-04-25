# システム設計（統合版）

## 1. 文書の目的

本書は Vanguard のシステム全体設計、予測アルゴリズム、運用境界の正本である。運用導線は `docs/guide/*.md` を参照すること。

## 2. 対象範囲

- システム境界、責務分離、依存方向
- 第1段（Stage1）/第2段（メタ）の設計
- 推論、成果物契約、変更影響範囲
- Web UI 実運用におけるシステム境界

## 3. 全体アーキテクチャ

### 3.1 設計原則

1. 実行時点で利用可能な情報のみを使うこと
2. 予測責務と執行責務を分離すること
3. 監査可能な成果物を常に残すこと

### 3.2 システム境界

- 外部システム: データソース、外部連携基盤
- 内部コンテキスト: 予測、執行判定、監視、UI/API
- 依存方向: API 層はドメイン層へ依存し、逆依存を避ける

## 4. 予測パイプライン

### 4.1 第1段（勝率推定器）

- 入力データと特徴量層
- 学習方式とキャリブレーション層
- 第1段の出力契約（確率、監査値）

### 4.2 第2段（執行判定メタモデル）

- メタデータセット構築契約
- 目的変数、学習評価、執行判定層
- 特徴量採否ルールと監査出力

### 4.3 E2E 最適化

- 最適化目的と制約条件
- オッズガバナンスと補正係数運用
- フォールバック時の評価経路

### 4.4 Layer1 と Decision（オフライン・本番境界）

**Layer1**（Stage1 勝率・特徴契約・`layer1_pure`）を**能力の正本**とし、**Decision**（`predictions` 由来の列のみで学習する LightGBM 等の買い判断補助）は **研究・Shadow・バックテスト用の任意層**とする。責務分離・禁止列・タイムトラベル境界の正本は [`layer1-decision-layer-spec.md`](layer1-decision-layer-spec.md) **§1.1** および **§3** とする。

`portfolio_simulator` の `simulate_window` / `simulate_windows` は、オフライン検証用に **`decision_scores` と `decision_score_threshold`（閾値未満を除外）** をオプションで受け取れる。**本番で閾値を有効化するか**は walk-forward 等の証跡で固定する。現状の運用判断は [`decision_layer_shadow_evaluation_20260424.md`](../analysis/evidence/decision_layer_shadow_evaluation_20260424.md) **§8.6** に従い、**`decision_score_threshold > 0` は入れない**（引数・コードは将来用に温存）。資源配分の正本は [`execution-backlog.md`](../guide/execution-backlog.md) のメインエンジニアリング軸と [`future-work-track.md`](future-work-track.md) §1 とする。

## 5. 成果物とインターフェース契約

### 5.1 成果物契約

1. 設定: `configs/backtest/*.toml`
2. 実行成果物: `run_meta.json`, `predictions.csv`, `progress.json`
3. 監査成果物: `mvp_weekly/*.json`, 比較レポート
4. **（任意・研究 / Decision R&D）** `predictions.csv` へ Walk-Forward 直後の **export 専用列**（Layer1 学習用 `get_feature_columns` には**含めない**）を**同一ファイル**に同梱しうる。第 1 号の例: `race_entries.odds_anomaly` 由来の `db_pre_race_odds` / `db_minutes_before_snapshot` / `db_odds_snapshot_key`（TOML `bundle_db_pre_race_odds_in_predictions`）。**境界**・ラベル **(A)〜(F)**: [`docs/analysis/evidence/layer1_predictions_db_columns_bundle_outline_20260424.md`](../analysis/evidence/layer1_predictions_db_columns_bundle_outline_20260424.md)、メタ同梱は別ゲート（`meta_market_column_boundary_20260423.md`）。

### 5.2 推論契約

- `VANGUARD_MODELS_DIR` のモデル一式を参照すること
- `inference_engine` と `run_walk_forward` の整合を維持すること
- モデル更新時は API/UI の回帰確認を実施すること
- パイプライン経路は `predictions_meta.csv`（`VANGUARD_PIPELINE_PREDICTIONS_PATH` または `VANGUARD_PIPELINE_PREDICTIONS_META_RUN_NAME` 配下の最新 Run）を参照する。成果物定義・一体更新方針・現行 TOML の正本は `docs/guide/operations-guide.md` §5.4 とする

## 6. 監視設計

### 6.1 運用監視

- `recommended_action`、`rollback_reason`、`guardrail_reasons`
- `n_bets`、`no_bet_rate`、`max_drawdown`
- 予測モード別監査（`long_horizon` / `single_race_opt`）

### 6.2 障害・復旧監視

- 停止発火理由を構造化して保存すること
- 自動解除を禁止し、復旧判定を手動化すること
- 再実行後の比較結果を監査証跡として残すこと

## 7. Web UI 実運用境界

- UI は操作導線と状態可視化の責務を持つ
- ドメイン判定は API/サービス層で実施する
- 分前バケット・オッズ帯補正の適用結果を表示可能とする
- **M5 マイルストーン完了**（O5）の根拠と CLI/UI 境界は [`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) §6 と `webui-guide.md` §7.8 を正本とする

### 7.1 UI 予測フロー

ユーザーが Web UI 上でレースを選択し予測結果を得るまでの全体フローを以下に示す。

```mermaid
sequenceDiagram
    actor User
    participant UI as Frontend<br/>(Next.js)
    participant API as API Server<br/>(FastAPI)
    participant PS as PredictionService
    participant IE as InferenceEngine
    participant RF as RealtimeFeatures
    participant DB as Database

    User->>UI: 開催日を選択
    UI->>API: GET /api/races/dates
    API-->>UI: 開催日リスト
    UI->>API: GET /api/races?date=YYYY-MM-DD
    API-->>UI: レース一覧

    User->>UI: レースを選択
    UI->>API: GET /api/races/{race_id}
    API-->>UI: 出馬表・オッズ

    User->>UI: 予測を実行
    UI->>API: POST /api/races/{race_id}/predict
    API->>PS: predict(race_id, mode)

    alt リアルタイム ML (モデル配置済み)
        PS->>RF: build_single_race_features(race_id)
        RF->>DB: 特徴量 SQL
        DB-->>RF: race_entries + stats
        RF-->>PS: features DataFrame
        PS->>IE: predict_race(race_id)
        IE-->>PS: pred_proba (校正済み)
    else パイプライン経路 (predictions_meta.csv)
        PS->>PS: _build_pipeline_candidates()
        Note over PS: predictions_meta から<br/>該当レースの pred_proba を取得
    end

    PS->>PS: 券種別候補を組み立て
    Note over PS: _build_ticket_candidates()<br/>- 単勝/複勝/ワイド/馬連<br/>- 馬単/三連複/三連単/枠連<br/>- 券種校正バンドル適用

    PS->>PS: ポートフォリオ最適化
    Note over PS: EV ゲート → 予算配分<br/>→ BET / NO_BET 判定

    PS-->>API: PredictionResponse
    API-->>UI: チケット + 戦略サマリ + 監査値

    User->>UI: 結果を確認
    Note over UI: BET: 券種・金額・期待値<br/>NO_BET: 見送り理由<br/>監査: diagnostics
```

### 7.2 予測モード別の経路選択

```mermaid
flowchart TD
    Start["POST /predict(mode)"] --> ModeCheck{予測モード?}

    ModeCheck -->|long_horizon| LH["パイプライン経路"]
    ModeCheck -->|single_race_opt| SRO["単レース最適化"]

    LH --> Pipeline["predictions_meta.csv から取得"]
    Pipeline --> TicketBuild

    SRO --> ModelCheck{stage1_model.joblib<br/>存在する?}
    ModelCheck -->|Yes| RT["リアルタイム ML"]
    ModelCheck -->|No| Fallback["パイプライン経路へ<br/>フォールバック"]

    RT --> Features["DB → 特徴量構築<br/>(realtime_features)"]
    Features --> Predict["Stage1 推論<br/>(inference_engine)"]
    Predict --> Calibrate["校正 + TE 適用"]
    Calibrate --> TicketBuild

    Fallback --> Pipeline

    TicketBuild["券種別候補生成<br/>(_build_ticket_candidates)"]
    TicketBuild --> CalibBundle{券種校正バンドル<br/>存在する?}
    CalibBundle -->|Yes| Calibrated["学習済み校正器で<br/>確率・オッズ推定"]
    CalibBundle -->|No| Linear["線形フォールバック"]

    Calibrated --> Portfolio
    Linear --> Portfolio

    Portfolio["ポートフォリオ最適化<br/>(EV ゲート → 予算配分)"]
    Portfolio --> Decision{EV ゲート通過?}
    Decision -->|Yes| BET["BET: チケット発行"]
    Decision -->|No| NOBET["NO_BET: 見送り理由を記録"]

    BET --> Response["PredictionResponse"]
    NOBET --> Response
```

## 8. 変更管理

以下を変更した場合は同時更新を必須とする。

1. 予測アルゴリズム仕様
2. 成果物契約
3. 監視指標・停止条件
4. UI/API 境界仕様

同時更新先:

- `docs/spec/api-and-data-contract.md`
- `docs/spec/layer1-decision-layer-spec.md`（Layer1 / Decision 境界・`portfolio_simulator` の Decision 引数を変えるとき）
- `docs/spec/optimization-design.md`
- `docs/guide/operations-guide.md`
- `docs/guide/strategy-and-roadmap.md`
- `docs/README.md`

## 9. 実装対応・履歴・シーケンス（転記統合）

### 9.1 実装モジュール対応表（要約）

| 領域           | 実装                                               | 主要責務                         | 入出力                                  |
| -------------- | -------------------------------------------------- | -------------------------------- | --------------------------------------- |
| 第1段学習/推論 | `profitability_runner.py` / `inference_engine.py`  | 馬単位確率推定、推論バンドル整合 | race特徴 -> `pred_proba`                |
| メタデータ構築 | `build_meta_dataset.py`                            | OOF + オッズ/文脈特徴を結合      | predictions + odds -> meta dataset      |
| 第2段評価      | `meta_model_runner.py`                             | Huber 回帰メタモデル評価         | meta dataset -> `pred_return`           |
| 第2段最適化    | `meta_model_optimizer.py`                          | モデル+執行トリガー同時探索      | config -> best params / `run_meta.json` |
| 週次運用       | `run_weekly_pipeline.py`                           | 週次判定・監査・推奨更新         | run artifacts -> `mvp_weekly/*.json`    |
| 券種配分       | `portfolio_optimizer.py` / `prediction_service.py` | 配分最適化、API執行連携          | params -> tickets / strategy summary    |

### 9.2 現行稼働モデル構成（固定）

- 第1段: `LightGBMClassifier`（必要時 `LGBMRanker` 補助）
- 第2段: `LightGBMRegressor(objective="huber")`
- 主系設定: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`
- 監査旧主系: `meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`

### 9.3 推論バンドル契約（`artifacts/models`）

配置先は環境変数 `VANGUARD_MODELS_DIR`（既定: `artifacts/models`）とする。

#### 第1段ファイル（`inference_engine`）

本番運用で **学習時と推論時の整合を取るため**、次の 4 点を揃えることを契約とする。

- `stage1_model.joblib`
- `stage1_calibrator.joblib`
- `stage1_te_maps.joblib`
- `stage1_feature_columns.json`

任意（ranking 補助有効時、**2 ファイルはセット**）:

- `stage1_ranker.joblib`
- `stage1_ranking_aux.json`

任意（**`ranking_aux` オフ**かつ Walk-Forward がツリー **blend** で `ModelArtifacts` に副系を載せたとき、`save_model_artifacts` が出力。`schema_version` は 1）:

- `stage1_tree_ensemble.json`（`ensemble_mode=blend`・`w_lgb` / `w_cat` / `w_xgb`）
- `stage1_catboost_model.joblib`（`w_cat>0` のとき学習側で必須）
- `stage1_xgboost_model.joblib`（`w_xgb>0` のとき同様）

実装挙動の補足（`src/vanguard/services/inference_engine.py`）:

- `stage1_model.joblib` が無い場合、リアルタイム ML は実行されない
- `stage1_feature_columns.json` が無い、または特徴量名列が空の場合、推論入力が成立しにくく失敗しやすい。本番では学習時と同一の列リストを必ず保存すること
- `stage1_calibrator.joblib` が無い、または校正手法が `none` の場合、生の `pred_proba` を用いる
- `stage1_te_maps.joblib` が無い場合、Target Encoding 系は保存済み全体平均で埋める
- `stage1_ranking_aux.json` と `stage1_ranker.joblib` の片方のみ存在する場合、警告のうえ補助ブレンドは無効化する
- `stage1_tree_ensemble.json` があるが、正の重みに対応する副系 `joblib` が無い場合、警告のうえ**ツリー加重を無効化**し `stage1_model`（主に LGBM）のみで続行する

#### リアルタイム推論の処理フロー（要約）

1. `realtime_features.build_single_race_features` が DB から当該レースの特徴量を構築する
2. `inference_engine.predict_race` が第1段成果物を適用し、馬番と校正後確率のリストを返す
3. `prediction_service._build_realtime_candidates` が券種別の確率・オッズ推定に **券種校正バンドル**（次項）を用い（無い場合は `PortfolioParams` 由来のフォールバック式）、チケット候補を組み立てる

#### 券種校正バンドル（同一ディレクトリ）

`prediction_service` は `load_calibrators(models_dir)` で読み込む（実装: `src/vanguard/analysis/bet_type_calibrator.py`）。

- `show_prob_calibrator.joblib` が無い場合、**券種校正オブジェクト全体がロードされない**。各券種の推定は線形フォールバックへ落ちる
- 上記が存在する場合、以下はファイルがあれば読み込み、無ければ該当箇所のみフォールバックする
  - 確率系: `quinella_prob_calibrator.joblib`, `exacta_prob_calibrator.joblib`, `trio_prob_calibrator.joblib`, `trifecta_prob_calibrator.joblib`
  - オッズ系: `show_odds_calibrator.joblib`, `quinella_odds_calibrator.joblib`, `exacta_odds_calibrator.joblib`, `trio_odds_calibrator.joblib`, `trifecta_odds_calibrator.joblib`
- `wide_cooccurrence.json` は校正オブジェクトが構築されたあとで参照する。無い場合はコード既定の共起係数を用いる

モデルファイルを差し替えたあと、プロセス内キャッシュを破棄する必要がある（`inference_engine.invalidate_cache()`）。手続きの正本は `docs/guide/operations-guide.md` §5 とする。

#### パイプライン経路の成果物（API）

第2ソースとして `prediction_service` が `predictions_meta.csv` を読み込む（パスは `docs/spec/api-and-data-contract.md` §6.2）。**再生成・第1段変更時の連鎖手順・現行採用 TOML**は `docs/guide/operations-guide.md` §5.4 を正本とする。

### 9.4 標準シーケンス（実行順）

#### 学習/検証系

1. `build_meta_dataset`
2. `meta_model_runner` または `meta_model_optimizer`
3. `portfolio_simulator` で ROI/DD/bets 算出
4. `run_meta.json` と証跡を保存

#### 週次運用系

1. 入力週の整合確認（`period.test_end` と `week_label`）
2. `run_weekly_pipeline.py` 実行
3. `mvp_weekly/<week>.json` を更新
4. `operation_recommendation` / `rollback_status` / `no_bet_rate` を監査

### 9.5 運用監視 JSON の必須確認項目

- `operation_recommendation.action`
- `rollback_status`
- `rollback_reason`
- `recommended_action`
- `n_bets`
- `no_bet_rate`
- `guardrail_reasons`

### 9.6 履歴経緯（要点）

- 2026-03-24 合議で第2段正本を T67 主系へ更新した
- Phase D 狭オッズ帯レーンは研究履歴として維持し、本番主判定は主系レーンで行う
- fail-fast と週次監査連携を強化し、`recommended_action` 連鎖監視を運用基準に固定した

### 9.7 主要ユースケース（転記）

1. 分析実験実行: OOF 生成、最適化、評価、証跡化を実施する
2. 予測提供: レース単位の予測結果を API 経由で UI へ提供する
3. 戦略判定: 執行判定ロジックで `BET/NO_BET` を決定する
4. 運用監査: 再現性、時点整合、採用判定を成果物と文書で監査する

### 9.8 採用判定ゲート（固定）

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`（週次・**複合ポートフォリオ（8 `BetType`）**では `-0.30` 許容を別途適用）
- `n_bets >= 150`
- `p20_weekly_bets >= 2.0`（週次運用時）
- seed 差分・期間差分で同条件を維持すること

### 9.9 実行・運用方針（転記）

1. 開発環境は WSL2 + Docker Compose を前提とする
2. ログは `structlog` に統一し、`print()` を禁止する
3. 編集後は `lint/format/typecheck/test` を通過させる
4. リリース前に ROI/DD/bets、seed差分、期間差分を再検証する
5. 監視最小集合は「連敗期間、DD急拡大、件数急減、補正係数急変」とする

### 9.10 週次標準シーケンスと監査 JSON（転記）

標準シーケンス:

1. Stage1 OOF 生成
2. Stage2 メタデータセット構築
3. `meta_model_runner` 実行
4. `run_weekly_pipeline.py` 実行
5. `weekly_comparison` 更新

標準コマンド:

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<YYYYwWW>" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml" \
  --confirmed-odds-source "<CONFIRMED_ODDS_SOURCE_PATH>" \
  --count-for-cg1
```

モジュール直実行（検証時）:

```bash
uv run python -m vanguard.analysis.meta_model_runner --config <meta_model_runner.toml>
uv run python scripts/run_weekly_pipeline.py --week-label <YYYYwWW> --run-config-path <primary.toml>
```

監査 JSON 必須確認:

1. `single_race_opt_monitoring.selector_mode`
2. `operation_recommendation`
3. `rollback_status`
4. `no_bet_rate`

#### 9.10.1 Step5 shadow guardrail（`validate-single-race-shadow-guardrails`）

`analysis:validate-single-race-shadow-guardrails` は、2 つの `progress.json`（`entries`）を週ラベルで突合し、`n_bets` 比率・`stop` 週の増分・`no_bet_rate` 差分などを集計する。**採用ライン**（同一パイプライン primary/shadow、既定 `--min-n-bets-ratio 0.5`、複数週の週次キャップ、導入週の dynamic 監査）は `docs/guide/execution-backlog.md` **P2-7.1** を正本とする。

### 9.11 代表運用指標（転記）

監査時点の代表値として以下を保持する。

1. `n_bets = 152`
2. `roi_proxy_corrected = 1.2543531886269905`
3. `max_drawdown = -0.010743415019098862`
