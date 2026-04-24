# 実行ログ・補足履歴アーカイブ

本書は [`execution-backlog.md`](../guide/execution-backlog.md) および [`strategy-and-roadmap.md`](../guide/strategy-and-roadmap.md) から分離した**過去の実施ログ・転記統合セクション**である。日常の実行キューや戦略判断は元の正本を参照すること。

---

## 現在地サマリ（2026-04-11 時点・execution-backlog より移動）

- **プロダクト計画 M1〜M3・M5** は **マイルストーン完了**（O1〜O3・O5）と証跡化した（[`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md)）。週次運用自体は P0 / P1 で継続する。**T3-5** は変更時の文書同期義務であり単発クローズしない（同証跡 §7）
- 第1段（Stage1）は本番反映・推論バンドル化・整合テストを完了済みである
- 第2段（メタ）は `rollback_*_streak` 2段階化後、`shrink` 運用で継続監視中である
- **券種別校正**: 単勝・複勝・ワイド・馬連・馬単・三連複・三連単は Phase 1〜3 と a4-compare を完了し本番反映済みである。**API・ポートフォリオは 8 `BetType` に枠連を含み、本番 `best_portfolio_config.toml` で枠連の生重みを採用済み**（2026-04-11）。枠連の契約・実装英覧は `api-and-data-contract.md` **§5.3**・**§5.3.2**
- M1 は hard gate を撤回し、soft monitor 運用へ移行済みである
- **データ端延長（2026-03-29）**: 関連バックテスト TOML の `test_end` を揃え、確定オッズを **`race_entries.data_division='7'` ベース**で再エクスポートした（`uv run task analysis:export-confirmed-odds-for-predictions`、`--strict` で欠損ゼロ）。当時の成果物例: `artifacts/confirmed_odds/full_confirmed_odds_2023_20260329.csv`。**2026-04-05** に Stage1 再ラン後の `predictions.csv` から strict 再 export し、週次・メタの正本を `artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv` に集約した（旧 `full_confirmed_odds_t67_run_20260405.csv` 表記は廃止）。
- **再パイプライン**: Stage1 再実行 → メタ用 CSV（primary / stepe）再生成（`confirmed_missing=0`）→ `analysis:meta-model-run` を整合させて実施済みである
- **多週 shadow**: `run_weekly_shadow_batch` の週範囲省略時既定を **2026w06〜w14**（9 週）に更新（`predictions_meta` の日付先端に合わせた `--week-from`。理由は `operations-guide.md` §3.6）。判定用バッチの出力例: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w06_w14_judgment_20260407/`（`summary.md` を正本として保存）
- **補正係数 NaN（2026w12/w13）**: 週内全外れ等で `roi_confirmed=0` のため推定器が NaN を返す。データ欠損ではない。解釈は `operations-guide.md` §3.7

## 2026-04 追補: 実施内容と残タスク（execution-backlog より移動）

### 実施済み（整理）

| 項目                                    | 内容                                                                                                                                                                                                                                                     |
| --------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 確定オッズ strict エクスポート          | `scripts/export_confirmed_odds_for_predictions.py`、タスク `analysis:export-confirmed-odds-for-predictions`                                                                                                                                              |
| 単レース連系払戻エクスポート            | `scripts/export_settlement_payouts_supplement.py`、タスク `analysis:export-settlement-payouts-supplement`（DB `payouts` → 補助 CSV）                                                                                                                     |
| カレンダー端（Stage1 正本）             | `configs/backtest/unified_opt_best_t67_fsd21.toml` 等の `test_end = "2026-04-05"`。旧 2026-03-29 より 1 週強延長                                                                                                                                         |
| Stage1 再実行                           | 例: `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-023107/`（`predictions.csv` ユニークレース **9399**、`race_date` 最大 **2026-04-05**）                                                                                                       |
| 確定オッズ（延長後）                    | `artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv`（`--strict`、`missing_keys=0`）                                                                                                                                    |
| 連系補助（延長後・predictions と一致）  | `artifacts/backtest/settlement_payouts_supplement_t67_20260407.csv`（**9399** レースすべてに行あり。旧 `*_20260405.csv` は最大 **2026-03-29** で 48 レース欠け）                                                                                         |
| メタ系 TOML                             | `meta_model_t67_fsd21_*` / `unified_opt_p24_stepe_*` 等の `test_end` を **2026-04-05** に同期（**メタ CSV の再生成・`meta-model-run` は未実施であれば残タスク**）                                                                                        |
| 単体実験スクリプト                      | `run_single_race_opt_experiments.py`: `--race-date-lte` / `--race-date-gte`、Optuna `composite` / 複合重み CLI、`_summary_float` 系で型整合                                                                                                              |
| Optuna 目的の比較実験                   | 全期間・`expected_profit` 100 trial と `composite` 100 trial（ログ・JSON は `artifacts/backtest/single_race_or_hit_optuna_*_20260405.*`）                                                                                                                |
| 運用 OR 重み                            | `best_portfolio_config.toml` に `single_race_objective_or_hit_weight = 3520`（複合最適付近を丸め）。`get_single_race_option_presets()` が全プリセットに同値を反映                                                                                        |
| 枠連ポートフォリオ本番                  | `best_portfolio_config.toml` に `w_frame_quinella` 等（2026-04-11）。契約・進捗は `api-and-data-contract.md` §5.3・§5.3.2。要約は `results-history.md` §6.3。API は `_portfolio_params_cache` のため **TOML 変更後は再起動**（`operations-guide.md` O3） |
| 学習窓 Optuna 100 trial（完了）         | `single_race_or_hit_optuna_train_lte20260131_composite_t100_20260407.json` / `.log`。`best_objective_or_hit_weight=3516.2479352000773`、`best_value=602.811238907727`（composite）。wall 約 **2 h 5 min**（03:32〜05:37、同一日ローカル時刻）            |
| ホールドアウト比較（学習 best vs 3520） | `single_race_opt_holdout_gte20260201_w3516_vs_w3520_20260407.json`。`race_date>=2026-02-01`、630 レース。実現利益・投資額・的中率・券枚数は **両重みで一致**（greedy の離散性）。運用 **3520 維持でよい**と判断                                          |
| 多週 shadow 判定（既定 9 週）           | 2026w06〜w14、レポート上 **候補(維持可)**（週次比較スクリプトの閾値に従う）。2026w08 は ROI・枚数で単週劣化の例として観測                                                                                                                                |
| テスト                                  | `run_weekly_shadow_batch` 既定週範囲のユニットテスト、`test_run_single_race_opt_experiments.py`・`test_prediction_api.py` 拡張                                                                                                                           |

### 2026-04-07 追補: 単体レース・学習窓／ホールドアウト

詳細な実施ログ・コマンドテンプレート・メタ層 readiness 追補は本書末尾「詳細実施ログ」に移動した。仕様は `optimization-design.md` §6.3・§6.6 を参照。要約は上表「実施済み（整理）」の学習窓・ホールドアウト・メタ系 TOML の各行を参照。

### 残タスク（P0 近傍）

- [ ] **新週（2026w16 以降）到達後**: `test_end` 延長が必要なら Stage1→strict 確定オッズ→`build_meta_dataset`→メタ TOML `[period].test_end` を揃えたうえで `analysis:run-weekly-pipeline`、`mvp_weekly/<week>.json` の `recommended_action` / `rollback_reason` 確認（テンプレは P0-B.1）

完了済み任意項目: 補正係数方針（P0-B.3）・ゲート付き shadow 方針（P0-B.3）。

### 残タスク（単体レース OR 重み・カレンダー延長に伴う作業）

全 7 項目完了済み（学習窓 Optuna 100 trial・ホールドアウト比較・メタ層再整合・data readiness・確定オッズ正本表記・API 再起動 ×2）。

## 詳細実施ログ（転記統合・execution-backlog より移動）

### P0-A 実施記録（2026w14）

| 手順                | 結果                                                                                                                                                                                         |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達確認      | メタ CSV 週次事前チェック **682 行**（ISO 週 2026-03-30〜2026-04-05）。全量確定オッズの strict 再 export は**不要**（パイプラインが週次 `build-confirmed-odds-source` で `missing_after=0`） |
| 週次パイプライン    | **成功**（primary + shadow）。`2026w14_predictions_meta_week.csv`、`correction_factor_2026w14_week_only`、`2026w14.json`、`progress.json` 更新                                               |
| 推奨アクション      | **`recommended_action=shrink`**、`rollback_reason=rollback_roi_streak_warn`、`rollback_status=warn`（`2026w14.json`）                                                                        |
| `race_decision.csv` | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260407-062322/race_decision.csv`（48 レース）                                                                  |
| no-bet 内訳（券種） | `no_bet_reason_by_type_detail.csv` 上 **2026w14**: `exacta` / `show` / `trio` / `wide` が各 1 件 **`min_confidence_gap`**（他週行と併記）                                                    |
| ヘルスチェック      | `overall_ok=false` だが **`stop` ではない**。監査用 JSON は `--no-fail-on-check` で上記スナップショットに保存済み                                                                            |

### P0-A 実施記録（2026w15）

| 手順                | 結果                                                                                                                                                                                                                                  |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達確認      | DB `load_race_entries`（2026-04-06〜04-12）**1045 行**・ユニークレース **72**。メタ CSV 事前条件は `[period].test_end` 延長と c02 / stepe の `profitability_runner` 再実行で満たした                                                  |
| Stage1 再実行       | **c02** `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260416-003028/`（PASS）。**stepe** `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260416-010616/`（PASS） |
| 確定オッズ          | `export_confirmed_odds_for_predictions.py --strict` → `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w15_test_end_20260412.csv`（`missing_keys=0`）                                                                            |
| メタ入力再生成      | `build_meta_dataset`（c02 メタ CSV・stepe `t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv`）とも `confirmed_missing=0`・出力 **129523** 行                                                                              |
| 週次パイプライン    | **成功**（primary + shadow）。`2026w15_predictions_meta_week.csv`、`correction_factor_2026w15_week_only`、`2026w15.json`、`progress.json` 更新                                                                                        |
| 推奨アクション      | **`recommended_action=shrink`**、`rollback_reason=rollback_roi_streak_warn`、`rollback_status=warn`（`2026w15.json`）。週次 `n_bets=3`                                                                                                |
| `race_decision.csv` | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260416-021115/race_decision.csv`（**72** レース）                                                                                                       |
| ヘルスチェック      | **`overall_ok=true`**。スナップショット: `status_snapshots/20260416_p0a_2026w15_check_weekly_operation_status.json`                                                                                                                   |

### 2026w14: `overall_ok=false` の解釈と多週 shadow

| 項目             | 内容                                                                                                                                                                                                                                                               |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 解釈の正本       | `operations-guide.md` **§3.7.2** を追加した。`cf_drift_rate` が **NaN** の週は `cf_drift_rate_not_exceeded` が偽になりうる。`recommended_action` が `shrink` で **`stop` でない限り** P0 運用ゲートとは別に、`overall_ok` は厳格自動チェックの総合フラグとして扱う |
| `n_bets` 低位    | `n_bets_not_too_low` が偽になりうる。`shrink` と併せて次週 P0-A で観測                                                                                                                                                                                             |
| 多週 shadow 既定 | `run_weekly_shadow_batch` の省略時既定を **`--week-from 6` / `--week-to 14`**（**2026w06〜w14**、9 週。`predictions_meta` の先端に整合）。軽量監査の再実行出力: `shadow_comparison/runs/2026w06_w14_judgment_20260407/`（`summary.md` 集約）                       |

### 2026w14 運用フォロー記録

| 記録日     | 判断要約                                                                                                                                                            |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-07 | `shrink` を 2026w15 到達後まで継続。`recommended_bet_size_scale=0.5`。`overall_ok=false` は §3.7.2 と整合し緊急停止不要。多週 shadow は候補(維持可)。API 再起動済み |

### 2026-04-07 単体レース・学習窓／ホールドアウト（詳細記録）

仕様の節は `optimization-design.md` §6.3・§6.6 を参照すること。

#### 実施内容（時系列の要約）

1. **Stage1**: `profitability_runner` を `test_end=2026-04-05` で再実行
2. **確定オッズ**: `--strict` でエクスポート（欠損 0）
3. **連系補助**: 予測 9399 レースと 1:1 対応
4. **学習窓スモーク**: Optuna 3 trial（約 78 s/trial）
5. **学習窓本番**: Optuna 100 trial、wall 約 2h5m。`best_objective_or_hit_weight=3516.25`、`best_value=602.81`
6. **ホールドアウト（w=3520）**: 630 レース。`n_races_settlement_ok=610`
7. **ホールドアウト（比較）**: 3516.25 vs 3520 で実現系指標は完全一致。**3520 維持**

#### コマンドテンプレート（再現用）

学習窓 Optuna（`N` を trial 数に置換）:

```bash
uv run python scripts/run_single_race_opt_experiments.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21/20260407-023107/predictions.csv \
  --lgbm-weights 1.0 --selector-modes greedy --with-settlement \
  --settlement-payouts-csv artifacts/backtest/settlement_payouts_supplement_t67_20260407.csv \
  --or-hit-weight-optuna-trials N --or-hit-weight-max 4000 --or-hit-optuna-seed 42 \
  --or-hit-optuna-score composite --race-date-lte 2026-01-31 \
  --output-json artifacts/backtest/single_race_or_hit_optuna_train_lte20260131_composite_tN_20260407.json
```

ホールドアウト再評価:

```bash
uv run python scripts/run_single_race_opt_experiments.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21/20260407-023107/predictions.csv \
  --lgbm-weights 1.0 --selector-modes greedy --with-settlement \
  --settlement-payouts-csv artifacts/backtest/settlement_payouts_supplement_t67_20260407.csv \
  --objective-or-hit-weights 3516.2479352000773,3520 \
  --race-date-gte 2026-02-01 \
  --output-json artifacts/backtest/single_race_opt_holdout_gte20260201_w3516_vs_w3520_20260407.json
```

#### 2026-04-07 メタ層・readiness 追補（`test_end=2026-04-05` 整合）

| ステップ                        | 内容                                                                           |
| ------------------------------- | ------------------------------------------------------------------------------ |
| stepe Stage1 再実行             | `20260407-055939/`（ユニークレース 9399）                                      |
| `build_meta_dataset`（primary） | `confirmed_missing=0`                                                          |
| `build_meta_dataset`（stepe）   | `confirmed_missing=0`                                                          |
| 確定オッズ（両 build 共通）     | `full_confirmed_odds_t67_run_20260407_test_end_20260405.csv`                   |
| `meta-model-run`（primary）     | `20260407-061537/`                                                             |
| `meta-model-run`（stepe）       | `20260407-061602/`                                                             |
| `check-backtest-data-readiness` | `backtest_readiness_t30_window_20260407.json`（欠損率 0、`rows_scoped=60342`） |

### P2-4 → P4-1 継承: CatBoost 脚の実施ログ（履歴正本）

以下は **P2-4 当時**の LGBM+CatBoost 2 モデル切り分けの記録である。**推論バンドル（多モデル `stage1_*`）は T1-6 で実装済み**である。**週次受入ゲートのテンプレ接続（T1-7 / T1-8）は `operations-guide.md` §3.8 および `docs/analysis/evidence/p41_t1_7_t1_8_acceptance_gate_20260407.md`** を参照する。それ以外の前向き作業（例: OOF スタッキング）は P4-1（`future-work-track.md` §3）を正本とする。

- StepA（ranking-only）で基準線を固定し、`best_roi=1.381`, `best_n_bets=170` を確認した
- StepB（`ensemble_mode=blend`）は `best_n_bets=90` となり件数不足で不採用とした
- StepC（`ensemble_mode=independent`）は StepA 同等で、件数低下の主因が `blend` 方式であることを切り分けた
- StepD で重み感度を評価し、`w=0.9` は PASS だが ROI 低下のため昇格保留とした
- StepE で `w=0.98` を有望候補として確認し、`2026w06`〜`2026w13` 比較で `decision=候補(維持可)` を確認した
- StepE 最終ゲートでは `recommended_action` の `stop` 再遷移が 0 週、`check-weekly-operation-status` は 8 週中 6 週 PASS を確認した

### P2-6 `single_race_opt` 運用仕上げ

- `single_race_overrides` 導入、単体モード専用最適化器、予算上限分離、UI 展開制御を実装済みである
- プリセット供給 API と係数外部化（`VANGUARD_SINGLE_RACE_PRESET_PROFILE`）を実装済みである
- 監査ログ（`selector_mode`, `objective_score`, `gate_reasons` ほか）を定型出力化済みである
- **状態（2026-04-11）**: 上記を含む P2-6 完了条件を満たし、**キュー上は完了**とする（正本は `execution-backlog.md`「残課題」`P2-6` 箇条書き）

### P2-7 `single_race_opt` 専用予測モデル再最適化

- 候補生成・比較・shadow ガードレール検証（Step1〜4）を完了している
- 週次 JSON へ `single_race_opt_monitoring.selector_mode` 記録を実装済みである
- **Step5** は運用証跡の蓄積フェーズである。手順は `execution-backlog.md` **P2-7.1**、設計メモは `single-race-step5-rollout-prep-20260331.md` を正本とする

### P3-5 蒸留・単一モデル化

- pure-student 系は再現性不足（`n_pass=3/5`）で No-Go とした
- `teacher_aux_blend + dynamic weight` 系は 5 seed 再現で `n_pass=5/5` を確認した
- 週単位下限監査を追加し、`min-weekly-n-bets-ratio=0.5` / `max-low-n-bets-ratio-weeks=2` を運用固定案とした
- **状態（2026-04-11）**: 週次接続・監査強化は **P3-6 完了**に集約した。**単一モデル全面代替**は未達、**純化の次ラウンド**は研究ペンディング（`execution-backlog.md`「残課題」`P3-5`）

### P3-6 可変重み + 監査強化

- 可変重みセレクタと週次パイプライン接続を実装済みである
- 単週・複数週 shadow 検証で `additional_stop_weeks<=0` を確認済みである
- 運用許容下限は `mean_n_bets_ratio >= 0.5` として固定済みである

### P3-4 全カラム探索 第2波（手順・判定ログ）

1. Step1（棚卸）: 全 560 列の棚卸と 219 列ショートリスト再生成を完了した
2. Step2（単列）: T67 主系で単列スクリーニングを実施し、候補優先度を確定した
3. Step3（グループ）: グループ単位スクリーニングで寄与群を確定した
4. Step4（合成特徴量）: 合成特徴量 A/B 比較を実施し、`syn2_value_pressure` は不採用、他 4 特徴量を採用候補とした
5. Step5（shadow 複数週）: 3 週比較では差分なし、13 週比較では 1 週のみ改善で再現性不足のため主系昇格を保留とした
6. **状態（2026-04-11）**: 第2波としての探索バッチは完了し、**主系は据え置き**とする。追加昇格試験は新トラックで扱う

### P3-5 蒸留・単一モデル化（手順・判定ログ詳細）

1. Step1（契約固定）: 教師信号と学習データ契約を固定した
2. Step2（ベースライン）: 単一モデルのベースラインを作成し受入判定へ接続した
3. Step3（受入判定）: 現行レーン比較で可否判定を行い、追加再判定を実施した
4. Step4（pure-student 純化）: pure-student ラウンドは `n_pass=3/5` で **No-Go** とした
5. Step5（改善実験）: `teacher_aux_blend + dynamic weight` を維持し、運用固定案 `min_n_bets_ratio=0.5` / `min_weekly_n_bets_ratio=0.5` / `max_low_n_bets_ratio_weeks=2` を `P3-6` 接続テンプレートへ統合した
6. **任意・研究ペンディング**: 次ラウンド純化（補助分類器依存の追加削減）は、運用ゲート（P3-6）と競合しないタイミングで再開する

追加判定ログ（転記）:

- 合格条件（暫定）: `roi_proxy_corrected` の悪化を許容範囲内（相対 `-0.02` 以内）に抑え、`n_bets` と下位分位の劣化が運用許容内であること
- 要点: `roi_delta=+0.2449`, `n_bets_ratio=1.0106`, `max_drawdown_delta=+0.0023`（暫定基準を充足）
- 要点: `seed456` で `n_bets_ratio=12.8087`。pure-student の主リスクは採択過多である
- 結果: `n_pass=2/5`（`mean_roi_delta=-0.1871`）で悪化したため No-Go

### P3-6 可変重み + 監査強化（Step ログ）

1. Step0-2: 可変重み方針確定、セレクタ実装、5 seed 再現確認を完了した
2. Step3: 週次パイプライン接続設計を確定した
3. Step4-1: 監査テンプレート（`mean_n_bets_ratio`, `weekly_n_bets_ratio`, `additional_stop_weeks`）を整備した
4. Step4-2: 単週 PoC で導入可能性を確認した
5. Step4-3: 複数週 PoC で `additional_stop_weeks <= 0` を確認し、最終運用閾値を固定した
6. 運用ルール: `dynamic_monitoring_from_week=2026w13` 以降で `selection_coverage` と `selector_mode` の整合を継続監査する

## 証跡リンク（転記統合・execution-backlog より移動）

- `docs/analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md`（M1〜M3・M5 マイルストーン完了・T3-5 位置づけ）
- `docs/analysis/evidence/local_ops_closure_batch_20260411.md`（オフライン: `mvp_weekly_summary`・guardrails `--no-fail-on-check`）
- `docs/analysis/evidence/phase45/slippage-30plus-recalibration-20260330.md`（P3-3）
- `docs/analysis/evidence/phase45/full-column-wave2-t67-20260331.md`（P3-4）
- `docs/analysis/evidence/p2-8-completion-check-20260331.md`
- `docs/analysis/evidence/p2-8-runtime-profile-replay-20260331.md`
- `docs/analysis/evidence/p2-8-runtime-profile-replay-t30-candidates-20260331.md`
- `docs/analysis/evidence/p2-8-runtime-profile-shadow-batch-20260331.md`
- `docs/analysis/evidence/p2-8-runtime-snapshot-minutes-validation-20260331.md`
- `docs/analysis/evidence/single-race-mode-integration-20260331.md`
- `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md`
- `docs/analysis/evidence/p3-5-pure-student-round-20260331.md`
- `docs/analysis/evidence/p3-5-distillation-data-contract-20260331.md`
- `docs/analysis/evidence/p3-5-distillation-baseline-20260331.md`
- `docs/analysis/evidence/p3-5-distillation-acceptance-20260331.md`
- `docs/analysis/evidence/p3-5-predictions-redesign-20260331.md`
- `docs/analysis/evidence/p3-5-predictions-repro-20260331.md`
- `docs/analysis/evidence/p3-5-fixed-weight-evaluation-20260331.md`
- `docs/analysis/evidence/p3-6-shadow-rollout-validation-20260331.md`
- `docs/analysis/evidence/p3-6-shadow-multiweek-validation-20260331.md`
- `docs/analysis/evidence/p3-6-pipeline-integration-20260331.md`
- `docs/analysis/evidence/archive/next-actions.md`

---

## 補足履歴（strategy-and-roadmap より移動）

### 時系列経緯（要約）

- **2026-03-21**: 統合最適化 Phase5 を完了し、Trial 67/82 を比較した
- **2026-03-22**: seed 頑健性検証により Trial 67 を主軸採用とした（Trial 82 は `UNSTABLE`）
- **2026-03-23**: T67 整合メタデータセット再構築と週次 shadow 検証を実施した
- **2026-03-24**: 合議 D1 により、週次主レーンを `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` へ切替した
- **2026-04-24**: 文書上の週次 primary を `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` に統一（D1 の `v1` は履歴として維持）。[`execution-backlog.md`](../guide/execution-backlog.md) P0-B.1・再現コマンド節と整合
- **2026-04-24**: Layer1 純粋・前走 ON のオフライン研究仮説 **H1〜H18** を [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) に集約（P0 外）
- **2026-04-23〜24**: H12〜H18 を順次索引に追記
- **2026-04-24**: [`execution-backlog.md`](../guide/execution-backlog.md) **「P0 以外の前進キュー」**に **仕様横断・棚卸し**を記録（H1〜H18 まで拡張）
- **2026-03-30**: 当時 **7 `BetType`** の a4-compare 確定、`best_portfolio_config.toml` を本番反映した（**2026-04-11** に **枠連**を **8 券目**として本番配分へ追加）
- **2026-03-31**: rollback 2段階化適用後、`recommended_action=shrink` を確認し、`stop` 連鎖解消を確認した

### T67 主レーン運用判断（固定事項）

1. 週次主レーンは `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` を基準とする（週次テンプレ・P0-B.1 の正本は [`execution-backlog.md`](../guide/execution-backlog.md)。**履歴**: 2026-03-24 合議（D1）では `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` へ切替済み）
2. `phase2_unlock_min_bets = 150` を運用基準とする
3. 解除判定は、運用を継続する各**新週**で `recommended_action != stop` であることの確認で行う
4. 旧主レーン（T503）は shadow 監査用に維持する

### T67 整合レーン実行ログ（数値転記）

1. T67 整合メタ CSV + burdon レーン実行では `best_roi_proxy_corrected ≈ 1.121` を確認した
2. 同一データ 15 trial 再最適化の最良試行は `ROI（修正後）≈ 1.226`、`n_bets=154` であった
3. reopt runner 再実行では `best_roi_proxy_corrected ≈ 1.221` を確認した
4. `phase2_unlock_min_bets=150` 緩和後の再生成（`20260323-175217`）で `phase2_unlock_ready=true` を確認した
5. 旧 `phase2_unlock_min_bets=250` 実行分は `phase2_unlock_ready=false` のまま残るため、判定更新は再実行結果を正本とする

### 再現コマンド（主要）

#### 1) Stage1 正本系バックテスト

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21.toml \
  --output-root artifacts/backtest
```

#### 1b) 確定オッズ CSV（DB `data_division='7'`、厳密）

`predictions.csv` の `(race_id, horse_number)` 全集に対し JV 確定寄りオッズのみを結合する。`--strict` で欠損ゼロを検証する（`build_meta_dataset` の `confirmed_missing` を 0 にする）。

```bash
uv run task analysis:export-confirmed-odds-for-predictions -- \
  --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/<RUN>/predictions.csv \
  --output-path artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \
  --strict
```

primary / stepe の第1段が同一キー集合（127796 行）のときは、1 本の CSV を両方の `build_meta_dataset --confirmed-odds-source` に共用できる。

#### 2) メタデータセット再構築（T67 整合）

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

shadow（stepe）用メタ CSV も同じ確定オッズを指定し、第1段 `unified_opt_p24_stepe_catboost_blend_w098_w13` の `<RUN>/predictions.csv` を入力とする。

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/<RUN>/predictions.csv \
  --config configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml \
  --output-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \
  --return-clip-max 20.0
```

#### 3) 週次主レーン実行（primary + shadow）

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<YYYYwWW>" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --count-for-cg1
```

#### 4) 複数週 shadow 監査

判定評価の標準は **2026w06〜w14**（`run-weekly-shadow-batch` の週範囲省略時既定）。詳細は `operations-guide.md` §3.6。

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/<実行ID>"
```

#### 5) 週次運用ヘルスチェック

```bash
uv run task analysis:check-weekly-operation-status -- --week-label "<YYYYwWW>"
```

#### 6) T-30 前提の全層再評価（`single_race_opt` を含む）

UI で**発走約 30 分前オッズ**（DB 上 `odds_anomaly.snapshots.t6`）を主に使う前提で、Stage1→メタ CSV→メタランナー→単体レース実験までを**頭から採り直す**手順の正本は `docs/spec/optimization-design.md` の **§6.4–6.5** とする。

### Phase D 整合の技術制約（要点）

- `profitability_runner.ev_thresholds` と `meta_model_runner.strategy.thresholds` は意味・尺度が異なるため単純コピー不可である
- Phase D の狭オッズ帯レーンは研究履歴として保持し、本番主判定は T67 主レーンで行う
- 単週判定はぶれが大きいため、運用判定では**複数週の比較**（多週 shadow・履歴レンジ）または**バックテスト上の感度・walk-forward**を重視する（新週未到達週に週次パイプラインだけを必須とはしない。`execution-backlog.md`「運用ポリシー」）

### 履歴証跡（参照先）

- `docs/analysis/evidence/archive/roadmap.md`
- `docs/analysis/evidence/archive/t67-operational-readiness.md`
- `docs/analysis/evidence/archive/phase-d-alignment.md`
- `docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md`
