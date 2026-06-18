# 手法と評価指標（統合版）

## 目次

- [1. 文書の目的](#1-文書の目的)
- [2. モデル運用規約](#2-モデル運用規約)
- [3. 評価指標](#3-評価指標)
  - [3.3 ポートフォリオの 3% ストレスと Stage1 のスリッページ](#33-ポートフォリオの-3-ストレスと-stage1-のスリッページ)
  - [3.5 戦術別期待レンジと心理的下限（Plan §5.13.4・Vol.IV §07 拡張）](#35-戦術別期待レンジと心理的下限plan-5134voliv-07-拡張)
  - [3.6 EV 算出の二系統（分析 vs 執行）](#36-ev-算出の二系統分析-vs-執行)
  - [3.7 採用ゲート二系統の対照（EV-m1 · 2026-06-12 凍結）](#37-採用ゲート二系統の対照ev-m1--2026-06-12-凍結)
- [4. 特徴量辞書](#4-特徴量辞書)
- [5. テキスト特徴量規約](#5-テキスト特徴量規約)
- [6. 研究トラック管理](#6-研究トラック管理)
- [7. 変更管理](#7-変更管理)
- [8. 履歴・実験ログ](#8-履歴実験ログ)

---

## 1. 文書の目的

本書はモデル運用規約、特徴量辞書、評価指標の正本である。実行手順は `docs/guide/execution-backlog.md` を参照すること。

## 2. モデル運用規約

### 2.1 入力と前提

- 実行時点で利用可能な情報のみを使用する
- 長期評価では補正方針を固定し、比較可能性を維持する

### 2.2 候補モデルと選定

1. 候補モデル集合を定義する
2. キャリブレーションを選定する
3. 探索空間を明示して検証する

### 2.3 評価プロトコル

- Stage A: 予測品質スクリーニング
- Stage B: 戦略差し戻し評価
- 追加プロトコル（E2E、メタモデル、研究トラック）は証跡を併記する
- **P4-1 多モデル合成比率（LGBM+CatBoost+任意で XGB）**: 探索は **Stage A** で `mean_logloss_calibrated` 等により候補を絞り、**採否は Stage B**（§3.1・`selection_score`）を主とする。手順・チャネル優先の正本は [`docs/analysis/evidence/p41_t1_4_ratio_optimization_20260411.md`](../analysis/evidence/p41_t1_4_ratio_optimization_20260411.md) とする。**P4-1 トラック完了**（オフライン探索まで）の定義は [`docs/analysis/evidence/p41_p4_1_track_closure_20260411.md`](../analysis/evidence/p41_p4_1_track_closure_20260411.md) および `future-work-track.md` §3.3 とする

## 3. 評価指標

### 3.1 採用判定指標

- `max_drawdown`
- `n_bets`
- 下位分位指標（p10 系）
- 安定性（seed / 期間差分）

#### 3.1.1 `roi_proxy_corrected`（採用ゲート第一級指標 · M-18 凍結）

**意味**: 採用判定・週次監視で比較する **補正済み回収率代理**。summary JSON のフィールド名は `roi_proxy_corrected`。閾値 `≥ 1.00` の正本は [`system-design.md`](system-design.md) §9.8 · `doctrine_layer_a_config.py` · `adoption_gate_pass`（`doctrine_gate1_forward.py`）。

**算出経路（用途別 · 混同禁止）**:

| 経路                           | 式                                                                           | 実装                                                                                                      | 主な出力先                                                                                         |
| ------------------------------ | ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| **ポートフォリオ 3% ストレス** | `roi_proxy_corrected := roi_slippage_3pct`                                   | `portfolio_simulator` → `payout_slip_3pct` 合計 ÷ 総賭け金（§3.3）                                        | Phase T U 昇格 summary（`adoption_gate_late_window_summary.json`）· `portfolio_metrics.csv` 後期窓 |
| **確定オッズ補正**             | `roi_proxy_corrected := roi_confirmed_long × correction_factor_conservative` | `correction_factor_estimator.py` — 日次 `roi_t30 / roi_confirmed` 比のブートストラップ CI **下限**を clip | 週次 MVP JSON（`artifacts/monitoring/mvp_weekly/*.json`）· 補正係数監査                            |

`correction_factor_conservative` の clip 範囲・ブートストラップ設定・`slippage_rate` は `correction_factor_estimator` CLI 引数が正本である。

**summary 必須フィールド**（採用ゲート入力）: `roi_proxy_corrected` · `max_drawdown` · `n_bets`。週次 forward では任意 `p20_weekly_bets`（欠損時 fail-open — [合議 2026-06-12](../analysis/evidence/p0_b2_b3_council_decisions_20260612.md)）。

**更新凍結**: 上記式・clip 範囲・3% ストレス定義（§3.3）の変更は **合議 + evidence 起票** 必須。gate 閾値（1.00 / −0.20 / −0.30 / 150 / p20 2.0）自体は緩和禁止。

### 3.2 運用監査指標

- `recommended_action`
- `rollback_reason`
- `no_bet_rate`
- runtime 補正監査（`runtime_minute_bucket`, `late_ratio`）

### 3.3 ポートフォリオの 3% ストレスと Stage1 のスリッページ

**別物として扱うこと**。`profitability_runner` の Stage1 グリッド（例: `odds_slippage_rates = [0.03]`）は、オフライン評価における**オッズ水準の一律控除**（候補チケットの EV 計算・採否に入る仮定）である。一方、`portfolio_simulator` の `_settle_tickets` が付与する **`payout_slip_3pct` / `profit_slip_3pct`** および L2a の **`roi_slippage_3pct_b`**（`future-work-track.md` §4.4.2.2・[`p42` §5.1.2](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md)）は、**約定後の払戻に対する 3% のストレス**（券種KPI・合議ゲート用）である。数値を突き合わせるときは列名と証跡節を明示し、Stage1 の 3% とポートフォリオ厳密 slip の 3% を混同しないこと。

**CI との対応**: 上記 L2a 系ゲート（`roi_slippage_3pct` を含む）の回帰は `uv run task t2-8-l2a-gate-check-ci`（リポジトリ内の凍結 `portfolio_bets.csv.gz`）で行う。

**MILP 券種別上限制約の手元確認**（任意）: `milp_selector` では `type_cap = int(max_bet_per_race * w_b)` かつ 100 円単位の定式上、**0 &lt; type_cap &lt; 100** の券は正の採択が**できない**（[`p42` §9.4.2](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) ・`optimization-design` §9.4.1）。`best_portfolio_config` と予算正本のマージ後の券別円の目安は `uv run task t2-8-milp-type-caps` 。

### 3.4 ドローダウン 4 視点（Doctrine・Vol.IV §02-a）

| 視点     | 指標               | ロールバック参考（Plan §9.1.2）      |
| -------- | ------------------ | ------------------------------------ |
| 深さ     | `max_drawdown`     | 単 -0.20 / 複合 -0.30（採用ゲート）  |
| 長さ     | DD 連続週数        | **8 週**超で手続開始検討             |
| 回復速度 | 高値更新までの週数 | DD 発生から **3 倍**超で手続開始検討 |
| 閾値     | 設計限界           | 採用ゲート緩和提案＝設計超過サイン   |

**本番 TOML 昇格（Phase T U）**: `phase_t_u_production_promotion(promote=True)` は、再最適化後期窓 summary（`adoption_gate_late_window_summary.json`）に対し `adoption_gate_pass(composite_portfolio=True)` を必須とする。未達時は `blocked` とし TOML を書き込まない。`p20_weekly_bets` 欠損時は週次 forward と同様 **fail-open**（[合議 2026-06-12](../analysis/evidence/p0_b2_b3_council_decisions_20260612.md)）。

`max_drawdown` 単体ではなく四側面を併読する。閾値の正式確定は合議 #15（Gate 2 前 WF、暫定 8 週 / 3 倍）。

### 3.5 戦術別期待レンジと心理的下限（Plan §5.13.4・Vol.IV §07 拡張）

週次 JSON `doctrine_alignment.hit_rate_context` の正本表。`expected_range` は walk-forward 集計の四分位（Q1 / Q3）を初期値とし、**四半期合議**で更新する。`psychological_floor = 0.15` は思想値（§10 合議で改訂提案可）。

**live UI（U4）**: Operator が選ぶのは `standard` · `focus` · `defensive` のみ。下表の `conservative` / `diversify` / `aggressive` は **週次監視・OOF BT の比較軸**として温存する（[`glossary.md`](glossary.md) §3.1）。

| `tactic_baseline_key` | `expected_range.low` | `expected_range.high` | `backtest_mean` |
| --------------------- | -------------------- | --------------------- | --------------- |
| `standard`            | 0.18                 | 0.28                  | 0.23            |
| `conservative`        | 0.22                 | 0.32                  | 0.27            |
| `diversify`           | 0.16                 | 0.26                  | 0.21            |
| `aggressive`          | 0.12                 | 0.22                  | 0.17            |

**判定規律**（監視のみ・配分自動変更禁止）:

- `verdict = normal`: `low ≤ current ≤ high`
- `verdict = above_high`: `current > high`（短期的偏差として記録。Optuna penalty 段階引き上げ判断には使わない）
- `verdict = below_low`: `current < low`（想定外の苦しさの可能性）
- `psychological_floor_breached = true`: `current < 0.15` を **2 週連続**で下回った場合

**UI-19（MILP BT 連敗指標）**: **2026-06-09 正式 GO** — `ProRaceTacticField` 連敗ヒント · `GET /portfolio/budget` → `pro_race_tactic_streak_reference`。合議: [quarterly psych minutes 20260609](../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md)。

| `tactic_baseline_key` | `max_losing_streak_bets` | `max_losing_streak_races` | `longest_slump_days` |
| --------------------- | ------------------------ | ------------------------- | -------------------- |
| `standard`            | artifact 参照            | artifact 参照             | artifact 参照        |
| `conservative`        | artifact 参照            | artifact 参照             | artifact 参照        |
| `diversify`           | artifact 参照            | artifact 参照             | artifact 参照        |
| `aggressive`          | artifact 参照            | artifact 参照             | artifact 参照        |

正本 artifact: `artifacts/monitoring/preset_backtest_milp.json`（`performance_dashboard.json` 再生成で UI に反映）。

### 3.6 EV 算出の二系統（分析 vs 執行）

**M-4 凍結（2026-06-12）**。

**混同禁止**。閾値・オッズ前処理は系統ごとの正本 spec を参照すること。数値を突き合わせるときは系統名を明示する。

| 系統     | 正本                                                    | EV 式（概略）                                                                                                   | 主な使用先                                                      |
| -------- | ------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| **分析** | `src/vanguard/analysis/ev_strategy.py` `compute_ev`     | `ev = p × min(odds, cap_bet_type) × effective_alpha − 1` — `effective_alpha` は `odds_slippage_alpha`（券種別） | Stage1 グリッド · `profitability_runner` · オフライン探索       |
| **執行** | [`optimization-design.md`](optimization-design.md) §9.3 | `ev_* = p_* × o_*_adj − 1` — `o_*_adj = o_* × (1 − odds_slippage_rate)` · 合成確率近似あり                      | `prediction_service.py` · `portfolio_simulator.py` · MILP · API |

**差分の要点**:

1. 分析系は `_ANALYSIS_ODDS_CAP_BY_BET_TYPE` による **券種別オッズキャップ** を EV 前に適用する（本番 `max_odds_*` とは別枠）。
2. 執行系は §9.3 の **券種別確率近似**（複勝・ワイド・馬連等）と `PortfolioParams.odds_slippage_rate` を用いる。
3. `ev_strategy` モジュール docstring のとおり、分析 alpha と執行 slippage の **定義は整合** しうるが、前処理パイプラインは同一ではない。

執行順序（Kelly → MILP → 100 円丸め等）は `optimization-design.md` §9 固定表を正本とする。

### 3.7 採用ゲート二系統の対照（EV-m1 · 2026-06-12 凍結）

**混同禁止**。どちらも「採用ゲート」と呼ばれうるが、**用途・閾値・指標**が異なる。レポート・レビューでは系統名を必ず明示する。

| 観点               | **Stage1 run 受理**（研究 BT）                                          | **層 A 本番採用ゲート**（Doctrine forward）                                                 |
| ------------------ | ----------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| **正本コード**     | `profitability_runner.AcceptanceConfig` · `_judge_acceptance`           | `doctrine_layer_a_config.py` · `doctrine_gate1_forward.evaluate_gate1`                      |
| **主な用途**       | オフライン Stage1 グリッド · モデル研究 run の **PASS/FAIL**            | 週次 forward · 本番候補化前の **採用可否**（開発モード中は観察のみ）                        |
| **ROI 系**         | `min_roi` **1.03** · 3% 劣化時 `min_roi_under_slippage_3pct` **1.00**   | `roi_proxy_corrected` **≥ 1.00**（補正係数は §3.1.1 · M-18 参照）                           |
| **ドローダウン**   | `max_drawdown` **≥ −0.30**                                              | 単体 **≥ −0.20** · 複合判定時 **≥ −0.30**                                                   |
| **件数**           | `min_bets` **1000**（rolling 窓は比例 floor · `rolling_min_bets` 任意） | `n_bets` **≥ 150** · `p20_weekly_bets` **≥ 2.0**                                            |
| **典型入力**       | `ScenarioResult` · ベストセル                                           | gate1 summary JSON（`roi_proxy_corrected` · `max_drawdown` · `n_bets` · `p20_weekly_bets`） |
| **本番 TOML 反映** | **直接反映しない**（探索・記録）                                        | **合議可決後のみ**（現行は開発モード · 自動反映禁止）                                       |
| **混同しやすい例** | 「150 件ゲート」— こちらは **1000** が既定                              | 「1.03 ROI」— こちらは **1.00**（補正後）                                                   |

**読み分け**: Stage1 は **研究 run の品質フィルタ**、層 A は **運用採用の最終関門** である。数値を引用するときは列「正本コード」側のモジュール名を併記する。

**2026-05-30 v2 再生成**: `VANGUARD_TACTIC_PROFILE_V2=1` 下で per-tactic `selector_mode`（保守・分散=greedy / 積極=milp）を用いた OOF BT に更新。証跡: [`tactic_preset_redesign_oof_20260530.md`](../analysis/evidence/tactic_preset_redesign_oof_20260530.md)。層 O は係数決定に使わない（§10 #24）。

実装: `src/vanguard/analysis/doctrine_alignment.py` の `DEFAULT_TACTIC_HIT_RATE_BASELINES` / `compute_hit_rate_context`。UI は verdict ラベルのみ（「正常」「やや高い」「想定外」）。

## 4. 特徴量辞書

### 4.1 特徴量グループ

- horse stats
- jockey / trainer
- previous race
- race condition
- physical
- DM / discourse / interactions
- synthetic

### 4.2 オプション特徴量

- odds
- expanded stats
- tier2
- structured comment（統合版 / 分離版）
- burden
- mining
- sire stats

### 4.3 生成根拠

- `get_feature_columns()` 系の実装契約を正本とする
- 追加特徴量はアブレーション結果と証跡を必須とする
- 採否は運用指標と再現性で判定する
- Stage1 + メタを横断する**全面見直し**の手順・実験格子・P4-4 との並行方針は `docs/spec/feature-selection-protocol.md`（バックログ **P4-5**）を正本とする
- **P4-5 Step 4（2026-04-09 確定）**: 格子の採用正本は **`configs/backtest/unified_opt_best_t67_fsd21.toml`（セル A / A0）**である。`[model]` の `include_odds`・`include_expanded` 等は当該 TOML に従い、`get_feature_columns()` のオプションと対応させる。証跡: `docs/analysis/evidence/p45_step4_adoption_checklist.md`
- **P4-4 c02 本番反映（2026-04-11）**: 構造化コメントは **`structured_comment_ablation = "custom"`** と **`structured_comment_keep_features`**（**`sc_prev_excuse`・`sc_prev_excuse_type_ord` を含まない**）を **`configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml`** に従う（他の `[model]`・`[period]` は Trial 67 系本番 TOML と整合。戦略グリッドは当該 TOML の **1x1（EV 0.30・スリッページ 3%）**）。週次 primary メタの **`[data] input_path`** は同証跡 §E。証跡: `docs/analysis/evidence/p44_c02_adoption_section34_20260411.md`・[`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) **§4**
- DB 物理列とローダ・モデル正本のギャップ棚卸しは同書 §2.1 および `uv run task analysis:report-feature-inventory-loader-gap` を参照する
- **当該レースの事後列・前走の意味・拡張時の注意**は [`feature-selection-protocol.md` §11](feature-selection-protocol.md#11-リーク境界と前走データ) を参照する

### 4.4 Doctrine 暗黙知 10 特徴量（P8・Plan §5.8）

| #         | 特徴量                                         | Layer1            | 状態                |
| --------- | ---------------------------------------------- | ----------------- | ------------------- |
| i         | `body_weight_z_3runs`                          | 可                | 段階 A              |
| ii        | `jockey_change_direction`                      | 可                | 段階 A              |
| iii–iv    | `workout_time_z` / `workout_consistency_score` | 可                | **凍結**（合議 #6） |
| v–viii, x | 距離差・脚質・休養・タイム差・form_peak        | 可                | 段階 B/C            |
| ix        | `odds_flow_signed`                             | **Decision のみ** | P11 連動            |

導入は **1 列ずつ** WF → SHAP → Brier。四半期 SHAP 方向監視。詳細 ablation 要件は `feature-selection-protocol.md` §6.2。

### 4.5 敗因タクソノミー 6 値（P10・Plan §5.10）

`LOSS_REASON_CODES`: `NORMAL` / `PACE_UNFAVOR` / `POSITION_LOSS` / `TROUBLE` / `TRACK_BIAS` / `CONDITION_OFF`。

Layer1 学習可（市場列非参照）。`prev_loss_*` one-hot と `loss_*_count_3runs` 集計。Decision READ（展開負け巻き返し等）は Shadow で検証。

## 5. テキスト特徴量規約

### 5.1 評価プロトコル

1. アブレーション順序を固定する
2. 判定基準を事前定義する
3. 重要度監査と時点監査を実施する

### 5.2 運用判定

- テキスト特徴は運用指標悪化時に即時ロールバック可能であること
- 文書同期ルールに従って正本反映すること

### 5.3 列単位採否（中長期・P4-4）

**意図**: テキスト関連特徴を `include_structured_comment` 等の**グループ一括**ではなく、**可能な限り 1 列ずつ**有効・無効を判断する運用へ移行する。ここでいう「独立」は**統計的な列間独立の仮定**ではなく、**採否の単位を列に下げる**ことである。

実装タスク ID の正本は `docs/spec/future-work-track.md` §6 とする。**探索順序・証跡・受入**は以下 **§5.3.2〜5.3.4** を正本とする。

#### 5.3.1 `structured_comment_keep_features` (TOML 正本)

- **設定場所**: `profitability_runner` の `[model]`。`ModelConfig.structured_comment_keep_features` (文字列配列) および `structured_comment_ablation` と組み合わせる。
- **`structured_comment_ablation = "custom"`** のときのみ、`structured_comment_keep_features` が有効である。リストに含まれる列名のみが DataFrame に残り、`_apply_structured_comment_ablation` が `sc_*` / `kb_sc_*` / `nk_sc_*` / `ta_*` / `gap_confidence_vs_training` の検出結果と**積集合**を取る（`profitability_runner.py`）。
- **本番 `sc_only` の実効列**（段階 1 単列 ablation の母集団）のコード正本: `src/vanguard/analysis/structured_comment_ablation_toml.py` の `STRUCTURED_COMMENT_SC_ONLY_BASELINE`（`features.py` の `_STRUCTURED_COMMENT_COLS` 内 `sc_*` と一致させる）。
- **単列落とし TOML の生成**: `uv run task analysis:generate-p44-structured-comment-ablation-configs`。出力は `configs/backtest/generated_p44_sc_ablation/`（`*.toml` は `.gitignore` 対象。`manifest.csv` は再生成で復元する）。
- **実行**: 各生成 TOML に対し `uv run python -m vanguard.analysis.profitability_runner --config <path> --output-root artifacts/backtest`（DB 要・長時間）。採否は §3.1 に従う。
- **メタデータセット**: `build_meta_dataset` は同一 `ModelConfig` 相当で `_apply_structured_comment_ablation_local` を呼ぶため、メタ側の列削減も同じ意味を持つ。

#### 5.3.2 探索順序（T4-4）

列数が多いため、次の**固定順**とする。組み合わせ爆発を避ける。

1. **段階 0（母集団）**: DB 候補は `artifacts/feature_exploration/feature_column_inventory*.csv` を参照する。**学習に入る派生特徴名の固定リスト**は `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md` §3（本番 `sc_only` 時は §3.3 の 11 列。コード正本は `features.py` の `_STRUCTURED_COMMENT_COLS` 等）とする。
2. **段階 1（単列スクリーニング）**: `uv run task analysis:generate-p44-structured-comment-ablation-configs` で **1 列ずつ落とした** TOML を生成し、各ファイルに `profitability_runner` を掛ける（§5.3.1・`future-work-track.md` T4-3）。判定は **§3.1**（ROI 代理・DD・`n_bets` 等）および §5.1 の手順に準拠する。**logloss 単独**での最終採否は行わない。
3. **段階 1b（本番近似・メタ鎖・任意）**: 段階 1 の各 `predictions.csv` を入力に、`build_meta_dataset`（**同一 ablation TOML** 付き）と `meta_model_runner`（本番主レーン meta TOML を複製し `[data] input_path` のみ差し替え）を実行する。コマンド正本は `uv run task analysis:p44-ablation-meta-chain`。**8 券種ポートフォリオ・週次パイプライン相当は含まない**。`--fair-compare` 時は週次推奨をオフにするため、既存の A0 メタ Run（`fair_compare=false`）との数値は**直接比較しない**（単列間の相対比較用）。**A0 ベースラインを同条件で 1 本足す**場合は `scripts/p44_run_ablation_meta_chain.py` に **`--include-baseline`** を付ける（`unified_opt_best_t67_fsd21` の最新 `predictions` を先にメタ化）。証跡: [`p44_sc_ablation_meta_proximate_20260411.md`](../analysis/evidence/p44_sc_ablation_meta_proximate_20260411.md)、段階 2 とポートフォリオ プロキシの横断は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)。
4. **段階 2（組み合わせ）**: 段階 1 で**相対的に上位数列**に絞ったうえで、少数の組み合わせ（ペア・三重まで等）のみを追加検証する。探索候補は事前に枚数上限を決め、証跡に書く。TOML 生成の例: `uv run task analysis:generate-p44-stage2-combination-configs`（出力は `configs/backtest/generated_p44_sc_ablation_stage2/`、`manifest.csv` 正本）。
   - **フルグリッドと `min_bets`**: `profitability_runner` はグリッド全セルを評価したうえで **`selection_score` が最大の 1 セルだけ**をゲート対象とする。よって **他セルが `min_bets` を満たしても、当該「最良」セルが件数不足なら Run 全体は FAIL** となりうる（メカニズム・数値例は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) §1.5）。
   - **Stage1 ゲート正本（固定 3 組・`min_bets=150` 維持）**: **`min_bets` 閾値は 150 のまま緩和しない**方針とする場合、上記の取り違えを避けるため、受理の再現に用いる TOML の正本は **`configs/backtest/p44_stage2_high_n_cell/`** の 3 本（`ev_thresholds = [0.30]`、`odds_slippage_rates = [0.03]` の **1x1**）とする。ジェネレータ出力のフルグリッド TOML は探索・相関・ポートフォリオ プロキシ等の文脈で用い、**§3.1 系の PASS/FAIL を 150 で確定させる再現**は **`p44_stage2_high_n_cell`** を指す。
5. **段階 2b（8 券種ポートフォリオ プロキシ・任意）**: 段階 1 / 2 の **`predictions.csv`** を入力に、本番に近い **`portfolio_simulator`（8 券種・`best_portfolio_config.toml`）** で窓別集計する。コマンド例: `uv run task analysis:p44-portfolio-from-predictions -- --predictions <path> --output-dir <dir>`。週次パイプライン全体は含まない。証跡例: 上記 [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) §3。

#### 5.3.3 証跡テンプレ必須行（T4-5）

単列 ablation の証跡（新規 Markdown または既存計画書への節追加）には、**次の 1 行を必須**とする。

> **相関注意**: テキスト由来列の間に強い相関がある場合、単列 ablation は**相互作用を過小評価**しうる。段階 2 の結果を優先し、単列結果のみで本番採否しないこと。

雛形: [`docs/analysis/evidence/p44_t4_ablation_screening_template_20260410.md`](../analysis/evidence/p44_t4_ablation_screening_template_20260410.md)。

#### 5.3.4 受入・ゲート（T4-6）

1. **評価窓**: 原則 **2 窓以上**（または本番 TOML と同一の `train_start` / `test_end`）で比較可能なときは、その旨を証跡に書く。単窓のみの場合は**限定的結論**であることを明記する。
2. **seed / 感度**: 採用判断に効く変更では、`p45_t5_acceptance_criteria.md` §5 系および `execution-backlog.md` の感度・seed 方針に沿って**複数 seed またはシナリオ固定**の裏取りを検討する。
3. **運用ゲート**: 本番載せ替え後は `execution-backlog.md` の **P0-A**（`recommended_action` / `rollback_reason`）および `feature-selection-protocol.md` §3.4 を正とする。
4. **§5.1 との関係**: 本節の列単位採否は、§5.1 の評価プロトコル（アブレーション順序・判定基準の事前定義）を**上書きしない**。§5.1 の番号付き手順と矛盾する場合は **§5.1 を先に更新**し、本節を同期する。
5. **P4-4 段階 2・`min_bets=150`**: **`min_bets` は 150 を維持**する。固定 3 組み合わせ（`c01` / `c02` / `c03`）について、Stage1 採用ゲート相当の**再現コマンドに用いる TOML 正本**は **`configs/backtest/p44_stage2_high_n_cell/*_ev030_slip003.toml`** とする（証跡 [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) §1.5）。フルグリッド Run が FAIL のみを根拠に「組み合わせ不採用」と断定しないこと（§5.3.2 項 4 の補足）。

### 5.4 sklearn 参照選択子 (補助・任意)

**意図**: L1 ロジスティック・RFE (RandomForest 基準)・Permutation Importance (`sklearn.inspection.permutation_importance`, RandomForest ベース) を **同一学習窓**で走らせ、列ごとの **投票数 (0〜3)** を出力する。Walk-Forward や単列 ablation の **優先度付け・証跡の裏取り**に使う。

**禁止**: 参照選択子のみを理由に列を本番から **拒否**しない (線形・木の帰納バイアスが LightGBM 本体と異なるため)。

**推奨**: `vote_count == 3` は「複数視点で残った」**参考ラベル**とし、最終採否は既存の WF / ablation / 運用ゲートに従う。

**実装**: `src/vanguard/analysis/sklearn_reference_selection.py`、実行例は `scripts/screening_sklearn_reference_selectors.py`。`race_date <= train_end_date` の行のみで学習し、カットオフ以降は評価に使わない。

### 5.5 Doctrine 監視指標（P13 / P10）

- **school_classification**（週次 `doctrine_alignment`）: 本命党 / 中穴党 / 穴党。可視化のみ・自動配分変更禁止
- **敗因 6 値**: §4.5 導入時 SHAP 方向が Vol.II §05 と逆転した列は思想ロールバック（`operations-guide.md` §5.4）

## 6. 研究トラック管理

- 研究結果は `docs/history/results-history.md` に要約し、詳細は `docs/analysis/evidence` へ保持する
- 採用/非採用の理由は再現コマンドとともに記録する

## 7. 変更管理

本番での特徴量選択の**一貫反映**（コード・Stage1・メタ・推論・文書）の手順チェックは **`docs/spec/feature-selection-protocol.md` §3.4** を正本とする。

以下を変更した場合は同時更新を必須とする。

1. 評価指標
2. 特徴量定義
3. テキスト特徴量規約
4. 採用判定ルール

同時更新先:

- `docs/spec/system-design.md`
- `docs/spec/optimization-design.md`
- `docs/spec/future-work-track.md`（列単位テキスト採否の進捗反映時）
- `docs/guide/strategy-and-roadmap.md`
- `docs/README.md`

## 8. 履歴・実験ログ

手法運用履歴（P3-5/P3-6/テキスト特徴量）、特徴量列の完全一覧、特徴量グループ詳細、評価プロトコル詳細（Stage A/B/A'/B'）、採用判定ルール、データソース契約、研究系コマンド、Trial #63 固定判断、補足実測値は [`archived-logs.md`](../history/archived-logs.md) に移動した。
