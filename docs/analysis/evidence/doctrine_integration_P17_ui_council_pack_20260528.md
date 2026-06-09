# Doctrine Integration P17 — UI 関連合議準備パック — 2026-05-28

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                        |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **P17 UI フォローアップ完了確認** + Plan §10 **#19 / #20 / #21**（心理吸収三装置・戦術切替規律）の着手判定                                                  |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                      |
| 正本   | `webui-guide.md` §9.4.5 / §9.8.9 / §9.10、checklist §4.18–§4.21、Plan §5.13.4 / §5.17.6.5 / §10                                                             |
| 前提   | P17 Stage 4 リリース済（`/pro`・`/play` 正本）、Stage 5 観察 **進行中**（w23 DB 未到達 — [monitor](./doctrine_integration_P17_stage5_monitor_20260527.md)） |

**スコープ外（本合議では判定しない）**

- Gate 1 セッション B / Gate 2–4 **正式通過**
- P5 Phase 5.D 本番 `decision_score_threshold > 0`
- legacy UI **ソース削除**（Stage 5 観察完了後の別 PR — [運用方針](./doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)）
- ダークモード・Storybook・視覚回帰 CI（§9.8.9 P2 残 — 次クォーター候補）

---

## 2. 実装完了サマリ（合議前確認用）

### 2.1 Stage 3b ビジュアルリフレッシュ（§9.8.8–§9.8.9）

| 領域                      | 状態     | 根拠                                                                                              |
| ------------------------- | -------- | ------------------------------------------------------------------------------------------------- |
| デザイントークン          | ✅       | `globals.css` + `vg-state-badge.ts`（2026-05-28 ステート色追補）                                  |
| `PatInstructionPanel`     | ✅ P0    | `.list-edge` + `font-mono tabular-nums` — `pat-instruction-panel.tsx`                             |
| `PredictionTimelinePanel` | ✅ P0    | モバイル横スクロールチップ / PC 縦リスト — `prediction-timeline-panel.tsx`                        |
| P1 コンポーネント         | ✅       | `ShrinkPhaseIndicator` / `ReasonLabelBadge` / `PredictionSourceAudit` + 設定プレビュー `text-3xl` |
| `/pro/predictions`        | ✅ P2    | 独立予測履歴ページ + ナビリンク — `v2-pro-predictions-page.tsx`                                   |
| WIN5 / PC 2 列カード      | クローズ | §9.8.9.6 非採用（2026-05-28）                                                                     |

正本: [Stage 3b frontend](./doctrine_integration_P17_stage3b_frontend_20260526.md) / [visual requirements](./doctrine_integration_P17_stage3b_visual_refresh_requirements_20260526.md) / `webui-guide.md` §9.8.9（2026-05-28 追記）

### 2.2 心理吸収三装置（§10 #19–#20 / §5.13.4）

| 装置             | Plan 参照 | 実装状態                                                               |
| ---------------- | --------- | ---------------------------------------------------------------------- |
| (a) 的中率文脈   | §5.13.4   | ✅ `V2HitRateContextCard` + `hit_rate_context.verdict` — `/pro` ホーム |
| (b) 最大連敗開示 | §10 #19   | ❌ 未実装（本 pack 論点 UI-19）                                        |
| (c) 裁量枠隔離   | §10 #20   | ❌ 未実装（構想のみ — 本 pack 論点 UI-20）                             |

期待レンジ正本表: `methodology-and-metrics.md` §3.5（戦術別 Q1/Q3・`psychological_floor=0.15`）

### 2.3 戦術切替規律（§10 #21）

| 項目                            | 状態                                                                                                     |
| ------------------------------- | -------------------------------------------------------------------------------------------------------- |
| UI 推奨文言（§9.4.5.3）         | ✅ `webui-guide.md` 凍結済                                                                               |
| 週次監視 `tactic_switch_count`  | ✅ `doctrine_alignment.py` — [P13 evidence](./doctrine_integration_P13_tactic_switch_review_20260527.md) |
| レース毎 `pro_race_tactic` 変更 | ✅ 実装どおり（制限なし）                                                                                |

---

## 3. 決議オプション

### UI-P17-1 — Stage 3b フォローアップ完了可決

| 案  | 内容                                                                                         | 推奨   |
| --- | -------------------------------------------------------------------------------------------- | ------ |
| A   | §9.8.9 の P0/P1/P2（本 pack §2.1 表）を **実装完了**とし、試用中フォローアップをクローズする | **✅** |
| B   | 追加 UX（ダークモード等）完了まで Stage 3b 未完了とする                                      | —      |

**可決時の正本反映**: checklist §5.13 P17 Stage 3b 行に本議事録リンク。残 P2（icons barrel）は次クォーター候補として checklist に明記済みでよい。

---

### UI-19 — 最大連敗・最長低迷期間の事前開示（§10 #19）

Doctrine Vol.IV §07 (b)。UI への数値開示は情報密度・誤解リスクのトレードオフがある。

| 案  | 内容                                                                                                                                                                                         | 推奨   |
| --- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ |
| A   | **次クォーター四半期合議（暫定 2026-09）まで本実装を延期**。Stage 5 完了後に `methodology-and-metrics.md` §3.5 を拡張し**暫定テーブル**（BT 最大連敗・最長低迷）を起票する準備タスクのみ承認 | **✅** |
| B   | 即時実装 — `ProRaceTacticField` 隣に「想定最大連敗 N 戦」を表示                                                                                                                              | —      |
| C   | 不採用 — `hit_rate_context.verdict` のみで運用（§5.13.4 完結）                                                                                                                               | 次善   |

**A 可決時の成果物（合議後 2 週以内・Stage 5 後）**

1. evidence `doctrine_integration_P19_max_loss_streak_table_YYYYMMDD.md`（戦術 4 択 × BT 集計）
2. `webui-guide.md` §9.4.5.2 行「(b) 最大連敗開示」の状態を「暫定テーブル起票済」に更新
3. 本実装 GO/NO-GO は **2026-09 四半期合議**（checklist §4.19）

---

### UI-20 — 裁量枠の隔離（§10 #20）

Doctrine Vol.IV §07 (c)。第 3 vessel または PRO sub-vessel は器分離契約・統計集計への影響が大きい。

| 案  | 内容                                                                                | 推奨   |
| --- | ----------------------------------------------------------------------------------- | ------ |
| A   | **本期は構想のみ・実装延期**。OVERRIDE_LOSS 記録（§5.13.3）で吸収する現行運用を継続 | **✅** |
| B   | 採用案 A — `var/discretionary_budget/` 新 vessel（次クォーター再検討）              | —      |
| C   | 採用案 B — `pro_race_tactic = "discretionary"` 拡張                                 | —      |

**A 可決時**: checklist §4.20 に「本期構想のみ・2026-09 再議」を明記。`system-design.md` §7.3 器分離に第 3 vessel は追記しない。

---

### UI-21 — 戦術プリセット切替タイミング整合（§10 #21）

| 案  | 内容                                                                                      | 推奨   |
| --- | ----------------------------------------------------------------------------------------- | ------ |
| A   | **案 C 正式可決** — レース毎変更を許容し、週次 `tactic_switch_review_required` で監視のみ | **✅** |
| B   | 案 A — セッション固定に実装変更（本期スコープ外・否決推奨）                               | —      |
| C   | 案 B — Doctrine 改訂で「推奨/許容」2 段階化（次クォーター）                               | 次善   |

**A 可決時**: checklist §4.21 の C 行を `[x]`、合議日・minutes リンクを追記。UI 追加実装は不要。

---

### UI-P17-2 — Stage 5 観察と legacy 削除のゲート（確認のみ）

| 項目              | 現状（2026-05-28）                                                                                    |
| ----------------- | ----------------------------------------------------------------------------------------------------- |
| HTTP 監視         | ✅ legacy 410 / `/pro` `/play` 200 — [monitor](./doctrine_integration_P17_stage5_monitor_20260527.md) |
| forward 統計 1 週 | ⏳ w23 未到達（`w1_ready: false`）                                                                    |
| legacy 削除 PR    | **Stage 5 checklist PASS 後** — 運用方針 §4 維持                                                      |

**推奨**: 本合議では **観察継続を承認**するのみ。削除 GO は別合議（Stage 5 完了時）。

---

## 4. 合議後タスク（推奨案 A 一括可決時）

| 優先 | タスク                                               | 担当         | 期限目安        |
| ---- | ---------------------------------------------------- | ------------ | --------------- |
| 1    | 議事録 + ballot 確定 → checklist §4.23 更新          | 運用責任者   | 合議当日        |
| 2    | §9.8.9 残 P2（icons barrel）を次クォーター候補に登録 | 思想責任者   | 2026-09         |
| 3    | #19 暫定 BT テーブル起票（Stage 5 後）               | モデル責任者 | w23+2 週        |
| 4    | Stage 5 週次 `monitor-p17-stage5` 継続               | 運用責任者   | 毎週            |
| 5    | legacy 削除 PR 起票判断                              | 三者         | Stage 5 PASS 後 |

---

## 5. 参照リンク

- [P17 Stage 0b 設計凍結 minutes](./doctrine_integration_P17_stage0b_council_minutes_20260526.md)
- [Gate 4 P17 stats deferral](./doctrine_integration_gate4_p17_stats_deferral_minutes_20260528.md)
- [checklist §4.18–§4.21](../../history/plans/doctrine-integration/doctrine-integration-checklist.md#4-合議事項チェックリストplan-10-21-件)
- [webui-guide §9.8.9](../../docs/spec/webui-guide.md#989-コンポーネント別ビジュアル仕様p17-stage-3b-ビジュアルリフレッシュ要件-v11)
