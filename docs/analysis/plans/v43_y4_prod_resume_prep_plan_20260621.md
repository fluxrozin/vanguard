# v43 Y4 — 本番再開準備 — 2026-06-21

Status: **active** — G-PC-1 可決（即時再開）  
Related: [`development-posture.md`](../../guide/development-posture.md) §4 · [batch minutes](../evidence/v43_pending_councils_batch_minutes_20260621.md)

---

## 要点

- **目的**: 2026-06-21 合議可決に基づき **本番運用を再有効化** する。
- **Done**: guide 同期 · 週次 P0-A / Gate を **必須ゲート** に戻す · **w24/w25 P0-A 2026-06-23 完走**（c02 primary · stepe shadow ✅ · 層 A W2/W3 ✅）。
- **次**: **2026w26** P0-A（DB 到達後）· Gate 1 **正式通過**（採用ゲート 2 週 PASS 後再招集）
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

| #   | 項目                   | 状態 / コマンド                                                                                                                                            |
| --- | ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | forward 週プローブ     | ✅ **2026-06-23** — w23–w25 ready · w26 **0 行**                                                                                                           |
| 2   | P0-A W2 **2026w24**    | ✅ **2026-06-23** — [`p0a_w24_prep_20260623.md`](../evidence/p0a_w24_prep_20260623.md) · `stop`                                                            |
| 3   | P0-A W3 **2026w25**    | ✅ **2026-06-23** — [`p0a_w25_prep_20260623.md`](../evidence/p0a_w25_prep_20260623.md) · `stop`                                                            |
| 4   | Doctrine 層 A W2/W3    | ✅ **2026-06-23** — [gate1 forward](../evidence/doctrine_integration_gate1_forward_20260623.md) · W3 P1 shadow ❌（auto_halt）                             |
| 5   | Gate 1 セッション B    | ✅ **2026-06-23 延期可決** — [minutes](../evidence/doctrine_integration_gate1_session_b_council_minutes_20260623.md) · 正式通過は採用ゲート 2 週 PASS 待ち |
| 6   | AUD-26 戦術 v3 観察    | ✅ **チェックポイント** — [observation 2026-06-23](../evidence/tactic_preset_v3_operator_observation_20260623.md) · 継続観察                               |
| 7   | Release B 手動購入ログ | ✅ **2026-06-23** — [baseline resync](../evidence/phase_t_release_b_baseline_resync_20260623.md) · review **PASS**                                         |
| 8   | P0-A **2026w26**       | ⏳ DB 待ち — `WEEK_LABEL=2026w26 TEST_END=2026-06-28 bash scripts/ops/p0a_w21_full_chain.sh`（4 TOML 延長後）                                              |

---

## 3. 更新履歴

| 日付       | 内容                                                                                                                       |
| ---------- | -------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-23 | 未完了タスク対応 — Release B baseline · P4 gate10 復旧 — [closure](../evidence/pending_tasks_closure_20260623.md)          |
| 2026-06-23 | w24/w25 P0-A · stepe shadow · 層 A · データ待ちバッチ C — [evidence](../evidence/data_wait_batch_c_20260623.md) · w26 待ち |
| 2026-06-21 | G-PC-1 可決 — 初版                                                                                                         |
