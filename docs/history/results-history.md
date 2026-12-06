# 結果履歴（統合版）

## 目次

- [1. 目的](#1-目的)
- [2. 基準線履歴](#2-基準線履歴)
- [3. 統合最適化履歴](#3-統合最適化履歴)
- [4. 位置づけ（現行との関係）](#4-位置づけ現行との関係)
- [5. 詳細ログ](#5-詳細ログ)
- [6. 2026-03 以降の要約（運用・採否の節目）](#6-2026-03-以降の要約運用採否の節目)
  - [6.17 週次 P0-A 2026w17 とアーティファクト同期（2026-04-28）](#617-週次-p0-a-2026w17-とアーティファクト同期2026-04-28)
  - [6.20 週次 P0-A 2026w20 と continue 推奨（2026-05-22）](#620-週次-p0-a-2026w20-と-continue-推奨2026-05-22)
  - [6.21 週次 P0-A 2026w21 と continue 推奨（2026-05-25）](#621-週次-p0-a-2026w21-と-continue-推奨2026-05-25)
  - [6.22 P13 思想整合 UI のダッシュボード統合（2026-05-28）](#622-p13-思想整合-ui-のダッシュボード統合2026-05-28)
  - [6.23 旧週次モニタリングの Dev ダッシュボード統合（2026-05-28）](#623-旧週次モニタリングの-dev-ダッシュボード統合2026-05-28)
  - [6.24 OTP-D3: τ 入り Meta 本番主系化（2026-06-01）](#624-otp-d3-τ-入り-meta-本番主系化2026-06-01)
  - [6.25 OTP-E: 段階 4 軌道特徴 Sprint 1〜3（2026-06-01）](#625-otp-e-段階-4-軌道特徴-sprint-132026-06-01)
  - [6.26 週次 P0-A 2026w22 と shrink 推奨（2026-06-01）](#626-週次-p0-a-2026w22-と-shrink-推奨2026-06-01)
  - [6.27 P17 Stage 4 ルート昇格リリース（2026-05-27）](#627-p17-stage-4-ルート昇格リリース2026-05-27)
  - [6.28 C#25 BetTypeSpec 本番 GO（2026-06-02）](#628-c25-bettypespec-本番-go2026-06-02)
  - [6.29 総合レビュー follow-up 消化（2026-06-02）](#629-総合レビュー-follow-up-消化2026-06-02)
  - [6.31 PLAY モード廃止・PRO 単一 vessel 一本化（2026-06-04）](#631-play-モード廃止pro-単一-vessel-一本化2026-06-04)
  - [6.32 URL `/pro` プレフィックス廃止（2026-06-04）](#632-url-pro-プレフィックス廃止2026-06-04)
  - [6.33 P17 legacy UI ソース削除（2026-06-04）](#633-p17-legacy-ui-ソース削除2026-06-04)
  - [6.34 戦術 v3 O2 フォロー M6（2026-06-04）](#634-戦術-v3-o2-フォロー-m62026-06-04)
  - [6.43 週次 P0-A **2026w23** · Doctrine W1 · stepe meta（2026-06-08）](#643-週次-p0-a-2026w23--doctrine-w1--stepe-meta2026-06-08)
  - [6.44 戦術 v3 Operator 本番試用 GO（2026-06-08）](#644-戦術-v3-operator-本番試用-go2026-06-08)
  - [6.45 開発姿勢 — 本番運用なしモード（2026-06-08）](#645-開発姿勢--本番運用なしモード2026-06-08)
  - [6.46 週次 P0-A **2026w24**（2026-06-23）](#646-週次-p0-a-2026w242026-06-23)
  - [6.47 週次 P0-A **2026w25**（2026-06-23）](#647-週次-p0-a-2026w252026-06-23)
  - [6.48 開発姿勢 — 本番運用再開（2026-06-21）](#648-開発姿勢--本番運用再開2026-06-21)
  - [6.49 週次 P0-A **2026w26**（2026-07-09）](#649-週次-p0-a-2026w262026-07-09)
  - [6.50 週次 P0-A **2026w27**（2026-07-17）](#650-週次-p0-a-2026w272026-07-17)
  - [6.51 週次 P0-A **2026w28**（2026-07-17）](#651-週次-p0-a-2026w282026-07-17)
  - [6.52 週次 P0-A **2026w29**（2026-07-29）](#652-週次-p0-a-2026w292026-07-29)
  - [6.53 週次 P0-A **2026w30**（2026-07-29）](#653-週次-p0-a-2026w302026-07-29)
  - [6.54 週次 P0-A **2026w31**（2026-08-07）](#654-週次-p0-a-2026w312026-08-07)
  - [6.55 週次 P0-A **2026w32**（2026-08-12）](#655-週次-p0-a-2026w322026-08-12)
  - [6.56 Operator 星判断（2026-08-18）](#656-operator-星判断2026-08-18)
  - [6.57 週次 P0-A **2026w33**（2026-08-19）](#657-週次-p0-a-2026w332026-08-19)
  - [6.58 週次 P0-A **2026w34**（2026-09-24）](#658-週次-p0-a-2026w342026-09-24)
  - [6.59 週次 P0-A **2026w35**（2026-09-24）](#659-週次-p0-a-2026w352026-09-24)
  - [6.60 週次 P0-A **2026w36**（2026-09-25）](#660-週次-p0-a-2026w362026-09-25)
  - [6.61 週次 P0-A **2026w37**（2026-09-25）](#661-週次-p0-a-2026w372026-09-25)
  - [6.62 週次 P0-A **2026w38**（2026-09-25）](#662-週次-p0-a-2026w382026-09-25)

---

## 1. 目的

本書は過去の主要結果と採否判断の履歴を集約する。現行仕様の正本は `docs/guide` と `docs/spec` を参照すること。**2026-03 以降の時系列要約は §6** を参照すること。

**レイヤ分離**（[`docs-sync.md`](../guide/docs-sync.md) §1）: 週次 P0 の再現手順・数値は evidence `p0a_wNN_prep` が正本、§6 は要約のみ。直近キューは [`execution-backlog.md`](../guide/execution-backlog.md) 開発優先キュー · [`development-posture.md`](../guide/development-posture.md)。

**直近 §6**: §6.62 **2026w38** · §6.61 **2026w37** · §6.60 **2026w36** · §6.59 **2026w35** · §6.58 **2026w34**（いずれも `stop`）· §6.48 **本番運用再開**（2026-06-21）。

## 2. 基準線履歴

### 2026-03-07 フェーズ0基準線

| window    | best_roi | roi_slippage_3pct | best_max_drawdown | best_sharpe_ratio | best_n_bets |
| --------- | -------: | ----------------: | ----------------: | ----------------: | ----------: |
| 2024_2025 |    0.907 |             0.930 |            -0.003 |            -1.205 |         285 |
| 2023_2024 |    0.855 |             0.852 |            -0.004 |            -2.516 |         350 |

要点:

- 2窓とも ROI < 1.0 で FAIL 判定であった
- 以降の統合最適化の比較基準として固定した

## 3. 統合最適化履歴

### 2026-03-21 Phase 5 統合最適化

要点:

1. 特徴量、モデル、戦略、Walk-Forward 構造を単一 study で同時最適化した
2. Trial 67 / Trial 82 の候補を抽出し、両者とも採用ゲートを充足した
3. その後の安定性判定で Trial 67 を主軸候補として運用した

主要結果:

| trial | best_roi | best_n_bets | best_max_drawdown | best_selection_score | 判定 |
| ----- | -------: | ----------: | ----------------: | -------------------: | ---- |
| 67    |    1.381 |         170 |             -0.1% |                0.504 | PASS |
| 82    |    1.522 |         153 |             -0.1% |                0.616 | PASS |

補足:

- Trial 82 は高スコアだが、後続の安定性評価で運用主軸には採用しなかった

## 4. 位置づけ（現行との関係）

- 本書は履歴参照専用であり、現行運用判断を保持しない
- 現行の採用ゲート、停止条件、運用導線は `docs/guide` を正本とする
- 詳細証跡は `docs/analysis/evidence` を参照する

## 5. 詳細ログ

フェーズ0基準線の実行ディレクトリ、統合最適化詳細比較、採用ゲート充足、実行時間、Slippage 感度分析・詳細表、再現コマンド、探索空間（22次元）、基準線再現、受入重み・slippage グリッド、legacy 比 2 窓差分は [`archived-logs.md`](archived-logs.md) に移動した。

## 6. 2026-03 以降の要約（運用・採否の節目）

本節は **2026-03-21 Phase 5 以降**に確定した主な判断とインフラを時系列で要約する。数値の一次ソース・再現コマンドは各証跡を参照すること。

### 6.1 2026-03-24 〜 03-31（主レーン・券種・rollback）

| 日付（目安） | 内容                                                                                                                                                                                                    |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-03-24   | 合議 D1 により週次主レーンを `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` 系へ切替（Phase D 狭帯レーンは研究履歴扱い）。詳細は `docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md` |
| 2026-03-30   | M3 全 7 券種の a4-compare 確定、`artifacts/portfolio_opt/best_portfolio_config.toml` を本番反映                                                                                                         |
| 2026-03-31   | rollback 判定の 2 段階化適用後、`recommended_action=shrink` と `stop` 連鎖解消を確認。P3-6 可変重み・週次パイプライン接続の運用固定（監査テンプレ: `mean_n_bets_ratio` 等）                             |

要点:

- M1 は **hard gate 撤回**し **soft monitor** へ移行済みである
- Stage1 は **推論バンドル**（`ranking_aux_mode=blend` かつ CatBoost アンサンブル無効時の `stage1_ranker` 等）と整合テストを完了している

### 6.2 CatBoost 脚と P4-1 への統合（計画）

- **P2-4**（LGBM+CatBoost 2 モデル、`ensemble_mode` 切り分け、StepE `w≈0.98` の shadow 週次比較等）の実施ログは `docs/guide/execution-backlog.md` 詳細実施ログに残している
- **前向きの多モデル計画**（XGBoost 追加・3 モデル比率最適化・推論バンドル方針）は **P4-1** に統合し、`docs/spec/future-work-track.md` §3 を正本とする

### 6.3 2026-04 前後（データ端・週次・単体レース）

| 項目           | 要約                                                                                                                                                                                                                                                                                                                        |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| カレンダー端   | バックテスト `test_end` を **2026-03-29** から **2026-04-05** へ延長。Stage1 再実行後、`analysis:export-confirmed-odds-for-predictions --strict` で確定オッズを predictions キー全集に整合                                                                                                                                  |
| メタ・週次     | メタ用 CSV 再生成・`meta-model-run`（primary / stepe）の再整合。多週 shadow の CLI 省略時既定を **2026w06〜w14**（`predictions_meta` 日付端に合わせた `--week-from`）とし、比較レポート上で **候補(維持可)** 等を確認                                                                                                       |
| 単体レース     | 連系の期待対実現は `optimization-design.md` §6.3 に集約。`analysis:export-settlement-payouts-supplement` と `single-race-opt-experiments` の `--with-settlement` を正とする                                                                                                                                                 |
| ポートフォリオ | `single_race_objective_or_hit_weight = 3520`（複合最適付近）を `best_portfolio_config.toml` に反映しプリセットへ伝播                                                                                                                                                                                                        |
| 枠連本番       | **2026-04-11** `best_portfolio_config.toml` に **`w_frame_quinella = 0.12`**・枠連用閾値・オッズ帯・`frame_quinella_pair_topk` を追加。限定リリースの枠連枚数既定を **1** に変更（`prediction_service`）。**T2-7** は週次・多週正本で監査可能とし個票不要とする（`p42_t2_7_frame_quinella_monitoring_closure_20260411.md`） |
| 週次運用       | **2026w12 / w13 / w14** は週内の `roi_confirmed=0` 等により補正係数が **NaN** となりうる（補正対象外・前週暗黙適用禁止を既定化。`operations-guide.md` §3.7）。**`check-weekly-operation-status` の `overall_ok`** と NaN 週の関係は **§3.7.2**                                                                              |
| バックログ     | **P0-B**（新週待機・rollback 表・任意方針）を `execution-backlog.md` に集約                                                                                                                                                                                                                                                 |

### 6.4 中長期トラックの定義（2026-04）

- **P4 / M6** を新設: 多モデルアンサンブル比率最適化（P4-1）、8 券種中心設計（P4-2）、再学習プロトコル正本化（P4-3）、テキスト特徴の列単位採否（P4-4）。タスク分解は `docs/spec/future-work-track.md`

### 6.5 P4-5 Stage1 格子・前走パイロット・メタ鎖（2026-04-08）

| 項目          | 内容                                                                                                                                                                                                                                                                                                                                                                               |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 目的          | オッズ×`expanded` の 4 セルと、各セルでの `include_prev_k_pilot` on/off の対照（`feature-selection-protocol.md` §5・§6）                                                                                                                                                                                                                                                           |
| Stage1        | セル A〜D + prev_k ON 4 本の `profitability_runner` 完走。再開ログ: `artifacts/p45_runs/p45_resume_20260407T223743Z.log`                                                                                                                                                                                                                                                           |
| Step 3        | `scripts/p45_run_step3_meta_chain.py --scenarios all` → `artifacts/meta_model/p45_chain/meta_p45_*/20260408-*`                                                                                                                                                                                                                                                                     |
| 指標転記      | `docs/analysis/evidence/p45_stage1_grid_results_20260408.md`（`report.md` Summary の `best_roi` 等。`roi_proxy_corrected` の本対照は別手順）                                                                                                                                                                                                                                       |
| Step 4 / T5-5 | `docs/analysis/evidence/p45_step4_adoption_checklist.md`。T5-5 中間集計は `uv run task analysis:p45-t5-collect-metrics` と `docs/analysis/evidence/p45_t5_metrics_20260408.md`。**2026-04-09**: 同チェックリスト **§5** に採用**仮推奨（第 1 候補: セル A）**・代替（A+prev_k / B）・**T5-6 / T5-7 次タスク**を記載。**本番 `features.py` / 既定 TOML の同期（T5-6）はセル確定後** |

**2026-04-09（追記）**: Step 4 で **A0（`unified_opt_best_t67_fsd21`・セル A）採用を確定**（同チェックリスト §5.1）。EV 探索 E1/E2 は件数優先で見送り。残りは T5-6 整合確認・T5-7（本番 TOML 変更時）。

**T5-6 完了**: `features.py` / A0 TOML / `methodology-and-metrics.md` §4.3 を整合確認（コード変更なし）。正本は `p45_step4_adoption_checklist.md` §3。

**2026-04-09（§3.4 E）**: リアルタイム推論用に **`unified_opt_best_t67_fsd21_stage1_export.toml`** で `profitability_runner` を実行し、`artifacts/models` の `stage1_*`（`ranking_aux_mode=none`）を更新。Run: `artifacts/backtest/unified_opt_best_t67_fsd21_stage1_export/20260409-004610/`。旧 `stage1_ranker` / `stage1_ranking_aux` は削除、`docker compose restart api`。証跡: `docs/analysis/evidence/p45_a0_section34_progress_20260410.md` §E。

**2026-04-09（§3.4 E-2 / B-2）**: `operations-guide.md` §5.1.4 に沿い、**A0 完走** `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194411/models/` の `stage1_*`（**`stage1_ranker.joblib`・`stage1_ranking_aux.json` を含む**）を `artifacts/models/` に同期。メタ鎖は同一 `predictions.csv` 入力のため再実行省略。`inference_engine` で **`ranking_aux_enabled=True`** を確認。スタック起動時は **`docker compose restart api`** を推奨。§3.4 進行記録の **§F（P0-A 以外）**・§G・§H を更新: `p45_a0_section34_progress_20260410.md`。

週次 primary / shadow の監査は従来どおり `execution-backlog.md` を正本とし、P4-5 実験 run は本番レーンとは別系統の証跡として扱う（`feature-selection-protocol.md` §10）。

### 6.6 `future-work-track.md` 正本の整理（2026-04-11）

| トラック | 内容                                                                                                                                                                                                            |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **P4-1** | **2026-04-11** **トラック完了**（`future-work-track.md` §3.3）。T1-1〜T1-8 とオフライン比率探索手順を満たす。**週次比率セレクタ**は **スコープ外**（`p41_p4_1_track_closure_20260411.md`）                      |
| **P4-2** | **2026-04-11** **トラック完了**（`future-work-track.md` §4.3）。**T2-6b** は当面帯維持と変更手順の証跡化で完了（`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`）。枠連専用 `train_all` は **スコープ外** |
| **P4-3** | **2026-04-11** **トラック完了**（`future-work-track.md` §5.4）。**T3-1〜T3-4** 完了。**T3-5** は P4-3 の未完了タスクではなく **M6 横断の正本同期継続義務**（§5.3）                                              |
| **P4-4** | **2026-04-11** **トラック完了**（`future-work-track.md` §6.3）。T4-1〜T4-6・列単位 ablation 手順の正本化。**単列実走の全採否**は継続実験（`p44_p45_p4_track_closure_20260411.md`）                              |
| **P4-5** | **2026-04-11** **トラック完了**（`future-work-track.md` §7.3）。T5-0〜T5-7。**T5-8** は M3・任意でトラック完了条件外（同一証跡 §3）                                                                             |

**2026-04-10（追記）**: **M6 フォロー手続**を [`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) に集約。**T5-8** は項 9 を手続完了に更新。**P4-4** 単列 11 本 TOML を `test_p45_profitability_toml_load.py` で `load_config` 検証。

詳細タスク ID は `docs/spec/future-work-track.md` を正本とする。

### 6.7 P4-4 c02 採用進行（2026-04-11）

**方針**: Stage1 本番近似の差し替え候補を **`p44_stage2_high_n_cell` の c02**（`sc_prev_excuse`・`sc_prev_excuse_type_ord` 除外・戦略 1x1 **0.30 / 3%**）とする。Stage1 数値比較は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) **§4**。

**§3.4 進行**: [`p44_c02_adoption_section34_20260411.md`](../analysis/evidence/p44_c02_adoption_section34_20260411.md)。**A〜G（文書同期）**まで実施済み。**E**: `artifacts/models` を c02 Run の `stage1_*` で更新・主レーン `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` の `input_path` を c02 メタ CSV に変更し **`meta_model_runner` 再実行**（`artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260411-121819/`）。**F**: c02 `predictions` の strict 確定オッズエクスポート（`full_confirmed_odds_c02_p44_adoption_20260411_test_end_20260405.csv`）。**API**: `docker compose restart api` を実施（証跡 §E）。**`unified_opt_best_t67_fsd21.toml`**: P4-5 格子正本のため `sc_only` を維持し、先頭コメントで c02 との **`build_meta_dataset --config` 使い分け**を記載。**H（shadow）**: stepe 用 `build_meta_dataset` 再生成と `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13` の再学習（`.../20260411-123511/`、証跡 §H）。

### 6.8 証跡の優先順位

1. 数値・ログの詳細: `docs/guide/execution-backlog.md`（特に「現在地サマリ」「2026-04 追補」）
2. 戦略上の位置づけ: `docs/guide/strategy-and-roadmap.md` の「現在地」
3. 実験個票: `docs/analysis/evidence/**`

### 6.9 多週 shadow と Step5（milp）監査（2026-04-16）

| 項目           | 要約                                                                                                                                                                                                                                                                                                                                                                                                 |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 多週 shadow    | **2026w06〜w15**（10 週）を `analysis:run-weekly-shadow-batch` で再集計。出力は `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w06_w15_audit_20260416/`。確定オッズベースは `full_confirmed_odds_p0a_2026w15_test_end_20260412.csv`。ログは `artifacts/p45_runs/shadow_batch_2026w06_w15_20260416.log`                                                                                  |
| Step5（milp）  | **2026w15** に対し `run-weekly-pipeline` を **`--single-race-selector-mode milp`** で試行。`mvp_weekly/2026w15.json` 上で `selector_mode=milp` を確認後、`validate-single-race-shadow-guardrails` を **greedy スナップショット対 milp 後**で 2 通り（週範囲 w06〜w15・w15 のみ selector 期待）実行し **`overall_ok=true`**（JSON は `artifacts/p45_runs/validate_single_race_milp_*_20260416.json`） |
| 運用正本の扱い | 試行後 **`progress.json` と `2026w15.json` は greedy 実行前バックアップで復元**のうえ、**milp なしの `run-weekly-pipeline`（2026w15）を再実行**して週次 CSV・`run_meta` 参照を greedy と整合（`single_race_opt_monitoring.selector_mode` は空文字で確認）                                                                                                                                            |
| 証跡           | [`step5_shadow_milp_audit_20260416.md`](../analysis/evidence/step5_shadow_milp_audit_20260416.md)                                                                                                                                                                                                                                                                                                    |

### 6.10 新週到達軽確認・P2-7.1 項 3 補足（2026-04-16）

| 項目             | 要約                                                                                                                                                                                                                                                                               |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026w16 未到達   | DB に **2026-04-13〜19** の出走行 **なし**（0 行）。c02 メタ CSV の **`race_date` 最大 2026-04-12**。**P0-A（2026w16）は未実施**でよい（`execution-backlog.md` M6 フォロー・証跡 [`p26_week_arrival_probe_20260416.md`](../analysis/evidence/p26_week_arrival_probe_20260416.md)） |
| P2-7.1 項 3 補足 | API 再起動後、開発ホストでは HTTP 未到達のため **サービス層**で single_race プリセット／UI 上書きを読取り記録（[`p27_item3_single_race_service_readiness_20260416.md`](../analysis/evidence/p27_item3_single_race_service_readiness_20260416.md)）                                 |
| 正本同期（T3-5） | 運用状況の差分を **`strategy-and-roadmap.md` 現在地**・本書 §6・`execution-backlog.md` M6 に反映した（券種・指標の仕様変更はなし）                                                                                                                                                 |

### 6.11 3 脚オフライン（Stage B 本番相当グリッド・2026-04-17）

| 項目       | 要約                                                                                                                                                                                                                                |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 前提       | Stage B 1×1（**2026-04-16**）で PASS だった **6 セル**のみ、`generate_ensemble_three_leg_profitability_configs.py --only-run-names` で TOML 生成後、`run_ensemble_three_leg_pipeline.py --steps phase2` を実行                      |
| 結果サマリ | **`unified_opt_best_t67_fsd21_3leg_w090_s030` のみ PASS**。他 5 セルはいずれも **`min_bets` 未満（101〜106 件）**で FAIL（`run_meta.json` の `reasons`）。ログ: `artifacts/logs/ensemble_three_leg_pass_full_strategy_20260417.log` |
| 証跡の正本 | [`p41_three_leg_backtest_plan_20260411.md`](../analysis/evidence/p41_three_leg_backtest_plan_20260411.md) §5.1（表に `run_dir` まで記載）。§5.2 は 1×1 全格子の参照                                                                 |

### 6.12 脚数効果の切り分け実験（2026-04-19）

| 項目       | 要約                                                                                                                                                                                                                                   |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 目的       | 特徴量と脚数の混線を除去するため、**同一の `[run]` / `[period]` / `[model]`（`sc_only`）** で **ensemble 系の設定だけ**を変えた 3 レーン（A0: LGBM のみ、A1: LGBM+Cat、A2: LGBM+Cat+XGB）を 1×1（ev=0.30 / slip=3%）で実行             |
| 結果       | **`mean_logloss_calibrated` は 3 レーンとも 0.2055〜0.2056 で差なし**。一方 ROI は A0=1.007（FAIL）、A1=0.959（FAIL）、A2=1.110（PASS）と **戦略上の差のみ**が出た。脚を足しても**予測精度（確率推定）は改善しない**ことが明確になった |
| 所見       | 3 脚の ROI 優位は **EV 閾値付近でのブレンド平滑化**（多様性効果）によるものであり、予測品質の改善ではない。重み 1 点の検証のため安定性は未確認                                                                                         |
| スパイン B | **c02 列**で B0（LGBM のみ）= ROI 1.135 / Sharpe 1.599 / PASS、B2（3 脚）= ROI 1.142 / Sharpe 1.507 / PASS。logloss は B0=0.2057 / B2=0.2056 で**差なし**。**c02 では ROI +0.7pp 微増・Sharpe は低下**であり、載せ替え不要と判断       |
| 結論       | **脚数では予測精度が改善しない**ことがスパイン A・B の両方で確認された。**3 脚研究は棚上げ**（再開条件: 新特徴・新モデル追加時）                                                                                                       |
| 証跡       | [`ensemble_leg_isolation_plan_20260419.md`](../analysis/evidence/ensemble_leg_isolation_plan_20260419.md) §9–§10                                                                                                                       |

### 6.13 特徴量探索（c02 ベース・2026-04-19）

| 項目                 | 要約                                                                                                                                                                                                                                                 |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 目的                 | 本番 c02（9 sc 列・`include_prev_k_pilot = false`）をベースラインとし、(A) `sc_equipment_change` の追加削除（8 列化）、(B) `include_prev_k_pilot = true`（前走順位列追加）の各効果を Stage1 1×1 で検証                                               |
| ベースライン         | c02: logloss=0.2057 / ROI=1.135 / Sharpe=1.599 / n=236 / **PASS**                                                                                                                                                                                    |
| 2-A equipment 落とし | logloss=0.2056 / ROI=**1.034**（−10.1pp）/ Sharpe=**0.418** / n=232 / PASS — **大幅劣化**                                                                                                                                                            |
| 2-B prev_k 追加      | logloss=0.2056 / ROI=**1.047**（−8.8pp）/ Sharpe=**0.601** / n=239 / PASS — **劣化**                                                                                                                                                                 |
| 所見                 | logloss はいずれも不変（0.2056〜0.2057）。列の追加・削除は予測精度を変えず、ROI 差は **EV 閾値付近のベット選別の変動**にすぎない。段階 1（`sc_only`）で有望だった変更が **c02 列組み合わせでは逆効果**であり、**列間の相互作用**が大きいことを示した |
| 結論                 | **現行 c02（9 列・prev_k なし）が最適**であり、列構成は当面維持が妥当                                                                                                                                                                                |
| 残タスク（任意）     | (1) 異なる列の組み合わせ落とし、(2) 非 sc 系の新特徴（ローダにあってモデルにない列の探索）、(3) expanded/odds 格子の再検証 — いずれも **新仮説が立った場合**に着手                                                                                   |
| 証跡                 | [`feature_exploration_c02_20260419.md`](../analysis/evidence/feature_exploration_c02_20260419.md)                                                                                                                                                    |

### 6.14 研究方針の転換: GBDT アンサンブル → 異種モデルアンサンブル（2026-04-19）

| 項目     | 要約                                                                                                                  |
| -------- | --------------------------------------------------------------------------------------------------------------------- |
| 背景     | §6.12・§6.13 で **logloss は脚数・列セットに依存しない**ことが確定。GBDT 族は帰納バイアスが同一で多様性ゼロ           |
| 新方針   | **異なる学習パラダイム**（線形・バギング木・NN）を Layer 1 に加え、OOF スタッキングで統合する **P5-1 トラック**を新設 |
| Phase A  | LGBM + Ridge + ExtraTrees + MLP（PyTorch）の 4 種スタッキング                                                         |
| Phase B  | MLP を FT-Transformer / NODE 等に差し替え                                                                             |
| Phase C  | GRU/LSTM 時系列特徴抽出（パイプライン改修要）                                                                         |
| 打ち切り | logloss 不変なら「特徴量の問題」と判断                                                                                |
| 正本     | `docs/spec/future-work-track.md` §8                                                                                   |

### 6.15 Layer1 純粋・前走 ON 研究（H1〜H18・P0 外・2026-04-24）

| 項目   | 要約                                                                                                                                                                                                                                                                                                                            |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 範囲   | **週次パイプライン（P0）には依存しない**オフライン研究。正本 TOML の **`include_previous_features`** は [`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) **§8.5** のとおり **当面変更しない**。                                                                  |
| H1     | c02 正本メタ vs Stage1 `build_meta_dataset` 鎖の **80517 行・数値恒等**（CSV 突合）。                                                                                                                                                                                                                                           |
| H2〜H4 | §8.1 スモーク・メタ窓依存の解釈（詳細は同証跡）。                                                                                                                                                                                                                                                                               |
| H5     | `has_prev_scalar_features` を interval-only から外す案は **logloss 悪化**のため **非採用**（コード未マージ）。                                                                                                                                                                                                                  |
| H6/H7  | 同一 §8.1 スモーク窓で **`seed=43` / `41`** も **prev_k 最良・interval のみ最悪**の順序が再現。**追加シード掃引は打ち切り**。                                                                                                                                                                                                   |
| H8     | **`include_interval_days=false`**（前走3列のみ・`interval_days` 除外）のスモークは対照（3列+interval）より **mean_logloss わずかに悪化**（0.2348 → 0.2356）。`interval_days` は **冗長ではない**（[`a2_prev_scalars_layer1_pure_r1_20260423.md`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1 行 3）。 |
| H9     | **`include_prev_speed_nishida=false`**（他前走列＋`interval_days` は維持）のスモークは対照より **mean_logloss 悪化**（0.2348 → 0.2363）。`prev_speed_nishida` は **冗長ではない**（同証跡 §8.1 行 4）。                                                                                                                         |
| H10    | **`include_prev_position=false`** のスモークは対照より **mean_logloss 悪化**（0.2348 → 0.2372）。**3 単列除外のうち最大**（同証跡 §8.1 行 5）。                                                                                                                                                                                 |
| H11    | **`include_prev_last_3f=false`** のスモークは対照より **mean_logloss わずかに悪化**（0.2348 → 0.2352）（同証跡 §8.1 行 6）。                                                                                                                                                                                                    |
| H12    | **`include_burden=false`**（`burden_ratio`・`weight_change_rate` 除外・前走ブロックは対照のまま）のスモークは対照より **mean_logloss わずかに悪化**（0.2348 → 0.2353）（同証跡 §8.1 行 7）。                                                                                                                                    |
| H13    | **`tier2=false`**（`_TIER2_COLS` 除外・前走・負荷は対照のまま）のスモークは対照より **mean_logloss 悪化**（0.2348 → 0.2371）（同証跡 §8.1 行 8）。                                                                                                                                                                              |
| H14    | **`include_cross=true`**（`_CROSS_COLS` 追加・他は母艦のまま）のスモークは対照より **mean_logloss わずかに悪化**（0.2348 → 0.2351）（同証跡 §8.1 行 9）。                                                                                                                                                                       |
| H15    | **`include_sire_stats=true`**（`_SIRE_STATS_COLS` 追加・他は母艦のまま）のスモークは対照より **mean_logloss わずかに改善**（0.2348 → 0.2347・`decision` は FAIL）（同証跡 §8.1 行 10）。                                                                                                                                        |
| H16    | **`include_synthetic=true`**（禁止列下で `market_consensus` / `odds_deviation` は学習外・実効は主に3列）のスモークは対照より **mean_logloss 大改善**（0.2348 → 0.2207・`decision` **PASS**）（同証跡 §8.1 行 11）。**正本への `include_synthetic` 採用は §8.5 別プロセス**（フル期間・合議）。                                  |
| H17    | **マイニング予測結合 + `include_mining=true`** のスモークは対照より **mean_logloss 改善**（0.2348 → 0.2282・`decision` **FAIL**）（同証跡 §8.1 行 12）。**正本の `include_mining_predictions` / `include_mining` は当面据え置き**（§8.5・データ経路）。                                                                         |
| H18    | **`include_expanded=true`** のスモークは対照より **mean_logloss わずかに悪化**（0.2348 → 0.2352・`decision` **FAIL**）（同証跡 §8.1 行 13）。                                                                                                                                                                                   |
| 次手   | **§8.1 行1〜13**（H8〜H18 まで）を記録済み。以降は **新仮説**に基づく §8.1 系 ablation または **P0**（[`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §6）。                                                                                                                                           |
| 証跡   | [`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md)。[`execution-backlog.md`](../guide/execution-backlog.md) **「P0 以外の前進キュー」**（2026-04-24 **棚卸し**・H18 含む）                                                                   |

### 6.16 T2-8v2 合議正本と MILP 券別上限（2026-04-28）

| 項目   | 要約                                                                                                                                                                                                                                                                                                                                                                                                                |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 合議   | 数値正本 **§5.1.2** ・`future-work-track` §4.4 等との**横断突合**で**食い違いなし**・**推奨可決**（[`p42` §5](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) ）。                                                                                                                                                                                                                   |
| 三連単 | 0 行の**主因**（診断時 `type_cap` 56 円）は [§9.4.2](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) 。**2026-04-28** 本番 TOML で生 `w_trifecta=0.02` 等（p42 **§9.4.2 (7)** ）を反映し、P44 正本**再**実走・**`type_cap` 100 円** ・`trifecta` 約定>0 。回帰・`t2-8-milp-type-caps` ・`optimization-design` §9.4.1 。`methodology-and-metrics` §3.3 。`operations-guide` §5.4.3 。 |
| L2c    | **2026-04-29** `[milp_min_spend_jpy_by_bet_type]` の **`show`/`wide` 各 200 円**（hard）を**当面維持**と**合議確定**（[`p42` §7.1a](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) ・`future-work-track` §4.4.4 項7 ）。`best_portfolio_config.toml` は**据え置き**。額の再検討は **T2-8f** の 4 週目安 L2a 再評価の枠とする。                                                      |
| 再現   | **2026-04-29** 5k/18 万 L2a 正本 `portfolio_bets` の P44 **MD5 一致**再現と、生 `w_trifecta` 引上げ**後**の **L2c0** 対照を [`p42` §7.1b](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) に記録（KPI/代理: `artifacts/analysis/t2_8_l2a_*_repro_l2c0_budget5k_20260429.md` ）。                                                                                                     |
| 次手   | 次回 L2a 定期再評価（4 週目安は [`execution-backlog` T2-8v2](../guide/execution-backlog.md) ）。`w_trifecta` **引上げ＋P44＋`portfolio_bets.gz`** は **2026-04-28** **実施**済（p42 改訂**§10** ）。                                                                                                                                                                                                                |

### 6.17 週次 P0-A **2026w17** とアーティファクト同期（2026-04-28）

| 項目               | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達         | DB で **2026-04-18〜04-26** の確定寄り行使が利用可能になった前提で、`[period].test_end = "2026-04-26"` に延長（c02・stepe・primary/shadow メタ TOML）。                                                                                                                                                                                                                                                                                                   |
| Stage1・メタ       | c02 `profitability_runner` Run `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260428-091107/`。`build_meta_dataset` は **`--partial-predictions-odds-fallback`** 付き（メタ CSV **131524** 行）。stepe Run `.../unified_opt_p24_stepe_catboost_blend_w098_w13/20260428-094738/`。strict 確定オッズ `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w17_test_end_20260426.csv`（`missing_keys=0`）。 |
| P0-A 成果物        | `artifacts/monitoring/mvp_weekly/2026w17.json`（`operation_recommendation.action=continue`）。primary のメタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260428-100629/`。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260428_p0b_2026w17_check_weekly_operation_status.json`（`overall_ok=true`）。                                                                                        |
| `artifacts/models` | `operations-guide.md` **§5.1.3**: c02 Run の **`stage1_*` を `artifacts/models/` に同期**。週次パイプライン由来の**券種校正**は同一ディレクトリに最新出力済み。**キャッシュ破棄**: 開発ホストで `docker compose restart api` を実施。                                                                                                                                                                                                                     |
| 本番反映確認       | **別ホストの本番稼働環境**において、`VANGUARD_MODELS_DIR` と実ファイルの整合および API 再起動（キャッシュ破棄）を **2026-04-28** **確認済**である（`operations-guide.md` §5.1.3 項 3〜4）。                                                                                                                                                                                                                                                               |

### 6.18 週次 P0-A **2026w18** と shrink 推奨（2026-05-06）

| 項目         | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達   | DB で **2026-05-02〜05-03** の対象週が利用可能になった前提で、`[period].test_end = "2026-05-03"` に延長（c02・stepe・primary/shadow メタ TOML）。                                                                                                                                                                                                                                                                                                                    |
| Stage1・メタ | c02 `profitability_runner` Run `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260506-115516/`。stepe Run `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260506-115524/`。strict 確定オッズ `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w18_test_end_20260503.csv`（`missing_keys=0`）。`build_meta_dataset` は primary/shadow とも **`--partial-predictions-odds-fallback`** を付与。 |
| P0-A 成果物  | `artifacts/monitoring/mvp_weekly/2026w18.json`（`operation_recommendation.action=shrink`）。primary メタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260506-203508/`。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260506_p0b_2026w18_check_weekly_operation_status.json`（`overall_ok=false`）。                                                                                                      |
| 運用判定     | `recommended_action=shrink`、`rollback_reason=rollback_roi_streak_warn`。`stop` ではない。`overall_ok=false` の主因は `n_bets_not_too_low` と `cf_drift_rate_not_exceeded`（補正係数 NaN 週）である。                                                                                                                                                                                                                                                                |
| no-bet 監視  | `race_decision` は `BET=72`・`NO_BET=0`。券種別 no-bet 理由分布は **該当なし**。                                                                                                                                                                                                                                                                                                                                                                                     |

### 6.19 週次 P0-A **2026w19** と continue 推奨（2026-05-13）

| 項目         | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達   | DB で **2026-05-09〜05-10** の対象週が利用可能になった前提で、`[period].test_end = "2026-05-10"` に延長（c02・stepe・primary/shadow メタ TOML）。                                                                                                                                                                                                                                                                                                                                                                                                     |
| Stage1・メタ | c02 `profitability_runner` Run `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260513-175610/`。stepe Run `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260513-180547/`（`run_meta` は **FAIL** だが `predictions.csv` は週次鎖に利用）。strict 確定オッズ `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w19_test_end_20260510.csv`（`missing_keys=0`）。`build_meta_dataset` は primary/shadow とも **`--partial-predictions-odds-fallback`**。メタ CSV **133522** 行。 |
| P0-A 成果物  | `artifacts/monitoring/mvp_weekly/2026w19.json`（`operation_recommendation.action=continue`・`rollback_reason=rollback_status_ok`）。primary メタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260513-183327/`。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260513_p0b_2026w19_check_weekly_operation_status.json`（`overall_ok=true`）。                                                                                                                                                |
| 運用判定     | `recommended_action=continue`。`check-weekly-operation-status` は **全チェック OK**。週次 `n_bets`（補正サマリ）は **4**（帯域 3.5–10）。                                                                                                                                                                                                                                                                                                                                                                                                             |
| no-bet 監視  | `race_decision` は **BET=72**・**NO_BET=0**。券種別 no-bet 理由分布は **該当なし**。                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| 本番反映     | 本実行は **ローカル / 開発ホスト**で `artifacts/models` を c02 Run で更新済みである。**別ホスト本番**では `operations-guide.md` **§5.1.3** に従い `stage1_*` 同期と API 再起動を**別途確認**すること。                                                                                                                                                                                                                                                                                                                                                |

### 6.20 週次 P0-A **2026w20** と continue 推奨（2026-05-22）

| 項目         | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| データ到達   | DB で **2026-05-16〜05-17** の対象週が利用可能になった前提で、`[period].test_end = "2026-05-17"` に延長（c02・stepe・primary/shadow メタ TOML）。                                                                                                                                                                                                                                                                                                                                                                                                                        |
| Stage1・メタ | c02 `profitability_runner` Run `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260521-211407/`（`decision=PASS`）。stepe Run `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260521-231024/`（`run_meta` は **FAIL** だが `predictions.csv` は週次鎖に利用）。strict 確定オッズ `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w20_test_end_20260517.csv`（`missing_keys=0`）。`build_meta_dataset` は primary/shadow とも **`--partial-predictions-odds-fallback`**。メタ CSV **134499** 行。 |
| P0-A 成果物  | `artifacts/monitoring/mvp_weekly/2026w20.json`（`operation_recommendation.action=continue`・`rollback_reason=rollback_status_ok`）。primary メタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260522-011552/`。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260522_p0b_2026w20_check_weekly_operation_status.json`（`overall_ok=true`）。                                                                                                                                                                   |
| 運用判定     | `recommended_action=continue`。`check-weekly-operation-status` は **全チェック OK**。週次 `n_bets`（補正サマリ）は **5**（帯域 3.5–10）。                                                                                                                                                                                                                                                                                                                                                                                                                                |
| no-bet 監視  | `race_decision` は **BET=72**・**NO_BET=0**。券種別 no-bet 理由分布は **該当なし**。                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 本番反映     | 本実行は **ローカル / 開発ホスト**で `artifacts/models` を c02 Run で更新済みである。**別ホスト本番**では `operations-guide.md` **§5.1.3** に従い `stage1_*` 同期と API 再起動を**別途確認**すること。                                                                                                                                                                                                                                                                                                                                                                   |

### 6.21 週次 P0-A **2026w21** と continue 推奨（2026-05-25）

| 項目         | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達   | DB で **2026-05-23〜05-24**（ISO 週内 2 開催日・72 レース）が利用可能。`[period].test_end = "2026-05-24"` に延長（c02・stepe・primary/shadow メタ TOML）。                                                                                                                                                                                                                                                                                                                                                                                         |
| Stage1・メタ | 全鎖 [`scripts/ops/p0a_w21_full_chain.sh`](../../scripts/ops/p0a_w21_full_chain.sh)。c02 Run `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260525-222850/`（`decision=PASS`）。stepe Run `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260525-224622/`。strict 確定オッズ `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w21_test_end_20260524.csv`（`missing_keys=0`）。`build_meta_dataset` は **`--partial-predictions-odds-fallback`**。メタ CSV **135570** 行。 |
| P0-A 成果物  | `artifacts/monitoring/mvp_weekly/2026w21.json`（`operation_recommendation.action=continue`・`rollback_reason=rollback_status_ok`）。primary メタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260525-233600/`。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260525_p0b_2026w21_check_weekly_operation_status.json`（`overall_ok=false`・補正 NaN 週）。                                                                                                                               |
| 運用判定     | `recommended_action=continue`。`check-weekly-operation-status` は **`cf_drift_rate` NaN** で `overall_ok=false`（P0 継続ゲートは満たす。`operations-guide.md` §3.7.2）。週次 `n_bets`（補正サマリ）は **2**（帯域 3.5–10・週内全外れで補正 NaN）。                                                                                                                                                                                                                                                                                                 |
| no-bet 監視  | `race_decision` は **BET=72**・**NO_BET=0**。                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 本番反映     | 本実行は **ローカル / 開発ホスト**で `artifacts/models` を c02 Run で更新済み。**別ホスト本番**では `operations-guide.md` **§5.1.3** に従い `stage1_*` 同期と API 再起動を**別途確認**すること。                                                                                                                                                                                                                                                                                                                                                   |

### 6.22 P13 思想整合 UI のダッシュボード統合（2026-05-28）

| 項目     | 内容                                                                                                                                                                                                 |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 背景     | 2026-05-27 に追加した `/pro/doctrine` 専用画面を、週次運用と性能確認の導線を一本化するため廃止した。                                                                                                 |
| 表示面   | **`/pro#doctrine-alignment`**（Zone 配分・signed KL 6 マス等）· Dev **`/dev/pro?section=weekly#doctrine-alignment`**                                                                                 |
| データ源 | 週次 `mvp_weekly` の `doctrine_alignment` ブロック（`GET /api/monitoring/weekly/latest`）                                                                                                            |
| 規律     | Plan §5.13.2 — 監視専用（配分自動変更なし）                                                                                                                                                          |
| 証跡     | [`doctrine_integration_P13_dashboard_integration_20260528.md`](../analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md) · [`webui-guide.md`](../spec/webui-guide.md) §9.12.7 |

### 6.23 旧週次モニタリングの Dev ダッシュボード統合（2026-05-28）

| 項目     | 内容                                                                                                                                                                                                                         |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 背景     | 旧 UI `/legacy/monitoring` の運用監視要素を、Dev 性能ダッシュボードの週次タブへ集約し、日常確認の正本を `/dev/pro` に寄せた。                                                                                                |
| 統合要素 | CG-1 今週増分（加算対象/対象外）· 推奨アクション直近 5 週テーブル（ローリング・券種別は既存 Dev 週次タブと重複配置）                                                                                                         |
| 正本     | Dev **`/dev/pro`** 週次タブ（`V2DevDashboardOpsSection` 等）。`/legacy/monitoring` は共有コンポーネントの参照用                                                                                                              |
| `/pro`   | 変更なし（簡易 KPI + 最新 1 週推奨要約 + 思想整合 + 性能要約）                                                                                                                                                               |
| 証跡     | [`doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md`](../analysis/evidence/doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md) · [`webui-guide.md`](../spec/webui-guide.md) §9.12.8 |

### 6.24 OTP-D3: τ 入り Meta 本番主系化（2026-06-01）

| 項目            | 内容                                                                                                                                                                  |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ゲート          | `runtime-profile-replay`（w19–w21）・分単位集計 — 許容範囲と判定（証跡 [`otp_d3_tau_phase_d_20260601.md`](../analysis/evidence/otp_d3_tau_phase_d_20260601.md)）      |
| メタ CSV        | 正本 `..._meta_dataset.csv` を τ 列付き版に更新（135570 行）                                                                                                          |
| メタ Run        | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260601-015515/`（`n_features=65`）                                                      |
| 本番バンドル    | `artifacts/models/meta_model.joblib` 等（開発ホスト）。**別ホスト本番**は `operations-guide.md` §5.1.3                                                                |
| §7.1 既知の残差 | R-τ-1〜5 を週次メモに記録（[`weekly_memo_otp_d3_known_residuals_20260601.md`](../../artifacts/monitoring/mvp_weekly/weekly_memo_otp_d3_known_residuals_20260601.md)） |
| 運用締め        | 開発ホスト `meta_*`・API restart・Meta smoke — [`otp_ops_recommended_sequence_20260601.md`](../analysis/evidence/otp_ops_recommended_sequence_20260601.md)            |
| replay          | `runtime_profile_replay_tau_w19_w21_post_d3_20260601.json`（Post-D3 再掲）                                                                                            |

### 6.25 OTP-E: 段階 4 軌道特徴 Sprint 1〜3（2026-06-01）

| 項目              | 内容                                                                                                                                                                                            |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| スコープ          | 段階 0–3 完了後の**研究レーン**（本番 Stage1 / Meta / Decision **非接触**）                                                                                                                     |
| サンプル          | 週 **2026w19–w21** · レース **`202605240511`（オークス）** · τ は行ごと `applied_minutes_before`（オークス **29**）                                                                             |
| Sprint 1          | `odds_trajectory_features.py` · 系列 SQL · `analysis:otp-e-trajectory-probe` — [`otp_e_trajectory_sprint1_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint1_20260601.md)              |
| Sprint 2          | IC バッチ · `trajectory_sprint2_ic_w19_w21.json` — [`otp_e_trajectory_sprint2_ic_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint2_ic_w19_w21_20260601.md)                    |
| Sprint 2 残差     | **R-τ-E1** — `late_drift` 発走 30 分以内告知不足時は発走近傍 2 点代用（`odds_trajectory_features.py`）                                                                                          |
| Sprint 3          | プロキシ ablation（train w19+w20 / test w21）· replay ストラット · 人気列 — [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md) |
| 採数（IC プール） | `odds_at_tau_now` **-0.29** · `drift_60_30` **-0.11** · `late_drift` **+0.075**                                                                                                                 |
| 採数（ablation）  | best ΔAUC **`drift_60_30` ≈ +0.0003**（ゲート 0.005 **未達**）· `adoption_recommendation` **`no_go_production`**                                                                                |
| 本番配線          | **No-Go**（設計 [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md) §7.2）                                                                                                   |
| 中間 CSV          | `_sprint2_holdout_predictions.csv`（**.gitignore**）                                                                                                                                            |
| 付帯              | ユニットテスト Meta live 隔離（`tests/conftest.py` `_isolate_meta_live_models`）· CI format（`evaluate_runtime_profile_replay.py`）                                                             |

### 6.26 週次 P0-A **2026w22** と shrink 推奨（2026-06-01）

| 項目         | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| データ到達   | DB で **2026-05-30〜05-31**（ISO 週内 2 開催日・48 レース・出走行 705）が利用可能。`[period].test_end = "2026-05-31"` に延長（c02・stepe・primary/shadow メタ TOML）。初回全鎖は TOML 未同期で Step 4 失敗→**再実行**で完走。                                                                                                                                                                                                                                                                                                  |
| Stage1・メタ | 全鎖 [`scripts/ops/p0a_w21_full_chain.sh`](../../scripts/ops/p0a_w21_full_chain.sh)。c02 Run `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260601-184216/`（`decision=PASS`）。stepe Run `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260601-200850/`。strict 確定オッズ `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w22_test_end_20260531.csv`。`build_meta_dataset` は **`--partial-predictions-odds-fallback`**。メタ CSV **136275** 行。 |
| P0-A 成果物  | `artifacts/monitoring/mvp_weekly/2026w22.json`（`operation_recommendation.action=shrink`・`rollback_reason=rollback_roi_streak_warn`）。primary メタ Run `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260601-221724/`。スナップショット `artifacts/monitoring/mvp_weekly/status_snapshots/20260601_p0b_2026w22_check_weekly_operation_status.json`（`overall_ok=false`・補正 NaN 週）。                                                                                                       |
| 運用判定     | `recommended_action=shrink`（`stop` ではない）。`check-weekly-operation-status` は **`cf_drift_rate` NaN** で `overall_ok=false`。週次 `n_bets`（補正サマリ）は **2**（帯域 3.5–10・週内全外れで補正 NaN）。                                                                                                                                                                                                                                                                                                                   |
| no-bet 監視  | `race_decision` は **BET=47**・**NO_BET=1**。乖離監査 `prediction_source_divergence_20260601_p0a_w22.json`（`warnings=[]`・`top_horse_match_rate=0.95`）。                                                                                                                                                                                                                                                                                                                                                                     |
| 本番反映     | 開発ホストで `artifacts/models` を c02 Run で更新済み。**NAS 本番**へ `stage1_*` 同期 + API 再起動 **完了**（2026-06-02 · [`p0a_w22_nas_models_sync_attempt_20260602.md`](../analysis/evidence/p0a_w22_nas_models_sync_attempt_20260602.md)）                                                                                                                                                                                                                                                                                  |
| 証跡         | [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md)                                                                                                                                                                                                                                                                                                                                                                                                                                                    |

### 6.27 P17 Stage 4 ルート昇格リリース（2026-05-27）

| 項目             | 内容                                                                                                                                                           |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| PR               | [#6](https://github.com/fluxrozin/vanguard/pull/6) @ `9711d3f`（`feat/p17-stage4-route-promotion`）                                                            |
| 新 UI URL        | `/` → `/pro` · `/pro/*` · `/play/*`（`frontend/src/app/(operator)/`）                                                                                          |
| 旧 UI 隔離       | `/legacy` · `/legacy/monitoring` · `/legacy/race/*`                                                                                                            |
| 互換リダイレクト | `/v2/*` → `/pro` · 旧 `/monitoring`・`/race/:raceId` → `/legacy/*`（301）                                                                                      |
| 旧 REST 廃止     | `GET/PUT /api/predictions/single-race-*` → **410 Gone**（`SINGLE_RACE_OPT_RETIRED`）。予測 POST 内 `single_race_opt` エンジンは**維持**                        |
| スナップショット | `artifacts/legacy_single_race/20260527/`                                                                                                                       |
| 文書             | [`webui-guide.md`](../spec/webui-guide.md) **Stable (v3.0)** に格上げ                                                                                          |
| 運用方針         | 日常運用は **`/pro`・`/play` のみ**（**2026-06-04 以降 `/` 根** — §6.31–§6.32）。レガシー UI ソース削除は **Stage 5 観察後**に別 PR                            |
| 証跡             | [`doctrine_integration_P17_stage4_release_20260527.md`](../analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md) · Stage 5 kickoff 同フォルダ |

### 6.28 C#25 BetTypeSpec 本番 GO（2026-06-02）

| 項目         | 内容                                                                                                                                                                                      |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 合議         | **C25-GO-1〜4 可決**（三者承認）· 採用経路 **案 C のみ**（`SPEC=1` + `BUDGET_NEUTRAL=1`）                                                                                                 |
| 技術ゲート   | 層 B PASS · WSL 再現 · Docker smoke · 合議直前 verify PASS                                                                                                                                |
| NAS 反映     | DS1823xs `/volume1/docker/vanguard` · `verify_bet_type_spec_staging --require-enabled` **`all_pass=true`**                                                                                |
| 環境変数     | `VANGUARD_BET_TYPE_SPEC=1` · `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`（`BUDGET_NEUTRAL=0` 禁止 — C25-GO-3）                                                                              |
| 変更しない   | `best_portfolio_config.toml` · `budget_profile_5000_180000.toml` · Kelly / MILP / `ev_adj` 定義                                                                                           |
| forward 監視 | **2026w23 完走** — [C25-GO-2](../analysis/evidence/doctrine_integration_bet_type_spec_c25_go2_forward_20260608.md) · [stepe meta](../analysis/evidence/stepe_meta_w23_update_20260608.md) |
| 証跡         | [`doctrine_integration_bet_type_spec_prod_go_20260602.md`](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) · checklist §C25 更新                             |

### 6.29 総合レビュー follow-up 消化（2026-06-02）

| 項目             | 内容                                                                                                                                                  |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| レビュー         | [`comprehensive_review_repo_head_20260602.md`](../analysis/evidence/comprehensive_review_repo_head_20260602.md) — **PASS with follow-ups**            |
| 品質ゲート       | `uv run task quality` 実行 · `httpx2` 追加 · BetTypeSpec テスト隔離（`tests/conftest.py`）                                                            |
| doc 追随         | R-repo_head-004 **解消済**（`system-design.md` L168 実装済）· R-repo_head-003 **doc クローズ**（`operations-guide` §4.2.2 意図的ライブ非配線）        |
| Layer1 移行      | `execution-backlog` L1-0〜L1-3 計画追記（R-repo_head-001/002）                                                                                        |
| forward プローブ | **2026-06-02** 再実行 — w23 **DB 0 行**（P0-A / C25-GO-2 **待機継続**）                                                                               |
| NAS stage1 同期  | **完了**（2026-06-02 · NAS 手動 · [`p0a_w22_nas_models_sync_attempt_20260602.md`](../analysis/evidence/p0a_w22_nas_models_sync_attempt_20260602.md)） |
| 残（DB 待ち）    | w23 P0-A 全鎖 · C25-GO-2 forward 目視 · Gate 1 層 A 本実行 — **2026-06-08 完走**（§6.43 参照）                                                        |

### 6.30 Layer1 純粋レーン本番切替 L1-3（2026-06-02）

| 項目          | 内容                                                                                                |
| ------------- | --------------------------------------------------------------------------------------------------- |
| 合議          | **可決** — c02 別枠から L1-1 I2 鎖へ開発ホスト `artifacts/models` 切替                              |
| Stage1        | `layer1_pure_wf_l1_1_i2_20260602/20260602-121724` · 59 列 · `log_odds` なし                         |
| Meta          | `meta_model_layer1_pure_l1_1_i2_production_20260602/20260602-135829` · merge CSV 入力               |
| バックアップ  | `artifacts/models_backup_c02_l1_3_pre_cutover_20260602/`                                            |
| 乖離監査      | `prediction_source_divergence_20260602_l1_3_production.json`（`warnings=[]`）                       |
| NAS 反映      | **完了**（2026-06-02 · L1 `stage1_*` + `meta_*`）                                                   |
| API・スモーク | **完了**（2026-06-02 · `docker compose restart api` · 予測 1 件）                                   |
| 手動残        | P0 TOML 鎖（w23 到達後）                                                                            |
| 証跡          | [`layer1_pure_l1_3_cutover_20260602.md`](../analysis/evidence/layer1_pure_l1_3_cutover_20260602.md) |

### 6.31 PLAY モード廃止・PRO 単一 vessel 一本化（2026-06-04）

| 項目         | 内容                                                                                                                                                                           |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| コミット     | `393209c`                                                                                                                                                                      |
| 方針         | PLAY（遊びモード）を製品から削除。本番 UI・API は **PRO のみ**                                                                                                                 |
| リダイレクト | `/play`・`/play/:path*` → `/`（301）。**§6.32** で `/pro/*` も `/` 根へ 301                                                                                                    |
| 削除         | `/api/play/sessions/*` · PLAY 専用 UI コンポーネント · `PredictRaceRequest.session_mode` 等                                                                                    |
| 代替         | 勝負相当は `pro_race_tactic=gamble`                                                                                                                                            |
| 防御         | `pro_mode_stats_filter.py` — 週次 JSONL の歴史 `session_mode=play` 行除外を維持                                                                                                |
| 文書         | [`webui-guide.md`](../spec/webui-guide.md) §1.1.6 · [`system-design.md`](../spec/system-design.md) §7.3 · [`api-and-data-contract.md`](../spec/api-and-data-contract.md) §4.13 |
| 証跡         | [`play_mode_removal_20260604.md`](../analysis/evidence/play_mode_removal_20260604.md)                                                                                          |

### 6.32 URL `/pro` プレフィックス廃止（2026-06-04）

| 項目         | 内容                                                                                                             |
| ------------ | ---------------------------------------------------------------------------------------------------------------- |
| 方針         | PLAY 廃止後の名残 **`/pro/*`** を撤去。本番 UI は **`/` 根**、Dev は **`/dev` 根**                               |
| 新 URL       | `/` · `/races` · `/race/[id]` · `/settings` · `/admin/users` · Dev `/dev/*`                                      |
| 301 互換     | `/pro/*` → `/*` · `/dev/pro/*` → `/dev/*` · `/play/*` → `/`                                                      |
| ルーティング | `(operator)/pro/` 配下を `(operator)/` 直下へ移動                                                                |
| 文書         | [`webui-guide.md`](../spec/webui-guide.md) §9.1 · [`operations-guide.md`](../guide/operations-guide.md) §5.2.0.3 |
| 証跡         | [`pro_url_prefix_removal_20260604.md`](../analysis/evidence/pro_url_prefix_removal_20260604.md)                  |

### 6.33 P17 legacy UI ソース削除（2026-06-04）

| 項目     | 内容                                                                                                                                    |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 監査 ID  | **AUD-11**                                                                                                                              |
| 削除     | `frontend/src/app/legacy/` · `race-list.tsx`（legacy 専用）                                                                             |
| 301 互換 | `/legacy` → `/races` · `/legacy/monitoring` → `/dev` · `/legacy/race/:id` → `/race/:id` · `/monitoring` → `/dev`                        |
| 維持     | `artifacts/legacy_single_race/` · 旧 `single-race-*` API **410 Gone** · 内部 `single_race_opt` エンジン（PRO 戦術）                     |
| 文書     | [`webui-guide.md`](../spec/webui-guide.md) §1.1.4                                                                                       |
| 証跡     | [`doctrine_integration_P17_legacy_ui_removal_20260604.md`](../analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md) |

### 6.34 戦術 v3 O2 フォロー M6（2026-06-04）

| 項目     | 内容                                                                                                                                                                                                   |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| コミット | `2c97c50`                                                                                                                                                                                              |
| 目的     | Post-O2 残務 **M6** — v2 baseline 再 BT と v3 artifact 同期後 **H2 historical PASS**                                                                                                                   |
| CLI      | `uv run task analysis:build-tactic-preset-v3-o2-followup` · `analysis:build-tactic-preset-v2-baseline`                                                                                                 |
| artifact | `preset_backtest_milp_v2_baseline_rerun_20260604.json` · `preset_backtest_milp.json`（再生成）                                                                                                         |
| 凍結継続 | 本番 flag ON · TP-O5 · 層 C — O3 条件付き staging GO のまま · staging 観察 1〜2 週継続                                                                                                                 |
| 証跡     | [`tactic_preset_v3_o2_followup_20260604.md`](../analysis/evidence/tactic_preset_v3_o2_followup_20260604.md) · [`tactic-preset-v3-design-plan.md`](plans/tactic-preset/tactic-preset-v3-design-plan.md) |

### 6.35 Phase Q G-Q6 NO-GO（2026-06-05）

| 項目         | 内容                                                                                                                                                                                                            |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 工程         | **Phase Q Q6** — 封印窓（2026 Q1）BT · DSR/PBO · 採用 GO/NO-GO                                                                                                                                                  |
| 封印窓       | 2026-01-01 〜 2026-03-31 · **858 レース** · 窓キー `sealed_2026Q1` · c8 校正 OOF（eval fit）                                                                                                                    |
| holdout      | 標準 ROI **68.0%** · 五束最高 **85.4%**（分散）— 全系 100% 未達                                                                                                                                                 |
| 選択バイアス | eval 窓 DSR **0.61** · PBO **0.20**（警告閾値未満）                                                                                                                                                             |
| Q5 連鎖      | eval 窓資金制約 **4/5 破産** — G-Q6 precheck NG                                                                                                                                                                 |
| **G-Q6**     | **`proceed: False`** — v3 staging 再開・本番 flag 解凍は **Q7 合議で NO-GO 前提**                                                                                                                               |
| CLI          | `uv run task analysis:run-phase-q6-holdout-batch` · `analysis:build-pro-preset-quint-backtest-review`                                                                                                           |
| 証跡         | [`phase_q_q6_holdout_gate_20260604.md`](../analysis/evidence/phase_q_q6_holdout_gate_20260604.md) · 計画 [`v36_phase_q_execution_remediation.md`](plans/phase-remediation/v36_phase_q_execution_remediation.md) |

### 6.36 Phase Q Q7 NO-GO クローズ（2026-06-05）

| 項目     | 内容                                                                                                                                                                |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 工程     | **Phase Q Q7** — G-Q6 正式承認 · Phase Q NO-GO クローズ                                                                                                             |
| verdict  | **`phase_q_closed_no_go`** · Phase Q = **棄却実験として成功**                                                                                                       |
| 本番     | 層 C **据置** · AUD-7 **本番 OFF** · AUD-26 **pause**（→ **§6.44** Operator 試用 GO）                                                                               |
| 2026 Q1  | **採用判定から除外** — 失敗分解 · 診断のみ可                                                                                                                        |
| 次 Phase | **Phase R**（L1 · t6-native 管線再設計）— [`v37_phase_r_l1_pipeline_rebuild.md`](plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md) · backlog **AUD-28**   |
| 証跡     | [`phase_q_q7_no_go_closure_20260605.md`](../analysis/evidence/phase_q_q7_no_go_closure_20260605.md) · `artifacts/monitoring/phase_q_q7_no_go_closure_20260605.json` |

### 6.37 Phase R R0 新 holdout 封印（2026-06-05）

| 項目        | 内容                                                                                                                                                                                                           |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 工程        | **Phase R R0** — 新 holdout 封印 · 母数確認                                                                                                                                                                    |
| 窓キー      | **`sealed_2026Q2`** · 2026-04-01 〜 2026-06-30（OOF 現状: 4–5 月 **600 レース** · 6 月 pending）                                                                                                               |
| 決済        | DB export **600/600**                                                                                                                                                                                          |
| **verdict** | **`holdout_sealed_ok`** · `proceed: True`                                                                                                                                                                      |
| 次工程      | **R1** 管線監査 · **R2/R3** 失敗分解 · 市場 baseline                                                                                                                                                           |
| CLI         | `uv run task analysis:run-phase-r0-new-holdout-seal`                                                                                                                                                           |
| 証跡        | [`phase_r_r0_new_holdout_seal_20260605.md`](../analysis/evidence/phase_r_r0_new_holdout_seal_20260605.md) · [`v37_phase_r_l1_pipeline_rebuild.md`](plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md) |

### 6.38 Phase R R2 2026 Q1 失敗分解（2026-06-05）

| 項目     | 内容                                                                                                                                                                                                                |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 工程     | **Phase R R2** — Q6 NO-GO の診断分解 (月 · 券種 · ERI/人気帯 · 見送り)                                                                                                                                              |
| 窓       | **`sealed_2026Q1`** — **診断専用** (fit · 採用 GO/NO-GO · R4 不可)                                                                                                                                                  |
| **G-R2** | **PASS** — 分解表 · 診断専用明記                                                                                                                                                                                    |
| 主因仮説 | **モデル校正** (ERI 1.25+ 約 31%) + **執行券種** (馬単赤字) — S04 仮想回収は購入 ROI と同程度                                                                                                                       |
| 次工程   | **R3** 市場 baseline · **R1** 管線監査 (並行可)                                                                                                                                                                     |
| CLI      | `uv run task analysis:run-phase-r2-holdout-failure-decomposition`                                                                                                                                                   |
| 証跡     | [`phase_r_r2_holdout_failure_decomposition_20260605.md`](../analysis/evidence/phase_r_r2_holdout_failure_decomposition_20260605.md) · `artifacts/monitoring/phase_r_r2_holdout_failure_decomposition_20260605.json` |

### 6.39 Phase R R1 t6-native 管線監査（2026-06-05）

| 項目        | 内容                                                                                                                                                                   |
| ----------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 工程        | **Phase R R1** — t6-native データ管線 end-to-end 監査                                                                                                                  |
| **G-R1**    | **PASS** — blocker **0** · waiver **1**（eval/holdout 600 レース重複）                                                                                                 |
| 契約検査    | t6 OOF **PASS** · legacy odds 購入経路なし                                                                                                                             |
| 主要所見    | eval_2026H1 と sealed_2026Q2 が **600 レース重複** — R4 で fit 窓から除外 remediation                                                                                  |
| **proceed** | **`True`** — **R4 着手前提**（R2/R3 は並行可）                                                                                                                         |
| CLI         | `uv run task analysis:run-phase-r1-pipeline-audit`                                                                                                                     |
| 証跡        | [`phase_r_r1_pipeline_audit_20260605.md`](../analysis/evidence/phase_r_r1_pipeline_audit_20260605.md) · `artifacts/monitoring/phase_r_r1_pipeline_audit_20260605.json` |

### 6.40 Phase R R3 市場 baseline（2026-06-05）

| 項目     | 内容                                                                                                                                                                      |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 工程     | **Phase R R3** — implied prob · fav1 · top3 vs pro_quint 標準                                                                                                             |
| **G-R3** | **PASS** — baseline 定義固定 · eval + 診断 Q1 差分表                                                                                                                      |
| eval     | 2023_2024 / 2024_2025 — model **101%** vs fav1 **80–83%** (eval のみ model > market)                                                                                      |
| 診断 Q1  | sealed_2026Q1 — model **68%** vs fav1 **74%** (model < market) · 1番人気帯 model **36%** vs market **73%**                                                                |
| 次工程   | **R4** L1 再 WF · 校正第3                                                                                                                                                 |
| CLI      | `uv run task analysis:run-phase-r3-market-baseline`                                                                                                                       |
| 証跡     | [`phase_r_r3_market_baseline_20260605.md`](../analysis/evidence/phase_r_r3_market_baseline_20260605.md) · `artifacts/monitoring/phase_r_r3_market_baseline_20260605.json` |

### 6.41 Phase R R4 L1 校正第3ラウンド（2026-06-05）

| 項目     | 内容                                                                                                                                                       |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 工程     | **Phase R R4** — lineage 固定 · 特徴量監査 · 校正 c9–c11                                                                                                   |
| **G-R4** | **NG** — c8 baseline 温存 · eval ROI 100% 超（c11 **109.5%**）は不採用                                                                                     |
| baseline | c8 — ECE **0.0116** · low-bin gap **0.64pt** · ERI 1.25+ **97.1%** · eval ROI **101.0%**                                                                   |
| 候補     | c10 ECE 最良（**0.0008**）だが ERI **70.6%** で悪化 · c9 1番人気帯対応も ERI **88.8%**                                                                     |
| 次工程   | **R5** — c8_baseline OOF で Q 資産再接続 BT · **sealed_2026Q2** で R-G5                                                                                    |
| CLI      | `uv run task analysis:run-phase-r4-l1-rebuild`                                                                                                             |
| 証跡     | [`phase_r_r4_l1_rebuild_20260605.md`](../analysis/evidence/phase_r_r4_l1_rebuild_20260605.md) · `artifacts/monitoring/phase_r_r4_l1_rebuild_20260605.json` |

### 6.42 Phase R R5 Q 資産再接続 precheck（2026-06-05）

| 項目     | 内容                                                                                                                                                                                                       |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 工程     | **Phase R R5-precheck** — c8_baseline 温存 · Q2/Q4/Q5 再接続 · sealed_2026Q2                                                                                                                               |
| R4 引継  | **G-R4 NG** · R4 新候補 (c9–c11) **不使用** · 正本 **c8_baseline**                                                                                                                                         |
| holdout  | sealed_2026Q2 · **600 レース** (2026-04〜05) · 6 月 OOF **pending**                                                                                                                                        |
| **G-R5** | **NG 固定 (provisional)** · proceed **False** · 4 月 **87.3%** · 標準破産あり · **R5-final** 待ち                                                                                                          |
| holdout  | 標準 ROI **96.3%** · 4 月 **87.3%** · 5 月 **103.7%** · DSR **0.61** · PBO **0.20** · 標準破産 **あり** (`202604190305`)                                                                                   |
| eval     | c8_baseline ROI **101.0%** · G-Q4 構造 **PASS** (参考のみ)                                                                                                                                                 |
| 次工程   | **6 月 OOF 到着後 R5-final** → 正式 R-G5（判定方針変更なし · 非適応改善禁止）                                                                                                                              |
| 準備     | [`phase_r_r5_final_readiness_20260605.md`](../analysis/evidence/phase_r_r5_final_readiness_20260605.md) · `uv run task analysis:run-phase-r5-final-readiness`                                              |
| CLI      | `uv run task analysis:run-phase-r5-q-asset-reconnect`                                                                                                                                                      |
| 証跡     | [`phase_r_r5_q_asset_reconnect_precheck_20260605.md`](../analysis/evidence/phase_r_r5_q_asset_reconnect_precheck_20260605.md) · `artifacts/monitoring/phase_r_r5_q_asset_reconnect_precheck_20260605.json` |

<!-- R5-final 実行後: §6.43 テンプレートは phase_r_r5_final_readiness の results_history_final_template を参照 -->

### 6.43 週次 P0-A **2026w23** · Doctrine W1 · stepe meta（2026-06-08）

| 項目         | 内容                                                                                                                                                   |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| データ到達   | DB **687 行**（2026-06-01〜07）· L1 P0-A 全鎖 [`p0a_l1_w23_when_ready.sh`](../../scripts/ops/p0a_l1_w23_when_ready.sh)                                 |
| Primary      | `mvp_weekly/2026w23.json`（`shrink`）· Meta Run `.../20260608-152750/` · 確定オッズ `full_confirmed_odds_p0a_2026w23_test_end_20260607.csv`            |
| Doctrine W1  | 層 A 本実行 — [gate1 forward](../analysis/evidence/doctrine_integration_gate1_forward_20260608.md) · C25-GO-2 · AUD-1〜5 完走                          |
| stepe shadow | [stepe meta 更新](../analysis/evidence/stepe_meta_w23_update_20260608.md) — Stage1 `20260608-162926` · Meta `20260608-182911` · shadow 週次 **687 行** |
| P17          | [410 クローズ](../analysis/evidence/p17_prod_410_closure_20260608.md) · [w23 monitor](../analysis/evidence/p17_stage5_w23_monitor_20260608.md)         |
| 自動予測     | Phase 5 **GO** — [AUD-5](../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md)                                                        |
| shadow 比較  | `artifacts/monitoring/mvp_weekly/shadow_comparison/2026w23_shadow_comparison.csv`                                                                      |

### 6.44 戦術 v3 Operator 本番試用 GO（2026-06-08）

| 項目     | 内容                                                                                                                                                                                                 |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 工程     | **AUD-26** — Operator UI（`/` · `/race/[id]`）で戦術 v3 を **管理者限定本番** で試用                                                                                                                 |
| 前提     | **AUD-12** 完了（`VANGUARD_TACTIC_PROFILE_V2` 削除）· legacy 参考プリセット経路削除（`daf44f3`）                                                                                                     |
| 位置づけ | **Phase Q 正式 GO ではない** — Q7 NO-GO（§6.36）は維持 · **試用・forward 観察**                                                                                                                      |
| smoke    | `uv run task ops:tactic-v3-operator-prod-activation` · NAS: `docker compose exec api uv run python scripts/smoke_tactic_preset_v3_staging.py`                                                        |
| 禁止     | prod 週次 TOML 差替 · 層 C 解凍 · `/pro/*` 復活                                                                                                                                                      |
| 証跡     | [`tactic_preset_v3_operator_prod_activation_20260608.md`](../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · [`operations-guide.md`](../guide/operations-guide.md) §3.1.2 |

### 6.45 開発姿勢 — 本番運用なしモード（2026-06-08）

| 項目       | 内容                                                                                                  |
| ---------- | ----------------------------------------------------------------------------------------------------- |
| 宣言       | **実資金・週次本番レーンの本番運用を行っていない**                                                    |
| 開発フロー | 実装 → 品質サイクル → オフライン BT / holdout。運用昇格（P0-A · 層 A · Gate）は **保留**              |
| 主軸       | **Phase T**（T6 · T-G6）· 未反映実装の BT 検証                                                        |
| 正本       | [`development-posture.md`](../guide/development-posture.md) · guide / overview / plan / spec 横断同期 |
| 再開       | 本番運用開始時に `development-posture.md` §4 で週次・Gate を再有効化                                  |
| evidence   | 本節のみ（過去 P0 / Gate evidence は **遡及改訂しない**）                                             |

### 6.46 週次 P0-A **2026w24**（2026-06-23）

| 項目       | 内容                                                                                                                                                              |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達 | DB **975 行**（2026-06-08〜14）· c02 全鎖 [`p0a_w21_full_chain.sh`](../../scripts/ops/p0a_w21_full_chain.sh)                                                      |
| Primary    | `mvp_weekly/2026w24.json`（`stop` · `rollback_roi_streak_and_guardrail_streak` · `n_bets=0`）· 確定オッズ `full_confirmed_odds_p0a_2026w24_test_end_20260614.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260622-233320/` · Meta Run `.../20260623-004318/`                                                                                       |
| stepe      | Step 2〜4 完走（975 行）— [`stepe_meta_w24_step2_20260623.md`](../analysis/evidence/stepe_meta_w24_step2_20260623.md)                                             |
| 証跡       | [`p0a_w24_prep_20260623.md`](../analysis/evidence/p0a_w24_prep_20260623.md)                                                                                       |

### 6.47 週次 P0-A **2026w25**（2026-06-23）

| 項目       | 内容                                                                                                                                                                       |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達 | DB **1004 行**（2026-06-15〜21）· c02 全鎖（`--continue-on-primary-stop`）                                                                                                 |
| Primary    | `mvp_weekly/2026w25.json`（`stop` · `rollback_guardrail_streak` · `n_bets=8` · ROI 補正後 **128.8%**）· 確定オッズ `full_confirmed_odds_p0a_2026w25_test_end_20260621.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260623-020109/`                                                                                                                                  |
| 未了       | stepe shadow R1/R3b · Doctrine 層 A W3                                                                                                                                     |
| 証跡       | [`p0a_w25_prep_20260623.md`](../analysis/evidence/p0a_w25_prep_20260623.md)                                                                                                |

### 6.49 週次 P0-A **2026w26**（2026-07-09）

| 項目       | 内容                                                                                                                                                                     |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| データ到達 | DB **906 行**（2026-06-27〜28）· c02 全鎖（手動再開含む · `--continue-on-primary-stop`）                                                                                 |
| Primary    | `mvp_weekly/2026w26.json`（`stop` · `rollback_guardrail_streak` · `n_bets=5` · ROI 補正後 **252%**）· 確定オッズ `full_confirmed_odds_p0a_2026w26_test_end_20260628.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260708-235136/` · Meta Run `.../20260709-041642/`                                                                                              |
| 層 A       | W4 完走（`--skip-primary` · shadow 0 bets · P1 shadow ❌）                                                                                                               |
| 証跡       | [`p0a_w26_prep_20260709.md`](../analysis/evidence/p0a_w26_prep_20260709.md)                                                                                              |

### 6.48 開発姿勢 — 本番運用再開（2026-06-21）

| 項目       | 内容                                                                                                                                         |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| 宣言       | **2026-06-21 合議可決**により本番運用を **再有効化**                                                                                         |
| 開発フロー | 週次 P0-A · 層 A · Gate を **必須ゲート** に戻す                                                                                             |
| 正本       | [`development-posture.md`](../guide/development-posture.md) · [minutes](../analysis/evidence/v43_pending_councils_batch_minutes_20260621.md) |
| 位置づけ   | §6.45（2026-06-08 停止宣言）は **履歴** として維持。現行は **本番運用あり**                                                                  |

### 6.50 週次 P0-A **2026w27**（2026-07-17）

| 項目       | 内容                                                                                                                                                                     |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| データ到達 | DB **939 行**（2026-06-29〜07-05）· c02 全鎖（`SKIP_C02` 再開 · `--continue-on-primary-stop`）                                                                           |
| Primary    | `mvp_weekly/2026w27.json`（`stop` · `rollback_guardrail_streak` · `n_bets=2` · ROI 補正後 **305%**）· 確定オッズ `full_confirmed_odds_p0a_2026w27_test_end_20260705.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260716-232241/` · Meta Run `.../20260717-033516/` · stepe meta `.../20260717-040905/`                                                          |
| ラッパー   | `_latest_run_dir` の LEGACY グロブ耐性 · `CONTINUE_ON_PRIMARY_STOP` 既定 ON を `p0a_w21_full_chain.sh` に反映                                                            |
| 証跡       | [`p0a_w27_prep_20260717.md`](../analysis/evidence/p0a_w27_prep_20260717.md)                                                                                              |
| evidence   | 本節のみ                                                                                                                                                                 |

### 6.51 週次 P0-A **2026w28**（2026-07-17）

| 項目       | 内容                                                                                                                                                                   |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達 | DB **470 行**（開催 2026-07-12 のみ · 36 レース）· t6 オッズは当日午後に遅延到着（初回実行時 0 件で停止）                                                              |
| Primary    | `mvp_weekly/2026w28.json`（`stop` · `rollback_guardrail_streak` · `n_bets=4` · ROI 補正後 **0%**）· 確定オッズ `full_confirmed_odds_p0a_2026w28_test_end_20260712.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260717-082538/` · Meta Run `.../20260717-151341/` · stepe meta `.../20260717-154836/`                                                        |
| ラッパー   | `START_STEP>=2` 再開時に `C02_PRED` 未定義で落ちる欠陥を `p0a_w21_full_chain.sh` で修正（再開時の R1 成果物解決を Step 2 以降に拡張）                                  |
| 証跡       | [`p0a_w28_prep_20260717.md`](../analysis/evidence/p0a_w28_prep_20260717.md)                                                                                            |
| evidence   | 本節のみ                                                                                                                                                               |

### 6.52 週次 P0-A **2026w29**（2026-07-29）

| 項目       | 内容                                                                                                                                                                     |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| データ到達 | DB **957 行**（開催 2026-07-18〜19 · 72 レース）                                                                                                                         |
| Primary    | `mvp_weekly/2026w29.json`（`stop` · `rollback_guardrail_streak` · `n_bets=2` · ROI 補正後 **135%**）· 確定オッズ `full_confirmed_odds_p0a_2026w29_test_end_20260719.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260729-101213/` · Meta Run `.../20260729-133446/`                                                                                              |
| 層 A       | `--skip-primary` 完走（shadow Kelly + Gate1 forward）                                                                                                                    |
| 証跡       | [`p0a_w29_prep_20260729.md`](../analysis/evidence/p0a_w29_prep_20260729.md)                                                                                              |
| evidence   | 本節のみ                                                                                                                                                                 |

### 6.53 週次 P0-A **2026w30**（2026-07-29）

| 項目       | 内容                                                                                                                                                                    |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達 | DB **895 行**（開催 2026-07-25〜26 · 72 レース）                                                                                                                        |
| Primary    | `mvp_weekly/2026w30.json`（`stop` · `rollback_guardrail_streak` · `n_bets=5` · ROI 補正後 **70%**）· 確定オッズ `full_confirmed_odds_p0a_2026w30_test_end_20260726.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260729-142500/` · Meta Run `.../20260729-180025/`                                                                                             |
| 層 A       | `--skip-primary` 完走                                                                                                                                                   |
| 証跡       | [`p0a_w30_prep_20260729.md`](../analysis/evidence/p0a_w30_prep_20260729.md)                                                                                             |
| evidence   | 本節のみ                                                                                                                                                                |

### 6.54 週次 P0-A **2026w31**（2026-08-07）

| 項目       | 内容                                                                                                                                                                    |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達 | DB **920 行**（開催 2026-07-27〜08-02 · 72 レース）                                                                                                                     |
| Primary    | `mvp_weekly/2026w31.json`（`stop` · `no_bet_rate_stop_streak` · `n_bets=4` · ROI 補正後 **82.5%**）· 確定オッズ `full_confirmed_odds_p0a_2026w31_test_end_20260802.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260807-144329/` · Meta Run `.../20260807-152437/`                                                                                             |
| 層 A       | `--skip-primary` 完走（shadow Kelly + Gate1 forward）— [forward](../analysis/evidence/doctrine_integration_gate1_forward_20260807.md)                                   |
| 運用継続 B | AUD-26 · Release B · 停止判定 — [batch B](../analysis/evidence/ops_weekly_batch_b_20260807.md)                                                                          |
| 証跡       | [`p0a_w31_prep_20260807.md`](../analysis/evidence/p0a_w31_prep_20260807.md)                                                                                             |
| evidence   | 本節のみ                                                                                                                                                                |

### 6.55 週次 P0-A **2026w32**（2026-08-12）

| 項目       | 内容                                                                                                                                                                 |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達 | DB **952 行**（開催 2026-08-08〜08-09 · 72 レース）                                                                                                                  |
| Primary    | `mvp_weekly/2026w32.json`（`stop` · `no_bet_rate_stop_streak` · `n_bets=3` · ROI 補正後 **0%**）· 確定オッズ `full_confirmed_odds_p0a_2026w32_test_end_20260809.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260812-162705/` · Meta Run `.../20260812-171634/`                                                                                          |
| 層 A       | `--skip-primary` 完走（shadow Kelly + Gate1 forward）— [forward](../analysis/evidence/doctrine_integration_gate1_forward_20260812.md)                                |
| 運用継続 B | AUD-26 · Release B · 停止判定 — [batch B](../analysis/evidence/ops_weekly_batch_b_20260812.md)                                                                       |
| 証跡       | [`p0a_w32_prep_20260812.md`](../analysis/evidence/p0a_w32_prep_20260812.md)                                                                                          |
| evidence   | 本節のみ                                                                                                                                                             |

### 6.56 Operator 星判断（2026-08-18）

画面から「見送り」表示を外し、分析信頼度と勝負度の星で人が判断する。週次の見送り率監査と自動購入件数は変えない。

| 項目    | 内容                                                                                                                                                              |
| ------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 合議    | Q-ADVISORY-1/4 可決 · Q-ADVISORY-2/3 否決 — [`advisory_stars_ui_council_minutes_20260818.md`](../analysis/evidence/advisory_stars_ui_council_minutes_20260818.md) |
| UI 正本 | [`webui-guide.md`](../spec/webui-guide.md) LAYER 01 · [`api-and-data-contract.md`](../spec/api-and-data-contract.md) §5.5                                         |
| 入門    | [`09-using-the-web-ui.md`](../overview/09-using-the-web-ui.md)                                                                                                    |
| 閾値    | `min_confidence_gap` 据え置き。本番 TOML 未変更                                                                                                                   |

### 6.57 週次 P0-A **2026w33**（2026-08-19）

| 項目       | 内容                                                                                                                                                                 |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達 | DB **975 行**（開催 2026-08-15〜16 · 72 レース）                                                                                                                     |
| Primary    | `mvp_weekly/2026w33.json`（`stop` · `no_bet_rate_stop_streak` · `n_bets=1` · ROI 補正後 **0%**）· 確定オッズ `full_confirmed_odds_p0a_2026w33_test_end_20260816.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260818-234155/` · Meta Run `.../20260819-051509/`                                                                                          |
| 層 A       | `--skip-primary` 完走（shadow Kelly + Gate1 forward）— [forward](../analysis/evidence/doctrine_integration_gate1_forward_20260818.md)                                |
| 運用継続 B | AUD-26 · Release B · 停止判定 — [batch B](../analysis/evidence/ops_weekly_batch_b_20260819.md)                                                                       |
| 証跡       | [`p0a_w33_prep_20260819.md`](../analysis/evidence/p0a_w33_prep_20260819.md)                                                                                          |
| evidence   | 本節のみ                                                                                                                                                             |

### 6.58 週次 P0-A **2026w34**（2026-09-24）

| 項目       | 内容                                                                                                                                                                 |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達 | DB **936 行**（開催 2026-08-17〜23 · 72 レース）                                                                                                                     |
| Primary    | `mvp_weekly/2026w34.json`（`stop` · `no_bet_rate_stop_streak` · `n_bets=2` · ROI 補正後 **0%**）· 確定オッズ `full_confirmed_odds_p0a_2026w34_test_end_20260823.csv` |
| 鎖         | c02 R1 `.../LEGACY_ODDS/20260924-161518/` · Meta Run `.../20260924-174705/`                                                                                          |
| 層 A       | `--skip-primary` 完走（shadow Kelly + Gate1 forward）— [forward](../analysis/evidence/doctrine_integration_gate1_forward_20260924.md)                                |
| 証跡       | [`p0a_w34_prep_20260924.md`](../analysis/evidence/p0a_w34_prep_20260924.md)                                                                                          |
| evidence   | 本節のみ                                                                                                                                                             |

### 6.59 週次 P0-A **2026w35**（2026-09-24）

| 項目       | 内容                                                                                 |
| ---------- | ------------------------------------------------------------------------------------ |
| データ到達 | DB **967 行**（開催 2026-08-24〜30 · 72 レース）                                     |
| Primary    | `mvp_weekly/2026w35.json`（`stop` · `n_bets=3` · ROI 補正後 **0%** · streak **13**） |
| 証跡       | [`p0a_w35_prep_20260924.md`](../analysis/evidence/p0a_w35_prep_20260924.md)          |
| evidence   | 本節のみ                                                                             |

### 6.60 週次 P0-A **2026w36**（2026-09-25）

| 項目       | 内容                                                                                     |
| ---------- | ---------------------------------------------------------------------------------------- |
| データ到達 | DB **943 行**（開催 2026-08-31〜09-06 · 72 レース）                                      |
| Primary    | `mvp_weekly/2026w36.json`（`stop` · `n_bets=4` · ROI 補正後 **237.5%** · streak **14**） |
| 証跡       | [`p0a_w36_prep_20260925.md`](../analysis/evidence/p0a_w36_prep_20260925.md)              |
| evidence   | 本節のみ                                                                                 |

### 6.61 週次 P0-A **2026w37**（2026-09-25）

| 項目       | 内容                                                                                   |
| ---------- | -------------------------------------------------------------------------------------- |
| データ到達 | DB **628 行**（開催 2026-09-07〜13 · 48 レース）                                       |
| Primary    | `mvp_weekly/2026w37.json`（`stop` · `n_bets=2` · ROI 補正後 **140%** · streak **15**） |
| 証跡       | [`p0a_w37_prep_20260925.md`](../analysis/evidence/p0a_w37_prep_20260925.md)            |
| evidence   | 本節のみ                                                                               |

### 6.62 週次 P0-A **2026w38**（2026-09-25）

| 項目       | 内容                                                                                                   |
| ---------- | ------------------------------------------------------------------------------------------------------ |
| データ到達 | DB **334 行**（開催 2026-09-14〜20 · 24 レース）                                                       |
| Primary    | `mvp_weekly/2026w38.json`（`stop` · `n_bets=0` · ROI 補正後 **0%** · streak **16**）                   |
| 層 A       | `--skip-primary` 完走 — [forward](../analysis/evidence/doctrine_integration_gate1_forward_20260924.md) |
| 証跡       | [`p0a_w38_prep_20260925.md`](../analysis/evidence/p0a_w38_prep_20260925.md)                            |
| evidence   | 本節のみ                                                                                               |
