# 実行バックログ（統合版）

> **開発姿勢（2026-06-21）**: **本番運用あり**（**再開 2026-06-21** — [合議](../analysis/evidence/v43_pending_councils_batch_minutes_20260621.md)）。週次 P0-A · Gate **必須**。**v43 active** — Y4 本番再開 · 月次保守継続 · **合議待ち 0**。

## 目次

- [開発優先キュー（本番運用あり · 2026-06-21）](#開発優先キュー本番運用あり--2026-06-21)
- [外部レビュー P2 キュー（2026-06-12 起票）](#外部レビュー-p2-キュー2026-06-12-起票)
- [次アクション（v39 Q3 closed · post-review 更新）](#次アクションv39-q3-closed--post-review-更新)
- [月次保守スケジュール（正本）](#月次保守スケジュール正本)
- [今週の優先タスク（本番運用再開時 · 保管）](#今週の優先タスク本番運用再開時--保管)
- [未完了・本番未反映キュー（実装監査 2026-06-04 同期）](#未完了本番未反映キュー実装監査-2026-06-04-同期)
- [Doctrine Integration 週次キュー（W1–W4）](#doctrine-integration-週次キューw1w4)
- [実行コマンド](#実行コマンド)
- [完了条件](#完了条件)
- [残課題](#残課題)
- [過去の実施ログ・証跡リンク](#過去の実施ログ証跡リンク)

---

## 開発優先キュー（本番運用あり · 2026-06-21）

正本: [`development-posture.md`](development-posture.md) §5。

| 優先     | ID / 領域                                  | 内容                                                                                         | 状態                                                 | 正本                                                                                                                                                                                                                                                                                                                                                                           |
| -------- | ------------------------------------------ | -------------------------------------------------------------------------------------------- | ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **P0**   | **AUD-29 Phase T**                         | L1 **能動レーン完走** — show/top3 v2c · T6-proxy · **正式 T-G6 不要**（2026-06-09 計画改定） | ✅ **active_lane_closed**                            | [`phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md`](../analysis/evidence/phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md) · [`phase_t_p0_research_l1_candidate_closure_20260609.md`](../analysis/evidence/phase_t_p0_research_l1_candidate_closure_20260609.md)                                                                                  |
| **P1**   | **AUD-6〜18/19/28**                        | **P1 研究・記録レーン完走** — BT · Phase M · OTP-E · P5-1 棚上げ                             | ✅ **complete**                                      | [`phase_p1_research_record_closure_20260609.md`](../analysis/evidence/phase_p1_research_record_closure_20260609.md) · [`phase_p1_unreflected_impl_bt_20260609.md`](../analysis/evidence/phase_p1_unreflected_impl_bt_20260609.md)                                                                                                                                              |
| **P2**   | **開発レーン**                             | 未反映実装 AUD-6〜10 クローズ · 新機能 · UI（**開発用 TOML** · Gate 不要）                   | ✅ **2026-06-09 完走**                               | [`phase_p1_unreflected_impl_closure_20260609.md`](../analysis/evidence/phase_p1_unreflected_impl_closure_20260609.md) · 推奨 Shadow **COMBO-87106** · 本番 TOML 変更なし                                                                                                                                                                                                       |
| **P2**   | **外部レビュー保守**                       | 09 §F P2 — 文書統一 · 同着 fixture · 認証硬化 · ETL follow-up                                | **✅ 2026-06-13 完走**                               | [`p2_closure_report_20260613.md`](../analysis/evidence/p2_closure_report_20260613.md) · [`p2_fix_plan_20260612.md`](../analysis/plans/p2_fix_plan_20260612.md)                                                                                                                                                                                                                 |
| **P2**   | **DL-C1**                                  | パイプライン Stage1 **デプロイ再スコア** — `pred_proba_deploy` 列 · 乖離 L1 縮小             | **✅ 2026-06-13 完走** — PR-DLC-5 即時切替           | [entry](../analysis/evidence/pipeline_stage1_deploy_rescore_entry_20260613.md) §18 · [gate minutes](../analysis/evidence/pipeline_stage1_deploy_gate_council_minutes_20260613.md) · R4 内 deploy + バックフィル                                                                                                                                                                |
| **—**    | ~~正式 T-G6~~ · Release C · R5-final audit | sealed_2026Q3 · 6月 OOF 待ちだった検証                                                       | **waived**                                           | [`v39_u2_lanes_waived_20260609.md`](../analysis/evidence/v39_u2_lanes_waived_20260609.md) · T-G6-proxy 完走で足りる                                                                                                                                                                                                                                                            |
| **P1**   | 品質                                       | 変更ごとの `quality:backend` 等                                                              | 常時                                                 | [`quality-cycle.mdc`](../../.cursor/rules/quality-cycle.mdc)                                                                                                                                                                                                                                                                                                                   |
| P2       | AUD-13                                     | 最大連敗 UI                                                                                  | ✅ **2026-06-09 正式 GO**                            | Plan §10 #19 · [psych council](../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md) · [`webui-guide.md`](../spec/webui-guide.md) §9.4.5.1                                                                                                                                                                                          |
| P2       | **DEV-1〜4**                               | rank_ratio · P7 shrink · P4-OPT pipeline · 裁量予算 vessel                                   | ✅ **2026-06-09** 開発実装 + **フォローアップ PASS** | [`dev_lane_followup_verification_20260609.md`](../analysis/evidence/dev_lane_followup_verification_20260609.md) · [`dev_lane_impl_batch_20260609.md`](../analysis/evidence/dev_lane_impl_batch_20260609.md) · 本番 TOML 自動反映なし                                                                                                                                           |
| P2       | DOC                                        | overview / spec と実装の同期                                                                 | 随時                                                 | [`docs-sync.md`](docs-sync.md)                                                                                                                                                                                                                                                                                                                                                 |
| **✅**   | **Operator 星判断**                        | 見送り Badge 廃止。分析信頼度・勝負度で判断。週次見送り率は不変                              | ✅ **2026-08-18 第1段**                              | [合議](../analysis/evidence/advisory_stars_ui_council_minutes_20260818.md) · [`webui-guide.md`](../spec/webui-guide.md) LAYER 01 · [`09-using-the-web-ui.md`](../overview/09-using-the-web-ui.md)                                                                                                                                                                              |
| **P0**   | **v43 Y4** — 本番運用                      | w24〜w38 P0-A ✅ · 層 A W4 ✅ · Gate 延期 · AUD-26 観察継続 · Release B ✅                   | **active**                                           | [plan](../analysis/plans/v43_y4_prod_resume_prep_plan_20260621.md) · [w38](../analysis/evidence/p0a_w38_prep_20260925.md) · [w34](../analysis/evidence/p0a_w34_prep_20260924.md)                                                                                                                                                                                               |
| **必須** | P0-A · 層 A W2–W4                          | 週次本番 + Doctrine forward                                                                  | **本番運用時必須**                                   | 本書 P0-B · [`operations-guide.md`](operations-guide.md) §3                                                                                                                                                                                                                                                                                                                    |
| **必須** | Gate 1–4 正式                              | 合議 · 本番 TOML 段階反映                                                                    | **本番運用時必須**                                   | [`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md)                                                                                                                                                                                                                                                                 |
| **必須** | AUD-26                                     | 戦術 v3 本番観察 1〜2 週                                                                     | **再開後 · 2026-09-25 週次更新**（w34–w38 影 KPI）   | [`tactic_preset_v3_operator_prod_activation_20260608.md`](../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · [週次](../analysis/evidence/tactic_preset_v3_operator_observation_20260925_weekly.md) · [KPI手順](../analysis/evidence/aud26_tactic_weekly_kpi_procedure_20260815.md) · [batch B](../analysis/evidence/ops_weekly_batch_b_20260925.md) |
| **必須** | Release B 実運用                           | 手動購入ログ                                                                                 | **再開後 · 2026-09-25 監査 PASS**                    | [週次 ops](../analysis/evidence/phase_t_release_b_weekly_ops_20260925.md) · [batch B](../analysis/evidence/ops_weekly_batch_b_20260925.md) · Phase T Release B 節（下記 AUD-29）                                                                                                                                                                                               |

**完了済み（履歴 · 開発ブロッカーではない）**: P17 4b · C25 prod · 層 A W1 · 自動予測 AUD-5 · TP-O5 · **外部レビュー P0/P1**（2026-06-12）— evidence / `results-history` §6 参照。

---

## 外部レビュー P2 キュー（2026-06-12 起票）

正本: [`p2_fix_plan_20260612.md`](../analysis/plans/p2_fix_plan_20260612.md) · 09 残キュー [`09_vanguard_integrated_final_review.md`](../review/09_vanguard_integrated_final_review.md) §M

| バッチ | 内容                                              | PR 目安           | 状態                    |
| ------ | ------------------------------------------------- | ----------------- | ----------------------- |
| **—**  | メタ（本計画 · guide 同期 · 09 §M · v40 草案）    | PR-P2-0           | ✅ **2026-06-12**       |
| **A**  | M-2 · M-3 · plain-language 除外 · 日付時系列      | PR-P2-1           | ✅ **2026-06-12**       |
| **A**  | M-4 · M-5 · M-18 · PLAY · grep CI                 | PR-P2-2           | ✅ **2026-06-12**       |
| **B**  | 同着 fixture · `_normalize_weights` · TC-m3       | PR-P2-3 · PR-P2-4 | ✅ PR-P2-3 · ✅ PR-P2-4 |
| **C**  | DL-m4 · 外側 fold · guard CI · NAS scheduled 設計 | PR-P2-5           | ✅ **2026-06-12**       |
| **D**  | jti 必須 · auth · preview（**合議可決**）         | PR-P2-6           | ✅ **2026-06-12**       |
| **E**  | auto_halt レガシー · 封印 tactic UI               | PR-P2-7           | ✅ **2026-06-12**       |
| **F**  | M-9 ETL — 監査式改訂 · PASS                       | PR-P2-8           | ✅ **2026-06-13**       |
| **G**  | M-10 Meta スコアコード分離（中期）                | PR-P2-M           | v41 以降（合議可決）    |

**follow-up（P1 残）**: PiT 監査 ✅ **双方クローズ** — [ETL 了承](../analysis/evidence/upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md) · M-10 は v41 以降。

**P2 残（ETL 不要 · 2026-06-12 完走）**: NAS scheduled · EV-m1 · TC-n1 — ✅ [`p2_closure_report_20260613.md`](../analysis/evidence/p2_closure_report_20260613.md)。

**P2 外 follow-up 深掘り（2026-06-12 完走）**: M-12 · M-14 · M-20 · M-21 · B-4 — 09 §N 参照。

**完了条件**: ✅ **P2-full 2026-06-13 完走** — [`p2_closure_report_20260613.md`](../analysis/evidence/p2_closure_report_20260613.md)（M-10 除く）。

---

## 次アクション（v39 Q3 closed · post-review 更新）

正本: [U3 minutes](../analysis/evidence/v39_u3_quarterly_review_council_minutes_20260609.md) · [`development-posture.md`](development-posture.md) §5.1 · §5.2

| 区分       | 内容                                        | 状態 / 正本                                                                                                                                                                                                                                                                                                                                                                                            |
| ---------- | ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **—**      | **v39 Q3 傘計画** U1–U3                     | ✅ **closed** — [minutes](../analysis/evidence/v39_u3_quarterly_review_council_minutes_20260609.md)                                                                                                                                                                                                                                                                                                    |
| **✅**     | **Phase T U0–U2 プリセット再設計**          | **2026-06-10 完走** — U1 保守 v1 · U2 分散 v1 · Q4 封印解除 — [U0](../analysis/evidence/phase_t_u0_three_model_full_comparison_202501_202602.md) · [U1](../analysis/evidence/phase_t_u1_conservative_preset_adoption_review_20260610.md) · [U2 unseal](../analysis/evidence/phase_t_u2_diversified_preset_unseal_review_20260610.md)                                                                   |
| **✅**     | **Phase T U レーン後処理 (P1)**             | **2026-06-10 完走** — [U closure](../analysis/evidence/phase_t_u_lane_closure_20260610.md) · [accumulate monitor](../analysis/evidence/phase_t_u2_diversified_v1_accumulate_monitor_20260610.md) · [U3 entry](../analysis/evidence/phase_t_u3_remaining_preset_redesign_entry_20260610.md)（**U4 で superseded**）                                                                                     |
| **✅**     | **Phase T U4 サーキットブレーカー**         | **2026-06-11 monitor_only 完了** — operationally_accepted · 自動切替 OFF · 契約正本 [`api-and-data-contract.md`](../spec/api-and-data-contract.md) §4.16 · [close](../analysis/evidence/phase_t_u4_circuit_breaker_monitor_only_close_20260611.md) · [sensor/shadow](../analysis/evidence/phase_t_u4_circuit_breaker_sensor_shadow_verification_20260611.md)                                           |
| **✅**     | **Phase T U4 プリセットラインアップ再設計** | **2026-06-11 完走** — 開発反映済 — ワイド除外 AB adopted · ablation validation_pass · 封印窓 adopted · [U4 closure](../analysis/evidence/phase_t_u4_lane_closure_20260611.md) · [起票](../analysis/evidence/phase_t_u4_preset_lineup_redesign_entry_20260610.md) · [横断同期](../analysis/evidence/doc_cross_sync_post_u4_closure_20260611.md)                                                         |
| **✅**     | **外部レビュー P0/P1**                      | **2026-06-12 完走** — PR #7〜#15 · [P0 closure](../analysis/evidence/p0_closure_report_20260612.md) · [P1 closure](../analysis/evidence/p1_closure_report_20260612.md) · 09 §A' PASS with follow-ups                                                                                                                                                                                                   |
| **✅**     | **外部レビュー P2**                         | **2026-06-13 完走** — [`p2_closure_report_20260613.md`](../analysis/evidence/p2_closure_report_20260613.md) · M-10 は v41 以降                                                                                                                                                                                                                                                                         |
| **✅**     | **FPA003 / FPA004 性能監査**                | **2026-06-20 再実行** — continue_review — [evidence](../analysis/evidence/fpa003_fpa004_performance_audit_20260620.md) · 前回 [2026-06-13](../analysis/evidence/fpa003_fpa004_performance_audit_20260613.md)                                                                                                                                                                                           |
| **✅**     | **v40 Q4 傘計画**                           | **2026-06-13 closed** — [minutes](../analysis/evidence/v40_quarterly_plan_council_minutes_20260612.md) · v41 へ引き継ぎ                                                                                                                                                                                                                                                                                |
| **✅**     | **v41 傘計画**                              | **2026-06-20 closed** — [closure](../analysis/evidence/v41_quarterly_plan_closure_20260620.md) · [plan](../history/plans/quarterly/v41_guide_gaps_and_m10_plan_2026q2.md)                                                                                                                                                                                                                              |
| **✅**     | **Stage1 deploy 是正探索レーン**            | **2026-06-15 exploration_lane_closed** — PG-6 合議 · manifest · PG-7 #45 · pilot R1 — [closure](../analysis/evidence/stage1_deploy_remediation_lane_closure_20260615.md) · [observation R1](../analysis/evidence/stage1_deploy_shadow_pilot_observation_20260615.md) · [横断同期](../analysis/evidence/doc_cross_sync_post_stage1_deploy_remediation_closure_20260615.md) · **本番 TOML 自動反映禁止** |
| **✅**     | **Stage1 L4 能力再構築**                    | **L4 closed** — L4-L3 tier_s 0 · レベル 6 一時停止 — [closure](../analysis/evidence/stage1_l4_l3_feature_ablation_lane_closure_20260618.md) · [横断同期](../analysis/evidence/doc_cross_sync_post_l4_tier_s_pause_psych_v1_lane_20260618.md)                                                                                                                                                           |
| **✅**     | **Stage1 標準 psych_v1 採用（PSY-V1）**     | **closed** — 現行維持 · [PSY-V1-4](../analysis/evidence/stage1_psy_v1_4_adoption_review_20260620.md) · [横断同期](../analysis/evidence/doc_cross_sync_post_psy_v1_preset_closure_20260620.md) · **本番 TOML 自動反映禁止**                                                                                                                                                                             |
| **—**      | **preset trial_presets** — 月次保守観測     | **maintenance** — round **13** ✅ **2026-09-25**（09-07 遅れ回収 · **REVIEW_REQUIRED**）— [R13](../analysis/evidence/stage1_preset_trial_observation_20260924_round13.md) · 次 round **14**（**2026-10-05**）                                                                                                                                                                                          |
| **✅**     | **総合レビュー follow-up**                  | **2026-06-20 closed** — [closure](../analysis/evidence/comprehensive_review_repo_head_20260620_closure.md)                                                                                                                                                                                                                                                                                             |
| **継続**   | **Stage1 deploy shadow pilot 観測**         | **round 8 ✅ 2026-09-25** — CONTINUE_OBSERVATION · [R8](../analysis/evidence/stage1_deploy_shadow_pilot_observation_20260925_round8.md) · 次 round **9**（**2026-10-05**）                                                                                                                                                                                                                             |
| **✅**     | **Stage1 deploy PG-5**                      | **2026-06-15 PARTIAL** — 封印窓 ❌ · DSR/PBSR ✅ · Tier 昇格不可 — [evidence](../analysis/evidence/stage1_deploy_pg5_sealed_dsr_pbsr_20260615.md)                                                                                                                                                                                                                                                      |
| **継続**   | COMBO-87106 開発 Shadow                     | **round 11 ✅ 2026-09-25** — CONTINUE_OBSERVATION — [R11](../analysis/evidence/combo87106_observation_20260925_round11.md) · 次 round **12**（**2026-10-05**） · B1/B2 — [minutes](../analysis/evidence/priority_b_council_minutes_20260621.md)                                                                                                                                                        |
| **✅**     | **v42 傘計画**                              | **2026-06-20 closed** — [closure](../analysis/evidence/v42_quarterly_plan_closure_20260620.md) · [plan](../history/plans/quarterly/v42_post_batch_closure_plan_2026q3.md)                                                                                                                                                                                                                              |
| **—**      | **v43 傘計画** — 月次保守                   | **Y1 2026-09-25 closed**（09-07 遅れ回収）— [batch](../analysis/evidence/v43_y1_monthly_maintenance_batch_20260925.md) · [plan](../plan/active/v43_maintenance_and_research_plan_2026q3.md) · 前回 [2026-07-17](../analysis/evidence/v43_y1_monthly_maintenance_batch_20260717.md)                                                                                                                     |
| **次**     | **AUD-30** ライブガードレール削除           | ✅ **2026-06-20 closed** — [closure](../analysis/evidence/aud30_live_guardrail_removal_closure_20260620.md) · [plan](../analysis/plans/aud30_live_guardrail_removal_plan_20260620.md)                                                                                                                                                                                                                  |
| **次**     | **G-YEAR pilot**（Tier S 軽量）             | ✅ **2026-06-20 closed** — pilot_abort — [closure](../analysis/evidence/stage1_gyear_pilot_closure_20260620.md) · full L4 **保留**                                                                                                                                                                                                                                                                     |
| **—**      | **v41 W4** — FPA 再実行                     | ✅ **2026-06-13 完走** — DSR/PBSR · CLV · equity PNG — [evidence](../analysis/evidence/fpa003_fpa004_performance_audit_20260613.md)                                                                                                                                                                                                                                                                    |
| **常時**   | 品質サイクル · spec 同期                    | ad hoc                                                                                                                                                                                                                                                                                                                                                                                                 |
| **active** | **v43 Y4** — 本番再開                       | **2026-06-21** 再開 · **w24〜w38 P0-A 完走** — [plan](../analysis/plans/v43_y4_prod_resume_prep_plan_20260621.md) · [w38](../analysis/evidence/p0a_w38_prep_20260925.md)                                                                                                                                                                                                                               |
| **次**     | **P0-A 2026w29**                            | ✅ **2026-07-29 完走** — [`p0a_w29_prep_20260729.md`](../analysis/evidence/p0a_w29_prep_20260729.md) · `stop`                                                                                                                                                                                                                                                                                          |
| **次**     | **P0-A 2026w30**                            | ✅ **2026-07-29 完走** — [`p0a_w30_prep_20260729.md`](../analysis/evidence/p0a_w30_prep_20260729.md) · `stop`                                                                                                                                                                                                                                                                                          |
| **次**     | **P0-A 2026w31**                            | ✅ **2026-08-07 完走** — [`p0a_w31_prep_20260807.md`](../analysis/evidence/p0a_w31_prep_20260807.md) · `stop` · [batch B](../analysis/evidence/ops_weekly_batch_b_20260807.md)                                                                                                                                                                                                                         |
| **次**     | **P0-A 2026w32**                            | ✅ **2026-08-12 完走** — [`p0a_w32_prep_20260812.md`](../analysis/evidence/p0a_w32_prep_20260812.md) · `stop` · [batch B](../analysis/evidence/ops_weekly_batch_b_20260812.md)                                                                                                                                                                                                                         |
| **次**     | **P0-A 2026w33**                            | ✅ **2026-08-19 完走** — [`p0a_w33_prep_20260819.md`](../analysis/evidence/p0a_w33_prep_20260819.md) · `stop` · [forward](../analysis/evidence/doctrine_integration_gate1_forward_20260818.md) · [batch B](../analysis/evidence/ops_weekly_batch_b_20260819.md)                                                                                                                                        |
| **次**     | **P0-A 2026w34**                            | ✅ **2026-09-24 完走** — [`p0a_w34_prep_20260924.md`](../analysis/evidence/p0a_w34_prep_20260924.md) · `stop` · [forward](../analysis/evidence/doctrine_integration_gate1_forward_20260924.md) · [batch B](../analysis/evidence/ops_weekly_batch_b_20260925.md)                                                                                                                                        |
| **次**     | **P0-A 2026w35**                            | ✅ **2026-09-24 完走** — [`p0a_w35_prep_20260924.md`](../analysis/evidence/p0a_w35_prep_20260924.md) · `stop` · [batch B](../analysis/evidence/ops_weekly_batch_b_20260925.md)                                                                                                                                                                                                                         |
| **次**     | **P0-A 2026w36**                            | ✅ **2026-09-25 完走** — [`p0a_w36_prep_20260925.md`](../analysis/evidence/p0a_w36_prep_20260925.md) · `stop` · [batch B](../analysis/evidence/ops_weekly_batch_b_20260925.md)                                                                                                                                                                                                                         |
| **次**     | **P0-A 2026w37**                            | ✅ **2026-09-25 完走** — [`p0a_w37_prep_20260925.md`](../analysis/evidence/p0a_w37_prep_20260925.md) · `stop` · [batch B](../analysis/evidence/ops_weekly_batch_b_20260925.md)                                                                                                                                                                                                                         |
| **次**     | **P0-A 2026w38**                            | ✅ **2026-09-25 完走** — [`p0a_w38_prep_20260925.md`](../analysis/evidence/p0a_w38_prep_20260925.md) · `stop` · [batch B](../analysis/evidence/ops_weekly_batch_b_20260925.md)                                                                                                                                                                                                                         |
| **次**     | **P0-A 2026w39**                            | **週末データ待ち** — 開催 2026-09-21〜27 · `TEST_END=2026-09-27` · 現時点 319 行（未完）                                                                                                                                                                                                                                                                                                               |
| **次**     | **週次監査自己ラッチ防止**                  | ✅ **2026-08-14 実装+再実行** — w25〜w32 見送り 100% 解消 · 残主因は予測差 — [evidence](../analysis/evidence/weekly_portfolio_health_audit_latch_prevention_20260814.md)                                                                                                                                                                                                                               |
| **次**     | **予測差ゲート感度（ラッチ後）**            | ✅ **2026-08-14** — 閾値下げは BET↑·回収率↓ · **本番閾値据え置き** · Q-F3-2 否決維持 — [evidence](../analysis/evidence/confidence_gap_sensitivity_post_latch_20260814.md)                                                                                                                                                                                                                              |
| **次**     | **予測差・校正レイヤ影診断 A**              | ✅ **2026-08-15** — eval>WF だが通過≈33% · **B 伸びしろ小 · C（モデル本体）推奨** — [evidence](../analysis/evidence/weekly_gap_layer_shadow_diag_20260815.md)                                                                                                                                                                                                                                          |
| **次**     | **案C 精査（予測差 · モデル本体）**         | ✅ **2026-08-15** — aux 列不一致で無効を実測 · **C1 影計画 draft** — [scrutiny](../analysis/evidence/stage1_gap_model_body_scrutiny_20260815.md) · [plan](../analysis/plans/stage1_ranking_aux_gap_shadow_plan_20260815.md)                                                                                                                                                                            |
| **次**     | **C1 ranking_aux 影（予測差）**             | ❌ **2026-08-15 No-Go** — w015 通過≈33%（A と同水準）· C1 close — [evidence](../analysis/evidence/stage1_ranking_aux_gap_shadow_20260815.md)                                                                                                                                                                                                                                                           |
| **次**     | **GAP-BODY-1（予測差 · 本体 C1 後）**       | ✅ **2026-08-15 closed** — 二重 KPI（lgbm_cap）差·ROI とも no_go · 閾値/温度本番禁止維持 — [closure](../analysis/evidence/stage1_gap_body_lane_closure_20260815.md) · [dual KPI](../analysis/evidence/stage1_gap_body_dual_kpi_lgbm_cap_20260815.md)                                                                                                                                                   |
| **次**     | **GAP-RULE-1（差ゲート規則影）**            | ✅ **2026-08-15 closed** — C1/C1b とも買い増し·ROI不合格 · 閾値据え置き維持 — [closure](../analysis/evidence/stage1_gap_rule_scope_lane_closure_20260815.md) · [evidence](../analysis/evidence/stage1_gap_rule_scope_shadow_20260815.md)                                                                                                                                                               |
| **次**     | **eval_lomo 本番 · NAS 反映**               | ✅ **2026-08-12 完了**（開発 + NAS）· ✅ **1 開催観察 2026-08-16** — [activation](../analysis/evidence/stage1_live_calibration_eval_lomo_prod_activation_20260730.md) · [観察](../analysis/evidence/eval_lomo_prod_one_meet_observation_20260816.md) · ロールバックなし · BET 1/36（差ゲート既知）                                                                                                     |
| **次**     | **Doctrine 層 A W4**                        | ✅ **2026-07-09 完走** — [gate1 forward](../analysis/evidence/doctrine_integration_gate1_forward_20260708.md) · P1 shadow ❌（auto_halt）                                                                                                                                                                                                                                                              |
| **次**     | **Gate 1 正式通過**                         | **延期** — 2026-06-23 Session B 実施済 · 再開: prod 採用ゲート **連続 2 週 PASS** — [minutes](../analysis/evidence/doctrine_integration_gate1_session_b_council_minutes_20260623.md)                                                                                                                                                                                                                   |
| **✅**     | **COMP-P1** — 標準固定後 補完プリセット探索 | **2026-06-21 closed** — 生存 **0** · 3 枠維持 — [minutes](../analysis/evidence/stage1_comp_p1_council_minutes_20260621.md) · [plan](../analysis/plans/stage1_post_standard_complementary_preset_discovery_plan_20260621.md)                                                                                                                                                                            |
| **✅**     | **COMP-P2** — AT-03 ③ 独立 · 別券種再探索   | **2026-06-22 closed** — 生存 **0** · 別券種差替見送り · 3 枠維持 — [minutes](../analysis/evidence/stage1_comp_p2_council_minutes_20260622.md) · [closure](../analysis/evidence/stage1_comp_p2_lane_closure_20260622.md) · [plan](../analysis/plans/stage1_comp_p2_at03_layer3_independent_plan_20260621.md)                                                                                            |
| **active** | **PATB** — Pattern B ラインアップ再定義     | **PATB-S2 closed (S2-R)** — [D1/D2](../analysis/evidence/stage1_patb_s2_shadow_execution_20260628.md) · [D3](../analysis/evidence/stage1_patb_s2_d3_shadow_execution_20260628.md) · PATB-5 **deferred** · **本番 TOML 自動反映禁止**                                                                                                                                                                   |
| **—**      | **合議待ち一括**                            | ✅ **2026-06-21 closed** — [closure](../analysis/evidence/v43_pending_councils_batch_closure_20260621.md)                                                                                                                                                                                                                                                                                              |

プローブ（**日次推奨** · w39 週末待ち）: `uv run task analysis:probe-doctrine-forward-weeks` · 直近完走 — [immediate §3](../analysis/evidence/data_wait_immediate_tasks_20260623.md)

---

## 月次保守スケジュール（正本）

**施行日**: 毎月 **第1月曜日**（JST カレンダー）。祝日でも月曜を正とする。

**対象（Y1 バッチ）**: preset trial · COMBO-87106 · deploy shadow pilot · FPA003/FPA004 — 本番 TOML 自動反映 **禁止**。

**2026-06 例外**: 初回バッチは 2026-06-20/21 に ad hoc 完走。**2026-07-06（7月第1月曜）** から本スケジュールを適用する。

| 順  | 項目                             | コマンド / 手順                                                                                                                                                         |
| --- | -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | preset trial 観測                | `uv run task analysis:stage1-preset-p3-trial-observation`                                                                                                               |
| 2   | COMBO 観測（OOF バックアップ先） | `uv run task analysis:run-combo87106-observation -- --round N --backup-oof-first`                                                                                       |
| 3   | deploy shadow pilot              | `uv run task analysis:stage1-deploy-shadow-pilot-observation -- --round N` — [checklist 2026-07-06](../analysis/plans/v43_y1_monthly_maintenance_checklist_20260706.md) |
| 4   | FPA 性能監査                     | `uv run task analysis:run-five-presets-performance-audit` + FPA003（legacy_five）— 同 batch 参照                                                                        |

**記録**: 月 1 回、上記 4 件を **同一日** に完走する。チェックリスト正本: [`v43_y1_monthly_maintenance_checklist_20260706.md`](../analysis/plans/v43_y1_monthly_maintenance_checklist_20260706.md) · サマリ evidence は [`v42_x3_monthly_maintenance_batch_20260620.md`](../analysis/evidence/v42_x3_monthly_maintenance_batch_20260620.md) 形式（`v43_y1_monthly_maintenance_batch_YYYYMMDD.md`）を推奨。

**正本**: 本節 · [`v43_maintenance_and_research_plan_2026q3.md`](../plan/active/v43_maintenance_and_research_plan_2026q3.md) · [`operations-guide.md`](operations-guide.md) §5.11

---

## 今週の優先タスク（本番運用再開時 · 保管）

> **現時点では実行不要。** 本番運用を再開するときは [`development-posture.md`](development-posture.md) §4 を先に読む。

**Doctrine Integration（2026-06-08 記録 · 保管）**: **C#25 案 C** — [Prod GO](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) **NAS 反映完了**（C25-GO-1）· **C25-GO-2 forward 目視完走**（[w23 evidence](../analysis/evidence/doctrine_integration_bet_type_spec_c25_go2_forward_20260608.md)）· **W1 層 A 本実行完走**（[gate1 forward](../analysis/evidence/doctrine_integration_gate1_forward_20260608.md) · 2026w23）。**w23 P0-A 全鎖**（AUD-2）**2026-06-08** 完走。

**マルチユーザー + 自動予測（2026-06-08 更新）**: **Phase 0 Gate 0 PASS** · **Phase 5 GO**（AUD-5 自動予測実走確認 **2026-06-08** — [aud5 closure](../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md)）· **PLAY モード廃止** · **P17 legacy UI 削除（AUD-11）**（2026-06-04）。**P17 Stage 5 4b** — [410 クローズ](../analysis/evidence/p17_prod_410_closure_20260608.md) **2026-06-08**（pytest 契約 + 本番未認証 401 確認）。**stepe shadow メタ** — [w23 更新](../analysis/evidence/stepe_meta_w23_update_20260608.md) **2026-06-08** 完走。

**戦術 v3（2026-06-08 更新）**: O3 **条件付き staging GO** · **O2 フォロー M6 完走** · **AUD-12 完了（v2 env 削除）** · **Operator 本番試用 GO**（管理者限定 · [`operator prod activation`](../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md)）· **AUD-26 観察再開**（Phase Q 正式 GO は未了）。正本: [`tactic-preset-v3-design-plan.md`](../history/plans/tactic-preset/tactic-preset-v3-design-plan.md) · Q7 [`phase_q_q7_no_go_closure_20260605.md`](../analysis/evidence/phase_q_q7_no_go_closure_20260605.md)。

**Phase Q — 執行スタック再校正（2026-06-05 クローズ）**: **Q1–Q7 完走 · G-Q6 NO-GO · `phase_q_closed_no_go`**。正本: [`v36_phase_q_execution_remediation.md`](../history/plans/phase-remediation/v36_phase_q_execution_remediation.md) · Q7 [`phase_q_q7_no_go_closure_20260605.md`](../analysis/evidence/phase_q_q7_no_go_closure_20260605.md) · 全体 [`phase_q_full_report_20260605.md`](../analysis/evidence/phase_q_full_report_20260605.md) · backlog **AUD-27 クローズ**。

**Phase R — L1 管線再設計（2026-06-05 クローズ）**: **administrative_ng_close** · R5-precheck/R4 NG 根拠 · **R5-final deferred**（6 月 OOF 後 post-close audit）。正本: [`phase_r_r6_closure_minutes_20260605.md`](../analysis/evidence/phase_r_r6_closure_minutes_20260605.md) · [`v37_phase_r_l1_pipeline_rebuild.md`](../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md) · backlog **AUD-28 closed**。

**Phase T — Strong L1（2026-06-09 能動レーン完走）**: **c8 = research baseline**。能動レーンは T6-proxy + P0 で **active_lane_closed**。**正式 T-G6 waived** — [`v39_u2_lanes_waived_20260609.md`](../analysis/evidence/v39_u2_lanes_waived_20260609.md)。正本: [`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md) · backlog **AUD-29 active_lane_closed**。

**オッズ時点パイプライン（2026-05-31 合議・2026-06-01 運用締め）**: 設計正本 [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md)。**段階 0〜3（C・D2・D3）完了**。**段階 4（E）Sprint 1〜3 完了**（2026-06-01）— 研究レーンのみ・**本番 Stage1 / Meta 配線は No-Go**（[`otp_e_trajectory_sprint3_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md)）。

**v3.1 研究レーン（2026-06-03）**: G2-full §10.1 **PASS** · **I5 完走** · **Phase N 完走・NG クローズ (`phase_n_closed_ng`)** · E5 再開不可 · Phase M **日次 shadow 継続**。**freeze / 本番採用禁止** — 正本: [`layer1_t6_n4_gate_decision_20260603.md`](../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md) · [`v35_phase_n_strategy_layer_remediation.md`](../history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md)

| ID      | 段階         | 内容                                                                                       | 完了条件（要約）                                                                                                                                                                                                   |
| ------- | ------------ | ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| OTP-C   | **C**        | 観測契約統一 — `OddsObservation` 配線（`prediction_service` → Meta live / ポートフォリオ） | **完了**（2026-05-31）                                                                                                                                                                                             |
| OTP-D2  | **D 段階 2** | τ 特徴 — `append_meta_minutes_before_features`・メタ CSV・Meta live・replay ストラット     | **完了**（2026-05-31）。ゲート: replay・分単位集計で許容範囲と判定                                                                                                                                                 |
| OTP-D3  | **D 段階 3** | Meta 再学習・本番主系化（Decision 層はスコープ外）                                         | **完了（開発ホスト）**（2026-06-01）— Run `.../20260601-015515/`・`artifacts/models/meta_*`。運用締め: [`otp_ops_recommended_sequence_20260601.md`](../analysis/evidence/otp_ops_recommended_sequence_20260601.md) |
| OTP-E   | **E 段階 4** | 軌道特徴 R&D                                                                               | **Sprint 3 完了・本番 No-Go** — [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md) · `analysis:otp-e-trajectory-sprint3`                          |
| OTP-OPS | **運用**     | 別ホスト同期・P0 w22・replay 再掲                                                          | **NAS 同期完了**（2026-06-01）。**P0 w22 完走**（2026-06-01）— [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md)                                                                         |

**証跡索引（OTP）**:

| 用途                       | パス                                                                                                                                                                                                                                                                                                               |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| D3 ゲート・§7.1 残差       | [`otp_d3_tau_phase_d_20260601.md`](../analysis/evidence/otp_d3_tau_phase_d_20260601.md)                                                                                                                                                                                                                            |
| 運用締め・完了判定         | [`otp_ops_recommended_sequence_20260601.md`](../analysis/evidence/otp_ops_recommended_sequence_20260601.md)                                                                                                                                                                                                        |
| 週次メモ（残差 R-τ-1〜5）  | `artifacts/monitoring/mvp_weekly/weekly_memo_otp_d3_known_residuals_20260601.md`                                                                                                                                                                                                                                   |
| replay 粗ストラタ          | `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_otp_d2_20260531.json`                                                                                                                                                                                                                                  |
| replay Post-D3             | `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_w19_w21_post_d3_20260601.json`                                                                                                                                                                                                                         |
| OTP-E Sprint 1             | [`otp_e_trajectory_sprint1_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint1_20260601.md)                                                                                                                                                                                                                |
| OTP-E Sprint 2 (IC w19-21) | [`otp_e_trajectory_sprint2_ic_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint2_ic_w19_w21_20260601.md) · `artifacts/monitoring/otp_e/trajectory_sprint2_ic_w19_w21.json` · 週カレンダー補足 [`otp_e_trajectory_sprint2_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint2_20260601.md) |
| OTP-E Sprint 3             | [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md) · `artifacts/monitoring/otp_e/trajectory_sprint3_w19_w21.json`                                                                                                                                 |
| OTP-E 週カレンダー         | `src/vanguard/analysis/otp_e_week_calendar.py`（Sprint 2 補助）                                                                                                                                                                                                                                                    |
| Sprint 2 holdout CSV       | `artifacts/monitoring/otp_e/_sprint2_holdout_predictions.csv`（**Git 除外**・Sprint 3 再生成可）                                                                                                                                                                                                                   |
| replay 分単位              | `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_by_minute_20260531.json`                                                                                                                                                                                                                               |
| 実装履歴                   | [`results-history.md`](../history/results-history.md) §6.24–§6.28                                                                                                                                                                                                                                                  |

---

## 未完了・本番未反映キュー（実装監査 2026-06-04 同期）

正本: [`plan_implementation_audit_20260603.md`](../review/plan_implementation_audit_20260603.md)（§6 で 2026-06-04 追記） · Doctrine 詳細: [`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md) §0.2

**コード実装率 91% · 本番反映率 58%** — 未消化の中心は **層 A forward W2/W3（P0-A 完走 · 層 A 週次未）** と **Gate 1–3 連続 2 週 PASS**。**v31 Phase N は NG クローズ済**（E5 再開不可）。

### 運用・DB / 開催日待ち

| ID    | 項目                              | 状態              | トリガ         | 正本                                                                                                                                                                                                  |
| ----- | --------------------------------- | ----------------- | -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| AUD-1 | Gate 1–4 層 A 正式                | ✅ **2026-06-08** | W1 本実行完走  | [gate1 forward](../analysis/evidence/doctrine_integration_gate1_forward_20260608.md) · `run_doctrine_layer_a_weekly.py --skip-primary`                                                                |
| AUD-2 | P0-A w23 全鎖（L1 鎖）            | ✅ **2026-06-08** | 同上           | `scripts/ops/p0a_l1_w23_when_ready.sh` · `mvp_weekly/2026w23.json`                                                                                                                                    |
| AUD-3 | P17 Stage 5 **4b** 本番 410 ログ  | ✅ **2026-06-08** | w23 週次完走後 | [410 closure](../analysis/evidence/p17_prod_410_closure_20260608.md) · [w23 monitor](../analysis/evidence/p17_stage5_w23_monitor_20260608.md)                                                         |
| AUD-4 | C25-GO-2 BetTypeSpec forward 目視 | ✅ **2026-06-08** | w23 P0-A 後    | [c25_go2_forward](../analysis/evidence/doctrine_integration_bet_type_spec_c25_go2_forward_20260608.md)                                                                                                |
| AUD-5 | 自動予測初回 `success` / t6 retry | ✅ **2026-06-08** | 運用者確認     | [aud5 closure](../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md) · [`multi-user-auto-predict-plan.md`](../history/plans/multi-user-auto-predict/multi-user-auto-predict-plan.md) |

### 本番 TOML / prod 未反映（コード済 · P2 開発レーン 2026-06-09 クローズ）

| ID     | 項目                  | 現行本番          | 開発 Shadow 採否 | 設定正本                                                                                                                                    |
| ------ | --------------------- | ----------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| AUD-6  | P1 ¼ Kelly            | ⅛ Kelly (`0.125`) | **DEV_ADOPT**    | `budget_profile_5000_180000_shadow_kelly_full.toml` · +13.3pp [closure](../analysis/evidence/phase_p1_unreflected_impl_closure_20260609.md) |
| AUD-7  | P2 zone_filter        | OFF               | **DEV_ADOPT**    | `budget_profile_5000_180000_shadow_zone_filter.toml` · +30.9pp 同上                                                                         |
| AUD-8  | P4 Firm bounded       | α=0.0             | **DEV_ADOPT**    | `artifacts/portfolio_opt/firm_bounded_20260527/best_portfolio_config.toml` · +41.0pp 同上                                                   |
| AUD-9  | P5 Decision threshold | `=0`              | **REJECT**       | MILP path **107.5%** (−13.8pp) 同上                                                                                                         |
| AUD-10 | P6 race_type_filter   | OFF / 延期        | **DEV_ADOPT**    | `budget_profile_5000_180000_shadow_race_type_filter.toml` · +30.9pp 同上                                                                    |

**推奨開発 Shadow スタック**: **COMBO-87106**（firm_bounded + zone + race_type + ¼ Kelly）· overlay TOML `budget_profile_5000_180000_shadow_combo_firm_zone_race_kelly.toml`。**月次観測の判定正本**は **再生成 OOF 上の baseline 比**（`reference_mode=regenerated_oof_baseline`）。U1 **222.6%** (+101.3pp) は **2026-06-09 歴史参照**（凍結 OOF 消失のため round 4 再現基準には使わない）。**本番 TOML 自動反映なし** — Gate / 層 A は本番再開時に再評価。

### 未実装・コード整理

| ID     | 項目                                              | 状態                        | 正本                                                                                                                                                      |
| ------ | ------------------------------------------------- | --------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| AUD-11 | P17 legacy UI 削除                                | ✅ **2026-06-04**           | [`doctrine_integration_P17_legacy_ui_removal_20260604.md`](../analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md)                   |
| AUD-12 | `VANGUARD_TACTIC_PROFILE_V2` 削除                 | ✅ **2026-06-08**           | [`tactic-preset-redesign-plan.md`](../history/plans/tactic-preset/tactic-preset-redesign-plan.md) §8 O5 · AUD-12                                          |
| AUD-13 | C#19 最大連敗事前開示 UI                          | ✅ **2026-06-09 正式 GO**   | [psych council](../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md) · `pro_race_tactic_streak_reference`     |
| DEV-1  | **rank_ratio**（Zone 観測列）                     | ✅ **2026-06-09** 開発実装  | `zone.py` · `features.py` · Layer1 禁止列維持 · [`dev_lane_impl_batch_20260609.md`](../analysis/evidence/dev_lane_impl_batch_20260609.md)                 |
| DEV-2  | **P7 shrink**（`guardrail_multiplier`）           | ✅ **2026-06-09** 開発実装  | 週次 · ライブ配線 · 本番 TOML 自動反映なし · 同上 evidence                                                                                                |
| AUD-30 | **ライブ購入停止・週次ガードレールの完全削除**    | ✅ **2026-06-20 closed**    | Phase 1 完了 — [`aud30_live_guardrail_removal_closure_20260620.md`](../analysis/evidence/aud30_live_guardrail_removal_closure_20260620.md) · 監視のみ維持 |
| DEV-3  | **P4-OPT 2>4>1>3 統合パイプライン**               | ✅ **2026-06-09** CLI       | `analysis:p4-opt-pipeline` · 同上 evidence                                                                                                                |
| DEV-4  | **裁量予算 vessel**（週次 1%）                    | ✅ **2026-06-09 正式 GO**   | [psych council](../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md) · OVERRIDE_LOSS 並行                     |
| AUD-14 | v31 Phase **I5** 4 preset 再 BT                   | ✅ 完走 · D6 87.9%          | [`layer1_t6_i5_preset_backtest_20260603.md`](../../docs/analysis/evidence/layer1_t6_i5_preset_backtest_20260603.md)                                       |
| AUD-15 | v31 G2 **D6 ROI** ゲート再 PASS                   | **未達・確定** (N4: 87.86%) | [`layer1_t6_n4_gate_decision_20260603.md`](../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md)                                                   |
| AUD-20 | v31 Phase **N0** I5 合議 · Phase N 分岐           | ✅ **2026-06-03**           | [`layer1_t6_n0_consensus_20260603.md`](../analysis/evidence/layer1_t6_n0_consensus_20260603.md)                                                           |
| AUD-21 | v31 Phase **N1** funnel counterfactual            | ✅ **2026-06-03**           | [`layer1_t6_n1_funnel_counterfactual_20260603.md`](../analysis/evidence/layer1_t6_n1_funnel_counterfactual_20260603.md)                                   |
| AUD-22 | v31 Phase **N2** basket overlay BT                | ✅ **2026-06-03**           | [`layer1_t6_n2_basket_overlay_20260603.md`](../analysis/evidence/layer1_t6_n2_basket_overlay_20260603.md)                                                 |
| AUD-24 | v31 Phase **N4** gate decision · Phase N クローズ | ✅ **2026-06-03**           | [`layer1_t6_n4_gate_decision_20260603.md`](../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md)                                                   |
| AUD-23 | v31 Phase **N3** strategy 4-preset BT             | ✅ **2026-06-03**           | [`layer1_t6_n3_strategy_backtest_20260603.md`](../analysis/evidence/layer1_t6_n3_strategy_backtest_20260603.md)                                           |

### 研究・観測（本番禁止 · 継続中）

| ID     | 項目                                  | 状態                                                                        | 正本                                                                                                                                                                                                                                                                                                                                                                                                          |
| ------ | ------------------------------------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| AUD-16 | Phase M 日次 shadow 観測              | ✅ **2026-06-09** 開発観測クローズ                                          | [`phase_p1_research_record_closure_20260609.md`](../analysis/evidence/phase_p1_research_record_closure_20260609.md) · `analysis:run-phase-m-shadow-run-daily-batch`                                                                                                                                                                                                                                           |
| AUD-17 | v31 E5 adoption（t6-native 系列）     | **不可** (N4 NG クローズ)                                                   | E5 `not_approved` · 別レーンで再設計                                                                                                                                                                                                                                                                                                                                                                          |
| AUD-18 | OTP-E 本番配線                        | ✅ **No-Go 記録完走**（意図的）                                             | [`phase_p1_research_record_closure_20260609.md`](../analysis/evidence/phase_p1_research_record_closure_20260609.md) · `odds-time-pipeline-design.md` §7.2                                                                                                                                                                                                                                                     |
| AUD-19 | P5-1 異種アンサンブル主系昇格         | ✅ **棚上げ記録完走**（オンデマンド）                                       | [`phase_p1_research_record_closure_20260609.md`](../analysis/evidence/phase_p1_research_record_closure_20260609.md) · `future-work-track.md` §8                                                                                                                                                                                                                                                               |
| AUD-25 | 戦術 v3 O2 フォロー（M6）             | ✅ **2026-06-04**                                                           | [`tactic_preset_v3_o2_followup_20260604.md`](../analysis/evidence/tactic_preset_v3_o2_followup_20260604.md) · `analysis:build-tactic-preset-v3-o2-followup`                                                                                                                                                                                                                                                   |
| AUD-26 | 戦術 v3 Operator 本番観察（1〜2 週）  | **進行中**（2026-06-08 試用 GO · **2026-09-25** 週次更新 · w34–w38 影 KPI） | [`tactic_preset_v3_operator_prod_activation_20260608.md`](../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · [週次 20260819](../analysis/evidence/tactic_preset_v3_operator_observation_20260819_weekly.md) · [batch B](../analysis/evidence/ops_weekly_batch_b_20260819.md) · [`phase_q_q7_no_go_closure_20260605.md`](../analysis/evidence/phase_q_q7_no_go_closure_20260605.md) |
| AUD-27 | **Phase Q** 執行スタック再校正        | ✅ **クローズ**（Q7 NO-GO）                                                 | [`v36_phase_q_execution_remediation.md`](../history/plans/phase-remediation/v36_phase_q_execution_remediation.md) · [`phase_q_q7_no_go_closure_20260605.md`](../analysis/evidence/phase_q_q7_no_go_closure_20260605.md)                                                                                                                                                                                       |
| AUD-28 | **Phase R** L1 · t6-native 管線再設計 | **closed / NG · R5-final deferred**                                         | [`phase_r_r6_closure_minutes_20260605.md`](../analysis/evidence/phase_r_r6_closure_minutes_20260605.md) · [`v37_phase_r_l1_pipeline_rebuild.md`](../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md) — administrative_ng_close。6 月 OOF 後 post-close audit。                                                                                                                             |
| AUD-29 | **Phase T** strong L1 model rebuild   | ✅ **active_lane_closed**（能動レーン 2026-06-09 · **正式 T-G6 waived**）   | [`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md) · [`v39_u2_lanes_waived_20260609.md`](../analysis/evidence/v39_u2_lanes_waived_20260609.md)                                                                                                                                                                                                         |

運用の二系統（週次 t6 vs 本番 τ）は [`operations-guide.md`](operations-guide.md) §5.0.0.4。API 契約は [`api-and-data-contract.md`](../spec/api-and-data-contract.md) §4.7.2。P0 / Doctrine データ待ちプローブ正本は `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（`uv run task analysis:probe-doctrine-forward-weeks`）。

本書は**開発優先キュー**（冒頭）と**本番運用キュー**（週次・Gate 節）を持つ。背景方針は [`development-posture.md`](development-posture.md) · [`strategy-and-roadmap.md`](strategy-and-roadmap.md)。週次手順は [`operations-guide.md`](operations-guide.md)（**必須**）。**更新先一覧**は [`docs-sync.md`](docs-sync.md)。

### メインエンジニアリング軸（Layer1 / Decision）

**現在地（2026-06-08）**: [`strategy-and-roadmap.md#現在地2026-06-08-更新`](strategy-and-roadmap.md#現在地2026-06-08-更新) を正本とする。

| 領域                      | 正本                                                                                                                                                                                                                                            | 備考                                                                  |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| **Phase Q 執行スタック**  | [`v36_phase_q_execution_remediation.md`](../history/plans/phase-remediation/v36_phase_q_execution_remediation.md)                                                                                                                               | **Q1–Q7 完走 · NO-GO クローズ** · 2026 Q1 = 診断専用                  |
| **Phase R L1 管線**       | [`v37_phase_r_l1_pipeline_rebuild.md`](../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)                                                                                                                                   | **closed** · R5-final **deferred**                                    |
| **Phase T Strong L1**     | [`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)                                                                                                                                       | **active_lane_closed** · 研究 L1=show/top3 v2c · **正式 T-G6=waived** |
| Layer1 / Decision 契約    | [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md)                                                                                                                                                                        | 禁止列 JSON · `layer1_pure` · Phase A `db_*` 同梱                     |
| **Layer1 純粋レーン移行** | 本番 c02 鎖（`include_odds=true`・`artifacts/models` 市場列あり）は spec §2 **別枠**。主軸 I1 へは **layer1_pure 鎖 WF → 採用ゲート → models 差替**を別 Phase で実施（新規 TOML は `layer1_pure=true` 必須 · `ModelConfig` ロード時 warn あり） | 合議・evidence 固定後に P0 鎖切替                                     |
| A2 前走 ON 研究 H1–H72    | [`a2_prev_research`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) · [`a2_prev_scalars`](../analysis/evidence/a2_prev_scalars_layer1_pure_r1_20260423.md) §8.1                                                    | **2026-04-29 打ち切り** · H73+ 着手禁止                               |
| Decision Shadow           | [`decision_layer_shadow_evaluation_20260424.md`](../analysis/evidence/decision_layer_shadow_evaluation_20260424.md) §8.6                                                                                                                        | **本番 `decision_score_threshold > 0` は投入しない**                  |
| ワークストリーム A        | [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md) §8.5 · [`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) §10                                                               | 新週 **P0-A を優先**                                                  |

**補助 CLI**: `uv run task analysis:dump-layer1-feature-inventory` · `analysis:build-decision-dataset-schema` · `analysis:train-decision-stub` / `analysis:train-decision-lgbm` · `analysis:score-decision-predictions`（詳細は spec · evidence 参照）。

#### Layer1 純粋レーン移行計画（I1 · R-repo_head-001/002）

本番 c02 鎖（`include_odds=true`・`artifacts/models/stage1_feature_columns.json` に市場列あり）は [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md) §2 **別枠**として当面維持する。主軸 I1（`layer1_pure`）への段階移行は **P0 鎖切替前に合議で evidence 固定**する。

| 段階 | 内容                                                                                               | 完了条件                                                                    | 状態                                                                                                                                                                                                                      |
| ---- | -------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| L1-0 | 新規 WF TOML テンプレートに `layer1_pure=true` を必須化（省略 + `include_odds=true` footgun 防止） | doc / テンプレート grep · `ModelConfig` ロード時 warn 確認                  | ✅ **2026-06-02** — [`walk_forward_layer1_pure.template.toml`](../../configs/backtest/walk_forward_layer1_pure.template.toml) · spec §4.1 · [batch 1–7](../analysis/evidence/immediate_tasks_batch_1_to_7_20260602.md) §2 |
| L1-1 | `layer1_pure=true` 鎖で Walk-Forward 完走 → 採用ゲート（I2）PASS                                   | evidence 1 枚 · banned JSON と feature columns 突合                         | ✅ **2026-06-02** — `layer1_pure_wf_l1_1_i2_20260602/20260602-121724` · roi=1.72 · I2 PASS · [evidence](../analysis/evidence/layer1_pure_wf_l1_1_20260602.md)（H16 派生 · テンプレ単体は I2 未達）                        |
| L1-2 | `artifacts/models` を L1-1 Run の `stage1_*` で差替 → P0-A 1 週 shadow 比較                        | `prediction_source_divergence` 監査 · Meta CSV 再生成                       | ✅ **2026-06-02** — w22 shadow 完走 · divergence 記録 · [evidence](../analysis/evidence/layer1_pure_l1_2_shadow_w22_20260602.md) · `scripts/ops/l1_2_shadow_w22.sh`                                                       |
| L1-3 | 合議可決後、P0 本番鎖を c02 別枠から L1 鎖へ切替                                                   | `results-history` §6 · `operations-guide` §5.1.3 · 別ホスト `stage1_*` 同期 | ✅ **2026-06-02** — 開発ホスト + NAS + API 再起動・スモーク · [evidence](../analysis/evidence/layer1_pure_l1_3_cutover_20260602.md) · **残**: P0 TOML 鎖（w23 到達後）                                                    |

**禁止**: L1-3 前に本番 `artifacts/models` を無断差替しない。**新規 TOML 生成時**は `layer1_pure=true` を省略しない（`profitability_runner` 入口 warn あり）。

### P0 以外の前進キュー（2026-04-29 消化済み）

| 領域                    | 状態                                | 次トリガ                         |
| ----------------------- | ----------------------------------- | -------------------------------- |
| A2 前走 ON ablation     | **打ち切り**（§8.1 行 65 まで固定） | 合議で明示再開まで着手しない     |
| 仕様横断（H1–H62 索引） | **完了**                            | 変更時のみ差分更新               |
| P1〜P3・P2-7 Step5      | **オンデマンド**                    | 本書「残課題」・インシデント駆動 |

### 運用ポリシー（新週到達とバックテスト）

> **本番運用あり（2026-06-21 再開）**: 以下は現在有効なゲートである。停止・再開時は [`development-posture.md`](development-posture.md) §4 を正本とする。

- **ゲートとして必須（本番運用時）**: 対象 ISO 週のデータ到達後の **P0-A** 一巡（`operations-guide.md` §3.1.1）
- **必須としない**: 新週未到達の空監査 · 研究のたびの週次パイプライン
- **新週以外**: `profitability_runner` · 感度バッチ · 必要時のみ多週 shadow（§3.6）
- 変更後: `uv run task quality`

### 開発スピード優先の本番デプロイ（週次監査の省略）

**意図**: コンテナ・API を早く本番相当環境（例: NAS 上の `docker compose`）へ載せ、**P0-A（`run-weekly-pipeline`）や `check-weekly-operation-status` をデプロイ直前に回さない**運用を明示する。

- **CI/CD の事実**: `.github/workflows/ci.yml` / `cd.yml` は **週次監査を実行しない**。デプロイの成否は品質ジョブ・SSH・起動後ヘルスチェックに依存する。
- **省略してよいもの**: 当該デプロイの直前に、**新週到達を待たず**に週次パイプライン・週次ヘルスチェックを完了すること（開発・検証サイクルの短縮用）。
- **省略してはならないもの（最低限）**:
  - main への取り込み前の **品質ゲート**（`uv run task quality` 相当。CI が PR/push で実行する）
  - デプロイ後の **API ヘルス**（CD 内の `curl` 等。手動デプロイ時も同等を確認する）
  - **本番 `.env` の認証・ドキュメント**（`VANGUARD_INTERNAL_AUTH_SECRET` 必須・`VANGUARD_API_DOCS_ENABLED=0` 推奨。`operations-guide.md` §5.0.0.3）
  - **`artifacts/models`（`stage1_*`・`meta_*`）・ポートフォリオ TOML・環境変数**を変えたときの整合と **`docker compose restart api`**（`operations-guide.md` §5.1）
- **リスク**: `mvp_weekly`・補正係数・`recommended_action` が「最新週の運用正本」とずれたままになる。**実資金・対外向けの厳密運用**に切り替える前に、到達済み新週で **P0-A を埋め戻す**こと。多モデル受入（`check-weekly-operation-status`）は `operations-guide.md` §3.8 を参照。

### P0-A 新週到達後トラック（最優先）

手順の**正本**は [`operations-guide.md`](operations-guide.md) **§3.1.1** である。本節はチェックリストと当週テンプレ（P0-B.1）を保持する。

- [x] **到達**: `confirmed_odds` / `meta_dataset` / DB に対象週データがあること（`p0_ready` または `load_race_entries`）— **2026w22** 完走（2026-06-01）
- [x] **整合（R1 前・必須）**: §3.1.1.1 の **4 TOML** の `[period].test_end` を対象 `week-label` の **ISO 週末日**に延長し、4 ファイルが **同一日付**であること（`grep test_end`）。**`TEST_END` 環境変数だけでは不十分** — **2026-05-31**
- [x] **R1**: c02 / stepe `profitability_runner` — Run `20260601-184216` / `20260601-200850`
- [x] **R0**: `analysis:export-confirmed-odds-for-predictions --strict` で `full_confirmed_odds_p0a_<week>_test_end_*.csv` を更新
- [x] **R2**: `build_meta_dataset`（primary / shadow）
- [x] **R4**: `analysis:run-weekly-pipeline` を実行する
- [x] **判定**: `mvp_weekly/<week>.json` の `recommended_action` / `rollback_reason` を確認する — **shrink** / `rollback_roi_streak_warn`
- [x] **監査**: `race_decision.csv` と券種別 no-bet 理由の分布を確認する — **BET=47**・**NO_BET=1**
- [x] **事後**: Stage1/Meta 更新後: `analysis:audit-prediction-source-divergence` でリアルタイムとパイプライン CSV の乖離を記録する（`operations-guide.md` §5.0.0.2・§5.2.2）— `prediction_source_divergence_20260601_p0a_w22.json`

### P0-B 新週待機中トラック（先行着手）

全項目完了済み（相互参照維持・rollback 基準行・次週テンプレ更新・スナップショット手順・連系補助 CSV 検証）。P0-A は **2026w22〜w38** まで完走した。直近の証跡は [w38](../analysis/evidence/p0a_w38_prep_20260925.md) である。次週の P0-B.1 プレースホルダは **2026w39** とする。

**2026-06-01 完走（2026w22）**: [`scripts/ops/p0a_w21_full_chain.sh`](../../scripts/ops/p0a_w21_full_chain.sh)（`WEEK_LABEL=2026w22`・`TEST_END=2026-05-31`）。証跡 [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md)・[`results-history.md`](../history/results-history.md) §6.26。

**2026-06-08 完走（2026w23）**: [`scripts/ops/p0a_l1_w23_when_ready.sh`](../../scripts/ops/p0a_l1_w23_when_ready.sh)（L1 本番鎖）。証跡 [gate1 forward](../analysis/evidence/doctrine_integration_gate1_forward_20260608.md)・[`results-history.md`](../history/results-history.md) §6.43。

**2026-06-23 完走（2026w24）**: [`scripts/ops/p0a_w21_full_chain.sh`](../../scripts/ops/p0a_w21_full_chain.sh)（c02 全鎖 · `stop`）。証跡 [`p0a_w24_prep_20260623.md`](../analysis/evidence/p0a_w24_prep_20260623.md)・[`results-history.md`](../history/results-history.md) §6.46。

**2026-06-23 完走（2026w25）**: 同上（`--continue-on-primary-stop` · `stop`）。証跡 [`p0a_w25_prep_20260623.md`](../analysis/evidence/p0a_w25_prep_20260623.md)・[`results-history.md`](../history/results-history.md) §6.47。

**2026-07-09 完走（2026w26）**: [`scripts/ops/p0a_w21_full_chain.sh`](../../scripts/ops/p0a_w21_full_chain.sh)（c02 全鎖 · 手動再開含む · `stop`）。証跡 [`p0a_w26_prep_20260709.md`](../analysis/evidence/p0a_w26_prep_20260709.md)・[`results-history.md`](../history/results-history.md) §6.49。

#### P0-B.1 次週実行テンプレート（プレースホルダ）

現在のプレースホルダ週は **2026w39** である（週末データ待ち · 前週 **2026w38** の P0-A は **2026-09-25** 実施済み — 証跡: [`p0a_w38_prep_20260925.md`](../analysis/evidence/p0a_w38_prep_20260925.md) · [`results-history.md`](../history/results-history.md) §6.62）。

**プレースホルダ更新時**（次週へ進むたび）に **同時更新**すること: 下表 · P0-B.2 完了行（実施後）· `operations-guide.md` §3.1.1.3 の例 · 4 TOML の `[period].test_end`（Git コミット）。

| 項目                      | 値                                                                                                                                                                                           |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `week-label`              | `2026w39`                                                                                                                                                                                    |
| ISO 週                    | 2026-09-21 〜 **2026-09-27**（週末日 = `TEST_END`）                                                                                                                                          |
| primary `run-config-path` | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`                                                                                                                |
| shadow `run-config-path`  | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`                                                                                                     |
| 確定オッズ（現行正本）    | 全鎖完走後: `artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w39_test_end_20260927.csv`（`--strict`・`missing_keys=0`）。**R4 単体**では前週パスを `--confirmed-odds-source` に使わない |

**`[period].test_end` 延長対象（4 TOML・R1 前に同一日付）** — 詳細は [`operations-guide.md`](operations-guide.md) §3.1.1.1:

| #   | パス                                                                                                                    |
| --- | ----------------------------------------------------------------------------------------------------------------------- |
| 1   | `configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml` |
| 2   | `configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml`                                                   |
| 3   | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`                                           |
| 4   | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`                                |

**2026w39 向け `test_end`**: **`2026-09-27`**（週末データ到達後に 4 TOML を同一日付へ延長してから R1/R4 実行）。環境変数 `TEST_END` **だけ**では R1/R4 は旧端のまま動く — TOML 更新が必須（障害例: [`operations-guide.md`](operations-guide.md) §7.1）。

```bash
# 全鎖（推奨）— 4 TOML を test_end=2026-09-27 に延長したうえで実行（w39 週末到達後）
WEEK_LABEL=2026w39 TEST_END=2026-09-27 WEEK_PROBE_START=2026-09-21 WEEK_PROBE_END=2026-09-27 \
  bash scripts/ops/p0a_w21_full_chain.sh 2>&1 | tee logs/p0a_w39_$(date +%Y%m%d).log
```

```bash
# 週次パイプラインのみ（R1/R2/strict export 完了後・test_end 整合済み前提）
uv run task analysis:run-weekly-pipeline -- \
  --week-label "2026w39" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w39_test_end_20260927.csv" \
  --count-for-cg1

# 週次ヘルスチェック → スナップショット保存（待機中・異常週も JSON 残す）
uv run task analysis:check-weekly-operation-status -- \
  --week-label "2026w39" \
  --output-json "artifacts/monitoring/mvp_weekly/status_snapshots/$(date +%Y%m%d)_p0b_2026w39_check_weekly_operation_status.json" \
  --no-fail-on-check
```

- **補助スクリプト（データ到達後）**: [`scripts/ops/p0a_w21_full_chain.sh`](../../scripts/ops/p0a_w21_full_chain.sh)（**c02 別枠・全鎖** · `WEEK_LABEL` / `TEST_END` / プローブ日付で週を差し替え · **TOML 4 本の事前延長は手動**）· 層 A 週次: `bash scripts/run_doctrine_layer_a_weekly.sh 2026w39`
- **手順正本**: [`operations-guide.md`](operations-guide.md) §3.1.1（全鎖）· §3.2（R4 単体）· §7.1（`test_end` 不一致）

#### P0-B.2 rollback / 推奨アクション記録

**正本**: 週次 P0 の詳細は evidence `p0a_wNN_prep` · [`results-history.md`](../history/results-history.md) §6。**本表は直近 5 週の運用索引**（[`docs-sync.md`](docs-sync.md) §3）。

| week_label | action   | rollback_reason / 備考                    | §6 / evidence                                                                                                                                        |
| ---------- | -------- | ----------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026w21    | continue | rollback_status_ok                        | §6.21 · [`p0a_w21_prep_20260525.md`](../analysis/evidence/p0a_w21_prep_20260525.md)                                                                  |
| 2026w22    | shrink   | rollback_roi_streak_warn                  | §6.26 · [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md)                                                                  |
| 2026w23    | shrink   | rollback_roi_streak_warn（A1 後）         | **2026-06-08** · [gate1 forward](../analysis/evidence/doctrine_integration_gate1_forward_20260608.md) · A1 再計算                                    |
| 2026w24    | stop     | **no_bet_rate_stop_streak**（A1 後 · F3） | §6.46 · [`p0a_w24_prep_20260623.md`](../analysis/evidence/p0a_w24_prep_20260623.md) · [A1](../analysis/evidence/guardrail_week_local_a1_20260730.md) |
| 2026w25    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.47 · [`p0a_w25_prep_20260623.md`](../analysis/evidence/p0a_w25_prep_20260623.md)                                                                  |
| 2026w26    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.49 · [`p0a_w26_prep_20260709.md`](../analysis/evidence/p0a_w26_prep_20260709.md)                                                                  |
| 2026w27    | stop     | no_bet_rate_stop_streak（A1 後）          | [`p0a_w27_prep_20260717.md`](../analysis/evidence/p0a_w27_prep_20260717.md)                                                                          |
| 2026w28    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.51 · [`p0a_w28_prep_20260717.md`](../analysis/evidence/p0a_w28_prep_20260717.md)                                                                  |
| 2026w29    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.52 · [`p0a_w29_prep_20260729.md`](../analysis/evidence/p0a_w29_prep_20260729.md)                                                                  |
| 2026w30    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.53 · [`p0a_w30_prep_20260729.md`](../analysis/evidence/p0a_w30_prep_20260729.md)                                                                  |
| 2026w31    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.54 · [`p0a_w31_prep_20260807.md`](../analysis/evidence/p0a_w31_prep_20260807.md)                                                                  |
| 2026w32    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.55 · [`p0a_w32_prep_20260812.md`](../analysis/evidence/p0a_w32_prep_20260812.md)                                                                  |
| 2026w33    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.57 · [`p0a_w33_prep_20260819.md`](../analysis/evidence/p0a_w33_prep_20260819.md)                                                                  |
| 2026w34    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.58 · [`p0a_w34_prep_20260924.md`](../analysis/evidence/p0a_w34_prep_20260924.md)                                                                  |
| 2026w35    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.59 · [`p0a_w35_prep_20260924.md`](../analysis/evidence/p0a_w35_prep_20260924.md)                                                                  |
| 2026w36    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.60 · [`p0a_w36_prep_20260925.md`](../analysis/evidence/p0a_w36_prep_20260925.md)                                                                  |
| 2026w37    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.61 · [`p0a_w37_prep_20260925.md`](../analysis/evidence/p0a_w37_prep_20260925.md)                                                                  |
| 2026w38    | stop     | no_bet_rate_stop_streak（A1 後）          | §6.62 · [`p0a_w38_prep_20260925.md`](../analysis/evidence/p0a_w38_prep_20260925.md)                                                                  |

> **2026-07-30 A1**: `rollback_guardrail_streak` は計測汚染として解消。残 stop は見送り率（F3）。正本: [`guardrail_week_local_a1_20260730.md`](../analysis/evidence/guardrail_week_local_a1_20260730.md)。

**2026w17 以前**: [`results-history.md`](../history/results-history.md) §6.17 以降 · [`archived-logs.md`](../history/archived-logs.md) Part 1。

#### P0-B.3 任意項目の採用方針（合意済みデフォルト）

以下は **コード変更なし**の運用解釈として固定する。仕様を変える場合は本節と `operations-guide.md` §3.7.1 を同時更新すること。

1. **補正係数が NaN の週**（`roi_confirmed=0` 等）: **補正対象外**とみなす。前週係数の暗黙適用や 0 への丸めはしない。UI・集計では null/N/A 表示を前提とする。
2. **ゲート付き shadow**（`operations-guide.md` §3.6.3）: **設定変更直後・新週初回・インシデント調査時**に限り実施する。**平常監査は §3.6.2 の軽量バッチで足りる**とする（毎週の必須化はしない）。

### M6 フォロー（手続完了・運用チェックリストとの関係）

#### M6 手続・ゲート

- **P0-A の `[ ]`**: **新週データ到達後にのみ**実施するテンプレートである。未到達週にチェックを付けないのが正しい。手順正本は [`operations-guide.md`](operations-guide.md) §3.1.1
- **新週到達**: 2026w16〜w38 は P0-A 実施済み（`results-history` §6.17〜§6.21・§6.26・§6.43・§6.46〜§6.62）。次 placeholder は **2026w39**（P0-B.1）
- **T5-8**: ゲート記録手続と M3 位置づけを [`m6_followup_closure_20260410.md`](../analysis/evidence/m6_followup_closure_20260410.md) §1 に固定済み
- **T3-5**: [`docs-sync.md`](docs-sync.md) §2（券種・指標・停止条件変更時の spec 横断）。P4-3 トラックの「未完了タスク」ではない
- **週次アンサンブル比率セレクタ**: P4-1 ではスコープ外。再開時の索引は同証跡 §2

#### P4-4 関連

- **単列 TOML**: `profitability_runner` **11 本完走**（[`p44_sc_ablation_profitability_full_run_20260410.md`](../analysis/evidence/p44_sc_ablation_profitability_full_run_20260410.md)）。実走後は `artifacts/models` が最終ランで上書きされる点に注意
- **段階 2（組み合わせ 3 本）**: 実走・数値集約は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)。本番 Stage1 比較は同証跡 §4
- **c02 追加探索（2026-04-19）**: (A) `sc_equipment_change` 落とし、(B) `include_prev_k_pilot = true` いずれも現行 c02 より劣化。**c02 列構成は当面維持**。証跡: [`feature_exploration_c02_20260419.md`](../analysis/evidence/feature_exploration_c02_20260419.md)
- **c02 採用（§3.4）**: 進行記録 [`p44_c02_adoption_section34_20260411.md`](../analysis/evidence/p44_c02_adoption_section34_20260411.md)。本番主レーンメタ（E）は c02 メタ CSV。`build_meta_dataset` の `--config` は c02 `high_n_cell` TOML。Stage1 ゲート再現 TOML 正本は `configs/backtest/p44_stage2_high_n_cell/*_ev030_slip003.toml`。感度 TOML は `p44_stage2_ev_threshold_low_extend/`・`p44_stage2_min_odds_sensitivity/`・`p44_stage2_slippage_extend/`・`p44_stage2_gate_explore/` を参照

#### 3 脚・アンサンブル研究

- **3 脚（LGBM+XGB+Cat）**: Stage A/B 完走（2026-04-16〜17）。脚数切り分け実験で **logloss は脚数によらず不変**（0.2055〜0.2057）。**棚上げ**。再開条件: 新特徴・新モデル追加時（[`ensemble_leg_isolation_plan_20260419.md`](../analysis/evidence/ensemble_leg_isolation_plan_20260419.md) §9–§10）
- **P5-1（異種モデルアンサンブル）**: GBDT 族の多様性不足を踏まえ、異なる帰納バイアスのモデルで OOF スタッキングを研究。PyTorch 導入済み。正本: `future-work-track.md` §8・**§8.5**。**完了**: b3 正本再実行・`ensemble_diverse_meta_c` 感度・Phase B **単系脚 b3→b2→b1** 実走と集計（[`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md) §5・2026-04-21）、[`future-work-track.md` §8.6](../spec/future-work-track.md)。**次（詳細計画）**: [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md) — **主軸は特徴・本番近似メタ（ワークストリーム A）**、P5-1 は仮説付き限定実験・任意 **b4**（事前ゲートあり）。**ワークストリーム B1（D2 の Ridge / ET 単脚切除）**: **2026-04-21 実走完了**（[`p51_b1_d2_leg_removal_ablation_20260421.md`](../analysis/evidence/p51_b1_d2_leg_removal_ablation_20260421.md) §6–§7）。**B2（D2 の meta_c 0.5/0.1）**: 同日実走完了（[`p51_b2_d2_meta_c_sensitivity_20260421.md`](../analysis/evidence/p51_b2_d2_meta_c_sensitivity_20260421.md)）。**B3（D2 の ridge_c 0.5/2.0）**: 同日実走完了（[`p51_b3_d2_ridge_c_sensitivity_20260421.md`](../analysis/evidence/p51_b3_d2_ridge_c_sensitivity_20260421.md)）。**b4 全科**（[`diverse_b4_ridge_et_mlp_all_phase_b.toml`](../../configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml)）: 事前ゲート・起動記録 [`p51_b4_run_gate_and_launch_20260421.md`](../analysis/evidence/p51_b4_run_gate_and_launch_20260421.md)（2026-04-21 `profitability_runner` 起動・**長時間**・完了後に同証跡 §5 へ `run_dir` 等を追記）。Phase A 対照は [`p51_sequential_d2_c02_and_config_20260419.md`](../analysis/evidence/p51_sequential_d2_c02_and_config_20260419.md)。**T6-10 ペア脚（LGBM + 単一異種）**: 計画 [`p51_pairwise_leg_screening_plan_20260422.md`](../analysis/evidence/p51_pairwise_leg_screening_plan_20260422.md)。**2026-04-23** — TOML 3 本・優先度順 1〜3（ridge / extra_trees / mlp）実走・順 4〜6 打ち切り: [`p51_t6_10_pair_leg_screening_runs_20260423.md`](../analysis/evidence/p51_t6_10_pair_leg_screening_runs_20260423.md)

---

## Doctrine Integration 週次キュー（W1–W4）

**正本**: [`docs/history/plans/doctrine-integration/doctrine-integration-plan.md`](../history/plans/doctrine-integration/doctrine-integration-plan.md) §7.2、[`doctrine-integration-runbook.md`](../history/plans/doctrine-integration/doctrine-integration-runbook.md)、[`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md)

**起算**: W1 = **2026-06-01**（月）。Gate 1 合議 = **W4（2026-06-22 週）**。

### 毎週の推奨実行順（層 A）

1. **本番週次** — `configs/portfolio/budget_profile_5000_180000.toml`（`staking_mode=fractional_kelly`・`kelly_fraction=0.125`）
2. **Shadow Kelly** — `budget_profile_5000_180000_shadow_kelly_full.toml` + `--variant-label shadow_kelly_full`
3. **P1 差分 JSON** — `scripts/run_shadow_kelly.sh` または `compare_shadow_kelly_week.py`
4. **auto-halt / P13** — `YYYYwWW_auto_halt_precheck.json`（`monitoring_only: true`）と週次 JSON 内 `doctrine_alignment`。**運用正本は `operation_recommendation`**
5. **zone_share**（W1–W2）— `uv run task analysis:summarize-doctrine-zone-share`（観測専用）

**禁止**: 層 B replay で本番 `progress.json` を上書きしない（runbook §0.8.2）。

### W1–W4 タスク分解

| 週     | 日付目安                   | Phase / ゲート                | 必須作業                                          | 完了条件                          | 消化                                                                                 |
| ------ | -------------------------- | ----------------------------- | ------------------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------ |
| **W1** | 2026-06-01〜 (**2026w23**) | P1 Shadow 開始 / P7 / P2 観測 | prod + shadow 週次・P13 初回・zone_share 出力     | Shadow ROI が prod ±5% 内（記録） | ✅ **2026-06-08**                                                                    |
| **W2** | 2026-06-08〜 (**2026w24**) | P4 Baseline 確認              | 週次継続・P4 forward は **α=0.0 記録のみ**        | Optuna Baseline ±2% 内（層 B 済） | ✅ **2026-06-23** 層 A 完走                                                          |
| **W3** | 2026-06-15〜 (**2026w25**) | P1 半移行準備                 | Shadow 4 週集計・⅛ Kelly 合議                     | 採用ゲート 4 週 PASS 判定         | ✅ **2026-06-23** 層 A 完走（P1 shadow ❌）                                          |
| **W4** | 2026-06-22〜 (**2026w26**) | **Gate 1 再招集** / P13       | prod 採用ゲート 2 週 PASS 後 · doctrine_alignment | Gate 1 checklist §3.1 PASS        | ✅ **2026-07-09** 層 A 完走 · 採用ゲート **未達**（stop 週）· Session B **延期継続** |

### 層 B follow-up キュー消化（2026-05-28 更新）

DB 待ち以外で着手可能だった follow-up を消化した。

| タスク                                    | 状態 | 証跡                                                                                                                                                                                                                                                                              |
| ----------------------------------------- | ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P4 Hard Optuna 50t + 層 B replay + gate10 | ✅   | [hard bounded](../analysis/evidence/doctrine_integration_P4_hard_bounded_20260528.md)（gate10 **未達**・Firm 維持） / [methodology](../analysis/evidence/doctrine_integration_P4_portfolio_opt_methodology_20260528.md)                                                           |
| P10 §5.10.4 DECISION READ 01-04           | ✅   | [decision read](../analysis/evidence/doctrine_integration_P10_decision_read_20260527.md)                                                                                                                                                                                          |
| P13 思想整合 UI（ダッシュボード統合）     | ✅   | `/#doctrine-alignment` · Dev `/dev` 週次タブ · `V2DoctrineAlignmentPanel` — [evidence](../analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md) · [webui-guide §9.12.7](../spec/webui-guide.md#9127-p13-思想整合doctrine_alignmentの載せ方)（2026-05-28） |
| 正本同期 `system-design.md` §5.1 器分離   | ✅   | [§5.1](../spec/system-design.md#51-成果物契約)                                                                                                                                                                                                                                    |
| Storybook 導入 + 3 コンポーネント stories | ✅   | [storybook](../analysis/evidence/doctrine_integration_P17_storybook_20260527.md)                                                                                                                                                                                                  |
| P3 Prod GO（kl_filter 本番 ON）           | ✅   | [prod go](../analysis/evidence/doctrine_integration_P3_prod_go_20260527.md) / [minutes](../analysis/evidence/doctrine_integration_gate2_p3_council_minutes_20260527.md)                                                                                                           |

### C#25 BetTypeSpec — 実装キュー（2026-06-01 · spec 完了）

**正本**: Plan §5.1.6 · [`optimization-design.md`](../spec/optimization-design.md) §10.8.2–§10.8.3 · checklist §4.29 · [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)

| 段階      | 内容                                                              | 状態 | 完了条件                                                                                                                                                                                                                                                  |
| --------- | ----------------------------------------------------------------- | ---- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 合議      | C#25 案 A 可決                                                    | ✅   | [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)                                                                                                                                                     |
| spec      | optimization / webui / glossary / system-design / operations 転記 | ✅   | 本節 + checklist §4.29                                                                                                                                                                                                                                    |
| 実装      | `bet_type_spec.py` + `_compute_bet_amount(bet_type=...)`          | ✅   | `tests/unit/analysis/test_bet_type_spec.py` · `tests/unit/services/test_prediction_service_bet_type_spec.py`                                                                                                                                              |
| 層 B      | replay v1 / v1.1 再 replay                                        | ✅   | [v1 FAIL](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_20260602.md) · [v1.1 FAIL](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md) · **OFF 維持**                                                     |
| 改定合議  | v1 FAIL 後 **案 B 可決**（v1.1）                                  | ✅   | [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_v1_1_council_minutes_20260602.md)                                                                                                                                                |
| 案 C 合議 | **採用可決**（投入経路）                                          | ✅   | [minutes](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) · v1.1 のみ ON は **否決**                                                                                                                 |
| 案 C      | 予算中立化 + 層 B replay                                          | ✅   | [design](../analysis/evidence/doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md) · [layer B PASS](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)                                              |
| staging   | env 反映 + PAT 観察                                               | ✅   | [staging](../analysis/evidence/doctrine_integration_bet_type_spec_staging_20260602.md) env **完了** · C25-GO-2 forward **2026-06-08 完走**                                                                                                                |
| prod GO   | 三者合議 + NAS 反映                                               | ✅   | [evidence](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) **C25-GO-1 完了**（2026-06-02）· C25-GO-2 **完走**（2026-06-08 · [forward](../analysis/evidence/doctrine_integration_bet_type_spec_c25_go2_forward_20260608.md)） |

**Gate 1（層 A）不要**。R#21 完全整合は **実装 + 層 B PASS** 後。

起動: `uv run task web:storybook`（port 6006）。ビルド: `uv run task web:storybook:build`。

### P4 ポートフォリオ最適化 — 改善バックログ（2026-05-28 · OPT-1〜4 完了 · 2026-06-02 監査再実行）

層 B gate10 未達の根因整理: [methodology](../analysis/evidence/doctrine_integration_P4_portfolio_opt_methodology_20260528.md)。**本番 TOML 置換の前提にはしない**。

| ID       | 内容                                          | 状態 |
| -------- | --------------------------------------------- | ---- |
| P4-OPT-1 | `mvp_weekly` holdout 窓を objective に追加    | ✅   |
| P4-OPT-2 | OOF top-K → replay で gate10 連動 best 選定   | ✅   |
| P4-OPT-3 | Hard 段階の bounds 内 doctrine 常時ペナルティ | ✅   |
| P4-OPT-4 | trial 1 / 36 / Firm の横並び replay 監査      | ✅   |

### Dev UI follow-up キュー（2026-05-28 完了）

正本: [`webui-guide.md` §9.11](../spec/webui-guide.md#911-dev-ui--閲覧専用デバッグ-ui) · 性能ダッシュボードは [`§9.12`](../spec/webui-guide.md#912-性能ダッシュボードperformance-dashboard) / [`performance-dashboard-design.md`](../spec/performance-dashboard-design.md)。**vessel ではない** PRO 閲覧専用 UI。ライト本文 + 黒ヘッダー/フッター。`VANGUARD_DEV_UI_ENABLED=1` 時のみ `/dev/*` 到達可。モバイル不可。`/` から導線なし。

| 段階   | 内容                                                                         | 状態 |
| ------ | ---------------------------------------------------------------------------- | ---- |
| Dev-0  | env + middleware + `DevLayoutShell`                                          | ✅   |
| Dev-1  | `/dev/race/[id]` + 内部数値パネル + readOnly                                 | ✅   |
| Dev-2  | `/dev` + `/dev/races` + `/dev/performance`                                   | ✅   |
| Dev-3  | settings preview / predictions / doctrine                                    | ✅   |
| Dev-4  | API debug フィールド（任意・サーバー側ゲート）                               | ✅   |
| Perf-0 | 性能ダッシュボード設計正本（`performance-dashboard-design.md` + §9.12）      | ✅   |
| Perf-1 | Dev `/dev/performance` — 券種別・ローリング・traceability（既存 weekly API） | ✅   |
| Perf-2 | `performance_dashboard.json` + Dev タブ UI（MVP）                            | ✅   |
| Perf-3 | Pro ホーム要約カード（verdict のみ）                                         | ✅   |

正本: [`performance-dashboard-design.md`](../spec/performance-dashboard-design.md) · [`webui-guide.md` §9.12](../spec/webui-guide.md#912-性能ダッシュボードperformance-dashboard) · 実装証跡 [`doctrine_integration_P17_performance_dashboard_impl_20260528.md`](../analysis/evidence/doctrine_integration_P17_performance_dashboard_impl_20260528.md)

Perf-4 完了（2026-05-28）— [impl](../analysis/evidence/doctrine_integration_Perf4_impl_20260528.md)。**Perf-5 完了**（2026-06-20）— [closure](../analysis/evidence/doctrine_integration_perf5_closure_20260620.md)（競馬場×距離 · 4 プリセット MILP · Recharts）。**再生成**: `uv run task analysis:build-performance-dashboard`（週次パイプライン完了時も自動実行）。

### 週次コマンド（プレースホルダ `YYYYwWW`）

```bash
# 1. 本番
uv run task analysis:run-weekly-pipeline -- \
  --week-label YYYYwWW \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000.toml

# 2. Shadow Kelly
uv run task analysis:rerun-portfolio-audit-week -- \
  --week-label YYYYwWW \
  --run-meta-path <primary 週次 JSON の run_meta_path> \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml \
  --variant-label shadow_kelly_full \
  --no-sync-run-meta

# 3. 一括（preflight + prod + shadow + 差分 + Gate1 進捗）
bash scripts/run_doctrine_layer_a_weekly.sh YYYYwWW
```

詳細: [doctrine_integration_W1_ops_readiness_20260525.md](../analysis/evidence/doctrine_integration_W1_ops_readiness_20260525.md)

### PR / ブランチ

| 項目           | 状態                                                                                                                                                                                                     |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| マージ済 PR    | `#1` P1 ⅛ Kelly（2026-05-25）/ `#2` W0 follow-up（2026-05-26）/ `#3` P17 Stage 1 API（2026-05-26）/ `#4` P17 Stage 2 frontend（2026-05-26 `@26ec025`）→ `main`                                           |
| 次 PR 候補     | P0 w24・Doctrine W2 週次（DB 到達後）/ Gate 1 セッション B（w23–w24 連続 2 週 PASS 後）                                                                                                                  |
| チェックリスト | [doctrine-integration-checklist.md](../history/plans/doctrine-integration/doctrine-integration-checklist.md) — **P4 Hard 層 B 2026-05-28**（gate10 未達・Firm 維持）/ P10 READ / P13 UI / **P3 Prod GO** |

### P17 Stage 3 試用 kickoff（DB 不要）

**PR #4 マージ済**（2026-05-26 `@26ec025`）。正本: runbook §17 Stage 3 / [kickoff evidence](../analysis/evidence/doctrine_integration_P17_stage3_trial_kickoff_20260526.md)。

| 区分     | 確認内容                                                                                                                      |
| -------- | ----------------------------------------------------------------------------------------------------------------------------- |
| 起動     | `docker compose up` → legacy ヘッダー「v2 UI（試用）」または `/v2` 直アクセス                                                 |
| PRO      | ダッシュボード（shrink / auto-halt）→ レース詳細（理由ラベル）→ 設定（mutation preview 2 段階ガード）                         |
| ~~PLAY~~ | **廃止（2026-06-04）** — 本番 `/` のみ。[`play_mode_removal_20260604.md`](../analysis/evidence/play_mode_removal_20260604.md) |
| 分離     | `uv run pytest tests/unit/test_weekly_scripts.py -k play_mode -v` を PASS（歴史 PLAY 行除外）                                 |
| 完了     | 1 週試用後 `P17_ux_review_<yyyymmdd>.md` を起票（運用責任者 1 名以上）                                                        |

### データ到達待ち（2026-06-01 プローブ・正本 JSON 更新済）

**機械可読正本**: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（`generated_at` 反映のためリポジトリにコミットすること）。

| キュー      | 週      | DB 出走行                                             | 次アクション                                                                                                                                                                                                                                                                                                                        |
| ----------- | ------- | ----------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P0-B.1      | 2026w22 | **705 行**（2026-05-25〜05-31） — **2026-06-01 完走** | [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md) · `mvp_weekly/2026w22.json`                                                                                                                                                                                                                             |
| Doctrine W1 | 2026w23 | **687 行** · **W1 層 A 本実行完走**（2026-06-08）     | [gate1 forward](../analysis/evidence/doctrine_integration_gate1_forward_20260608.md) · [c25 go2](../analysis/evidence/doctrine_integration_bet_type_spec_c25_go2_forward_20260608.md) · [stepe meta](../analysis/evidence/stepe_meta_w23_update_20260608.md) · [410 closure](../analysis/evidence/p17_prod_410_closure_20260608.md) |
| P0-B.1      | 2026w24 | **975 行** — **2026-06-23 完走**（c02 · `stop`）      | [`p0a_w24_prep_20260623.md`](../analysis/evidence/p0a_w24_prep_20260623.md) · `mvp_weekly/2026w24.json` · 層 A ✅ · [stepe refresh](../analysis/evidence/stepe_meta_w24_r1_refresh_20260623.md)                                                                                                                                     |
| P0-B.1      | 2026w25 | **1004 行** — **2026-06-23 完走**（c02 · `stop`）     | [`p0a_w25_prep_20260623.md`](../analysis/evidence/p0a_w25_prep_20260623.md) · `mvp_weekly/2026w25.json` · 層 A ✅ · [stepe](../analysis/evidence/stepe_meta_w25_20260623.md)                                                                                                                                                        |
| P0-B.1      | 2026w26 | **906 行** — **2026-07-09 完走**（c02 · `stop`）      | [`p0a_w26_prep_20260709.md`](../analysis/evidence/p0a_w26_prep_20260709.md) · `mvp_weekly/2026w26.json` · 層 A W4 ✅                                                                                                                                                                                                                |

### 関連 evidence（W0 完了分）

- Gate 1 リハーサル: [doctrine_integration_gate1_rehearsal_20260525.md](../analysis/evidence/doctrine_integration_gate1_rehearsal_20260525.md)
- P4 方針（Baseline 固定）: [doctrine_integration_P4_policy_council_20260525.md](../analysis/evidence/doctrine_integration_P4_policy_council_20260525.md)
- §10 延期日程: [doctrine_integration_s10_deferred_council_schedule_20260525.md](../analysis/evidence/doctrine_integration_s10_deferred_council_schedule_20260525.md)
- P16 Stage 0 ラベル: [doctrine_integration_P16_stage0_labels_20260525.md](../analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md)
- Gate 1 セッション A: [doctrine_integration_gate1_council_minutes_20260525.md](../analysis/evidence/doctrine_integration_gate1_council_minutes_20260525.md)
- 層 A forward 進捗: [doctrine_integration_gate1_forward_20260525.md](../analysis/evidence/doctrine_integration_gate1_forward_20260525.md)
- forward 週マップ復帰: [doctrine_integration_forward_week_revert_20260525.md](../analysis/evidence/doctrine_integration_forward_week_revert_20260525.md)
- P17 着手: [doctrine_integration_P17_kickoff_minutes_20260525.md](../analysis/evidence/doctrine_integration_P17_kickoff_minutes_20260525.md)
- P17 Stage 0a: [doctrine_integration_P17_stage0a_inventory_20260526.md](../analysis/evidence/doctrine_integration_P17_stage0a_inventory_20260526.md)
- P17 Stage 0b 可決: [doctrine_integration_P17_stage0b_council_minutes_20260526.md](../analysis/evidence/doctrine_integration_P17_stage0b_council_minutes_20260526.md)
- P17 Stage 1 API: [doctrine_integration_P17_stage1_api_20260526.md](../analysis/evidence/doctrine_integration_P17_stage1_api_20260526.md)
- P17 Stage 2 frontend: [doctrine_integration_P17_stage2_frontend_20260526.md](../analysis/evidence/doctrine_integration_P17_stage2_frontend_20260526.md)
- P17 Stage 3 kickoff: [doctrine_integration_P17_stage3_trial_kickoff_20260526.md](../analysis/evidence/doctrine_integration_P17_stage3_trial_kickoff_20260526.md)
- P17 v3.0 ビジュアル方針: [doctrine_integration_P17_visual_design_policy_20260526.md](../analysis/evidence/doctrine_integration_P17_visual_design_policy_20260526.md)
- P0/w23 データ待ち: [doctrine_integration_p0_w22_data_wait_20260526.md](../analysis/evidence/doctrine_integration_p0_w22_data_wait_20260526.md)
- OTP 運用締め（2026-06-01）: [otp_ops_recommended_sequence_20260601.md](../analysis/evidence/otp_ops_recommended_sequence_20260601.md) · OTP-D3: [otp_d3_tau_phase_d_20260601.md](../analysis/evidence/otp_d3_tau_phase_d_20260601.md)
- OTP-E Sprint 1–3（2026-06-01）: [sprint1](../analysis/evidence/otp_e_trajectory_sprint1_20260601.md) · [sprint2 IC](../analysis/evidence/otp_e_trajectory_sprint2_ic_w19_w21_20260601.md) · [sprint3](../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md) · 設計 §7.2 [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md)
- P8 Phase 8.A–B: [distance_change_signed](../analysis/evidence/doctrine_integration_P8_distance_change_signed_20260527.md) / [kickoff prep](../analysis/evidence/doctrine_integration_P8_kickoff_prep_20260527.md)
- P9 Phase 1 本学習: [phase1](../analysis/evidence/doctrine_integration_P9_phase1_20260527.md)
- P14 PL ベンチ: [benchmark](../analysis/evidence/doctrine_integration_P14_pl_shadow_benchmark_20260527.md)
- P5 Stage 2: [stage2 sweep](../analysis/evidence/doctrine_integration_P5_stage2_shadow_sweep_20260527.md) / [FNR layer B](../analysis/evidence/doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)
- P10 DECISION READ: [decision read](../analysis/evidence/doctrine_integration_P10_decision_read_20260527.md)
- P13 UI: `/#doctrine-alignment` + Dev `/dev` 週次タブ — [dashboard integration](../analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md)（専用ルート廃止 2026-05-28）
- Storybook: [storybook](../analysis/evidence/doctrine_integration_P17_storybook_20260527.md)

---

## 実行コマンド

| 用途                           | コマンド                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 品質一括                       | `uv run task quality`                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 型チェック                     | `uv run task typecheck`                                                                                                                                                                                                                                                                                                                                                                                                                    |
| テスト                         | `uv run task test`                                                                                                                                                                                                                                                                                                                                                                                                                         |
| 週次実行（primary + shadow）   | `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --count-for-cg1`                                                                                                                                       |
| 週次判定確認                   | `uv run task analysis:check-weekly-operation-status -- --week-label "<YYYYwWW>"`（スナップショットのみ: `--output-json <path> --no-fail-on-check`）                                                                                                                                                                                                                                                                                        |
| 予測ソース乖離監査             | `uv run task analysis:audit-prediction-source-divergence -- --predictions-meta-path "<predictions_meta.csv>" [--max-races 100] --output-path "artifacts/monitoring/prediction_source_divergence_<YYYYMMDD>.json"`（手順・閾値: `operations-guide.md` §5.2.2。Stage1/Meta 更新後・新週 P0 完了後）                                                                                                                                          |
| 帯別スリッページ再キャリブ     | `uv run task analysis:calibrate-band-slippage -- --audit-path "<slippage_band_audit.csv>" [--run-name-regex "<re>"] [--min-bets-per-band 30] --output-path "<json>"`（手順・正本 CSV 例: [`slippage-30plus-recalibration-20260330.md`](../analysis/evidence/phase45/slippage-30plus-recalibration-20260330.md) §6）                                                                                                                        |
| 多週 shadow 監査               | `operations-guide.md` §3.6（`--comparison-output-dir`、長期 `WEEKS`、運用ゲート付き例）。`uv run task analysis:run-weekly-shadow-batch -- ...`                                                                                                                                                                                                                                                                                             |
| メタ再学習                     | `uv run task analysis:meta-model-run -- --config <TOML>`                                                                                                                                                                                                                                                                                                                                                                                   |
| P4-4 メタ鎖（本番近似）        | `uv run task analysis:p44-ablation-meta-chain -- [--dry-run] [--fair-compare] [--include-baseline]`（`methodology-and-metrics.md` §5.3.2 段階 1b・[`p44_sc_ablation_meta_proximate_20260411.md`](../analysis/evidence/p44_sc_ablation_meta_proximate_20260411.md)・段階 2 横断は [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)）                                           |
| P4-4 段階 2 TOML 生成          | `uv run task analysis:generate-p44-stage2-combination-configs`（`configs/backtest/generated_p44_sc_ablation_stage2/manifest.csv`）                                                                                                                                                                                                                                                                                                         |
| P4-4 ポートフォリオ プロキシ   | `uv run task analysis:p44-portfolio-from-predictions -- --predictions <predictions.csv> --output-dir <dir> [--split-date <YYYY-MM-DD>]`（8 券種・[`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md) §3・§3.2）                                                                                                                                                                  |
| 単レース決済・連系補助         | `uv run task analysis:export-settlement-payouts-supplement -- --predictions-path <predictions.csv> --output-path <combo.csv>` → `analysis:single-race-opt-experiments` に `--with-settlement --settlement-payouts-csv <combo.csv>`（詳細は `optimization-design.md` §6.3）                                                                                                                                                                 |
| MVP 週次サマリ再生成           | `uv run python scripts/mvp_weekly_summary.py --week-label "<YYYYwWW>" --run-meta-path <run_meta.json> --correction-summary-path <summary.json> [--count-for-cg1] [--metrics-by-bet-type-path <json>] [--progress-path ...]`。**直前週の** `mvp_weekly/<week>.json` の `run_meta_path` / `correction_summary_path` を流用するとよい（[`local_ops_closure_batch_20260411.md`](../analysis/evidence/local_ops_closure_batch_20260411.md) §2） |
| progress 週範囲スライス        | `uv run task analysis:extract-progress-entries-by-week -- --input-path <progress.json> --output-path <out.json> [--week-from <YYYYwWW>] [--week-to <YYYYwWW>]`（guardrail 比較週の揃え・[`local_ops_closure_batch_20260411.md`](../analysis/evidence/local_ops_closure_batch_20260411.md) §4）                                                                                                                                             |
| shadow 週次比較レポート再集計  | `uv run task analysis:build-shadow-weekly-comparison-report`（`*_shadow_comparison.csv` から `summary.md` / `summary.csv` を再生成）                                                                                                                                                                                                                                                                                                       |
| OTP τ replay（Post-D3）        | `uv run task analysis:runtime-profile-replay`（成果物例: `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_w19_w21_post_d3_20260601.json`）                                                                                                                                                                                                                                                                                      |
| OTP-E 軌道プローブ（単レース） | `uv run task analysis:otp-e-trajectory-probe -- <race_id> [--tau-minutes 29]`                                                                                                                                                                                                                                                                                                                                                              |
| OTP-E IC バッチ（w19–21）      | `uv run task analysis:otp-e-trajectory-ic-w19-w21`                                                                                                                                                                                                                                                                                                                                                                                         |
| OTP-E Sprint 3 一括            | `uv run task analysis:otp-e-trajectory-sprint3`（holdout 無し: `--regenerate-join`）                                                                                                                                                                                                                                                                                                                                                       |
| P4-OPT 統合（2>4>1>3）         | `uv run task analysis:p4-opt-pipeline`（最適化付き: `--run-optimization --optimization-trials <N>`）                                                                                                                                                                                                                                                                                                                                       |
| 裁量予算 ledger（開発 vessel） | `var/discretionary_budget/<week>/`（`VANGUARD_DISCRETIONARY_BUDGET_DIR` · [`dev_lane_impl_batch_20260609.md`](../analysis/evidence/dev_lane_impl_batch_20260609.md)）                                                                                                                                                                                                                                                                      |

### 詳細実験コマンド索引（archive 完全転記）

運用正本の可読性を保ちながら、archive 由来の再現コマンド識別子を欠落なく保持するための索引である。

```bash
# 週次・監査
uv run task analysis:calibrate-band-slippage -- --audit-path <slippage_band_audit.csv> --run-name-regex "<re>" --min-bets-per-band 30 --output-path <json>
uv run task analysis:audit-prediction-source-divergence -- --predictions-meta-path <predictions_meta.csv> --max-races 100 --output-path artifacts/monitoring/prediction_source_divergence_<YYYYMMDD>.json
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

**全 5 項目完了済み（2026-04-16）**。milp 試行 → greedy 復元 → 再整合を実施。証跡: [`step5_shadow_milp_audit_20260416.md`](../analysis/evidence/step5_shadow_milp_audit_20260416.md)、[`p27_item3_single_race_service_readiness_20260416.md`](../analysis/evidence/p27_item3_single_race_service_readiness_20260416.md)。guardrails `overall_ok=true`。

**採用ライン（合議推奨・2026-04-11）**

- **ゲートに使う progress**: 同一 `week-label` の **`run-weekly-pipeline` で生成した primary / shadow** の `progress`（累積 JSON の任意突合はオフライン記録用に限定）。
- **数値**: `validate_single_race_shadow_guardrails.py` の **`--min-n-bets-ratio` 既定は `0.5`**（P3-6・Step5-4 と整合）。より厳しい実験線は `--min-n-bets-ratio 0.8` を明示する。
- **週次の過小化**: 複数週では Step5-4 どおり `--min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2` を付与する。
- **導入週**: `milp` 検証時は `--require-dynamic-blend-monitoring`・`--dynamic-monitoring-from-week`・`--expected-selector-mode milp` をテンプレに従い付与する（`next-actions.md` §P3-5 Step5-4）。
- **厳格ゲート**: `overall_ok=false` でブロックする運用では **`--no-fail-on-check` を付けない**。オフライン・履歴 JSON だけの突合は `--no-fail-on-check` で JSON を残す。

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

#### P3 任意検証: 開催日カード前半 vs 後半の的中・回収

- **仮説**: 同一開催日で **1〜6R 付近**が **7R 以降**より的中率・回収率が高い、という体感の有無を **オフライン**で切り分ける（市場ベースライン / モデル校正 / 運用ポリシー別）。
- **計画正本**: [`race_number_intraday_performance_verification_plan_20260422.md`](../analysis/evidence/race_number_intraday_performance_verification_plan_20260422.md)（`race_number` 定義、交絡、M0〜M2、統計、既存 [`scripts/niche_market_analysis.py`](../../scripts/niche_market_analysis.py) との関係）。
- **初回集計（2026-04-22）**: [`scripts/analyze_intraday_race_card_performance.py`](../../scripts/analyze_intraday_race_card_performance.py) を c02 主軸近似・D2 異種の `predictions.csv` に適用。要約: [`race_number_intraday_verification_results_20260422.md`](../analysis/evidence/race_number_intraday_verification_results_20260422.md)（`artifacts/analysis/race_card_intraday/`）。**C1/C2（DB `grade_cd` のみ）**は `--with-grade-from-db`・成果物 `.../20260421-102151_grade/`（同結果 MD §4）。**C1 再検証（netkeiba 補完 grade）**は `--fill-grade-from-netkeiba-name`・`.../*_nk_grade_fill/`（同 MD §5）。**フェーズ S**は DB 結合時に **`s1_favorite_chi2_stratified.csv`**（同 MD §5.5）。**M2**は **`--include-m2-from-run-dir`** または **`--m2-bets-detail`**（`bets_detail` / `portfolio_bets`、**`--m2-bet-type-filter`** 任意、同 MD §5.6–§5.7）。**計画 §7 クロージャ**は同 MD **§8**（級の事前対比は **`grade_primary_contrasts.json`**・§8.3）。

### P4（中長期・設計拡張）

**詳細タスクの正本は `docs/spec/future-work-track.md`** とする。P0〜P3 が安定運用を阻害しないタイミングで切り出す。

| ID     | 概要                                                                                                                                                                                                                                                                             |
| ------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `P4-1` | LightGBM 主軸の **XGBoost・CatBoost アンサンブル**と **オフライン合成比率探索**（**2026-04-11 トラック完了**・`future-work-track.md` §3.3。週次自動セレクタはスコープ外。**旧 P2-4 を包含**）                                                                                    |
| `P4-2` | **JRA 8 券種**を設計中心に据えた推奨・ポートフォリオ・API 契約（**2026-04-11 トラック完了**・`future-work-track.md` §4.3。ゲート数値は [`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md)）（§4） |
| `P4-3` | **再学習プロトコル**の明確化・チェックリスト正本化・バッチ実行の容易化（**2026-04-11 トラック完了**・`future-work-track.md` §5.4。**T3-5** は M6 横断の継続義務）（§5）                                                                                                          |
| `P4-4` | テキスト関連特徴を **グループ一括ではなく列単位**で採否（**2026-04-11 トラック完了**・`future-work-track.md` §6.3・[`p44_p45_p4_track_closure_20260411.md`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md)）（§6）                                                   |
| `P4-5` | Stage1 + メタの **特徴量選択全面見直し**（**2026-04-11 トラック完了**・`future-work-track.md` §7.3。**T5-8** は任意・M3。正本: `feature-selection-protocol.md`）（§7）                                                                                                           |

#### P4-2 運用拡張: 主力券種選定（T2-8）

正本は `future-work-track.md` **§4.4** とし、本節は実行順チェックリストを持つ。

- [x] **T2-8a データ固定**: `p44_proxy_split20250401`（baseline / drop / c01 / c02 / c03）を固定（証跡: `p42_t2_8_primary_bet_type_selection_20260426.md`）
- [x] **T2-8b 券種別 KPI 集計**: 初回として観測券種（win / quinella / exacta）の `roi_on_stake`・`n_bets`・`hit_rate`・`profit` を算出（同証跡 §4）
- [x] **T2-8c 期間分割再現性**: `early/late` 集計を実施し、初回判定を作成（同証跡 §4.2, §5）
- [x] **T2-8d 判定表作成**: 採用/保留/除外を 8 券種で固定（初版。未観測 5 券種は母数不足保留）（同証跡 §5, §6）
- [x] **T2-8e 二層ウェイト案**: 暫定案（主力 `exacta` 0.82、探索層合計 0.18）を作成（同証跡 §6）
- [x] **T2-8f 昇降格ルール**: 4 週再評価・連続 2 回条件を文書化（同証跡 §8）
- [x] **T2-8g 同期更新**: `strategy-and-roadmap.md` 同期済み、`api-and-data-contract.md` / `optimization-design.md` は契約変更なしで追記不要と判定（同証跡 §9）

追記（2026-04-26）:

- 暫定ウェイト比較 run を 1 本追加し、`p44_proxy_split20250401_weightpilot/stage2_c02` を作成した（同証跡 §11）。
- 結果は `exacta` 単一集中となり、探索層の約定維持が次課題である（`allocation_zero` の因果分解を継続）。
- `race_decision.csv` の比較で、pilot は `allocation_zero` が `wide` 以外（`trio` / `win` / `trifecta` / `quinella`）にも拡散することを確認した（同証跡 §12）。

**判定しきい値（初版）**:

- `n_bets >= 400`（母数ゲート）
- `roi_on_stake >= 1.00` かつ `roi_slippage_3pct >= 1.00`（収益ゲート）
- `early/late` で ROI 符号一致（安定ゲート）

**実行コマンド（再利用）**:

```bash
# 1) predictions.csv から 8 券種ポートフォリオを再生成（必要時）
uv run task analysis:p44-portfolio-from-predictions -- \
  --predictions <predictions.csv> \
  --output-dir <output_dir> \
  --split-date <YYYY-MM-DD>

# 2) 券種フィルタ付き M2 詳細（例: 単勝）
uv run python scripts/analyze_intraday_race_card_performance.py \
  --predictions <predictions.csv> \
  --output-dir <output_dir> \
  --m2-bets-detail <portfolio_bets.csv> \
  --m2-bet-type-filter win
```

**記録先**:

- 新規証跡 1 本（例: `docs/analysis/evidence/p42_t2_8_primary_bet_type_selection_YYYYMMDD.md`）
- 進行記録は本書の進行順チェックリストへ追記する

#### T2-8v2: L1 / L2 分離再実施

正本は `future-work-track.md` **§4.4**（手順・トラック）および [`p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) とする。**数値・L2a ゲートの正本**は当該 p42 の **§5.1.2** のみとする（§5.1 の v2.0 表は履歴対照）。v1 証跡（執行中心）は [`p42_t2_8_primary_bet_type_selection_20260426.md`](../analysis/evidence/p42_t2_8_primary_bet_type_selection_20260426.md) である。**注（2026-04-26）**: 予算帯 **5k/18 万** 正本と **max_bet=800/2.1 万** 旧仮定の `portfolio_bets`・KPI 差分は、同一証跡 **§5.1.1**・**§9.4** に併記する。**L2c 試行方針**の改訂議論は `future-work-track` **§4.4.4 項7** と p42 **§7.1a** を正とする。

**注（2026-04-27）**: 5k/18 万 L2a で `trifecta` のみ `portfolio_bets` が **0 行**となる**主因**は、L1 候補欠落ではなく、`type_cap = int(max_bet_per_race * w_trifecta)` が **56 円**となり、MILP の券種別上限と **100 円単位**の組合せで**正の採択が構造的不可能**になることである（証跡 **§9.4.2**）。

**注（2026-04-28）**: T2-8v2 合議の**横断突合**（`p42` **§5** ）により、本節・`future-work-track` §4.4 ・`strategy-and-roadmap`（二層運用）との間に**食い違いはない**。**推奨案として可決**する。

**次回再評価（目安）**: T2-8f の **4 週間隔**に従い、**前回**証跡一括の起点に **+4 週**で L2a 再集計（`portfolio_bets` 再生成 → p42 §5.1.2 突合 → `gzip` で `tests/fixtures/t2_8_l2a/p44_t2_8v2_l1l2_aligned_20260426_budget5k_portfolio_bets.csv.gz` → `uv run task t2-8-l2a-gate-check-ci`）を**予定**する（週次運用に合わせ前後可）。**目安日（2026-04-28 起点）**: **2026-05-26** 前後。**中間確認**（P44 再実走**なし**・現行 `artifacts/.../portfolio_bets.csv` と CI 凍結の整合）: `uv run task t2-8-l2a-periodic-smoke`。**実行（2026-04-28・P0-A 2026w17 完了後）**: 当該タスク **緑**（KPI md 再生成・enforce 対象 `exacta` / `show` / `trio` ゲート通過・`print_milp_bet_type_caps` 完了）。**注（2026-04-28）**: 合議可決**後**の **生 `w_trifecta` 引上げ**・P44 再走・`gzip` 差し替えは**実施済**（`p42` 改訂**§10** ・`best_portfolio_config.toml` ）。

**CI ゲート**: `uv run task t2-8-l2a-gate-check-ci`（凍結 `portfolio_bets.csv.gz`）。ローカル artifacts 正本パスは `uv run task t2-8-l2a-gate-check-budget5k`。**券別 MILP 上限 (円) 診断**（`type_cap` と 100 円単位: p42 §9.4.2）: `uv run task t2-8-milp-type-caps` 。**正本 budget5k のバイト一致再現**と **L2c0** 対照（`--clear-milp-min-spend`）: `p42` **§7.1b** 。

- [x] **T2-8h** L1 候補抽出/集計の手順を固定（`scripts/run_t2_8_l1_candidate_summary.py`）
- [x] **T2-8i** 固定 `predictions.csv` で L1 表を作成（成果物: `artifacts/analysis/t2_8_l1/c02_best_20260426/l1_summary_*.csv`）
- [x] **T2-8j** 同一 `predictions.csv` で L2a/L2b を併記（`p44_proxy_split20250401/stage2_c02` と `p44_proxy_split20250401_weightpilot/stage2_c02`）
- [x] **T2-8k** v2 判定表（採用/保留/除外/追加実験）を確定し、v1 との差分を一文で説明する（証跡 §5.1）
- [x] **T2-8k 改** 予算正本 5k/18 万 L2a 一表（§5.1.2・ゲート。v2.1 主軸4券: `exacta` / `show` / `trio` 核 + `wide` 第4）
- [x] **T2-8l** 本番反映の要否を確定（v2.0 §5.2 反映なし。§5.1.2 追補後も本番TOML即差分は出さぬ。次L2c）
- [x] **L2c 試作（硬下限+ソフト+正本+併走）** `milp_min_spend_jpy_by_bet_type` / モード / 2 段再解 / `milp_cbc_time_limit_sec`（`milp_selector` ・`best_portfolio_config.toml` 0 掲示・`p42` §8.4 ）。**券別厳密**`roi_slippage_3pct` 列・集計は実装済（証跡再数値は項7）
- [x] **ポートフォリオ MILP 運用**（CBC/貪欲フォールバック）: `optimization-design.md` **§9.4.1**。**単体レース MILP 週次 (項5)**: 証跡 `step5_shadow_milp_audit_20260416.md`（P2-7.1 型; `run-weekly-pipeline` ・`--single-race-selector-mode milp` ・`operations-guide` ）
- [x] **L2a 再実走 + L2c 円試行 + スリッページ代理 + 週次MILP手順**（p42 §7.1a・§5.1.3・§7.2 ・成果物 `artifacts/analysis/t2_8_l2a_kpi_rerun_*` ・`t2_8_l2a_slippage_proxy_l2c_20260426.md` ）
- [x] **T2-8m** 5k/18 万 L2a における `trifecta` 0 行の原因を p42 **§9.4.2** に確定（`type_cap` が 100 円未満・MILP 単位制約）
- [x] **T2-8m 続** 生 `w_trifecta` 調整（合議可決後）・P44 `budget5k` 再実走・KPI/証跡/CI 凍結 `portfolio_bets.gz` 更新（**2026-04-28** ・`p42` **§9.4.2 (7)** ）
- [x] **L2c 円（合議確定）** `show`/`wide` **各 200 円**（hard）を**当面維持**と確定（**2026-04-29** ・`p42` **§7.1a** ・`future-work-track` §4.4.4 項7 ）。TOML 差分**な**し

### P5（異種モデルアンサンブル研究）

**詳細タスクの正本は `docs/spec/future-work-track.md` §8** とする。

| ID     | 概要                                                                                                                                                                                                                                                                                 |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `P5-1` | **異種モデルアンサンブル**（LGBM + Ridge + ExtraTrees + MLP の OOF スタッキング）。GBDT 族のアンサンブルが logloss 不変のため、**異なる帰納バイアス**のモデルで多様性を確保する。Phase A（基盤検証）→ B（NN 高度化）→ C（時系列特徴抽出）の段階実施。正本: `future-work-track.md` §8 |

**P5-1 前進メモ（2026-04-19 更新）**: 実装に **`ensemble_diverse_meta_c` / `ensemble_diverse_ridge_c`** と **`SimpleImputer` 系欠損処理**を追加。**D1 / D2 / c02 異種レーン完走** — 集約 [`p51_sequential_d2_c02_and_config_20260419.md`](../analysis/evidence/p51_sequential_d2_c02_and_config_20260419.md)。Phase B Layer1（**`ft_transformer` / `node` / `tabnet`**）実装済み。TOML: `diverse_b1_*_ft`・`diverse_b2_*_node`・`diverse_b3_*_tabnet`・全科 `diverse_b4_ridge_et_mlp_all_phase_b.toml`。実走順の正本: [`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md)。脚縮小例 `diverse_d1_extra_trees_only.toml` は実走済み（ET-only 証跡は順次ドキュメント参照）。

**P5-1 詳細前進計画（2026-04-21）**: 主軸を特徴・本番近似メタへ再優先した手続の正本 — [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md)（`future-work-track.md` §8.5）。**ペア脚（T6-10）計画（2026-04-22）**: [`p51_pairwise_leg_screening_plan_20260422.md`](../analysis/evidence/p51_pairwise_leg_screening_plan_20260422.md)。**T6-10 順 4〜6（FT/NODE/TabNet ペア）は当面保留**（証跡 §5: [`p51_t6_10_pair_leg_screening_runs_20260423.md`](../analysis/evidence/p51_t6_10_pair_leg_screening_runs_20260423.md)）。

**P4 前進メモ（2026-04-10〜11）** — 全トラック **2026-04-11 完了**。`future-work-track.md` を更新済み。

- **P4-1**: トラック完了（§3.3・[`p41_p4_1_track_closure_20260411.md`](../analysis/evidence/p41_p4_1_track_closure_20260411.md)）。方針 T1-1: [`p41_t1_xgboost_adoption_memo_20260410.md`](../analysis/evidence/p41_t1_xgboost_adoption_memo_20260410.md)
- **P4-2**: トラック完了（§4.3・[`p42_t2_6b_adoption_gate_numeric_closure_20260411.md`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md)）。枠連実装英覧: [`api-and-data-contract.md`](../spec/api-and-data-contract.md) §5.3.2。本番 `w_frame_quinella = 0.12` 反映済み
- **P4-3**: トラック完了（§5.4）。R0〜R5 は [`operations-guide.md`](operations-guide.md) §5.0。**T3-5** は M6 横断の継続義務
- **P4-4**: トラック完了（§6.3・[`p44_p45_p4_track_closure_20260411.md`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md)）。T4-4〜T6 は [`methodology-and-metrics.md`](../spec/methodology-and-metrics.md) §5.3.2〜5.3.4。要約: [`results-history.md`](../history/results-history.md) §6.6
- **P4-5**: トラック完了（§7.3）。**T5-8** は任意

#### P4-5（特徴量選択）作業チェックリスト

詳細・根拠・TE 注意事項は **`docs/spec/feature-selection-protocol.md`** を正本とする。

**T5-0〜T5-7 全項目完了済み**（A0 採用確定 2026-04-09、本番メタ TOML 差替え 2026-04-10）。採用チェックリスト: [`p45_step4_adoption_checklist.md`](../analysis/evidence/p45_step4_adoption_checklist.md)。格子結果: [`p45_stage1_grid_results_20260408.md`](../analysis/evidence/p45_stage1_grid_results_20260408.md)。前後比較: [`p45_a0_section34_progress_20260410.md`](../analysis/evidence/p45_a0_section34_progress_20260410.md) §H.1。メタ入力変更時は同 §H.2 に従う。

#### P4-5 と週次運用（`feature-selection-protocol.md` §10）

- **本番レーン**: **新週到達後**の primary / shadow・`recommended_action` は本書「運用ポリシー」「現在地サマリ」「2026-04 追補」に従う。多週 shadow は必要時（`feature-selection-protocol.md` §10・`operations-guide.md` §3.6）。
- **P4-5 実験**: Stage1 格子・prev_k・`p45_chain` メタは **`docs/analysis/evidence/p45_stage1_grid_results_20260408.md`** と **`p45_step4_adoption_checklist.md`** を正本とし、本番 TOML へ取り込むまで週次パイプラインの入力に混ぜない。
- **rollback 注意**: `rollback_*` が `stop` に近い局面では、大規模な列変更（本トラックの採用確定まで）を一時停止する（§10・P4 着手前条件）。
  P4-4 並行タスク（T4-1〜T4-3）完了済み。母集団固定・TOML 正本・ablation configs 生成と実行を実施。証跡: [`p45_p44_feature_work_plan_20260407.md`](../analysis/evidence/p45_p44_feature_work_plan_20260407.md) §3、`methodology-and-metrics.md` §5.3.1。

#### P4 着手前の推奨条件

1. 運用を継続する各**新週**で `recommended_action` が連続で `stop` に落ちていないこと（未到達週の空監査は不要）
2. 主レーン TOML と確定オッズの版が記録済みであること
3. トラックごとに `future-work-track.md` のタスク ID（T1-x … T5-x）を issue または execution-backlog 詳細ログへ紐付けること（P4-5 / P4-4 着手ブロック例: `docs/analysis/evidence/p45_p44_feature_work_plan_20260407.md`）

## 過去の実施ログ・証跡リンク

2026-04-11 時点の現在地サマリ、2026-04 追補（実施済み・残タスク）、P0-A 実施記録（2026w14/w15）、P2-4〜P3-6 の詳細実施ログ、証跡リンク一覧は [`archived-logs.md`](../history/archived-logs.md) に移動した。
