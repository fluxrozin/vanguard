# 戦略とロードマップ（統合版）

## 目次

- [本書の位置づけ](#本書の位置づけ)
- [開発姿勢（本番運用あり · 2026-06-21 再開）](#開発姿勢本番運用あり--2026-06-21-再開)
- [現在地（2026-09-25 更新）](#現在地2026-09-25-更新)
- [次担当への最短導線](#次担当への最短導線)
- [戦略方針](#戦略方針)
- [Doctrine Integration 優先度](#doctrine-integration-優先度)
- [採用ゲート](#採用ゲート)
- [優先度バックログ（P0〜P4）](#優先度バックログp0p4)
- [マイルストーン（M0〜M7）](#マイルストーンm0m7)
- [運用準備チェック](#運用準備チェック)
- [成果物契約と正本同期](#成果物契約と正本同期)
- [履歴参照](#履歴参照)

---

## 本書の位置づけ

| 役割             | 正本                                                                                                 |
| ---------------- | ---------------------------------------------------------------------------------------------------- |
| 中長期方針       | **本書** — North Star・採用ゲート・マイルストーン                                                    |
| ドキュメント同期 | [`docs-sync.md`](docs-sync.md) — トリガー × 更新先の正本                                             |
| 直近キュー       | [`execution-backlog.md`](execution-backlog.md) — 当週タスク・コマンド                                |
| 運用手順         | [`operations-guide.md`](operations-guide.md) — P0-A 全鎖・停止・復旧                                 |
| Layer1/Decision  | [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md)                             |
| Doctrine 計画    | [`doctrine-integration-plan.md`](../history/plans/doctrine-integration/doctrine-integration-plan.md) |
| **開発姿勢**     | [`development-posture.md`](development-posture.md) — **本番運用あり（2026-06-21 再開）**             |

---

## 開発姿勢（本番運用あり · 2026-06-21 再開）

**2026-06-21 合議可決: 本番運用（実資金・週次本番レーン）を再有効化した。** 日付正本は [`development-posture.md`](development-posture.md) **§1.1 時系列表**。

| 項目                      | 本番運用での扱い                                                                                                     |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| **変更の昇格**            | **運用を経て本番へ** — 実装 → 品質サイクル → BT → 合議 → 本番 TOML · [`operations-guide.md`](operations-guide.md) §3 |
| **週次 P0-A · Gate**      | **必須** — w24+ DB 到達後から実行                                                                                    |
| **preset trial 月次保守** | **継続** — 本番 TOML 自動反映 **禁止**                                                                               |
| **開発主軸**              | **本番週次 + v43 Y4** · preset 月次 · **合議待ち 0**                                                                 |
| **evidence / §6**         | P0 完走 · prod GO 時に §6 追記（[`docs-sync.md`](docs-sync.md)）                                                     |

本書・[`execution-backlog.md`](execution-backlog.md) の週次手順は **必須ゲート** である（[`development-posture.md`](development-posture.md) §2.2）。

---

## 現在地（2026-09-25 更新）

### サマリ

| 領域              | 状態                                                                                                                                          | 正本                                                                                                                                                                                                                                                                  |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **外部レビュー**  | P0/P1/P2 **完走** · 09 **PASS with follow-ups**（M-10 のみ v41 以降）                                                                         | [`p2_closure_report_20260613.md`](../analysis/evidence/p2_closure_report_20260613.md) · [`p0_closure_report_20260612.md`](../analysis/evidence/p0_closure_report_20260612.md) · [`p1_closure_report_20260612.md`](../analysis/evidence/p1_closure_report_20260612.md) |
| **Web UI（P17）** | v3.0 Stable — **`/` のみ** 正本。legacy UI **ソース削除済**（AUD-11）。Stage 5 **4b 完走**（2026-06-08）                                      | [`webui-guide.md`](../spec/webui-guide.md) · [`p17_stage5_w23_monitor_20260608.md`](../analysis/evidence/p17_stage5_w23_monitor_20260608.md) · [`p17_prod_410_closure_20260608.md`](../analysis/evidence/p17_prod_410_closure_20260608.md)                            |
| **戦術 v3**       | **Operator 本番試用 GO**（2026-06-08）· AUD-12 完了 · **AUD-26 観察再開** · Phase Q 正式 GO は未了                                            | [`tactic_preset_v3_operator_prod_activation_20260608.md`](../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · [`tactic-preset-v3-design-plan.md`](../history/plans/tactic-preset/tactic-preset-v3-design-plan.md)                           |
| **Phase Q**       | **Q1–Q7 完走 · NO-GO クローズ** · 封印窓 **2026-01〜03**（858 レース · 診断専用）                                                             | [`v36_phase_q_execution_remediation.md`](../history/plans/phase-remediation/v36_phase_q_execution_remediation.md) · [`phase_q_q7_no_go_closure_20260605.md`](../analysis/evidence/phase_q_q7_no_go_closure_20260605.md) · backlog **AUD-27**                          |
| **Phase R**       | **administrative_ng_close** · R5-final **deferred**（6 月 OOF 後 post-close audit）                                                           | [`phase_r_r6_closure_minutes_20260605.md`](../analysis/evidence/phase_r_r6_closure_minutes_20260605.md) · **AUD-28 closed**                                                                                                                                           |
| **Phase T**       | **能動レーン完走**（2026-06-09）· show/top3 v2c · T6-proxy · **正式 T-G6 waived** · Release B 実運用中                                        | [`v39_u2_lanes_waived_20260609.md`](../analysis/evidence/v39_u2_lanes_waived_20260609.md) · [`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md) · **AUD-29 active_lane_closed**                                 |
| **Stage1 deploy** | **探索完走**（2026-06-15）· shadow pilot **継続観測** · 本番 TOML 自動反映 **禁止**                                                           | [`stage1_deploy_remediation_lane_closure_20260615.md`](../analysis/evidence/stage1_deploy_remediation_lane_closure_20260615.md) · [`stage1_deploy_shadow_pilot_observation_20260615.md`](../analysis/evidence/stage1_deploy_shadow_pilot_observation_20260615.md)     |
| **Stage1 L4**     | **Tier S レベル 1〜3 完走** · **一時停止**（2026-06-18）· **PSY-V1 closed** · **preset maintenance**                                          | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../analysis/plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md) · [`stage1_preset_p3_lane_closure_20260620.md`](../analysis/evidence/stage1_preset_p3_lane_closure_20260620.md)                                      |
| **認証**          | Google OAuth + per-user 予算 · **自動予測 GO**（AUD-5 · 2026-06-08）。CF Access **廃止済**                                                    | [`operations-guide.md`](operations-guide.md) §5.9 · [`multi_user_auto_predict_aud5_closure_20260608.md`](../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md)                                                                                       |
| **Doctrine 層 B** | P1–P17 コード **Merge GO 済**（P15 凍結）。**本番未反映**: ¼ Kelly · zone · Firm · Decision thr · race_type                                   | [`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md) §0.1–§0.2 · [監査](../review/plan_implementation_audit_20260603.md)                                                                                    |
| **Doctrine 層 A** | **W1〜W4 完走** · P0-A は **2026w38 まで完走** · **2026w39 は週末データ待ち** · Gate 1 は採用条件の連続 2 週 PASS 待ち · Gate 2〜4 **未正式** | [`p0a_w38_prep_20260925.md`](../analysis/evidence/p0a_w38_prep_20260925.md) · [`execution-backlog.md`](execution-backlog.md)                                                                                                                                          |
| **C#25**          | NAS prod **反映済** · **C25-GO-2 forward 完走**（2026-06-08）                                                                                 | [prod GO](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) · [c25 go2](../analysis/evidence/doctrine_integration_bet_type_spec_c25_go2_forward_20260608.md)                                                                               |
| **戦術 v2**       | 実装完了 · **TP-O5 完了（AUD-12 · 2026-06-08）**                                                                                              | [`tactic-preset-redesign-plan.md`](../history/plans/tactic-preset/tactic-preset-redesign-plan.md)                                                                                                                                                                     |
| **v3.1 研究**     | G2 §10.1 PASS · **Phase N NG クローズ (N4)** · Phase M 日次観測                                                                               | [`layer1_t6_n4_gate_decision_20260603.md`](../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md) · **E5 再開不可**                                                                                                                                             |
| **OTP**           | C/D3 本番配線済 · E **本番 No-Go**                                                                                                            | [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md)                                                                                                                                                                                                |
| **品質**          | 実装監査 **91% コード / 58% 本番**（2026-06-03）                                                                                              | [`plan_implementation_audit_20260603.md`](../review/plan_implementation_audit_20260603.md)                                                                                                                                                                            |

### 直近で確定した運用事実（2026-05-27 〜 2026-06-02）

1. **P17 Stage 4 リリース**（2026-05-27）— `(operator)/` 昇格 · legacy 隔離 · 旧 API 410
2. **P13 ダッシュボード統合**（2026-05-28）— `V2DoctrineAlignmentPanel` を `/` へ統合
3. **マルチユーザー本番切替**（2026-05-29）— Phase 5 条件付き GO · per-user 予測
4. **戦術 v2 完了**（2026-05-30）— Gate 2 条件付き GO staging
5. **OTP D3 運用締め**（2026-06-01）— Meta live τ 入り · 週次 t6 と本番 τ の二系統並走
6. **OTP E Sprint 3**（2026-06-01）— 軌道特徴 R&D 完了 · **本番 Stage1/Meta 配線見送り**
7. **P0 w22 全鎖**（2026-06-01）— [`p0a_w22_prep_20260601.md`](../analysis/evidence/p0a_w22_prep_20260601.md)
8. **C#25 BetTypeSpec NAS prod**（2026-06-02）— 案 C · C25-GO-1 完了
9. **層 B+ w22 Shadow 準備**（2026-06-02）— DB 待ち期ルーチン完走（Gate 非カウント）
10. **PLAY 廃止・URL `/` 根統一**（2026-06-04）— §6.31–§6.32
11. **P17 legacy UI 削除**（2026-06-04）— AUD-11 · §6.33
12. **戦術 v3 O2 フォロー M6**（2026-06-04）— H2 historical PASS · §6.34
13. **pro_preset_quint 長期 BT**（2026-06-04）— 4198 レース · 全系 ROI<100% · **Phase Q 起票**
14. **Phase Q Q1–Q7 完走 · NO-GO クローズ**（2026-06-05）— 執行層だけでは封印窓突破不可
15. **Phase R administrative NG close**（2026-06-05）— R5-final **deferred**
16. **Phase T conditional_active** — Release A/B/C · 最短 **Release B**
17. **戦術 v3 Operator 本番試用 GO**（2026-06-08）— AUD-12 · AUD-26 観察再開 · §6.44
18. **P0-A / Doctrine W1 2026w23 全鎖**（2026-06-08）— shrink · Gate 1 層 A 1 週目 · §6.43
19. **C25-GO-2 forward 目視**（2026-06-08）— BetTypeSpec 本番 forward 初回監視
20. **P17 Stage 5 4b**（2026-06-08）— 本番 410 ログ follow-up · 新 PRO 統計 1 週確認
21. **自動予測 AUD-5 クローズ**（2026-06-08）— 初回 `success` / t6 retry 確認
22. **Phase T Release B live micro readiness**（2026-06-08）— T-X2/T-X3 PASS · 手動購入ログ運用待ち
23. **心理吸収三装置 #19–#21**（2026-06-09 正式 GO）— [quarterly psych minutes](../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md)
24. **開発レーン 4 機能**（2026-06-09）— rank_ratio · P7 shrink · P4-OPT pipeline · 裁量予算 vessel — フォローアップ **PASS** — [`dev_lane_followup_verification_20260609.md`](../analysis/evidence/dev_lane_followup_verification_20260609.md)
25. **本番運用再開**（2026-06-21）— [minutes](../analysis/evidence/v43_pending_councils_batch_minutes_20260621.md) · §6.48
26. **P0-A w24/w25 全鎖**（2026-06-23）— c02 primary · `stop` — [w24](../analysis/evidence/p0a_w24_prep_20260623.md) · [w25](../analysis/evidence/p0a_w25_prep_20260623.md) · §6.46–§6.47
27. **P0-A w26〜w28 全鎖**（2026-07-09〜17）— いずれも `stop` · [w28](../analysis/evidence/p0a_w28_prep_20260717.md) · §6.49〜§6.51
28. **P0-A w29/w30 全鎖**（2026-07-29）— いずれも `stop` · [w30](../analysis/evidence/p0a_w30_prep_20260729.md) · §6.52〜§6.53
29. **運用継続 B**（2026-07-29）— AUD-26 週次 · Release B 監査 · CAL-LIVE r3/r4 · 停止判定 — [batch B](../analysis/evidence/ops_weekly_batch_b_20260729.md)
30. **P0-A w31 全鎖**（2026-08-07）— `stop` · [w31](../analysis/evidence/p0a_w31_prep_20260807.md) · §6.54 · [batch B](../analysis/evidence/ops_weekly_batch_b_20260807.md)
31. **P0-A w32 全鎖**（2026-08-12）— `stop` · [w32](../analysis/evidence/p0a_w32_prep_20260812.md) · §6.55 · [batch B](../analysis/evidence/ops_weekly_batch_b_20260812.md) · NAS eval_lomo 反映完了
32. **eval_lomo 1 開催観察**（2026-08-16 開催 · 記録 2026-08-18）— ロールバックなし · [観察](../analysis/evidence/eval_lomo_prod_one_meet_observation_20260816.md) · [batch B](../analysis/evidence/ops_weekly_batch_b_20260818.md)
33. **P0-A w33 全鎖**（2026-08-19）— `stop` · [w33](../analysis/evidence/p0a_w33_prep_20260819.md) · §6.57
34. **運用継続 B**（2026-08-19）— AUD-26 週次 · Release B 監査 · eval_lomo 観察記載 · 停止判定 — [batch B](../analysis/evidence/ops_weekly_batch_b_20260819.md)
35. **P0-A w34 全鎖**（2026-09-24）— `stop` · [w34](../analysis/evidence/p0a_w34_prep_20260924.md) · §6.58
36. **P0-A w35〜w38 埋め戻し**（2026-09-24〜25）— いずれも `stop` · [w38](../analysis/evidence/p0a_w38_prep_20260925.md) · §6.59〜§6.62

### 残タスク（戦略レベル · 2026-07-17 改定）

**本番運用あり** — 優先度の正本は [`development-posture.md`](development-posture.md) §5。**週次 P0-A** · **層 A** · **Gate** を **必須** とする。**preset trial maintenance**（2026-06-20）。

| 優先     | 内容                                                         | 種別                   | トリガ / 備考                                                                                                                                                   |
| -------- | ------------------------------------------------------------ | ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **P0**   | **preset trial** — 月次保守観測                              | **maintenance**        | [P3 closure](../analysis/evidence/stage1_preset_p3_lane_closure_20260620.md) · **毎月第1月曜** · 本番 3 枠不変                                                  |
| **—**    | **v41 傘計画**                                               | **closed**             | [closure](../analysis/evidence/v41_quarterly_plan_closure_20260620.md) · W5 waived                                                                              |
| **—**    | **PSY-V1** — 標準 psych_v1 採用                              | **closed**             | [PSY-V1-4](../analysis/evidence/stage1_psy_v1_4_adoption_review_20260620.md) · 現行維持 · Tier S L4 **保留**                                                    |
| **—**    | **L4 Tier S 追求**                                           | **closed**             | レベル 6 一時停止 — [横断同期](../analysis/evidence/doc_cross_sync_post_l4_tier_s_pause_psych_v1_lane_20260618.md)                                              |
| **—**    | **v41 W2** — DSR/PBSR · CLV                                  | ✅ **2026-06-13 完走** | 監査パイプライン配線                                                                                                                                            |
| **—**    | **v41 W1** — M-10 案 A 実装                                  | ✅ **2026-06-13 完走** | [evidence](../analysis/evidence/m10_meta_ev_separation_20260613.md)                                                                                             |
| **—**    | **v41 W4** — FPA 再実行                                      | ✅ **2026-06-13 完走** | DSR/PBSR · CLV · equity PNG — [evidence](../analysis/evidence/fpa003_fpa004_performance_audit_20260613.md)                                                      |
| **—**    | **v41 W5** — 封印窓                                          | **waived**             | PNG 完走 · 本番再開後も免除を維持                                                                                                                               |
| **継続** | **COMBO-87106** 定期観察                                     | **毎月第1月曜**        | [round 7](../analysis/evidence/combo87106_observation_20260621_round7.md) · 正本 [`execution-backlog.md`](execution-backlog.md)                                 |
| **—**    | **外部レビュー P0/P1**                                       | ✅ **2026-06-12 完走** | PR #7〜#15                                                                                                                                                      |
| **P1**   | **研究・記録レーン** — AUD-6〜10 BT · Phase M · OTP-E · P5-1 | ✅ **complete**        | [`phase_p1_research_record_closure_20260609.md`](../analysis/evidence/phase_p1_research_record_closure_20260609.md) **2026-06-09**                              |
| **P2**   | **開発レーン** — 未反映実装 AUD-6〜10 クローズ · 新機能 · UI | ✅ **2026-06-09 完走** | [`phase_p1_unreflected_impl_closure_20260609.md`](../analysis/evidence/phase_p1_unreflected_impl_closure_20260609.md) · COMBO-87106 推奨 · 本番 TOML 変更なし   |
| **—**    | **Phase T U4** — プリセットラインアップ · CB monitor_only    | ✅ **2026-06-11 完走** | [`phase_t_u4_lane_closure_20260611.md`](../analysis/evidence/phase_t_u4_lane_closure_20260611.md) · 標準ワイド除外 · 守備 UI 反映済                             |
| **P2**   | **rank_ratio · P7 shrink · P4-OPT · 裁量予算**               | ✅ **PASS**            | [`dev_lane_followup_verification_20260609.md`](../analysis/evidence/dev_lane_followup_verification_20260609.md) **2026-06-09**                                  |
| **—**    | ~~正式 T-G6~~ · Release C · R5-final audit                   | **waived**             | [`v39_u2_lanes_waived_20260609.md`](../analysis/evidence/v39_u2_lanes_waived_20260609.md)                                                                       |
| P2       | **C#19** — 最大連敗 UI                                       | ✅ **2026-06-09**      | PRO 戦術 UI 実装済                                                                                                                                              |
| **P0**   | **週次 P0-A** — 次 **2026w39**（週末データ待ち）             | **必須**               | [w38](../analysis/evidence/p0a_w38_prep_20260925.md) 完走 · w24〜w38 ✅                                                                                         |
| **P0**   | **Doctrine 層 A**                                            | **必須**               | W1〜W4 完走 · Gate 1 は採用条件の連続 2 週 PASS 待ち                                                                                                            |
| **必須** | Gate 1 正式通過 · Gate 2–4 · Release B · AUD-26              | 運用                   | Gate 1 **延期**（2026-06-23）— 採用ゲート 2 週 PASS 後再招集 — [minutes](../analysis/evidence/doctrine_integration_gate1_session_b_council_minutes_20260623.md) |
| —        | **v31 研究レーン**                                           | クローズ               | Phase N N4 · E5 再開不可                                                                                                                                        |
| —        | **Decision `threshold>0` 本番投入**                          | 禁止                   | 本番再開後も Gate 4 前提（Shadow 継続）                                                                                                                         |
| —        | **c8 本番候補扱い**                                          | 禁止                   | research baseline のみ                                                                                                                                          |

詳細 ID: [`execution-backlog.md`](execution-backlog.md)。Doctrine Gate / 層 A の未消化は checklist §0.2（**参照用 · 開発ブロッカーにしない**）。

### 運用系手順（本番運用中）

週次プローブ · P0-A 全鎖 · 層 A forward は [`operations-guide.md`](operations-guide.md) · [`execution-backlog.md`](execution-backlog.md) P0-B に保管。**現時点では日次実行を必須としない。**

---

## 次担当への最短導線

**本番運用あり（2026-06-21 再開）:**

1. [`v42_quarterly_plan_council_minutes_20260620.md`](../analysis/evidence/v42_quarterly_plan_council_minutes_20260620.md) — **v42 active · AUD-30 主レーン**
2. [`doc_cross_sync_post_council_20260620.md`](../analysis/evidence/doc_cross_sync_post_council_20260620.md) — **合議待ち一括可決**
3. [`development-posture.md`](development-posture.md) — §5 · §5.6 開発キュー
4. [`execution-backlog.md`](execution-backlog.md) 冒頭 **「次アクション」**
5. 変更後: `uv run task quality`（領域に応じて [`quality-cycle.mdc`](../../.cursor/rules/quality-cycle.mdc)）

週次導線（P0-A · 層 A · Gate）は再有効化済みである。停止・再開時は [`development-posture.md`](development-posture.md) §4 に従う。

**Layer1 研究**: A2 前走 ON は **打ち切り**。**Phase T 能動レーンは 2026-06-09 完走** · **c8 = research baseline** · 次 L1 テーマは **合議で計画起票**。

---

## 戦略方針

**開発主軸**: **Layer1（能力）と Decision（買い判断）の分離** — 禁止リスト保守・Decision 設計。週次 P0 は **必須ゲート** である（[`development-posture.md`](development-posture.md)）。**確定後オッズを Layer1 学習行列に混ぜる変更**は [`layer1-decision-layer-spec.md`](../spec/layer1-decision-layer-spec.md) §3–§4 と合議を先に満たすこと。

### North Star

1. **再現可能性** — 実行時点で利用可能な情報のみ
2. **収益性** — `roi_proxy_corrected >= 1.00`
3. **生存性** — `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（複合。帯改定は [`p42_t2_6b`](../analysis/evidence/p42_t2_6b_adoption_gate_numeric_closure_20260411.md) 手順で合議）
4. **安定性** — seed・期間・券種差分で崩壊しない
5. **運用性** — Web UI / CLI で週次運用を再現可能

### 凍結項目

- 調教タイム系特徴量（Doctrine 期間中）
- 実ブローカ発注 API
- A2 棄却項目（`roi_proxy_weight` linear/sqrt 等）— P5-1 完了まで再挑戦禁止（`feature-selection-protocol.md` §6.1）

---

## Doctrine Integration 優先度

**正本**: [`doctrine-integration-plan.md`](../history/plans/doctrine-integration/doctrine-integration-plan.md) · [`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md) · 直近 [`execution-backlog.md`](execution-backlog.md)

**開発姿勢**: **本番運用あり**（2026-06-21 再開）— 下表の層 A / Gate / 本番観察は **必須**（[`development-posture.md`](development-posture.md)）。

| 優先 | Phase / トラック            | 状態（2026-07-17）                                              |
| ---- | --------------------------- | --------------------------------------------------------------- |
| P0   | 層 A forward（Gate 1 正式） | **W1〜W4 完走** · 採用条件の連続 2 週 PASS 待ち                 |
| P0   | C#25 BetTypeSpec 案 C       | **NAS prod 反映完了** · **C25-GO-2 forward 完走**（2026-06-08） |
| P0   | P17 Stage 5 観察            | **4b 完走**（2026-06-08）· 継続監視は Stage 5 運用ルーチン      |
| P0   | P1 ⅛ Kelly · P7 auto-halt   | **本番反映済** · Gate 1 正式は層 A **連続 2 週** PASS 後        |
| P0   | Phase T Release B           | T6-B/T-X **PASS** · 実運用と手動購入ログを継続                  |
| P1   | 戦術 v3 Operator 試用       | **本番試用 GO**（2026-06-08）· **AUD-26 観察中**                |
| P1   | マルチユーザー + 自動予測   | Phase 5 **GO** · AUD-5 **クローズ**（2026-06-08）               |
| P1   | OTP                         | C/D3 本番配線済 · **E 本番 No-Go**（研究のみ）                  |
| P2   | P5 Decision threshold>0     | **Phase 5.D 延期** · Shadow 層 B 完走済 · **本番 0 維持**       |
| P2   | Gate 2–4 正式               | 下書き起票済 · 層 A forward 週 PASS 後に合議                    |

**検証層の規律**（Plan §4.7）: 層 B / B+ の PASS は **Gate 正式の代替にならない**。過去週の forward 前倒し（w19/w20 事例）は **観測 replay のみ** — [revert 証跡](../analysis/evidence/doctrine_integration_forward_week_revert_20260525.md)。

**中止条件**（Plan §7.3）: 3 Gate 連続不通過でロードマップ中止検討。P17 統計汚染（旧 PLAY 混入等）は最重大ロールバック（`operations-guide.md` §5.8）。PLAY モードは 2026-06-04 廃止済 — 防御は `pro_mode_stats_filter` で維持。

---

## 採用ゲート

### 共通

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（複合 · API **8 BetType** · 枠連重みあり）
- `n_bets >= 150`
- seed / 期間差分で崩壊しないこと

### 券種別（P4-2 · T2-8 要約）

**判定順**: L1 執行非依存比較 → L2 母数ゲート → L2 収益（`roi_on_stake` / `roi_slippage_3pct`）→ L2 安定（early/late）→ `hit_rate` 補助。

**二層運用（v2.1）**: 主軸4券と非主軸4券の TOML 生`w` 比 **0.7 : 0.3**（2026-04-26 合議）。L2c **`show`/`wide` 各 200 円**は **2026-04-29 維持確定**。

正本: [`future-work-track.md`](../spec/future-work-track.md) §4.4 · [`p42_t2_8_v2`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) §5.1.2

### 運用 SLO（要約）

日次停止 · 補正係数ドリフト（warn/stop）· 週次停止（母数不足・DD 悪化）。復旧は自動解除せず、原因・是正・再実行を記録する。

---

## 優先度バックログ（P0〜P4）

実施順の正本は [`execution-backlog.md`](execution-backlog.md)。

| 区分   | 内容                                                                                                                      |
| ------ | ------------------------------------------------------------------------------------------------------------------------- |
| **P0** | **新週到達後のみ** — 週次再実行 · `recommended_action` / rollback 確認 · `progress.json` 更新                             |
| **P1** | 監査・深化（定例義務なし）— 多週 shadow · メタ再学習 · 閾値合議                                                           |
| **P2** | 運用強化 — P4-1 多モデル集約 · P2-7 Step5 運用証跡 · `single_race_opt` は **P17 で廃止済**                                |
| **P3** | 研究 — P3-3 完了 · P3-4 主系昇格保留 · P3-5/6 は採用ライン到達済                                                          |
| **P4** | 中長期 — P4-1〜5 **2026-04-11 完了**（[`future-work-track.md`](../spec/future-work-track.md)）· P5-1 異種アンサンブル研究 |

**運用ポリシー**: 新週未到達週にカレンダー区切りだけで週次を繰り返すことは**不要**。検証はバックテスト・感度を主とする（`execution-backlog.md`「運用ポリシー」）。

---

## マイルストーン（M0〜M7）

| MS  | 名称                   | 状態                                                | 証跡                                                                                                                                                                            |
| --- | ---------------------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| M0  | 基線固定               | **完了**                                            | 採用ゲート文書同期                                                                                                                                                              |
| M1  | 単勝運用安定化         | **完了**（2026-04-11）                              | [`m1_m5_closure`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) §3                                                                                      |
| M2  | 最低券種セット         | **完了**                                            | 同 §4                                                                                                                                                                           |
| M3  | 連系券種・API 8 券種   | **完了**                                            | 同 §5 · 枠連本番重み 2026-04-11                                                                                                                                                 |
| M5  | Web UI 完全運用化      | **完了** → **P17 で全面刷新**（2026-05-27 Stage 4） | 同 §6 · [`P17_stage4`](../analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md)                                                                                |
| M6  | P4 トラック（P4-1〜5） | **完了**（2026-04-11）                              | [`p44_p45_closure`](../analysis/evidence/p44_p45_p4_track_closure_20260411.md)                                                                                                  |
| M7  | P5-1 異種アンサンブル  | **棚上げ**（2026-06-09 P1 クローズ）                | [`future-work-track.md`](../spec/future-work-track.md) §8 · [`phase_p1_research_record_closure_20260609.md`](../analysis/evidence/phase_p1_research_record_closure_20260609.md) |

詳細タスクは [`future-work-track.md`](../spec/future-work-track.md) を正本とする。

---

## 運用準備チェック

### T67 主レーン

1. 週次 primary: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`（当週パラメータは [`execution-backlog.md`](execution-backlog.md) P0-B.1）
2. `phase2_unlock_min_bets`: **150**
3. `run_meta.json` と `mvp_weekly/<week>.json` の gate 整合を確認

### トラック A〜D（要約）

| トラック | 目的                                                                                                         |
| -------- | ------------------------------------------------------------------------------------------------------------ |
| **A**    | メタ CSV を T67 第1段 predictions に整合                                                                     |
| **B**    | Stage1 推論バンドル（B-1 近似 / B-2 本番同等）— 手順正本 [`operations-guide.md`](operations-guide.md) §5.1.4 |
| **C**    | 週次パイプライン接続 · shadow 比較                                                                           |
| **D**    | 採用設定を guide/spec へ同期 · evidence 1 枚                                                                 |

### ガードレール

- 各**新週**で `recommended_action != stop` を確認
- `rollback_guardrail_streak` · `guardrail_reasons` · `no_bet_rate` を同時監査

### single_race_opt（廃止 · 履歴）

**2026-05-27 以降**: PRO 戦術は `pro_race_tactic` + `TacticProfile`。`GET/PUT .../single-race-*` は **410 Gone**。legacy 監査手順は [`archived-logs.md`](../history/archived-logs.md) を参照。

### Phase D（研究履歴）

オッズ帯整合レーン（D-1〜D-3）は採用ゲート未達。**現行 primary は `v1_w13` TOML** に整理済み。研究レーンと本番レーンを混同しない（[`archived-logs.md`](../history/archived-logs.md) Phase D 節）。

---

## 成果物契約と正本同期

### 常時更新対象

1. 設定: `configs/backtest/*.toml` · `configs/portfolio/*.toml`
2. 実行メタ: `run_meta.json` · `progress.json` · `mvp_weekly/<week>.json`
3. 比較: `shadow_comparison/` · `portfolio_sim_shadow/`
4. 文書: 本書 · `execution-backlog.md` · `operations-guide.md` · `docs/spec/*` · `docs/README.md`

### 正本同期

券種・指標・停止条件・フェーズ判定・P0 完走・Doctrine GO 等の**更新先一覧**は [`docs-sync.md`](docs-sync.md) を正本とする。T3-5 索引: [`m6_followup_closure`](../analysis/evidence/m6_followup_closure_20260410.md) §3。

---

## 履歴参照

2026-04-28 以前の詳細（T2-8v2 · 確定オッズ strict · 多週 shadow · P2/P3 トラック完了経緯）は以下に移管済みである。本書では**現行本番の前提として有効な結論のみ**「現在地」「採用ゲート」に残す。

| 内容                                   | 参照                                                                                                                       |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| ドキュメント更新トリガー               | [`docs-sync.md`](docs-sync.md)                                                                                             |
| 時系列経緯・再現コマンド・Phase D 詳細 | [`archived-logs.md`](../history/archived-logs.md)（**2026-04-11 以前・追記禁止**）                                         |
| 2026-03 以降の節目要約                 | [`results-history.md`](../history/results-history.md) §6（**§6.24–§6.28** が直近）                                         |
| 実行コマンド索引                       | [`execution-backlog.md`](execution-backlog.md)「実行コマンド」                                                             |
| Layer1 A2 研究（H1–H72）               | [`a2_prev_research`](../analysis/evidence/a2_prev_research_hypotheses_and_h1_verify_20260424.md) — **2026-04-29 打ち切り** |
