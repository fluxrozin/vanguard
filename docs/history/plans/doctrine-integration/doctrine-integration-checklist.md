# Vanguard Doctrine Integration — 進捗・Gate・合議・同期チェックリスト

本書は [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)（以下「Plan」）の §7（**加速 10 週** / 標準 16 週・Gate 1〜4）・§10（合議事項）・§11.1（正本同期）の進捗を追跡する**生きたチェックリスト**である。各 Phase / Gate / 合議事項 / 同期項目が完了するたびに `[ ]` を `[x]` に書き換え、根拠 evidence へのリンクを追記する。

進行中の状態は本書を真実の源とする。日次の手順は [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md)、時間軸は [`doctrine-integration-roadmap.md`](./doctrine-integration-roadmap.md) を参照する。

## 0.0 開発姿勢（本番運用なし · 2026-06-08）

**本番運用を行っていない。** 正本は [`development-posture.md`](../../../guide/development-posture.md)。

| 本書の区分                                       | 開発モードでの扱い                       |
| ------------------------------------------------ | ---------------------------------------- |
| §0.2 Gate 正式 · 層 A forward · 本番 TOML 未反映 | **保留** — 開発用 TOML / BT で直接検証可 |
| §3 Gate 通過判定                                 | **本番再開時に再開**                     |
| §4 合議事項の未消化                              | 実装先行可の項目は開発で進めてよい       |
| 完了済み `[x]` と evidence リンク                | **履歴** — 遡及改訂しない                |

**開発優先**: **計画キュー完走**（2026-06-09）— [`development-posture.md`](../../../guide/development-posture.md) §5.1 · [`execution-backlog.md`](../../../guide/execution-backlog.md) 次アクション節 · 横断同期 [`doc_cross_sync_post_closure_20260609.md`](../../../analysis/evidence/doc_cross_sync_post_closure_20260609.md)。

## 0. トラック選択（Plan §4.7.6 / §7.5）

| 項目                                | 値                                                                                  |
| ----------------------------------- | ----------------------------------------------------------------------------------- |
| **採用トラック**                    | **加速 10 週（A1–A10）** — 2026-05-25 見直し                                        |
| 標準 16 週へ降格条件                | 加速 Gate が計画+許容遅延を **2 Gate 以上**超過、または層 B 中期4週が採用ゲート未達 |
| 層 A forward（Gate 1–3）            | **連続2週**（層 B 中期4週 PASS が前提）                                             |
| 層 A forward（Gate 4 / P5 Stage 3） | **連続4週**（短縮不可）                                                             |
| Merge GO 証跡命名                   | `doctrine_integration_<phase>_merge_go_<yyyymmdd>.md`                               |
| Gate 正式証跡                       | `doctrine_integration_gate<n>_<yyyymmdd>.md`（B 節 + A 節を分離）                   |

- [x] 加速トラックを Plan §7.5 / roadmap §1.1 に反映した
- [x] Gate 1 合議で **層 A 2週短縮**を有効化した（Plan §4.7.6 条件 1〜4 の確認）— [セッション A 議事録](../../../analysis/evidence/doctrine_integration_gate1_council_minutes_20260525.md)（条件 3 は層 A 週次待ち）

### 0.1 実装監査スナップショット（2026-06-03）

`src/vanguard/`・`configs/`・`frontend/`・`scripts/` を精査した結果である。Gate 正式判定は本書 §3 を正本とし、本節は**コードと prod TOML の現状**のみを記す。横断一覧は [`plan_implementation_audit_20260603.md`](../../../review/plan_implementation_audit_20260603.md) §5。

**層 A 共通ブロッカー**: ~~`w1_ready=false`~~ → **`w1_ready=true`（w23 687 行 · 2026-06-08）** · W1 層 A 本実行完走 — [gate1 forward](../../../analysis/evidence/doctrine_integration_gate1_forward_20260608.md)

| 区分             | Phase                 | コード                       | 本番 prod TOML                                                 | Shadow / 研究                                                                  | 備考                                                                                                                                                                                                                                                                                                 |
| ---------------- | --------------------- | ---------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Merge GO 済      | P2, P6, P10, P12, P13 | ✅                           | filter **OFF**（既定）                                         | P6 race_type は Shadow TOML                                                    | Layer1 純粋契約維持 · **P2 zone_filter 本番 ON は Gate 合議待ち**                                                                                                                                                                                                                                    |
| 本番 ON          | P1, P3, C#25          | ✅                           | P1: **⅛ Kelly**; P3: **kl_filter**; C#25: **BetTypeSpec 案 C** | ¼ Kelly Shadow TOML 並走                                                       | P3 Prod GO 2026-05-27 · C#25 Prod GO 2026-06-02 · **C25-GO-2 forward 完走** 2026-06-08 — [prod go](../../../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) · [c25 go2 forward](../../../analysis/evidence/doctrine_integration_bet_type_spec_c25_go2_forward_20260608.md) |
| 準備のみ         | P5                    | v0.2 列・train hook          | `decision_score_threshold=0`                                   | **Stage2 層 B 完走**（replay 16/16 + FNR + disagreement + adoption gate 記録） | Phase 5.D **G4-P5-D1 延期** — 本番 threshold>0 は **Gate 4 + 層 A 4 週 PASS 後** — [stage3 minutes](../../../analysis/evidence/doctrine_integration_P5_stage3_council_minutes_20260528.md)                                                                                                           |
| 部分合議 proceed | P9                    | Phase 1–2 実装済             | 未本番                                                         | READ Shadow 発火 0（waiver）                                                   | Gate 3 部分合議 4 件可決（2026-05-27）                                                                                                                                                                                                                                                               |
| Optuna 層 B      | P4                    | `_doctrine_penalty` 実装     | **α=0.0 固定**                                                 | Firm bounded 候補                                                              | **Firm bounded 本番置換は層 A forward PASS 後** — [bounded](../../../analysis/evidence/doctrine_integration_P4_firm_bounded_20260527.md)                                                                                                                                                             |
| 完了             | P16                   | Stage 0–1                    | API ラベル・NO_BET コード                                      | —                                                                              | UI Stage 2+ は P17 へ移管                                                                                                                                                                                                                                                                            |
| Stage 4 完了     | P17                   | `(operator)/` のみ           | **`/` 根** 正本（PLAY 廃止 · legacy UI 削除 2026-06-04）       | Legacy API **410**（ローカル monitor ✅）                                      | Stage 5 **4b monitor PASS** 2026-06-08（NAS 本番 410 ログ follow-up）— [w23 monitor](../../../analysis/evidence/p17_stage5_w23_monitor_20260608.md) · [legacy 削除](../../../analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md)                                               |
| 層 B 完了        | P8                    | Phase 8.A–D **全 10 特徴量** | —                                                              | WF 7 + Decision ix                                                             | [8.D ix](../../../analysis/evidence/doctrine_integration_P8_odds_flow_signed_20260527.md)                                                                                                                                                                                                            |
| 層 B 完了        | P14                   | PL Portfolio 接続 Shadow     | **`independent` 既定**                                         | PL Shadow 実装保持・**本番切替不可**（waiver 可決）                            | [PL connect](../../../analysis/evidence/doctrine_integration_P14_portfolio_pl_connect_20260527.md)                                                                                                                                                                                                   |
| 部分実装         | P11                   | Pre-Off dataset + scorer     | —                                                              | 骨格 + 配線（本番 Stage 3 待ち）                                               | [connect](../../../analysis/evidence/doctrine_integration_P11_pre_off_connect_20260527.md)                                                                                                                                                                                                           |
| 凍結             | P15                   | —                            | —                                                              | —                                                                              | 着手しない                                                                                                                                                                                                                                                                                           |

### 0.2 未完了・本番未反映キュー（2026-06-03 · 監査正本）

[`plan_implementation_audit_20260603.md`](../../../review/plan_implementation_audit_20260603.md) §5 から Plan 管轄分を転記。実装済み・本番未反映を `[ ]` で追跡する。

#### Gate 正式（層 A forward）

- [ ] Gate 1–3: 層 A **連続2週** PASS（W1=`2026w23` ✅ · W2=`2026w24` ✅ **2026-06-23 層 A 完走** · W3=`2026w25` 層 A 完走だが P1 shadow ❌）
- [ ] Gate 4: 層 A **連続4週** PASS（P5 Stage 3 本番の前提）

#### 本番 TOML / prod 反映（コード済 · Gate または合議待ち）

- [ ] P1: **¼ Kelly**（`kelly_fraction=0.25`）— Gate 1 正式後 · 現行 **⅛ Kelly** 維持
- [ ] P2: **`zone_filter_enabled=true`** — Gate 合議
- [ ] P4: **Firm bounded** 本番 `best_portfolio_config.toml` — 層 A forward PASS 後
- [ ] P5: **`decision_score_threshold>0`**（overlay thr=0.05 予定）— Gate 4 + Shadow PASS · **現行 0 維持**
- [ ] P6: **`race_type_filter` Prod GO** — Gate 2 + SKIP 週 Shadow

#### P17 · 合議持ち越し

- [x] P17 Stage 5 **4b**: 開発 monitor PASS（w23 週次完走後）— [w23 monitor](../../../analysis/evidence/p17_stage5_w23_monitor_20260608.md) **2026-06-08**（NAS 本番 410 ログ follow-up）
- [x] P17 **legacy UI コード削除**（`frontend/src/app/legacy/`）— **2026-06-04** — [removal](../../../analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md)
- [x] C#25 **C25-GO-2**: BetTypeSpec forward 週次目視（w23 P0-A 後）— [evidence](../../../analysis/evidence/doctrine_integration_bet_type_spec_c25_go2_forward_20260608.md) **2026-06-08**
- [x] §10 **#19**: 最大連敗事前開示 UI — **2026-06-09 正式 GO** — [minutes](../../../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md)
- [x] §10 **#20**: 裁量枠 vessel — **2026-06-09 正式 GO** — 同上 · [dev_lane_impl_batch](../../../analysis/evidence/dev_lane_impl_batch_20260609.md)
- [x] §10 **#21**: 戦術切替 **整合案 C** — **2026-06-09 再確認** — 同上

#### P2 開発レーン（2026-06-09 完走 · 本番 TOML 未反映）

[`phase_p1_unreflected_impl_closure_20260609.md`](../../../analysis/evidence/phase_p1_unreflected_impl_closure_20260609.md) · [`dev_lane_followup_verification_20260609.md`](../../../analysis/evidence/dev_lane_followup_verification_20260609.md)

| ID     | 項目                         | 開発 Shadow 採否 | 本番 prod                                                                                                                 |
| ------ | ---------------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------- |
| AUD-6  | P1 ¼ Kelly                   | **DEV_ADOPT**    | ⅛ Kelly 維持                                                                                                              |
| AUD-7  | P2 zone_filter               | **DEV_ADOPT**    | OFF                                                                                                                       |
| AUD-8  | P4 Firm bounded              | **DEV_ADOPT**    | α=0.0                                                                                                                     |
| AUD-9  | P5 Decision threshold        | **REJECT**       | `=0` 維持                                                                                                                 |
| AUD-10 | P6 race_type_filter          | **DEV_ADOPT**    | OFF                                                                                                                       |
| —      | **COMBO-87106** 推奨スタック | 開発 BT 正本     | 本番自動反映 **なし**                                                                                                     |
| DEV-1  | rank_ratio                   | ✅ 開発実装      | zone_filter 本番 ON は Gate 待ち                                                                                          |
| DEV-2  | P7 shrink 乗数               | ✅ 開発実装      | 本番 TOML 自動反映なし                                                                                                    |
| DEV-3  | P4-OPT pipeline              | ✅ CLI           | 同上                                                                                                                      |
| DEV-4  | 裁量予算 vessel              | ✅ 正式 GO       | §10 #20 · OVERRIDE_LOSS 並行                                                                                              |
| AUD-13 | #19 最大連敗 UI              | ✅ 正式 GO       | PRO 戦術 UI                                                                                                               |
| AUD-16 | Phase M 日次 shadow          | ✅ 観測クローズ  | [`phase_p1_research_record_closure_20260609.md`](../../../analysis/evidence/phase_p1_research_record_closure_20260609.md) |

**2026-06-09 横断 doc 同期**: [`doc_cross_sync_post_closure_20260609.md`](../../../analysis/evidence/doc_cross_sync_post_closure_20260609.md)

#### 参照（Plan 外トラック · 同一監査）

| ID     | 項目                                          | 正本                                                                                                                                                                                                                                                                                              |
| ------ | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MU-1   | 自動予測初回 `success` / t6 retry             | ✅ **2026-06-08** — [aud5 closure](../../../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md)                                                                                                                                                                                   |
| TP-O5  | `VANGUARD_TACTIC_PROFILE_V2` env 削除         | ✅ **2026-06-08** — AUD-12 · [`tactic-preset-redesign-plan.md`](../tactic-preset/tactic-preset-redesign-plan.md) §8 O5                                                                                                                                                                            |
| TP-O2F | 戦術 v3 O2 フォロー（M6 · H2 historical）     | [`tactic_preset_v3_o2_followup_20260604.md`](../../../analysis/evidence/tactic_preset_v3_o2_followup_20260604.md)                                                                                                                                                                                 |
| TP-O3S | 戦術 v3 Operator 本番観察（AUD-26 · 1〜2 週） | **進行中**（2026-06-08 試用 GO · **2026-08-19** 週次）— [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · [週次](../../../analysis/evidence/tactic_preset_v3_operator_observation_20260819_weekly.md) |
| V31-I5 | Phase I5 · 4 preset 再 BT                     | [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md)                                                                                                                                                                                                     |
| V31-M1 | Phase M 日次 shadow 観測                      | ✅ **2026-06-09 開発観測クローズ** — [`phase_p1_research_record_closure_20260609.md`](../../../analysis/evidence/phase_p1_research_record_closure_20260609.md)                                                                                                                                    |

**2026-05-27 部分合議（Gate 正式は延期）**: P6 SKIP waiver（案 D）· P4 Firm bounds（案 A+B）· P9 Brier（案 A）· P9 READ 閾値（案 A）· **P10 SHAP #8（案 B）** · **P3 Prod GO（G2-P3-1 可決）** — [P3 minutes](../../../analysis/evidence/doctrine_integration_gate2_p3_council_minutes_20260527.md) / [P10 minutes](../../../analysis/evidence/doctrine_integration_gate2_p10_council_minutes_20260527.md) / [Gate2 prep](../../../analysis/evidence/doctrine_integration_gate2_formal_prep_20260527.md)

**2026-05-27 層 B バッチ（forward 不要）**: P8 **8.D ix** · P11 **Pre-Off 配線** · P8 **SHAP Gate3 レビュー** — [8.D](../../../analysis/evidence/doctrine_integration_P8_odds_flow_signed_20260527.md) / [P11 connect](../../../analysis/evidence/doctrine_integration_P11_pre_off_connect_20260527.md) / [SHAP review](../../../analysis/evidence/doctrine_integration_P8_shap_gate3_review_20260527.md)

**2026-05-27 層 B バッチ（forward 不要・前段）**: P8 **8.C viii–x** · P5 **Stage2 replay 16/16** · P14 **MC キャッシュ + ベンチ 0.91× PASS** — [P8 8.C viii](../../../analysis/evidence/doctrine_integration_P8_prev_time_delta_20260527.md) / [P5 stage2](../../../analysis/evidence/doctrine_integration_P5_stage2_shadow_sweep_20260527.md) / [P14 benchmark](../../../analysis/evidence/doctrine_integration_P14_pl_shadow_benchmark_20260527.md)

**2026-05-27 即時監視（本バッチ）**: forward `w1_ready=false` · P6 `any_skip=false` · W1 preflight **ready** — [short slot 20260527b](../../../analysis/evidence/doctrine_integration_short_slot_batch_20260527b.md) / [Gate4 rehearsal](../../../analysis/evidence/doctrine_integration_gate4_rehearsal_20260527.md)（**層 B PASS**）

**2026-05-27 層 B ドキュメント同期**: P5 **採用ゲート横断集計** · **disagreement 解析** · **§2.1 v0.2 feature_set 転記** · Gate 4 **P14 waiver 可決** 反映 — [adoption gate](../../../analysis/evidence/doctrine_integration_P5_stage2_adoption_gate_20260527.md) / [disagreement](../../../analysis/evidence/doctrine_integration_P5_disagreement_shadow_20260527.md) / [layer1-decision-layer-spec §2.1](../../../spec/layer1-decision-layer-spec.md#21-decision-行スキーマv0-正本v01-オプション) / [P14 minutes](../../../analysis/evidence/doctrine_integration_gate4_p14_council_minutes_20260527.md)

**2026-05-27 P3 Prod GO 追補**: G2-P3-1 本番 `kl_filter` ON — [prod go](../../../analysis/evidence/doctrine_integration_P3_prod_go_20260527.md) / [minutes](../../../analysis/evidence/doctrine_integration_gate2_p3_council_minutes_20260527.md)。P5 / P8 / P11 **着手判定合議**を実施可能（G2-P3-4）。

**2026-05-28 着手判定合議（G2-P3-4 フォロー）**: P5 / P8 / P11 **一括可決** — [minutes](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md) / [pack](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_pack_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_ballot_20260528.md)（P5 threshold>0 は Phase 5.D 延期）

**2026-05-28 Phase 5.D 合議パック**: Stage 3 Prod GO 準備 — [stage3 pack](../../../analysis/evidence/doctrine_integration_P5_stage3_council_pack_20260528.md) / overlay [`portfolio_prod_decision_overlay.toml`](../../configs/portfolio/portfolio_prod_decision_overlay.toml)

**2026-05-28 Phase 5.D 第一合議**: G4-P5-D0/D2/D3/D4 **可決** · G4-P5-D1 Prod GO **延期** — [minutes](../../../analysis/evidence/doctrine_integration_P5_stage3_council_minutes_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_P5_stage3_council_ballot_20260528.md)（threshold=0 維持・D1-R1 は層 A 4 週後）

**2026-05-28 P17 UI 合議**: Stage 3b フォローアップ完了 + §10 #19–#21 案 A 一括可決 — [minutes](../../../analysis/evidence/doctrine_integration_P17_ui_council_minutes_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_P17_ui_council_ballot_20260528.md) / [pack](../../../analysis/evidence/doctrine_integration_P17_ui_council_pack_20260528.md)

**2026-05-28 事務バッチ（§2 / §3.4）**: P14 **着手判定完結（案 A）** · Gate 4 **新統計採用ゲート次クォーター持ち越し** 議事録明記 — [P14 minutes](../../../analysis/evidence/doctrine_integration_gate4_p14_council_minutes_20260527.md) / [P17 stats deferral](../../../analysis/evidence/doctrine_integration_gate4_p17_stats_deferral_minutes_20260528.md)

**2026-05-28 保留事項一括合議**: Gate 正式 6 件 **延期可決** · §10 #10/#11/#13/#15 **案 A 可決** · P4 Hard **思想改訂不要** · P4-OPT **2>4>1>3** · P17 legacy **Stage 5 後延期** — [minutes](../../../analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md) / [pack](../../../analysis/evidence/doctrine_integration_pending_closure_council_pack_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_pending_closure_council_ballot_20260528.md)

**2026-05-28 レーン1・2 一括消化**: forward プローブ（**w22 `p0_ready` 同梱**）· W1 preflight ✅ · layer A **dry-run w23** ✅ · P17 Stage 5 監視 ✅ · **quality 全 PASS** · origin push — [batch](../../../analysis/evidence/doctrine_integration_lane1_lane2_batch_20260528.md)（P0 w22 / 層 A w23 **本実行は DB 0 行で保留**）

**2026-05-28 §10 #22 可決**: 層 B+ 採用・forward §A 代用禁止 — [minutes](../../../analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_ballot_20260528.md) / [改定案](./doctrine-integration-plan-amendment-4.7-layer-b-plus.md)

**2026-06-02 C#25**: 案 B（v1.1）可決 · v1.1 層 B **FAIL** · **案 C 採用可決** · **Prod GO NAS 反映完了** — [option C minutes](../../../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) · [prod GO evidence](../../../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md)

**2026-06-02 即時実行可能タスク**: [executable batch](../../../analysis/evidence/immediate_tasks_executable_20260602.md) — 日次プローブ · w23 4 TOML 先行延長 · L1-1 WF（I2 FAIL）· PAT · P4-OPT · quality:backend PASS

**2026-06-02 即時タスク一括（1–7）**: [batch 1–7](../../../analysis/evidence/immediate_tasks_batch_1_to_7_20260602.md) — 日次プローブ · L1-0 テンプレ · P17 4a · BetTypeSpec 技術 PAT · Gate 2–4 精査 · P4-OPT 監査再実行 · **`p0_ready=true`（w22 705 行）** · w23 は **0 行**継続

**2026-05-28 日次オペ 1–6**: forward プローブ（w22/w23 **0 行**）· P17 Stage 5 監視 ✅ · layer A dry-run w23 ✅ · **B+-4** w10–w13 再 replay ✅ · Gate 1 正式下書き起票 — [B+-4](../../../analysis/evidence/doctrine_integration_layer_b_plus_prod_post_p3_go_20260528.md) / [Gate1 draft](../../../analysis/evidence/doctrine_integration_gate1_formal_draft_20260528.md)

**2026-05-28 データ待ち前タスク（§2・3・4 一括）**: **B+-3** w18–w21 · **B+-5** P5 再集計 · **B+-7** Gate 2–4 正式下書き · P6/P4/#16 準備完結 · プローブ再実行 — [batch](../../../analysis/evidence/doctrine_integration_pre_data_wait_ops_batch_20260528c.md) / [B+-3](../../../analysis/evidence/doctrine_integration_layer_b_plus_late_strata_w18_w21_20260528.md) / [B+-5](../../../analysis/evidence/doctrine_integration_P5_layer_b_plus_reaggregate_20260528.md) / [G2 draft](../../../analysis/evidence/doctrine_integration_gate2_formal_draft_20260528.md) / [G3 draft](../../../analysis/evidence/doctrine_integration_gate3_formal_draft_20260528.md) / [G4 draft](../../../analysis/evidence/doctrine_integration_gate4_formal_draft_20260528.md)

**2026-05-28 任意項目一括完了**: P17 HTTP 監視（Docker 後 **410/200**）· **B+-4** w10–w13 再 replay（refresh ラベル）· **P4-OPT** OPT-4/2 再実行（`20260528_optional`）· OPT-1/3 **単体テスト 26 passed** — [optional](../../../analysis/evidence/doctrine_integration_optional_items_complete_20260528.md)（Stage 5 統計 1 週・本番旧 API ゼロは **DB/カレンダー待ち**）

**2026-05-28 §10 #23 可決**: 戦術プリセット＝**リスクダイヤル**（② のみ）— [minutes](../../../analysis/evidence/doctrine_integration_s10_23_tactic_risk_dial_council_minutes_20260528.md)

**2026-05-28 TacticalPolicy 実装**: ②+③ 接続（`tactical_policy.py`）· マトリクス＝コード正本 — [impl](../../../analysis/evidence/doctrine_integration_tactical_policy_impl_20260528.md)

**2026-05-28 §10 #24 可決**: 層 C（`T_preset=2026-05-28`）— [minutes](../../../analysis/evidence/doctrine_integration_s10_24_preset_layer_c_council_minutes_20260528.md) · [T_preset](../../../analysis/evidence/doctrine_integration_preset_T_preset_20260528.md)

**2026-05-30 戦術プリセット v2 完了**: Phase 1a–2c 実装 · OOF 再 BT · Gate 2 **条件付き GO（staging）** — [OOF evidence](../../../analysis/evidence/tactic_preset_redesign_oof_20260530.md) · [plan](../tactic-preset/tactic-preset-redesign-plan.md) · [design](../tactic-preset/tactic-preset-redesign-design.md)

**2026-05-30 データ到達待ちバッチ（優先 1–6）**: プローブ · PLAY owner · 戦術 v2 staging 観察開始 · P17 Stage 5 · B+-4 replay · 合議/sync — [batch](../../../analysis/evidence/data_wait_batch_1_to_6_20260530.md)

**2026-06-01 OTP 運用締め + 再プローブ**: 段階 C/D3 本番配線（開発ホスト）· E Sprint 3 **No-Go** · NAS `meta_*` 同期 · forward 再プローブ（w22/w23 **0 行**）— [OTP ops](../../../analysis/evidence/otp_ops_recommended_sequence_20260601.md) / [D3 gate](../../../analysis/evidence/otp_d3_tau_phase_d_20260601.md) / [E Sprint 3](../../../analysis/evidence/otp_e_trajectory_sprint3_w19_w21_20260601.md) / [P0 再プローブ](../../../analysis/evidence/doctrine_integration_p0_w22_data_wait_20260526.md)

**2026-06-01 正本同期**: `docs/README.md` · `system-design.md` §7.4–§7.5 · `roadmap.md` 実績バナー · `docs/plan/README.md`

> **着手予定週**列は加速トラック（A*）を示す。括弧内は標準 16 週（W*）の旧値。

各 Phase の状態を `🟢 完了 / 🟡 進行中 / ⚪ 未着手 / 🔴 ロールバック / ⏸ 保留 / 🚫 凍結` の 6 段階で表す。

| Phase | タイトル                                                                                                       | 状態 | 担当                | 着手予定週         | 完了週                 | 主証跡パス                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ----- | -------------------------------------------------------------------------------------------------------------- | ---- | ------------------- | ------------------ | ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| P1    | ¼ Kelly 本番活性化                                                                                             | 🟡   | 運用                | W1                 | —                      | [⅛ Kelly Prod GO](../../../analysis/evidence/doctrine_integration_P1_prod_go_20260525.md) / Gate1 正式は層 A 待ち                                                                                                                                                                                                                                                                                                                          |
| P2    | Zone Doctrine（rank_ratio）薄い導入                                                                            | 🟢   | モデル              | W1                 | **2026-06-09（開発）** | [`dev_lane_impl_batch_20260609.md`](../../../analysis/evidence/dev_lane_impl_batch_20260609.md) · 本番 zone_filter 未 ON                                                                                                                                                                                                                                                                                                                   |
| P3    | signed KL × Zone 6 マスの Portfolio 注入                                                                       | 🟡   | モデル              | A1 (W5)            | —                      | [prod go](../../../analysis/evidence/doctrine_integration_P3_prod_go_20260527.md) / [shadow_4w](../../../analysis/evidence/doctrine_integration_P3_shadow_4w_20260527.md)                                                                                                                                                                                                                                                                  |
| P4    | Optuna penalty 注入（doctrine_penalty）                                                                        | 🟡   | Optuna              | A2 (W2)            | —                      | [Soft W0](../../../analysis/evidence/doctrine_integration_P4_soft_20260525.md) / [Firm bounded](../../../analysis/evidence/doctrine_integration_P4_firm_bounded_20260527.md)                                                                                                                                                                                                                                                               |
| P5    | Decision 層段階配線                                                                                            | 🟡   | Decision            | A7 (W11)           | —                      | [Stage3 minutes](../../../analysis/evidence/doctrine_integration_P5_stage3_council_minutes_20260528.md) — D1 **延期**・thr **0.05** / v0_2 **予定固定**・本番 threshold **0 維持**                                                                                                                                                                                                                                                         |
| P6    | race_type 5 分類と三段スコープ                                                                                 | 🟡   | モデル              | A1 (W6)            | —                      | [merge_go](../../../analysis/evidence/doctrine_integration_P6_merge_go_20260525.md)                                                                                                                                                                                                                                                                                                                                                        |
| P7    | 連敗停止の自動化（auto-halt triggers）                                                                         | 🟡   | 運用                | W1                 | —                      | `docs/analysis/evidence/doctrine_integration_P7_*.md`                                                                                                                                                                                                                                                                                                                                                                                      |
| P8    | 暗黙知 10 特徴量                                                                                               | 🟡   | —                   | A3 (W9)            | —                      | [Phase 8.A–D 全完](../../../analysis/evidence/doctrine_integration_P8_odds_flow_signed_20260527.md) / [SHAP review](../../../analysis/evidence/doctrine_integration_P8_shap_gate3_review_20260527.md) / [着手判定可決](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md) — Gate 3 正式は層 A 待ち                                                                                            |
| P9    | race-meta 層（pace_scenario_prob）                                                                             | 🟡   | —                   | A4 (W10)           | —                      | [Phase 2](../../../analysis/evidence/doctrine_integration_P9_phase2_20260527.md) / [Phase 1](../../../analysis/evidence/doctrine_integration_P9_phase1_20260527.md)                                                                                                                                                                                                                                                                        |
| P10   | 敗因タクソノミー 6 値                                                                                          | 🟡   | モデル              | A1 (W7)            | —                      | [merge_go](../../../analysis/evidence/doctrine_integration_P10_merge_go_20260525.md) / [batch](../../../analysis/evidence/doctrine_integration_P10_prev_loss_ablation_batch_20260527.md) / [counts-only 採用案](../../../analysis/evidence/doctrine_integration_P10_counts_only_layer1_adoption_20260527.md) / [Gate2 #8 minutes](../../../analysis/evidence/doctrine_integration_gate2_p10_council_minutes_20260527.md)                   |
| P11   | Pre-Off 情報チャネル（Decision 専用）                                                                          | 🟡   | —                   | A8 (W11)           | —                      | [connect](../../../analysis/evidence/doctrine_integration_P11_pre_off_connect_20260527.md) / [skeleton](../../../analysis/evidence/doctrine_integration_P11_pre_off_skeleton_20260527.md) / [着手判定可決](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md) — 本番 Stage 3 は Gate 4 待ち                                                                                                   |
| P12   | 三段トリアージと NO_BET 透明化                                                                                 | 🟡   | 運用                | A2 (W8)            | —                      | [merge_go](../../../analysis/evidence/doctrine_integration_P12_merge_go_20260525.md)                                                                                                                                                                                                                                                                                                                                                       |
| P13   | doctrine_alignment 週次レポート                                                                                | 🟡   | —                   | A1 (W4)            | —                      | `docs/analysis/evidence/doctrine_integration_P13_20260525.md`                                                                                                                                                                                                                                                                                                                                                                              |
| P14   | Plackett-Luce 同時分布の Portfolio 移植                                                                        | 🟡   | —                   | A10 (W15)          | —                      | [extract](../../../analysis/evidence/doctrine_integration_P14_plackett_luce_extract_20260527.md) / [PL connect](../../../analysis/evidence/doctrine_integration_P14_portfolio_pl_connect_20260527.md) / [benchmark PASS](../../../analysis/evidence/doctrine_integration_P14_pl_shadow_benchmark_20260527.md) / [waiver 可決](../../../analysis/evidence/doctrine_integration_gate4_p14_council_minutes_20260527.md)（`independent` 維持） |
| P15   | PAT 5 方式翻訳（凍結）                                                                                         | 🚫   | —                   | —                  | —                      | 着手しない（Plan §6.2.5 / §10 #5）                                                                                                                                                                                                                                                                                                                                                                                                         |
| P16   | Operator UX Doctrine（v2.3 縮小: Stage 0–1 まで）                                                              | ✅   | API                 | A1 (W5)            | A1 (W7)                | [Stage1](../../../analysis/evidence/doctrine_integration_P16_stage1_api_mapping_20260525.md) / [Stage0](../../../analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md)                                                                                                                                                                                                                                                     |
| P17   | **Web UI 全面新設計**（PRO/PLAY 2 vessel + Operator UX Doctrine UI + 影響プレビュー + `single_race_opt` 廃止） | 🟡   | API + BE + Frontend | A10 Stage 5 観察中 | A10 (W16) Stage 5 完了 | [Stage4](../../../analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md) / [Stage5 monitor](../../../analysis/evidence/doctrine_integration_P17_stage5_monitor_20260527.md) / [運用方針](../../../analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)                                                                                                                                             |

> **Plan v2.3 補注**: P17 は v2.3 改訂で「Web UI 全面新設計」へスコープ拡大。既存 UI 全面凍結・`single_race_opt` 廃止・統計は新 PRO mode 起点でリセット。**本期 16 週でリリースまで**を目標とし、Gate 4 通過判定の前提に「P17 リリース完了 + 新統計 forward 観察体制確立」を含める。Frontend 担当・バックエンド担当が専属で全 16 週担当する前提（Plan §5.17 / §10 #18）。

## 2. Phase 着手前確認チェックリスト

各 Phase の着手前に [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md) の該当節「着手前チェックリスト」を参照し、すべてのチェックが `[x]` になってから着手する。本書では各 Phase の着手判定のみを記録する。

- [x] P1 着手判定（Plan §5.1 / runbook §1.2）— W1 Phase 1.A 実装中（[evidence](../../../analysis/evidence/doctrine_integration_W0_kickoff_20260525.md)）
- [x] P2 着手判定（Plan §5.2 / runbook §2.2）— zone 列付与・PortfolioParams 拡張完了
- [x] P3 着手判定（Plan §5.3 / runbook §3.2）— 実装 Merge GO [evidence](../../../analysis/evidence/doctrine_integration_P3_merge_go_20260525.md)。層 B Shadow 4 週 PASS [shadow_4w](../../../analysis/evidence/doctrine_integration_P3_shadow_4w_20260527.md)。**Prod GO 可決** — [minutes](../../../analysis/evidence/doctrine_integration_gate2_p3_council_minutes_20260527.md) / [prod go](../../../analysis/evidence/doctrine_integration_P3_prod_go_20260527.md)（2026-05-27）
- [x] P6 着手判定（Plan §5.6 / runbook §6.2）— 実装 Merge GO [evidence](../../../analysis/evidence/doctrine_integration_P6_merge_go_20260525.md)。Phase 2 Shadow 層 B PASS [phase2_shadow](../../../analysis/evidence/doctrine_integration_P6_phase2_shadow_20260527.md)（SKIP 含有週効果は未観測）
- [x] P4 着手判定（Plan §5.4 / runbook §4.2）— Baseline `_doctrine_penalty` 実装完了
- [x] P4 W0 Soft Optuna 50 trials 完走 — [evidence](../../../analysis/evidence/doctrine_integration_P4_soft_20260525.md)（best=α=0.0）
- [x] W1 層 A 週次運用手順確認 — [evidence](../../../analysis/evidence/doctrine_integration_W1_ops_readiness_20260525.md)
- [x] W1 週ラベル対応（W1=2026w23）— [week map](../../../analysis/evidence/doctrine_integration_W1_week_map_20260525.md)
- [x] forward 週マップ前倒し試行（w19/w20・観測のみ）— [amendment](../../../analysis/evidence/doctrine_integration_forward_week_amendment_20260525.md)
- [x] forward 週マップ **Plan 正本復帰**（W1=2026w23, W2=2026w24）— [revert](../../../analysis/evidence/doctrine_integration_forward_week_revert_20260525.md)
- [x] 層 A オーケストレーション — `scripts/run_doctrine_layer_a_weekly.sh` / `check_doctrine_gate1_forward.py`
- [x] P4 W0/W1 運用方針（Baseline α=0.0 固定）— [evidence](../../../analysis/evidence/doctrine_integration_P4_policy_council_20260525.md)
- [x] P5 Phase 5.A 準備: v0.2 列計算 + parquet export + LightGBM v0_2 hook — [prep](../../../analysis/evidence/doctrine_integration_P5_prep_20260527.md)（本番パイプライン書き出し・全 OOF 学習は deferred）
- [x] P5 Phase 5.B 補足: OOF 5000→15000 行 v0.1 vs v0.2 log_loss/Brier 比較 — [5.B sample](../../../analysis/evidence/doctrine_integration_P5_phase5b_oof_sample_20260527.md)（サンプルでは v0.2 劣化）
- [x] P5 Phase 5.B 全 OOF batch（57,186 行・race-meta 同梱）— [全 OOF batch](../../../analysis/evidence/doctrine_integration_P5_oof_full_batch_20260527.md)（v0_2 / v0_2_race_meta が v0_1 より Brier 改善）
- [x] P5 Phase 5.B pre_off feature_set（v0_2_pre_off / v0_2_race_meta_pre_off）— [pre_off batch](../../../analysis/evidence/doctrine_integration_P5_oof_pre_off_batch_20260527.md)（Brier 同等・gain 0 は OOF データ制約）
- [x] P5 本番着手判定（Plan §5.5 / runbook §5.2）— 層 B Phase 5.A–5.C 完了 — [minutes](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)（2026-05-28）。本番 `decision_score_threshold>0` は **Phase 5.D 延期**
- [x] P7 着手判定（Plan §5.7 / runbook §7.2、P1 と同一 PR セット）— auto_halt.py + run_weekly_pipeline 配線完了
- [x] P8 Phase 8.A（ii）層 B 実装: `jockey_change_direction` + WF スモーク — [evidence](../../../analysis/evidence/doctrine_integration_P8_jockey_change_direction_20260527.md)
- [x] P8 Phase 8.B（v–vii）層 B 実装: `distance_change_signed` / `style_consistency` / `rest_pattern` + WF スモーク — [v](../../../analysis/evidence/doctrine_integration_P8_distance_change_signed_20260527.md) / [vi](../../../analysis/evidence/doctrine_integration_P8_style_consistency_20260527.md) / [vii](../../../analysis/evidence/doctrine_integration_P8_rest_pattern_20260527.md)
- [x] P5 Phase 5.B FNR Shadow 層 B 集計（thr≤0.10 で全週 <5%）— [FNR layer B](../../../analysis/evidence/doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) / [FNR v0_2](../../../analysis/evidence/doctrine_integration_P5_fnr_v0_2_20260527.md) / [FNR pre_off](../../../analysis/evidence/doctrine_integration_P5_fnr_pre_off_20260527.md)
- [x] P10 残 5 列 ablation 完了確認 — [batch complete](../../../analysis/evidence/doctrine_integration_P10_ablation_batch_complete_20260527.md)
- [x] P10 §5.10.4 DECISION READ 01-04 配線 — `decision_prev_loss_read.py` + [evidence](../../../analysis/evidence/doctrine_integration_P10_decision_read_20260527.md)（2026-05-27）
- [x] P14 Portfolio PL 接続 Shadow — [PL connect](../../../analysis/evidence/doctrine_integration_P14_portfolio_pl_connect_20260527.md)
- [x] P11 Pre-Off 骨格: `DecisionInputContract` + `body_weight_today_z` 列定数 — [evidence](../../../analysis/evidence/doctrine_integration_P11_pre_off_skeleton_20260527.md)
- [x] P13 §10 #21 案 C: `tactic_switch_review_required` 監視 — [evidence](../../../analysis/evidence/doctrine_integration_P13_tactic_switch_review_20260527.md)
- [x] P13 思想整合 UI — `V2DoctrineAlignmentPanel` を `/pro` + Dev `/dev/pro`（週次タブ）に統合。専用ルート廃止・旧 URL リダイレクト（2026-05-28）— [evidence](../../../analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md) · `webui-guide.md` §9.12.7
- [x] P8 Phase 8.C（viii–x）層 B 実装: `prev_time_delta` / `form_peak_index` + WF スモーク — [viii](../../../analysis/evidence/doctrine_integration_P8_prev_time_delta_20260527.md) / [x](../../../analysis/evidence/doctrine_integration_P8_form_peak_index_20260527.md)
- [x] P8 Phase 8.D: `odds_flow_signed` Decision v0.2 + banned 列 — [8.D](../../../analysis/evidence/doctrine_integration_P8_odds_flow_signed_20260527.md)
- [x] P8 着手判定（Plan §5.8 / runbook §8.2）— Phase 8.A–D + vi/vii waiver — [minutes](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)（2026-05-28）
- [x] P9 着手判定（Plan §5.9 / runbook §9.2）— Phase 1 学習完了 [evidence](../../../analysis/evidence/doctrine_integration_P9_phase1_20260527.md)
- [x] P10 着手判定（Plan §5.10 / runbook §10.2）— 骨格 Merge GO [evidence](../../../analysis/evidence/doctrine_integration_P10_merge_go_20260525.md)。Layer1 採用は **counts 3 列のみ**（案 B）— [採用案](../../../analysis/evidence/doctrine_integration_P10_counts_only_layer1_adoption_20260527.md)
- [x] P11 Pre-Off 配線: dataset + scorer + 寄与上限 — [connect](../../../analysis/evidence/doctrine_integration_P11_pre_off_connect_20260527.md)
- [x] P11 着手判定（Plan §5.11 / runbook §11.2）— skeleton + connect + pre_off 学習 — [minutes](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)（2026-05-28）
- [x] P12 着手判定（Plan §5.12 / runbook §12.2、要 P6 Phase 1 完了）— 週次 JSON 出力 Merge GO [evidence](../../../analysis/evidence/doctrine_integration_P12_merge_go_20260525.md)
- [x] P13 着手判定（Plan §5.13 / runbook §13.2、要 P2 完了）— [evidence](../../../analysis/evidence/doctrine_integration_P13_20260525.md)
- [x] P14 Phase 1 層 B: `plackett_luce.py` 抽出 + API import 差し替え — [extract](../../../analysis/evidence/doctrine_integration_P14_plackett_luce_extract_20260527.md)
- [x] P14 層 B ベンチマーク — [benchmark](../../../analysis/evidence/doctrine_integration_P14_pl_shadow_benchmark_20260527.md)（時間比 **0.91× PASS**・EV 改善は未確認）
- [x] P14 per-race MC キャッシュ最適化 — `PlackettLuceMcCache`（benchmark PASS）
- [x] P14 本番 Shadow 着手判定（Plan §5.14 / runbook §14.2）— **着手判定完結（案 A）**: `independent` 既定維持・本番 `plackett_luce` **切替不可**・Shadow/ベンチ実装保持 — [minutes](../../../analysis/evidence/doctrine_integration_gate4_p14_council_minutes_20260527.md)（2026-05-27 可決・2026-05-28 反映）
- [x] P16 着手判定（Plan §5.16 / runbook §16.2、要 §10 #14 ラベル文言確定）— Stage 0–1 既完了 [evidence](../../../analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md)（v2.3 で Stage 2–4 は P17 へ移管）
- [x] **P17 着手判定（Plan §5.17 / runbook §17.2 / §10 #18・v2.3 改訂）** — 2026-05-25 可決 — [pack](../../../analysis/evidence/doctrine_integration_P17_kickoff_pack_20260525.md) / [議事録](../../../analysis/evidence/doctrine_integration_P17_kickoff_minutes_20260525.md)
- [x] **P17 Stage 0b 設計凍結合議**（Plan §5.17 / §10 #18） — 2026-05-26 可決 — [minutes](../../../analysis/evidence/doctrine_integration_P17_stage0b_council_minutes_20260526.md) / [pack](../../../analysis/evidence/doctrine_integration_P17_stage0b_council_pack_20260526.md) / [§9 Frozen](../../../spec/webui-guide.md#9-v30-draft--設計凍結p17-stage-0b)
- [x] **W13 緊急合議 #18**（Stage 2 遅延時のみ）— **発動条件不成立**（P17 Stage 2 完了済 [evidence](../../../analysis/evidence/doctrine_integration_P17_stage2_frontend_20260526.md) PR #4 マージ @ `26ec025`）— 合議不要

### 2.1 3 制約 PASS セルフチェック共通（Plan §4.6 / runbook §0.6）

各 Phase の着手判定の前提として、3 制約 PASS セルフチェックを共通実行する。Phase 個別に判定するのではなく、本書ではグローバルに 1 回確認すれば足りる。

- [x] 質（入口）: EV ゲート・採用ゲート・Layer1 純粋契約を緩める方向にしていないか（全 Phase 共通）
- [x] 量（資金）: ¼ Kelly・MILP 上限・DD ガードレールの 5 重防御を毀損しないか（全 Phase 共通）
- [x] 時間（精神）: 運用負荷・週次運用工数・合議負荷を不当に増やしていないか（全 Phase 共通）

### 2.2 複数時期検証（Plan §4.7 / runbook §0.8）

Gate 前リハーサル（層 B）と forward 正式判定（層 A）を分離する。各 Gate 着手前に、当該 Phase に関係するストラタを **すべて** 実行し、rehearsal evidence を起票する。

| ストラタ | 参考週       | 対象 Phase（例）               |
| -------- | ------------ | ------------------------------ |
| 早期     | w06〜w08     | P2 装置・P13 スキーマ          |
| 中期     | w10〜w13     | P1 Shadow 連続4週・P7 precheck |
| 後期     | 直近完了週帯 | 全 Phase のレジーム外挿        |

- [x] Plan §4.7 の 2 層（層 A / 層 B）の役割分離を理解した
- [x] 層 B replay で本番 `progress.json` を上書きしない手順を確認した（runbook §0.8.2）
- [x] Gate 1 前: 3 ストラタの rehearsal evidence を起票した（[evidence](../../../analysis/evidence/doctrine_integration_gate1_rehearsal_20260525.md)）
- [x] Gate 2 前: P3 / P6 関連ストラタの rehearsal evidence を起票した（[evidence](../../../analysis/evidence/doctrine_integration_gate2_rehearsal_20260527.md)）
- [x] Gate 3 前: P8 / P5 関連ストラタの rehearsal evidence を起票した（[evidence](../../../analysis/evidence/doctrine_integration_gate3_rehearsal_20260527.md) — **層 B PASS** / 正式は層 A 待ち）
- [x] Gate 4 前: P5 Stage 2 / P14 関連ストラタの rehearsal evidence を起票した（[rehearsal](../../../analysis/evidence/doctrine_integration_gate4_rehearsal_20260527.md) — **層 B PASS** / 正式は層 A 待ち）
- [x] 早期ストラタ w06–w08: canonical 週次 JSON + `{week}_portfolio_bets.csv` + `doctrine_alignment` スキーマ — **層 B 充足**（2026w06–w10）— [Option B 修復](../../../analysis/evidence/doctrine_integration_w06_w10_artifacts_remediation_20260527.md) §8（2026-05-27）

**規律**: Gate 正式の forward は層 A のみ。層 B を Gate evidence に混在させない。加速トラックでは **Gate 1–3 は層 A 連続2週**（§0）、**Gate 4 / P5 Stage 3 は連続4週**。

## 3. Gate 通過判定チェックリスト

### 3.0 加速トラック共通（Plan §4.7.6）

各 Gate の正式判定に加え、実装フェーズでは **Merge GO** を先に満たす。

- [x] 当該 Phase の層 B **9週バッチ**または **3ストラタ**が PASS — [merge_go_batch](../../artifacts/monitoring/doctrine_layer_a/merge_go_batch_20260525.json)（gate1 rehearsal 3ストラタ代替、`merge_go_ready: true`）
- [x] P3/P6 実装 Merge GO evidence 起票 — [P3](../../../analysis/evidence/doctrine_integration_P3_merge_go_20260525.md) / [P6](../../../analysis/evidence/doctrine_integration_P6_merge_go_20260525.md)
- [x] Gate 1–3: 層 B **中期 w10–w13 連続4週**が採用ゲート PASS（⅛ Kelly / P3 Shadow の前提）— [merge_go_batch](../../artifacts/monitoring/doctrine_layer_a/merge_go_batch_20260525.json) `p1_mid4_shadow.pass: true`
- [ ] Gate 1–3: 層 A **連続2週** PASS（加速。標準トラック時は §3 各節の4週）
- [ ] Gate 4: 層 A **連続4週**（P5 のみ。短縮しない）

### 3.1 Gate 1 — σ 管理通過判定（加速: A5 / 標準: W4）

**前提**: P1（¼ Kelly Shadow → ⅛ Kelly 半移行）・P7（auto-halt）・P2（Zone Doctrine 観測専用）・P4 Soft（α=0.05）・P13（doctrine_alignment レポート初回）。

**通過判定者**: 運用責任者 + モデル責任者 + 思想責任者の三者合議。

**判定証跡パス**: `docs/analysis/evidence/doctrine_integration_gate1_<yyyymmdd>.md`

#### 3.1.1 通過条件

- [ ] P1: ⅛ Kelly 本番反映後 採用ゲート PASS（**加速: 層 B 中期4週 + 層 A 2週** / **標準: 層 A 4週**）
  - [ ] `roi_proxy_corrected ≥ 1.00`
  - [ ] `max_drawdown ≥ -0.20`（複合は -0.30）
  - [ ] `n_bets ≥ 150`
- [x] P1（加速・層 B）: w10–w13 replay で Shadow 4 週相当 PASS — [P1 mid4](../../../analysis/evidence/doctrine_integration_P1_mid4_shadow_merge_go_20260525.md) / [batch JSON](../../artifacts/monitoring/doctrine_layer_a/merge_go_batch_20260525.json)
- [x] P7: auto-halt の 4 トリガがすべて Shadow で正しく発火・非発火を判定できることを確認 — [evidence](../../../analysis/evidence/doctrine_integration_P7_auto_halt_rehearsal_20260525.md)（層 B 12 週 prod/shadow + ユニットテスト）
- [x] P7: `docs/guide/operations-guide.md` に復帰手順（合議のみ）が正本化された — §4.3.4
- [x] P7: **Vol.VI 付録 B 短窓トリガ採否合議（Plan §10 #16）** — **Gate 2 まで見送り**（現行 4 トリガ維持）— [議事録](../../../analysis/evidence/doctrine_integration_s10_16_trigger_council_20260525.md) / [trigger_diff](../../../analysis/evidence/doctrine_integration_P7_trigger_diff_20260525.md)
- [x] P7: 乗数原理（Plan §5.7.0 / runbook §7.0）差分レビュー — 長窓 halt のみ — [multiplier_review](../../../analysis/evidence/doctrine_integration_P7_multiplier_review_20260525.md)
- [x] P7: **shrink 乗数（guardrail_multiplier）** — **2026-06-09 開発実装** · 本番 TOML 自動反映なし — [dev_lane_impl_batch](../../../analysis/evidence/dev_lane_impl_batch_20260609.md)
- [x] P2: `zone_filter_enabled=False` のままで Layer1 OOF Brier が完全一致 — [evidence](../../../analysis/evidence/doctrine_integration_P2_layer1_brier_20260525.md)（構造的不変 + 検証スクリプト PASS）
- [x] P2: `configs/layer1_pure/banned_feature_columns.json` に `rank_ratio` が追加された
- [x] P4 Soft: Gate 1 では **penalty 採用見送り**（実装済み・Optuna 完走・α=0.0 固定）— [P4_soft](../../../analysis/evidence/doctrine_integration_P4_soft_20260525.md) / [Gate1-A3 議事録](../../../analysis/evidence/doctrine_integration_gate1_council_minutes_20260525.md)
- [ ] P13: `doctrine_alignment` ブロックが週次レポートに 2 週以上連続で出力された（**加速: 層 B 2週 replay + 層 A 1週でも可**）
  - [x] **層 B 後期 2 週連続**（w19, w20）— [evidence](../../../analysis/evidence/doctrine_integration_P13_layer_b_streak_20260526.md)（2026-05-26）
  - [x] **層 A forward 1 週以上**（W1=2026w23）— [gate1 forward](../../../analysis/evidence/doctrine_integration_gate1_forward_20260608.md) **2026-06-08**

#### 3.1.2 通過判定結果

- [ ] 判定日時: \***\*\_\_\_\_\*\***
- [ ] 判定者署名: \***\*\_\_\_\_\*\***
- [ ] 判定結果: 通過 / 不通過（一方を選択）
- [ ] 通過の場合: P1 ¼ Kelly フル移行を W5 で実行
- [ ] 不通過の場合: 撤退案を [`doctrine-integration-runbook.md`](./doctrine-integration-runbook.md) §1.7 ロールバック手順に従い実行

### 3.2 Gate 2 — Zone × KL 通過判定（加速: A8 / 標準: W8）

**前提**: P3（signed KL × Zone 6 マス Shadow 完了）・P6（race_type 5 分類 Phase 2 Shadow）・P10（敗因タクソノミー Layer1 学習）・P12（NO_BET 透明化レポート）・P4 Firm α=0.10 候補。

**通過判定者**: 運用責任者 + モデル責任者 + 思想責任者の三者合議。

**判定証跡パス**: `docs/analysis/evidence/doctrine_integration_gate2_<yyyymmdd>.md`

#### 3.2.1 通過条件

- [ ] P3: Cell A-（SKIP_FAVORITE）の skip 件数が事後的に不的中レースであることが確認できた — **2026-05-27 Prod GO 合議 G2-P3-2 waiver**（層 B A- 専用券 0 件・forward W1–W4 再評価）— [P3 minutes](../../../analysis/evidence/doctrine_integration_gate2_p3_council_minutes_20260527.md)
- [ ] P3: Cell B+（BUY）の boost 件数が事後 ROI で改善傾向を示した — 層 B 参考 delta +0.0029 [supplement](../../../analysis/evidence/doctrine_integration_gate2_p3_layer_b_supplement_20260527.md)
- [x] P3: Cell C-（SPURIOUS）の skip 件数が想定範囲内（過剰 skip でない）— 層 B mid4 PASS [shadow_4w](../../../analysis/evidence/doctrine_integration_P3_shadow_4w_20260527.md)
- [ ] P3: Zone 別 Brier・ECE が現行と同等以上 — **2026-05-27 Prod GO 合議 G2-P3-3 waiver**（P2 WF 層 B 参考・forward 週次）— [P3 minutes](../../../analysis/evidence/doctrine_integration_gate2_p3_council_minutes_20260527.md)
- [x] P3: 計算時間制約（現行 × 1.3 以内）を遵守 — 層 B **1.02× PASS** [supplement](../../../analysis/evidence/doctrine_integration_gate2_p3_layer_b_supplement_20260527.md)
- [x] P6: SKIP filter（障害・地方）の効果が 4 週で確認できた — **2026-05-27 部分合議で案 D waiver 可決**（配線確認済み・数値効果は次クォーター forward 待ち；P6 Prod GO は SKIP 週 Shadow まで延期）— [minutes](../../../analysis/evidence/doctrine_integration_gate2_p6_council_minutes_20260527.md) / [pack](../../../analysis/evidence/doctrine_integration_gate2_p6_council_pack_20260527.md) / [supplement](../../../analysis/evidence/doctrine_integration_P6_phase2_shadow_supplement_20260527.md)
- [ ] P6: 採用ゲート `n_bets ≥ 150` を割っていない
- [x] P10: 敗因 SHAP / Gate 2 #8 — **2026-05-27 部分合議 案 B 可決**（**部分充足**: counts 3 列のみ Layer1・pace/position マイナス SHAP；one-hot 6 列は Layer1 除外）— [minutes](../../../analysis/evidence/doctrine_integration_gate2_p10_council_minutes_20260527.md) / [pack](../../../analysis/evidence/doctrine_integration_gate2_p10_council_pack_20260527.md) / [batch](../../../analysis/evidence/doctrine_integration_P10_prev_loss_ablation_batch_20260527.md)
- [x] P12: NO_BET 三発火源内訳が週次レポートで透明化された — **層 B 充足**（2026w06–w14・w19–w21）— [P12 batch §再実施](../../../analysis/evidence/doctrine_integration_P12_no_bet_breakdown_batch_20260527.md) / [w06–w10 修復](../../../analysis/evidence/doctrine_integration_w06_w10_artifacts_remediation_20260527.md) §8（2026-05-27 canonical redo）
- [ ] P4 Firm: Soft 比で ROI 改善 or DD 改善のいずれかを満たす — **層 B gate10 PASS** [firm_bounded](../../../analysis/evidence/doctrine_integration_P4_firm_bounded_20260527.md)（Gate 2 候補=bounded TOML；raw/clip は研究証跡；層 A 正式判定待ち）

#### 3.2.2 通過判定結果

- [ ] 判定日時: \***\*\_\_\_\_\*\***
- [ ] 判定者署名: \***\*\_\_\_\_\*\***
- [ ] 判定結果: 通過 / 不通過
- [ ] 通過の場合: P4 Firm 本番採用、P8 暗黙知導入開始
- [ ] 不通過の場合: P3 を Decision のみで読む構成へ後退、または `kl_theta_high` を 0.05 に下げて再評価

### 3.3 Gate 3 — 暗黙知 + Decision v0.2 通過判定（加速: A9 / 標準: W12）

**前提**: P8（暗黙知 Phase A〜D 完了）・P9（race-meta 学習）・P5 Phase 5.A（v0.2 列実装）・P5 Phase 5.B（v0.2 学習）・P11（Pre-Off DecisionInputContract）。

- [x] P5 Phase 5.A 準備: v0.2 列実装 + parquet export — [prep](../../../analysis/evidence/doctrine_integration_P5_prep_20260527.md)
- [x] P5 Phase 5.B 補足: OOF 5000→15000 行 v0.1 vs v0.2 比較 — [5.B sample](../../../analysis/evidence/doctrine_integration_P5_phase5b_oof_sample_20260527.md)（log_loss + **Brier metrics JSON 記録済**・v0.2 劣化；全 OOF batch / FNR は未）

**通過判定者**: 運用責任者 + モデル責任者 + 思想責任者の三者合議。

**判定証跡パス**: `docs/analysis/evidence/doctrine_integration_gate3_<yyyymmdd>.md`

#### 3.3.1 通過条件

- [x] P8 Phase A: i・ii の SHAP 寄与が Layer1 top-30 に含まれる — rank **19/57** 各 — [SHAP review](../../../analysis/evidence/doctrine_integration_P8_shap_gate3_review_20260527.md)
- [x] P8 Phase B: v・vi・vii の WF スモーク完走 — [v](../../../analysis/evidence/doctrine_integration_P8_distance_change_signed_20260527.md) / [vi](../../../analysis/evidence/doctrine_integration_P8_style_consistency_20260527.md) / [vii](../../../analysis/evidence/doctrine_integration_P8_rest_pattern_20260527.md)（v のみ top-25 SHAP・vi/vii は低寄与）
- [x] P8 Phase B: vi・vii の SHAP 方向が意図と整合（Gate 3 合議）— **低寄与 waiver** — [SHAP review](../../../analysis/evidence/doctrine_integration_P8_shap_gate3_review_20260527.md)
- [x] P8 Phase C: viii・x の WF スモーク完走 — [viii](../../../analysis/evidence/doctrine_integration_P8_prev_time_delta_20260527.md) / [x](../../../analysis/evidence/doctrine_integration_P8_form_peak_index_20260527.md)（Brier 改善・Gate 3 合議は未）
- [x] P8 Phase D: `odds_flow_signed` が Decision v0.2 列に追加され、Layer1 禁止列にも追加された — [8.D](../../../analysis/evidence/doctrine_integration_P8_odds_flow_signed_20260527.md)
- [x] P9: pace_scenario 5 値分類の OOF Brier 記録 — **2026-05-27 部分合議で案 A 可決**（0.328 記録済み；参考 <0.20 はハードゲート対象外・5 値閾値維持・Phase 2 配線 proceed）— [minutes](../../../analysis/evidence/doctrine_integration_gate3_p9_council_minutes_20260527.md) / [pack](../../../analysis/evidence/doctrine_integration_gate3_p9_council_pack_20260527.md) / [Phase 1 evidence](../../../analysis/evidence/doctrine_integration_P9_phase1_20260527.md) / [Brier ablation](../../../analysis/evidence/doctrine_integration_P9_brier_ablation_20260527.md)
- [x] P9: per-horse Layer1 入力に race-meta 出力を入れていない（因果方向保護）— `banned_feature_columns.json` prefix 追加 + [Phase 2 prep](../../../analysis/evidence/doctrine_integration_P9_phase2_prep_20260527.md)
- [x] P9 Phase 2: `predict_race_meta` への学習済み pickle 接続 — [Phase 2 evidence](../../../analysis/evidence/doctrine_integration_P9_phase2_20260527.md)
- [x] P9 Phase 2: `decision_dataset` ビルダから race-meta JOIN (`include_race_meta=True`)
- [x] P9 Phase 2: DECISION READ 01/02 delta 関数配線 — `decision_race_meta_wiring.py`
- [x] P9 Phase 2: Gate 3 DECISION READ 01/02 Shadow スコア寄与評価 — [read_shadow](../../../analysis/evidence/doctrine_integration_P9_read_shadow_20260527b.md)（脚質列同梱後再評価、発火 0 — pace HIGH max<0.50 / READ02 閾値 conservative）
- [x] P5 Phase 5.B: v0.2 入力 LightGBM の OOF Brier が v0.1 より改善 or 同等 — [全 OOF batch](../../../analysis/evidence/doctrine_integration_P5_oof_full_batch_20260527.md) / [pre_off batch](../../../analysis/evidence/doctrine_integration_P5_oof_pre_off_batch_20260527.md)
- [x] P5 Phase 5.B: `false_negative_rate < 5%` を Shadow で確認（層 B・thr≤0.10）— [FNR layer B](../../../analysis/evidence/doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)
- [x] P11: `DecisionInputContract` の `assert_legal_input` が時間軸ガード違反を `ValueError` で投げる — [Pre-Off skeleton](../../../analysis/evidence/doctrine_integration_P11_pre_off_skeleton_20260527.md)
- [x] P11: 直前情報の Decision スコア寄与が 0.20 を超えない — `decision_scorer.apply_pre_off_score_adjustment` + 単体テスト — [connect](../../../analysis/evidence/doctrine_integration_P11_pre_off_connect_20260527.md)
- [x] 凍結項目: 調教タイム系（暗黙知 iii・iv）に着手していない — [P8 kickoff prep](../../../analysis/evidence/doctrine_integration_P8_kickoff_prep_20260527.md)
- [x] **P17 Stage 2 完了**: 新 UI 全画面（PRO ダッシュボード・PRO 1 レース・PLAY 全画面・設定・監視）の Frontend 実装完了、ESLint / Prettier / TypeScript 全 PASS — [evidence](../../../analysis/evidence/doctrine_integration_P17_stage2_frontend_20260526.md)（2026-05-26）。**PR #4 マージ済**（`main` @ `26ec025`）。Storybook は未導入のため **Stage 2 クロージャ時点では延期**（同 evidence §Storybook）

#### 3.3.2 通過判定結果

- [ ] 判定日時: \***\*\_\_\_\_\*\***
- [ ] 判定者署名: \***\*\_\_\_\_\*\***
- [ ] 判定結果: 通過 / 不通過
- [ ] 通過の場合: P4 Hard α=0.20 開始、P5 Stage 2 Shadow 開始、P17 Stage 3 試用準備
- [x] P5 Stage 2 Shadow TOML + portfolio replay — [stage2 sweep](../../../analysis/evidence/doctrine_integration_P5_stage2_shadow_sweep_20260527.md)（16/16 replay OK）
- [x] P5 Stage 2 採用ゲート横断集計 — [adoption gate](../../../analysis/evidence/doctrine_integration_P5_stage2_adoption_gate_20260527.md)（層 B mid4 **gate 未達**・記録済）
- [ ] 不通過の場合: 該当特徴量を撤回（Plan §9 思想ロールバック手順）。P17 のみ不通過の場合は §10 合議事項 #18 で緊急合議（スコープ縮小 or 次クォーター持ち越し）

### 3.4 Gate 4 — Decision 本番起動 + PL 通過判定（加速: A10 / 標準: W16）

**加速でも P5 Stage 3 は層 A 連続4週必須**（Plan §4.7.6）。

**前提**: P4 Hard（α=0.20 結果）・P5 Stage 2 Shadow 完了・P5 Stage 3 合議完了・P9 Decision 連動・P14 Plackett-Luce。

**通過判定者**: 運用責任者 + モデル責任者 + 思想責任者の三者合議。

**判定証跡パス**: `docs/analysis/evidence/doctrine_integration_gate4_<yyyymmdd>.md`

#### 3.4.1 通過条件

- [x] P4 Hard Optuna **50/50 trials 完走** — [hard bounded](../../../analysis/evidence/doctrine_integration_P4_hard_bounded_20260528.md)（2026-05-28・OOF best trial **36** ≈1.056）
- [x] P4 Hard 層 B replay 完走（audit 4/4 PASS）— 正本 JSON `p4_firm_shadow_20260528_hard50.json`
- [x] P4 Hard 層 B **gate10**: **未達**（50t best は mid4 で Firm bounded より ROI/DD 悪化）— **Firm bounded 維持**（Hard 本番置換なし）
- [x] P4 ポートフォリオ Optuna **手法レビュー** — [methodology](../../../analysis/evidence/doctrine_integration_P4_portfolio_opt_methodology_20260528.md)（OOF↔replay 分布不一致・`study.best` と gate10 非連動）
- [x] P4 Hard 層 A / 合議: 思想改訂の要否 — **2026-05-28 案 A 可決**（**思想改訂不要**・Firm bounded 維持・Tenet iv 未発動）— [pending closure minutes](../../../analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md) / [hard bounded](../../../analysis/evidence/doctrine_integration_P4_hard_bounded_20260528.md)
- [x] P4 最適化改善 P4-OPT-1〜4 — **2026-05-28 優先度可決**: **OPT-2 > OPT-4 > OPT-1 > OPT-3**（Gate 4 前目標: OPT-2+4）— [methodology](../../../analysis/evidence/doctrine_integration_P4_portfolio_opt_methodology_20260528.md) / [minutes](../../../analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md)
- [x] **P4-OPT-2** gate10 連動 best 選定 — [opt gate10 evidence](../../../analysis/evidence/doctrine_integration_P4_opt_gate10_20260528.md)（2026-05-28・study best=36 / gate10 best=47）
- [x] **P4-OPT-1** holdout 窓を objective に追加 — [holdout interior evidence](../../../analysis/evidence/doctrine_integration_P4_opt_holdout_interior_20260528.md)（2026-05-28・3t スモーク PASS）
- [x] **P4-OPT-3** Hard interior doctrine penalty — 同上（hard 自動 ON・zone/KL user_attr 記録）
- [x] **P4-OPT-4** trial 1/36/Firm bounded 横並び監査 — [opt gate10 evidence](../../../analysis/evidence/doctrine_integration_P4_opt_gate10_20260528.md)（trial 36 gate10 FAIL・trial 1 PASS）
- [ ] P5 Stage 3: 4 条件すべて満たした — **#1 可決** / **#2–4 延期** — [stage3 minutes](../../../analysis/evidence/doctrine_integration_P5_stage3_council_minutes_20260528.md)（D1-R1 待ち）
- [ ] P5 本番反映後 4 週で `false_negative_rate < 5%` を維持
- [ ] P9: race-meta の DECISION READ 01 / 02 が Decision スコア寄与に貢献
- [x] P14: `joint_distribution_mode` / `plackett_luce_mc_samples` を PortfolioParams に追加（既定 independent）— [PL connect](../../../analysis/evidence/doctrine_integration_P14_portfolio_pl_connect_20260527.md)
- [x] P14: 層 B ベンチマーク実行 — [benchmark](../../../analysis/evidence/doctrine_integration_P14_pl_shadow_benchmark_20260527.md)（**0.91× — 1.3× 制約 PASS**）
- [x] P14: `joint_distribution_mode="plackett_luce"` EV 比較 evidence 保存 — [weekly EV replay](../../../analysis/evidence/doctrine_integration_P14_pl_weekly_ev_replay_20260527.md)（**EV 改善なし**・**案 A waiver 可決** — independent 既定維持 — [minutes](../../../analysis/evidence/doctrine_integration_gate4_p14_council_minutes_20260527.md)）
- [x] **P17 Stage 4 リリース完了**（Plan v2.3 で Gate 4 通過判定の前提に含む）: 新 UI が `frontend/src/app/(operator)/` に昇格（URL `/pro`・`/play`）、旧 UI が `frontend/src/app/legacy/` に隔離、旧 `single_race_opt` 系 API が `410 Gone`、旧統計が `artifacts/legacy_single_race/20260527/` にスナップショット保存、`webui-guide.md` v3.0 Stable — [Stage 4 証跡](../../../analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md) / [運用方針](../../../analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)（PR [#6](https://github.com/fluxrozin/vanguard/pull/6) マージ @ `9711d3f` 2026-05-27）
- [ ] **P17 Stage 5 観察完了**（Plan v2.3 で Gate 4 通過判定の前提に含む）: 新 PRO mode 統計が 1 週分蓄積され、歴史 PLAY 行が週次集計から除外されていること、旧 `single_race_opt` 系 API へのアクセスゼロを運用ログで確認 — [kickoff](../../../analysis/evidence/doctrine_integration_P17_stage5_kickoff_20260527.md)
  - [x] **HTTP 監視 PASS**（Docker 安定後）: Legacy API **410**、`/` **200**、`/legacy` **301**（2026-06-04 legacy UI 削除）、`/play` **301**、歴史 PLAY 行除外 pytest **PASS** — [monitor](../../../analysis/evidence/doctrine_integration_P17_stage5_monitor_20260527.md)（2026-05-27）/ [legacy 削除](../../../analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md) / [PLAY 廃止](../../../analysis/evidence/play_mode_removal_20260604.md) §残務完走（2026-06-04）
  - [x] **本番 legacy 410 挙動** — Access 認証後 smoke **410**；未認証 curl は CF **302**（想定内）— [prod 410 verify](../../../analysis/evidence/doctrine_integration_P17_prod_legacy_410_verify_20260527.md)
  - [ ] **新 PRO 統計 1 週蓄積**（w23 DB 到達待ち）
  - [ ] **本番アクセスログで旧 API ゼロ確認**（forward 週到達後）
- [x] **Gate 4 議事録に明記**: 「新統計での採用ゲート PASS / FAIL 確定は次クォーター四半期合議に持ち越し」（Plan §5.17.6.3）— [stats deferral minutes](../../../analysis/evidence/doctrine_integration_gate4_p17_stats_deferral_minutes_20260528.md) / [handover](../../../analysis/evidence/doctrine_integration_P17_next_quarter_handover_20260527.md)（2026-05-28）
- [ ] 全 16 週のロードマップが完走（または明確な中止判断）

#### 3.4.2 通過判定結果

- [ ] 判定日時: \***\*\_\_\_\_\*\***
- [ ] 判定者署名: \***\*\_\_\_\_\*\***
- [ ] 判定結果: 通過 / 不通過
- [ ] 通過の場合: 完走レポート作成、四半期合議で次クォーター計画策定、Plan §11.3 アーカイブ手順実行
- [ ] 不通過の場合: 中止判断、未完了 Phase を `docs/history/` に「未到達」として記録

## 4. 合議事項チェックリスト（Plan §10 24 件）

各合議事項について、合議実施日・結論・正本反映先を記録する。**v2.6 追補**: Doctrine Vol.III §07 / Vol.IV §07 拡張 / Vol.VI §06–§08 拡張の同期に伴い #19（最大連敗事前開示 UI）・#20（裁量枠隔離）・#21（戦術プリセット切替タイミングの doctrine/実装乖離）を新規追加した。3 件いずれも本期は持ち越し判定であり、次クォーター四半期合議の議題として登録する。**2026-05-28 追補**: #22（層 B+ 強化・forward 代替禁止）を [改定案](./doctrine-integration-plan-amendment-4.7-layer-b-plus.md) に基づき起票。

**論点整理（合議前）**: [doctrine_integration_s10_council_brief_20260525.md](../../../analysis/evidence/doctrine_integration_s10_council_brief_20260525.md)  
**第 1 回合議（2026-05-25）**: [議事録](../../../analysis/evidence/doctrine_integration_s10_council_minutes_20260525.md)

### 4.17 Gate 1 前合議（加速・セッション A/B）

- [x] 合議準備パックを三者に配布した — [pack](../../../analysis/evidence/doctrine_integration_gate1_council_pack_20260525.md)
- [x] セッション A（層 A 2週短縮 + ⅛ Kelly Prod GO）を実施した — [議事録](../../../analysis/evidence/doctrine_integration_gate1_council_minutes_20260525.md)
- [x] セッション B（Gate 1 正式）を実施した — **2026-06-23 · 延期可決** — [minutes](../../../analysis/evidence/doctrine_integration_gate1_session_b_council_minutes_20260623.md) · [ballot](../../../analysis/evidence/doctrine_integration_gate1_session_b_council_ballot_20260623.md) — G1-B1 **否決**（W1–W2 prod n_bets=0）· 再開: 採用ゲート **連続 2 週 PASS**

### 4.17a Gate 2 部分合議 — P6 SKIP filter waiver（2026-05-27）

- [x] 合議準備パックを配布した — [pack](../../../analysis/evidence/doctrine_integration_gate2_p6_council_pack_20260527.md)
- [x] 合議実施: 2026-05-27 — [minutes](../../../analysis/evidence/doctrine_integration_gate2_p6_council_minutes_20260527.md) / [ballot](../../../analysis/evidence/doctrine_integration_gate2_council_ballot_20260527.md)
- [x] 結論: **案 D 可決** — 配線確認済み waiver；数値 SKIP 効果は次クォーター forward 待ち；**P6 Prod GO 延期**（SKIP 週 Shadow replay 後）
- [ ] Gate 2 正式判定 — **延期**（層 A forward 待ち）

### 4.17b Gate 3 部分合議 — P9 pace_scenario Brier（2026-05-27）

- [x] 合議準備パックを配布した — [pack](../../../analysis/evidence/doctrine_integration_gate3_p9_council_pack_20260527.md)
- [x] 合議実施: 2026-05-27 — [minutes](../../../analysis/evidence/doctrine_integration_gate3_p9_council_minutes_20260527.md) / [ballot](../../../analysis/evidence/doctrine_integration_gate3_council_ballot_20260527.md)
- [x] 結論: **案 A 可決** — 5 値閾値維持；Brier < 0.20 は参考値のみ；Phase 2 Decision 配線 proceed
- [ ] Gate 3 正式判定 — **延期**（層 A forward 待ち）— [formal prep](../../../analysis/evidence/doctrine_integration_gate3_formal_prep_20260527.md)

### 4.17c Gate 2 部分合議 — P4 Firm DOCTRINE_BOUNDS / w_exacta（2026-05-27）

- [x] 合議準備パックを配布した — [pack](../../../analysis/evidence/doctrine_integration_gate2_p4_council_pack_20260527.md)
- [x] 合議実施: 2026-05-27 — [minutes](../../../analysis/evidence/doctrine_integration_gate2_p4_council_minutes_20260527.md) / [ballot](../../../analysis/evidence/doctrine_integration_gate2_p4_council_ballot_20260527.md)
- [x] 結論: **案 A+B 可決** — raw best は研究証跡；clip + 制約 Optuna 両方必須；Gate 2 候補は bounds 内 replay 勝者
- [x] clip + bounded replay evidence — [P4 firm bounded](../../../analysis/evidence/doctrine_integration_P4_firm_bounded_20260527.md)（bounded 勝者、50 trials 完走）
- [ ] Gate 2 正式判定 — **延期**（層 A forward 待ち）

### 4.17e Gate 2 部分合議 — P10 SHAP 思想整合 / Gate 2 #8（2026-05-27）

- [x] 合議パック起票 — [pack](../../../analysis/evidence/doctrine_integration_gate2_p10_council_pack_20260527.md)
- [x] 合議実施 — [minutes](../../../analysis/evidence/doctrine_integration_gate2_p10_council_minutes_20260527.md) / [ballot](../../../analysis/evidence/doctrine_integration_gate2_p10_council_ballot_20260527.md)
- [x] 結論: **案 B 可決** — counts 3 列のみ Layer1・#8 **部分充足**；one-hot 6 列 Layer1 除外
- [x] counts-only 採用案メモ — [adoption](../../../analysis/evidence/doctrine_integration_P10_counts_only_layer1_adoption_20260527.md)
- [x] 可決後: 母艦 TOML / デフォルトフラグ PR（`20260515` 母艦に P10 counts-only・`allow_prev_loss_one_hot_layer1` ガード）
- [x] `loss_trouble_count_3runs` 符号 — Gate 3 再確認完了（極小プラス・Layer1 **維持**）— [trouble Gate3](../../../analysis/evidence/doctrine_integration_P10_trouble_count_gate3_20260527.md)
- [ ] Gate 2 正式判定 — **延期**（層 A forward 待ち）

### 4.17f Gate 4 部分合議 — P14 PL EV 改善未達 waiver（2026-05-27）

- [x] 合議準備パックを配布した — [pack](../../../analysis/evidence/doctrine_integration_gate4_p14_council_pack_20260527.md)
- [x] 合議実施: 2026-05-27 — [minutes](../../../analysis/evidence/doctrine_integration_gate4_p14_council_minutes_20260527.md) / [ballot](../../../analysis/evidence/doctrine_integration_gate4_p14_council_ballot_20260527.md)
- [x] 結論: **案 A 可決** — `joint_distribution_mode="independent"` 既定維持；PL Shadow 実装保持；EV 改善 #6 は waiver
- [ ] Gate 4 正式判定 — **延期**（層 A forward 待ち）— [formal prep](../../../analysis/evidence/doctrine_integration_gate4_formal_prep_20260527.md)

### 4.17j Gate 4 部分合議 — P17 新統計採用ゲート持ち越し（2026-05-28）

- [x] handover 骨格を配布済 — [handover](../../../analysis/evidence/doctrine_integration_P17_next_quarter_handover_20260527.md)（2026-05-27 起票）
- [x] 合議実施: 2026-05-28 — [stats deferral minutes](../../../analysis/evidence/doctrine_integration_gate4_p17_stats_deferral_minutes_20260528.md)
- [x] 結論: **G4-P17-STATS-1 可決** — 新 PRO 統計の採用ゲート PASS/FAIL 確定は **次クォーター四半期合議**（暫定 2026-09）へ持ち越し；Stage 5 統計 1 週は **2026-06-08 確認済**（[w23 monitor](../../../analysis/evidence/p17_stage5_w23_monitor_20260608.md)）· Gate 4 正式は層 A 4 週待ち
- [ ] Gate 4 正式判定 — **延期**（層 A forward 待ち）— [formal prep](../../../analysis/evidence/doctrine_integration_gate4_formal_prep_20260527.md)

### 4.17i P5 Phase 5.D — Stage 3 合議（2026-05-28）

- [x] 合議準備パックを配布した — [stage3 pack](../../../analysis/evidence/doctrine_integration_P5_stage3_council_pack_20260528.md)
- [x] overlay TOML 起票 — [`portfolio_prod_decision_overlay.toml`](../../configs/portfolio/portfolio_prod_decision_overlay.toml)
- [x] 第一合議実施: 2026-05-28 — [minutes](../../../analysis/evidence/doctrine_integration_P5_stage3_council_minutes_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_P5_stage3_council_ballot_20260528.md)
- [x] 結論: **G4-P5-D0/D2/D3/D4 可決** / **G4-P5-D1 Prod GO 延期**（§5.5.4 #2–4 層 A 4 週待ち）/ thr **0.05** + v0_2 **予定固定**
- [ ] **G4-P5-D1-R1** Prod GO 再合議 — forward 連続4週 PASS 後
- [ ] G4-P5-D1-R1 可決時: `budget_profile_5000_180000.toml` 反映 + Prod GO evidence 起票
- [ ] Gate 4 正式判定 — **延期**（層 A forward 待ち）

### 4.17h P5 / P8 / P11 着手判定合議 — G2-P3-4 フォロー（2026-05-28）

- [x] 合議準備パックを配布した — [pack](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_pack_20260528.md)
- [x] 合議実施: 2026-05-28 — [minutes](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_P5_P8_P11_handover_council_ballot_20260528.md)
- [x] 結論: **HAND-P5-1 / HAND-P8-1 / HAND-P11-1 可決** — 層 B 完了を着手判定 PASS。P5 `decision_score_threshold>0` は **Phase 5.D 延期**（Gate 4 前提）
- [ ] Gate 3 正式判定 — **延期**（層 A forward 待ち）— [formal prep](../../../analysis/evidence/doctrine_integration_gate3_formal_prep_20260527.md)

### 4.17g P3 Prod GO 合議 — kl_filter 本番 ON（2026-05-27）

- [x] 合議準備パックを配布した — [pack](../../../analysis/evidence/doctrine_integration_P3_prod_go_council_pack_20260527.md) / [overlay TOML](../../configs/portfolio/portfolio_prod_kl_overlay.toml)
- [x] 合議実施 — [minutes](../../../analysis/evidence/doctrine_integration_gate2_p3_council_minutes_20260527.md) / [ballot](../../../analysis/evidence/doctrine_integration_gate2_p3_council_ballot_20260527.md)
- [x] 結論: **G2-P3-1 Prod GO 可決** / G2-P3-2〜3 forward waiver 可決 / G2-P3-4 着手判定解禁可決
- [x] 可決後: `best_portfolio_config.toml` kl 3 キー反映 + [P3 prod go evidence](../../../analysis/evidence/doctrine_integration_P3_prod_go_20260527.md) 起票
- [ ] Gate 2 正式判定 — **延期**（層 A forward 待ち）

### 4.17d Gate 3 部分合議 — P9 DECISION READ 01/02 閾値（2026-05-27）

- [x] 合議準備パックを配布した — [pack](../../../analysis/evidence/doctrine_integration_gate3_p9_read_council_pack_20260527.md)
- [x] 合議実施: 2026-05-27 — [minutes](../../../analysis/evidence/doctrine_integration_gate3_p9_read_council_minutes_20260527.md) / [ballot](../../../analysis/evidence/doctrine_integration_gate3_p9_read_council_ballot_20260527.md)
- [x] 結論: **案 A 可決** — Plan §5.9.3 閾値維持；Shadow 発火 0 は配線確認済み waiver；寄与評価は Gate 4 / P5 Stage 2 Shadow 移管
- [ ] Gate 3 正式判定 — **延期**（層 A forward 待ち）— [formal prep](../../../analysis/evidence/doctrine_integration_gate3_formal_prep_20260527.md)

### 4.1 #1 命名統一（Track A/B/C か Stage1/Meta/Portfolio か）

- [x] 合議実施: 2026-05-25
- [x] 結論: Vanguard 正本は Stage1/Meta/Portfolio。Track A/B/C は Doctrine 翻訳表のみ
- [x] 翻訳辞書（Plan §11.4）を `docs/README.md` §7 に転記

### 4.2 #2 Zone 境界・signed KL の `theta_high`/`gamma`・`DOCTRINE_BOUNDS`

- [x] 合議実施: 2026-05-25
- [x] 結論: 境界 0.25/0.60・DOCTRINE_BOUNDS 現行値確定。観測期 anchor 違反は警報のみ。theta/gamma は P3 まで据置
- [x] 観測期ルールを `docs/guide/operations-guide.md` §4.3.2 に正本化
- [x] Gate 2 前 WF 集計 evidence — [P2 zone_share WF](../../../analysis/evidence/doctrine_integration_P2_zone_share_wf_20260525.md)
- [x] 四半期合議で walk-forward 集計に応じて anchor を調整 — [anchor 再合議 2026-05-25](../../../analysis/evidence/doctrine_integration_P2_anchor_review_20260525.md)（**現行維持**）

### 4.3 #3 bankroll 更新ルール

- [x] 合議実施: 2026-05-25
- [x] 結論: `operations-guide.md` §4.3.1 を bankroll 正本とする。2.0× 上限は四半期見直し
- [x] 採用案を `docs/guide/operations-guide.md` §4.3.1 に正本化（合議確定注記追記済み）
- [x] `bankroll_log.jsonl` 更新スクリプト — `scripts/update_kelly_bankroll.py` / `uv run task analysis:update-kelly-bankroll`
- [x] W0 初回ログ — `artifacts/monitoring/bankroll_log.jsonl`（2026-05 bootstrap, initial=857000）

### 4.4 #4 Defense/Core/Satellite ラベル追加可否

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: **保留**（Optuna penalty / DOCTRINE_BOUNDS で代替）

### 4.5 #5 PAT 5 方式翻訳 Pure Function の準備可否

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: 準備のみ可。本番接続は実発注解凍まで禁止

### 4.6 #6 調教タイム系特徴量の解凍タイミング

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: P8 暗黙知 iii・iv は導入しない

### 4.7 #7 A2 棄却項目の再挑戦条件

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: P5-1 異種モデル ensemble 完了まで凍結
- [x] 条件を `docs/spec/feature-selection-protocol.md` §6.1 に明確化

### 4.8 #8 Decision 配線の責任分界

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: 純粋関数モジュール共有（`zone.py` 実装済みを前例）

### 4.9 #9 中止判定の主体

- [x] 合議実施: 2026-05-25
- [x] 結論: Gate 単位三者合議。**3 Gate 連続不通過**でロードマップ中止を検討
- [x] `docs/guide/operations-guide.md` §4.3.3 に正本化

### 4.10 #10 brier_per_zone / ece_per_zone / shap_direction_consistency の採用ゲート追加

- [x] 合議実施: **2026-05-28** — [pending closure minutes](../../../analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md)（**S10-10**）
- [x] 結論: **案 A 可決** — 3 指標を採用ゲート**候補**として原則承認。数値閾値・`operations-guide.md` §4 正本反映は **Gate 2 正式通過後**（暫定 **2026-08-18 週**）
- [x] 次回日程 — [deferred schedule](../../../analysis/evidence/doctrine_integration_s10_deferred_council_schedule_20260525.md)（閾値確定: **2026-08-18 週**）

### 4.11 #11 機会損失の意図的受容（受容項目 #16）の運用責任者教育

- [x] 合議実施: **2026-05-28** — [pending closure minutes](../../../analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md)（**S10-11**）
- [x] 結論: **案 A 可決** — Vol.IV §02-a + P12 三発火源の **1 ページ運用ブリーフ**を **2026-08-04 週**配布目標
- [x] 次回日程 — 同上（配布: **2026-08-04 週**・W6 四半期中間）

### 4.12 #12 思想と数値の最終決闘での仲裁者

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: Hard α=0.20 で ROI 低下時は思想改訂（Tenet iv）。W13 で最終確認

### 4.13 #13 現在地トレース（Plan §2.5）のレビュー頻度・記録様式

- [x] 合議実施: **2026-05-28** — [pending closure minutes](../../../analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md)（**S10-13**）
- [x] 結論: **案 A 可決** — **四半期 1 回**レビュー。記録 = checklist §4.22 行 + `quarter_<yyyymm>_present_position.md`
- [x] 次回日程 — [deferred schedule](../../../analysis/evidence/doctrine_integration_s10_deferred_council_schedule_20260525.md)（初回 Q3: **2026-09-15 週**）

### 4.14 #14 P17 Operator UX 理由ラベル文言体系・上書き機能の可否

- [x] 合議実施: 2026-05-25（暫定）
- [x] 結論: 理由ラベル 1:1 対応。上書き機能は本期実装しない
- [x] W5 までに `docs/spec/webui-guide.md` / `frontend/src/constants/no-bet-labels.ts` に正本化 — [P16 Stage0 evidence](../../../analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md)（**Draft**）
- [x] P17 Stage 4 リリースで `webui-guide.md` Status を Stable に格上げ（v3.0、Plan v2.3）— 2026-05-27

### 4.15 #15 DD 期間・回復時間の閾値（Plan §9.1.2）

- [x] 合議実施: **2026-05-28** — [pending closure minutes](../../../analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md)（**S10-15**）
- [x] 結論: **案 A 可決** — DD 長さ **8 週** / 回復 **3 倍** **維持**。計測起点 = 採用ゲート baseline。zone_share anchor 外れは独立警報
- [x] 次回日程 — [deferred schedule](../../../analysis/evidence/doctrine_integration_s10_deferred_council_schedule_20260525.md)（正本反映: **2026-08-04 週**・`methodology-and-metrics.md` §5）
- [x] 合議パック入力ドラフト — [#15 DD brief](../../../analysis/evidence/doctrine_integration_s10_15_dd_threshold_brief_20260527.md)（P2 zone_share WF 引用・8 週 / 3 倍暫定維持案）

### 4.16 #16 Vol.VI 付録 B 短窓トリガ採否（Plan §10 #16）

- [x] 合議実施: **2026-05-25**（Gate 1 セッション A 後続）
- [x] 結論: **短窓 3 種は Gate 2 まで見送り**（現行 4 トリガ維持）
- [x] 比較表 evidence — [P7_trigger_diff](../../../analysis/evidence/doctrine_integration_P7_trigger_diff_20260525.md)
- [ ] 採用の場合（Gate 2 再合議時）: `auto_halt.py` シグネチャ拡張（shrink multiplier フィールド）・runbook §7 / Plan §5.7.4 改訂

### 4.17 #17 P17 影響プレビュー UI（Vol.VI §04）実装方針

- [x] 合議実施: **2026-05-26**（Plan v2.3 §5.17.4 確定済み・実装は Stage 1–2 で完了）
- [x] 結論: **preview / commit 2 段階分離・`preview_hash` 必須（422）・設定画面 2 段階ガード** — [Stage1 API](../../../analysis/evidence/doctrine_integration_P17_stage1_api_20260526.md) / `v2-portfolio-settings.tsx`
- [x] 採用案（API 部分）: `POST /api/portfolio/mutation/preview` / `commit` 新設、preview と commit 分離・`preview_hash` 必須（422）— PR #3 / [Stage1 evidence](../../../analysis/evidence/doctrine_integration_P17_stage1_api_20260526.md)
- [x] 採用案（UI 部分）: 設定画面の 2 段階ガード（プレビュー → 確定）— P17 Stage 2 — `v2-portfolio-settings.tsx`（2026-05-26）
- [x] **follow-up（2026-05-26）**: PRO 設定 UX — `GET /api/portfolio/budget`、effective 予算 merge、有効値サマリ・プリフィル、日本語ラベル、`bankroll_delta` UI 削除、1 画面フォーム（タブ廃止・差分自動判定）— [§9.4.1–§9.4.3](../../../spec/webui-guide.md#941-予算設定の正本レイヤfollow-up-2026-05-26) / §6.3
- [x] **follow-up（2026-05-26）**: mutation 書込を `var/` へ移行（Docker `artifacts` ro による preview 500 修正）— [§9.4.4](../../../spec/webui-guide.md#944-pro-mutation-ランタイム書込docker-follow-up-2026-05-26) / §6.3.5
- [x] 正本反映（webui）: `docs/spec/webui-guide.md` §9.3–§9.5（Stage 0b **Frozen**）— [§9](../../../spec/webui-guide.md#9-v30-draft--設計凍結p17-stage-0b)
- [x] 正本反映（api）: `docs/spec/api-and-data-contract.md` §4.13–§4.14 / §6.3 — Stage 1 実装済み（2026-05-26）
- [x] 正本反映（api follow-up）: §4.14 / §6.3 — `GET /api/portfolio/budget`・effective merge・`PortfolioBudgetSnapshot`（2026-05-26）

### 4.18 #18 **P17 Web UI 全面新設計の着手判定**（v2.3 改訂）

- [x] **合議実施: 2026-05-25**（Stage 0a 着手判定）
- [x] 結論: **着手可決**（全面凍結・統計リセット・16 週リリース方針を確認）
- [x] **採用案（v2.3 で確定済み）**: 既存 Web UI 全面凍結・`single_race_opt` 廃止・統計は新 PRO mode 起点でリセット・本期 16 週でリリース（Stage 0a W1–W2、Stage 0b W3–W4、Stage 1 W5–W8、Stage 2 W9–W13、Stage 3 W14、Stage 4 W15、Stage 5 W16）— [kickoff pack](../../../analysis/evidence/doctrine_integration_P17_kickoff_pack_20260525.md)
- [x] **Stage 0b 設計凍結合議**（W4 / A2 まで）: PRO/PLAY フロー・影響プレビュー UX・理由ラベル UI・shrink 表示・統計連続性方針を凍結 PR で承認 — 2026-05-26 可決 — [§9 Frozen](../../../spec/webui-guide.md#9-v30-draft--設計凍結p17-stage-0b) / [minutes](../../../analysis/evidence/doctrine_integration_P17_stage0b_council_minutes_20260526.md)
- [x] **W13 緊急合議**（Stage 2 遅延時のみ）— **発動条件不成立**（Stage 2 完了済）— 合議不要 — 同上
- [x] **新統計採用ゲート評価**: Stage 5 観察 1 週のみでは n_bets ≥ 150 を満たさない可能性が高いため、Gate 4 通過判定では「P17 リリース完了 + 新統計 forward 観察体制確立」までを射程とし、新統計での採用ゲート PASS / FAIL 確定は次クォーター四半期合議に持ち越す — §3.4.1 / Plan §5.17.6.3 / `operations-guide.md` §5.2.0.2 項 5
- [x] 器分離原則の確認: 別ストレージ（`var/play_mode/<session_id>/`）・旧統計スナップショット（`artifacts/legacy_single_race/<yyyymmdd>/`）・本格モード統計への混入禁止・MILP エンジン共有 — [§9.2 vessel 分離](../../../spec/webui-guide.md#92-vessel-分離)
- [x] 正本反映: `webui-guide.md` v3.0 Stable / `operations-guide.md` §5.2.0 / **`system-design.md` §5.1 器分離** — [§5.1](../../../spec/system-design.md#51-成果物契約)（2026-05-27）

### 4.19 #19 **最大連敗・最長低迷期間の事前開示 UI**（v2.6 同期・Vol.IV §07 拡張 心理吸収三装置 (b)）

Doctrine Vol.IV §07 拡張で言語化された心理吸収三装置のうち (b)「最大連敗・最長低迷期間の事前開示」を P17 Stage 2 follow-up に組み込むか、次クォーター四半期合議へ持ち越すかを決定する。

- [x] 合議準備パック配布 — [P17 UI pack](../../../analysis/evidence/doctrine_integration_P17_ui_council_pack_20260528.md) 論点 **UI-19**（2026-05-28）
- [x] 合議実施: **2026-05-28** — [P17 UI minutes](../../../analysis/evidence/doctrine_integration_P17_ui_council_minutes_20260528.md)（**UI-19 案 A 可決 · 延期**）
- [x] **前倒し正式 GO**: **2026-06-09** — [quarterly psych minutes](../../../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md)
- [x] 結論: **正式 GO** · `hit_rate_context` を正本とし連敗表示は補助
- [x] 着手判定の前提整備:
  - [x] 戦術プリセット別バックテスト最大連敗・最長低迷期間の正本テーブル（`methodology-and-metrics.md` §3.5 拡張 + `preset_streak_reference` / MILP artifact 再生成 2026-05-28）
  - [x] UI 開示位置: **`ProRaceTacticField` 直下**（2026-06-09 合議）
  - [x] 文言テンプレート: `想定最大連敗（過去検証）: 最大 N レース · …`（2026-06-09 合議）
  - [x] 的中率閾値: `methodology-and-metrics.md` §3.5 正式採用（2026-06-09 合議）
- [x] 本実装: `ProRaceTacticField` 連敗ヒント — **2026-06-09 正式 GO**
- [x] 不採用（本期）: 数値開示のみで `hit_rate_context` を置き換える案は採用しない
- [x] 暫定テーブル起票タスク — [UI minutes §5](../../../analysis/evidence/doctrine_integration_P17_ui_council_minutes_20260528.md) で承認済み

### 4.20 #20 **裁量枠の隔離**（v2.6 同期・Vol.IV §07 拡張 心理吸収三装置 (c)）

Doctrine Vol.IV §07 拡張で言語化された心理吸収三装置のうち (c)「裁量枠の隔離」（週次総資金 1% 以内・本格モード統計に混入させない）を新規実装するか、現行の OVERRIDE_LOSS 記録による吸収を継続するかを決定する。**2026-06-09 合議で案 A 正式 GO**。

- [x] 合議準備パック配布 — [P17 UI pack](../../../analysis/evidence/doctrine_integration_P17_ui_council_pack_20260528.md) 論点 **UI-20**（2026-05-28）
- [x] 合議実施: **2026-05-28** — [P17 UI minutes](../../../analysis/evidence/doctrine_integration_P17_ui_council_minutes_20260528.md)（**UI-20 案 A 可決 · 構想のみ**）
- [x] **前倒し正式 GO**: **2026-06-09** — [quarterly psych minutes](../../../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md)
- [x] 結論: **案 A 正式採用** — `var/discretionary_budget/` · OVERRIDE_LOSS 並行継続
- [x] **開発 vessel（2026-06-09）**: `discretionary_budget.py` · API/UI 配線 — [dev_lane_impl_batch](../../../analysis/evidence/dev_lane_impl_batch_20260609.md)
- [x] 採用案 A: `var/discretionary_budget/<week>/` ledger vessel — **正式 GO**（2026-06-09）
- [x] 採用案 B: `pro_race_tactic = "discretionary"` — **否決**
- [x] 統計: **`mvp_weekly` / n_bets 非混入**（2026-06-09 合議確認）
- [x] 器分離: `system-design.md` §7.3 に第 3 vessel は**追記しない**（2026-05-28 · 2026-06-09 維持）

### 4.21 #21 **戦術プリセット切り替えタイミングの doctrine と実装の乖離整合**（v2.6 同期・Vol.III §07 / Vol.VI §08 拡張）

Doctrine Vol.III §07 切替規律表は「セッション開始時／週の区切り」を推奨し「レース中／日中途中」を不可としているが、現行実装では `pro_race_tactic` をレース毎に変更可能である。この乖離をどう整合させるか決定する。

- [x] 合議準備パック配布 — [P17 UI pack](../../../analysis/evidence/doctrine_integration_P17_ui_council_pack_20260528.md) 論点 **UI-21**（2026-05-28）
- [x] 合議実施: **2026-05-28** — [P17 UI minutes](../../../analysis/evidence/doctrine_integration_P17_ui_council_minutes_20260528.md)（**UI-21 案 A＝整合案 C 正式可決**）
- [x] **再確認**: **2026-06-09** — [quarterly psych minutes](../../../analysis/evidence/doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md)（閾値 **同一日 ≥3 戦術** を明文化）
- [x] 結論: **整合案 C** — レース毎変更を許容、週次 `tactic_switch_review_required` で監視のみ
- [x] 整合案 A（セッション固定実装）: **本期否決**
- [ ] 整合案 B（Doctrine「推奨/許容」2 段階化）: **次クォーター候補**（必須ではない）
- [x] 整合案 C: 週次監視 + 四半期レビュー — [P13 evidence](../../../analysis/evidence/doctrine_integration_P13_tactic_switch_review_20260527.md)
- [x] C 実装: `tactic_switch_review_required` — `doctrine_alignment.py`（2026-05-26）
- [x] doctrine / UI: §9.4.5.3 推奨される使い方 — `webui-guide.md`（2026-05-26）

### 4.27 #23 **戦術プリセット製品哲学 — リスクダイヤル**（2026-05-28 可決）

ゼロベース検討のうえ、戦術プリセットを **リスクダイヤル**（② 賭け金層のみ）とするか、**買い方の型**（③ 券種マトリクス実装）とするかを決定する。

- [x] 合議実施 — [minutes](../../../analysis/evidence/doctrine_integration_s10_23_tactic_risk_dial_council_minutes_20260528.md)（**2026-05-28**）
- [x] 結論: **案 A 可決** — **リスクダイヤル**（§10 #23 時点。2026-05-30 v2 で `TacticProfile` に ②③ 統合）
- [x] 結論: **案 B 否決** — §10 #23 時点（後続で TacticalPolicy 実装により ③ 接続 → **2026-05-30 v2 で TacticProfile 正本化**）
- [x] 文書同期: `webui-guide.md` §9.4.5.2 / §9.4.5.2a · `optimization-design.md` §10.7 · Plan §5.17.6.5 / §8.2 / §10 #23
- [x] **TacticalPolicy 実装** — [impl](../../../analysis/evidence/doctrine_integration_tactical_policy_impl_20260528.md) · `tests/unit/services/test_tactical_policy.py`（legacy 経路）
- [x] OOF 層 O 証跡 — [preset BT rerun](../../../analysis/evidence/doctrine_integration_tactical_policy_preset_bt_20260528.md)（2026-05-28 版）
- [x] **TacticProfile v2 再設計** — Phase 1a–2c · OOF 再 BT · Gate 2 条件付き GO — [OOF v2](../../../analysis/evidence/tactic_preset_redesign_oof_20260530.md) · [plan](../tactic-preset/tactic-preset-redesign-plan.md)（2026-05-30）
- [x] §10 **#24** 合議 — **案 A 可決** — [minutes](../../../analysis/evidence/doctrine_integration_s10_24_preset_layer_c_council_minutes_20260528.md)
- [x] `T_preset` evidence 固定 — **2026-05-28** — [T_preset](../../../analysis/evidence/doctrine_integration_preset_T_preset_20260528.md)
- [x] 層 C 集計（`race_date >= T_preset` · 戦術別 `n_bets`）— **初回実行** n_bets=0 · C-2/C-3 未達（想定内）— [evidence](../../../analysis/evidence/doctrine_integration_layer_c_aggregate_20260528.md) · `preset_layer_c.json`
- [ ] §4.27 **v1 数値凍結**合議（C-2/C-3 充足後。制度は #24 可決済み）
- [ ] 次クォーター: 四半期レビュー（層 A forward 併記・マトリクス改訂要否）

### 4.29 #25 **BetTypeSpec 正本化（R#21 · Vol.III §08）**（2026-06-01 可決）

券種別相対1点掛け金を `bet_type_spec.py` で正本化する（C#25）。

- [x] 合議実施 — [minutes](../../../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)（**2026-06-01**）
- [x] 結論: **案 A 可決** — `bet_type_spec.py` 独立 · multiplier のみ · Kelly 優先 · v1 暫定表
- [x] 結論: **案 B 否決** — `TacticProfile` 内包
- [x] 結論: **案 C 否決** — §08 典型点数の定数化
- [x] Plan §5.1.6 反映 · §10 C#25 → 可決済み節へ移動
- [x] spec 転記 — `optimization-design.md` §10.8.2–§10.8.3
- [x] spec 転記 — `webui-guide.md` §9.9.6.2 · `glossary.md` §5 · `system-design.md` §5.3
- [x] 運用転記 — `operations-guide.md` §4.3.5
- [x] `bet_type_spec.py` 実装 + `_compute_bet_amount(bet_type=...)` 配線（2026-06-02）
- [x] 層 B replay 証跡 — [evidence](../../../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_20260602.md)（**2026-06-02 · FAIL** · w10–w13）
- [x] FAIL 後改定合議 — **案 B 可決** [minutes](../../../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_v1_1_council_minutes_20260602.md) · [pack](../../../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_layer_b_fail_council_pack_20260602.md)
- [x] 層 B 再 replay（v1.1）— [evidence](../../../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md)（**FAIL**）
- [x] 案 C 予算中立化設計 — [option C](../analysis/evidence/doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md) · `apply_bet_type_spec_race_stake_profile`
- [x] 層 B replay（案 C · NEUTRAL=1）— [PASS](../analysis/evidence/doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)
- [x] **案 C 採用合議** — [minutes](../../../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md)（v1.1 のみ ON **否決**）
- [x] staging env 反映 — [staging evidence](../../../analysis/evidence/doctrine_integration_bet_type_spec_staging_20260602.md) · `.env` / `docker-compose.dev.yml`（当時の staging compose は Prod GO 後削除）
- [x] WSL 技術 PAT（層 B 再現 + Docker verify）— `bet_type_spec_layer_b_wsl_pat_20260602`
- [x] staging PAT 1 週目視（**2026w23 forward**）— [c25 go2 forward](../../../analysis/evidence/doctrine_integration_bet_type_spec_c25_go2_forward_20260608.md) **2026-06-08** · §4.3.5
- [x] prod GO 合議 — [minutes](../../../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md) · [ballot](../../../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_council_ballot_20260602.md) · [evidence](../../../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md)（**2026-06-02 可決**）
- [x] NAS prod `.env` 反映 + api 再起動 + コンテナ verify — [prod GO evidence](../../../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md)（**2026-06-02** · verify `all_pass=true`）
- [x] R#21 層 B ゲート — 案 C PASS

### 4.28 #24 **プリセット係数キャリブの基準点 T_preset（層 C）**（2026-05-28 可決）

本番の基準点を過去に置き、**カレンダー新週を待たず** §4.27 を合議クローズできるか。層 A・Gate §A 代替は禁止（#22 維持）。

- [x] 合議準備 — [pack](../../../analysis/evidence/doctrine_integration_s10_24_preset_layer_c_council_pack_20260528.md) · [amendment 4.8](./doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md)
- [x] 合議実施 — [minutes](../../../analysis/evidence/doctrine_integration_s10_24_preset_layer_c_council_minutes_20260528.md) · [ballot](../../../analysis/evidence/doctrine_integration_s10_24_preset_layer_c_council_ballot_20260528.md)
- [x] 結論: **案 A 可決** — 層 C 採用、`T_preset=2026-05-28`、Gate 代用禁止
- [x] 結論: **案 B / C 否決**
- [x] Plan §4.7.1b / §8.2 / §10 #24 反映
- [x] `optimization-design.md` §10.7 層 C 追記
- [x] §4.27 v1 **数値凍結は延期**（C-2/C-3 未達 — 二段階クローズ）

### 4.26 #22 **層 B+ 強化・forward（層 A）代替禁止**（Plan §4.7 改定 — 2026-05-28 起票）

カレンダー週待ちを過去週 replay で置き換えないことを Plan 上に固定し、待機期の **層 B+** 補強 replay を公式化する。

- [x] 改定案起票 — [amendment](./doctrine-integration-plan-amendment-4.7-layer-b-plus.md)
- [x] 合議準備パック配布 — [pack](../../../analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_pack_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_ballot_20260528.md)
- [x] 合議実施 — [minutes](../../../analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md)（**2026-05-28**）
- [x] 結論: **案 A 可決** — 層 B+ 採用 + forward §A 代用 **禁止**
- [x] Plan §4.7.1a / §4.7.6 追記 + §10 #22 行追加
- [x] runbook §0.8.4 待機期ルーチン追記
- [x] w19/w20 試行を層 B+ 観測事例として cross-link（[amendment](../../../analysis/evidence/doctrine_integration_forward_week_amendment_20260525.md) / [revert](../../../analysis/evidence/doctrine_integration_forward_week_revert_20260525.md) / [S10-22 minutes](../../../analysis/evidence/doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md)）
- [x] **B+-4** prod TOML 後 w10–w13 再 replay — [evidence](../../../analysis/evidence/doctrine_integration_layer_b_plus_prod_post_p3_go_20260528.md)（**2026-05-28**）
- [x] **B+-3** 後期ストラタ w18–w21 再 replay — [evidence](../../../analysis/evidence/doctrine_integration_layer_b_plus_late_strata_w18_w21_20260528.md)（**2026-05-28**）
- [x] **B+-5** P5 disagreement / FNR 再集計 — [evidence](../../../analysis/evidence/doctrine_integration_P5_layer_b_plus_reaggregate_20260528.md)（**2026-05-28**）
- [x] **B+-7** Gate 2–4 正式下書き起票 — [G2](../../../analysis/evidence/doctrine_integration_gate2_formal_draft_20260528.md) / [G3](../../../analysis/evidence/doctrine_integration_gate3_formal_draft_20260528.md) / [G4](../../../analysis/evidence/doctrine_integration_gate4_formal_draft_20260528.md)（G1 は既存）
- [x] **任意バッチ（データ待ち）**: P17 HTTP 再監視 · B+-4 refresh · P4-OPT 2>4 再検証 — [optional](../../../analysis/evidence/doctrine_integration_optional_items_complete_20260528.md)（**2026-05-28**）

### 4.23 P17 UI フォローアップ合議（2026-05-28 パック起票）

Stage 3b 残タスク完了確認と §10 #19–#21 の着手判定を **1 セッション**にまとめる。

- [x] 合議準備パックを配布した — [pack](../../../analysis/evidence/doctrine_integration_P17_ui_council_pack_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_P17_ui_council_ballot_20260528.md)
- [x] 合議実施: **2026-05-28**
- [x] 結論:
  - [x] **UI-P17-1**: Stage 3b フォローアップ完了（PAT / P1 トークン / `/pro/predictions` 含む）— 案 A 可決
  - [x] **UI-19**: 案 **A** — 本実装延期・暫定 BT テーブル準備承認・2026-09 GO/NO-GO
  - [x] **UI-20**: 案 **A** — 本期構想のみ・OVERRIDE 継続・2026-09 再議
  - [x] **UI-21**: 案 **A** — 整合案 C 監視のみ正式可決
  - [x] **UI-P17-2**: Stage 5 観察継続 · legacy 削除は **2026-06-04 完走**（[removal](../../../analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md)）
- [x] 議事録確定 — [minutes](../../../analysis/evidence/doctrine_integration_P17_ui_council_minutes_20260528.md)

### 4.22 現在地トレース履歴（四半期更新）

| 四半期       | `roi_proxy_corrected` | `max_drawdown` | `n_bets` | 推奨アクション | 証跡                                                        |
| ------------ | --------------------- | -------------- | -------- | -------------- | ----------------------------------------------------------- |
| 2026 Q2 初期 | 1.2544                | −0.011         | 152      | shrink         | Vol.V §07-a 2026w18 スナップショット（Plan §2.5）           |
| 例: 2026 Q3  | —                     | —              | —        | —              | `docs/analysis/evidence/quarter_2026q3_present_position.md` |

### 4.24 v2.7 doctrine 同期完了項目（Vol.III §01 / §07 / 付録 III-A / Vol.V 用語集）

レポート [`docs/doctrine/vanguard_doctrine_vol3_means.html`](../../../doctrine/vanguard_doctrine_vol3_means.html) Part III と Doctrine Vol.III の差分を解消する整合化改訂（Plan v2.7・2026-05-28）。doctrine 側のみ実装に追従させる整合化であり、実装側コード変更はない。**Vol.II §02 SCHOOL III の `三連単・WIN5・三連複` 言及・Vol.V §03 構造変化リストの `WIN5 等` 言及はそのまま維持**（合議方針）。レポート §09「分散プリセットの券種階層」は本期取り込み対象外（必要ならば次クォーター合議で追加）。

- [x] **Vol.III §01 八券種役割表のワイド組み込み** — 順序を `単勝・複勝・枠連・馬連・ワイド・馬単・三連複・三連単` に統一・新規ワイドカード（`bet-card honmei` / v 番）を馬連直後に挿入・「三連複（ワイド含む文脈）」表記を「三連複」に整理（[`vanguard_doctrine_vol3_means.html`](../../../doctrine/vanguard_doctrine_vol3_means.html) §01）
- [x] **Vol.III §01 WIN5 を補遺へ分離** — §01 末尾「補遺：特別運用券種」callout として位置づけ（通常 8 券種に含めない・現行実装も WIN5 非対応を明示）
- [x] **Vol.III §01 思想 filter 上限・下限表に `w_wide_min ≥ 0.10` を追加** — 「保守・分散の主力券種。中穴党〜本命党横断の面的カバーの最低限を確保する。」
- [x] **Vol.III §01 6 マス × 8 券種対応表にワイドを組み込み** — A+ TRUST 主役を `複勝・ワイド・馬連`、B+ BUY 主役を `馬連・ワイド・三連複・馬単` に拡張
- [x] **Vol.III §07 戦術プリセット可変要素表の分散セルを補正** — `ワイド・三連複` → `ワイド・馬連・三連複`（馬連を組み込み）
- [x] **Vol.III §07 SPREAD カードの主力券種を同期** — `ワイド・三連複` → `ワイド・馬連・三連複`（カード本文末尾の「Zone B 中位 × ワイド・三連複の組合せで頻度を稼ぐ束」も同期）
- [x] **Vol.III §07 全プリセット × 採用券種マトリクス doctrine 化** — 「切り替えの規律」表直後・エピグラフ直前に新サブセクション追加（8 券種 × 3 プリセット ◎○△✗ + 凡例 callout + CORE callout『三プリセットの券種差別化』）。レポート §08 のセル評価と完全一致
- [x] **Vol.III 付録 III-A の 8 券種一覧表整合** — `ワイド WP` 行を馬連直後に追加（順序を §01 と統一）、WIN5 行を削除、一覧後に「WIN5 は §01 補遺で扱う特別運用券種」の注記段落を追加
- [x] **Vol.V 用語集（L2791）の 8 券種定義同期** — 「単勝・複勝・枠連・馬連・**ワイド**・馬単・三連複・三連単」に修正（Vol.III §01 正本に整合・WIN5 は補遺扱い）
- [x] **Plan §1.1 出典資料表 Vol.III 行の v2.7 追補注記** — 「8 券種役割表（ワイド組み込み・WIN5 は補遺・v2.7 同期）・戦術プリセット（v2.6 同期・採用券種マトリクス v2.7 追補）」
- [x] **Plan §1.1 新節表に Vol.III §01 / §07 / 付録 III-A v2.7 同期行を追加**
- [x] **Plan §3.1 受容地図 #19 末尾に v2.7 追補追記** — 採用券種マトリクス・8 券種ワイド組み込み・分散プリセット馬連補正
- [x] **Plan §5.17.6.5 doctrine 整合表に 2 行追加** — 採用券種マトリクス（v2.7 追補・Vol.III §07）・ワイド組み込み（v2.7 追補・Vol.III §01）
- [x] **Plan §11.5 転記マトリクスに v2.7 同期 2 行を追加** — §3.1 #19 採用券種マトリクス・Vol.III 8 券種ワイド組み込み + 付録 III-A 整合
- [x] **Plan 改訂履歴に v2.7 行（2026-05-28）を追加**
- [x] **Plan §3.1 受容地図 #6「8 券種同時最適化」に v2.7 追補注記** — doctrine 正本順序（ワイド込み）・WIN5 補遺扱いを明示
- [x] **Plan §4.5 パターン適用表 §5.17.6.5 戦術プリセット行に v2.7 追補注記** — 採用券種マトリクス doctrine 化（実装の券種選好と完全整合）
- [x] **Plan §5.17.6.5 冒頭の v2.6 追補注記に v2.7 追補を追加** — 採用券種マトリクス・ワイド組み込み・コード変更不要を明示
- [x] **Plan §8.2 可変条件「戦術プリセット可変パラメータ束」行に v2.7 追補** — 採用券種マトリクスを正本とし、セル評価改訂は四半期合議事項
- [x] **Plan §11.4 命名翻訳辞書に v2.7 用語 3 行追加** — ワイド／採用券種マトリクス／WIN5 補遺
- [x] 採用券種マトリクスの正本転記（`docs/spec/webui-guide.md` v3.0「戦術プリセット doctrine 整合」節 §9.4.5.2a）— 2026-05-28
- [x] 8 券種定義のワイド込み統一（`docs/spec/system-design.md` §5.3 / `docs/spec/glossary.md` §2）— 2026-05-28
- [x] **glossary §3 戦術プリセット v2**（`TacticProfile` 正本）— 2026-05-30

### 4.25 保留事項一括合議（2026-05-28）

Gate 正式（層 A 未到達）・§10 延期 4 件・P4 Hard/OPT・P17 legacy 等を **1 セッション**に集約した。

- [x] 合議準備パックを配布した — [pack](../../../analysis/evidence/doctrine_integration_pending_closure_council_pack_20260528.md) / [ballot](../../../analysis/evidence/doctrine_integration_pending_closure_council_ballot_20260528.md)
- [x] 合議実施: **2026-05-28** — [minutes](../../../analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md)
- [x] 結論 — **Gate 正式 6 件: 延期可決**（`w1_ready=false`、w23–w26 **0 行**）
  - [x] **G1-SESSION-B** / **G1-FORMAL** — w23–w24 連続2週 PASS 後
  - [x] **G2-FORMAL** / **G3-FORMAL** — 層 A 連続2週 PASS 後
  - [x] **G4-FORMAL** / **G4-P5-D1-R1** — 層 A **連続4週** PASS 後（thr **0.05** 予定・本番 **0** 維持）
- [x] 結論 — **§10 4 件: 案 A 可決**（§4.10–§4.15 更新済）
- [x] 結論 — **P4-HARD-DOCTRINE**: 思想改訂**不要**・Firm bounded 維持
- [x] 結論 — **P4-OPT-PRIORITY**: **OPT-2 > OPT-4 > OPT-1 > OPT-3**
- [x] 結論 — **P17-LEGACY-GO** / **P17-STAGE5** / **P6-PROD-GO** / **P1-PHASE-1C** / **UI-P17-P2**: **延期可決**

## 5. 正本同期チェックリスト（Plan §11.1）

各 Phase 完了に伴い、`docs/spec/` 等の正本を同期させる PR を起票する。同期 PR は Phase 完了 PR と分離する（runbook §16.1）。

### 5.1 `docs/spec/system-design.md`

- [x] Plan §0.3 不変条件を §3.1 設計原則に転記（**Vol.VI §02 / §05 由来「乗数原理」を含む 8 原則**）— §3.1.1
- [x] Plan §2 四基底原理採点を新章として転記 — §3.3
- [x] Plan §3.0.4 資金統治の階層フレーム（3 層予算階層・4 層スタック）を §3 設計原則の新節として転記 — §3.4
- [x] Plan §4 和解 4 パターンを新章として転記 — §3.5
- [x] Plan §5.5 Decision 配線の Stage 移行を §4.4 に追記 — §4.4.1
- [x] Plan §5.9 race-meta 層を新章として追記 — §4.5
- [x] Plan §5.13 doctrine_alignment 監視を §6 監視設計に追記 — §6.3
- [x] **Plan §5.13.4 `hit_rate_context` / `tactic_switch_count` フィールド** — §6.3 拡張（2026-05-26）
- [x] **Plan §5.17 P17 PRO/PLAY 2 vessel の器分離原則を新章として追記** — §7.3
- [x] **Plan §5.17 器分離を §5.1 成果物契約にも追記** — §5.1 項 4（2026-05-27）
- [x] Plan §8 不変条件 / 可変条件を §3 設計原則に追記 — §3.1.2
- [x] **予測正本・Meta live**: §9.3 第2段 Meta live ファイル・リアルタイム推論フロー（Stage1→Meta live→Portfolio）・`meta_inference_engine.invalidate_cache()` — [§9.3](../../../spec/system-design.md#93-推論バンドル契約artifactsmodels)（2026-05-26）
- [x] **Plan v2.7: JRA 8 券種正本（ワイド組み込み・WIN5 補遺）** — [§5.3](../../../spec/system-design.md#53-jra-8-券種正本doctrine-v27-同期voliii-01--付録-iii-a)（2026-05-28）
- [x] **§5.3 戦術プリセット v2 正本リンク** — `TacticProfile` / §9.4.5.2a（2026-05-30）

### 5.2 `docs/spec/optimization-design.md`

- [x] Plan §5.1 ¼ Kelly の段階移行ルールを §4 / §5 に追記 — §10.1
- [x] Plan §5.2 Zone Doctrine を新節として追記 — §10.2
- [x] Plan §5.3 signed KL × Zone を新節として追記 — §10.3
- [x] Plan §5.4 doctrine_penalty の数式を §9 詳細式に転記 — §10.4
- [x] Plan §5.14 PL Portfolio を §4.1 に追記 — §10.5
- [x] **Vol.VI 付録 A: 4 層スタック × Vanguard コード参照表**を新節として転記 — §10.6
- [x] **Plan §5.17.6.5 MILP 制約と戦術プリセットの分離原則** — §10.7（2026-05-26）
- [x] **§10.7 TacticProfile v2 正本・OOF BT 方法論・per-tactic selector** — §10.7 追記（2026-05-30）

### 5.3 `docs/spec/layer1-decision-layer-spec.md`

- [x] Plan §5.5 Decision 配線の v0.2 列定義を §2.1 に転記 — [§2.1 v0.2 feature_set 表](../../../spec/layer1-decision-layer-spec.md#21-decision-行スキーマv0-正本v01-オプション) + §2.2 列意味早見
- [x] Plan §5.6 race_type 5 分類と三段スコープを新節に追記 — §5A
- [x] Plan §5.11 DecisionInputContract を §3 に追記 — §3.1

### 5.4 `docs/spec/methodology-and-metrics.md`

- [x] Plan §5.8 暗黙知 10 特徴量を §4 特徴量辞書に追記 — §4.4
- [x] Plan §5.10 敗因タクソノミーを §4 / §5 に追記 — §4.5・§5.5
- [x] Plan §5.13 school_classification 監視指標を追記 — §5.5
- [x] **Plan §5.13.4 `hit_rate_context` 戦術別期待レンジ表** — §3.5（2026-05-26）
- [x] **§3.5 層 O artifact v2 再生成注記**（per-tactic selector · 2026-05-30 OOF 証跡リンク）

### 5.5 `docs/spec/feature-selection-protocol.md`

- [x] Plan §5.8 暗黙知 10 特徴量の ablation 証跡要件を §6 に追記 — §6.2
- [x] Plan §5.10 敗因タクソノミーの 6 値分類を追記 — §6.3
- [x] Plan §5.11 Pre-Off チャネルの時間軸規律を §11 に追記 — §11.8

### 5.6 `docs/spec/future-work-track.md`

- [x] Plan §5.4 Optuna penalty Hard 段階で v2.1 比率と矛盾が出た場合の §4.4 同期手順 — §4.4.6
- [x] **Meta live 推論（リアルタイム経路）**: 中長期トラック追補 §5.5 — [future-work-track §5.5](../../../spec/future-work-track.md#55-追補-meta-live-推論リアルタイム経路2026-05-26)（2026-05-26）

### 5.7 `docs/guide/strategy-and-roadmap.md`

- [x] Plan §7.1 優先度の変更時に同期 — 「Doctrine Integration 優先度」節
- [x] Plan §7.3 Rollback 発火時の凍結項目（合議事項 #6・#7）の改訂 — 同節 Rollback 凍結

### 5.8 `docs/guide/operations-guide.md`

- [x] Plan §5.1.4 bankroll 更新ルール（合議事項 #3）を新節として追記 — §4.3.1
- [x] Plan §5.6 race_type 5 分類の本番投入手順を追記 — §5.5
- [x] Plan §5.7 auto-halt 復帰手順を新節として追記 — §4.3.4
- [x] **Plan §5.7.4 Vol.VI 付録 B トリガ統合表との差分**（短窓トリガ採否合議結果）を auto-halt 節に追記 — §4.2 項 4 注記 / [trigger_diff](../../../analysis/evidence/doctrine_integration_P7_trigger_diff_20260525.md)
- [x] **Plan §5.16.7 影響プレビュー 3 種ミューテーション UX 規律**（パラメータ変更・入出金・一時調整）を新節として追記 — §5.7
- [x] Plan §5.12 三段トリアージのモニタリング運用を追記 — §5.6
- [x] Plan §9 思想ロールバック手順を新節として追記 — §5.8
- [x] **予測正本ポリシー**（採用ゲート vs PRO UI の二層正本）— §5.0（2026-05-26）
- [x] **Meta live 成果物一覧・R5 キャッシュ破棄** — §5.1.1（2026-05-26）
- [x] **予測ソース乖離監査手順** — §5.2.2（2026-05-26）
- [x] **`VANGUARD_UI_PREDICTION_MODE` 本番明示** — §5.0.0.1（2026-05-26）

### 5.9 `docs/guide/execution-backlog.md`

- [x] Plan §7.2 ロードマップの各週タスクをキューに分解（W1 着手前に実施）— [execution-backlog §Doctrine](../../../guide/execution-backlog.md#doctrine-integration-週次キューw1w4)
- [x] **予測ソース乖離監査**コマンド索引・P0-A チェック項目 — [execution-backlog §実行コマンド](../../../guide/execution-backlog.md#実行コマンド)（2026-05-26）
- [x] 各 Phase 完了時にキューを消化マーク — 層 B follow-up（P10 READ / P13 UI / Storybook / §5.1）**2026-05-27 消化** — [execution-backlog §層 B follow-up](../../../guide/execution-backlog.md#層-b-follow-up-キュー消化2026-05-27)

### 5.10 `configs/portfolio/budget_profile_5000_180000.toml`

- [x] Phase 1.B: `staking_mode="fractional_kelly"`・`kelly_fraction=0.125` 反映 — [P1 Prod GO](../../../analysis/evidence/doctrine_integration_P1_prod_go_20260525.md)（2026-05-25 セッション A）
- [x] **P17 follow-up**: UI / mutation API の予算正本として参照。有効値は `active_overrides.toml` とマージ — [§9.4.1](../../../spec/webui-guide.md#941-予算設定の正本レイヤfollow-up-2026-05-26)（2026-05-26）
- [x] **v2 戦術: TacticProfile 正本** — `portfolio-budget.md` §v2 ライブ予測（2026-05-30）
- [ ] Phase 1.C: `kelly_fraction=0.25` 反映
- [ ] P5 Stage 3: `decision_score_threshold` 本番値反映 — overlay 起票済・**G4-P5-D1 延期**（D1-R1 待ち）— [minutes](../../../analysis/evidence/doctrine_integration_P5_stage3_council_minutes_20260528.md)
- [ ] P14: `joint_distribution_mode="plackett_luce"`（採用時）

### 5.11 `artifacts/portfolio_opt/best_portfolio_config.toml`

- [ ] P4 Soft: 新最適化結果に置換 — **見送り**（best=α=0.0、本番 v2.1 config との差分大。[P4 evidence](../../../analysis/evidence/doctrine_integration_P4_soft_20260525.md)）
- [x] P4 Firm: bounded replay 勝者 TOML 起票 — [firm bounded](../../../analysis/evidence/doctrine_integration_P4_firm_bounded_20260527.md)（Gate 2 候補・**本番 prod 未反映**）
- [ ] P4 Firm: 新最適化結果を本番 prod に置換（Gate 2 正式通過後）
- [ ] P4 Hard: 新最適化結果に置換 — **見送り**（層 B gate10 未達・[hard bounded](../../../analysis/evidence/doctrine_integration_P4_hard_bounded_20260528.md) / [methodology](../../../analysis/evidence/doctrine_integration_P4_portfolio_opt_methodology_20260528.md)）

### 5.12 `configs/layer1_pure/banned_feature_columns.json`

- [x] P2: `rank_ratio` を `exact` に追加
- [x] P3: `signed_kl`・`kl_zone_multiplier`・`implied_prob_normalized` を `exact` に追加
- [x] P8 Phase D: `odds_flow_signed` を `exact` に追加 — [8.D](../../../analysis/evidence/doctrine_integration_P8_odds_flow_signed_20260527.md)
- [x] P9: race-meta 出力（`pace_scenario_prob_*`・`track_bias_pred_*`）を `prefix` に追加 — [Phase 2 prep](../../../analysis/evidence/doctrine_integration_P9_phase2_prep_20260527.md)
- [x] P11: `body_weight_today_z` を `exact` に追加 — [connect](../../../analysis/evidence/doctrine_integration_P11_pre_off_connect_20260527.md)

### 5.13 `docs/spec/webui-guide.md`

- [x] P16 Stage 0: Operator UX Doctrine 節を新設（Vol.V §06-a 転写）— §3.4 Draft（v2.3 で P17 統合時に v3.0 全面再構成へ統合予定）
- [x] P16 Stage 0: 理由ラベル文言体系を確定（合議事項 #14 と連動）— [evidence](../../../analysis/evidence/doctrine_integration_P16_stage0_labels_20260525.md)
- [x] P16 Stage 1: API `no_bet_reason_code` 拡張 + portfolio マッピング — `portfolio_no_bet_reason.py` / `prediction.py`（OpenAPI 同期は PR 前に `api:export-openapi`）
- [x] **P17 Stage 0a 画面棚卸し**: 既存 UI 全画面の機能列挙・データ要件・遷移図を `webui-guide.md` v3.0 Draft の付録「現行 UI 棚卸し」節に追記 — [evidence](../../../analysis/evidence/doctrine_integration_P17_stage0a_inventory_20260526.md)（§8.1–§8.5）
- [x] **P17 Stage 0b 設計凍結**: PRO/PLAY 2 vessel・影響プレビュー UX・理由ラベル UI・shrink フェーズ表示・`single_race_opt` 廃止方針・統計連続性方針を v3.0 Draft に統合 — [§9 Frozen](../../../spec/webui-guide.md#9-v30-draft--設計凍結p17-stage-0b) / [minutes](../../../analysis/evidence/doctrine_integration_P17_stage0b_council_minutes_20260526.md)
- [x] **P17 v3.0 ビジュアル方針（Frozen supplement）**: ゼロベース・モバイルファースト・netkeiba 参考（視覚/UX のみ）を §9.8 に追記 — [§9.8](../../../spec/webui-guide.md#98-visual--responsive-design-policy凍結追記) / [evidence](../../../analysis/evidence/doctrine_integration_P17_visual_design_policy_20260526.md)（2026-05-26）
- [x] **P17 §9.8.6 1 レース 2 カラム配置**: モバイル縦積み / PC 横並びを仕様凍結 + `V2RaceDetailLayout` 実装 — [§9.8.6](../../../spec/webui-guide.md#986-1-レース画面--出馬表--予測パネルレスポンシブ配置)（2026-05-26）
- [x] **P17 §9.8.7 カラーモード（ライト固定）**: ダークモードは **非搭載・不実施**（2026-05-28 ユーザー決定。follow-up 再検討も行わない）— [§9.8.7](../../../spec/webui-guide.md#987-カラーモードテーマ)
- [x] **P17 PRO 設定 UX follow-up**: §9.4.1–§9.4.3 — 予算レイヤ・1 画面フォーム・有効値 API — `v2-portfolio-settings.tsx` / `portfolio_mutation_service.py`（2026-05-26）
- [x] **P17 Stage 1 バックエンド配線**: `session_mode` / PLAY セッション / mutation preview-commit / Deprecation ヘッダ — [evidence](../../../analysis/evidence/doctrine_integration_P17_stage1_api_20260526.md)（PR #3）
- [x] **P17 Stage 4 リリース**: `webui-guide.md` v3.0 Stable 格上げ（旧 §3.4 / Operator UX 節を v3.0 に統合済みで吸収）— [evidence](../../../analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md)（2026-05-27）
- [x] **`webui-guide.md` 注記**: 既存 UI 凍結・`single_race_opt` 廃止予告 — §1.1（2026-05-25 追記）
- [x] **採用経路の必須表示**（予測種別・fallback・分前・`realtime_ml_diagnostics`）— §3.2.1（2026-05-26）
- [x] **Dev UI 設計起票** — §9.11 Implemented（Dev-0〜Dev-4）
- [x] **§11.5 戦術プリセット MILP BT（層 O）** — v2 artifact ソース追記（2026-05-30）
- [x] **Plan v2.7: 採用券種マトリクス doctrine 転記** — §9.4.5.2a + §9.4.5.2 整合表 2 行（2026-05-28）
- [x] **§9.4.5 v2 TacticProfile 正本同期** — 数値表・ツールチップ・カバー通過 OFF · `pro-race-tactic.ts` / `pro-race-tactic-field.tsx`（2026-05-30）
- [x] **§7.3 カバー通過 legacy 限定注記** — v2 PRO 戦術は常 OFF（2026-05-30）

### 5.14 `frontend/` 配下

- [x] P16 Stage 0: 理由ラベル定数下書き — `frontend/src/constants/no-bet-labels.ts`
- [x] P16 Stage 1: OpenAPI 型生成完了 — [evidence](../../../analysis/evidence/doctrine_integration_P16_stage1_api_mapping_20260525.md)（`api:export-openapi` + `types:generate:api` 2026-05-25）
- [x] **P17 Stage 2: 新 UI 全画面を `frontend/src/app/v2/` 配下に並走実装**（PRO ダッシュボード・PRO 1 レース・PLAY 全画面・設定画面・監視要約）— [evidence](../../../analysis/evidence/doctrine_integration_P17_stage2_frontend_20260526.md)（2026-05-26）
- [x] **P17 Stage 2: 理由ラベル表示コンポーネント実装**（shadcn/ui の Badge + Tooltip、数値非表示）— `reason-label-badge.tsx`
- [x] **P17 Stage 2: shrink フェーズインジケータ実装**（フェーズ名のみ表示）— `shrink-phase-indicator.tsx`
- [x] **P17 Stage 2: 影響プレビュー UI（設定画面の 2 段階ガード）実装** — `v2-portfolio-settings.tsx`（preview → AlertDialog commit）
- [x] **P17 Stage 2: セッション宣言 UI 実装**（モード選択 `/v2` + vessel 切替 AlertDialog）— `v2/page.tsx` / `v2-nav.tsx`
- [x] **P17 Stage 2: PLAY mode 画面（残額のみ表示・自動セッション終了）実装** — `v2/play/*`
- [x] **P17 Stage 2: 途中切替の明示確認モーダル実装** — `v2-nav.tsx` AlertDialog
- [x] **P17 Stage 2: 一時調整 UI で期限選択必須化**（期限なし永続化を不可能化）— `v2-portfolio-settings.tsx` `temporary_guardrail` 期限必須
- [x] **P17 Stage 2: 監視画面（mvp_weekly + auto-halt 状態）実装** — PRO ダッシュボード `v2-auto-halt-card.tsx` + `v2-monitoring.ts`
- [x] **予測正本ポリシー UI**: 予測種別・fallback・分前の常時表示 — `prediction-source-audit.tsx` / `prediction-source-labels.ts`（2026-05-26）
- [x] **§9.2.1 モード UX 仕様追補**（PRO 既定・PLAY 例外・ユーザー向け表記）— [evidence](../../../analysis/evidence/doctrine_integration_P17_mode_ux_pro_default_20260526.md) / `webui-guide.md` §9.2.1–§9.2.2（2026-05-26）
- [x] **§9.2.1 実装 follow-up**: `/v2` → `/v2/pro` リダイレクト、PLAY 二次導線、ナビから PLAY 常時タブ削除 — `v2/page.tsx` / `v2-nav.tsx` / `play-mode-start-dialog.tsx` / `v2-route-guards.ts`（2026-05-26）
- [x] **§9.9 ユーザー向け表記 follow-up（第 1 弾）**: モード選択・PLAY ハブの平易化 — `v2/page.tsx` / `v2-nav.tsx` / `v2/play/*`（2026-05-26）
- [x] **§9.4.5 v2 予算・戦術**: PRO 有効予算配線、重賞特例無効、`pro_race_tactic` プリセット適用、`ProRaceTacticField` — `prediction_service.py` / `pro-race-tactic-field.tsx`（2026-05-26）
- [x] **§9.4.5.1 戦術 UI follow-up**: 4 択（標準/保守/分散/積極）、見出し「戦術」、カード「予測実行」、`aggressive` 中間プリセット — `webui-guide.md` / `pro-race-tactic.ts` / `prediction_service.py`（2026-05-26）
- [x] **§9.4.5.2–§9.4.5.3 v2.6 doctrine 整合**: 戦術プリセット doctrine 表・推奨される使い方・`V2HitRateContextCard` — `webui-guide.md` / `v2-hit-rate-context-card.tsx`（2026-05-26）
- [x] **戦術プリセット v2 OOF Gate 2（条件付き GO・staging）** — [evidence](../../../analysis/evidence/tactic_preset_redesign_oof_20260530.md) · [plan](../tactic-preset/tactic-preset-redesign-plan.md)（2026-05-30）
- [x] **§9.4.5 v2 TacticProfile Frontend** — `PRO_RACE_TACTIC_HINTS` ツールチップ · `pro-race-tactic-field.tsx`（2026-05-30）
- [x] **見送り理由表記 follow-up**: 「優位性が低い」統一、券種別レイアウト、スナップショットラベル再生成 — `prediction.py` / `no-bet-labels.ts` / `V2PredictionResult`（2026-05-26）
- [x] **予測履歴削除 follow-up**: DELETE+POST 削除 API、スクロール維持、削除済み版 GET 抑止 — `use-v2-race-predict.ts` / `api/[[...path]]/route.ts` — [§9.10](../../../spec/webui-guide.md#910-予測履歴prediction-timeline--pro--play-同等-ux)（2026-05-26）
- [x] **P17 Stage 2 follow-up: PLAY 予測読取 API**（`GET .../play/sessions/.../prediction/*` — PRO と対称）— `play_sessions.py`（2026-05-26）
- [x] **P17 Stage 2 follow-up: 予測履歴 UI（PRO/PLAY 同等）** — `PredictionTimelinePanel` — [§9.10](../../../spec/webui-guide.md#910-予測履歴prediction-timeline--pro--play-同等-ux)（2026-05-26）
- [x] **P17 Stage 2 follow-up: PAT 買い方 v3 統一** — `PatInstructionPanel` — [§9.9.6](../../../spec/webui-guide.md#996-推奨馬券pat-買い方の表示形式)（2026-05-26）
- [x] **P17 Stage 2 follow-up: PLAY 購入分離** — 分析と購入確定/見送り分離 — `api-and-data-contract.md` §4.13（2026-05-26）
- [x] **P17 Stage 2 follow-up: PRO 設定 UX** — `GET /api/portfolio/budget`、有効値表示・プリフィル、1 画面フォーム（タブ廃止）、日本語ラベル — [§9.4.2](../../../spec/webui-guide.md#942-pro-設定画面prosettings--follow-up-2026-05-26)（2026-05-26）
- [x] **P13 思想整合 UI（ダッシュボード統合）** — `V2DoctrineAlignmentPanel` · `v2-doctrine-alignment.ts` · `/pro#doctrine-alignment` · Dev `/dev/pro?section=weekly#doctrine-alignment`（2026-05-28）— [evidence](../../../analysis/evidence/doctrine_integration_P13_dashboard_integration_20260528.md) · [§9.12.7](../../../spec/webui-guide.md#9127-p13-思想整合doctrine_alignmentの載せ方)
- [x] **Storybook 導入** — `@storybook/nextjs-vite` 10.4.1 + 3 stories — [evidence](../../../analysis/evidence/doctrine_integration_P17_storybook_20260527.md)（2026-05-27）
- [x] **P17 Stage 2 follow-up: `/v2/*` ビジュアルリフレッシュ**（§9.8 準拠 — **ライトパレット**・netkeiba 参考パターン。**§9.8.6 1 レース 2 カラム配置は `V2RaceDetailLayout` で実装済**）— [§9.8.6](../../../spec/webui-guide.md#986-1-レース画面--出馬表--予測パネルレスポンシブ配置) / [§9.8.7](../../../spec/webui-guide.md#987-カラーモードテーマ) / [evidence](../../../analysis/evidence/doctrine_integration_P17_visual_design_policy_20260526.md)（Stage 3 試用中または Stage 4 前）
  - [x] **要件書 v1.0 起票・確定**（デザイントークン・netkeiba 参考マッピング・PR 分割計画・全画面 BEFORE/AFTER）— [evidence](../../../analysis/evidence/doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md) / `webui-guide.md` §9.8.8–§9.8.9（2026-05-26）・**PRO/PLAY HEX 確定済**（PRO=`#1e3a8a` 白文字 / PLAY=`#f97316` 黒文字運用必須・evidence §3.1.1a）・**A〜E 一括合議完了**（B-1 roadmap 圧縮 A8〜A10 / B-2 Docker compose 流用 / B-3 Storybook 延期継続 / B-4 single-dev レビュー / B-5 BEFORE スクショ手動撮影 / C-1〜C-5 技術調査確定 / D-1〜D-4 品質基盤確定 — evidence §13 / §14）
  - [x] **PR ①〜④ 実装**（デザイントークン / 共通コンポーネント / PRO 画面 / PLAY 画面）— ブランチ `feat/doctrine-P17-stage3b-visual-refresh` @ `4f28439`〜`9bbd07d`（2026-05-26）
  - [x] **試用中フォローアップ** — edge-to-edge 全幅（`(legacy)/layout.tsx` route group 分離）/ `RaceCardTable` 枠列+馬番列（枠列のみ枠色背景・PC/モバイル共通）— [frontend evidence](../../../analysis/evidence/doctrine_integration_P17_stage3b_frontend_20260526.md) §2（2026-05-26）
  - [x] **UX フォローアップ第 2 弾** — PLAY 残額ヘッダ（`V2PlayBalanceBar`）/ `/play`・`/play/settings` 廃止 / 出馬表予想列 / レース一覧・詳細 UX — [frontend evidence §6](../../../analysis/evidence/doctrine_integration_P17_stage3b_frontend_20260526.md) / `webui-guide.md` §9.2.1a・§9.10.2（2026-05-26）
  - [x] **出馬表 EV 印（予算執行前）** — API `entry_marks` + `mark_basis: pre_budget_ev_win` 導出、フロント `entry_marks` 優先表示、旧スナップショットは §9.10.2 フォールバック — [§9.10.3](../../../spec/webui-guide.md#9103-出馬表予想列--予算執行前-ev-印正本未実装) / [frontend evidence §7](../../../analysis/evidence/doctrine_integration_P17_stage3b_frontend_20260526.md)
  - [x] **要件書 v1.1 + webui-guide §9.8.8/§9.8.9 同期** — 実装記録 §15 / 枠色表示規範 / route group 分離（2026-05-26）
  - [x] **`main` マージ** — PR #5 @ `7b2a09c`（2026-05-27）
  - [x] **Stage 3b フォローアップ合議完了**（PAT / P1 / `/pro/predictions`）— [UI minutes](../../../analysis/evidence/doctrine_integration_P17_ui_council_minutes_20260528.md)（2026-05-28）
  - [x] **§13.5 AFTER スクショ手動撮影** — **不実施**（2026-05-28 ユーザー決定。設計時 BEFORE のみ残存可）
  - [x] **§9.10.4 出馬表×予測履歴の時点整合** — `entry_snapshot` API 保存 + `GET .../snapshot-odds-by-minute` + 履歴切替で `RaceCardTable`/見出しを run 時点に連動（2026-05-29、[§9.10.4](../../../spec/webui-guide.md#9104-出馬表と予測履歴の時点整合実装済) / [API §4.7.1](../../../spec/api-and-data-contract.md#471-予測スナップショット--出馬表時点整合entry_snapshot)）
  - [ ] **§9.8.9 P2 残**（icons barrel 等）— 次クォーター候補（2026-05-28 UI 合議）
- [x] P17 Stage 2: ESLint / Prettier / TypeScript すべて PASS — `uv run task quality:frontend`（2026-05-26）
- [x] **P17 Stage 2: PR #4 マージ** — `main` @ `26ec025`（2026-05-26）
- [x] **P17 Stage 3: 内部試用**（1 週間・DB 不要）— [kickoff](../../../analysis/evidence/doctrine_integration_P17_stage3_trial_kickoff_20260526.md) / [ux review PASS 20260526](../../../analysis/evidence/P17_ux_review_20260526.md)（2026-05-26 完了）
- [x] **P17 Stage 4: ルート昇格** — `frontend/src/app/legacy/` 隔離 + `(operator)/` 昇格（`/pro`・`/play`）、`/v2/*` 恒久リダイレクト — [Stage 4 証跡](../../../analysis/evidence/doctrine_integration_P17_stage4_release_20260527.md)（2026-05-27）
- [x] **P17 Stage 4 follow-up: レガシー内リンク修正** — `race-list` / `legacy/race` / 旧 URL 301（`1c2b721`）— [運用方針 §3](../../../analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md#3-フォローアップ-レガシー内リンクが-pro-に飛ぶ問題1c2b721)
- [x] **P17 本番運用方針（選択肢 A）確定** — 日常 `/pro`・`/play`、レガシーは参照用、UI 削除は Stage 5 後 — [運用方針](../../../analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)（2026-05-27）
- [x] **P17 レガシー UI コード削除** — **2026-05-28 延期可決** → **2026-06-04 完走（AUD-11）** — [removal](../../../analysis/evidence/doctrine_integration_P17_legacy_ui_removal_20260604.md) · [pending closure minutes](../../../analysis/evidence/doctrine_integration_pending_closure_council_minutes_20260528.md)
- [x] **Dev UI（§9.11）Dev-0**: `VANGUARD_DEV_UI_ENABLED` + middleware + `DevLayoutShell` + env off 時 404 — [§9.11](../../../spec/webui-guide.md#911-dev-ui--閲覧専用デバッグ-ui)
- [x] **Dev UI Dev-1**: `/dev/pro/race/[id]` — 共有 PRO 1 レース + `readOnly` + 内部数値パネル（API `session_mode=pro` 固定）
- [x] **Dev UI Dev-2〜3**: `/dev/pro` ダッシュボード・races・settings preview・predictions（思想整合は週次タブ統合 · `/dev/pro/performance` は 301）
- [x] **旧 `/legacy/monitoring` → Dev 週次タブ統合**（CG-1 詳細・推奨 5 週表）— [evidence](../../../analysis/evidence/doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md) · `webui-guide.md` §9.12.8（2026-05-28）
- [x] **Dev UI Dev-4**: API `dev_debug` フィールド（`VANGUARD_DEV_UI_ENABLED` + `X-Vanguard-Dev-Debug: 1` ゲート）
- [x] **性能ダッシュボード Perf-0**: 設計正本 [`performance-dashboard-design.md`](../../../spec/performance-dashboard-design.md) + [`webui-guide.md` §9.12](../../../spec/webui-guide.md#912-性能ダッシュボードperformance-dashboard)（2026-05-28）
- [x] **性能ダッシュボード Perf-1**: Dev `/dev/pro` 週次タブ — CG-1 詳細・推奨 5 週・券種別・ローリング 8 週・traceability（既存 weekly API · §9.12.8）
- [x] **性能ダッシュボード Perf-2**: `performance_dashboard.json` 生成 + `GET /api/monitoring/performance` + Dev タブ UI（設計正本 §15.1 MVP）
- [x] **性能ダッシュボード Perf-3**: Pro ホーム要約カード（verdict・推奨判定のみ・§9.3 準拠）— [impl](../../../analysis/evidence/doctrine_integration_P17_performance_dashboard_impl_20260528.md)（2026-05-28）
- [x] **性能ダッシュボード Perf-4**: モデル性能タブ・条件別・リスク・グラフ・Pro 強い条件 1 行 — [合議](./../../docs/analysis/evidence/doctrine_integration_Perf4_council_minutes_20260528.md) / [impl](../../../analysis/evidence/doctrine_integration_Perf4_impl_20260528.md)（2026-05-28）
- [x] **性能ダッシュボード プリセット BT**: single_race MILP 4 プリセット OOF 再シミュレーション + ダッシュボード配線（Approach A は UI 非表示・研究用 artifact のみ）
- [x] **性能ダッシュボード Perf-5 拡張**（2026-05-28）: 競馬場×距離 条件別 slice / Recharts 収支グラフ / UI-19 暫定連敗テーブル（`preset_streak_reference` + `methodology-and-metrics.md` §3.5）

### 5.15 `docs/spec/methodology-and-metrics.md`（DD 4 視点）

- [x] Plan §3.0.3 DD 4 視点フレーム（深さ・長さ・回復速度・閾値）を §5 評価軸に転記 — §3.4
- [x] DD 期間・回復時間の閾値（合議事項 #15）を確定し本書に明記 — §3.4（暫定 8 週 / 3 倍・Gate 2 前 WF 見直し）

### 5.16 `var/play_mode/`（P17 PLAY ランタイムストレージ）

- [x] **P17 Stage 1: `var/play_mode/{session_id}/` ディレクトリレイアウト**を作成（本格モード集計と分離）— PR #3
- [x] **P17 follow-up: PLAY 予測 JSON** — `{session_id}/predictions/{race_id}/{prediction_version}.json` + 読取 API（2026-05-26）

### 5.16b `var/predictions/`（PRO 予測スナップショット）

- [x] **Docker bind mount** — `./var:/app/var`（`docker-compose.yml`）。再起動後も PRO `latest` / `snapshots` で復元
- [x] **v3 予測履歴 UI** — PRO/PLAY 共通 `PredictionTimelinePanel`（§9.10）

### 5.16d `var/portfolio_runtime/`・`var/portfolio_mutation_previews/`（PRO 設定 mutation 書込）

- [x] **runtime override** — `VANGUARD_PORTFOLIO_RUNTIME_OVERRIDE_PATH`（既定 `var/portfolio_runtime/active_overrides.toml`）。UI commit 先
- [x] **preview 一時保存** — `VANGUARD_PORTFOLIO_MUTATION_PREVIEW_DIR`（既定 `var/portfolio_mutation_previews/`）。`artifacts/` ro 回避（2026-05-26）
- [x] **Docker compose 配線** — `docker-compose.yml` env + `./var` bind mount — [§9.4.4](../../../spec/webui-guide.md#944-pro-mutation-ランタイム書込docker-follow-up-2026-05-26) / §6.3.5
- [x] **`.gitignore`** — `var/portfolio_runtime/`・`var/portfolio_mutation_previews/` を Git 管理外に追加

### 5.16c 週次集計・統計分離（PLAY 行の除外）

- [x] **P17 Stage 1 follow-up: 週次集計（`scripts/mvp_weekly_summary.py` / `bankroll_log.jsonl`）への PLAY 除外フィルタ配線** — `pro_mode_stats_filter.py` + `test_weekly_scripts.py` PLAY 除外テスト（2026-05-26）
- [x] **P17 Stage 1: 統計分離単体テスト** — 2026-06-04 正本: `tests/unit/test_weekly_scripts.py -k play_mode`（旧 `test_play_session_isolation.py` は PLAY API 削除に伴い廃止）— PR #3 由来 · [PLAY 廃止残務](../../../analysis/evidence/play_mode_removal_20260604.md)
- [x] **P17 Stage 1: 影響プレビュー API 単体テスト**（`tests/unit/services/test_portfolio_mutation_preview.py`）が PASS（preview 省略 commit が拒否される / 必須 3 項目が応答に含まれる）— PR #3
- [x] **P17 follow-up: 予算 API テスト** — `GET /api/portfolio/budget`・runtime override マージ・effective before — `test_portfolio_mutation_preview.py`（2026-05-26）
- [x] **P17 Stage 4: 旧統計スナップショット作成**（`artifacts/legacy_single_race/20260527/` — `scripts/snapshot_legacy_single_race_stats.py`・Plan §5.17.6.3）
- [x] **P17 Stage 4: 旧 `single_race_opt` 系 API を `410 Gone` に停止** — `predictions.py` + `test_prediction_api.py`（2026-05-27）
- [x] **P17 Stage 5: 新 PRO mode 統計が 1 週分蓄積され歴史 PLAY 行除外を確認**（W16 Gate 4 前）— [w23 monitor](../../../analysis/evidence/p17_stage5_w23_monitor_20260608.md) / [410 closure](../../../analysis/evidence/p17_prod_410_closure_20260608.md) **2026-06-08**（HTTP 監視 PASS · 新 PRO 統計 1 週確認 · PLAY 除外 pytest 正本）

### 5.17 翻訳辞書 / Glossary（Plan §11.4・Vol.VI 付録 C）

- [x] **Vol.VI 付録 C 7 用語**（主軸／4 層スタック／乗数原理／本格モード／遊びモード／影響プレビュー／セッション宣言）を `docs/README.md` §7 翻訳辞書または `docs/spec/glossary.md` に転記 — [`docs/README.md`](../../../README.md) §7 追補

### 5.18 `docs/spec/api-and-data-contract.md`

- [x] **P17 Stage 1**: §4.5 `session_mode` / `play_session_id` / `pro_race_tactic`、§4.13 PLAY セッション API、§4.14 mutation API、§6.3 実装済み反映 — [evidence](../../../analysis/evidence/doctrine_integration_P17_stage1_api_20260526.md)（2026-05-26）
- [x] **P17 follow-up**: §4.13 PLAY 予測スナップショット読取 API、§4.8 `PredictionSnapshotListItem` 拡張 — `api-and-data-contract.md`（2026-05-26）
- [x] **P17 follow-up**: §9.4.5.1 戦術 UI・§9.10 履歴削除 UX — `webui-guide.md` / `api-and-data-contract.md` §4.9.1（2026-05-26）
- [x] **P17 follow-up**: §9.9.6 PAT・§9.10 予測履歴 UX — `webui-guide.md`（2026-05-26）
- [x] **P17 follow-up**: §9.4.1–§9.4.3 PRO 設定 UX / §4.14 / §6.3 予算 API — `webui-guide.md` / `api-and-data-contract.md`（2026-05-26）
- [x] **P17 follow-up**: §9.4.4 / §6.3.5 mutation ランタイム書込（`var/portfolio_*`）— Docker ro 回避（2026-05-26）
- [x] **§6.2 リアルタイム ML 内部パイプライン**（Stage1→Meta live→Portfolio）— [§6.2](../../../spec/api-and-data-contract.md#62-リアルタイム-ml-推論規約)（2026-05-26）
- [x] **§4.5 / §6.3.7 `pro_race_tactic` v2** — `TacticProfile` 写像・カバー通過 OFF · ロールバック env（2026-05-30）

### 5.19 `src/vanguard/`（予測正本・Meta live）

- [x] Meta live 推論: `meta_inference_engine.py` / `meta_live_features.py` / `meta_feature_derivation.py` — 2026-05-26
- [x] R3 デプロイ成果物: `meta_deployment.py` / `persist_meta_deployment_artifacts` — 2026-05-26
- [x] リアルタイム配線: `prediction_service._build_realtime_candidates` — 2026-05-26
- [x] 乖離監査: `scripts/audit_prediction_source_divergence.py` / `analysis:audit-prediction-source-divergence` — 2026-05-26
- [x] 単体テスト: `tests/unit/test_meta_feature_derivation.py` / `tests/unit/test_meta_inference_engine.py` — 2026-05-26

## 6. アーカイブチェックリスト（W16 完走時）

Plan §11.3 のアーカイブ手順を順次実行する。

- [ ] §5 採用導入策 P1〜P14・P16（Stage 0–1 縮小・既完了）・P17（Web UI 全面新設計 Stage 0a–Stage 5 完走）が本番化／引き継ぎされた項目は §11.1 同期先正本に転記済み
- [x] P17 Stage 4 リリース完了済み（旧 UI `frontend/src/app/legacy/` 隔離・旧統計 `artifacts/legacy_single_race/20260527/` スナップショット・運用方針確定）— PR #6 マージ @ `9711d3f`（2026-05-27）
- [ ] P17 Stage 5 観察完了 — [kickoff](../../../analysis/evidence/doctrine_integration_P17_stage5_kickoff_20260527.md)
- [x] P17 新統計での採用ゲート PASS / FAIL 確定は次クォーター四半期合議に持ち越し — [handover](../../../analysis/evidence/doctrine_integration_P17_next_quarter_handover_20260527.md) 起票済（2026-05-27）
- [ ] §7.4 P-H1〜P-H3 の是正状況を `docs/history/results-history.md` §6 に追記済み
- [ ] 本 `docs/plan/` + `docs/history/plans/` 配下の 4 文書（README / plan / runbook / roadmap / checklist）を `docs/history/doctrine-integration-plan-2026q3.md`（パス末尾の四半期は完走時点に合わせる）に移動
  - [ ] README.md は移動先で「doctrine-integration-archive/README.md」等にリネーム
  - [ ] plan.md は最重要本体としてアーカイブ
  - [ ] runbook.md・roadmap.md・checklist.md は補助としてアーカイブ
- [ ] `docs/doctrine/` 配下の Doctrine 全 5 巻 + 補巻 Vol.VI 資金編は `docs/doctrine/` に残す（Plan §11.3 Step 4）
- [ ] `docs/plan/` + `docs/history/plans/` ディレクトリ自体は他の実行中計画書がなければ削除（Plan §11.3 Step 5）
- [ ] `docs/history/results-history.md` §6 に完走レポート 1 段落を追記
- [x] 四半期合議で次クォーター計画を策定し、新規 `docs/plan/active/<next>.md` を起票 — [`v39_quarterly_development_plan_2026q3.md`](../../../history/plans/quarterly/v39_quarterly_development_plan_2026q3.md) **2026-06-09**

## 7. ロールバック発火記録

思想ロールバック（Plan §9）が発火した場合、本書に記録する。

| 発火日 | Phase / 項目     | 撤回理由      | 撤回後の状態   | 再導入条件        | 証跡パス                                        |
| ------ | ---------------- | ------------- | -------------- | ----------------- | ----------------------------------------------- |
| 例: -  | 例: P8 暗黙知 vi | SHAP 方向逆転 | 学習列から除去 | SHAP 方向の安定化 | `docs/analysis/evidence/doctrine_rollback_*.md` |
| —      | —                | —             | —              | —                 | —                                               |

## 8. メンテナンス規律

- 本書は **生きたチェックリスト**である。Phase 進捗が変わるたびに更新する。
- `[ ]` を `[x]` に変えるコミットは 1 PR にまとめず、進捗都度コミットする（変更履歴の細粒度を保つ）。
- 完走後（W16）または中止後に、本書は Plan §11.3 のアーカイブ手順に従い `docs/history/` に移動する。
- 進行中の凍結（オフシーズン等）は §1 進捗ダッシュボードの状態列に `⏸` で示し、解除後に元の状態に戻す。
