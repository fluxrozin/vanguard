# 実行バックログ（統合版）

## 今週の優先タスク

本書は実行順と完了条件の正本とする。背景方針は `docs/guide/strategy-and-roadmap.md`、運用手順の詳細は `docs/guide/operations-guide.md` を参照すること。

### 運用ポリシー（新週到達とバックテスト）

- **ゲートとして必須なのは「新週データ到達後」の一巡**である。対象 ISO 週の `confirmed_odds` / `meta_dataset` が揃い、本番レーンをその週で進める場合は **P0-A**（`run-weekly-pipeline` と `mvp_weekly/<week>.json`・`recommended_action` / `rollback_reason` 確認）を完了すること。
- **必須としないこと**: 新週が**未到達**のまま、カレンダー週の区切りだけを理由に同じ週ラベルでパイプラインを繰り返すこと、または研究・検証のたびに週次パイプラインを唯一の正とすること。
- **新週以外の検証**: 仕様比較・採否・感度・格子は **`profitability_runner`、感度バッチ、walk-forward、必要時のみの多週 shadow** など**バックテスト系**を主とする（`operations-guide.md` §3.6・本書「詳細実験コマンド索引」）。
- **`recommended_action != stop`**: 運用を継続する限り、**データが進んだ各新週**の P0 結果で `stop` への連鎖がないことを確認する。新週未到達週に「監査のためだけに週次パイプラインを必須」とはしない。
- 変更後は `uv run task quality` を実行すること

### 開発スピード優先の本番デプロイ（週次監査の省略）

**意図**: コンテナ・API を早く本番相当環境（例: NAS 上の `docker compose`）へ載せ、**P0-A（`run-weekly-pipeline`）や `check-weekly-operation-status` をデプロイ直前に回さない**運用を明示する。

- **CI/CD の事実**: `.github/workflows/ci.yml` / `cd.yml` は **週次監査を実行しない**。デプロイの成否は品質ジョブ・SSH・起動後ヘルスチェックに依存する。
- **省略してよいもの**: 当該デプロイの直前に、**新週到達を待たず**に週次パイプライン・週次ヘルスチェックを完了すること（開発・検証サイクルの短縮用）。
- **省略してはならないもの（最低限）**:
  - main への取り込み前の **品質ゲート**（`uv run task quality` 相当。CI が PR/push で実行する）
  - デプロイ後の **API ヘルス**（CD 内の `curl` 等。手動デプロイ時も同等を確認する）
  - **`artifacts/models`・ポートフォリオ TOML・環境変数**を変えたときの整合と **`docker compose restart api`**（`operations-guide.md` §5.1）
- **リスク**: `mvp_weekly`・補正係数・`recommended_action` が「最新週の運用正本」とずれたままになる。**実資金・対外向けの厳密運用**に切り替える前に、到達済み新週で **P0-A を埋め戻す**こと。多モデル受入（`check-weekly-operation-status`）は `operations-guide.md` §3.8 を参照。

### P0-A 新週到達後トラック（最優先）

- [ ] `confirmed_odds` / `meta_dataset` の対象週到達を確認する
- [ ] 確定オッズを延長する場合: `predictions.csv`（または週次メタと同キー）に対し `analysis:export-confirmed-odds-for-predictions --strict` で `full_confirmed_odds_*.csv` を更新し、関連 TOML の `test_end` と整合させる
- [ ] `analysis:run-weekly-pipeline` を実行する
- [ ] `mvp_weekly/<week>.json` の `recommended_action` / `rollback_reason` を確認する
- [ ] `race_decision.csv` と券種別 no-bet 理由の分布を確認する

### P0-B 新週待機中トラック（先行着手）

- [x] `operations-guide` / `optimization-design` / 本書の相互参照を維持した（§3.1・§3.7・§5.2.1・§6.3）
- [x] 下記 **rollback 記録表** に基準行（2026w13）を置いた（新週のたびに 1 行追記する）
- [x] **次週テンプレ**の `<NEXT_WEEK>` を実週に差し替えたうえで保存する（新週到達後）— **2026w16** に更新済み（2026-04-16・P0-A 2026w15 実施後）。**2026w17** 到達後は表中・コマンドの週ラベルを同様に更新すること
- [x] `check-weekly-operation-status` のスナップショット手順・サンプル JSON を `status_snapshots/` に置いた（`--output-json` + `--no-fail-on-check`）
- [x] DB に接続できる環境で `analysis:export-settlement-payouts-supplement` を実行し、連系補助 CSV が出力されることを確認した（例: `artifacts/backtest/settlement_payouts_supplement_p0b_verify_20260404.csv`、9351 レース・約 7.5 万行。`payout_amount` NULL は 0 として読み込む修正あり）

#### P0-B.1 次週実行テンプレート（プレースホルダ）

現在のプレースホルダ週は **2026w16** である（ISO: 2026-04-13〜04-19）。次週到達後は **2026w17** へ置換する。

| 項目                      | 値                                                                                                                                                                                    |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `week-label`              | `2026w16`                                                                                                                                                                             |
| primary `run-config-path` | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`                                                                                                         |
| shadow `run-config-path`  | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`                                                                                              |
| 確定オッズ（現行正本）    | `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w15_test_end_20260412.csv`（P0-A 2026w15 で c02 `predictions.csv` へ `--strict` 再 export。延長時は Run を差し替えて再 export） |

```bash
# 週次パイプライン（新週到達後に P0-A で実行）
uv run task analysis:run-weekly-pipeline -- \
  --week-label "2026w16" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w15_test_end_20260412.csv" \
  --count-for-cg1

# 週次ヘルスチェック → スナップショット保存（待機中・異常週も JSON 残す）
uv run task analysis:check-weekly-operation-status -- \
  --week-label "2026w16" \
  --output-json "artifacts/monitoring/mvp_weekly/status_snapshots/$(date +%Y%m%d)_p0b_2026w16_check_weekly_operation_status.json" \
  --no-fail-on-check
```

#### P0-B.2 rollback / 推奨アクション記録（手動追記）

| 記録日 (UTC 目安) | week_label | recommended_action | rollback_reason          | latest_rollback_status | メモ                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ----------------- | ---------- | ------------------ | ------------------------ | ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-04        | 2026w13    | shrink             | rollback_roi_streak_warn | warn                   | progress.json 由来。補正 NaN 週あり                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| 2026-04-07        | 2026w14    | shrink             | rollback_roi_streak_warn | warn                   | `run-weekly-pipeline` 完了。`mvp_weekly/2026w14.json`。補正 `correction_factor=nan`。`check-weekly-operation-status` は `overall_ok=false`（`cf_drift_rate` が null で drift チェック NG、`n_bets=1` で件数低位）。スナップショット: `status_snapshots/20260407_p0a_2026w14_check_weekly_operation_status_nofail.json`                                                                                                                                                                      |
| 2026-04-07        | 2026w14    | shrink             | rollback_roi_streak_warn | warn                   | **P0-B 継続監視**（2026w15 未到達時の再確認）。`check-weekly-operation-status` + `--no-fail-on-check`。スナップショット: `status_snapshots/20260407_p0b_2026w14_check_weekly_operation_status.json`。`recommended_action_allowed` ok、**`stop` 非再発**。`overall_ok=false` は §3.7.2 と同様に解釈する。                                                                                                                                                                                    |
| 2026-04-11        | 2026w14    | shrink             | rollback_roi_streak_warn | warn                   | **待機中の再スナップショット**（`2026w15` 成果物未到達）。`check-weekly-operation-status` + `--no-fail-on-check`。`status_snapshots/20260411_p0b_2026w14_check_weekly_operation_status.json`。`overall_ok=false`・`recommended_action_allowed` ok（`stop` ではない）。                                                                                                                                                                                                                      |
| 2026-04-16        | 2026w15    | shrink             | rollback_roi_streak_warn | warn                   | **P0-A 実施**（`test_end=2026-04-12` へ延長）。c02 Stage1 `20260416-003028`、stepe `20260416-010616`。確定オッズ `full_confirmed_odds_p0a_2026w15_test_end_20260412.csv`（strict・`missing_keys=0`）。`run-weekly-pipeline` + `--confirmed-odds-source` 同上。`mvp_weekly/2026w15.json`。`check-weekly-operation-status` は `overall_ok=true`。スナップショット: `status_snapshots/20260416_p0a_2026w15_check_weekly_operation_status.json`。ログ: `artifacts/p45_runs/p0a_2026w15_*.log`。 |

#### P0-A 実施記録（2026w14）

| 手順                | 結果                                                                                                                                                                                         |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データ到達確認      | メタ CSV 週次事前チェック **682 行**（ISO 週 2026-03-30〜2026-04-05）。全量確定オッズの strict 再 export は**不要**（パイプラインが週次 `build-confirmed-odds-source` で `missing_after=0`） |
| 週次パイプライン    | **成功**（primary + shadow）。`2026w14_predictions_meta_week.csv`、`correction_factor_2026w14_week_only`、`2026w14.json`、`progress.json` 更新                                               |
| 推奨アクション      | **`recommended_action=shrink`**、`rollback_reason=rollback_roi_streak_warn`、`rollback_status=warn`（`2026w14.json`）                                                                        |
| `race_decision.csv` | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260407-062322/race_decision.csv`（48 レース）                                                                  |
| no-bet 内訳（券種） | `no_bet_reason_by_type_detail.csv` 上 **2026w14**: `exacta` / `show` / `trio` / `wide` が各 1 件 **`min_confidence_gap`**（他週行と併記）                                                    |
| ヘルスチェック      | `overall_ok=false` だが **`stop` ではない**。監査用 JSON は `--no-fail-on-check` で上記スナップショットに保存済み                                                                            |

#### P0-A 実施記録（2026w15）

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

#### 2026w14 続き: `overall_ok=false` の解釈と多週 shadow（項 2）

| 項目             | 内容                                                                                                                                                                                                                                                               |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 解釈の正本       | `operations-guide.md` **§3.7.2** を追加した。`cf_drift_rate` が **NaN** の週は `cf_drift_rate_not_exceeded` が偽になりうる。`recommended_action` が `shrink` で **`stop` でない限り** P0 運用ゲートとは別に、`overall_ok` は厳格自動チェックの総合フラグとして扱う |
| `n_bets` 低位    | `n_bets_not_too_low` が偽になりうる。`shrink` と併せて次週 P0-A で観測                                                                                                                                                                                             |
| 多週 shadow 既定 | `run_weekly_shadow_batch` の省略時既定を **`--week-from 6` / `--week-to 14`**（**2026w06〜w14**、9 週。`predictions_meta` の先端に整合）。軽量監査の再実行出力: `shadow_comparison/runs/2026w06_w14_judgment_20260407/`（`summary.md` 集約）                       |

#### 2026w14 運用フォロー記録（項 2・実施）

| 記録日 (UTC 目安) | 判断・操作                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-07        | **`shrink` を次週 P0-A（2026w15 到達後）まで継続**と記録する。`2026w14.json` の `operation_recommendation.recommended_bet_size_scale=0.5` を正とする。`rollback_reason=rollback_roi_streak_warn` は **warn** 帯であり **stop 系への再遷移ではない**（P0 完了条件を満たす）。`check-weekly-operation-status` の `overall_ok=false` は `operations-guide.md` §3.7.2 のとおり（補正 NaN 週・`cf_drift_rate` 比較・件数低位）と整合し、**単独では追加の緊急停止を要しない**と判断する。多週 shadow（`shadow_comparison/runs/2026w06_w14_judgment_20260407/summary.md`）は **候補(維持可)** のままとし、当面 primary / stepe レーンの切替えは行わない。**FastAPI バックエンドは `_portfolio_params_cache` 反映のため再起動済み**（`single_race_objective_or_hit_weight` 変更の取り込み確認）。 |

#### P0-B.3 任意項目の採用方針（合意済みデフォルト）

以下は **コード変更なし**の運用解釈として固定する。仕様を変える場合は本節と `operations-guide.md` §3.7.1 を同時更新すること。

1. **補正係数が NaN の週**（`roi_confirmed=0` 等）: **補正対象外**とみなす。前週係数の暗黙適用や 0 への丸めはしない。UI・集計では null/N/A 表示を前提とする。
2. **ゲート付き shadow**（`operations-guide.md` §3.6.3）: **設定変更直後・新週初回・インシデント調査時**に限り実施する。**平常監査は §3.6.2 の軽量バッチで足りる**とする（毎週の必須化はしない）。

### M6 フォロー（手続完了・運用チェックリストとの関係）

- **P0-A の `[ ]`**: **新週データ到達後にのみ**実施するテンプレートである。未到達週にチェックを付けないのが正しい。
- **新週到達軽確認（2026-04-16）**: DB `load_race_entries` にて **2026w16（2026-04-13〜19）は 0 行**（未到達）。c02 メタ CSV の `race_date` **最大 2026-04-12**。証跡: [`p26_week_arrival_probe_20260416.md`](../analysis/evidence/p26_week_arrival_probe_20260416.md)（`strategy-and-roadmap.md` 現在地項 10 と整合）。
- **T5-8**: ゲート記録手続と M3 位置づけを [`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §1 に固定済み。`uv run task analysis:p45-meta-main-lane-gate` で JSON/CSV を更新できる。
- **週次アンサンブル比率セレクタ**: P4-1 ではスコープ外。再開時の索引は同証跡 §2。
- **3 脚（LGBM+XGB+Cat）オフライン大規模バックテスト**: **2026-04-16〜17** Stage A/B 完走。**2026-04-19** 脚数切り分け実験（スパイン A: `sc_only`、スパイン B: c02）で **logloss は脚数によらず不変**（0.2055〜0.2057）、c02 では ROI +0.7pp / Sharpe 低下と確認。**棚上げ**とする。再開条件は新特徴・新モデル追加時（[`ensemble_leg_isolation_plan_20260419.md`](../analysis/evidence/ensemble_leg_isolation_plan_20260419.md) §9–§10）。
- **T3-5**: `strategy-and-roadmap.md` の正本同期ルール＋同証跡 §3。P4-3 トラックの「未完了タスク」ではない。
- **P4-4 単列 TOML**: **2026-04-10** に `profitability_runner` **11 本完走**（[`p44_sc_ablation_profitability_full_run_20260410.md`](../analysis/evidence/p44_sc_ablation_profitability_full_run_20260410.md)）。設定の `load_config` 妥当性は `tests/unit/test_p45_profitability_toml_load.py`。実走後は **`artifacts/models` が最終ランで上書き**される点に注意する。
- **P4-4 段階 2（組み合わせ 3 本）・baseline fair メタ・ポートフォリオ プロキシ**: **2026-04-10〜11** の実走と数値の集約は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)（`analysis:generate-p44-stage2-combination-configs`、`p44_run_ablation_meta_chain.py --include-baseline`、`analysis:p44-portfolio-from-predictions`）。**本番 `unified_opt_best_t67_fsd21` と `p44_stage2_high_n_cell` の Stage1 比較（載せ替え前）は同証跡 §4**。
- **P4-4 c02 追加探索（2026-04-19）**: c02 ベースで (A) `sc_equipment_change` 追加落とし（ROI 1.034・−10.1pp）、(B) `include_prev_k_pilot = true`（ROI 1.047・−8.8pp）を検証。**いずれも現行 c02（ROI 1.135）より劣化**。logloss は全条件 0.2056〜0.2057 で不変。**c02 列構成は当面維持**。証跡: [`feature_exploration_c02_20260419.md`](../analysis/evidence/feature_exploration_c02_20260419.md)。**残タスク（任意）**: 異なる列の組み合わせ落とし・非 sc 系新特徴・expanded/odds 格子の再検証は新仮説が立った場合に着手。
- **P4-4 c02 採用（§3.4）**: 進行記録 [`p44_c02_adoption_section34_20260411.md`](../analysis/evidence/p44_c02_adoption_section34_20260411.md)。**公平比較用メタ鎖（A〜D）**再現: `uv run python scripts/p44_run_ablation_meta_chain.py --manifest configs/backtest/p44_c02_adoption_meta_manifest.csv --include-baseline --fair-compare --meta-dataset-dir artifacts/meta_dataset/p44_c02_adoption --meta-generated-dir artifacts/p44_c02_adoption_meta_generated --meta-output-root artifacts/meta_model/p44_c02_adoption_chain`。**本番主レーンメタ（E）**: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` の `input_path` は **c02 メタ CSV**（証跡 §E）→ `uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`。Stage1 同期後は **`docker compose restart api`**（`operations-guide.md` §5.1.3）。**パイプライン予測の自動解決**は `VANGUARD_PIPELINE_PREDICTIONS_META_RUN_NAME`（主レーン `[run].name` と一致・既定あり）。監査でファイル固定するときのみ `VANGUARD_PIPELINE_PREDICTIONS_PATH` を使う（`operations-guide.md` §5.4.1）。**`build_meta_dataset` を本番第1段列に揃える `--config`** は `unified_opt_best_t67_fsd21.toml` ではなく **c02 `high_n_cell` TOML**（`unified_opt_best_t67_fsd21.toml` 先頭コメント）。**shadow（stepe）再整合（§H）**: `strategy-and-roadmap.md` M6-1 の stepe 手順または証跡 **§H**（`t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv` 再生成 → `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml` で `meta-model-run`）。**`min_bets=150` 維持下での Stage1 ゲート再現 TOML 正本**は `configs/backtest/p44_stage2_high_n_cell/*_ev030_slip003.toml`（`methodology-and-metrics.md` §5.3.2・§5.3.4 項 5・証跡「正本ポリシー」）。**Stage1 `ev_thresholds` 下端拡張（§1.1）**の TOML は `configs/backtest/p44_stage2_ev_threshold_low_extend/*_ev_lo2.toml`。**`min_odds` 感度（§1.2）**は `configs/backtest/p44_stage2_min_odds_sensitivity/*_min_odds_250.toml`。**`odds_slippage_rates` に 0.04 追加（§1.3）**は `configs/backtest/p44_stage2_slippage_extend/*_slip004.toml`。**`min_bets` 緩和・`best_selection` 件数寄り（§1.4・探索専用）**は `configs/backtest/p44_stage2_gate_explore/`。

## 実行コマンド

| 用途                          | コマンド                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 品質一括                      | `uv run task quality`                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 型チェック                    | `uv run task typecheck`                                                                                                                                                                                                                                                                                                                                                                                                                    |
| テスト                        | `uv run task test`                                                                                                                                                                                                                                                                                                                                                                                                                         |
| 週次実行（primary + shadow）  | `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --count-for-cg1`                                                                                                                                       |
| 週次判定確認                  | `uv run task analysis:check-weekly-operation-status -- --week-label "<YYYYwWW>"`（スナップショットのみ: `--output-json <path> --no-fail-on-check`）                                                                                                                                                                                                                                                                                        |
| 帯別スリッページ再キャリブ    | `uv run task analysis:calibrate-band-slippage -- --audit-path "<slippage_band_audit.csv>" [--run-name-regex "<re>"] [--min-bets-per-band 30] --output-path "<json>"`（手順・正本 CSV 例: [`slippage-30plus-recalibration-20260330.md`](../analysis/evidence/phase45/slippage-30plus-recalibration-20260330.md) §6）                                                                                                                        |
| 多週 shadow 監査              | `operations-guide.md` §3.6（`--comparison-output-dir`、長期 `WEEKS`、運用ゲート付き例）。`uv run task analysis:run-weekly-shadow-batch -- ...`                                                                                                                                                                                                                                                                                             |
| メタ再学習                    | `uv run task analysis:meta-model-run -- --config <TOML>`                                                                                                                                                                                                                                                                                                                                                                                   |
| P4-4 メタ鎖（本番近似）       | `uv run task analysis:p44-ablation-meta-chain -- [--dry-run] [--fair-compare] [--include-baseline]`（`methodology-and-metrics.md` §5.3.2 段階 1b・[`p44_sc_ablation_meta_proximate_20260411.md`](../analysis/evidence/p44_sc_ablation_meta_proximate_20260411.md)・段階 2 横断は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)）                                           |
| P4-4 段階 2 TOML 生成         | `uv run task analysis:generate-p44-stage2-combination-configs`（`configs/backtest/generated_p44_sc_ablation_stage2/manifest.csv`）                                                                                                                                                                                                                                                                                                         |
| P4-4 ポートフォリオ プロキシ  | `uv run task analysis:p44-portfolio-from-predictions -- --predictions <predictions.csv> --output-dir <dir> [--split-date <YYYY-MM-DD>]`（8 券種・[`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) §3・§3.2）                                                                                                                                                                  |
| 単レース決済・連系補助        | `uv run task analysis:export-settlement-payouts-supplement -- --predictions-path <predictions.csv> --output-path <combo.csv>` → `analysis:single-race-opt-experiments` に `--with-settlement --settlement-payouts-csv <combo.csv>`（詳細は `optimization-design.md` §6.3）                                                                                                                                                                 |
| MVP 週次サマリ再生成          | `uv run python scripts/mvp_weekly_summary.py --week-label "<YYYYwWW>" --run-meta-path <run_meta.json> --correction-summary-path <summary.json> [--count-for-cg1] [--metrics-by-bet-type-path <json>] [--progress-path ...]`。**直前週の** `mvp_weekly/<week>.json` の `run_meta_path` / `correction_summary_path` を流用するとよい（[`local_ops_closure_batch_20260411.md`](../analysis/evidence/local_ops_closure_batch_20260411.md) §2） |
| progress 週範囲スライス       | `uv run task analysis:extract-progress-entries-by-week -- --input-path <progress.json> --output-path <out.json> [--week-from <YYYYwWW>] [--week-to <YYYYwWW>]`（guardrail 比較週の揃え・[`local_ops_closure_batch_20260411.md`](../analysis/evidence/local_ops_closure_batch_20260411.md) §4）                                                                                                                                             |
| shadow 週次比較レポート再集計 | `uv run task analysis:build-shadow-weekly-comparison-report`（`*_shadow_comparison.csv` から `summary.md` / `summary.csv` を再生成）                                                                                                                                                                                                                                                                                                       |

### 詳細実験コマンド索引（archive 完全転記）

運用正本の可読性を保ちながら、archive 由来の再現コマンド識別子を欠落なく保持するための索引である。

```bash
# 週次・監査
uv run task analysis:calibrate-band-slippage -- --audit-path <slippage_band_audit.csv> --run-name-regex "<re>" --min-bets-per-band 30 --output-path <json>
uv run task analysis:check-backtest-data-readiness -- --config <TOML>
uv run task analysis:build-shadow-weekly-comparison-report -- --week-from <YYYYwWW> --week-to <YYYYwWW>
uv run python scripts/mvp_weekly_summary.py --week-label <YYYYwWW> --run-meta-path <run_meta.json> --correction-summary-path <summary.json> --count-for-cg1
uv run task analysis:extract-progress-entries-by-week -- --input-path <progress.json> --output-path <sliced.json> --week-from <YYYYwWW> --week-to <YYYYwWW>
uv run task analysis:build-shadow-weekly-comparison-report
# validate-single-race-shadow-guardrails: 既定 --min-n-bets-ratio 0.5。採用ラインは本書 P2-7.1
uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path <primary_progress.json> --shadow-progress-path <shadow_progress.json> --week-from <YYYYwWW> --week-to <YYYYwWW> --output-json <path> [--no-fail-on-check]
uv run task analysis:single-race-opt-experiments -- --config <TOML>
uv run python scripts/check_weekly_operation_status.py --week-label <YYYYwWW>
uv run python scripts/run_weekly_pipeline.py --week-label <YYYYwWW> --run-config-path <primary.toml> --shadow-config-path <shadow.toml>

# P4-1（旧 P2-4 含む）/ P3-4 探索
uv run task analysis:screening-ensemble
# 3 脚 Stage A 粗スクリーニング（LGBM 重み × Cat 副系シェア、T1-5 外はスキップ）— 詳細は p41_three_leg_backtest_plan_20260411.md §3 フェーズ 1
uv run task analysis:screening-ensemble -- --include-xgboost --lgbm-weights 0.7 0.8 0.9 0.92 0.94 0.96 0.98 --catboost-share-grid 0.3 0.5 0.7 --output-dir artifacts/feature_exploration/ensemble_screening_3leg
# 3 脚 profitability 格子 TOML 生成（`configs/backtest/generated_ensemble_three_leg/*.toml` は gitignore・manifest は同ディレクトリ）
uv run task analysis:generate-ensemble-three-leg-configs -- --strategy-1x1
uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/ensemble_three_leg/unified_opt_best_t67_fsd21_three_leg_phase0_w090_s050.toml --output-root artifacts/backtest
# 順次パイプライン (phase0 / screening / generate / phase2 を --steps で指定。既定は screening,generate。--dry-run でコマンドのみ)
uv run task analysis:ensemble-three-leg-pipeline -- --dry-run --steps phase0,screening,generate,phase2
uv run task analysis:ensemble-three-leg-pipeline -- --steps screening,generate
# phase2: 先に generate 後、`--phase2-limit 3` などで manifest 先頭から profitability_runner を連続実行
uv run python scripts/run_ensemble_three_leg_pipeline.py --steps phase2 --phase2-limit 3 --output-root artifacts/backtest
# phase2 再開: 先頭 N 行をスキップして残りだけ実行 (--phase2-limit -1 で offset 以降すべて)
uv run python scripts/run_ensemble_three_leg_pipeline.py --steps phase2 --phase2-offset 3 --phase2-limit -1 --output-root artifacts/backtest
# PASS 6 セルのみ本番相当戦略グリッドで phase2（出力先 manifest は別ディレクトリ）
uv run python scripts/generate_ensemble_three_leg_profitability_configs.py --output-dir configs/backtest/generated_ensemble_three_leg_pass_full_strategy --only-run-names unified_opt_best_t67_fsd21_3leg_w094_s070 unified_opt_best_t67_fsd21_3leg_w092_s050 unified_opt_best_t67_fsd21_3leg_w094_s050 unified_opt_best_t67_fsd21_3leg_w090_s030 unified_opt_best_t67_fsd21_3leg_w096_s050 unified_opt_best_t67_fsd21_3leg_w094_s030
uv run python scripts/run_ensemble_three_leg_pipeline.py --steps phase2 --phase2-limit -1 --manifest configs/backtest/generated_ensemble_three_leg_pass_full_strategy/manifest.csv --output-root artifacts/backtest
uv run python scripts/screening_meta_single_columns.py --config <TOML> --candidate-columns-csv <csv> --candidate-field column_name --output-dir <out_dir>
uv run python scripts/screening_meta_feature_groups.py --config <TOML> --output-dir <out_dir>
uv run python scripts/build_feature_selection_decision_table.py --input-dir <out_dir> --output-path <table.csv>
uv run python scripts/screening_sklearn_reference_selectors.py --train-end-date <YYYY-MM-DD> --output-dir <out_dir>

# P3-5 / P3-6 蒸留・可変重み
uv run python scripts/run_p3_5_distillation_baseline.py
uv run python scripts/evaluate_p3_5_distillation_acceptance.py
uv run python scripts/run_p3_5_predictions_redesign.py --predictions-path <predictions.csv> --seed <seed> --output-dir <out_dir>
uv run python scripts/select_p3_6_dynamic_blend_weight.py --report-json <report.json> --output-json <dynamic_weight_selection.json>
uv run python scripts/validate_single_race_shadow_guardrails.py --primary-progress-path <primary_progress.json> --shadow-progress-path <shadow_progress.json> --output-json <validation.json>
uv run python scripts/run_single_race_opt_experiments.py --config <TOML>

# P4-4 単列 ablation → メタ鎖（本番近似・DB 要・長時間）
uv run task analysis:p44-ablation-meta-chain -- --dry-run
uv run task analysis:p44-ablation-meta-chain -- --fair-compare
uv run task analysis:generate-p44-stage2-combination-configs
uv run python scripts/p44_run_ablation_meta_chain.py --manifest configs/backtest/generated_p44_sc_ablation_stage2/manifest.csv --include-baseline --fair-compare
uv run task analysis:p44-portfolio-from-predictions -- --predictions <predictions.csv> --output-dir artifacts/portfolio_opt/p44_proxy/<label>
uv run task analysis:p44-portfolio-from-predictions -- --predictions <predictions.csv> --output-dir artifacts/portfolio_opt/p44_proxy_split20250401/<label> --split-date 2025-04-01

# 最適化・分析補助
uv run task analysis:run-m3-flow -- --jobs 4 --trials 30
uv run python scripts/run_m3_calibration_optimization.py --config <TOML>
uv run python scripts/analyze_slippage.py --predictions <predictions.csv> --output-dir <out_dir>
uv run python scripts/evaluate_runtime_profile_replay.py --config <profile.toml> --week-from <YYYYwWW> --week-to <YYYYwWW>
uv run task analysis:check-rolling -- --config <TOML> --predictions <predictions.csv> --window-weeks 8 --strict
uv run python scripts/run_seed_robustness.py --config <TOML>
```

## 完了条件

### P0（新週到達後）

1. `weekly_summary` と `progress.json` が対象週で更新されること
2. `traceability.data_range` が対象週を指し、`monitoring_status=ok` を維持すること
3. `recommended_action` が `continue` または `shrink` であること（`stop` でないこと）
4. `rollback_reason` が `*_streak` の stop 系へ再遷移していないこと

### P1（監査・深化・オンデマンド）

カレンダー週ごとに以下 4 作業を**すべて完了することを義務付けない**。新週到達ごとの **P0** が運用ゲートの正である。以下は**メタ再学習・設定変更・合議・インシデント調査**など、必要になったときに実施する（多週比較の正本はバックテスト・shadow バッチのいずれかでよい）。

1. 週次パイプラインに相当する更新が必要な場合の primary/shadow 実行（通常は P0 に包含）
2. 多週 shadow または履歴レンジにわたる比較（`operations-guide.md` §3.6）
3. メタ再学習（スケジュールまたは変更駆動）
4. 閾値/合議確認

完了の目安:

1. 実施した作業に対応する成果物（`mvp_weekly/<week>.json`、`shadow_comparison/summary.md`、`run_meta.json` 等）が更新されていること
2. 監査結果で NG がある場合は理由を記録し、次の新週または再実行の条件を明記すること

#### P1 作業と完了判定（参照）

| ID   | 作業                     | 完了判定（実施した場合）                  |
| ---- | ------------------------ | ----------------------------------------- |
| P1-1 | 新週パイプライン（運用） | P0 と同様に `mvp_weekly/<week>.json` 更新 |
| P1-2 | 多週 shadow 監査         | `shadow_comparison/summary.md` 更新       |
| P1-3 | メタ再学習               | 新しい `run_meta.json` 生成               |
| P1-4 | 閾値/合議確認            | 集約比較の判定列更新                      |

## 残課題

### P2（運用強化）

- `P2-4`: **P4-1 に統合**（旧タイトル: CatBoost アンサンブル推論バンドル設計）。CatBoost 単脚の切り分けログは本書「詳細実施ログ」内の **P2-4** 見出しを参照。今後の実装・比率最適化・XGB 追加は `docs/spec/future-work-track.md` §3 の **T1-x** のみを正本とする
- `P2-6`: **`single_race_opt` 運用仕上げ（完了・2026-04-11 正本同期）**。実装・プリセット外部化・監査ログは完了済みである。手順・Step チェックの転記は `docs/analysis/evidence/archive/next-actions.md` §P2-6（全 Step 済）および `docs/analysis/evidence/single-race-mode-integration-20260331.md`。`operations-guide.md`（単体モード監査・**§5.2.1** Step5 guardrail）と `docs/spec/webui-guide.md`（`strategy_mode`・プリセット正本）と矛盾しないことを正本とする
- `P2-7`: **専用予測モデル再最適化 — Step1〜4・オフライン検証は完了**。残るのは **Step5（段階導入の運用証跡）**のみである。実装・コマンド・週次 JSON 記録の正本は `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md`。**新週ごとの必須化はしない**が、`milp` 等を評価するときは下記 **P2-7.1** を実施し、判定を 1 行でも evidence に残す
- `P2-8`: UI 分前バケット + オッズ帯補正の運用化（完了）

#### P2-7.1 Step5 運用チェックリスト（`single_race_opt` 段階導入）

**目的**: `long_horizon` への副作用なく、`selector_mode`（例: `milp`）の効果を週次成果物で追跡する。`P0-A` の週次パイプラインと**同じ `week-label`**でよい。

**進行メモ（2026-04-16）**: `mvp_weekly/2026w15.json` は **P0-A 実施済み**（本書「P0-A 実施記録（2026w15）」）。**2026w16** 到達後の Step1 は **到達週の `run-weekly-pipeline` と同時に** `--single-race-selector-mode milp` を付けてよい（P0-B.1 の `week-label` を **2026w16** に合わせる）。直前週のヘルス再確認は `status_snapshots/20260416_p0a_2026w15_check_weekly_operation_status.json`（`2026w15`・`stop` 非再発）。

**実施メモ（2026-04-16・P2-7.1 項 1/2/4/5）**: **多週 shadow** を **2026w06〜w15** で `analysis:run-weekly-shadow-batch` 実行（出力 `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w06_w15_audit_20260416/`）。続け **2026w15** に `run-weekly-pipeline` + `--single-race-selector-mode milp` を試行し、`validate-single-race-shadow-guardrails` を **greedy バックアップ対 milp 後**で JSON 出力（`artifacts/p45_runs/validate_single_race_milp_*_20260416.json`）。試行後 **`progress.json` / `2026w15.json` は greedy に復元**し、続け **milp なしで `run-weekly-pipeline`（2026w15）を再実行**して週次 CSV と `run_meta` を整合（`artifacts/p45_runs/run_weekly_pipeline_2026w15_greedy_realign_20260416.log`）。証跡: [`step5_shadow_milp_audit_20260416.md`](../analysis/evidence/step5_shadow_milp_audit_20260416.md)。

**採用ライン（合議推奨・2026-04-11）**

- **ゲートに使う progress**: 同一 `week-label` の **`run-weekly-pipeline` で生成した primary / shadow** の `progress`（累積 JSON の任意突合はオフライン記録用に限定）。
- **数値**: `validate_single_race_shadow_guardrails.py` の **`--min-n-bets-ratio` 既定は `0.5`**（P3-6・Step5-4 と整合）。より厳しい実験線は `--min-n-bets-ratio 0.8` を明示する。
- **週次の過小化**: 複数週では Step5-4 どおり `--min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2` を付与する。
- **導入週**: `milp` 検証時は `--require-dynamic-blend-monitoring`・`--dynamic-monitoring-from-week`・`--expected-selector-mode milp` をテンプレに従い付与する（`next-actions.md` §P3-5 Step5-4）。
- **厳格ゲート**: `overall_ok=false` でブロックする運用では **`--no-fail-on-check` を付けない**。オフライン・履歴 JSON だけの突合は `--no-fail-on-check` で JSON を残す。

1. [x] 週次パイプラインに `--single-race-selector-mode <greedy|milp>` を付けて実行する（primary/shadow の TOML は P0-B.1 と同様）（**2026-04-16**: **2026w15** で **milp** 試行・上記実施メモ）
2. [x] `mvp_weekly/<week>.json` の `single_race_opt_monitoring.selector_mode` が投入値と一致することを確認する（試行中 **milp** を確認後、正本を greedy に復元）
3. [x] API 実運用で `single_race_opt` を試す場合は `strategy_summary.strategy_mode`・`objective_score`・ログの `selector_mode` / `expected_profit_*` / `gate_reasons` を記録する（**2026-04-16**: ユーザー報告の **API 再起動後**、手元から `127.0.0.1:8000` は未接続のため **サービス層**で `get_single_race_option_presets` / `read_single_race_ui_overrides_envelope` を読取り、JSON を `artifacts/p45_runs/p27_item3_*_20260416.json` に保存。証跡: [`p27_item3_single_race_service_readiness_20260416.md`](../analysis/evidence/p27_item3_single_race_service_readiness_20260416.md)。**実 HTTP の predict 記録**は稼働ホストで別途実施する）
4. [x] `uv run task analysis:validate-single-race-shadow-guardrails -- ...` で `long_horizon` 側の回帰が許容内であることを確認し、出力 JSON のパスを evidence に残す（既定 `--min-n-bets-ratio 0.5`・複数週は上記 **採用ライン**の週次キャップ。導入週テンプレは `next-actions.md` §P3-5 Step5-4）。**スナップショットのみ**残す場合は `--no-fail-on-check`（[`local_ops_closure_batch_20260411.md`](../analysis/evidence/local_ops_closure_batch_20260411.md) §3）（**2026-04-16**: `artifacts/p45_runs/validate_single_race_milp_*_20260416.json`・**`overall_ok=true`**）
5. [x] 継続・保留・巻き戻しの判断を `docs/analysis/evidence/` の既存メモに追記するか、本書の rollback 表近傍に 1 行メモする（**2026-04-16**: [`step5_shadow_milp_audit_20260416.md`](../analysis/evidence/step5_shadow_milp_audit_20260416.md)・本節 **実施メモ**）

```bash
# 例: P0-B.1 の week-label / TOML をそのまま流用（selector のみ追加）
uv run task analysis:run-weekly-pipeline -- \
  --week-label "2026w16" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w15_test_end_20260412.csv" \
  --single-race-selector-mode milp \
  --count-for-cg1
```

#### P2 再開条件（共通）

1. `rollback_*_streak` が stop 条件へ再遷移していないこと
2. 運用を再開する各**新週**の P0 で `recommended_action != stop` であること（未到達週の空実行は不要）

### P3（研究）

- `P3-3`: **30+ オッズ帯スリッページ再調整（トラック完了・2026-04-11）**。主レーン week_only 監査 w11–w14 を統合し `calibrate-band-slippage` で再評価、`30+` は **`0.03` 維持**（母数不足）。証跡: `docs/analysis/evidence/phase45/slippage-30plus-recalibration-20260330.md` §6。帯別以外の切り口では `analyze_slippage.py`（本書「詳細実験コマンド索引」）を参照する
- `P3-4`: 全カラム探索 **第2波バッチは完了**（2026-03-31 実施）。**結論**: shadow では主系との差分がほぼなく、13 週比較では再現性不足のため**主系昇格は保留・現状維持**とする。詳細は本書「詳細実施ログ」**P3-4** および `docs/analysis/evidence/phase45/full-column-wave2-t67-20260331.md`。**再開**は新仮説・特徴・週レンジ・合議で別途切り出す
- `P3-5`: **運用採用ラインは完了**（`teacher_aux_blend + dynamic weight` の週次接続・監査は **P3-6 完了**に含む）。**当初スコープの「単一モデルで primary 相当を全面再現」**は未達であり、pure-student 純化は **No-Go** とした。**補助分類器依存の追加削減**は任意の研究ペンディング（詳細ログは本書 **P3-5**、`docs/analysis/evidence/archive/next-actions.md` §P3-5）
- `P3-6`: 可変重み + 監査強化（完了）

#### P3 重点監視

- 本番運用は **`teacher_aux_blend + dynamic weight`（P3-6）** を正とし、pure-student 系は採用しない
- `P3-6` は `mean_n_bets_ratio >= 0.5` と `additional_stop_weeks <= 0` を監査基準とする
- `P3-5` の「単一モデル純化」を再開するときは `next-actions.md` §P3-5 の再開条件に従う

### P4（中長期・設計拡張）

**詳細タスクの正本は `docs/spec/future-work-track.md`** とする。P0〜P3 が安定運用を阻害しないタイミングで切り出す。

| ID     | 概要                                                                                                                                                                                                                                                                             |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `P4-1` | LightGBM 主軸の **XGBoost・CatBoost アンサンブル**と **オフライン合成比率探索**（**2026-04-11 トラック完了**・`future-work-track.md` §3.3。週次自動セレクタはスコープ外。**旧 P2-4 を包含**）                                                                                    |
| `P4-2` | **JRA 8 券種**を設計中心に据えた推奨・ポートフォリオ・API 契約（**2026-04-11 トラック完了**・`future-work-track.md` §4.3。ゲート数値は [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md)）（§4） |
| `P4-3` | **再学習プロトコル**の明確化・チェックリスト正本化・バッチ実行の容易化（**2026-04-11 トラック完了**・`future-work-track.md` §5.4。**T3-5** は M6 横断の継続義務）（§5）                                                                                                          |
| `P4-4` | テキスト関連特徴を **グループ一括ではなく列単位**で採否（**2026-04-11 トラック完了**・`future-work-track.md` §6.3・[`p44_p45_p4_track_closure_20260411.md`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md)）（§6）                                                   |
| `P4-5` | Stage1 + メタの **特徴量選択全面見直し**（**2026-04-11 トラック完了**・`future-work-track.md` §7.3。**T5-8** は任意・M3。正本: `feature-selection-protocol.md`）（§7）                                                                                                           |

**P4 前進メモ（2026-04-10 〜 2026-04-11）**: **P4-3** の R0〜R5 は [`operations-guide.md`](operations-guide.md) **§5.0**（T3-1）。**`analysis:retrain-stack` は当面追加しない**（T3-2・§5.0.3）。**T3-3/T3-4** は **§5.0.4** および R1〜R4 の先頭 structlog で完了（2026-04-11）。**P4-2** の **T2-3 / T2-5 コア / T2-6**（ラベル同期）・**`bet_recommendation_score`（8 券種・枠連・§5.7）**と **P4-4** の **T4-1 / T4-3（段階 1）**は `future-work-track.md` で**実装済みタスクとして完了**に整理済み（要約 [`results-history.md`](../history/results-history.md) **§6.6**）。**P4-4** T4-4〜T6 は [`methodology-and-metrics.md`](../spec/methodology-and-metrics.md) **§5.3.2〜5.3.4** と [`p44_t4_ablation_screening_template_20260410.md`](../analysis/evidence/p44_t4_ablation_screening_template_20260410.md)（単列 ablation 設定 **11 本**・`analysis:generate-p44-structured-comment-ablation-configs`）。**P4-2** T2-1 / T2-2（データ）: [`p42_t2_frame_quinella_db_survey_20260410.md`](../analysis/evidence/p42_t2_frame_quinella_db_survey_20260410.md) — **DB 実測済み**、枠連払戻・枠連オッズは **`quinella_bracket`**（§3）。**契約**: [`api-and-data-contract.md`](../spec/api-and-data-contract.md) **§5.3**。**T2-2**: `frame_quinella`・`NoBetReasonCode`・評価の `quinella_bracket` 分離まで実装済み。**T2-3**: 枠連候補・`load_quinella_bracket_odds`・`load_quinella_bracket_odds_for_prediction_dataframe`（週次）/ `..._for_prediction_csvs`（`portfolio_optimizer`・`portfolio_simulator`・再現・domain_guard・M3 legacy 比較）→ `simulate_windows`、推奨スコア Plackett-Luce の枠連は馬番→枠写像済み。**T2-5（一部）**: `load_quinella_bracket_payouts`・決済ヘルプ明示。**T2-4 / T2-4b（2026-04-11 まで）**: `optimization-design.md` §4.1・§6.3・用語、`portfolio_optimizer` / `portfolio_repro_runner`、`strategy-and-roadmap.md` 補足履歴を実装・8 `BetType` に同期。**本番枠連重み**: `best_portfolio_config.toml` に **`w_frame_quinella = 0.12`** 等を反映済み（2026-04-11・`api-and-data-contract.md` §5.3.2）。**P4-1** **トラック完了**（2026-04-11・`future-work-track.md` §3.3・[`p41_p4_1_track_closure_20260411.md`](../analysis/evidence/p41_p4_1_track_closure_20260411.md)・`analysis:screening-ensemble`）。**P4-2** **トラック完了**（§4.3・[`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md)）。**P4-3** **トラック完了**（§5.4・**T3-5** は M6 横断の継続義務）。**P4-4** / **P4-5** **トラック完了**（§6.3・§7.3・[`p44_p45_p4_track_closure_20260411.md`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md)・**T5-8** は任意）。方針 T1-1: [`p41_t1_xgboost_adoption_memo_20260410.md`](../analysis/evidence/p41_t1_xgboost_adoption_memo_20260410.md)。**P4-2（枠連）の実装進捗の英覧**: [`api-and-data-contract.md`](../spec/api-and-data-contract.md) **§5.3.2**（キュー正本は引き続き `future-work-track.md` §4）。いずれも `future-work-track.md` を更新済みである。

#### P4-5（特徴量選択）作業チェックリスト

詳細・根拠・TE 注意事項は **`docs/spec/feature-selection-protocol.md`** を正本とする。以下はキュー用の抜粋である。

- [x] **T5-0** DB 棚卸し: `uv run task analysis:report-feature-inventory-loader-gap` → `artifacts/feature_exploration/p45_*.csv`（手順は証跡 §5・`feature-selection-protocol.md` §2.1）
- [x] **T5-1** 実験計画（期間・合格指標・4 セル格子）を `docs/analysis/evidence/` に 1 枚置く → [`p45_p44_feature_work_plan_20260407.md`](../analysis/evidence/p45_p44_feature_work_plan_20260407.md) §1
- [x] **T5-2** ベースライン Stage1 TOML（パス・`test_end`・`[model]` 主要フラグ）を記録する → 同ファイル §2
- [x] **T5-3（設定）** 格子 A〜D 用 TOML: A は既存 `unified_opt_best_t67_fsd21.toml`、B〜D は `configs/backtest/unified_opt_best_t67_fsd21_p45_cell_*.toml`（`load_config` 検証済み）。手順・表は [`p45_p44_feature_work_plan_20260407.md`](../analysis/evidence/p45_p44_feature_work_plan_20260407.md) §1.3・§4
- [x] **T5-3（実行）** 4 セル + prev_k ON 4 本の `profitability_runner` 完走。`predictions.csv` パスは [`p45_p44_feature_work_plan_20260407.md`](../analysis/evidence/p45_p44_feature_work_plan_20260407.md) §4.3 および [`p45_stage1_grid_results_20260408.md`](../analysis/evidence/p45_stage1_grid_results_20260408.md) §2。初回中断時の再開: `scripts/run_p45_steps_1_and_2_resume_from_cell_c.sh`、ログ例: `artifacts/p45_runs/p45_resume_20260407T223743Z.log`
  - 一括（8 本）: `uv run task analysis:p45-stage1-grid-and-prevk`（[`p45_stage1_grid_and_prev_k_runbook.md`](../analysis/evidence/p45_stage1_grid_and_prev_k_runbook.md) §5）
- [x] **T5-4** メタ鎖: `uv run python scripts/p45_run_step3_meta_chain.py --scenarios all`（格子のみなら `uv run task analysis:p45-meta-from-latest-grid`）。出力: `artifacts/meta_model/p45_chain/meta_p45_*/20260408-*`、`artifacts/meta_dataset/p45_from_stage1/`
- [x] **T5-5** `methodology-and-metrics.md` §3.1 に基づく**本対照・採否確定**（**中間**: [`p45_t5_metrics_20260408.md`](../analysis/evidence/p45_t5_metrics_20260408.md)・`uv run task analysis:p45-t5-collect-metrics`。**棚卸し**: [`p45_t5_task_queue_20260409.md`](../analysis/evidence/p45_t5_task_queue_20260409.md)。**Step 4 採用確定（2026-04-09）**: **A0** — [`p45_step4_adoption_checklist.md`](../analysis/evidence/p45_step4_adoption_checklist.md) §5）
- [x] **T5-6** **A0** と `features.py` / `unified_opt_best_t67_fsd21.toml` / `methodology-and-metrics.md` §4.3 の**整合確認**（コード変更なし・§4.3 に採用正本を追記。完了形は [`p45_step4_adoption_checklist.md`](../analysis/evidence/p45_step4_adoption_checklist.md) §3）
- [x] **T5-7** **本番 primary メタ TOML**（`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`）の **`[data] input_path`** を **2026-04-10**、旧 `t67_fsd21_aligned_dm_tm_burden_split_odds.csv` から **A0 由来** `artifacts/meta_dataset/p45_from_stage1/unified_opt_best_t67_fsd21_meta_dataset.csv` に差し替え、`meta_model_runner` および **`run-weekly-pipeline`（`2026w14`・primary+shadow・`--count-for-cg1`）** を実行し `mvp_weekly/2026w14.json` の `run_meta_path` を `.../20260410-160039/` に更新した。前後比較は [`p45_a0_section34_progress_20260410.md`](../analysis/evidence/p45_a0_section34_progress_20260410.md) **§H.1**。**以後**メタ入力を変える場合は同 §**H.2** に従う。パイプラインは **券種校正（`artifacts/models`）を更新**するため、API 利用時は **`docker compose restart api`** を推奨（`operations-guide.md` §5.1.3）

#### P4-5 と週次運用（`feature-selection-protocol.md` §10）

- **本番レーン**: **新週到達後**の primary / shadow・`recommended_action` は本書「運用ポリシー」「現在地サマリ」「2026-04 追補」に従う。多週 shadow は必要時（`feature-selection-protocol.md` §10・`operations-guide.md` §3.6）。
- **P4-5 実験**: Stage1 格子・prev_k・`p45_chain` メタは **`docs/analysis/evidence/p45_stage1_grid_results_20260408.md`** と **`p45_step4_adoption_checklist.md`** を正本とし、本番 TOML へ取り込むまで週次パイプラインの入力に混ぜない。
- **rollback 注意**: `rollback_*` が `stop` に近い局面では、大規模な列変更（本トラックの採用確定まで）を一時停止する（§10・P4 着手前条件）。
- [x] **P4-4 並行（T4-1）**: テキスト由来モデル列の母集団を固定した → [`p45_p44_feature_work_plan_20260407.md`](../analysis/evidence/p45_p44_feature_work_plan_20260407.md) §3。以降の単列 ablation は T4-2〜 に従う
- [x] **P4-4 T4-2**: `structured_comment_keep_features` / `custom` の TOML 正本 → `methodology-and-metrics.md` §5.3.1
- [x] **P4-4 T4-3（段階 1）**: `uv run task analysis:generate-p44-structured-comment-ablation-configs` + 各 TOML に `profitability_runner`（実行・採否は DB 要・§3.1）

#### P4 着手前の推奨条件

1. 運用を継続する各**新週**で `recommended_action` が連続で `stop` に落ちていないこと（未到達週の空監査は不要）
2. 主レーン TOML と確定オッズの版が記録済みであること
3. トラックごとに `future-work-track.md` のタスク ID（T1-x … T5-x）を issue または execution-backlog 詳細ログへ紐付けること（P4-5 / P4-4 着手ブロック例: `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md`）

## 現在地サマリ（2026-04-11 更新）

- **プロダクト計画 M1〜M3・M5** は **マイルストーン完了**（O1〜O3・O5）と証跡化した（[`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md)）。週次運用自体は P0 / P1 で継続する。**T3-5** は変更時の文書同期義務であり単発クローズしない（同証跡 §7）
- 第1段（Stage1）は本番反映・推論バンドル化・整合テストを完了済みである
- 第2段（メタ）は `rollback_*_streak` 2段階化後、`shrink` 運用で継続監視中である
- **券種別校正**: 単勝・複勝・ワイド・馬連・馬単・三連複・三連単は Phase 1〜3 と a4-compare を完了し本番反映済みである。**API・ポートフォリオは 8 `BetType` に枠連を含み、本番 `best_portfolio_config.toml` で枠連の生重みを採用済み**（2026-04-11）。枠連の契約・実装英覧は `api-and-data-contract.md` **§5.3**・**§5.3.2**
- M1 は hard gate を撤回し、soft monitor 運用へ移行済みである
- **データ端延長（2026-03-29）**: 関連バックテスト TOML の `test_end` を揃え、確定オッズを **`race_entries.data_division='7'` ベース**で再エクスポートした（`uv run task analysis:export-confirmed-odds-for-predictions`、`--strict` で欠損ゼロ）。当時の成果物例: `artifacts/confirmed_odds/full_confirmed_odds_2023_20260329.csv`。**2026-04-05** に Stage1 再ラン後の `predictions.csv` から strict 再 export し、週次・メタの正本を `artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv` に集約した（旧 `full_confirmed_odds_t67_run_20260405.csv` 表記は廃止）。
- **再パイプライン**: Stage1 再実行 → メタ用 CSV（primary / stepe）再生成（`confirmed_missing=0`）→ `analysis:meta-model-run` を整合させて実施済みである
- **多週 shadow**: `run_weekly_shadow_batch` の週範囲省略時既定を **2026w06〜w14**（9 週）に更新（`predictions_meta` の日付先端に合わせた `--week-from`。理由は `operations-guide.md` §3.6）。判定用バッチの出力例: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w06_w14_judgment_20260407/`（`summary.md` を正本として保存）
- **補正係数 NaN（2026w12/w13）**: 週内全外れ等で `roi_confirmed=0` のため推定器が NaN を返す。データ欠損ではない。解釈は `operations-guide.md` §3.7

## 2026-04 追補: 実施内容と残タスク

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

### 2026-04-07 追補: 単体レース・学習窓／ホールドアウト（詳細記録）

以下は作業ログの正本とする。仕様の節は `optimization-design.md` §6.3・§6.6 を参照すること。

#### 実施内容（時系列の要約）

1. **Stage1**: `profitability_runner` を `test_end=2026-04-05` で再実行。ログ例: `artifacts/backtest/profitability_runner_extend_test_end_20260405.log`。`unified_opt_best_t67_fsd21_last_run.log` を同期コピーした。
2. **確定オッズ**: 上記 run の `predictions.csv` に対し `--strict` でエクスポート（欠損 0）。
3. **連系補助**: **同じ** `predictions.csv` を `--predictions-path` に渡して `export_settlement_payouts_supplement.py` を再実行。これにより **2026-04-04・04-05** のレースも補助に含まり、予測 9399 レースと **1 件ずつ対応**した。
4. **学習窓スモーク**: `--race-date-lte 2026-01-31`、`composite`、Optuna **3 trial**。8769 レース、wall **約 235 s**（**約 78 s/trial** の目安）。成果物: `single_race_or_hit_optuna_smoke_train_lte20260131_t3_20260407.*`。
5. **学習窓本番（完了）**: 同条件で Optuna **100 trial**。成果物: `single_race_or_hit_optuna_train_lte20260131_composite_t100_20260407.json` / `.log`。実測 wall **約 2 h 5 min**（目安 2.2 h と整合）。**最良**: `best_objective_or_hit_weight=3516.2479352000773`、`best_value=602.811238907727`（trial 72、ログ上 trial 78 が同値タイ）。
6. **ホールドアウト（先行・w=3520）**: `--race-date-gte 2026-02-01`、`--objective-or-hit-weights 3520`（運用値）、630 レース、**約 8.5 s**。成果物: `single_race_opt_holdout_gte20260201_w3520_20260407.json`。`n_races_settlement_ok=610`、空券スキップ 20。補助 CSV は `settlement_payouts_supplement_t67_20260407.csv` を使用した。
7. **ホールドアウト（再実行・比較）**: `3516.2479352000773` と `3520` を同一 JSON で再評価。成果物: `single_race_opt_holdout_gte20260201_w3516_vs_w3520_20260407.json`。実現系指標は完全一致、`mean_objective_score` のみ重み差で僅差（1707.47 vs 1709.12）。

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

学習完了後、ホールドアウトを **学習の `best_objective_or_hit_weight`** と運用値を並べて再評価する例（実施済みの数値を埋め込み）:

```bash
uv run python scripts/run_single_race_opt_experiments.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21/20260407-023107/predictions.csv \
  --lgbm-weights 1.0 --selector-modes greedy --with-settlement \
  --settlement-payouts-csv artifacts/backtest/settlement_payouts_supplement_t67_20260407.csv \
  --objective-or-hit-weights 3516.2479352000773,3520 \
  --race-date-gte 2026-02-01 \
  --output-json artifacts/backtest/single_race_opt_holdout_gte20260201_w3516_vs_w3520_20260407.json
```

補助 CSV の再生成（`predictions` 延長時は必須）:

```bash
uv run task analysis:export-settlement-payouts-supplement -- \
  --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/<RUN>/predictions.csv \
  --output-path artifacts/backtest/settlement_payouts_supplement_t67_<RUN>.csv
```

#### 2026-04-07 メタ層・readiness 追補（`test_end=2026-04-05` 整合）

以下を実施し、週次パイプライン入力 CSV と確定オッズ正本を揃えた。

| ステップ                        | 内容                                                                                                                                                                                                        |
| ------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| stepe Stage1 再実行             | `unified_opt_p24_stepe_catboost_blend_w098_w13` → `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13/20260407-055939/`（`predictions.csv` 最大 `race_date=2026-04-05`、ユニークレース 9399） |
| `build_meta_dataset`（primary） | `unified_opt_best_t67_fsd21/20260407-023107/predictions.csv` → `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv`（`confirmed_missing=0`）                                              |
| `build_meta_dataset`（stepe）   | 上記 stepe run の `predictions.csv` → `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv`（`confirmed_missing=0`）                                                        |
| 確定オッズ（両 build 共通）     | `artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv`                                                                                                                       |
| `meta-model-run`（primary）     | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260407-061537/`                                                                                                               |
| `meta-model-run`（stepe）       | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13/20260407-061602/`                                                                                                    |
| `check-backtest-data-readiness` | `--start-date 2025-01-01 --end-date 2026-04-05` → `artifacts/monitoring/backtest_readiness_t30_window_20260407.json`（必須列欠損率 0、`rows_scoped=60342`）                                                 |

### 残タスク（P0 近傍）

- [ ] **新週（2026w16 以降）到達後**: `test_end` 延長が必要なら Stage1→strict 確定オッズ→`build_meta_dataset`→メタ TOML `[period].test_end` を揃えたうえで `analysis:run-weekly-pipeline`、`mvp_weekly/<week>.json` の `recommended_action` / `rollback_reason` 確認（テンプレは P0-B.1・2026w15 の記録は「P0-A 実施記録（2026w15）」）
- [x] （任意・**方針記録済み**）**補正係数**: P0-B.3 および `operations-guide.md` §3.7.1 を正本とする（補正対象外・暗黙適用禁止）
- [x] （任意・**方針記録済み**）**ゲート付き shadow**: P0-B.3 を正本とする（平常は軽量監査、必要時のみ §3.6.3）

### 残タスク（単体レース OR 重み・カレンダー延長に伴う作業）

- [x] **学習窓 Optuna 100 trial の完了確認**: 記録済み（上表・§2026-04-07 項）。`or_hit_optuna[0].best_objective_or_hit_weight=3516.2479352000773`、`best_value=602.811238907727`
- [x] **ホールドアウトの再実行**: `single_race_opt_holdout_gte20260201_w3516_vs_w3520_20260407.json` で学習 best と 3520 を同条件比較済み。実現・的中・枚数は同一、**3520 維持**でよい
- [x] **メタ層の再整合**: §2026-04-07 メタ追補で実施済み（primary / stepe の `build_meta_dataset` と `meta-model-run`）
- [x] **`check-backtest-data-readiness`**: `artifacts/monitoring/backtest_readiness_t30_window_20260407.json`（`--end-date 2026-04-05`）
- [x] **P0-A の確定オッズ正本表記**: 正本を `full_confirmed_odds_t67_run_20260407_test_end_20260405.csv` とし、§P0-B.1・`optimization-design.md` §6.5・`strategy-and-roadmap.md`・`operations-guide.md` の例を同期した
- [x] **バックエンド再起動（OR 重み）**: `single_race_objective_or_hit_weight` 反映のため **API 再起動済み**（2026-04-07。`_portfolio_params_cache`）
- [x] **バックエンド再起動（枠連ポートフォリオ）**: `w_frame_quinella` 等の TOML 反映のため **API 再起動済み**（2026-04-11 前後。同一キャッシュ。`operations-guide.md` O3）

## 詳細実施ログ（転記統合）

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
- **状態（2026-04-11）**: 上記を含む P2-6 完了条件を満たし、**キュー上は完了**とする（正本は本書「残課題」`P2-6` 箇条書き）

### P2-7 `single_race_opt` 専用予測モデル再最適化

- 候補生成・比較・shadow ガードレール検証（Step1〜4）を完了している
- 週次 JSON へ `single_race_opt_monitoring.selector_mode` 記録を実装済みである
- **Step5** は運用証跡の蓄積フェーズである。手順は本書 **P2-7.1**、設計メモは `single-race-step5-rollout-prep-20260331.md` を正本とする

### P3-5 蒸留・単一モデル化

- pure-student 系は再現性不足（`n_pass=3/5`）で No-Go とした
- `teacher_aux_blend + dynamic weight` 系は 5 seed 再現で `n_pass=5/5` を確認した
- 週単位下限監査を追加し、`min-weekly-n-bets-ratio=0.5` / `max-low-n-bets-ratio-weeks=2` を運用固定案とした
- **状態（2026-04-11）**: 週次接続・監査強化は **P3-6 完了**に集約した。**単一モデル全面代替**は未達、**純化の次ラウンド**は研究ペンディング（本書「残課題」`P3-5`）

### P3-6 可変重み + 監査強化

- 可変重みセレクタと週次パイプライン接続を実装済みである
- 単週・複数週 shadow 検証で `additional_stop_weeks<=0` を確認済みである
- 運用許容下限は `mean_n_bets_ratio >= 0.5` として固定済みである

### P3-4 全カラム探索 第2波（手順・判定ログ）

1. Step1（棚卸）:
   - 全 560 列の棚卸と 219 列ショートリスト再生成を完了した
2. Step2（単列）:
   - T67 主系で単列スクリーニングを実施し、候補優先度を確定した
3. Step3（グループ）:
   - グループ単位スクリーニングで寄与群を確定した
4. Step4（合成特徴量）:
   - 合成特徴量 A/B 比較を実施し、`syn2_value_pressure` は不採用、他 4 特徴量を採用候補とした
5. Step5（shadow 複数週）:
   - 3 週比較では差分なし、13 週比較では 1 週のみ改善で再現性不足のため主系昇格を保留とした
6. **状態（2026-04-11）**: 第2波としての探索バッチは完了し、**主系は据え置き**とする。追加昇格試験は新トラックで扱う

### P3-5 蒸留・単一モデル化（手順・判定ログ詳細）

1. Step1（契約固定）:
   - 教師信号と学習データ契約を固定した
2. Step2（ベースライン）:
   - 単一モデルのベースラインを作成し受入判定へ接続した
3. Step3（受入判定）:
   - 現行レーン比較で可否判定を行い、追加再判定を実施した
4. Step4（pure-student 純化）:
   - pure-student ラウンドは `n_pass=3/5` で **No-Go** とした
5. Step5（改善実験）:
   - `teacher_aux_blend + dynamic weight` を維持し、運用固定案
     `min_n_bets_ratio=0.5` / `min_weekly_n_bets_ratio=0.5` / `max_low_n_bets_ratio_weeks=2`
     を `P3-6` 接続テンプレートへ統合した
6. **任意・研究ペンディング**:
   - 次ラウンド純化（補助分類器依存の追加削減）は、運用ゲート（P3-6）と競合しないタイミングで再開する

追加判定ログ（転記）:

- 合格条件（暫定）: `roi_proxy_corrected` の悪化を許容範囲内（相対 `-0.02` 以内）に抑え、`n_bets` と下位分位の劣化が運用許容内であること
- 要点: `roi_delta=+0.2449`, `n_bets_ratio=1.0106`, `max_drawdown_delta=+0.0023`（暫定基準を充足）
- 要点: `seed456` で `n_bets_ratio=12.8087`。pure-student の主リスクは採択過多である
- 結果: `n_pass=2/5`（`mean_roi_delta=-0.1871`）で悪化したため No-Go

### P3-6 可変重み + 監査強化（Step ログ）

1. Step0-2:
   - 可変重み方針確定、セレクタ実装、5 seed 再現確認を完了した
2. Step3:
   - 週次パイプライン接続設計を確定した
3. Step4-1:
   - 監査テンプレート（`mean_n_bets_ratio`, `weekly_n_bets_ratio`, `additional_stop_weeks`）を整備した
4. Step4-2:
   - 単週 PoC で導入可能性を確認した
5. Step4-3:
   - 複数週 PoC で `additional_stop_weeks <= 0` を確認し、最終運用閾値を固定した
6. 運用ルール:
   - `dynamic_monitoring_from_week=2026w13` 以降で `selection_coverage` と `selector_mode` の整合を継続監査する

## 証跡リンク（転記統合）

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
