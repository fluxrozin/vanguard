# Stage1 L4 Phase 2 — MILP 再設計 · 合議起票 — 2026-06-15

## 要点

- **目的**: Phase 1 完走後、**執行層（MILP · 購入後ゲート）** の再設計レーンを起票する。
- **読者が取る判断**: 合議で **PG-L4-1〜4 着手可決** — shadow pilot は現行維持 · 本番 TOML 自動反映 **禁止**。
- **親レーン**: L4 能力再構築 — remediation **exploration_lane_closed** を上書きしない。

---

## 1. 起票理由

| 事実              | 意味                                                  |
| ----------------- | ----------------------------------------------------- |
| Phase 1 完走      | 校正 · Decision 単独では **2025 +3pt 未達**           |
| Phase 0 分解      | 2025 赤字は **券種 · オッズ帯 · Q3** が枠別に固定済み |
| 是正 PG-9 · joint | 全窓 ROI は改善するが **G-YEAR hard 未達**（Tier C）  |
| shadow round 3    | 現行 pilot **再現 PASS** — 本番採用は未了             |

**結論**: L3/L4 単体では足りない。**MILP 再設計 + MILP 後ゲート** を L4 Phase 2 として正式に切る。

---

## 2. レーン定義

| 項目         | 内容                                                                                                          |
| ------------ | ------------------------------------------------------------------------------------------------------------- |
| ID           | **L4 Phase 2** — MILP 再設計 · ゲート仕上げ                                                                   |
| 正本計画     | [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](../plans/stage1_l4_phase2_milp_redesign_plan_20260615.md) |
| 対象         | 標準(堅実) · 利益最大 · 別券種                                                                                |
| 監査窓       | 4961 レース · 2025-01-01〜2026-06-07                                                                          |
| warm-start   | PG-9 **#7** · joint **#24** · PG-7 **#17**                                                                    |
| Out of scope | 本番 TOML 自動反映 · MILP 前 ticket_gates · focus v5+ 同型 Optuna                                             |

---

## 3. 合議票（審議項目）

| 票番         | 質問                                                                 | 推奨                      |
| ------------ | -------------------------------------------------------------------- | ------------------------- |
| **Q-L4P2-1** | Phase 2 MILP 再設計レーンを起票するか                                | **可決**                  |
| **Q-L4P2-2** | PG-L4-1 標準 PG-9 型 · **G-YEAR hard** 探索を着手するか              | **可決**                  |
| **Q-L4P2-3** | PG-L4-2 利益最大 · **Q3 耐性** · v5+ 同型禁止で着手するか            | **可決**                  |
| **Q-L4P2-4** | PG-L4-3 別券種 · **G-CORR 維持** ROI 回復を着手するか                | **可決**                  |
| **Q-L4P2-5** | PG-L4-4 購入後ゲートを **MILP 後** に分離探索するか                  | **可決**（PG-L4-1〜3 後） |
| **Q-L4P2-6** | shadow pilot 現行（#7 · #24）を **MILP 変更反映まで維持** するか     | **可決**                  |
| **Q-L4P2-7** | WF 再学習（`l4_wf_shift_rescore_audit`）を **並行トラック** とするか | **可決**                  |

---

## 4. 着手順（合議後）

| 順  | タスク                                   | 依存            |
| --- | ---------------------------------------- | --------------- |
| 1   | PG-L4-1 標準 Optuna 実装 · 80 trial hard | 本起票          |
| 2   | PG-L4-2 利益最大 Optuna 実装 · Q3 スコア | 本起票          |
| 3   | PG-L4-3 別券種 Optuna · G-CORR 制約      | 本起票          |
| 4   | PG-L4-4 系別ゲート · FPA015              | PG-L4-1〜3 候補 |
| 5   | execution-backlog · posture 同期         | 合議可決直後    |

---

## 5. 証拠チェーン

| 段階      | 正本                                                                                                                       |
| --------- | -------------------------------------------------------------------------------------------------------------------------- |
| L4 親計画 | [`stage1_l4_capability_rebuild_plan_20260615.md`](../plans/stage1_l4_capability_rebuild_plan_20260615.md)                  |
| Phase 1   | [`stage1_l4_phase1_capability_20260615.md`](./stage1_l4_phase1_capability_20260615.md)                                     |
| Phase 0   | [`stage1_l4_phase0_preset_failure_dissection_20260615.md`](./stage1_l4_phase0_preset_failure_dissection_20260615.md)       |
| 是正 PG-9 | FPA014 · `standard_redesign_fullwindow_hard`                                                                               |
| shadow    | [`stage1_deploy_shadow_pilot_observation_20260615_round3.md`](./stage1_deploy_shadow_pilot_observation_20260615_round3.md) |

---

## 6. 合議

| 項目     | 状態                                                                                                       |
| -------- | ---------------------------------------------------------------------------------------------------------- |
| 起票     | **2026-06-15** — 本 evidence                                                                               |
| 議事録   | [`stage1_l4_phase2_milp_council_minutes_20260615.md`](./stage1_l4_phase2_milp_council_minutes_20260615.md) |
| 本番反映 | **禁止**                                                                                                   |
