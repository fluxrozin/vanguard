# v43 Y4 — 本番再開準備 — 2026-06-21

Status: **active** — G-PC-1 可決（即時再開）  
Related: [`development-posture.md`](../../guide/development-posture.md) §4 · [batch minutes](../evidence/v43_pending_councils_batch_minutes_20260621.md)

---

## 要点

- **目的**: 2026-06-21 合議可決に基づき **本番運用を再有効化** する。
- **Done**: guide 同期 · 週次 P0-A / Gate を **必須ゲート** に戻す · w24 到達後 P0-A 実行。
- **禁止**: 合議なしの本番 TOML 一括差替 · main への自動 push

---

## 1. 即時（2026-06-21）

| #   | 項目                                    | 正本           |
| --- | --------------------------------------- | -------------- |
| 1   | development-posture §1 **本番運用あり** | 本書 §4 手順 1 |
| 2   | execution-backlog 開発モード注記解除    | docs-sync      |
| 3   | operations-guide §1.1 · §3 必須化       | 同上           |
| 4   | strategy-and-roadmap 開発姿勢節更新     | 同上           |

---

## 2. DB 到達後（w24+）

| #   | 項目                   | コマンド目安                                                |
| --- | ---------------------- | ----------------------------------------------------------- |
| 1   | forward 週プローブ     | `uv run task analysis:probe-doctrine-forward-weeks`         |
| 2   | P0-A 層 A W2           | `WEEK_LABEL=2026w24 bash scripts/ops/p0a_w21_full_chain.sh` |
| 3   | Gate 1 セッション B    | w23–w24 連続 PASS 後 — checklist §3.1                       |
| 4   | AUD-26 戦術 v3 観察    | 1–2 週                                                      |
| 5   | Release B 手動購入ログ | Phase T 節                                                  |

---

## 3. 更新履歴

| 日付       | 内容               |
| ---------- | ------------------ |
| 2026-06-21 | G-PC-1 可決 — 初版 |
