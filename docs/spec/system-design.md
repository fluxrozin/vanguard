# システム設計（統合版）

## 1. 文書の目的

本書は Vanguard のシステム全体設計、予測アルゴリズム、運用境界の正本である。運用導線は `docs/guide/*.md` を参照すること。

**開発姿勢（2026-06-08）**: **本番運用なし**。週次 P0-A · 層 A · Gate による本番昇格は **現時点では不要**（[`development-posture.md`](../guide/development-posture.md)）。本書の週次運用契約は **本番再開時**に有効化する。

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

#### 3.1.1 Doctrine 統合の不変条件（8 原則）

[`docs/history/plans/doctrine-integration/doctrine-integration-plan.md`](../history/plans/doctrine-integration/doctrine-integration-plan.md) §0.3 を正本とする。合議でも緩めない。

| 原則                | 内容                                                                                                                                          |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 全体最適 ⊳ 単体最適 | North Star・採用ゲート・停止条件が `single_race_opt` 内の最適化を支配する。2 経路は同一 EV ゲート・¼ Kelly・MILP 上限・ガードレールを参照する |
| Layer1 純粋契約     | 禁止列は増やすのみ。市場由来列を Layer1 学習行列に混ぜない                                                                                    |
| Decision 段階主義   | 本番 `decision_score_threshold > 0` は Shadow＋採用ゲート＋合議でのみ                                                                         |
| Optuna 和解         | 思想制約は探索禁止ではなく `doctrine_penalty` 注入（α 段階 0→0.20）                                                                           |
| 後方互換フラグ      | 新機能は `*_enabled=False` 既定。リグレッション確認後に既定変更                                                                               |
| 採用ゲート          | `roi_proxy_corrected ≥ 1.00`・`max_drawdown ≥ -0.20`（複合 -0.30）・`n_bets ≥ 150` を緩めない                                                 |
| 比喩定数化禁止      | 説話的数値をコード定数にしない                                                                                                                |
| ガードレールは乗数  | ②③賭け金・券種配分の結果に乗数のみ。回復時 1.0 に戻る（P7 auto-halt / P13 監視）                                                              |

**横断フレーム**: DD 4 視点（深さ・長さ・回復速度・閾値）・3 制約（質・量・時間）・資金統治階層（§3.4）は [`methodology-and-metrics.md`](methodology-and-metrics.md) §3.4 および本書 §3.4 を参照する。

#### 3.1.2 不変条件と可変条件の境界（Plan §8）

**不変（撤回不可）**: Tenet ii 連続性・Tenet iii σ>α 方針・Layer1 純粋・四段論法順序（Stage1→Meta→Portfolio→Decision）・2 経路統合・DD 4 視点評価。

**可変（四半期合議）**: Zone 境界 0.25/0.60・`theta_high`/`gamma`・`DOCTRINE_BOUNDS` 各券種上下限・Optuna α（上限 0.20 内）・暗黙知集合・追加採用ゲート（brier_per_zone 等）。

### 3.2 システム境界

- 外部システム: データソース、外部連携基盤
- 内部コンテキスト: 予測、執行判定、監視、UI/API
- 依存方向: API 層はドメイン層へ依存し、逆依存を避ける

### 3.3 四基底原理採点（Doctrine Plan §2）

| Tenet        | 判定                 | 主処方                                                                                                    |
| ------------ | -------------------- | --------------------------------------------------------------------------------------------------------- |
| i 階層化     | 部分達成             | P2 Zone Doctrine — **`rank_ratio` 観測列実装済**（2026-06-09）· 本番 `zone_filter` 未 ON                  |
| ii 連続性    | 達成                 | 単一 Layer1・Track D 不採用を不変条件で保護                                                               |
| iii σ>α      | 設計達成・運用進行中 | P1 ¼ Kelly（現本番 ⅛）· P7 auto-halt · **shrink 乗数実装済**（guardrail_multiplier）                      |
| iv 思想⇔数値 | 部分達成             | P4 `doctrine_penalty` — `portfolio_optimizer._doctrine_penalty` **実装済**（Optuna α 段階注入は運用継続） |

### 3.4 資金統治の階層フレーム（Vol.VI §01–§02）

**3 層予算階層**（時間軸配分ではなくレース単位比率＋状態管理）:

| 層              | 役割                             | Vanguard 参照                                                          |
| --------------- | -------------------------------- | ---------------------------------------------------------------------- |
| I 年間          | 長期生存・bankroll 正本          | `kelly_bankroll`・`bankroll_log.jsonl`（`operations-guide.md` §4.3.1） |
| II 1 レース上限 | **主軸**・感情的歪み排除         | `kelly_fraction`・`kelly_max_bet_per_ticket`                           |
| III 日次・週次  | **精神状態管理**（予算ではない） | P7 auto-halt・`doctrine_alignment` 週次                                |

**4 層スタック**（コード参照は [`optimization-design.md`](optimization-design.md) §10.1）:

| 層             | 役割                                                                                       | 実装                                                                            |
| -------------- | ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------- |
| ① パラメータ   | 探索・TOML 正本                                                                            | `best_portfolio_config.toml`・Optuna                                            |
| ② 賭け金計算   | σ 抑制中核                                                                                 | `_compute_kelly_bet_amount` / P1                                                |
| ③ 券種配分     | MILP・EV ゲート                                                                            | `portfolio_optimizer`・`milp_selector`                                          |
| ④ ガードレール | 週次 rollback・`operation_recommendation` 正本；auto_halt は **監視のみ**；**shrink 乗数** | `mvp_weekly_summary` · `auto_halt.py` · `guardrail_multiplier.py`（2026-06-09） |

### 3.5 和解の 4 パターン（Doctrine Plan §4）

| パターン                | 構造                         | 典型 Phase       |
| ----------------------- | ---------------------------- | ---------------- |
| 01 Optuna penalty       | `score - α·doctrine_penalty` | P2/P3/P4         |
| 02 Decision hard filter | veto / NO_BET                | P5/P6/P7/P12     |
| 03 層別特徴配置         | L1 pure ⊕ Decision-only      | P2/P3/P8/P11     |
| 04 採用ゲート＋検証鎖   | WF→Shadow→Gate→合議→本番     | P1/P5/P8/P14/P17 |

全 Phase 着手前に **3 制約 PASS**（質・量・時間）を確認する（Plan §4.6・checklist §2.1）。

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

#### 4.4.1 Decision 段階配線（P5・Plan §5.5）

| Stage     | 本番状態                                   | 移行条件                                             |
| --------- | ------------------------------------------ | ---------------------------------------------------- |
| 1（現在） | `decision_score_threshold = 0`（バイパス） | —                                                    |
| 2 Shadow  | 閾値 0.5 を Shadow 4 週                    | Brier/ECE 劣化なし・採用ゲート                       |
| 3 本番    | TOML へ閾値反映                            | false_negative_rate < 5%・合議 4 条件（Plan §5.5.4） |

v0.2 列（`rank_ratio`・`zone_label`・`signed_kl`・`kl_zone_multiplier`・Pre-Off 列）は [`layer1-decision-layer-spec.md`](layer1-decision-layer-spec.md) §2.2 を正本とする。

### 4.5 race-meta 層（P9・Plan §5.9）

per-horse Layer1 とは独立した **レース単位**予測層である。`pace_scenario_prob`（5 値）・`track_bias_pred` 等を出力し、**Layer1 入力には混ぜない**（因果方向保護）。Decision 層が per-horse `calibrated_p` と race-meta を独立に読む。実装正本: `src/vanguard/analysis/race_meta.py` · `race_meta_inference.py`。**Phase 2 推論**（モデル未配置時はスタブ）。本番 predict への配線は research 境界（Decision 連動は Shadow 側）。

## 5. 成果物とインターフェース契約

### 5.1 成果物契約

1. 設定: `configs/backtest/*.toml`
2. 実行成果物: `run_meta.json`, `predictions.csv`, `progress.json`
3. 監査成果物: `mvp_weekly/*.json`, 比較レポート
4. **PRO 単一 vessel（P17 → 2026-06-04 一本化）**: 採用ゲート・forward 正本は PRO のみ（`mvp_weekly/`・`bankroll_log.jsonl`・`var/predictions/`）。PLAY モードは 2026-06-04 に廃止（[`play_mode_removal_20260604.md`](../analysis/evidence/play_mode_removal_20260604.md)）。歴史 PLAY 行の混入防御は `pro_mode_stats_filter.py` で維持。詳細は §7.3・[`webui-guide.md`](webui-guide.md) §1.1.6。
5. **（任意・研究 / Decision R&D）** `predictions.csv` へ Walk-Forward 直後の **export 専用列**（Layer1 学習用 `get_feature_columns` には**含めない**）を**同一ファイル**に同梱しうる。第 1 号の例: `race_entries.odds_anomaly` 由来の `db_pre_race_odds` / `db_minutes_before_snapshot` / `db_odds_snapshot_key`（TOML `bundle_db_pre_race_odds_in_predictions`）。**境界**・ラベル **(A)〜(F)**: [`docs/analysis/evidence/layer1_predictions_db_columns_bundle_outline_20260424.md`](../analysis/evidence/layer1_predictions_db_columns_bundle_outline_20260424.md)、メタ同梱は別ゲート（`meta_market_column_boundary_20260423.md`）。

### 5.2 推論契約

- `VANGUARD_MODELS_DIR` のモデル一式を参照すること
- `inference_engine` と `run_walk_forward` の整合を維持すること
- モデル更新時は API/UI の回帰確認を実施すること
- パイプライン経路は `predictions_meta.csv`（`VANGUARD_PIPELINE_PREDICTIONS_PATH` または `VANGUARD_PIPELINE_PREDICTIONS_META_RUN_NAME` 配下の最新 Run）を参照する。成果物定義・一体更新方針・現行 TOML の正本は `docs/guide/operations-guide.md` §5.4 とする

### 5.3 JRA 8 券種正本（Doctrine v2.7 同期・Vol.III §01 / 付録 III-A）

Vanguard の執行・最適化・API は **JRA 発売 8 券種**を中心とする。Doctrine Vol.III §01（2026-05-28 v2.7 同期）と実装の `BetType` 8 値は、以下の **正本順序** で記述する。

**正本順序**: 単勝 → 複勝 → 枠連 → 馬連 → **ワイド** → 馬単 → 三連複 → 三連単

| 順  | JRA（日本語） | API `bet_type`   | 備考                                                              |
| --- | ------------- | ---------------- | ----------------------------------------------------------------- |
| 1   | 単勝          | `win`            | —                                                                 |
| 2   | 複勝          | `show`           | DB 払戻 `place`                                                   |
| 3   | 枠連          | `frame_quinella` | 枠番ペア。DB `quinella_bracket`                                   |
| 4   | 馬連          | `quinella`       | —                                                                 |
| 5   | ワイド        | `wide`           | v2.7 で doctrine 正本に組み込み。`w_wide_min ≥ 0.10`（Plan §5.4） |
| 6   | 馬単          | `exacta`         | —                                                                 |
| 7   | 三連複        | `trio`           | —                                                                 |
| 8   | 三連単        | `trifecta`       | —                                                                 |

**WIN5（補遺・特別運用券種）**: 通常 8 券種に **含めない**。Doctrine Vol.III §01 末尾「補遺：特別運用券種」として位置づけ、現行実装も **WIN5 非対応**である。Vol.II §02 / Vol.V §03 の歴史的言及は維持する（Plan v2.7 合議方針）。

**戦術プリセットとの関係**: v3 PRO **U4 採用ラインアップ**（標準 · 利益最大 `focus` · 別券種 `defensive`）の券種扱いは [`glossary.md`](glossary.md) §3.1 · [`tactic_profile.py`](../../src/vanguard/services/tactic_profile.py) · [`webui-guide.md`](webui-guide.md) §9.4.5.1 を参照する。

**BetTypeSpec（C#25 · 2026-06-02 Prod GO）**: 券種別 **1 点あたり相対掛け金比**の正本は [`bet_type_spec.py`](../../src/vanguard/analysis/bet_type_spec.py)（**実装済** · env `VANGUARD_BET_TYPE_SPEC=1` + `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1` で本番 ON · 案 C）。Kelly / `fixed_bet_amount` が絶対額の正本であり、multiplier は形状のみ付与する。TOML / Kelly / MILP は C#25 合議どおり変更しない。詳細: [`optimization-design.md`](optimization-design.md) §10.8.2 · [prod GO](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) · [P0 合議 2026-06-12](../analysis/evidence/p0_b2_b3_council_decisions_20260612.md) · [`results-history.md`](../history/results-history.md) §6.28。

DB キー・表示契約の詳細は [`api-and-data-contract.md`](api-and-data-contract.md) §5.3.1。用語翻訳は [`glossary.md`](glossary.md) §3–§5。

## 6. 監視設計

### 6.1 運用監視

- `recommended_action`、`rollback_reason`、`guardrail_reasons`
- `n_bets`、`no_bet_rate`、`max_drawdown`
- 予測モード別監査（`long_horizon` / `single_race_opt`）

### 6.2 障害・復旧監視

- 停止発火理由を構造化して保存すること
- 自動解除を禁止し、復旧判定を手動化すること
- 再実行後の比較結果を監査証跡として残すこと

### 6.3 doctrine_alignment 週次監視（P13・Plan §5.13）

週次 JSON（`artifacts/monitoring/mvp_weekly/<week>.json`）の `doctrine_alignment` ブロックを正本とする。

| フィールド                                | 用途                                                       |
| ----------------------------------------- | ---------------------------------------------------------- |
| `zone_share` / `zone_share_within_anchor` | Zone 配分・anchor 警報（Gate 不通過理由にしない観測期）    |
| `signed_kl_distribution`                  | 6 マス件数（Cell A±/B±/C±）                                |
| `school_classification`                   | 本命党/中穴党/穴党（**監視のみ**・自動配分変更しない）     |
| `auto_halt_status`                        | active / warn / halt                                       |
| `doctrine_penalty_alpha`                  | 現行 α 段階                                                |
| `hit_rate_context`                        | 的中率 verdict（正常 / やや高い / 想定外）・心理的下限監視 |
| `tactic_switch_count`                     | 週内 pro_race_tactic 切替回数（§10 #21-C 監視）            |

週次損失は `SYSTEM_LOSS` / `OVERRIDE_LOSS` / `DISCIPLINE_LOSS` / `EXTERNAL_LOSS` に分類して記録する（Plan §5.13.3）。NO_BET 内訳は P12 `no_bet_breakdown` を併読する。

## 7. Web UI 実運用境界

- UI は操作導線と状態可視化の責務を持つ
- ドメイン判定は API/サービス層で実施する
- 分前バケット・オッズ帯補正の適用結果を表示可能とする
- **M5 マイルストーン完了**（O5）の根拠と CLI/UI 境界は [`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) §6 と `webui-guide.md` §7.8 を正本とする

**2026-05-29 追記**: 本番 API は **Google OAuth（Auth.js）+ HMAC `X-Vanguard-Auth`** で保護する。Cloudflare Access は廃止済（Tunnel のみ）。`secret` 未設定かつ bypass 無効時は **503 `AUTH_NOT_CONFIGURED`**（fail-closed）。詳細は [`webui-guide.md`](webui-guide.md) §7.9・[`operations-guide.md`](../guide/operations-guide.md) §5.9。

### 7.3 PRO 単一 vessel（P17 · PLAY 廃止 2026-06-04）

**現行（2026-06-04 以降）**: 本番 UI・API は **PRO（本格運用）のみ**。`/play/*` は `/` へ 301。PLAY API・`var/play_mode/` 永続化は削除済。勝負相当は **`pro_race_tactic=focus`**（利益最大）に集約。

| 観点          | PRO（本格運用）                                                                                                        |
| ------------- | ---------------------------------------------------------------------------------------------------------------------- |
| ストレージ    | `mvp_weekly`・`bankroll_log.jsonl`・予測 JSON `var/predictions/{user_id}/`・PRO 予算 override `var/portfolio_runtime/` |
| 統計          | 採用ゲート・forward 正本                                                                                               |
| 予測履歴 API  | §4.7–§4.9（race スコープ）                                                                                             |
| 予測履歴 UI   | `PredictionTimelinePanel`（§9.10）                                                                                     |
| ガードレール  | auto-halt・¼ Kelly・MILP 上限                                                                                          |
| UX 起動モデル | **`/` のみ**（モード切替 UI なし）                                                                                     |
| MILP          | 週次 `long_horizon` + 戦術経由 `single_race_opt` 相当                                                                  |

**歴史（P17 Stage 0b–4 · obsolete）**: Vol.VI §06 の PRO/PLAY 2 vessel 設計は Stage 4 まで実装されたが、運用複雑性のため 2026-06-04 に PLAY を製品から除去した。設計史・証跡: [`play_mode_removal_20260604.md`](../analysis/evidence/play_mode_removal_20260604.md) · [`webui-guide.md`](webui-guide.md) §8.5（歴史資料）。

過渡期 `single_race_opt_monitoring` は `operations-guide.md` §5.2.0・Stage 4 で legacy スナップショット化済。UI/API 正本: [`webui-guide.md`](webui-guide.md) §9 **Frozen**（PLAY 条項は §1.1.6 で obsolete 化）。

### 7.4 認証・マルチユーザー・自動予測（2026-05-29 本番）

| 領域           | 実装                                                                                          | 正本参照                               |
| -------------- | --------------------------------------------------------------------------------------------- | -------------------------------------- |
| アプリ DB      | `vanguard_app`（Alembic）— ユーザー台帳・日次支出・推論キャッシュ・自動予測・手動ロック       | `multi-user-auto-predict-design.md` §3 |
| 認証フロー     | Auth.js（Google OAuth）→ `POST /api/internal/auth/upsert-on-login` → FastAPI `AuthMiddleware` | `webui-guide.md` §7.9                  |
| ユーザー状態   | `pending` / `active` / `disabled` — admin 承認 UI（`/admin/users`）                           | `operations-guide.md` §5.9             |
| per-user 予算  | `apply_execution_for_user` + `user_daily_spend` + 設定 UI mutation preview/commit             | `api-and-data-contract.md` §6.3        |
| 自動予測       | `scheduler/auto_predict.py` — 発走 30 分前〜5 分前リトライ・**標準戦術固定**・手動ロック尊重  | `operations-guide.md` §5.10            |
| ユーザーロール | **`admin` / `member` の 2 種類のみ**（運用者・開発者は別ロールにしない）                      | 本書 §7.4.1 · `webui-guide.md` §7.9.1  |

#### 7.4.1 ユーザーロール（2 ロール固定）

Vanguard の **ログイン権限** は次の 2 種類のみとする。週次 CLI やコード変更は **別アカウント種別にせず**、管理者ロールの作業範囲として扱う。

| 日本語       | DB / API `role` | 主な権限・作業                                                                |
| ------------ | --------------- | ----------------------------------------------------------------------------- |
| 一般ユーザー | `member`        | 自分の予算・予測・`/settings`（`active` のみ）                                |
| 管理者       | `admin`         | ユーザー承認、`/dev`、実験機能、週次パイプライン（CLI）、`src/vanguard/` 開発 |

**設計判断（2026-06-08 確定）**: ドキュメント上の「運用者」「開発者」は **管理者が担う作業の呼び方** であり、`operator` / `developer` という追加ロールは設けない。フロントの `(operator)/` は **一般向け Web UI の配置名** であり、運用者ロールとは無関係である。

**ユーザー状態**（`status`）はロールと独立: `pending`（未承認）/ `active` / `disabled`。新規 Google ログインは `pending` で作成され、管理者が `/admin/users` で `active` にする。

権限マトリックス（ルート・API ゲート）の正本: [`webui-guide.md`](webui-guide.md) §7.9.1。

**LLM 補助予測**: ランタイム未実装。DB コメント等に言及があるのみ（将来 R&D）。

### 7.5 オッズ観測契約（OTP Phase C / D · 2026-06-01）

本番予測 run では **単一 `OddsObservation`**（値・τ・出所）を Meta live・ポートフォリオ・表示が共有する。週次 P0 / メタ学習は当面 **t6（T-30）** を維持し、本番は **実行 τ** でロジカル一貫性を優先する（二系統並走）。

| 段階 | 状態（2026-06-01） | 備考                                                                  |
| ---- | ------------------ | --------------------------------------------------------------------- |
| C    | **本番配線済**     | `OddsObservation` · `prediction_service` → Meta live / ポートフォリオ |
| D2   | **本番配線済**     | `minutes_before` 特徴 · Meta live · replay ストラット                 |
| D3   | **開発ホスト完了** | τ 入り Meta 再学習 · Run `20260601-015515` · 別ホスト同期は運用側     |
| E    | **研究 No-Go**     | 軌道特徴 Sprint 3 完了 · 本番 Stage1/Meta 配線見送り                  |

正本: [`odds-time-pipeline-design.md`](odds-time-pipeline-design.md) · [`api-and-data-contract.md`](api-and-data-contract.md) §4.7.2 · 証跡: [`otp_d3_tau_phase_d_20260601.md`](../analysis/evidence/otp_d3_tau_phase_d_20260601.md)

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

**v3 Web UI（2026-05-27 以降）**: PRO 1 レース画面は **標準 = `long_horizon`（週次 MILP）** がデフォルト。戦術（利益最大 / 別券種）は `pro_race_tactic` 経由で内部 `single_race_opt` + `TacticProfile` に写像する。legacy UI の同列モード切替および `single-race-options` REST は **廃止**（ルート未登録 · 404）。詳細: [`webui-guide.md`](webui-guide.md) §9.4.5。

```mermaid
flowchart TD
    Start["POST /predict(pro_race_tactic?)"] --> TacticCheck{pro_race_tactic 指定?}

    TacticCheck -->|未指定| LH["long_horizon / 週次 MILP"]
    TacticCheck -->|指定| Tactic["pro_race_tactic → TacticProfile + single_race_opt 相当"]

    LH --> SourceCheck{realtime_first?}
    Tactic --> SourceCheck

    SourceCheck -->|モデル配置済| RT["リアルタイム ML + Meta live（OddsObservation 共有）"]
    SourceCheck -->|フォールバック| Pipeline["predictions_meta.csv"]

    RT --> TicketBuild
    Pipeline --> TicketBuild

    TicketBuild["券種別候補 + ポートフォリオ + live_portfolio_gates"]
    TicketBuild --> Decision{EV ゲート通過?}
    Decision -->|Yes| BET["BET"]
    Decision -->|No| NOBET["NO_BET"]

    BET --> Response["PredictionResponse"]
    NOBET --> Response
```

**legacy 参考（`/legacy/race/*` · API 廃止前）**: 下記は過渡期の模式図として残す。`single-race-options` REST は **未登録（404）**。

```mermaid
flowchart TD
    LegacyStart["POST /predict(mode)"] --> ModeCheck{予測モード?}

    ModeCheck -->|long_horizon| LH2["パイプライン経路"]
    ModeCheck -->|single_race_opt| SRO["単レース最適化"]

    LH2 --> Pipeline2["predictions_meta.csv から取得"]
    Pipeline2 --> TicketBuild2

    SRO --> ModelCheck{stage1_model.joblib<br/>存在する?}
    ModelCheck -->|Yes| RT2["リアルタイム ML"]
    ModelCheck -->|No| Fallback2["パイプライン経路へ<br/>フォールバック"]

    RT2 --> Features2["DB → 特徴量構築"]
    Features2 --> Predict2["Stage1 推論"]
    Predict2 --> Calibrate2["校正 + TE 適用"]
    Calibrate2 --> TicketBuild2

    Fallback2 --> Pipeline2

    TicketBuild2["券種別候補生成"]
    TicketBuild2 --> Portfolio2["ポートフォリオ最適化"]
    Portfolio2 --> Decision2{EV ゲート通過?}
    Decision2 -->|Yes| BET2["BET"]
    Decision2 -->|No| NOBET2["NO_BET"]

    BET2 --> Response2["PredictionResponse"]
    NOBET2 --> Response2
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

| 領域           | 実装                                                    | 主要責務                          | 入出力                                  |
| -------------- | ------------------------------------------------------- | --------------------------------- | --------------------------------------- |
| 認証・ユーザー | `auth/` · `middleware/auth.py` · `app_db/`              | OAuth identity・per-user スコープ | session → user_id                       |
| 自動予測       | `scheduler/auto_predict.py` · `auto_predict_service.py` | 発走前ポーリング・manual lock     | race_id → predict run                   |
| 戦術 v2        | `tactic_profile.py` · `tactic_race_selector.py`         | PRO 戦術写像・選抜・賭け金        | pro_race_tactic → PortfolioParams       |
| オッズ観測     | `odds_observation.py` · `services/odds_observation.py`  | 単一 OddsObservation 解決         | race → τ + odds                         |
| 第1段学習/推論 | `profitability_runner.py` / `inference_engine.py`       | 馬単位確率推定、推論バンドル整合  | race特徴 -> `pred_proba`                |
| メタデータ構築 | `build_meta_dataset.py`                                 | OOF + オッズ/文脈特徴を結合       | predictions + odds -> meta dataset      |
| 第2段評価      | `meta_model_runner.py`                                  | Huber 回帰メタモデル評価          | meta dataset -> `pred_return`           |
| 第2段最適化    | `meta_model_optimizer.py`                               | モデル+執行トリガー同時探索       | config -> best params / `run_meta.json` |
| 週次運用       | `run_weekly_pipeline.py`                                | 週次判定・監査・推奨更新          | run artifacts -> `mvp_weekly/*.json`    |
| 券種配分       | `portfolio_optimizer.py` / `prediction_service.py`      | 配分最適化、API執行連携           | params -> tickets / strategy summary    |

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

#### 第2段 Meta live ファイル（`meta_inference_engine`）

R3（`meta_model_runner`）完了時に `persist_meta_deployment_artifacts` が `VANGUARD_MODELS_DIR` へ出力する。配置先は第1段と同一ディレクトリとする。

必須（3 点が揃うときのみ Meta live が有効）:

- `meta_model.joblib`
- `meta_feature_columns.json`
- `meta_feature_fill_values.json`

任意:

- `meta_embedding_pca.joblib`（テキスト embedding PCA 有効時）
- `meta_deployment_meta.json`（run 名・schema 版。監査用）

実装挙動の補足（`src/vanguard/services/meta_inference_engine.py`）:

- 上記必須 3 ファイルのいずれかが無い場合、**Meta live はスキップ**され Stage1 出力のまま Portfolio へ渡る（後方互換）
- `meta_live_features.build_single_race_meta_frame` が DB スナップショットと Stage1 出力から Meta 特徴量を構築する
- `meta_scores_from_pred_return` で `pred_return` をレース内スコアに変換し、Portfolio 入力の `pred_proba` 相当として用いる
- 推論失敗時も Stage1 のみにフォールバックする（HTTP エラーにはしない）

#### リアルタイム推論の処理フロー（要約）

1. `realtime_features.build_single_race_features` が DB から当該レースの特徴量を構築する
2. `inference_engine.predict_race` が第1段成果物を適用し、馬番と校正後確率のリストを返す
3. `meta_inference_engine.apply_meta_to_stage1_predictions` が **Meta live 成果物が揃っている場合** Stage1 出力を Meta 層で調整する（未配置・失敗時は Stage1 のまま）
4. `prediction_service._build_realtime_candidates` が券種別の確率・オッズ推定に **券種校正バンドル**（次項）を用い（無い場合は `PortfolioParams` 由来のフォールバック式）、チケット候補を組み立てる

パイプライン CSV 経路（第2ソース）は `predictions_meta.csv` の **Stage1 列**を読む。**API パイプライン候補・週次 sim / 採用 Gate** は **`pred_proba_deploy`（`inference_engine.predict_race` 一括再スコア）** を優先し、欠損時のみ walk-forward OOF の `pred_proba` へフォールバックする。Meta R3 学習入力は OOF のまま。列契約の正本は `api-and-data-contract.md` §6.2。リアルタイムとパイプラインの数値一致は保証しない（予測正本ポリシーは `docs/guide/operations-guide.md` §5.0、乖離監査は同 §5.2.2）。

#### 券種校正バンドル（同一ディレクトリ）

`prediction_service` は `load_calibrators(models_dir)` で読み込む（実装: `src/vanguard/analysis/bet_type_calibrator.py`）。

- `show_prob_calibrator.joblib` が無い場合、**券種校正オブジェクト全体がロードされない**。各券種の推定は線形フォールバックへ落ちる
- 上記が存在する場合、以下はファイルがあれば読み込み、無ければ該当箇所のみフォールバックする
  - 確率系: `quinella_prob_calibrator.joblib`, `exacta_prob_calibrator.joblib`, `trio_prob_calibrator.joblib`, `trifecta_prob_calibrator.joblib`
  - オッズ系: `show_odds_calibrator.joblib`, `quinella_odds_calibrator.joblib`, `exacta_odds_calibrator.joblib`, `trio_odds_calibrator.joblib`, `trifecta_odds_calibrator.joblib`
- `wide_cooccurrence.json` は校正オブジェクトが構築されたあとで参照する。無い場合はコード既定の共起係数を用いる

モデルファイルを差し替えたあと、プロセス内キャッシュを破棄する必要がある（`inference_engine.invalidate_cache()` および **`meta_inference_engine.invalidate_cache()`**）。手続きの正本は `docs/guide/operations-guide.md` §5 とする。

#### パイプライン経路の成果物（API）

第2ソースとして `prediction_service` が `predictions_meta.csv` を読み込む（パスは `docs/spec/api-and-data-contract.md` §6.2）。**再生成・第1段変更時の連鎖手順・現行採用 TOML**は `docs/guide/operations-guide.md` §5.4 を正本とする。

### 9.4 標準シーケンス（実行順）

#### 学習/検証系

1. `build_meta_dataset`
2. `meta_model_runner` または `meta_model_optimizer`
3. `portfolio_simulator` で ROI/DD/bets 算出
4. `run_meta.json` と証跡を保存

#### 週次運用系

1. 入力週の整合確認（§3.1.1.1 の **4 TOML** `period.test_end` ≥ 対象 `week_label` の週末日 — 手順: [`operations-guide.md`](../guide/operations-guide.md) §3.1.1）
2. `run_weekly_pipeline.py` 実行（**新週初回**は R1→R4 全鎖のあと。R4 単体は R1〜R3 済み前提）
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

指標定義（`roi_proxy_corrected` 含む）: [`methodology-and-metrics.md`](methodology-and-metrics.md) §3.1.1。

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
