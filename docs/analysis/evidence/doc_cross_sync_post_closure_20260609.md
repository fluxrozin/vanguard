# ドキュメント横断同期 — 計画キュー完走後 — 2026-06-09

- generated_at: `2026-06-09`
- scope: 実装状況 · 合議結論 · 開発姿勢 · チャット議論（次タスク洗い出し）を guide / spec / overview / docs/plan に反映

## 1. 同期の背景

2026-06-09 時点で **Phase T 能動レーン · P1 研究・記録 · P2 開発レーン** はいずれも完走済みである。計画上の必須開発キューは空であったが、**v39 四半期計画（U1/U2/U3）を 2026-06-09 に起票**した。

本番運用なし（[`development-posture.md`](../../guide/development-posture.md)）は維持する。Gate / 層 A / Release B 実運用は **保管キュー** のままとする。

## 2. 実装・合議の確定事項（正本に載せる内容）

| 領域                 | 状態                                        | 正本 evidence                                                                                                                        |
| -------------------- | ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Phase T 能動レーン   | **active_lane_closed** · 正式 T-G6 **不要** | [`phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md`](./phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md) |
| P1 研究・記録        | **complete**                                | [`phase_p1_research_record_closure_20260609.md`](./phase_p1_research_record_closure_20260609.md)                                     |
| AUD-6〜10 BT         | **DEV_ADOPT** ×4 · **REJECT** P5 threshold  | [`phase_p1_unreflected_impl_closure_20260609.md`](./phase_p1_unreflected_impl_closure_20260609.md)                                   |
| 推奨 Shadow スタック | **COMBO-87106**                             | 同上 · TOML `budget_profile_5000_180000_shadow_combo_firm_zone_race_kelly.toml`                                                      |
| DEV-1 rank_ratio     | 開発実装 · Layer1 禁止列維持                | [`dev_lane_impl_batch_20260609.md`](./dev_lane_impl_batch_20260609.md)                                                               |
| DEV-2 P7 shrink      | `guardrail_multiplier` · 週次連動           | 同上                                                                                                                                 |
| DEV-3 P4-OPT         | `analysis:p4-opt-pipeline`                  | 同上                                                                                                                                 |
| DEV-4 裁量予算       | **正式 GO** · vessel                        | [psych minutes](./doctrine_integration_quarterly_psych_absorbers_council_minutes_20260609.md)                                        |
| #19 最大連敗 UI      | **正式 GO**                                 | 同上 · `webui-guide` §9.4.5.1                                                                                                        |
| #20 裁量枠           | **正式 GO** · 案 A                          | 同上                                                                                                                                 |
| #21 戦術切替         | **整合案 C** 維持                           | 同上                                                                                                                                 |
| Phase M 日次 shadow  | **開発観測クローズ**                        | [`phase_p1_research_record_closure_20260609.md`](./phase_p1_research_record_closure_20260609.md)                                     |
| 品質                 | backend + frontend + docs **PASS**          | [`lightweight_ops_batch_20260609.md`](./lightweight_ops_batch_20260609.md)                                                           |
| forward プローブ     | w23 ready · w24–w26 **0 行**                | 同上                                                                                                                                 |

## 3. 更新した正本（本バッチ）

| レイヤ    | ファイル                                    | 主な変更                               |
| --------- | ------------------------------------------- | -------------------------------------- |
| guide     | `development-posture.md`                    | §1 開発主軸 · §5.1 次方向 · §3.1 用語  |
| guide     | `strategy-and-roadmap.md`                   | 次担当導線 · Layer1 次レーン表現       |
| guide     | `execution-backlog.md`                      | 「次アクション（計画キュー完走後）」節 |
| guide     | `docs/README.md`                            | 読了順 · Phase T 表記                  |
| overview  | `10-safety-limits-and-roadmap.md`           | §5.5 v39 起票済み表                    |
| overview  | `README.md`                                 | 開発姿勢日付                           |
| docs/plan | `README.md`                                 | 主軸表記 · v39 4 件追加                |
| docs/plan | `v39_quarterly_development_plan_2026q3.md`  | **新規** — 傘計画 U1/U2/U3             |
| docs/plan | `v39_combo87106_shadow_deepening_plan.md`   | **新規** — U1 COMBO 深掘り BT          |
| docs/plan | `v39_data_triggered_optional_lanes_plan.md` | **新規** — U2 データ待ち任意レーン     |
| docs/plan | `v39_quarterly_checklist.md`                | **新規** — U1–U3 チェックリスト        |
| docs/plan | `doctrine-integration-checklist.md`         | §6 四半期計画 `[x]` · v39 リンク       |
| docs/plan | `doctrine-integration-plan.md`              | §0.0 次四半期 **起票済**               |
| evidence  | 本書                                        | 横断同期記録                           |

**意図的に §6 追記なし**: 本番未反映の開発レーン完走のみ（[`docs-sync.md`](../../guide/docs-sync.md) §2「開発レーン実装バッチ」）。

## 4. 次アクション（v39 起票後）

| 優先   | 内容                                  | 正本 / トリガ                                                                                                                          |
| ------ | ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **U1** | COMBO-87106 追加 BT · 感度            | [`v39_combo87106_shadow_deepening_plan.md`](../../history/plans/quarterly/v39_combo87106_shadow_deepening_plan.md) — **即時着手可**    |
| **U2** | 6月 OOF → R5-final audit（記録のみ）  | [`v39_data_triggered_optional_lanes_plan.md`](../../history/plans/quarterly/v39_data_triggered_optional_lanes_plan.md) — OOF 到着      |
| **U2** | sealed_2026Q3 → 正式 T-G6（任意）     | 同上 — Q3 DB 到着                                                                                                                      |
| **U3** | 四半期レビュー · 次期方針             | [`v39_quarterly_development_plan_2026q3.md`](../../history/plans/quarterly/v39_quarterly_development_plan_2026q3.md) §4 — **2026-09+** |
| 常時   | 変更ごとの品質サイクル                | コード編集時                                                                                                                           |
| 保留   | 層 A W2 · Gate 1–4 · Release B 実運用 | **本番運用再開時**                                                                                                                     |

## 5. evidence 遡及改訂

**実施しない**。過去 evidence の `conditional_active` 等は当時の履歴として残す。
