# 開発姿勢 — 本番運用あり

## 目的

本書は **2026-06-21 に本番運用（実資金・週次本番レーン）を再開した** ことを正本とし、関連ドキュメント全体の読み方と変更手順を統一する。**開発マイルストーンの日付正本は §1.1 時系列表** とする。

本番運用を再び停止・再開するときは、本書 §4 の手順で運用昇格フローを切り替える。

---

## 1. 現状の宣言

| 項目           | 状態（2026-06-21）                                                                                                                                               |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **本番運用**   | **あり** — 2026-06-21 [合議可決](../analysis/evidence/v43_pending_councils_batch_minutes_20260621.md) により再有効化 · 週次 P0-A · Gate を **必須ゲート** に戻す |
| **開発主軸**   | **本番週次 + preset trial 月次保守** — **v43 active** · Y4 **active** · PSY-V1 **closed** · full L4 **合議否決 closed**                                          |
| **変更の昇格** | **運用を経て本番へ** — [`operations-guide.md`](operations-guide.md) §3 · 本書 §4                                                                                 |

`docs/analysis/evidence/` の過去記録（P0-A 完走 · Gate forward · prod GO 等）は **当時の判断の履歴** である。現行の開発優先度の正本は **本書** · [`strategy-and-roadmap.md`](strategy-and-roadmap.md) · [`execution-backlog.md`](execution-backlog.md) とする。**evidence を遡及改訂しない**。

### 1.1 開発マイルストーン時系列（日付正本）

他 guide の「2026-06-0X」表記は **本表を参照** する。イベント日付と「現在地」更新日を混同しないこと。

| 日付           | イベント                                                                                                                                                                                                                                                                                      | 開発モードでの意味                                                                                                                 |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| **2026-06-08** | **本番運用なし宣言** · C25 NAS 反映 · P17 4b · 層 A W1 · AUD-5                                                                                                                                                                                                                                | 週次 P0-A · Gate を **必須ゲートから外す** 起点                                                                                    |
| **2026-06-09** | v39 Q3 **closed** · Phase T 能動 **active_lane_closed** · P1 研究 · P2 開発レーン完走                                                                                                                                                                                                         | 計画上の必須開発キューが **一旦空** になる                                                                                         |
| **2026-06-10** | Phase T U0–U2 プリセット再設計完走                                                                                                                                                                                                                                                            | U レーン後処理の入力                                                                                                               |
| **2026-06-11** | Phase T **U4 完走**（CB monitor_only · ラインアップ再設計）                                                                                                                                                                                                                                   | 開発反映済 · 本番 TOML 自動反映なし                                                                                                |
| **2026-06-12** | **外部レビュー P0/P1 完走** · P2 計画起票 · **v40 合議可決**                                                                                                                                                                                                                                  | 09 **PASS with follow-ups** · 主軸は P2 保守 · v40 **active**                                                                      |
| **2026-06-13** | **v41 合議可決** · **指南書 W2 完走** · **COMBO round 4** · **FPA 監査**                                                                                                                                                                                                                      | v41 **active** · v40 **closed** · DSR/PBSR · CLV 配線済                                                                            |
| **2026-06-15** | **Stage1 L4 Phase 2 MILP 合議可決**                                                                                                                                                                                                                                                           | **PG-L4-1〜4 着手** · shadow 現行維持                                                                                              |
| **2026-06-18** | **L4 Tier S 一時停止** · **PSY-V1 起票可決**                                                                                                                                                                                                                                                  | L4-WF/L3 closed · 標準 psych_v1 採用レーン起票                                                                                     |
| **2026-06-20** | **P3 / v41 / preset 設計 batch closed** · preset **maintenance** · 総合レビュー follow-up 解消                                                                                                                                                                                                | 必須開発キュー **空に近い** · 本番 3 枠不変                                                                                        |
| **2026-06-20** | **v42 傘計画合議可決** · AUD-30 · G-YEAR pilot — [合議同期](../analysis/evidence/doc_cross_sync_post_council_20260620.md)                                                                                                                                                                     | **v42 closed** · **v43 active** · 月次保守主軸                                                                                     |
| **2026-06-21** | **合議待ち一括可決** · **本番運用再開** — [minutes](../analysis/evidence/v43_pending_councils_batch_minutes_20260621.md)                                                                                                                                                                      | Y4 **active** · 週次ゲート再有効化 · 合議待ち **0**                                                                                |
| **2026-06-23** | **P0-A w24/w25 全鎖**（c02 primary · `stop`）· **stepe w25 shadow 完走** · Gate1 / Kelly 差分再集計                                                                                                                                                                                           | stepe **w24+w25 完走** · 層 A W2/W3 完走 · 次 **2026w26** DB 待ち                                                                  |
| **2026-06-23** | **Gate 1 セッション B** — 延期可決 — [minutes](../analysis/evidence/doctrine_integration_gate1_session_b_council_minutes_20260623.md)                                                                                                                                                         | G1-B1 否決 · ¼ Kelly フル見送り · 再開: 採用ゲート 2 週 PASS                                                                       |
| **2026-06-23** | **§3 即時タスク完走** — プローブ · AUD-26 smoke · Gate1 · docs 同期 — [immediate](../analysis/evidence/data_wait_immediate_tasks_20260623.md)                                                                                                                                                 | w26 **0 行** 継続 · T2-8 ローカル artifacts 欠落は CI 凍結で代替                                                                   |
| **2026-07-17** | **P0-A w27/w28 全鎖** · **Y1 月次前倒し**（R12/R10/R7/FPA）· **CAL-LIVE round2** · AUD-26 週次 — [w28](../analysis/evidence/p0a_w28_prep_20260717.md)                                                                                                                                         | 次 **2026w29**（DB 待ち）· Gate1 は 2 週 PASS 待ち                                                                                 |
| **2026-07-29** | **P0-A w29/w30 全鎖** · Doctrine 層 A（skip-primary）· プローブ更新 — [w30](../analysis/evidence/p0a_w30_prep_20260729.md)                                                                                                                                                                    | 次 **2026w31**（DB 待ち）· Gate1 は 2 週 PASS 待ち                                                                                 |
| **2026-07-29** | **運用継続 B** — AUD-26 週次 · Release B 監査 · CAL-LIVE r3/r4 · 停止判定 — [batch B](../analysis/evidence/ops_weekly_batch_b_20260729.md)                                                                                                                                                    | 正式 GO / eval_lomo 採用は保留 · 慎重モード継続                                                                                    |
| **2026-07-30** | **連続 stop 診断** — 週次ガードレールが全期間シナリオ由来 — [diagnosis](../analysis/evidence/guardrail_streak_stop_diagnosis_20260730.md)                                                                                                                                                     | 次: A1 週ローカル再計算 · 見送り率は副経路                                                                                         |
| **2026-07-30** | **A1 完了** — 週ローカル guardrail · w22–w30 バックフィル — [A1](../analysis/evidence/guardrail_week_local_a1_20260730.md)                                                                                                                                                                    | F1 解消 · stop 残因は見送り率（F3 / A4）                                                                                           |
| **2026-07-30** | **eval_lomo 本番投入**（開発ホスト）— [activation](../analysis/evidence/stage1_live_calibration_eval_lomo_prod_activation_20260730.md) · [2b](../analysis/evidence/stage1_live_calibration_q_cal_live_2_reopen_20260730.md)                                                                   | NAS `.env` 反映と API 再起動が残 · TOML 不変                                                                                       |
| **2026-08-07** | **P0-A w31 全鎖** · Doctrine 層 A（skip-primary）· 運用継続 B — [w31](../analysis/evidence/p0a_w31_prep_20260807.md) · [batch B](../analysis/evidence/ops_weekly_batch_b_20260807.md)                                                                                                         | 次 **2026w32**（DB 待ち）· Gate1 は 2 週 PASS 待ち · `stop` 継続                                                                   |
| **2026-08-12** | **P0-A w32 全鎖** · Doctrine 層 A（skip-primary）· 運用継続 B · **NAS eval_lomo 反映完了** — [w32](../analysis/evidence/p0a_w32_prep_20260812.md) · [batch B](../analysis/evidence/ops_weekly_batch_b_20260812.md) · [NAS](../analysis/evidence/nas_eval_lomo_activation_runbook_20260812.md) | 次 **2026w33**（当時 DB 待ち）· Gate1 は 2 週 PASS 待ち · `stop` 継続 · eval_lomo 1 開催観察                                       |
| **2026-08-18** | **eval_lomo 1 開催観察完了**（開催 2026-08-16）· w33 DB 到達 — [観察](../analysis/evidence/eval_lomo_prod_one_meet_observation_20260816.md) · [batch B](../analysis/evidence/ops_weekly_batch_b_20260818.md)                                                                                  | ロールバックなし · 当時次は **P0-A 2026w33**（未実行）· Gate1 は 2 週 PASS 待ち                                                    |
| **2026-08-18** | **Operator 星判断** — 見送り Badge 廃止 · 分析信頼度/勝負度 — [合議](../analysis/evidence/advisory_stars_ui_council_minutes_20260818.md)                                                                                                                                                      | 画面のみ。週次見送り率監査・自動購入件数は不変                                                                                     |
| **2026-08-19** | **P0-A w33 全鎖** · Doctrine 層 A（skip-primary）— [w33](../analysis/evidence/p0a_w33_prep_20260819.md) · [forward](../analysis/evidence/doctrine_integration_gate1_forward_20260818.md)                                                                                                      | 次 **2026w34**（DB 待ち）· Gate1 は 2 週 PASS 待ち · `stop` 継続                                                                   |
| **2026-08-19** | **運用継続 B** — AUD-26 週次（w31–w33 影）· Release B 監査 · eval_lomo 観察記載 · 停止判定 — [batch B](../analysis/evidence/ops_weekly_batch_b_20260819.md)                                                                                                                                   | 正式 GO は未了 · 慎重モード継続 · 本番 TOML 不変                                                                                   |
| **2026-09-24** | **P0-A w34 全鎖** · Doctrine 層 A（skip-primary）— [w34](../analysis/evidence/p0a_w34_prep_20260924.md) · [forward](../analysis/evidence/doctrine_integration_gate1_forward_20260924.md)                                                                                                      | 当時次は w35 · Gate1 は 2 週 PASS 待ち · `stop` 継続                                                                               |
| **2026-09-25** | **P0-A w35〜w38 埋め戻し** — [w35](../analysis/evidence/p0a_w35_prep_20260924.md) · [w36](../analysis/evidence/p0a_w36_prep_20260925.md) · [w37](../analysis/evidence/p0a_w37_prep_20260925.md) · [w38](../analysis/evidence/p0a_w38_prep_20260925.md)                                        | 次 **2026w39**（週末待ち）· Gate1 は 2 週 PASS 待ち · `stop` 継続 · **月次 9/7 回収済**（R13 REVIEW）· **運用継続 B**（w34–w38）済 |

**現在地ラベル**: 本番運用停止の **効力開始** は **2026-06-08** · **再開** は **2026-06-21** である。

## 2. 開発モードでの変更フロー（正本）

```text
[仕様・設計の固定]
       ↓
[実装 + 品質サイクル（lint / format / type / test）]
       ↓
[オフライン検証（BT · WF · shadow · holdout）]
       ↓
[採用 GO/NO-GO（T-G6 · 採用ゲート数値等）]
       ↓
（現在）§4 の運用昇格フローを通して本番へ反映
```

### 2.1 開発中に直接進めてよいこと

1. **コード・テスト・型**の変更（`uv run task quality:backend` 等）
2. **開発用 TOML / フラグ**での BT · shadow 比較（Gate 合議・層 A 週次を待たない）
3. **Phase T オプション**（sealed_2026Q3 · Release C）— 能動レーン完走後は **任意**。**正式 T-G6 は waived**（[`v39_u2_lanes_waived_20260609.md`](../analysis/evidence/v39_u2_lanes_waived_20260609.md)）
4. **未反映実装**（zone_filter · Firm α · Decision Shadow 等）の研究レーン検証
5. **Web UI / API** の開発環境での検証（本番反映時は Operator 試用観察 · forward 目視が必要）
6. **ドキュメント**（spec / guide / overview）の実装同期

### 2.2 本番運用再開後に必須とすること（2026-06-21 再有効化）

| 手順                                     | 旧ドキュメント上の名称  | 本番運用での扱い                                               |
| ---------------------------------------- | ----------------------- | -------------------------------------------------------------- |
| 週次 P0-A 全鎖                           | 新週到達後の必須ゲート  | **必須** — **w38 まで完走** · 次 **2026w39**（週末データ待ち） |
| Doctrine 層 A forward                    | W1–W4 週次本番 + Shadow | **必須** — Gate 正式カウント                                   |
| Gate 1〜4 正式合議                       | 本番 TOML 反映の前提    | **必須** — 段階反映                                            |
| 日次 forward 週プローブ                  | DB 到着監視（運用目的） | **推奨** — 新週待ち                                            |
| Release B 手動購入ログ                   | 実開催日の実験運用      | **必須** — Y4 計画に従う                                       |
| AUD-26 等の本番観察                      | 試用 GO 後 1〜2 週監視  | **必須** — 戦術 v3                                             |
| NAS / 本番 `artifacts/models` 同期       | 別ホスト本番整合        | **必須** — P0 鎖完走時                                         |
| `results-history` §6 週次追記            | P0 完走の節目要約       | **P0 完走時必須**                                              |
| shrink / `recommended_action` 運用ゲート | 週次停止判定            | **必須** — operations §4                                       |

### 2.3 引き続き有効な規律

以下は本番運用の有無にかかわらず維持する。

1. **データリーク防止** — [`feature-selection-protocol.md`](../spec/feature-selection-protocol.md) · Layer1 純粋契約
2. **採用ゲート数値** — BT / holdout での ROI · DD · n_bets（[`strategy-and-roadmap.md`](strategy-and-roadmap.md)）
3. **品質サイクル** — [`quality-cycle.mdc`](../../.cursor/rules/quality-cycle.mdc)
4. **機密情報** — `.env` · コミット禁止（[`security.mdc`](../../.cursor/rules/security.mdc)）
5. **Phase T 禁止** — holdout 適応チューニング · c8 本番候補扱い · 緊急本番載せ替え（[`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)）

---

## 3. ドキュメントの読み替え

本番運用前提で書かれた節は、**手順の保管庫**として残し、**現行の開発キュー**は次を正本とする。

| 読みたいこと         | 正本（開発モード）                                                                                                                                                                                                    |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| いま何を進めるか     | [`execution-backlog.md`](execution-backlog.md) 冒頭 · 本書 §2                                                                                                                                                         |
| 中長期方針           | [`strategy-and-roadmap.md`](strategy-and-roadmap.md)                                                                                                                                                                  |
| Phase T 手順         | [`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md) · [`phase_t_strong_l1_rebuild_checklist.md`](../analysis/checklists/phase_t_strong_l1_rebuild_checklist.md) |
| 週次運用             | [`operations-guide.md`](operations-guide.md) — **現在有効**                                                                                                                                                           |
| Doctrine Gate / 層 A | [`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md) — **§0.0 保留** · 本文は参照用                                                                         |
| 過去の運用記録       | `docs/analysis/evidence/` · [`results-history.md`](../history/results-history.md) §6 — **履歴**                                                                                                                       |

### 3.1 用語の読み替え（一覧）

| ドキュメント上の表現               | 開発モードでの意味                                                                                                                |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 「今週の優先タスク」               | 開発キュー（運用週次ではない）                                                                                                    |
| 「DB 待ち」                        | その検証に週データが要るときだけ待つ                                                                                              |
| 「層 A forward PASS」              | 本番採用条件として週次確認                                                                                                        |
| 「本番 TOML 未反映」               | 開発用設定で BT 検証可能                                                                                                          |
| 「Release B 手動購入ログ運用待ち」 | 本番運用として記録                                                                                                                |
| 「Gate 1 セッション B」            | **2026-06-23 実施 · 延期可決** — [minutes](../analysis/evidence/doctrine_integration_gate1_session_b_council_minutes_20260623.md) |
| 「conditional_active」             | **履歴用語** — 能動レーンは **active_lane_closed**（2026-06-09）                                                                  |

---

## 4. 本番運用を再開するとき

1. 本書の **§1 現状** を「本番運用あり」に更新する（日付を明記）
2. [`strategy-and-roadmap.md`](strategy-and-roadmap.md) · [`execution-backlog.md`](execution-backlog.md) の開発モード注記を同期解除する
3. [`operations-guide.md`](operations-guide.md) §3 を **必須ゲート**として再有効化する
4. [`doctrine-integration-checklist.md`](../history/plans/doctrine-integration/doctrine-integration-checklist.md) §0.0 保留を解除し、層 A / Gate の未消化項目を再開する
5. `forward_week_probe_latest.json` · P0-B.1 プレースホルダ週を現行 ISO 週に合わせる
6. [`docs-sync.md`](docs-sync.md) トリガー表どおり、P0 完走 · prod GO 時に §6 · evidence を追記する

---

## 5. 開発優先キュー（2026-06-20 改定 · post council）

| 優先   | 内容                                                                                                     | 種別                                                                                                                                                                               |
| ------ | -------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **P0** | **v42 X1 — AUD-30** ライブ週次ガードレール削除                                                           | ✅ **closed** — [closure](../analysis/evidence/aud30_live_guardrail_removal_closure_20260620.md)                                                                                   |
| **P1** | **v42 X4 — CAL-01** 校正 shadow                                                                          | ✅ **closed** — [closure](../analysis/evidence/exp_cal01_shadow_ablation_closure_20260620.md)                                                                                      |
| **P2** | **v42 X5 — G-YEAR pilot**（H-GYEAR-01）                                                                  | ✅ **closed** — pilot_abort — [closure](../analysis/evidence/stage1_gyear_pilot_closure_20260620.md)                                                                               |
| **—**  | **preset trial_presets** — 月次保守観測（v42 X2）                                                        | **maintenance** — P3 R1–R6 **closed** — [P3 closure](../analysis/evidence/stage1_preset_p3_lane_closure_20260620.md) · round 7 以降月次 · 本番 TOML 禁止                           |
| **—**  | **Stage1 標準 psych_v1 採用（PSY-V1）**                                                                  | **closed** — [PSY-V1-4](../analysis/evidence/stage1_psy_v1_4_adoption_review_20260620.md) · [横断同期](../analysis/evidence/doc_cross_sync_post_psy_v1_preset_closure_20260620.md) |
| **—**  | **Stage1 L4 Tier S 追求（L4-WF / L3）**                                                                  | **closed** — レベル 6 一時停止 — [横断同期](../analysis/evidence/doc_cross_sync_post_l4_tier_s_pause_psych_v1_lane_20260618.md)                                                    |
| **P2** | **外部レビュー保守** — 09 §F P2 · [`p2_fix_plan_20260612.md`](../analysis/plans/p2_fix_plan_20260612.md) | ✅ **2026-06-13 完走** — [`p2_closure_report_20260613.md`](../analysis/evidence/p2_closure_report_20260613.md)                                                                     |
| **—**  | **v41 W1** — M-10 Meta スコアコード分離（案 A）                                                          | ✅ **2026-06-13** — [evidence](../analysis/evidence/m10_meta_ev_separation_20260613.md)                                                                                            |
| **—**  | **v41 傘計画**                                                                                           | **closed** — [closure](../analysis/evidence/v41_quarterly_plan_closure_20260620.md) · W5 waived · COMBO/FPA は backlog 月次                                                        |
| **P0** | **v42 傘計画**                                                                                           | **closed** — [closure](../analysis/evidence/v42_quarterly_plan_closure_20260620.md) · [plan](../history/plans/quarterly/v42_post_batch_closure_plan_2026q3.md)                     |
| **P0** | **v43 傘計画**                                                                                           | **active** — [plan](../plan/active/v43_maintenance_and_research_plan_2026q3.md) · 月次保守 · P3-4 第3波 **closed**                                                                 |
| **—**  | **Phase T 能動レーン** — show/top3 v2c · T6-proxy · P0 ablation                                          | ✅ **2026-06-09 完走**                                                                                                                                                             |
| **P1** | **研究・記録レーン** — BT · Phase M · OTP-E · P5-1 棚上げ                                                | ✅ **2026-06-09 完走**                                                                                                                                                             |
| **P0** | **外部レビュー Blocker** — B-1〜B-5 · M-6 · M-12                                                         | ✅ **2026-06-12 完走** — [`p0_closure_report_20260612.md`](../analysis/evidence/p0_closure_report_20260612.md)                                                                     |
| **P1** | **外部レビュー Major** — M-13〜M-22                                                                      | ✅ **2026-06-12 完走** — [`p1_closure_report_20260612.md`](../analysis/evidence/p1_closure_report_20260612.md)                                                                     |
| **P1** | 品質サイクル（変更ごと）                                                                                 | 常時                                                                                                                                                                               |
| **P2** | **開発レーン** — 未反映実装 AUD-6〜10 クローズ · 新機能 · UI                                             | ✅ **2026-06-09 完走**                                                                                                                                                             |
| P2     | **心理吸収 #19–#21** · **DEV-1〜4** · DOC 同期                                                           | ✅ **2026-06-09** 完走                                                                                                                                                             |
| **—**  | **正式 T-G6** · sealed_2026Q3 · Release C · R5-final audit                                               | **waived**                                                                                                                                                                         |
| **P0** | **v43 Y4** — 本番再開準備                                                                                | **active** — [plan](../analysis/plans/v43_y4_prod_resume_prep_plan_20260621.md) · [minutes](../analysis/evidence/v43_pending_councils_batch_minutes_20260621.md)                   |
| **P0** | 週次 P0-A · 層 A · Gate 正式 · Release B 実運用                                                          | **必須**（§2.2 解除 · w24–w38 完走 · 次 **w39** 週末データ待ち）                                                                                                                   |

詳細 ID: [`execution-backlog.md`](execution-backlog.md) · 外部レビュー P2: [`p2_fix_plan_20260612.md`](../analysis/plans/p2_fix_plan_20260612.md) · Phase T 履歴: [`v38_phase_t_strong_l1_rebuild.md`](../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)。

---

## 5.1 次四半期開発計画（2026-06-09 起票）

正本: [`v39_quarterly_development_plan_2026q3.md`](../history/plans/quarterly/v39_quarterly_development_plan_2026q3.md) · チェックリスト: [`v39_quarterly_checklist.md`](../history/plans/quarterly/v39_quarterly_checklist.md)

| 子計画 | 内容                                                                                                                              | 状態                                                                                                                                                   |
| ------ | --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **U1** | [`v39_combo87106_shadow_deepening_plan.md`](../history/plans/quarterly/v39_combo87106_shadow_deepening_plan.md) — COMBO 追加 BT   | ✅ **2026-06-09 完走**                                                                                                                                 |
| **U2** | [`v39_data_triggered_optional_lanes_plan.md`](../history/plans/quarterly/v39_data_triggered_optional_lanes_plan.md) — OOF / Q3 DB | **waived**（[evidence](../analysis/evidence/v39_u2_lanes_waived_20260609.md)）                                                                         |
| **U3** | 四半期レビュー（本計画 §4）                                                                                                       | ✅ **2026-06-09 完走** — [minutes](../analysis/evidence/v39_u3_quarterly_review_council_minutes_20260609.md)                                           |
| **U4** | Phase T プリセットラインアップ再設計 · CB monitor_only                                                                            | ✅ **2026-06-11 完走** — [U4 closure](../analysis/evidence/phase_t_u4_lane_closure_20260611.md) · 開発反映済                                           |
| **—**  | Stage1 deploy 是正探索（FPA006〜014 · PG-1〜9）                                                                                   | ✅ **2026-06-15 exploration_lane_closed** — [closure](../analysis/evidence/stage1_deploy_remediation_lane_closure_20260615.md) · shadow pilot **継続** |

**本番 TOML 自動反映なし** — 開発 Shadow · evidence · API/UI 開発反映のみ。

---

## 5.2 次四半期開発計画（2026-06-12 改定 · post 外部レビュー）

正本: [`v40_post_external_review_plan_2026q4.md`](../history/plans/quarterly/v40_post_external_review_plan_2026q4.md) · 合議: [`v40_quarterly_plan_council_minutes_20260612.md`](../analysis/evidence/v40_quarterly_plan_council_minutes_20260612.md)

| 子計画 | 内容                                                                                          | 状態                                                                                                              |
| ------ | --------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| **V1** | 外部レビュー P2 修正 — [`p2_fix_plan_20260612.md`](../analysis/plans/p2_fix_plan_20260612.md) | ✅ **2026-06-13 完走** — [`p2_closure_report_20260613.md`](../analysis/evidence/p2_closure_report_20260613.md)    |
| **V2** | COMBO-87106 継続観察                                                                          | ✅ **round 3 2026-06-12** — [observation](../analysis/evidence/combo87106_observation_20260612.md) · 定期観察継続 |
| **V3** | データ待ち optional レーン（U2 継承）                                                         | **任意**                                                                                                          |
| **V4** | 本番再開準備                                                                                  | **保留**（別合議まで）                                                                                            |

**Status**: v40 傘計画 **closed**（2026-06-13 v41 引き継ぎ）。

---

## 5.3 次四半期開発計画（2026-06-13 改定 · v41 · 2026-06-20 closed）

正本: [`v41_guide_gaps_and_m10_plan_2026q2.md`](../history/plans/quarterly/v41_guide_gaps_and_m10_plan_2026q2.md) · 合議: [`v41_quarterly_plan_council_minutes_20260613.md`](../analysis/evidence/v41_quarterly_plan_council_minutes_20260613.md) · クローズ: [`v41_quarterly_plan_closure_20260620.md`](../analysis/evidence/v41_quarterly_plan_closure_20260620.md)

| 子計画 | 内容                            | 状態                                                                                         |
| ------ | ------------------------------- | -------------------------------------------------------------------------------------------- |
| **W1** | M-10 Meta スコアコード分離      | ✅ **2026-06-13 完走** — [evidence](../analysis/evidence/m10_meta_ev_separation_20260613.md) |
| **W2** | 指南書ギャップ — DSR/PBSR · CLV | ✅ **2026-06-13 完走**                                                                       |
| **W3** | COMBO-87106 継続観察            | ✅ **round 4** — backlog **月次継続**                                                        |
| **W4** | FPA 定期性能監視                | ✅ **2026-06-13 再生成完走** — backlog **月次継続**                                          |
| **W5** | 封印窓 · PNG 図表               | **waived** — PNG 完走 · 本番再開後も免除を維持                                               |
| **W6** | 本番再開準備                    | **保留**                                                                                     |

**Status**: v41 傘計画 **closed**（2026-06-20）。次の四半期傘計画は **起票なし**。

---

## 5.4 Stage1 標準 psych_v1 採用（2026-06-18 起票 · 2026-06-20 closed）

正本: [`stage1_standard_psych_v1_adoption_plan_20260618.md`](../analysis/plans/stage1_standard_psych_v1_adoption_plan_20260618.md) · 出口: [`stage1_psy_v1_4_adoption_review_20260620.md`](../analysis/evidence/stage1_psy_v1_4_adoption_review_20260620.md)

| WP           | 内容                    | 状態                     |
| ------------ | ----------------------- | ------------------------ |
| **PSY-V1-0** | 起票 · WP-0 BT 取り込み | ✅ **2026-06-18 可決**   |
| **PSY-V1-1** | ベースライン横並び      | ✅ **closed**            |
| **PSY-V1-2** | 標準深掘り              | ✅ **closed**            |
| **PSY-V1-3** | 3 枠方針固定            | ✅ **closed**            |
| **PSY-V1-4** | 採用判定 · shadow 更新  | ✅ **closed — 現行維持** |
| **PSY-V1-5** | レベル 4 起票可否       | ✅ **closed — 起票保留** |

**Status**: PSY-V1 **closed**（2026-06-20）。参戦目標は **preset trial** へ引き継ぎ。本番 TOML 自動反映なし。

---

## 5.5 preset 試験スロット（2026-06-20 · P3 closed · maintenance）

正本: [`stage1_preset_trial_manifest.json`](../artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json) · P3 クローズ: [`stage1_preset_p3_lane_closure_20260620.md`](../analysis/evidence/stage1_preset_p3_lane_closure_20260620.md)

| 項目               | 状態                                                                                                                                                                                                                                                                                              |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P1/P2/P3 初回検証  | ✅ **closed** — R1–R6 PASS — [P3 closure](../analysis/evidence/stage1_preset_p3_lane_closure_20260620.md)                                                                                                                                                                                         |
| preset 設計 plan   | ✅ **closed** — [plan](../analysis/plans/stage1_preset_design_and_execution_layers_20260620.md)                                                                                                                                                                                                   |
| Frontend UI        | ✅ **closed** — [UI 設計](../analysis/evidence/stage1_preset_frontend_ui_design_20260620.md)                                                                                                                                                                                                      |
| trial_presets 観測 | **maintenance_observation** — round 9 以降 · **毎月第1月曜**（正本 [`execution-backlog.md`](execution-backlog.md)）                                                                                                                                                                               |
| 本番 3 枠          | **凍結（差替なし）** — standard（U0 積極）/ focus / defensive · [COMP-P1](../analysis/evidence/stage1_comp_p1_council_minutes_20260621.md) · [COMP-P2](../analysis/evidence/stage1_comp_p2_council_minutes_20260622.md) 可決：採用候補 0 · 名称・個数 **変更なし**                                |
| COMP-P1 探索       | ✅ **closed** — 2026-06-21 — [plan](../analysis/plans/stage1_post_standard_complementary_preset_discovery_plan_20260621.md) · [minutes](../analysis/evidence/stage1_comp_p1_council_minutes_20260621.md) · 生存 0                                                                                 |
| COMP-P2 探索       | ✅ **closed** — 2026-06-22 — [plan](../analysis/plans/stage1_comp_p2_at03_layer3_independent_plan_20260621.md) · [minutes](../analysis/evidence/stage1_comp_p2_council_minutes_20260622.md) · [closure](../analysis/evidence/stage1_comp_p2_lane_closure_20260622.md) · 生存 0 · 別券種差替見送り |
| Tier S レベル 4    | **保留** — PSY-V1-5 再開条件 2/3 未了                                                                                                                                                                                                                                                             |

**Status**: P3 初回検証 **closed** · 月次保守観測 **継続** · COMP-P1 **closed** · COMP-P2 **closed**。本番 TOML 自動反映なし。

---

## 5.6 次四半期開発計画（2026-06-20 改定 · v42 · post council）

正本: [`v42_post_batch_closure_plan_2026q3.md`](../history/plans/quarterly/v42_post_batch_closure_plan_2026q3.md) · 合議: [`v42_quarterly_plan_council_minutes_20260620.md`](../analysis/evidence/v42_quarterly_plan_council_minutes_20260620.md) · クローズ: [`v42_quarterly_plan_closure_20260620.md`](../analysis/evidence/v42_quarterly_plan_closure_20260620.md)

| 子計画 | 内容                          | 状態                                                                                                                                  |
| ------ | ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| **X1** | AUD-30 ライブガードレール削除 | ✅ **closed** — [closure](../analysis/evidence/aud30_live_guardrail_removal_closure_20260620.md)                                      |
| **X2** | preset trial round 7+         | ✅ round 8 — [evidence](../analysis/evidence/stage1_preset_trial_observation_20260620_round8.md)                                      |
| **X3** | COMBO / FPA / deploy 月次     | ✅ **2026-06 batch** — [evidence](../analysis/evidence/v42_x3_monthly_maintenance_batch_20260620.md) · COMBO R5 blocked · FPA skipped |
| **X4** | CAL-01 校正 shadow            | ✅ **closed** — [closure](../analysis/evidence/exp_cal01_shadow_ablation_closure_20260620.md)                                         |
| **X5** | G-YEAR pilot（H-GYEAR-01）    | ✅ **closed** — pilot_abort — [closure](../analysis/evidence/stage1_gyear_pilot_closure_20260620.md)                                  |
| **X6** | 本番再開準備                  | **closed** — 2026-06-21 再開 · v43 Y4 へ移行                                                                                          |

**Status**: v42 傘計画 **closed**（2026-06-20）。次の四半期傘計画は **v43 active**。

---

## 5.7 次四半期開発計画（2026-06-20 改定 · v43 · post v42 closure）

正本: [`v43_maintenance_and_research_plan_2026q3.md`](../plan/active/v43_maintenance_and_research_plan_2026q3.md) · v42 クローズ: [`v42_quarterly_plan_closure_20260620.md`](../analysis/evidence/v42_quarterly_plan_closure_20260620.md)

| 子計画 | 内容                                      | 状態                                                                                                                                                                             |
| ------ | ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Y1** | 月次保守（preset · COMBO · FPA · deploy） | ⏳ **継続** — 2026-09-07 定例は 2026-09-25 遅れ回収 · 次回 **2026-10-05** — [batch](../analysis/evidence/v43_y1_monthly_maintenance_batch_20260925.md) · R13 **REVIEW_REQUIRED** |
| **Y2** | P3-4 第3波                                | **closed** — [closure](../analysis/evidence/p3_4_wave3_lane_closure_20260621.md)                                                                                                 |
| **Y3** | paper benchmark（任意）                   | 起票済み evidence 参照                                                                                                                                                           |
| **Y4** | 本番運用                                  | **active** — 2026-06-21 再開 · P0-A は w38 まで完走 — [plan](../analysis/plans/v43_y4_prod_resume_prep_plan_20260621.md)                                                         |

**Status**: v43 傘計画 **active**（2026-06-20 v42 引き継ぎ）。Tier S full L4 200+ trial は **起票しない**。

---

## 6. 関連正本の同期義務

開発姿勢（本番運用の有無）を変えたときは、最低限次を同時更新する。

- 本書
- [`strategy-and-roadmap.md`](strategy-and-roadmap.md)
- [`execution-backlog.md`](execution-backlog.md)
- [`operations-guide.md`](operations-guide.md) §1
- [`docs/README.md`](../README.md)
- [`docs/overview/10-safety-limits-and-roadmap.md`](../overview/10-safety-limits-and-roadmap.md)
- [`docs/plan/README.md`](../../docs/plan/README.md)
- [`.cursor/rules/docs-sync.mdc`](../../.cursor/rules/docs-sync.mdc)

トリガー定義: [`docs-sync.md`](docs-sync.md) §2「開発姿勢の変更」。
