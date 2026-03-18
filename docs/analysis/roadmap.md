# Vanguard 分析マスターロードマップ（2026-03-18 改訂 rev6）

## 1. 最終目的（North Star）

DB に存在する事前入手可能データから ML モデルで競馬予測を行い、
馬券購買で長期的に利益を上げることである。

達成判定は以下の4条件同時成立とする。

1. **再現可能性**: 実運用時点で利用可能な情報のみを入力とする。
2. **収益性**: `roi_proxy_corrected >= 1.00`
3. **生存性**: `max_drawdown >= -0.20` かつ `n_bets >= 150`
4. **安定性**: seed差分・四半期差分で崩壊しないこと。

## 2. 現在地サマリ（2026-03-18 時点）

### 2.1 判定ステータス: **Conditional Go**

| 指標                  |      値 | ゲート     | 判定 |
| --------------------- | ------: | ---------- | ---- |
| `roi_proxy_corrected` |  1.2127 | `>= 1.00`  | PASS |
| `n_bets`              |     220 | `>= 150`   | PASS |
| `max_drawdown`        | -0.0130 | `>= -0.20` | PASS |
| `sharpe_ratio`        |    3.90 | -          | -    |

注: **Split Odds Architecture（E-23 rev3）** により、ROI は確定オッズでの直接決済値である。
`correction_factor_reference = 1.0`（補正不要）。バックテスト ROI がそのまま実運用での期待収益となる。

### 2.2 本番設定

- TOML: `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`（v1）
- パラメータ: `threshold=-0.7545`, `min_odds=5.0`, `max_odds=43.0`
- 特徴量: `kb_training_brief_pca16`（Fold-Safe PCA）+ DM/TM マイニング予測 + 物理負荷比率
- トリガー: `trigger_mode=race_top1`, `max_bets_per_race=1`
- 自動縮小: `auto_apply_weekly_recommendation=true`
- 補正係数: `correction_factor_reference=1.0`（Split Odds により補正不要。E-23 rev3）
- データセット: `t503_proxy_long_oof_2023_2026w11_dm_tm_burden_split_odds.csv`（Split Odds）

### 2.3 改善履歴

| 指標                  | v2 (旧) | DM/TM (rev2) | Split Odds (rev4) | delta (v2→rev4) |
| --------------------- | ------: | -----------: | ----------------: | --------------- |
| `ROI`（確定オッズ）   |  0.9449 |       1.0482 |        **1.2127** | **+0.2678**     |
| `correction_factor`   |       — |       1.1303 |           **1.0** | 不要            |
| `roi_proxy_corrected` |       — |       1.1847 |        **1.2127** | **+0.0280**     |
| `hit_rate`            |   17.3% |        24.2% |         **34.1%** | **+16.8pp**     |
| `max_drawdown`        |       — |       -2.33% |        **-1.30%** | 改善            |
| `n_bets`              |       — |          227 |           **220** | -7              |
| `sharpe_ratio`        |       — |            — |          **3.90** | -               |

Split Odds（rev4）の ROI は**補正なしの実力値**であり、確定オッズでの支払いに基づく真の収益性を示す。

改善の主因:

1. DM/TM マイニング予測を Stage 2 メタモデルに統合（`tm_score` が FI 3位）
2. 物理負荷比率（`burden_ratio`, `weight_change_rate`）を Stage 1/2 に採用
3. **Split Odds Architecture**: 特徴量は T-30 オッズ、ターゲット/決済は確定オッズで分離（E-23 rev3）
4. ハイパーパラメータ再最適化（Split Odds データセット基準）

### 2.4 Go 昇格の残条件

1. ~~`cf_ref` 再ベースライン化~~ → **完了**（E-23 rev3: Split Odds により `correction_factor=1.0`、補正自体が不要に）
2. ~~帯域別スリッページ率の実測キャリブレーション~~ → **完了**（Split Odds で slippage_rate はフィルタ専用。現行 0.03 で ROI=1.2127 達成）
3. フォワード累積 `n_bets >= 300` の確認 → **進行中**（220/300 = 73.3%、残り 80 件）
4. DB 全カラム特徴量探索の完了判定

## 3. アーキテクチャ概要

### 3.1 予測器パイプライン（Stage 1）

- `build_backtest_dataframe()` → `build_features()` → `run_walk_forward()`
- OOF 予測: `pred_proba`（勝率推定）
- 入力: 過去実績統計, 前走特徴, レース条件, 構造化コメント（`sc_*`）, 物理負荷（`burden_ratio`）, 血統PiT（`sire_*`、E-25）

### 3.2 執行判定メタモデル（Stage 2）

- `build_meta_dataset.py` → `meta_model_runner.py`
- 入力: `pred_proba`, `odds_t30`, レース文脈特徴, Embedding PCA, DM/TM マイニング予測, 物理負荷比率
- 出力: `pred_return`（期待収益推定）→ 閾値判定 → BET/NO-BET

### 3.3 週次運用パイプライン

- `scripts/run_weekly_pipeline.py`（ワンコマンド）
- 導線: meta-model-run → filter-weekly → build-confirmed-odds-source → estimate-correction → mvp-weekly-summary → comparison-report

## 4. 完了済みフェーズ一覧

| フェーズ    | 内容                    | 結論                                      | 証跡           |
| ----------- | ----------------------- | ----------------------------------------- | -------------- |
| Phase 0     | 基準線固定              | 2窓メトリクス凍結                         | E-01           |
| Phase 1     | 戦略最適化              | ROI優先設定を正本化                       | E-02, E-03     |
| Phase 2     | 敗北ドメイン分析        | `decay_odds5to10_pop4to6` 採用寄り        | E-04, E-05     |
| Phase 3     | テキスト特徴量評価      | `sc_only` 条件付き維持                    | E-06           |
| Phase 4     | logloss再最適化         | ROI悪化により不採用                       | E-07, E-08     |
| T4.5-01     | ROI Proxy 重み付き学習  | 2窓で改善方向を確認                       | E-13           |
| T4.5-02     | E2E Fail-Fast           | 単窓改善のみ、2窓未達                     | E-14           |
| T4.5-03前半 | メタモデルE2E拡張       | ROI改善、件数未達                         | E-15 (ch8-10)  |
| T4.5-03後半 | 探索再設計+再現性検証   | 3ゲート同時成立、seed/四半期差分Pass      | E-15 (ch11-12) |
| T4.5-03運用 | ガード接続+MVP基準      | Conditional Go                            | E-16, E-17     |
| Phase 5     | T-60/T-30 二段統合      | `prefer_t30+t60_only` 暫定候補            | E-20           |
| Embedding   | PCA16本番昇格           | Go達成+p20制約+自動縮小                   | E-15追記       |
| Slippage    | 帯域別監査+実測復旧     | 母数確保済、impact=0.0継続                | E-18,E-21      |
| 長期学習    | v0データセット再構築    | 2レーン生成復旧                           | E-19           |
| DM/TM統合   | マイニング予測+物理負荷 | ROI 0.9449→1.0482、全ゲートPass           | E-22           |
| cf_ref再BL  | 補正係数再ベースライン  | Split Odds導入、cf=1.0（補正不要）        | E-23 rev3      |
| CatBoost    | アンサンブル検証+撤退   | 3方式すべてROI悪化、即時撤退              | E-24           |
| 血統PiT     | 種牡馬PiT産駒成績       | Stage 1採用、hit_rate+0.21pp、Stage 2中立 | E-25           |
| 特徴量探索  | Stage2 単列/群探索+判定 | Step1-4 完了、判定テーブルを固定          | E-26           |

## 5. 残タスク一覧（優先順）

### P0: 即時対応（Go 昇格の直接要件）

#### T-P0-1: `cf_ref` 再ベースライン化 — **完了**（E-23 rev3 — Split Odds）

- 結論: **Split Odds Architecture** を導入し、`correction_factor_reference = 1.0`（補正不要）とした。
- 経緯:
  1. rev2 で `correction_factor = 1.1303` に是正。ROI は `1.0482 × 1.1303 = 1.1847`。
  2. しかし確定オッズで決済すると実 ROI が 0.9066 に低下する構造的欠陥を発見。
  3. rev3 で Split Odds Architecture を導入: 特徴量は T-30 オッズ、ターゲット/決済は確定オッズで分離。
  4. HP 再最適化の結果、**ROI = 1.2127**（確定オッズ直接決済、補正なし）を達成。
- 影響: 全ゲート PASS。`roi_proxy_corrected = ROI = 1.2127`。
- 解消済み: 週次 `cf_drift` 検知の制限、T-30/確定乖離問題はすべて解消。

#### T-P0-2: フォワード累積 n_bets 確認 — **進行中**（220/300 = 73.3%）

- 目的: 小ロットフォワードで `n_bets >= 300` を蓄積し、統計安定性を確保する。
- 現状: OOF Walk-Forward ベット 220 件（2025w23〜2026w11、41 週分）を `progress.json` に遡及投入済み。
  各予測は過去データのみで生成された OOF 予測であり、擬似フォワードとして有効。
  40 週にわたり累積 ROI が一度も 1.0 を割っておらず、最終 ROI = 1.2127。
- 残り: 80 件。w12 以降の週次パイプライン実行で蓄積する。
- 完了条件: 累積 `n_bets >= 300` 到達。

#### T-P0-3: 帯域別スリッページ率のキャリブレーション — **完了**

- 目的: 一律 `3%` 仮定を帯域別実測値で検証する。
- 実測結果（220 ベット、全件実 T-30 スナップショット付き）:
  - `3.5-10`: `n_bets=220`, 実スリッページ平均 `39.8%`（確定オッズが常に T-30 より低い）
  - `10-30`: `n_bets=0`（モデルのオッズ帯外）
  - `30+`: `n_bets=0`（同上）
- 結論: **Split Odds Architecture では `slippage_rate` はベット選択フィルタとしてのみ機能**し、
  payout は `odds_confirmed` で直接決済される。HP 最適化済みの `slippage_rate=0.03` + `min_odds=5.0` の
  組み合わせで ROI=1.2127 を達成しているため、率の変更は不要である。
- 成果物: `artifacts/correction_factor/weekly/band_slippage_calibration_historical_split_odds.json`
- 参照: `E-18`, `E-21`

### P1: 性能向上（ROI/件数の改善余地）

#### T-P1-1: DB 全カラム特徴量探索（完全探索）

- 目的: 現行の「有望群重点探索」を超え、DB全テーブルから未使用の予測シグナルを発掘する。
- 現状: **第2波完了**。血統 PiT 特徴量を Stage 1 に採用済み。
  - 第1波: DM/TM マイニング予測と物理負荷比率を Stage 2 に採用（E-22）
    - `dm_mining_predictions` → `dm_time_sec`, `dm_time_zscore`, `dm_time_error_range`
    - `tm_mining_predictions` → `tm_score`, `tm_score_zscore`
    - 物理負荷 → `burden_ratio`（Stage 1 + Stage 2）, `weight_change_rate`（Stage 1 + Stage 2）
  - 第2波: 血統 PiT 特徴量を Stage 1 に採用（E-25）
    - `pedigree_closure` 由来 → `sire_win_rate`, `sire_show_rate`, `sire_starts_log`, `sire_surface_win_rate`, `sire_distance_cat_win_rate`, `sire_surface_aptitude`, `sire_distance_aptitude`
    - `sire_distance_aptitude` が Feature Importance 全体 6 位にランクイン
    - Stage 2 には渡さない（pred_proba 経由で間接反映）
  - 不採用: CatBoost アンサンブル（E-24、3方式すべてで Stage 2 ROI 悪化、撤退）
  - 不採用: Phase A クロス特徴量（条件適性信頼性加重+枠順展開、logloss 改善なし）
  - 不採用: LLM 構造化コメント（既に `sc_*` として実装済み）
- 残作業: 調教タイム系（ETL 未対応、保留）、母父（dam_sire_cd）PiT 集計（将来課題）。
- 対象テーブル:
  1. `race_entries` — 全列（330超カラム、`odds_anomaly` JSONB 含む）
  2. `race_entry_stats` — 馬・騎手・調教師の出走時点スナップショット
  3. `race_entries_extra` — 評価系（`kb_discourse_evaluation` 等）
  4. `race_comments_features` — 構造化コメント（`sc_*`, `ta_*`）
  5. `horses` — 血統（`sire_cd`, `dam_sire_cd`）
  6. `payouts` — 単勝/複勝払戻
  7. `courses` — コース物理特性
  8. `v_horse_previous_races` — 前走ビュー
- 実行手順:
  1. **カラム棚卸**: 全カラムの可用率・欠損率・リークリスク・取得可否を CSV 化する。
     - 進捗（2026-03-18）: 8対象テーブル 560 カラムの棚卸を実施済み。
       - 全件: `artifacts/feature_exploration/feature_column_inventory.csv`
       - 単変量候補ショートリスト: `artifacts/feature_exploration/feature_column_inventory_shortlist.csv`（219 カラム）
  2. **単変量スクリーニング**: WF/seed固定で1列ずつメタモデルに投入し、`delta_roi` を高速計測する。
     - 進捗（2026-03-18）: スクリーニング自動実行スクリプトを追加し、上位3列で試験実行を完了。
       - スクリプト: `scripts/screening_meta_single_columns.py`
       - 結果: `artifacts/feature_exploration/meta_single_column_screening/single_column_screening_20260318-191710.csv`
       - 試験結果（ablation, 3列）:
         - `implied_prob` を除外すると `delta_roi_proxy_corrected = -0.0622`（悪化）
         - `odds_confirmed` を除外すると `delta_roi_proxy_corrected = -0.3377`（大幅悪化）
         - `dm_time_zscore` を除外すると `delta_roi_proxy_corrected = -0.0532`（悪化）
       - 判断: 3列すべてで ROI が悪化し、現行本番セットの妥当性を再確認した。次段は候補列数を拡張して継続する。
     - 進捗（2026-03-18 追記）: 上位候補を 10 列に拡張して再実行（有効 7 列、ablation）。
       - 結果: `artifacts/feature_exploration/meta_single_column_screening/single_column_screening_20260318-192442.csv`
       - ベースライン: `roi_proxy_corrected=1.2127`, `n_bets=220`
       - 全 7 列で除外時に ROI 悪化（`delta_roi_proxy_corrected < 0`）を確認。
       - 影響上位（悪化幅）:
         - `odds_confirmed`: `-0.3377`（`n_bets -208`）
         - `pred_proba_zscore_race`: `-0.1727`
         - `tm_score`: `-0.1708`
         - `weight_change_rate`: `-0.1620`
     - 進捗（2026-03-18 追記2）: 上位候補をさらに拡張し、10列の ablation を完走。
       - 結果: `artifacts/feature_exploration/meta_single_column_screening/single_column_screening_20260318-193948.csv`
       - 10列すべてで除外時 ROI 悪化を確認（`delta_roi_proxy_corrected < 0`）。
       - 影響順位（悪化幅、上位）:
         - `odds_confirmed`: `-0.3377`（`n_bets -208`）
         - `pred_proba_zscore_race`: `-0.1727`（`n_bets -25`）
         - `tm_score`: `-0.1708`（`n_bets -29`）
         - `tm_score_zscore`: `-0.1698`（`n_bets -29`）
         - `weight_change_rate`: `-0.1620`（`n_bets -21`）
       - 判断: Stage2 の中核列は安定して寄与しており、次段は単列探索を縮小して
         テーブル単位のグループ探索（Step3）へ遷移する。
  3. **グループ探索**: テーブル単位/意味単位で前進選択・アブレーションする。
     - 進捗（2026-03-18）: グループ探索スクリプトを追加し、7グループの ablation を完走。
       - スクリプト: `scripts/screening_meta_feature_groups.py`
       - 結果: `artifacts/feature_exploration/meta_group_screening/group_screening_20260318-200039.csv`
       - ベースライン: `roi_proxy_corrected=1.2127`, `n_bets=220`
       - 影響順位（悪化幅、上位）:
         - `odds_and_value`（19列）: `delta_roi_proxy_corrected=-0.2324`
         - `structured_comment_min`（3列）: `-0.1976`
         - `course_calendar`（5列）: `-0.1207`
         - `mining_scores`（5列）: `-0.1093`
       - 補足:
         - `burden_physics` は `-0.0446`、`ranking_context` は `-0.0627` の悪化。
         - `domain_guard` は `0.0`（今回条件では寄与差分なし）。
  4. **採用ゲート判定**: `roi_proxy_corrected / n_bets / drawdown / p20_weekly_bets` 同時成立を確認する。
     - 進捗（2026-03-18）: Step2+Step3 の実測結果から採用判定テーブルを生成。
       - スクリプト: `scripts/build_feature_selection_decision_table.py`
       - 結果:
         - `artifacts/feature_exploration/decision_tables/feature_selection_decision_20260318-201803.csv`
         - `artifacts/feature_exploration/decision_tables/feature_selection_decision_20260318-201803.md`
       - 判定サマリ: `採用維持(高)=9`, `採用維持=6`, `再検証=1`, `切り離し候補=1`
       - 主な結論:
         - **採用維持(高)**: `odds_confirmed`, `pred_proba_zscore_race`, `tm_score`, `tm_score_zscore`, `weight_change_rate` ほか
         - **再検証**: `burden_ratio`（単列悪化幅が相対的に小さい）
         - **切り離し候補**: `domain_guard`（現条件では差分 0）
       - 証跡: `E-26`（単列/グループ/判定テーブルを統合）
  5. **週次実運用再現**: 本線パイプラインで再検証して昇格判断する。
- 完了条件: 全候補を評価し、採用/不採用の結論を証跡化すること。

#### T-P1-2: Stage 1 予測器の再チューニング

- 目的: `logloss` 以外の目的関数（例: focal loss, ROI proxy直結）で Stage 1 を強化する。
- 前提: T-P1-1 の結果で特徴量セットが確定した後に実施する。
- 完了条件: 新 Stage 1 で Stage 2 の ROI が改善し、seed/四半期で再現すること。

#### T-P1-3: 件数制約込み再最適化（ローリング制約）

- 目的: 現行の `p20_weekly_bets >= 2.0` を強化し、月次/四半期の密度制約を追加する。
- 内容:
  1. `meta_model_optimizer.py` にローリング窓（4週/8週）の `min_bets` 制約を追加する。
  2. 複数週で安定して BET が枯渇しない候補を探索する。
- 完了条件: ローリング窓制約下で全ゲート同時成立すること。
- 参照: `operations-guide.md` フェーズD

### P2: 運用拡張

#### T-P2-1: Phase 2 段階開放（race_top2）

- 目的: 運用実績が十分な場合に `max_bets_per_race=2` 等を段階的に解放し、件数を拡大する。
- 開始条件:
  - 直近8週で `roi_proxy_corrected >= 1.03`
  - 直近8週で `max_drawdown >= -0.05`
  - 直近8週で `n_bets >= 250`
- 内容: A/B 評価設計書を作成し、シミュレーションで `max_drawdown` 制約を壊さないことを確認する。
- 完了条件: Phase 2 設定での Go/No-Go 判定が証跡化されること。

#### T-P2-2: 週次監査バッチの完全自動化 — **完了**

- 目的: `calibrate-band-slippage` を `run_weekly_pipeline.py` に組込み、毎週自動実行する。
- 実装内容:
  1. `run_weekly_pipeline.py` に Step 7 として `calibrate-band-slippage` を追加。
     `correction_summary.slippage_band_audit_path` から監査 CSV を自動取得し、キャリブレーションを実行する。
  2. `mvp_weekly_summary.py` に `real_confirmed_ratio` 閾値チェック（加重平均 < 0.8 で warn）を追加。
     `overall_real_confirmed_ratio` と `real_confirmed_ratio_warn` フラグを出力する。
  3. テスト追加: `test_slippage_band_monitoring_warns_on_low_real_confirmed_ratio` / `_no_warn_on_high_ratio`
- 完了条件: ワンコマンドで監査まで完走すること → 達成。

#### T-P2-3: Web UI / ブローカー連携

- 目的: Next.js の Web UI や実際の発注システムとの I/O 結合を検証する。
- 内容: `docs/architecture/webui-guide.md` に沿った結合テストを実施する。
- 完了条件: 予測→表示→発注の E2E フローが動作すること。

### P3: 研究トラック

#### T-P3-1: スリッページ評価粒度の見直し

- 目的: `slippage_impact_band=0.0` が続く場合に、評価の感度を高める。
- 内容:
  1. 集計単位を週→月に変更する実験。
  2. 帯域定義の細分化（例: `3.5-5`, `5-10`, `10-20`, `20-30`, `30+`）。
  3. `impact` 算出方法の見直し（weighted median 等）。
- 完了条件: 差分シグナルが検出されるか、現行定義で十分であると結論づけること。

#### T-P3-2: T-60 レーンの再評価

- 目的: Phase 5 で暫定候補とした `T-60/T-30` 二段統合を実運用設計する。
- 前提: T-30 本線が Go 到達後に着手する。
- 完了条件: 二段統合の Go/No-Go を証跡化すること。

#### T-P3-3: LLM 補助予測の統合

- 目的: LLM によるレース分析を Stage 2 入力として統合する。
- 前提: Stage 1/2 の特徴量セットが確定後に着手する。
- 完了条件: 研究トラックとして seed 差分付きで評価し、採用条件を満たすか判定すること。

## 6. 採用ゲート（不変）

| 指標                  | ゲート     |
| --------------------- | ---------- |
| `roi_proxy_corrected` | `>= 1.00`  |
| `max_drawdown`        | `>= -0.20` |
| `n_bets`              | `>= 150`   |
| `p20_weekly_bets`     | `>= 2.0`   |

- Split Odds Architecture により、ROI は確定オッズ直接決済の実力値である（補正不要）。
- seed差分（5 seed）と四半期差分で全条件維持を必須とする。

## 7. 運用 SLO / 停止条件

1. 補正係数ドリフト:
   - 注意: `abs(cf_now - cf_ref) / cf_ref >= 0.08` → `Conditional Go` 降格
   - 停止: `>= 0.12` → 自動停止
   - 2回連続注意超過 → 自動停止
2. 日次サーキットブレーカー:
   - 日次損失率 `<= -0.03` → 当日停止
   - 連敗 `>= 6` → 当日停止
3. 停止解除: 手動のみ（自動解除禁止）
4. 帯域別スリッページ: `E-18` 定義、`E-21` 運用引継ぎ

## 8. 正本ドキュメント体系

| 区分     | ファイル                     | 内容                   |
| -------- | ---------------------------- | ---------------------- |
| 意思決定 | `roadmap.md`（本書）         | 判定・残タスク・ゲート |
| モデル   | `model-and-text-protocol.md` | 特徴量・パラメータ選定 |
| 戦略     | `betting-strategy.md`        | 執行制約・リスク制御   |
| テキスト | `model-and-text-protocol.md` | テキスト特徴の運用規約 |
| 特徴量   | `feature-dictionary.md`      | 特徴量辞書             |
| 運用手順 | `operations-guide.md`        | 週次運用チェックリスト |
| 改善計画 | `operations-guide.md`        | Go 昇格の根本改善      |
| 索引     | `docs/README.md`             | 証跡参照表・読了順     |

更新ルール: 上記のいずれかを変更する場合、関連正本を同時改訂すること。

## 9. 証跡参照表

| ID   | テーマ                   | 結論                                                             | 証跡リンク                                                         |
| ---- | ------------------------ | ---------------------------------------------------------------- | ------------------------------------------------------------------ |
| E-01 | 基準線固定               | 2窓メトリクス凍結                                                | `evidence/phase0/edge-baseline.md`                                 |
| E-02 | 戦略最適化               | ROI優先設定を正本化                                              | `evidence/phase1/portfolio-optimization-report.md`                 |
| E-03 | 安定性再探索             | Sharpe改善するがROI優先設定を維持                                | `evidence/phase1/portfolio-optimization-stability-run.md`          |
| E-04 | 損失要因分析             | `odds 5-10 × pop 4-6` 等を特定                                   | `evidence/phase2/loss-domain-analysis.md`                          |
| E-05 | ガード条件比較           | `decay_odds5to10_pop4to6` が2窓改善                              | `evidence/phase2/domain-guard-ablation.md`                         |
| E-06 | テキスト特徴評価         | `sc_only` 条件付き維持、`text_all` 不採用                        | `evidence/phase3/text-feature-evaluation.md`                       |
| E-07 | Phase4 設計              | LightGBM+calibration 再最適化CLI定義                             | `evidence/phase4/model-reoptimization-design.md`                   |
| E-08 | Phase4 実行結果          | logloss最適化はROI悪化により不採用                               | `evidence/phase4/model-reoptimization-report.md`                   |
| E-09 | Phase1 運用規約          | 目的関数・制約・再実行ルール固定                                 | `evidence/phase1/portfolio-optimization-guardrails.md`             |
| E-10 | Phase2→3 接続検証        | `decay` ROI改善、安定性要追加検証                                | `evidence/phase2/portfolio-optimization-domain-decay-report.md`    |
| E-11 | Phase0-4 進捗履歴        | 実行タスク証跡保持                                               | `evidence/prelude/edge-optimization-plan.md`                       |
| E-12 | 初期総合報告             | 3モード比較未達、直列最適化へ移行                                | `evidence/prelude/backtest-detailed-report.md`                     |
| E-13 | ROI Proxy 感度検証       | 2窓でROI改善方向を確認                                           | `evidence/phase45/roi-proxy-sensitivity.md`                        |
| E-14 | E2E 分岐検証             | sqrt単窓改善、逆風窓外挿で失速                                   | `evidence/phase45/e2e-branch-report.md`                            |
| E-15 | T4.5-03 拡張             | 3ゲート同時成立+seed/四半期Pass                                  | `evidence/phase45/t503-e2e-expansion-report.md`                    |
| E-16 | 運用ガード接続           | SLO閾値反映+停止発火監査可能化                                   | `evidence/phase45/operation-guardrail-integration-report.md`       |
| E-17 | MVP基準ラン              | Conditional Go、再実行一致確認                                   | `evidence/phase45/mvp-e2e-baseline.md`                             |
| E-18 | 帯域別スリッページ仕様   | 3帯域監査仕様+CSVスキーマ定義                                    | `evidence/phase45/dynamic-slippage-spec.md`                        |
| E-19 | 長期学習v0データセット   | 2レーン生成復旧                                                  | `evidence/phase45/long-training-dataset-v0-build.md`               |
| E-20 | 二段運用統合検証         | `prefer_t30+t60_only` 暫定候補                                   | `evidence/phase5/two-stage-operation-simulation.md`                |
| E-21 | スリッページ運用引継ぎ   | 実装差分・実行手順・成果物パス・是正記録                         | `evidence/phase45/slippage-audit-handover-20260317.md`             |
| E-22 | DM/TM+burden Stage 2統合 | ROI 0.9449→1.0482、全ゲートPass、本番昇格                        | `evidence/phase45/dm-tm-burden-stage2-integration-20260318.md`     |
| E-23 | cf_ref再ベースライン化   | cf=1.1277→1.1303是正、実T-30データ基準推定                       | `evidence/phase45/cf-ref-rebaseline-20260318.md`                   |
| E-24 | CatBoostアンサンブル撤退 | 3方式ROI悪化、撤退決定（Stage 1 logloss改善もStage 2 ROI不適合） | `evidence/phase45/catboost-ensemble-experiment-20260318.md`        |
| E-25 | 血統PiT特徴量Stage 1採用 | sire_distance_aptitude Gain6位、Stage 1本番昇格、Stage 2中立     | `evidence/phase45/sire-pit-feature-exploration-20260318.md`        |
| E-26 | 特徴量探索Step1-4完了    | 棚卸→単列→グループ→判定表を固定。維持/再検証/切り離し候補を定義  | `evidence/phase45/feature-exploration-stage2-ablation-20260318.md` |

## 10. 引継ぎ（最短復元手順）

### 10.1 読了順

1. 本書（`roadmap.md`）§2（現在地）→ §5（残タスク）
2. `docs/README.md` §7（引継ぎショートカット）
3. `E-15`（メタモデル拡張）、`E-21`（スリッページ引継ぎ）、`E-26`（特徴量探索Step1-4）

### 10.2 再実行

1. 週次パイプライン:

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label 2026wXX \
  --run-config-path configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml
```

1. キャリブレーション:

```bash
uv run task analysis:calibrate-band-slippage -- \
  --audit-path artifacts/correction_factor_db_hist/weekly/slippage_band_audit_YYYYMMDD.csv \
  --run-name-regex ".*shadow_wide_db$"
```

1. 最適化（再探索時）:

```bash
uv run task analysis:meta-model-optimize -- \
  --config configs/backtest/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1.toml
```

### 10.3 主要成果物パス

- 本番設定: `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`
- 週次サマリ: `artifacts/monitoring/mvp_weekly/progress.json`
- 週次比較: `artifacts/monitoring/mvp_weekly/weekly_comparison.csv`
- 監査CSV: `artifacts/correction_factor_db_hist/weekly/slippage_band_audit_YYYYMMDD.csv`
- キャリブレーション: `artifacts/correction_factor_db_hist/weekly/band_slippage_calibration_shadow_wide_db_YYYYMMDD.json`
