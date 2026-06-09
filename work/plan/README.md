# Vanguard Doctrine Integration — 計画書一式

本ディレクトリは [`work/materials/`](../materials/) 配下の Vanguard 思想書（Doctrine 全 5 巻 + 補巻 Vol.VI 資金編）を、現行 Vanguard システム（`docs/spec/` 正本仕様・`src/vanguard/` 実装・`frontend/` UI）へ段階的に統合するための計画文書群である。

**開発姿勢（2026-06-09）**: **本番運用なし**。本書群の **層 A forward · Gate 1–4 · 週次 P0-A** は **本番再開まで保留**する。開発の正本は [`development-posture.md`](../../docs/guide/development-posture.md) · **v39 次四半期計画起票済**（[`v39_quarterly_development_plan_2026q3.md`](./v39_quarterly_development_plan_2026q3.md)）。checklist / runbook / roadmap の Gate 節は **参照用の保管庫**として残す。

**直近改訂（2026-06-09 v39 計画起票）**: **U1** COMBO 深掘り · **U2** データ待ちオプション · **U3** 四半期レビュー — [`v39_quarterly_development_plan_2026q3.md`](./v39_quarterly_development_plan_2026q3.md) · [`v39_combo87106_shadow_deepening_plan.md`](./v39_combo87106_shadow_deepening_plan.md) · [`v39_data_triggered_optional_lanes_plan.md`](./v39_data_triggered_optional_lanes_plan.md) · [`v39_quarterly_checklist.md`](./v39_quarterly_checklist.md)

**直近改訂（2026-06-09 横断 doc 同期）**: 計画キュー完走後の読み方統一 — [`doc_cross_sync_post_closure_20260609.md`](../../docs/analysis/evidence/doc_cross_sync_post_closure_20260609.md) · `development-posture` §5.1 · `execution-backlog` 次アクション節。

**直近改訂（2026-06-08 戦術 v3 Operator 本番試用）**: **AUD-12** · **AUD-26 観察再開** — [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../docs/analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · `results-history` §6.44 · [`execution-backlog.md`](../../docs/guide/execution-backlog.md) AUD-26。

**直近改訂（2026-06-09 Phase T 能動レーン完走）**: **正式 T-G6 不要** — proxy + P0 で **active_lane_closed** — [`phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md`](../../docs/analysis/evidence/phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md) · **AUD-29**。

**直近改訂（2026-06-05 最短リリース方針）**: **Phase R administrative NG close** · R5-final **deferred** — [`phase_r_r6_closure_minutes_20260605.md`](../../docs/analysis/evidence/phase_r_r6_closure_minutes_20260605.md) · **AUD-28 closed**。**v38 Phase T conditional_active** — Release A/B/C · 最短 **Release B** — [`v38_phase_t_strong_l1_rebuild.md`](./v38_phase_t_strong_l1_rebuild.md) · **AUD-29**。

**直近改訂（2026-06-05 Phase Q クローズ · Phase R 起票）**: **v36 Phase Q** — Q1–Q7 完走 · **G-Q6/Q7 NO-GO · `phase_q_closed_no_go`** — [`phase_q_q7_no_go_closure_20260605.md`](../../docs/analysis/evidence/phase_q_q7_no_go_closure_20260605.md) · 全体 [`phase_q_full_report_20260605.md`](../../docs/analysis/evidence/phase_q_full_report_20260605.md)。

**直近改訂（2026-06-05 Phase Q Q1/Q2 完走）**: **v36 Phase Q** — Q1 計測基盤 · Q2 L1 校正（G-Q2 PASS · `c8`）完走 · **Q3 着手可** — [`v36_phase_q_execution_remediation.md`](./v36_phase_q_execution_remediation.md) · [`v36_phase_q_checklist.md`](./v36_phase_q_checklist.md) · Q1 [`phase_q_q1_skip_metrics_20260604.md`](../../docs/analysis/evidence/phase_q_q1_skip_metrics_20260604.md) · Q2 [`phase_q_q2_calibration_20260604.md`](../../docs/analysis/evidence/phase_q_q2_calibration_20260604.md) · backlog **AUD-27**。

**直近改訂（2026-06-04 Phase Q 起票）**: **v36 Phase Q** 執行スタック再校正 — pro_preset_quint 長期 BT を正本に L1 校正 · L3–L4 · 封印検証を統合 — [`phase_q_q0_kickoff_20260604.md`](../../docs/analysis/evidence/phase_q_q0_kickoff_20260604.md) · [`phase_q_q0_consensus_20260604.md`](../../docs/analysis/evidence/phase_q_q0_consensus_20260604.md)。

**直近改訂（2026-06-04 ドキュメント全同期）**: **AUD-11** P17 legacy UI 削除 · **戦術 v3 O2 フォロー M6** 完走 — [`doctrine_integration_P17_legacy_ui_removal_20260604.md`](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md) · [`tactic_preset_v3_o2_followup_20260604.md`](../../docs/analysis/evidence/tactic_preset_v3_o2_followup_20260604.md) · `results-history` §6.33–§6.34 · [`execution-backlog.md`](../../docs/guide/execution-backlog.md)。

**直近改訂（2026-06-04 計画書同期 · PLAY 廃止残務）**: v31 Phase E/I/production mapping を evidence 同期 · 逆順馬単 Phase R を PRO 単一 vessel に整理 · [`play_mode_removal_20260604.md`](../../docs/analysis/evidence/play_mode_removal_20260604.md) 残務完走（monitor スクリプト · 統計分離テスト正本）。

**直近改訂（2026-06-04 PLAY モード廃止）**: 製品は **PRO 単一 vessel**（`/pro` のみ · `/play` → 301）。証跡: [`play_mode_removal_20260604.md`](../../docs/analysis/evidence/play_mode_removal_20260604.md)。

**直近改訂（2026-06-04 逆順馬単サテライト Phase R）**: 全体計画 [`reverse-exacta-satellite-plan.md`](./reverse-exacta-satellite-plan.md) · 実装設計 [`reverse-exacta-satellite-design.md`](./reverse-exacta-satellite-design.md) · BT 計画 [`reverse-exacta-satellite-backtest-plan.md`](./reverse-exacta-satellite-backtest-plan.md) · チェックリスト [`reverse-exacta-satellite-checklist.md`](./reverse-exacta-satellite-checklist.md) — **R0 設計凍結 · BT/実装未着手**。

**直近改訂（2026-06-03 戦術 v3 O3）**: O1–O3 完了 · **Operator 本番試用 GO（2026-06-08）** · AUD-12 / AUD-26 — [`tactic-preset-v3-design-plan.md`](./tactic-preset-v3-design-plan.md) · [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../docs/analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · **O2 フォロー M6**（2026-06-04）— [`tactic_preset_v3_o2_followup_20260604.md`](../../docs/analysis/evidence/tactic_preset_v3_o2_followup_20260604.md)。

**直近改訂（2026-06-03 実装監査反映）**: 未完了・本番未反映キューを [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) **§0.2** · [`execution-backlog.md`](../../docs/guide/execution-backlog.md) §未完了キュー · [`strategy-and-roadmap.md`](../../docs/guide/strategy-and-roadmap.md) 残タスクへ転記。監査正本: [`plan_implementation_audit_20260603.md`](../review/plan_implementation_audit_20260603.md)。

**直近改訂（2026-06-03 Phase N 分岐）**: Phase I I0–I5 **完走** · D6 ROI 87.9% **ゲート NG** → [`v35_phase_n_strategy_layer_remediation.md`](./v35_phase_n_strategy_layer_remediation.md) **N0–N4 完走 · NG クローズ** · E5 再開不可。v31 系: E → F → G → I → **N** · J3 → K → L → M（並行）。

**直近改訂（2026-06-02 C#25 prod GO）**: **BetTypeSpec 案 C** — spec 転記 + **`bet_type_spec.py` 実装** + 層 B replay PASS + **NAS prod 反映完了**。証跡: [prod go](../../docs/analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) · Plan §5.1.6 · checklist §4.29。

**直近改訂（2026-06-01 plan.md v2.8 / Vol.III §08 同期）**: Doctrine Vol.III **§08「八券種の掛け金設計」**を本書に同期。**§3.1 受容地図 #21**（八券種の掛け金設計・暗黙知）を新規追加。**§5.1.5** 新設（Kelly / MILP / TacticProfile との対応表）。**§6.3** に「1 レース 2〜3 券種に絞れ」誤読防止を追記。**§11.4** に掛け金設計 / 回収密度 / 券種数副産物 / EV-Stake 分離 4 用語を追加。**実装側コードは変更なし**（doctrine 後追い文書化）。

**直近の改訂（2026-06-01 OTP 運用締め）**: オッズ時点パイプライン **段階 C・D2・D3 完了**（本番 Meta live は τ 列入り）。**段階 E Sprint 3 完了・本番 No-Go**。P0 `2026w22` / Doctrine W1 `2026w23` は DB 0 行で保留。正本: [`odds-time-pipeline-design.md`](../../docs/spec/odds-time-pipeline-design.md) · [`execution-backlog.md`](../../docs/guide/execution-backlog.md) · 証跡: [`otp_ops_recommended_sequence_20260601.md`](../../docs/analysis/evidence/otp_ops_recommended_sequence_20260601.md)

**直近改訂（2026-05-29 マルチユーザー本番切替）**: Phase 0 Gate 0 PASS · Phase 5 **条件付き GO**（CF Access 廃止・Google OAuth 正本）。総合レビュー PASS — [`comprehensive_review_repo_head_20260529.md`](../../docs/analysis/evidence/comprehensive_review_repo_head_20260529.md)。証跡: [`multi_user_auto_predict_phase5_cutover_20260529.md`](../../docs/analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md)

**直近の改訂（2026-05-28 P13 UI ダッシュボード統合）**: P13 思想整合（`V2DoctrineAlignmentPanel`）を `/pro` および Dev `/dev/pro` に統合。専用ルート `/pro/doctrine` を廃止（旧 URL はリダイレクト）。証跡: [`doctrine_integration_P13_dashboard_integration_20260528.md`](../../docs/analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md) · [`webui-guide.md`](../../docs/spec/webui-guide.md) §9.12.7

**直近改訂（2026-06-08 w23 週次・層 A W1 完走）**: checklist §0.1・§0.2 · `execution-backlog` P0-B.1 → **2026w24** · `strategy-and-roadmap` 現在地を同期。**W1=2026w23 層 A 本実行完走**（Gate 1 1/2 週）· P17 Stage 5 **4b 完走** · C25-GO-2 forward 完走 · AUD-5 自動予測クローズ · Phase T Release B live micro readiness PASS。正本: [`doctrine_integration_gate1_forward_20260608.md`](../../docs/analysis/evidence/doctrine_integration_gate1_forward_20260608.md) · [`results-history.md`](../../docs/history/results-history.md) §6.43–§6.44。

**前回改訂（2026-05-30 戦術プリセット再設計 v2 完了）**: [`tactic-preset-redesign-design.md`](./tactic-preset-redesign-design.md) **v2.1** — `TacticProfile` 正本 + 戦術選抜 + 賭け金ポリシー。**分散からカバー通過を切離**。Phase 1a–2c 完了・Gate 2 **条件付き GO（staging）**。計画: [`tactic-preset-redesign-plan.md`](./tactic-preset-redesign-plan.md) · 証跡: [`tactic_preset_redesign_oof_20260530.md`](../../docs/analysis/evidence/tactic_preset_redesign_oof_20260530.md)

**前回改訂（2026-05-28 マルチユーザー + 自動予測）**: [`multi-user-auto-predict-plan.md`](./multi-user-auto-predict-plan.md) / [`multi-user-auto-predict-design.md`](./multi-user-auto-predict-design.md) を起票。Google OAuth・ユーザー台帳・per-user 予算・PRO 自動予測（標準固定）・CF Access 廃止を Phase 0–5 で計画。

**前回改訂（2026-05-27 P3 Prod GO 追補）**: checklist §0.1・§4.17g・正本 prod TOML を同期。**本番 prod TOML に doctrine 反映済みは P1（⅛ Kelly）+ P3（kl_filter）**。P6 race_type filter / P5 decision threshold / P4 Firm α は Shadow または既定 OFF。P17 Stage 4 リリース済・Stage 5 観察中。Gate 1–3 **正式**判定は層 A forward（w23+）待ち。P5 / P8 / P11 **着手判定合議**は P3 Prod GO 充足済（G2-P3-4）。

**前回改訂（2026-05-26 同日内追補・plan.md v2.6 / Doctrine Vol.III §07 / Vol.IV §07 拡張 / Vol.VI §06–§08 拡張 の同期統合）**: Doctrine 4 件の改訂を本書に同期した。**本期は実装非破壊**を維持し、新規実装が必要な要件は次クォーター四半期合議に持ち越す判断を採用した。

- **§3.1 受容地図に #19 戦術プリセット・#20 ユーザー裁量心理の吸収装置 を追加**（18 → 20 項目）。#19 は PRO mode 既実装の doctrine 後追い文書化、#20 は心理吸収三装置のうち (a) 的中率文脈表示のみ本期着手・(b) 最大連敗事前開示・(c) 裁量枠隔離は持ち越し。
- **§5.13.4 を新設**: `hit_rate_context` 戦術別期待レンジ表・心理的下限 0.15・規律「監視のみで配分自動変更なし」。
- **§5.17.6.5 doctrine 整合表を追記**: 戦術プリセット 4 不変要素（EV ゲート・¼ Kelly・ガードレール・Layer1 純粋契約）が §0.3 不変条件と完全整合することを明示。**2026-06-04**: PLAY モード廃止により PRO 単一 vessel + `pro_race_tactic=gamble` に集約。
- **§8.1 不変条件**: 戦術プリセット 4 不変要素（同型再宣言）・「見送り ≠ 裁量スキップ」の構造的差異を追加。
- **§10 合議事項 #19–#21 を新規追加**: #19 最大連敗事前開示 UI（次クォーター持ち越し）・#20 裁量枠隔離（次クォーター採否決定）・#21 戦術プリセット切替タイミングの doctrine/実装乖離（中間案 (C) 切替頻度監視を初期推奨）。
- **§11.1 同期先**: `methodology-and-metrics.md`・`webui-guide.md`・`optimization-design.md` の 3 件を追加同期対象として登録。

**前版（v2.3）の継続反映**: 既存 `single_race_opt` の過渡期タブー 4 件を受けた **既存 Web UI 全面凍結・P17 Web UI 全面新設計** の方針（Stage 0a–5 / 本期 16 週リリース・統計は新 PRO mode 起点でリセット・Gate 4 通過判定の前提に「P17 リリース完了 + 新統計 forward 観察体制確立」を含める）は継続有効である。加速トラック（A1–A10）は P1〜P15 側の実装・層 B・層 A 短縮を指し、P17 の W1–W16 は短縮しない。

なお同日先行で行った plan.md v2.1（Vol.IV/V 追加 6 新節同期・P16 新設）・v2.2（Vol.VI 統合・8 不変条件・資金統治 4 層スタック・P17 新設）・v2.4（P17 Stage 2 follow-up: 予測履歴・PAT・PLAY 購入分離）・v2.5（戦術 4 択 UI・積極中間プリセット）も継続反映されている。

## 1. 文書構成

| #   | 文書                                                                                                                                                   | 役割                                                                        | 主な利用者                      |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------- | ------------------------------- |
| 1   | [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)                                                                                       | 戦略文書（**v2.8.1**）                                                      | 全員（最初に読む）              |
| 2   | [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md)                                                                                 | 実施手順書（Plan v2.8 同期）                                                | 実装担当（日次）                |
| 3   | [`doctrine-integration-roadmap.md`](./doctrine-integration-roadmap.md)                                                                                 | ロードマップ                                                                | PM / 運用責任者（週次）         |
| 4   | [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md)                                                                             | チェックリスト（**合議事項 24 件**）                                        | Gate 判定者・合議参加者（節目） |
| 5   | [`multi-user-auto-predict-plan.md`](./multi-user-auto-predict-plan.md)                                                                                 | マルチユーザー + 自動予測 実装計画                                          | 実装担当・運用責任者            |
| 6   | [`multi-user-auto-predict-design.md`](./multi-user-auto-predict-design.md)                                                                             | 同上 詳細設計                                                               | 実装担当                        |
| 7   | [`tactic-preset-redesign-plan.md`](./tactic-preset-redesign-plan.md)                                                                                   | 戦術プリセット再設計 v2 実装計画（**完了** — Gate 2 条件付き GO）           | 実装担当・合議                  |
| 8   | [`tactic-preset-redesign-design.md`](./tactic-preset-redesign-design.md)                                                                               | v2 詳細設計（`TacticProfile` + A–D パイプライン）                           | 実装担当                        |
| 8a  | [`tactic-preset-v3-design-plan.md`](./tactic-preset-v3-design-plan.md)                                                                                 | **v3 Phase O0–O3** — 四プリセット · **Operator 本番試用 GO**                | 合議 · 運用担当                 |
| 8b  | [`tactic-preset-v3-design.md`](./tactic-preset-v3-design.md)                                                                                           | v3 詳細設計（Standard+Delta · 積極/勝負分離）                               | 合議 · 実装担当                 |
| 8c  | [`tactic-preset-v3-o1-plan.md`](./tactic-preset-v3-o1-plan.md)                                                                                         | **v3 Phase O1** — 実装完了（O2/Post-O2/O3 済）                              | 実装担当 · AUD-26 観察          |
| 8d  | [`tactic-preset-v3-o2-plan.md`](./tactic-preset-v3-o2-plan.md)                                                                                         | **v3 Phase O2** — OOF 検証完了（Gate O2 NO_GO → Post-O2 再評価）            | 研究担当 · 合議                 |
| 9   | [`doctrine-integration-plan-amendment-4.7-layer-b-plus.md`](./doctrine-integration-plan-amendment-4.7-layer-b-plus.md)                                 | Plan §4.7 改定案（層 B+）                                                   | 合議・Gate 判定者               |
| 10  | [`doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md`](./doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md) | Plan §4.7 / §10 #24 改定案（層 C・`T_preset`）                              | 合議・Gate 判定者               |
| 11  | [`v31_production_mapping_task.md`](./v31_production_mapping_task.md)                                                                                   | v3.1 本番写像 + parity                                                      | 実装担当                        |
| 12  | [`v31_phase_e_pre_race_odds_remediation.md`](./v31_phase_e_pre_race_odds_remediation.md)                                                               | t6 pre-race odds remediation                                                | 実装担当                        |
| 13  | [`v31_phase_f_t6_history_remediation.md`](./v31_phase_f_t6_history_remediation.md)                                                                     | t6 履歴欠損 · Branch B                                                      | 実装担当                        |
| 14  | [`v31_phase_g_t6_native_evaluation.md`](./v31_phase_g_t6_native_evaluation.md)                                                                         | t6-native G1/G2 BT                                                          | 実装担当                        |
| 15  | [`v31_phase_i_layer1_t6_redesign.md`](./v31_phase_i_layer1_t6_redesign.md)                                                                             | Layer1 t6 再設計（**I0–I5 完了 · Phase N へ分岐**）                         | 実装担当                        |
| 20  | [`v35_phase_n_strategy_layer_remediation.md`](./v35_phase_n_strategy_layer_remediation.md)                                                             | 戦略層 remediation（**N0–N4 完走 · NG クローズ**）                          | 研究担当                        |
| 25  | [`v36_phase_q_execution_remediation.md`](./v36_phase_q_execution_remediation.md)                                                                       | **Phase Q** 執行スタック再校正（**Q1–Q7 完走 · NO-GO クローズ**）           | 研究担当 · 実装担当             |
| 26  | [`v36_phase_q_checklist.md`](./v36_phase_q_checklist.md)                                                                                               | Phase Q Gate チェックリスト                                                 | Gate 判定者 · 合議              |
| 27  | [`v37_phase_r_l1_pipeline_rebuild.md`](./v37_phase_r_l1_pipeline_rebuild.md)                                                                           | **Phase R** L1 · t6-native 管線再設計（**R5-final 待ち**）                  | 研究担当 · 実装担当             |
| 28  | [`v37_phase_r_checklist.md`](./v37_phase_r_checklist.md)                                                                                               | Phase R Gate チェックリスト（R0–R5 · R-G1–G5）                              | Gate 判定者 · 合議              |
| 29  | [`v38_phase_t_strong_l1_rebuild.md`](./v38_phase_t_strong_l1_rebuild.md)                                                                               | **Phase T** Strong L1 再設計（**active_lane_closed** · 2026-06-09）         | 研究担当 · 履歴参照           |
| 30  | [`phase_t_strong_l1_rebuild_checklist.md`](../../docs/analysis/checklists/phase_t_strong_l1_rebuild_checklist.md)                                      | Phase T Gate チェックリスト（T0–T6 · T-G0–G6）                              | Gate 判定者 · 合議              |
| 31  | [`v39_quarterly_development_plan_2026q3.md`](./v39_quarterly_development_plan_2026q3.md)                                                               | **v39 次四半期開発** 傘計画（**proposed** · U1/U2/U3）                      | 全員 · **開発主軸（2026 Q3）**  |
| 32  | [`v39_combo87106_shadow_deepening_plan.md`](./v39_combo87106_shadow_deepening_plan.md)                                                                 | **U1** COMBO-87106 開発 Shadow 深掘り BT（**即時着手可**）                  | 研究担当                        |
| 33  | [`v39_data_triggered_optional_lanes_plan.md`](./v39_data_triggered_optional_lanes_plan.md)                                                             | **U2** 6月 OOF · sealed_2026Q3 オプション（**データ待ち**）                 | 研究担当                        |
| 34  | [`v39_quarterly_checklist.md`](./v39_quarterly_checklist.md)                                                                                           | v39 U1–U3 チェックリスト                                                    | 実装担当 · 合議                 |
| 16  | [`v31_phase_j3_bet_type_native_ev.md`](./v31_phase_j3_bet_type_native_ev.md)                                                                           | 券種別 native EV 診断（**完了**）                                           | 研究担当                        |
| 17  | [`v32_phase_k_prototype_shadow_diagnostic.md`](./v32_phase_k_prototype_shadow_diagnostic.md)                                                           | prototype shadow 診断（**完了**）                                           | 研究担当                        |
| 18  | [`v33_phase_l_shadow_run_design.md`](./v33_phase_l_shadow_run_design.md)                                                                               | production-like shadow design（**凍結**）                                   | 研究担当                        |
| 19  | [`v34_phase_m_shadow_run_execution_design.md`](./v34_phase_m_shadow_run_execution_design.md)                                                           | shadow run 実行設計（**日次観測継続**）                                     | 研究担当                        |
| 21  | [`reverse-exacta-satellite-plan.md`](./reverse-exacta-satellite-plan.md)                                                                               | **逆順馬単サテライト**全体計画（**R0 設計凍結** · Phase R L1 とは別レーン） | 研究担当 · 実装担当             |
| 22  | [`reverse-exacta-satellite-design.md`](./reverse-exacta-satellite-design.md)                                                                           | 同上 実装設計（Phase A/B · ゲート · API）                                   | 実装担当                        |
| 23  | [`reverse-exacta-satellite-backtest-plan.md`](./reverse-exacta-satellite-backtest-plan.md)                                                             | 同上 R0–R2 オフライン BT 計画                                               | 研究担当                        |
| 24  | [`reverse-exacta-satellite-checklist.md`](./reverse-exacta-satellite-checklist.md)                                                                     | 同上 Gate R チェックリスト                                                  | Gate 判定者                     |

## 2. 文書間の責務分担

```text
   plan.md           runbook.md         roadmap.md          checklist.md
  ┌──────┐          ┌─────────┐        ┌──────────┐        ┌─────────────┐
  │ Why  │  ──→  │  How   │  ──→  │  When  │  ──→  │  Did we?   │
  │ What │          │ (steps) │        │ (calendar)│        │ (gates)     │
  └──────┘          └─────────┘        └──────────┘        └─────────────┘
   思想               手順               時間              判定証跡
```

- `plan.md` は **なぜ何を採るのか**を記す（戦略・受容地図・和解パターン）。
- `runbook.md` は **どう実装するのか**を記す（手順・コマンド・差分・完了基準）。
- `roadmap.md` は **いつ動かすのか**を記す（カレンダー・依存・Gate 配置）。
- `checklist.md` は **何を確認したのか**を記す（Gate 通過証跡・合議結果・正本同期）。

## 3. 読み順（初見の場合）

1. `plan.md` §0〜§4 を読む（30 分）。思想と Vanguard の対応を把握する（**§0.3 不変条件 8 原則・§3.0 受容地図の前提（階層・3 制約・DD 4 視点・資金統治 4 層）を必ず読む**）。
2. `plan.md` §5（P1〜P17）と `plan.md` §7（16 週ロードマップ）を流し読み（30 分）。
3. 担当する Phase Pn について `runbook.md` 該当節を熟読（15 分）。**着手前は必ず `runbook.md` §0.6 3 制約 PASS セルフチェック + §0.7.1 資金統治 4 層スタック設計契約を確認する**。
4. `roadmap.md` で今週の自分の位置と前後の依存を確認（10 分）。
5. 着手前に `checklist.md` の事前条件を確認、完了時に事後条件にチェックを入れる。

なお、**P17 Web UI 全面新設計の担当者**は `docs/spec/webui-guide.md` v3.0 Stable と `frontend/src/app/(operator)/`（URL **`/` 根**）の正本運用を参照する。Stage 2 並走期の `frontend/src/app/v2/` は Stage 4 で `(operator)/` に昇格済みである。**2026-06-04**: PLAY モード廃止 — [`play_mode_removal_20260604.md`](../../docs/analysis/evidence/play_mode_removal_20260604.md)。Frontend 専属 / バックエンド専属の責任範囲を `plan.md` §5.17 と `roadmap.md` §7 役割分担で確認すること。**P17 は影響プレビュー API（preview / commit 2 段階分離）が伴うため、プレビュー省略 commit の API レベル拒否を単体テストで保証する規律を最優先で守る**。歴史 PLAY 行の統計混入防御は `pro_mode_stats_filter.py` で維持。**2026-06-04**: legacy UI ソース削除済（AUD-11）— `/legacy/*` は 301 で正本 UI へ。新機能追加は `(operator)/` および Dev `/dev` のみ。

## 4. 改訂・同期の方針

- 戦略レベルの変更（受容項目の追加・棄却、ロードマップ全体の組み換え）は `plan.md` を改訂し、本 README と各文書を同期させる。
- 手順レベルの追補（コマンド変更・追加検証ステップ）は `runbook.md` のみを改訂する。
- スケジュール変更（Gate のずれ・週次配置の変更）は `roadmap.md` のみを改訂する。
- 完了報告・合議結果・Gate 判定は `checklist.md` に追記し、最終的に `docs/analysis/evidence/` にスナップショットを保存する。

## 5. アーカイブ条件

16 週ロードマップが完走（または中止）したら、`plan.md` §11.3 のアーカイブ手順に従い、本ディレクトリの **11 文書**（上表 1–10 + 本 README）を `docs/history/` 配下にまとめて移動する。`work/materials/` 配下の Doctrine 全 5 巻 + 補巻 Vol.VI 資金編は思想素材集として `work/materials/` に残す。**P17 は本期 Stage 0a〜Stage 5 まで完走する想定**であるが、新統計での採用ゲート PASS / FAIL 確定（n*bets ≥ 150 を満たすか）は Stage 5 観察 1 週では足りないため、次クォーター四半期合議に持ち越す。`docs/analysis/evidence/doctrine_integration_P17_next_quarter_handover*<yyyymmdd>.md` に引き継ぎ事項を起票し、次クォーター計画書から参照する。

## 6. 関連正本

- 上位（中長期方針）: [`docs/guide/strategy-and-roadmap.md`](../../docs/guide/strategy-and-roadmap.md)
- 直近キュー: [`docs/guide/execution-backlog.md`](../../docs/guide/execution-backlog.md)
- 仕様正本: [`docs/spec/`](../../docs/spec/) 配下（同期対象は `plan.md` §11.1）
- UI 仕様正本: [`docs/spec/webui-guide.md`](../../docs/spec/webui-guide.md)（P17 Web UI 全面新設計 v3.0 Stable）
- Frontend 実装: [`frontend/`](../../frontend/)（正本: `frontend/src/app/(operator)/` → URL **`/` 根**。Dev: `/dev`。旧 `/legacy/*`・`/play/*` は 301）
- 実装監査スナップショット: [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) §0.1（2026-05-27）
- P17 Stage 4 証跡: [`doctrine_integration_P17_stage4_release_20260527.md`](../../docs/analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md)
- P17 Stage 5 監視: [`doctrine_integration_P17_stage5_monitor_20260527.md`](../../docs/analysis/evidence/doctrine_integration_P17_stage5_monitor_20260527.md)
- P17 レガシー UI 運用・削除方針: [`doctrine_integration_P17_legacy_ui_ops_policy_20260527.md`](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md) · **削除完走**: [`doctrine_integration_P17_legacy_ui_removal_20260604.md`](../../docs/analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md)（2026-06-04）
- 戦術 v3 O2 フォロー: [`tactic_preset_v3_o2_followup_20260604.md`](../../docs/analysis/evidence/tactic_preset_v3_o2_followup_20260604.md)
- P13 思想整合 UI 統合: [`doctrine_integration_P13_dashboard_integration_20260528.md`](../../docs/analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md)
- P17 旧統計スナップショット: `artifacts/legacy_single_race/<yyyymmdd>/`（Stage 4 リリース時点で読み取り専用・Plan §5.17.6.3）
- オッズ時点パイプライン: [`odds-time-pipeline-design.md`](../../docs/spec/odds-time-pipeline-design.md)（C/D3 本番 · E No-Go · 2026-06-01）
- 総合レビュー: [`comprehensive_review_repo_head_20260529.md`](../../docs/analysis/evidence/comprehensive_review_repo_head_20260529.md)
- 入力資料: [`work/materials/`](../materials/) 配下の Doctrine 全 5 巻 + 補巻 Vol.VI 資金編
