# v43 合議待ち一括 — 議事録 — 2026-06-21

**準備資料**: [entry](./v43_pending_councils_batch_entry_20260621.md)  
**前提**: ユーザー指示 — 合議待ちをすべて進める · 本番 **即時再開** · 長時間 BT **実行可**

## 要点

- **結論**: 7 議題すべて **決着**（可決 4 · 否決 3 · 合議待ち **0**）
- **本番**: **2026-06-21 より本番運用再開** — [`development-posture.md`](../../guide/development-posture.md) §1 更新
- **BT**: W3-C5 seed 感度 · PG-8 Optuna を **本合議後実行**

---

## 1. 開催

| 項目       | 内容                 |
| ---------- | -------------------- |
| 合議日     | **2026-06-21**       |
| セッション | **v43 合議待ち一括** |
| 方式       | 推奨案一括採用       |

---

## 2. 決議

| 票番        | 質問                                     | 結果     | 採用                                                                                |
| ----------- | ---------------------------------------- | -------- | ----------------------------------------------------------------------------------- |
| **Q-PC-1**  | 本番運用を **即時再開** するか           | **可決** | Y4 active · §3 週次ゲート再有効化                                                   |
| **Q-PC-2a** | W3-C5 seed 感度（5 seed）を実行するか    | **可決** | [plan](../plans/p3_4_wave3_w3c5_seed_sensitivity_plan_20260621.md)                  |
| **Q-PC-2b** | 主系 Layer1 昇格を **今回可決** するか   | **否**   | seed 感度 evidence 後に **別票**                                                    |
| **Q-PC-3**  | full L4 200+ trial を起票するか          | **否**   | B6 · pilot_abort 継承 · [closure](./v43_full_l4_reopen_council_closure_20260621.md) |
| **Q-PC-4**  | H-GYEAR-02 を起票するか                  | **否**   | CAL-01 reject · [closure](./v43_hgyear02_council_closure_20260621.md)               |
| **Q-PC-5**  | PG-8 Shadow Optuna 40 trial を起票するか | **可決** | [plan](../plans/stage1_pg8_participation_alignment_plan_20260621.md)                |
| **Q-PC-6**  | 週次 rollback 記録手順を固定するか       | **可決** | ops §4.2.3b · AUD-30 Phase 2.3 解消                                                 |
| **Q-PC-7**  | P5-1 を再開するか                        | **否**   | reopen_trigger False · [closure](./v43_p51_reopen_council_closure_20260621.md)      |

---

## 3. 合議後アクション

| 決議    | アクション                                                                    | 状態 |
| ------- | ----------------------------------------------------------------------------- | ---- |
| Q-PC-1  | guide 横断同期 · [Y4 plan](../plans/v43_y4_prod_resume_prep_plan_20260621.md) | ⏳   |
| Q-PC-2a | `run_p3_4_wave3_w3c5_seed_sensitivity.py` 実行                                | ⏳   |
| Q-PC-5  | `analysis:stage1-standard-pg8-shadow-optuna` 実行                             | ⏳   |
| Q-PC-6  | operations-guide §4.2.3b 追記                                                 | ⏳   |
| 一括    | [closure](./v43_pending_councils_batch_closure_20260621.md) · backlog 更新    | ⏳   |

---

## 4. 更新履歴

| 日付       | 内容                       |
| ---------- | -------------------------- |
| 2026-06-21 | 初版 — 7 議題一括可決/否決 |
