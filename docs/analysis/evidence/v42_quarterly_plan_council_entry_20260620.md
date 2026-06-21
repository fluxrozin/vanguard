# v42 次四半期計画 — 合議起票（post batch closure · 2026-06-20）

## 要点

- **目的**: v41 closed 後の **次開発テーマ** と合議待ち 3 件を一括で決める起票資料である。
- **結論**: **合議可決（2026-06-20）** — 推奨案一括採用。[`v42_quarterly_plan_council_minutes_20260620.md`](./v42_quarterly_plan_council_minutes_20260620.md) を正本とする。
- **正本**: 傘計画 [`v42_post_batch_closure_plan_2026q3.md`](../../plan/active/v42_post_batch_closure_plan_2026q3.md)

---

## 1. 背景（2026-06-20 時点）

| 事実                     | 意味                                                                                               |
| ------------------------ | -------------------------------------------------------------------------------------------------- |
| v41 **closed**           | [`v41_quarterly_plan_closure_20260620.md`](./v41_quarterly_plan_closure_20260620.md)               |
| バッチクローズ 10 レーン | [`doc_cross_sync_post_batch_closure_20260620.md`](./doc_cross_sync_post_batch_closure_20260620.md) |
| 合議待ち                 | v42 傘 · AUD-30 · Tier S L4 / G-YEAR                                                               |
| preset ボトルネック      | 校正 · ゲート · フレーム — 設計 plan §3                                                            |
| 本番運用 **なし**        | [`development-posture.md`](../../guide/development-posture.md)                                     |

---

## 2. 合議で決めること（議題）

### 2.1 v42 子計画の採否

| ID     | 案                              | 種別         | 推奨     |
| ------ | ------------------------------- | ------------ | -------- |
| **X1** | AUD-30 ライブガードレール削除   | **主レーン** | **可決** |
| **X2** | preset trial round 7+           | 並行         | **可決** |
| **X3** | COMBO / FPA / deploy 月次       | 並行         | **可決** |
| **X4** | CAL-01 校正 shadow              | 研究         | **可決** |
| **X5** | G-YEAR pilot（軽量 · 40 trial） | 条件付き     | **可決** |
| **X6** | 本番再開                        | 保留         | **可決** |

### 2.2 AUD-30（X1 詳細）

| 選択肢        | 内容                                                   |
| ------------- | ------------------------------------------------------ |
| **A（推奨）** | Phase 1 — live 週次ガードレール適用を削除 · 監視は維持 |
| **B**         | 現状維持（`VANGUARD_LIVE_GUARDRAIL_ENABLED=0` のみ）   |
| **延期**      | v43 以降                                               |

**推奨**: **A** — 技術的負債を v42 で解消する。

### 2.3 Tier S レベル 4 / G-YEAR（X5 詳細）

| 選択肢        | 内容                                                |
| ------------- | --------------------------------------------------- |
| **A（推奨）** | full L4 200+ trial **保留** · G-YEAR pilot のみ起票 |
| **B**         | full L4 200+ trial を **今すぐ起票**                |
| **C**         | Tier S 全停止（観測のみ）                           |

**推奨**: **A** — PSY-V1-5 の保留方針を継承し、G-YEAR だけ軽量 pilot で検証する。

### 2.4 本番運用

| 選択肢 | 内容         |
| ------ | ------------ |
| **A**  | 再開しない   |
| **B**  | 再開準備着手 |

**推奨**: **A** — v41 決議維持。

---

## 3. 合議後のアクション（テンプレ）

| 決議           | 更新先                                                                                                    |
| -------------- | --------------------------------------------------------------------------------------------------------- |
| v42 傘計画可決 | `v42_post_batch_closure_plan_2026q3.md` Status → **active**                                               |
| AUD-30 可決    | [`aud30_live_guardrail_removal_plan_20260620.md`](../plans/aud30_live_guardrail_removal_plan_20260620.md) |
| Tier S 合議    | `stage1_tier_s_l4_gyear_council_minutes_20260620.md` 新規                                                 |
| guide 同期     | `development-posture.md` §5 · `execution-backlog.md` · `strategy-and-roadmap.md`                          |

---

## 4. 改訂履歴

| 日付       | 内容                                                                                    |
| ---------- | --------------------------------------------------------------------------------------- |
| 2026-06-20 | 合議起票                                                                                |
| 2026-06-20 | **合議可決** — 推奨案一括 · [minutes](./v42_quarterly_plan_council_minutes_20260620.md) |
