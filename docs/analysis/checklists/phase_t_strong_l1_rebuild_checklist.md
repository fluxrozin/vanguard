# Phase T — Strong L1 Model Rebuild チェックリスト

Status: **active_lane_closed**（能動レーン 2026-06-09 完走 · 正式 T-G6 オプション）  
計画正本: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)  
改定: [`phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md`](../evidence/phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md)  
開発姿勢: [`development-posture.md`](../../guide/development-posture.md) — Release B 実運用は **保留**、能動レーンは **proxy 完走でクローズ**  
Phase R クローズ: [`phase_r_r6_closure_minutes_20260605.md`](../evidence/phase_r_r6_closure_minutes_20260605.md)（FINAL · administrative_ng_close）

---

## 0. 起票・conditional active

- [x] 本計画 §0–§6 を読了した
- [x] Phase Q/R 教訓を確認した
- [x] **Phase S 起票不要** を確認した
- [x] **c8 = research baseline** を確認した
- [x] **Phase R2 名は再利用しない** を確認した
- [x] **Release A/B/C** の分離を確認した
- [x] Phase R **administrative NG close** — [`phase_r_r6_closure_minutes_20260605.md`](../evidence/phase_r_r6_closure_minutes_20260605.md)
- [ ] R5-final **post-close audit** — 6 月 OOF 到着後（採用判断は変更しない）

**§0 完了条件**: **T-X0 PASS** · **T0 着手 OK**

---

## レーン状態

| レーン       | 状態                                            |
| ------------ | ----------------------------------------------- |
| Phase R      | **closed / NG** · R5-final **deferred**         |
| c8 baseline  | research baseline                               |
| Phase S      | 起票不要                                        |
| Phase T      | **active_lane_closed**（能動レーン 2026-06-09） |
| 最短リリース | **Release B**（07 中旬想定）                    |

---

## T-X0 — conditional active gate

- [x] Phase R **administrative_ng_close** 済み
- [x] `r5_final_status = deferred_due_to_june_oof_pending` 明記
- [x] AUD-29 **conditional_active**
- [x] 本番 TOML / flag 変更禁止 · holdout 適応禁止

**T-X0 完了条件**: ✅ **2026-06-05** · **T0 着手 OK**

---

## T-G0 — Phase R クローズ（administrative）

- [x] Phase R 合議 minutes **FINAL**
- [x] `closure_type = administrative_ng_close`
- [x] AUD-28 **closed / NG / final deferred**
- [ ] R5-final post-close audit（6 月 OOF 後 · 任意タイミング）

---

## T0 — 評価設計の固定

- [x] 窓台帳 · 短期 forward 検証窓 · 新 sealed holdout 方針 — [`phase_t_t0_eval_design_20260605.md`](../evidence/phase_t_t0_eval_design_20260605.md)
- [x] **2026 Q1** = 診断 · **sealed_2026Q2** = post-close/R5-final 専用（Phase T fit 禁止）
- [x] Release B vs Release C の判定窓分離
- [x] 二階評価 · T-G1/T-X/T-G6 依存を evidence に固定
- [x] **T-G1** 判定 — **PASS**

**T0 完了条件**: ✅ **2026-06-05** · **T1 着手 OK**

---

## T1 — 市場 baseline の中核化

- [x] baseline 契約固定（market_favorite · top3 · implied raw/norm · c8 · l1_raw · candidate slot）
- [x] 採否軸 · 評価軸 · market-delta ルール（M1–M5）
- [x] c8 research baseline 比較（eval 窓 · implied_norm 基準）
- [x] Phase Q/R 反省の明文化（Q1 帯劣化 · eval ROI 限界）
- [x] **T-G2** 判定 — **PASS** — [`phase_t_t1_market_baseline_core_20260605.md`](../evidence/phase_t_t1_market_baseline_core_20260605.md)

**T1 完了条件**: ✅ **2026-06-05** · **T2/T3/T4 並行着手可**

---

## T2 — ターゲット拡張

- [x] target 候補列挙 · primary/secondary/diagnostic 分離
- [x] market residual 定義（`implied_prob_norm` 基準）
- [x] 人気なぞり棄却ルール · T3 loss / T4 特徴量引き渡し
- [x] **T-G3** 判定 — **PASS** — [`phase_t_t2_target_expansion_20260605.md`](../evidence/phase_t_t2_target_expansion_20260605.md)

**T2 完了条件**: ✅ **2026-06-05** · **T3/T4 本格着手可**

---

## T3 — 目的関数再設計

- [x] T2 target ↔ loss map（Huber residual · LambdaRank · pairwise · logloss diagnostic only）
- [x] 人気コピー制御（L1–L5）· residual sign check · T5 送客規則 P1–P6
- [x] **T-G4** 判定 — **PASS** — [`phase_t_t3_objective_redesign_20260605.md`](../evidence/phase_t_t3_objective_redesign_20260605.md)

**T3 完了条件**: ✅ **2026-06-05** · **T4 feature contract 確定可** · **T5 着手準備可**

---

## T4 — 特徴量再設計

- [x] 4 レーン分離（L1 pure · market baseline · residual · second-stage）
- [x] as-of 契約 · リーク監査 · feature registry スキーマ
- [x] candidate feature set ID（FT-T-PURE-CORE 等）· T5 引き渡し
- [x] **T-G5** 判定 — **PASS** — [`phase_t_t4_feature_redesign_20260605.md`](../evidence/phase_t_t4_feature_redesign_20260605.md)

**T4 完了条件**: ✅ **2026-06-05** · **T5 モデル指標評価 着手可**

---

## T5 — モデル指標（二階評価 第1関門）

- [x] preflight PASS · FT-T-PURE-CORE + Huber residual WF/OOF 完走
- [x] M1–M5 / P1–P6 評価 · c8 比較 · leakage 0 件
- [x] **T-X1** 判定 — **NG** (第一候補 v1) — [`phase_t_t5_dual_metric_eval_20260605.md`](../evidence/phase_t_t5_dual_metric_eval_20260605.md)
- [x] **T6-B 送客候補** — **なし** (v1 MODEL_NG)

**T5 完了条件**: ✅ **2026-06-08** · 評価完走 · **T6-B 送客 CLOSED**

### T5-v1 failure diagnostic

- [x] sign / join / r_hat / top-k recall 診断 — [`phase_t_t5_v1_failure_diagnostic_20260605.md`](../evidence/phase_t_t5_v1_failure_diagnostic_20260605.md)
- [x] 分岐: 実装正常 → **v2a/v2b** 設計へ (EXT-A は後)

### T5-v2 objective / target 設計

- [x] v2a 正残差検出 · v2b ranking · v2c 後回し — [`phase_t_t5_v2_objective_target_design_20260605.md`](../evidence/phase_t_t5_v2_objective_target_design_20260605.md)

### T5-v2a positive residual pilot

- [x] CORE + weighted BCE 軽量 WF — [`phase_t_t5_v2a_positive_residual_pilot_20260605.md`](../evidence/phase_t_t5_v2a_positive_residual_pilot_20260605.md)
- [x] **v2a_continue** 判定（recall 87% · top-3 race recall 64%）
- [x] threshold / top-k policy — [`phase_t_t5_v2a_threshold_topk_policy_20260605.md`](../evidence/phase_t_t5_v2a_threshold_topk_policy_20260605.md) · 推奨 **top2_per_race**
- [x] T6-B 送客 — **CLOSED**（v2c 後 · EXT-A 確定へ送客）

### T5-v2b residual ranking ablation

- [x] CORE + LambdaRank · top2 固定 vs v2a — [`phase_t_t5_v2b_residual_ranking_ablation_20260605.md`](../evidence/phase_t_t5_v2b_residual_ranking_ablation_20260605.md)
- [x] **promoted**: `v2a` + `top2_per_race`（v2b は v2a を上回らず）

### T5-v2c calibration

- [x] v2a + Platt · top2 raw 維持 — [`phase_t_t5_v2c_calibration_20260605.md`](../evidence/phase_t_t5_v2c_calibration_20260605.md)
- [x] ECE **0.014** (M4 PASS) · top2 品質維持
- [x] **T-X1 再判定 PASS** (v2c 校正後) · T6-B **CLOSED**
- [x] EXT-A feature ablation — [`phase_t_t5_ext_a_feature_ablation_20260605.md`](../evidence/phase_t_t5_ext_a_feature_ablation_20260605.md)

### T5-EXT-A feature ablation

- [x] FT-T-PURE-EXT-A vs CORE v2c — 上記 evidence
- [x] **promoted**: `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` (ext_a_promoted)

### T5-EXT-B feature ablation

- [x] FT-T-PURE-EXT-B vs EXT-A v2c — [`phase_t_t5_ext_b_feature_ablation_20260608.md`](../evidence/phase_t_t5_ext_b_feature_ablation_20260608.md)
- [x] **verdict**: `ext_a_retained`（EXT-B はゲート通過だが EXT-A を上回らず）
- [x] T6-B 送客 — **CLOSED**（EXT-A 維持 · Release B 運用は現行候補のまま）

### T5-v2a focal loss ablation

- [x] FT-T-PURE-EXT-A + focal (γ=2) vs weighted BCE — [`phase_t_t5_v2a_focal_loss_ablation_20260608.md`](../evidence/phase_t_t5_v2a_focal_loss_ablation_20260608.md)
- [x] **verdict**: `ext_a_retained_weak_focal`（focal はゲート不通過 · EXT-A を上回らず）
- [x] T6-B 送客 — **CLOSED**（EXT-A 維持 · Release B 運用は現行候補のまま）

### T5-v2d proxy NG 月 L1 診断 → eval 窓 ablation（能動）

- [x] proxy NG 月 L1 指標分解 · v2d 設計スケッチ — [`phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md`](../evidence/phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md)
- [x] **v2d_band_conditional_residual** — eval 窓 WF ablation · **verdict: ext_a_retained_v2d_fail** — [`phase_t_t5_v2d_band_conditional_residual_ablation_20260609.md`](../evidence/phase_t_t5_v2d_band_conditional_residual_ablation_20260609.md)
- [x] **v2d_show_top3_joint_target** — eval 窓 WF ablation · **verdict: show_top3_promoted** — [`phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.md`](../evidence/phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.md)
- [x] **T6-proxy doctrine BT 再確認** — **show_top3 improved vs EXT-A (+40.2pp)** · [`phase_t_t6_proxy_show_top3_recheck_20260609.md`](../evidence/phase_t_t6_proxy_show_top3_recheck_20260609.md)
- [x] **v2d_calibration_drift_guard** — eval 窓 Platt 再 fit ablation · **verdict: drift_guard_promoted (band_foldwise_platt)** · [`phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.md`](../evidence/phase_t_t5_v2d_calibration_drift_guard_ablation_20260609.md)
- [x] **T6-proxy drift guard 再確認** — **not improved vs show/top3 (-16.8pp) · vs EXT-A +23.4pp · L1 候補は show/top3 v2c 維持** · [`phase_t_t6_proxy_drift_guard_recheck_20260609.md`](../evidence/phase_t_t6_proxy_drift_guard_recheck_20260609.md)

## P0 — 研究 L1 候補確定（2026-06-09）

- [x] v2d 能動 ablation 完走（band NG · show/top3 promoted · drift guard eval OK / proxy NG）
- [x] show/top3 proxy 再確認 — [`phase_t_t6_proxy_show_top3_recheck_20260609.md`](../evidence/phase_t_t6_proxy_show_top3_recheck_20260609.md)
- [x] drift guard proxy 再確認 — show/top3 維持 — [`phase_t_t6_proxy_drift_guard_recheck_20260609.md`](../evidence/phase_t_t6_proxy_drift_guard_recheck_20260609.md)
- [x] show/top3 proxy NG 月 L1 診断 — [`phase_t_t5_proxy_ng_month_l1_diagnostic_show_top3_20260609.md`](../evidence/phase_t_t5_proxy_ng_month_l1_diagnostic_show_top3_20260609.md)
- [x] sealed_2026Q3 プローブ（2026-06-09）— DB 0 件 · proceed_to_seal=False — [`phase_t_t0_release_c_holdout_design_20260609.md`](../evidence/phase_t_t0_release_c_holdout_design_20260609.md)
- [x] **P0 能動レーンクローズ** — **active_lane_closed** — [`phase_t_p0_research_l1_candidate_closure_20260609.md`](../evidence/phase_t_p0_research_l1_candidate_closure_20260609.md)
- [x] **能動レーン計画改定** — 正式 T-G6 不要 — [`phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md`](../evidence/phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md)

**研究 L1 候補（正本）**: `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c` + `top2_per_race`

**能動レーン完了条件（2026-06-09）**: T6-proxy pipeline PASS · P0 ablation 完走 · **sealed_2026Q3 / 正式 T-G6 は不要**

---

### T0 Release C holdout design

- [x] `sealed_2026Q3` 母数プローブ · 設計 — [`phase_t_t0_release_c_holdout_design_20260608.md`](../evidence/phase_t_t0_release_c_holdout_design_20260608.md)
- [x] **verdict**: `holdout_design_ok_db_pending`（歴史 Q3 中央値 864 レース · 2026Q3 DB は 0 件）
- [x] **T0-proxy 計画改定（案 A）** — [`phase_t_t0_proxy_holdout_design_20260608.md`](../evidence/phase_t_t0_proxy_holdout_design_20260608.md) · `proxy_gap_2024H1`
- [ ] **sealed_2026Q3 封印** — **オプション**（能動レーン再開条件ではない · DB 到着時 · 正式 T-G6 用）

---

## T6-B — Release B 限定 BT

- [x] preflight skeleton 起票 — [`phase_t_t6b_preflight_skeleton_20260605.md`](../evidence/phase_t_t6b_preflight_skeleton_20260605.md)
- [x] forward/validation 限定 BT — [`phase_t_t6b_limited_backtest_20260605.md`](../evidence/phase_t_t6b_limited_backtest_20260605.md)
- [x] 固定予算 · 破産なし · 購入率/DD 許容
- [x] experimental 表示要件 (T-X3 静的チェック)
- [x] **T-X2 PASS** · **T-X3 PASS** · Release B experimental eligible
- [x] **T6-B 送客正式クローズ** — [`phase_t_t6b_handoff_closure_20260608.md`](../evidence/phase_t_t6b_handoff_closure_20260608.md)
- [x] **promoted**: `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` + `top2_per_race`

## Release B — Admin-only Activation Design

- [x] activation 設計起票 — [`phase_t_release_b_admin_only_activation_design_20260605.md`](../evidence/phase_t_release_b_admin_only_activation_design_20260605.md)
- [x] **activation_design_status = ready** · production_activation = false
- [x] 本番 flag / TOML 変更なしを evidence 明記
- [x] runtime guard + logging + UI label — [`phase_t_release_b_runtime_guard_20260605.md`](../evidence/phase_t_release_b_runtime_guard_20260605.md)
- [x] dry-run activation — [`phase_t_release_b_dry_run_activation_20260605.md`](../evidence/phase_t_release_b_dry_run_activation_20260605.md)
- [x] **release_b_dry_run_activation = PASS** · admin_only_experimental_runtime = active · real_betting = false
- [x] dry-run ログ監査ゲート起票 — [`phase_t_release_b_dry_run_log_review_20260605.md`](../evidence/phase_t_release_b_dry_run_log_review_20260605.md)
- [x] **dry_run_log_review = PASS** · live_micro_experiment_readiness = allowed（2026-06-07 soak + 再監査）
- [x] live micro readiness ゲート — [`phase_t_release_b_live_micro_experiment_readiness_20260608.md`](../evidence/phase_t_release_b_live_micro_experiment_readiness_20260608.md)
- [x] **release_b_live_micro_activation = PASS** · manual purchase logging API · evaluate dry-run 固定
- [x] live micro 運用ドリル + ログ監査 — [`phase_t_release_b_live_micro_ops_20260608.md`](../evidence/phase_t_release_b_live_micro_ops_20260608.md)
- [x] review evidence 出力 — [`phase_t_release_b_live_micro_ops_review_20260608.md`](../evidence/phase_t_release_b_live_micro_ops_review_20260608.md)（ドリル日 · 実開催日は別途）
- [ ] 開催日での手動購入ログ運用 — **本番運用再開時**（[`development-posture.md`](../../guide/development-posture.md) §2.2）。現状はスキップ可

## T6 — 正式 Q 再接続（Release C 向け）

- [x] preflight 起票 — [`phase_t_t6_q_asset_reconnect_20260608.md`](../evidence/phase_t_t6_q_asset_reconnect_20260608.md)
- [x] promoted L1 + pro_quint eval 参考 BT（採用根拠外）
- [x] **T6-proxy** — eval 非重複ギャップ holdout BT · **T-G6-proxy** — [`phase_t_t6_proxy_q_asset_reconnect_20260608.md`](../evidence/phase_t_t6_proxy_q_asset_reconnect_20260608.md)
- [ ] **sealed_2026Q3 封印** — **オプション**（能動レーン再開条件ではない）
- [ ] holdout pro_quint BT — **オプション**（sealed_2026Q3 OOF 到着後）
- [ ] **T-G6** 判定 — **オプション** · Release C 正式（一般本番採用再検討時）

---

## T-G6-proxy — 開発検証 GO/NO-GO（proxy holdout）

- [x] proxy holdout BT 完走 · OOF 再接続 · 枠番付与 · standard BT ドクトリン overlay
- [x] **二段判定** — **pipeline PASS**（proceed 正本）· **adoption_reference NG**（正式 T-G6 型 · 参考）
- [x] standard doctrine BT ROI **87.4%** · conservative 参考 **93.1%** — [`phase_t_t6_proxy_q_asset_reconnect_20260608.md`](../evidence/phase_t_t6_proxy_q_asset_reconnect_20260608.md)
- [x] **正式 T-G6 とは別 ID** · Release C 正式は sealed_2026Q3 到着後
- [x] **proceed_proxy**: `True`（パイプライン検証完了 · 採用根拠外）

### standard BT ドクトリン overlay（2026-06-09）

`apply_standard_bt_doctrine_policy` を pro_quint / MILP BT の standard のみに適用する。

1. **Research 除外** — 三連単 · 三連複（ERI +5.0）
2. **Satellite 制限** — 馬連 · 馬単（ERI +0.20）· 枠連（ERI +0.02）
3. **Core 優先** — 複勝 · ワイド · 単勝の券種重み
4. **目的関数** — min_drawdown（集中度ペナルティ）

本番 API の standard は変更しない。proxy NG 月（4月/5月/6月）は L1 再設計の継続理由として記録する。

- [x] proxy NG 月 L1 診断 evidence — [`phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md`](../evidence/phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.md)（T5-v2d 詳細は T5 節）

---

## T-G6 — 正式採用 GO/NO-GO（Release C · オプション）

> **2026-06-09 改定**: 能動レーン完走の**必須条件ではない**。一般本番採用を再検討するときのみ実施する。

- [ ] 新 holdout のみ · ROI/月別/DSR/PBO/破産
- [ ] validation-only GO **不可**

---

## 禁止事項（最短化でも不可）

| 禁止            | 内容                                           |
| --------------- | ---------------------------------------------- |
| 窓短縮 R5-final | 4–5 月だけで R5-final と呼ばない               |
| holdout 適応    | sealed_2026Q2 を Phase T 調整に使わない        |
| 復活採用        | c8/c9/c10/c11 の本番候補化                     |
| 名称            | production release · 正式本番 · 自信ありモデル |
