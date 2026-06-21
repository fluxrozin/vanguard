# v43 合議待ち一括 — クローズ — 2026-06-21

## 要点

- **目的**: 2026-06-21 一括合議の **Done 条件** を固定する。
- **結論**: 合議待ち **0 件** — 否決 3 件は **クローズ evidence** で封印 · 可決 4 件は follow-up 実行中。
- **本番 TOML 自動反映**: W3-C5 主系昇格 · PG-8 · L4 は **禁止**（shadow / evidence のみ）

Related: [minutes](./v43_pending_councils_batch_minutes_20260621.md) · [entry](./v43_pending_councils_batch_entry_20260621.md)

---

## 1. 決着表

| ID     | テーマ            | 合議結果                    | レーン状態                       |
| ------ | ----------------- | --------------------------- | -------------------------------- |
| G-PC-1 | 本番再開 Y4       | **可決** — 即時再開         | **active**                       |
| G-PC-2 | W3-C5 seed / 昇格 | 感度 **可決** · 昇格 **否** | seed 実行中 · 昇格は evidence 後 |
| G-PC-3 | full L4 200+      | **否**                      | **closed**                       |
| G-PC-4 | H-GYEAR-02        | **否**                      | **closed**                       |
| G-PC-5 | PG-8 Optuna       | **可決**                    | 実行中                           |
| G-PC-6 | AUD-30 rollback   | **可決**                    | **closed**                       |
| G-PC-7 | P5-1 再開         | **否**                      | **shelved 維持**                 |

---

## 2. Done 条件

| #   | 条件                                                               |
| --- | ------------------------------------------------------------------ |
| 1   | [minutes](./v43_pending_councils_batch_minutes_20260621.md) 起票済 |
| 2   | development-posture §1 **本番運用あり**                            |
| 3   | execution-backlog · strategy · operations 同期                     |
| 4   | seed 感度 · PG-8 evidence 起票                                     |
| 5   | 否決 3 件 closure evidence 起票                                    |

---

## 3. 更新履歴

| 日付       | 内容                        |
| ---------- | --------------------------- |
| 2026-06-21 | 初版 — 合議待ち一括クローズ |
