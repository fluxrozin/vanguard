# 最適化設計（統合版）

## 目次

- [1. 文書の目的](#1-文書の目的)
- [2. 最適化目的](#2-最適化目的)
- [3. 制約条件](#3-制約条件)
- [4. 執行ロジック](#4-執行ロジック)
- [5. リスク制御](#5-リスク制御)
- [6. 評価・テスト方針](#6-評価テスト方針)
- [7. 段階導入計画](#7-段階導入計画)
- [8. 変更管理](#8-変更管理)
- [9. 詳細仕様・履歴（転記統合）](#9-詳細仕様履歴転記統合)

---

## 1. 文書の目的

本書は馬券購入最適化戦略の正本である。運用手順は `docs/guide/operations-guide.md`、全体方針は `docs/guide/strategy-and-roadmap.md` を参照すること。

## 2. 最適化目的

1. 期待収益の最大化
2. ドローダウン抑制
3. 約定件数の下限維持
4. 実運用で再現可能な意思決定

## 3. 制約条件

### 3.1 入力集合と意思決定変数

- 入力は予測確率、オッズ、補正係数、運用制約とする
- 意思決定は券種、買い目、金額配分の組で表現する

### 3.2 目的関数

- EV ベース評価を主軸とする
- `selection_score` による総合評価を併用する
- ロバスト期待値（Robust EV）を stress 条件で確認する

### 3.3 制約

1. `max_drawdown` 制約
2. `n_bets` 下限制約
3. レース当たりの最大ベット数制約
4. 券種別選抜制約

## 4. 執行ロジック

### 4.1 券種別モデル

**実装・契約（コード正本）**

- API の `BetType` は **8 値**（`frame_quinella`＝枠連を含む）。列挙・UI・`payout_type` 対応は `docs/spec/api-and-data-contract.md` §5.3 を正本とする
- `portfolio_simulator` は **`frame_quinella` 候補**を生成し得る（`w_frame_quinella > 0` かつ出馬に `bracket_number` があるとき）。**本番** `best_portfolio_config.toml` では **2026-04-11** に **`w_frame_quinella = 0.12`** を採用した。モデル既定・TOML 未配置環境では `0.0` のままである
- 枠連オッズ・払戻は DB 上 **`quinella_bracket`**。`data_loader.load_quinella_bracket_odds`・`load_quinella_bracket_payouts` がある
- **`load_quinella_bracket_odds_for_prediction_dataframe`**（週次監査の `pred_df`）と **`load_quinella_bracket_odds_for_prediction_csvs`**（複数 OOF 予測CSV）で `race_date` の範囲を決めて枠連オッズを一括取得し、`simulate_window` / **`simulate_windows`**（`portfolio_optimizer`・`portfolio_simulator` CLI・再現・domain_guard・M3 legacy 比較等）へ **`quinella_bracket_odds`** として渡す
- 推奨スコア算出時の Plackett-Luce における枠連的中（着順馬番→枠番写像）は実装済みである

**運用上の主軸（当面）**

- EV ゲート・M3 系校正・多くのバックテスト記述の**主語**は、従来どおり `win` / `show` / `wide` / `quinella` / `exacta` を中心とする
- `trio` / `trifecta` は tail risk 管理・制約を優先する設計を維持する
- `frame_quinella` は本番重みに載った。**M3 校正の主軸**は従来どおり馬連系のままとし、枠連は **`predict_quinella_*` フォールバック**で扱う（P4-2 で専用 `train_all` 分岐は閉鎖、`bet_type_calibrator.train_all` Note）。**採用ゲート**の**数値**（`max_drawdown` 帯）の変更は [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) の手順で合議する（P4-2 **T2-6b** は **2026-04-11** 手順完了）

**中長期目標（M6 / P4-2・T2-4b）**

- **`bet_recommendation_score`（API 総合スコア）**: **8 `BetType` 前提で実装・契約済み**である。Plackett-Luce 経路では枠連を **着順の馬番→枠番写像**で評価する（`prediction_service._compute_bet_recommendation_rating`・`docs/spec/api-and-data-contract.md` §5.7）。
- ~~**T2-4b（コア）**~~: **完了**（2026-04-11）— `portfolio_optimizer` の Optuna 探索に **枠連**（`w_frame_quinella`・閾値・オッズ帯・`frame_quinella_pair_topk`・`tau_frame_quinella`）を追加し、各窓で **8 券種それぞれ**の `n_bets`/`roi` を trial user_attr へ記録する。`portfolio_repro_runner` は `portfolio_trials.csv` の平面キーを `_params_from_dict` へ一括復元する。~~**T2-4b（正本 spec の用語）**~~: **主要更新済み**（2026-04-11）— 本節・`methodology-and-metrics.md`・`system-design.md` 等。歴史転記・`docs/analysis/evidence/archive/**` は当時表記のまま可。ゲート数値の変更手順は [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) と整合する（~~枠連専用校正~~は P4-2 スコープ外）
- タスク分解は `docs/spec/future-work-track.md` §4 を正本とする

### 4.2 候補生成と選抜

1. 候補生成
2. EV 計算
3. 制約適用
4. 配分最適化

### 4.3 資金配分

- 分数 Kelly を基礎とし、上限制約を併用する
- 集中リスクを抑える配分ルールを適用する

## 5. リスク制御

### 5.1 ガードレール

- 日次停止（損失率、連敗）
- 週次停止（母数不足、DD 悪化、見送り率悪化）
- 補正係数ドリフト（warn/stop）

### 5.2 監査ログ

- 選抜理由、却下理由、制約発火理由を保存する
- `recommended_action` / `rollback_reason` を週次で監査する
- `single_race_opt` は `selector_mode` と `objective_score` を監査する
- カバー通過（単体レース最適化モード専用）: `long_horizon` では適用しない。`single_race_opt` のときのみ、UI の `single_race_overrides.cover_pass_enabled`（またはプリセット既定）により実効の `single_race_cover_pass_enabled` を切り替える。第2段で馬単の同一2着は原則抑止とし、
  `single_race_cover_exacta_same_second_min_eri` および
  `single_race_cover_exacta_same_second_min_expected_profit_jpy` を満たす場合のみ
  `single_race_cover_exacta_same_second_max_extra_per_second` 枚まで追加し得る

## 6. 評価・テスト方針

### 6.1 バックテスト

- 評価セット、スリッページ、閾値グリッドを固定する
- 採用判定は ROI/DD/n_bets の同時充足とする

### 6.2 テスト設計

1. ユニットテスト（数式・制約）
2. API テスト（契約整合）
3. 受入テスト（UI 導線）

### 6.3 単体レース最適化バックテストの決済（期待対実現）

- **単勝・複勝**: Stage1 の `predictions.csv` に含まれる `win_payout` / `place_payout`（runner 行）で決済する。
- **同着（デッドヒート）**: JRA 確定払戻（按分済み金額）を runner 行に載せ、そのまま `_PayoutIndex` で突合する。単勝同着 2 頭は **各馬行** に `target_win=1` と `win_payout > 0` を持つ（合成 `race_df` で 2 行）。複勝の同一馬重複行は `data_loader._merge_place_payouts` で **合算**する。回帰: `tests/unit/test_settlement_dead_heat.py`。
- **枠連（`frame_quinella`）**: 確定 **枠番** ペアで評価する（`quinella_bracket` / 補助 CSV）。枠順変更・発走後除外の正本は上流 ETL（`docs_jvstable`）— 予測時点枠と確定払戻枠の不一致は補助 CSV 突合で検出する。
- **ワイド・枠連・馬連・馬単・三連複・三連単**: runner 行に無いため、長形式の **補助 CSV** を `run_single_race_opt_experiments` の `--settlement-payouts-csv` で渡す。列は `race_id`, `payout_type`, `horse_numbers`, `payout_amount` とし、`horse_numbers` は `3-5` や `3-5-7` 形式とする。`payout_type` は DB の `payouts` と同形（`wide`, **`quinella_bracket`**（枠連・**枠番**ペア）, `quinella`, `umaren`, `exacta`, `umatan`, `trio`, `sanrenpuku`, `trifecta`, `sanrentan` 等）とする。
- **DB から補助 CSV を出す**: `uv run task analysis:export-settlement-payouts-supplement -- --predictions-path <predictions.csv> --output-path <combo_payouts.csv>`。既定では `win` / `place` 行は除外する（単勝複勝を補助に載せると `_PayoutIndex` 上で金額が二重加算されるため）。
- **コア指標**: 実験スクリプトの `--with-settlement` で、レース別の実現損益・`mean_expected_minus_realized_profit_jpy`・`ticket_hit_rate_settlement_cohort` 等を `summary` に付与する。時系列の DD・連敗は補助指標とし、単レース単位の期待対実現を主とする（`operations-guide.md` の運用ゲートとは別単位である）。

### 6.4 T-30（30 分前オッズ）前提と UI の整合

**運用前提**: UI 予測では `race_entries.odds_anomaly` に記録された**分前スナップショット**を `prediction_service._apply_runtime_snapshot_odds` が出走馬の表示オッズへ適用する。実時間から発走までの分 `n` に最も近い利用可能キーを選び、`n` が算出不能なときは**カバレッジ優先で 30 分前近傍**を採用する（実装は `_resolve_target_snapshot_minute`）。DB の JSON では発走 30 分前に相当するキーが **`t6`** である。履歴 `odds_win_history` が優先される経路・τ 可変への移行案・方式比較の正本は [`odds-time-pipeline-design.md`](odds-time-pipeline-design.md) とする。

**合議（2026-05-31）**: 本番は **観測契約統一（C）→ 市場レイヤ τ 明示（D）** を採用する。週次・バックテストの t6 正本は当面維持し、本番は実行 τ でロジカル一貫性を優先する（同ドキュメント §2.1・§7）。**段階 2–3 完了（2026-06-01）** — Meta live は τ 列入りモデル（`otp_d3_tau_phase_d_20260601.md`）。§7.1 既知の残差は週次メモに記録する。

**バックテスト側の正本**: Stage1 の特徴・`odds_t30` 結合は `data_loader` が **`odds_anomaly.snapshots.t6`** を読む。メタデータセット構築も `--odds-snapshot t6` を正とする（`strategy-and-roadmap.md` の再現コマンド参照）。

**残差（厳密一致しない部分）**: UI は `_resolve_runtime_adjustments` により**分前バケット**（例: t30 / t60）でオッズ係数・スリッページ倍率を変え得る。オフライン `predictions.csv` は時系列 walk-forward の折ごと予測であり、**レース実行日の「今」の分前とは一致しない**。分前帯の影響まで寄せたい場合は `uv run task analysis:runtime-profile-replay`（設定は `docs/guide/strategy-and-roadmap.md` 等）で別途検証する。層ごとのオッズ出所のずれと設計オプション（τ 固定復帰・観測統一・市場レイヤ・正規化）は同ドキュメント §2–§7 を参照する。

### 6.5 一連の全層再評価チェックリスト（T-30 前提・`single_race_opt` を含む）

UI の単体レース最適化に乗る推論〜選抜の**系統を頭から採り直す**とき、次の順で実施する。`<RUN>` は各 `profitability_runner` 成果ディレクトリのタイムスタンプに置き換える。

1. **データ準備監査**（任意だが推奨）  
   `odds_anomaly` の週次充足とメタ CSV の欠損を確認する。

   ```bash
   uv run task analysis:check-backtest-data-readiness -- \
     --start-date 2025-01-01 --end-date 2026-04-05 \
     --output-json artifacts/monitoring/backtest_readiness_t30_window.json
   ```

2. **Stage1（第 1 段・t6 オッズ経路）**  
   正本 TOMLで walk-forward と `predictions.csv` を再生成する。

   ```bash
   uv run python -m vanguard.analysis.profitability_runner \
     --config configs/backtest/unified_opt_best_t67_fsd21.toml \
     --output-root artifacts/backtest
   ```

3. **確定オッズ CSV（メタ教師・厳密結合用）**  
   Stage1 の `predictions.csv` キー全体に JV 確定寄りオッズを結合し、`--strict` で欠損ゼロを確認する。

   ```bash
   uv run task analysis:export-confirmed-odds-for-predictions -- \
     --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/<RUN>/predictions.csv \
     --output-path artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \
     --strict
   ```

4. **メタデータセット（`odds-snapshot t6`）**  
   第 2 段学習・週次パイプラインの入力 CSV を作り直す。

   ```bash
   uv run python -m vanguard.analysis.build_meta_dataset \
     --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/<RUN>/predictions.csv \
     --config configs/backtest/unified_opt_best_t67_fsd21.toml \
     --output-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv \
     --odds-snapshot t6 \
     --partial-predictions-odds-fallback \
     --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \
     --return-clip-max 20.0
   ```

5. **メタランナー（`long_horizon` 系・週次監査の土台）**  
   運用中の主系 TOMLで walk-forward 評価を更新する。

   ```bash
   uv run task analysis:meta-model-run -- \
     --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml
   ```

6. **単体レース最適化のオフライン再評価（期待対実現）**  
   Stage1 の `predictions.csv` を入力に、**API と stake scaling を揃える**ために `--cover-pass` を付け、UI のカバー通過に合わせて `--single-race-cover-pass-enabled true|false` を選ぶ。実現指標は `--with-settlement` と連系補助 CSV を併用する。

   ```bash
   uv run task analysis:export-settlement-payouts-supplement -- \
     --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/<RUN>/predictions.csv \
     --output-path artifacts/backtest/settlement_payouts_supplement_t67_<RUN>.csv

   uv run task analysis:single-race-opt-experiments -- \
     --predictions artifacts/backtest/unified_opt_best_t67_fsd21/<RUN>/predictions.csv \
     --portfolio-config-path artifacts/portfolio_opt/best_portfolio_config.toml \
     --cover-pass \
     --single-race-cover-pass-enabled false \
     --with-settlement \
     --settlement-payouts-csv artifacts/backtest/settlement_payouts_supplement_t67_<RUN>.csv \
     --output-json artifacts/backtest/single_race_opt_full_reeval_t30_<RUN>.json
   ```

   カバー通過 ON の UI 運用に合わせる場合は `--single-race-cover-pass-enabled true` とする。`--cover-pass` なしでは stake scaling までの API 経路と一致しない（`run_single_race_opt_experiments.py` のヘルプ参照）。

7. **分前バケット補正の差分検証（任意）**  
   T-30 固定オッズと UI 係数の差を切り分ける。

   ```bash
   uv run task analysis:runtime-profile-replay -- --config <profile.toml> --week-from <YYYYwWW> --week-to <YYYYwWW>
   ```

採否判断は Stage1 のシナリオ指標・メタの ROI/DD・単体レース実験の `summary` を**別々に**見たうえで総合する。同一数値を UI の「その場の予測」と突き合わせることは、t6 一致でも分前補正・フォールバックの有無でずれ得る点に留意すること。

### 6.6 単体レース実験スクリプト拡張（`run_single_race_opt_experiments.py`・2026-04 追補）

本節は `scripts/run_single_race_opt_experiments.py` に対する拡張と、学習窓・ホールドアウトでの `objective_or_hit_weight` 検証手順の正本とする。

#### 6.6.1 `race_date` による行フィルタ

- **目的**: 同一 `predictions.csv` のまま、時系列で**学習（Optuna）用**と**ホールドアウト評価用**に分割する。
- **CLI**:
  - `--race-date-lte YYYY-MM-DD` … `race_date` がこの日付**以前**の行のみ残す（例: 学習・Optuna を 2026-01 以前に限定するなら `2026-01-31`）。
  - `--race-date-gte YYYY-MM-DD` … この日付**以降**の行のみ残す（例: ホールドアウトを 2026-02-01 以降にするなら `2026-02-01`）。
- **両方指定時**: 閉区間 `gte ≤ race_date ≤ lte`。**`lte < gte` はエラー**とする。フィルタ後 0 行もエラーとする。
- **前提**: `predictions.csv` に **`race_date` 列**が必須である。
- **出力 JSON**: トップレベルに `race_date_lte` / `race_date_gte`（ISO 文字列または `null`）を記録する。絞り込み時は structlog で `n_unique_races_before` / `n_unique_races_after` を出す。
- **補助払戻 CSV**: `race_id` 集合が `predictions` と一致しないと、連系決済がスキップされ `summary` の実現・的中が歪む。**`predictions` を延長したら必ず** `analysis:export-settlement-payouts-supplement` を**同じ** `predictions.csv` 入力で再実行し、補助を作り直すこと（§6.3 参照）。

#### 6.6.2 Optuna 目的（`--or-hit-optuna-score`）

`objective_or_hit_weight` を `[0, or_hit_weight_max]` で探索するときの最大化スカラーである。

| 値                     | 意味                                                                                                                                                                                                             |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `composite`（既定）    | `w_exp * (mean_expected_profit_sum * gate_pass_rate) + w_real * mean_realized_profit_jpy + w_hit * ticket_hit_rate_settlement_cohort`。決済コホートが空の項は 0。重みは `--or-hit-optuna-composite-w-*` で指定。 |
| `expected_profit`      | `mean_expected_profit_sum * max(gate_pass_rate, ε)` のみ。                                                                                                                                                       |
| `realized_profit`      | `mean_realized_profit_jpy`（決済不可時は大きな負値）。                                                                                                                                                           |
| `composite_settlement` | 決済あり: `mean_realized_profit_jpy + hit_bonus * ticket_hit_rate`、なければ期待×ゲートにフォールバック。`hit_bonus` は `--or-hit-optuna-hit-bonus`。                                                            |

#### 6.6.3 運用 TOML と API プリセットの整合（`single_race_objective_or_hit_weight`）

- 複合目的 Optuna で得た **OR 的中（独立近似）目的の重み**を運用に載せる場合、`artifacts/portfolio_opt/best_portfolio_config.toml` に `single_race_objective_or_hit_weight` を記載する（`portfolio_optimizer` 再生成で消える場合があるため、再最適化後は再追記すること）。
- `get_single_race_option_presets()` は各プリセットの `objective_or_hit_weight` を **`PortfolioParams.single_race_objective_or_hit_weight`** と同期させる。API 取得の単体モードフォームとサーバ既定がずれないようにする。

#### 6.6.4 推奨ワークフロー（未使用期間の検証）

1. **カレンダー端**: Stage1 の `[period].test_end` を延長する場合は `unified_opt_best_t67_fsd21.toml` 系と、メタ・関連 TOML の `test_end` を揃え、`profitability_runner` で `predictions.csv` を再生成する。
2. **確定オッズ**: 新 `predictions.csv` 全体に対し `export_confirmed_odds_for_predictions.py --strict` で欠損ゼロを確認する。
3. **連系補助**: 同じ `predictions.csv` から `export_settlement_payouts_supplement.py` で補助 CSV を出力し、**予測のユニーク `race_id` 件数と補助側の件数が一致**することを確認する（延長直後のみ補助に無い `race_id` が残らないこと）。
4. **学習**: `--race-date-lte 2026-01-31` と `composite` で Optuna。試行数はスモーク（例: 3 trial）で秒/trial を測り、本番 trial 数を決める。
5. **ホールドアウト**: `--race-date-gte 2026-02-01` で、運用重みまたは学習で得た `best_objective_or_hit_weight` を `--objective-or-hit-weights` で固定評価し、`summary` を比較する。ホールドアウトで再度 100 trial するのは過学習しやすいため、原則は固定重みの比較とする。

## 7. 段階導入計画

- M1: 単勝安定化
- M2: 最低券種セット運用
- M3: 馬連系を含む本番多券種運用（**2026-03-30 時点で 7 `BetType`**、**2026-04-11 に枠連で 8 `BetType`**）
- M5: UI 完全運用化

導入判定は `docs/guide/strategy-and-roadmap.md` の採用ゲートに従うこと。

## 8. 変更管理

以下を変更した場合は同時更新を必須とする。

1. 目的関数・制約
2. 券種別選抜ロジック
3. ガードレール閾値
4. 評価プロトコル

同時更新先:

- `docs/spec/system-design.md`
- `docs/spec/api-and-data-contract.md`
- `docs/guide/operations-guide.md`
- `docs/guide/strategy-and-roadmap.md`

## 9. 詳細仕様・履歴（転記統合）

### 9.1 目的関数と制約の詳細式

基本目的関数（履歴正本を本書へ転記）:

`maximize sum_t (y_t * (eri_t - 1.0)) - lambda_risk * sum_t (y_t * risk_t)`

- `y_t`: 採択フラグ
- `eri_t`: 期待回収率指数
- `risk_t`: 券種係数 + 相関係数を含むリスク寄与
- `lambda_risk`: リスク回避係数（設定で管理）

T-30 ロバスト運用:

- ロバスト期待値（Robust EV）を採用判定に必須化する
- 高分散券種ほど厳しい閾値 `tau_t` を適用する
- `odds_t30` と `odds_final_pred` の乖離が閾値超過なら `NO_BET` とする

### 9.2 資金配分詳細（分数 Kelly + 上限制約）

- 分数 Kelly を基本とし、`alpha_kelly`（縮小率）を適用する
- `f_cap_type`（券種別上限）で高分散券種の過大配分を抑制する
- 実装パラメータは `PortfolioParams` を単一正本とする
- `staking_mode="fractional_kelly"` を有効時、EV 減衰系との二重抑制を避ける

### 9.3 券種別確率・オッズモデル（実装同期）

API（`prediction_service.py`）とバックテスト（`portfolio_simulator.py`）は同一推定式を使用する。**分析系 EV**（`ev_strategy.py`）との峻別: [`methodology-and-metrics.md`](methodology-and-metrics.md) §3.6。

#### 9.3.1 単勝 `win`

- 確率: `p_win(i)`
- オッズ: `o_win(i)`（運用一次正本は T-30）
- 滑り補正後オッズ: `o_win_adj(i) = o_win(i) * (1 - odds_slippage_rate)`
- EV: `ev_win(i) = p_win(i) * o_win_adj(i) - 1.0`
- 採用条件:
  - `ev_win(i) >= ev_threshold_win`
  - `min_odds_win <= o_win(i) <= max_odds_win`

#### 9.3.2 複勝 `show`

- 確率近似:
  - `p_show(i) = min(show_prob_cap, p_win(i) * show_prob_multiplier)`
- オッズ近似:
  - `o_show(i) = max(1.1, o_win(i) * show_odds_slope + show_odds_intercept)`
- 滑り補正後オッズ:
  - `o_show_adj(i) = o_show(i) * (1 - odds_slippage_rate)`
- EV:
  - `ev_show(i) = p_show(i) * o_show_adj(i) - 1.0`
- 採用条件:
  - `ev_show(i) >= ev_threshold_show`
  - `min_odds_show <= o_show(i) <= max_odds_show`

#### 9.3.3 ワイド `wide`

- ペア候補生成:
  - 上位 `wide_pair_topk` 頭の 2-combination
- ペアオッズ近似:
  - `o_wide(i,j) = max(min_odds_wide, min(o_win(i), o_win(j)) * wide_odds_multiplier)`
- ペア確率近似:
  - `p_show_i = min(show_prob_cap, p_win(i) * show_prob_multiplier)`
  - `p_show_j = min(show_prob_cap, p_win(j) * show_prob_multiplier)`
  - `corr = cooccurrence_factor(popularity_i, popularity_j)`
  - `p_wide(i,j) = min(0.999, p_show_i * p_show_j * corr)`
- 滑り補正後オッズ:
  - `o_wide_adj(i,j) = o_wide(i,j) * (1 - odds_slippage_rate)`
- EV:
  - `ev_wide(i,j) = p_wide(i,j) * o_wide_adj(i,j) - 1.0`
- 採用条件:
  - `ev_wide(i,j) >= ev_threshold_wide`
  - `o_wide(i,j) <= max_odds_wide`

#### 9.3.4 馬連 `quinella`

- ペア候補生成:
  - 上位 `quinella_pair_topk` 頭の 2-combination
- ペア確率近似:
  - `p_quinella(i,j) = min(0.999, p_win(i) * p_win(j) * quinella_prob_multiplier)`
- ペアオッズ近似:
  - `o_quinella(i,j) = max(min_odds_quinella, min(o_win(i), o_win(j)) * quinella_odds_multiplier)`
- 滑り補正後オッズ:
  - `o_quinella_adj(i,j) = o_quinella(i,j) * (1 - odds_slippage_rate)`
- EV:
  - `ev_quinella(i,j) = p_quinella(i,j) * o_quinella_adj(i,j) - 1.0`
- 採用条件:
  - `ev_quinella(i,j) >= ev_threshold_quinella`
  - `min_odds_quinella <= o_quinella(i,j) <= max_odds_quinella`

#### 9.3.5 馬単 `exacta`

- 順序付き候補生成:
  - 上位 `quinella_pair_topk` 頭の順序付き 2-combination
- 順序付き確率近似:
  - `p_exacta(i->j) = min(0.999, p_win(i) * p_win(j) * exacta_prob_multiplier)`
- 順序付きオッズ近似:
  - `o_exacta(i->j) = max(min_odds_exacta, max(o_win(i), o_win(j)) * exacta_odds_multiplier)`
- 滑り補正後オッズ:
  - `o_exacta_adj(i->j) = o_exacta(i->j) * (1 - odds_slippage_rate)`
- EV:
  - `ev_exacta(i->j) = p_exacta(i->j) * o_exacta_adj(i->j) - 1.0`
- 採用条件:
  - `ev_exacta(i->j) >= ev_threshold_exacta`
  - `min_odds_exacta <= o_exacta(i->j) <= max_odds_exacta`

#### 9.3.6 三連系の扱い

- `trio` / `trifecta` は研究枠で評価し、本番資金配分への混入を禁止する
- 本番採用時は別途、確率推定式・オッズ推定式・採用閾値を本節へ追記する

### 9.4 履歴フェーズ（要点）

- **Phase A**: 券種別 EV 計算、券種閾値、予算制約の導入（完了）
- **Phase B**: 分数 Kelly と校正導入（完了）
- **Phase RT**: リアルタイム ML 推論接続（完了）
- **Phase C**: 校正モデル・MILP ソルバ・ロバスト最適化（完了）
- **Phase D**: M3（馬連/馬単）実装と比較検証（実装完了、当初は No-Go）
- **Phase E 追補**: M3 Phase3 + a4-compare で Go 候補化し、**当時 7 券種の**執行設定を本番反映（後に枠連を **8 `BetType` 目**として拡張）

L2c 以降の**ポートフォリオ MILP**運用要約は、次小節とする。

#### 9.4.1 ポートフォリオ MILP 運用（CBC ・L2c 追補）

- **Phase C 追補 (2026-04-26)**: `milp_selector`（PuLP + CBC）。`milp_cbc_time_limit_sec` で**時間上限**。非最適・失敗は**貪欲**にフォールバック。L2c の**券別下限**は `milp_min_spend_mode` (hard/soft) と `milp_on_hard_infeasible_try_soft`（硬**不可**時に**1 回**soft）。KPI `roi_slippage_3pct` は`portfolio_simulator` の`portfolio_metrics` 側（MILP 定式**外**）。**単体レース**MILP は`single_race_opt` 系（別枠; 週次: [`step5_shadow_milp_audit_20260416.md`](../analysis/evidence/step5_shadow_milp_audit_20260416.md)）。

- **券別上限と 100 円単位 (2026-04 追補)**: シミュレータ用 MILP は行ごとに購入円＝$100y_i$ を立て、券種 $b$ につき $\sum 100y_i \le \texttt{type\_cap}=\texttt{int}(\texttt{max\_bet\_per\_race} \times w_b)$ 。**`0 < type_cap < 100`** かつその券**のみ**候補がある場合、**正の採択は構造的不可能**となり、該当券の `portfolio_bets` は**0 行**になりうる（証跡: [`p42` §9.4.2](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) ・回帰 `TestMilpSelectorDataFrame::test_milp_type_cap_below_100_yen_prevents_spend` ）。`[milp_min_spend_jpy_by_bet_type]`（**下限**）だけでは解消不能。手元の**診断**: `uv run task t2-8-milp-type-caps` 。

### 9.5 統合アーキテクチャ詳細（要約）

統合原則:

1. `PortfolioParams` を全レイヤの単一パラメータ源泉とする
2. 最適化結果は `best_portfolio_config.toml` に集約する
3. 推定式は simulator / service 間で同一とする
4. API 戦略識別子（`portfolio_opt_pipeline` ほか）を監査ログへ記録する

主要フロー:

`portfolio_optimizer.py -> best_portfolio_config.toml -> prediction_service.py`

### 9.6 KPI と運用監査（履歴転記）

- 収益性: ROI
- 下方耐性: max drawdown
- 安定性: 週次 ROI 分散、券種別 hit rate
- 運用性: `recommended_action` / `rollback_reason` の連鎖悪化がないこと

### 9.7 M3 再検証コマンド（履歴転記）

M3 フロー（馬連系を含む執行比較。**現在の本番は 8 `BetType`**）の再検証は以下で実行する。

```bash
uv run task analysis:run-m3-flow -- --jobs 4 --trials 30
```

### 9.8 緊急ローンチ短期プロファイル（Fast Launch v1）

開発時間不足時は、検証短縮ではなくリスク制限を強化した短期プロファイルを適用する。

| 項目                            | 通常運用         | Fast Launch v1 | 意図                                     |
| ------------------------------- | ---------------- | -------------- | ---------------------------------------- |
| `thresholds`                    | `[-0.754451...]` | `[-0.78]`      | 閾値をやや厳格化しつつ母数不足を回避する |
| `min_odds/max_odds`             | `5.0 / 43.0`     | `5.0 / 43.0`   | 通常帯を維持し過剰な母数低下を防ぐ       |
| `trigger_daily_top_ratio`       | `0.05`           | `0.05`         | 日次採用率を通常運用と同等に保つ         |
| `bet_size_scale`                | `1.0`            | `0.5`          | 実効ベットサイズを半減する               |
| `daily_stop_loss_rate`          | `-1.01`          | `-0.03`        | 日次 -3% で停止する                      |
| `daily_stop_consecutive_losses` | `6`              | `6`            | 連敗停止は通常値を維持する               |
| `phase2_unlock_window_weeks`    | `8`              | `4`            | 短期判定窓へ切替する（暫定）             |
| `phase2_unlock_min_bets`        | `150`            | `120`          | 短期向けに件数条件を緩和する             |

適用ルール:

1. 本プロファイルは暫定運用専用であり、恒久設定へ直接昇格しない
2. 2週間連続で `roi_proxy_corrected < 1.00` または停止発火連続時は即ロールバックする
3. 4週判定通過後のみ通常運用条件（8週/150件）で再判定する

### 9.9 廃止した旧定数と置換先（転記）

| 旧定数名                     | 旧値                               | 置換後パラメータ                     |
| ---------------------------- | ---------------------------------- | ------------------------------------ |
| `_MIN_EXPECTED_RETURN_INDEX` | `1.05`                             | `ev_threshold_win + 1.0`             |
| `_BET_TYPE_THRESHOLD`        | `{win:1.05, show:1.03, wide:1.08}` | `ev_threshold_{win,show,wide} + 1.0` |

補足:

1. 旧定数は 2026-03 系の統合で廃止し、`PortfolioParams` へ集約済みである
2. 既存比較時は `ev_adj` と `ERI` の関係（`ERI = ev_adj + 1.0`）で読み替えること

### 9.10 判定履歴の優先ルール（転記）

本節は、過去の `No-Go` 判定（16.4/16.5）に対する後続更新を扱う。採否の現在地は最新更新を優先する。

## 10. Doctrine Integration（Plan §5.1–§5.4 / §5.14 転記）

正本計画: [`doctrine-integration-plan.md`](../history/plans/doctrine-integration/doctrine-integration-plan.md)。実装モジュール: `zone.py`・`portfolio_optimizer._doctrine_penalty`・`plackett_luce.py`（P14）。

### 10.1 ¼ Kelly 段階移行（P1・Vol.VI §03）

| Phase        | 設定                                                          | 判定                                   |
| ------------ | ------------------------------------------------------------- | -------------------------------------- |
| Shadow W1–W2 | 本番 `fixed`、Shadow `fractional_kelly`/`kelly_fraction=0.25` | Shadow ROI ±5%・DD ≤ 本番              |
| 半移行 W3    | 本番 `kelly_fraction=0.125`                                   | 4 週採用ゲート PASS                    |
| フル W4+     | `kelly_fraction=0.25`                                         | 継続 PASS。2 週 ROI<1 で Rollback 検討 |

bankroll 更新: `operations-guide.md` §4.3.1。本番 TOML: `configs/portfolio/budget_profile_5000_180000.toml`。

### 10.2 Zone Doctrine（P2）

- `rank_ratio = popularity / n_horses`（境界 A≤0.25, B≤0.60, C>0.60）
- `zone_filter_enabled=False` 既定（観測専用）。Layer1 禁止列に `rank_ratio`
- `zone_min_ev_{a,b,c}`・`zone_share_min/max` は合議確定（§10 #2）

### 10.3 signed KL × Zone 6 マス（P3）

- `signed_kl(p_pred, p_implied)`・`kl_zone_multiplier(zone, skl)`（`theta_high=0.10`, `gamma=2.0` 据置）
- **本番**: `kl_filter_enabled=true`（`best_portfolio_config.toml` — [P3 prod go](../../docs/analysis/evidence/doctrine_integration_P3_prod_go_20260527.md) 2026-05-27）。コード既定は `False`（Merge GO 後方互換）。Layer1 禁止: `signed_kl`・`kl_zone_multiplier`・`implied_prob_normalized`
- EV 調整: `ev_adj *= kl_zone_multiplier`（0 マスは NO_BET）

### 10.4 doctrine_penalty（P4）

`final_score_with_penalty = final_score - α · doctrine_penalty`

| 段階     | α    | 備考                                 |
| -------- | ---- | ------------------------------------ |
| Baseline | 0.00 | 現行 ±2%                             |
| Soft     | 0.05 | Gate 1 見送り確定（2026-05-25）      |
| Firm     | 0.10 | Gate 2 以降                          |
| Hard     | 0.20 | 上限。不通過時 Firm 復帰 or 思想改訂 |

`DOCTRINE_BOUNDS`: `w_quinella_min=0.10`・`w_trio_min=0.10`・`w_show_min=0.05`・`w_exacta_max=0.30`・`w_trifecta_max=0.30`・`w_frame_quinella_max=0.20`。Firm 以降は [`future-work-track.md`](future-work-track.md) §4.4 v2.1 二層（0.7:0.3）との整合を合議する。

### 10.5 Plackett-Luce Portfolio（P14）

- `joint_distribution_mode: "independent" | "plackett_luce"`（採用時のみ本番 TOML 反映）
- 計算時間 ≤ 現行 × 1.3。MC サンプル `plackett_luce_mc_samples`（1000–5000）
- **2026-05-27 層 B ベンチ（再計測）**: `PlackettLuceMcCache` 導入後 **0.91×** で制約 **PASS** — [benchmark](../analysis/evidence/doctrine_integration_P14_pl_shadow_benchmark_20260527.md)。検証: `uv run task analysis:p14-pl-shadow-benchmark`

### 10.6 4 層スタック × コード参照（Vol.VI 付録 A）

| 層             | モジュール / 設定                                                                                                                                  |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| ① パラメータ   | `portfolio_optimizer.py`・`artifacts/portfolio_opt/best_portfolio_config.toml`                                                                     |
| ② 賭け金       | `portfolio_simulator._compute_kelly_bet_amount`・`prediction_service._compute_bet_amount`・`bet_type_spec`（C#25）・`PortfolioParams.staking_mode` |
| ③ 券種配分     | `milp_selector`・`prediction_service._build_ticket_candidates`                                                                                     |
| ④ ガードレール | `auto_halt.py`・週次 `rollback_status` / `recommended_action`                                                                                      |

### 10.7 MILP 制約と戦術プリセットの分離原則（Plan §5.17.6.5・Vol.III §07）

PRO 1 レースの **U4 採用ラインアップ**（標準 · `focus` · `defensive`）は、v3 では **`StandardRuntimeProfile` + `TacticDelta` 正本**（`tactic_profile.py`）が数値・券種・選抜器・賭け金を解決する。`conservative` / `diversify` / `aggressive` は BT 参照用にプロファイルを温存するが **live 選択不可（422）**。**標準**（`pro_race_tactic=null`）は Delta なしで `long_horizon` MILP 正本を維持する。

| 不変要素            | 戦術プリセットとの関係                                                                          |
| ------------------- | ----------------------------------------------------------------------------------------------- |
| EV ゲート           | プリセット経由では変更不可（Optuna penalty で別軸）                                             |
| ¼ Kelly             | Doctrine 目標 `kelly_fraction = 0.25`（W4+・§10.1）。**現行本番**は半移行 `0.125`（P1 ⅛ Kelly） |
| ガードレール        | ④ 層。プリセットは触れない                                                                      |
| Layer1 純粋契約     | 予測実行時パラメータのみ。学習行列は不変                                                        |
| ポートフォリオ MILP | **標準**（`pro_race_tactic=null`）= `long_horizon` MILP 正本                                    |
| 単体レース最適化    | **`focus` / `defensive` 指定時**のみ `single_race_opt` に内部切替（U4 本線）                    |

**v3 選抜器（2026-06-03 · O1）**: BT 参照用 `conservative` / `diversify` / `aggressive` = `greedy_marginal`。**利益最大**（`focus` → 実行 `gamble_v1`）= `milp`（失敗時 greedy フォールバック）。OOF BT（層 O）は `portfolio_params_for_preset_milp` が Delta 解決後の `selector_mode` を写す。**分散のカバー通過は OFF**（多点数は §B 選抜のみ）。

**U4 本線（2026-06）**: live UI/API は `null` · `focus` · `defensive` のみ。`conservative` / `diversify` / `aggressive` は **422**（`U4_OFFLINE_PRO_TACTICS`）。v2 snapshot の `aggressive` は表示上「勝負（旧:積極）」→ `focus` に正規化。

**禁止**: 戦術プリセット選択を Optuna 探索の自由パラメータとみなすこと。プリセットは制約条件のセットである（Plan §3.1 #19）。

**StandardRuntimeProfile + TacticDelta v3（正本）**: `tactic_profile.py` · `tactic_race_selector.py` · `tactic_stake_policy.py` · `bet_type_budget_caps.py`。新予測は `tactic_profile_version=v3` を snapshot に付与。legacy 参考プリセット API は **2026-06-08 削除**（[`tactic_preset_v3_operator_prod_activation_20260608.md`](../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md)）。

**OOF バックテスト再生成（2026-05-30）**:

```bash
uv run task analysis:build-preset-backtest-milp
# 出力: artifacts/monitoring/preset_backtest_milp.json
# conservative/diversify/aggressive=greedy_marginal, gamble/focus=milp（Delta.selector_mode 写し）
# legacy 全 MILP 比較: scripts/build_preset_backtest_milp.py --force-milp
```

証跡: [`tactic_preset_redesign_oof_20260530.md`](../analysis/evidence/tactic_preset_redesign_oof_20260530.md)。artifact `note` に `selector_per_tactic=true` を記録する。

**検証層（Plan §4.7.1・§10 #24 可決 2026-05-28）**:

| 層    | 用途                                               | データ                                                                                                                                               |
| ----- | -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| **O** | OOF 戦術比較（legacy 4 キー + U4）· UI-19 連敗暫定 | `preset_backtest_milp.json` — **係数決定に使わない**                                                                                                 |
| **C** | §4.27 係数 v1 凍結の正本                           | `race_date >= T_preset`（**2026-05-28**）の本番 `portfolio_bets` — [T_preset](../analysis/evidence/doctrine_integration_preset_T_preset_20260528.md) |
| **A** | Gate・採用ゲート                                   | カレンダー新週 forward — 層 C の**代替不可**（#22）                                                                                                  |

層 C の数値凍結は C-2/C-3（本番 n_bets 閾値）充足後の合議とする（[S10-24 minutes](../analysis/evidence/doctrine_integration_s10_24_preset_layer_c_council_minutes_20260528.md)）。

### 10.8 八券種の掛け金設計（Plan §5.1.5 / R#21 · Vol.III §08 · v2.8 同期）

**2026-06-01 追記**: Doctrine Vol.III §08「八券種の掛け金設計」を正本化した。**「何を買うか」（Portfolio / EV ゲート）と「いくら・何点で買うか」（Stake + Kelly）は独立した問い**である。

#### 10.8.1 核心恒等式とコード対応

| Doctrine 概念（§08）         | Vanguard 具現                                                         | 優先順位                                                                        |
| ---------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| 配分総額 = 点数 × 1 点あたり | MILP `stake`（券種合計）・`stake_per_combination`（組合せ単位）       | **Kelly 出力が doctrine 指針を上書**                                            |
| 的中時回収密度               | `ticket_slot_jpy`・`kelly_max_bet_per_ticket`・PAT 手順行の 1 点金額  | 同上                                                                            |
| 予算 × 倍率 × 点数           | オッズ確認 → EV ゲート → Kelly が 1 レース上限を決定                  | 順序固定                                                                        |
| EV 設計 vs 資金管理          | ③ 券種配分（MILP 選抜）⊥ ② 賭け金（`compute_fractional_kelly_stake`） | §10.6 4 層スタックと同型                                                        |
| 券種別少点厚張り／多点薄張り | `bet_type_spec`（§10.8.2）+ `TacticProfile` + `tactic_stake_policy`   | **実装済** · **2026-06-02 Prod GO**（案 C · env `SPEC=1` + `BUDGET_NEUTRAL=1`） |

§08 の典型点数・1 点あたり感は **思想指針**として読み、コード定数にはしない（Plan §11.6）。

#### 10.8.2 BetTypeSpec — 券種別相対1点掛け金（C#25 可決 · 2026-06-01）

**Status**: **Spec 正本確定** · **実装済** · **2026-06-02 Prod GO**（案 C · env ON）。正本横断: [`system-design.md`](system-design.md) §5.3 · [合議 2026-06-12](../analysis/evidence/p0_b2_b3_council_decisions_20260612.md)。

**合議**: 案 A 可決（2026-06-01）— [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md) · 案 C 層 B PASS → Prod GO（2026-06-02）— [GO minutes](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md) · Plan §5.1.6

Vol.III §08 の「複勝/ワイドは少点厚張り・三連系は多点薄張り」を **② 賭け金計算層** に機械可読化する横断正本である。`TacticProfile.bet_type_weights`（③ 券種予算配分）や MILP `w_*` とは **別名前空間** — 混同禁止。

##### 10.8.2.1 責務と非責務

| 区分         | 内容                                                         |
| ------------ | ------------------------------------------------------------ |
| **担う**     | 8 券種 × `stake_unit_multiplier`（**相対比のみ**）の正本化   |
| **担う**     | Kelly / `fixed_bet_amount` 出力への形状付与（100 円丸め前）  |
| **担わない** | 典型点数・点数帯の定数化（§08 思想指針 · Plan §11.6）        |
| **担わない** | 戦術プリセット別 multiplier（C#23 — 券種本性は preset 不変） |
| **担わない** | 「最大 N 券種」独立制約（§10.8.5）                           |
| **担わない** | 絶対額の正本（Kelly / `fixed_bet_amount` が優先）            |

##### 10.8.2.2 正本モジュールと API（設計契約）

配置: `src/vanguard/analysis/bet_type_spec.py`（純粋関数・副作用なし）。

```python
from typing import Final

BetTypeKey = str  # api-and-data-contract §5.3.1 の 8 値と一致

STAKE_UNIT_MULTIPLIER_V1: Final[dict[BetTypeKey, float]] = {
    "win": 1.5,
    "show": 1.75,
    "frame_quinella": 1.25,
    "quinella": 1.25,
    "wide": 1.75,
    "exacta": 1.5,
    "trio": 1.0,
    "trifecta": 1.0,
}

MIN_STAKE_JPY: Final[int] = 100  # JRA 最小購入単位・既存 milp_min_spend と整合


def stake_unit_multiplier(bet_type: BetTypeKey) -> float:
    """v1 暫定正本。未知券種は ValueError（サイレント 1.0 禁止）。"""


def apply_stake_unit_multiplier(
    base_jpy: int,
    bet_type: BetTypeKey,
    *,
    min_stake_jpy: int = MIN_STAKE_JPY,
) -> int:
    """base_jpy * multiplier を 100 円単位に丸め、min_stake_jpy 以上に clamp する。"""
```

**v1.1 multiplier 正本**（2026-06-02 合議案 B 可決 · 三連単 = 1.0 基準）:

| `bet_type`       | 券種   | v1.1 multiplier | 志向（§08）    |
| ---------------- | ------ | --------------- | -------------- |
| `win`            | 単勝   | 1.5             | 中厚（緩和）   |
| `show`           | 複勝   | 1.75            | 少点厚張り     |
| `frame_quinella` | 枠連   | 1.25            | 中             |
| `quinella`       | 馬連   | 1.25            | 中             |
| `wide`           | ワイド | 1.75            | 少点厚張り     |
| `exacta`         | 馬単   | 1.5             | 中厚（緩和）   |
| `trio`           | 三連複 | 1.0             | 多点薄張り基準 |
| `trifecta`       | 三連単 | 1.0             | 多点薄張り基準 |

**v1（参考・層 B FAIL）**: win 2.5 / show 3.0 / wide 3.0 等 — [v1 層 B evidence](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_20260602.md)。

**改定**: 数値変更は **四半期合議**または **層 B 再 replay 付き合議**のみ。v1.1 再 replay は **FAIL** — [v1.1 層 B](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md) · [議事録](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_v1_1_council_minutes_20260602.md)。Optuna 自動探索は本期禁止。

##### 10.8.2.3 適用パイプライン（順序固定）

フラグ `VANGUARD_BET_TYPE_SPEC=1` **かつ** `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`（**Prod GO · 案 C**）のとき multiplier + 予算中立化を適用する。OFF 時は現行挙動（券種非依存 `fixed_bet_amount`）を維持 — 後方互換。`.env.example` / `.env.production.example` は **1/1** · compose `${…:-0}` は env 未設定時 OFF。

```
① Kelly / MILP     → baseline bet_amount（OFF 相当）
② [BetTypeSpec]    → shaped = multiplier(base, bet_type)  # フラグ ON 時のみ
②-C [案 C 任意]    → neutral: Σ shaped を Σ baseline に再スケール  # BUDGET_NEUTRAL=1
③ tactic_stake     → apply_tactic_stake_policy(..., B_disp cap)  # 順序変更禁止
④ grade_special / 日次・auto_halt guardrail
```

配線先（**配線済** · 2026-06-02）:

| 呼び出し元    | 関数                                                        | 備考                  |
| ------------- | ----------------------------------------------------------- | --------------------- |
| 本番 API      | `prediction_service._compute_bet_amount(..., bet_type=...)` | PAT `amount_jpy` の源 |
| バックテスト  | `portfolio_simulator._compute_kelly_bet_amount` 相当経路    | 層 B replay 正本      |
| MILP / 貪欲後 | `apply_bet_type_spec_race_stake_profile`（2026-06-02 配線） | 層 B replay 正本      |

**Kelly 優先契約**: multiplier は **形状**のみ。`base_jpy` が 0 または NO_BET のとき multiplier は呼ばない。

##### 10.8.2.4 他モジュールとの境界

| モジュール                       | 軸                                 | BetTypeSpec との関係                   |
| -------------------------------- | ---------------------------------- | -------------------------------------- |
| `TacticProfile.bet_type_weights` | ③ 券種予算配分（何を買うか）       | **独立** — w\_\* は EV/MILP 側         |
| `tactic_stake_policy`            | ② 後段 cap（B_disp）               | **後段** — multiplier 適用後に必ず通す |
| `ticket_slot_jpy`                | 戦術別 1 点上限                    | **独立** — preset 差はここで表現       |
| `milp_min_spend_jpy_by_bet_type` | 券種合計下限（show/wide 200 円等） | **下位 clamp** — multiplier 後も尊重   |
| `bet_type_budget_caps`           | 券種別予算 cap                     | **独立** — ③ 層                        |

##### 10.8.2.5 配線状態（2026-06-12 更新）

`bet_type_spec.py` と `prediction_service._compute_bet_amount(..., bet_type=...)` · `portfolio_simulator._select_tickets` · `milp_selector._apply_bet_type_spec_to_milp_result` へ **配線済**。現行正本は **Prod GO**（`SPEC=1` + `BUDGET_NEUTRAL=1`）— [prod GO](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) · [合議](../analysis/evidence/p0_b2_b3_council_decisions_20260612.md)。

**層 B 履歴**: v1 **FAIL** — [v1](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_20260602.md)。v1.1 **FAIL** — [v1.1](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md)。**案 C（予算中立）PASS** — [option C layer B](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)。**採用経路**: SPEC=1 + BUDGET_NEUTRAL=1 — [option C minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md)。v1.1 のみ（NEUTRAL=0）は **否決**。

##### 10.8.2.6 案 C — 予算中立化（Budget Neutral · 2026-06-02 設計）

**Status**: **層 B PASS**（2026-06-02）— 設計 [option C design](../analysis/evidence/doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md) · 証跡 [option C layer B](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)。

| 項目     | 内容                                                                                          |
| -------- | --------------------------------------------------------------------------------------------- |
| 目的     | multiplier で券種間 **形状** を変えつつ、レース **Σbet を OFF 合計に固定** し DD 膨張を抑える |
| API      | `apply_bet_type_spec_race_stake_profile(tickets, ...)`                                        |
| 有効化   | `VANGUARD_BET_TYPE_SPEC=1` **かつ** `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`                 |
| `ev_adj` | **変更しない**（選抜は従来どおり。円配分のみ後段で調整）                                      |
| 非目標   | API 単券 `amount_jpy` の横断中立化（Phase 2）                                                 |

**中立化後の性質**: 同一レースで `Σ bet_amount_on = Σ bet_amount_off`。券種間比率は shaped stake に比例。的中・損失の **円建てスケール** は OFF と同オーダーだが、**券種配分が変わるため ROI は一致しない**。

**層 B（案 C）**: 上記 2 フラグ ON で `analysis:bet-type-spec-layer-b` を再実行し、§10.8.3 ゲートで PASS/FAIL を判定する。

#### 10.8.3 検証・本番投入・ロールバック（C#25）

| 段階    | ゲート                  | 条件                                                                                                                                                 | 証跡命名                                                                                                                                                                |
| ------- | ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 単体    | —                       | `bet_type_spec.py` 8 券種 × 丸め/clamp                                                                                                               | `tests/unit/test_bet_type_spec.py`                                                                                                                                      |
| 層 B    | **必須**（Gate 1 不要） | 層 B+ replay で ROI ±5% 以内・`max_drawdown` 非悪化 vs baseline（フラグ OFF 比）                                                                     | `doctrine_integration_bet_type_spec_layer_b_<yyyymmdd>.md`                                                                                                              |
| staging | **推奨**（Prod GO 後）  | 新規 env / 再 ON 時 — `SPEC=1` + `BUDGET_NEUTRAL=1` · `app:verify-bet-type-spec-staging`                                                             | [staging](../analysis/evidence/doctrine_integration_bet_type_spec_staging_20260602.md) · [合議 2026-06-12](../analysis/evidence/p0_b2_b3_council_decisions_20260612.md) |
| prod    | P1 系と同型             | 三者合議 + NAS `.env`（`SPEC=1` + `NEUTRAL=1`）— [GO pack](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_council_pack_20260602.md) | [prod GO](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md)                                                                                  |

**ロールバック**: `VANGUARD_BET_TYPE_SPEC=0`（または env 削除）で即時 OFF — Kelly 出力のみに復帰。TOML の `kelly_fraction` 等は触らない。

**採用ゲート**: 層 B では §10.1 の週次三定数（`roi_proxy_corrected` / `max_drawdown` / `n_bets`）に加え、**baseline 対比**で ROI 悪化 ≤5%・DD 非悪化を確認する。不通過時は multiplier 改定合議または OFF 維持。

運用手順の正本: [`operations-guide.md`](../guide/operations-guide.md) §4.3.5。

#### 10.8.4 券種数は副産物（§08 補論）

「1 レース 2〜3 券種に絞れ」は**制約の誤配置**である。採用券種数は **EV ゲート × Kelly** の副産物とし、独立「最大 N 券種」ルールは**導入しない**（Plan §6.3 · [`glossary.md`](glossary.md)「券種数は副産物」）。
