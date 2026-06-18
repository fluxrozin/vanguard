# Stage1 L4 Phase 2 — MILP 再設計 · 合議議事録 — 2026-06-15

## 要点

- **日付**: 2026-06-15
- **判定**: **可決** — PG-L4-1〜4 を Phase 2 として着手する。shadow pilot 現行維持 · 本番 TOML 自動反映 **禁止**。
- **合議者**: 開発担当（L4 Phase 1 完走 · ユーザー指示「MILP 再設計の合議 · 起票」）

| 票番     | 決定                                      | 状態                     |
| -------- | ----------------------------------------- | ------------------------ |
| Q-L4P2-1 | Phase 2 MILP 再設計レーン起票             | ✅ 可決                  |
| Q-L4P2-2 | PG-L4-1 標準 PG-9 型 · G-YEAR hard 探索   | ✅ 可決                  |
| Q-L4P2-3 | PG-L4-2 利益最大 · Q3 耐性 · v5+ 同型禁止 | ✅ 可決                  |
| Q-L4P2-4 | PG-L4-3 別券種 · G-CORR 維持 ROI 回復     | ✅ 可決                  |
| Q-L4P2-5 | PG-L4-4 購入後ゲート（MILP 後 · 系別）    | ✅ 可決（PG-L4-1〜3 後） |
| Q-L4P2-6 | shadow pilot #7 · #24 **現行維持**        | ✅ 可決                  |
| Q-L4P2-7 | WF 再学習を **並行トラック**              | ✅ 可決                  |

---

## 1. 可決理由

1. Phase 1 で **校正 · Decision 単独では 2025 +3pt 未達** が機械判定された — 執行層再設計が次の主レバーである。
2. Phase 0 で **券種 · オッズ帯 · Q3** の失敗構造が 3 枠分固定されており、MILP 探索の目的関数に落とし込める。
3. 是正レーン PG-9 · joint · PG-7 は **参考 warm-start** として有効だが、**G-YEAR hard** は L4 Phase 2 で初めて採用ゲートに昇格する。
4. shadow pilot round 3 **±0.0pp PASS** — MILP 変更を反映するまで現行ラインアップを維持し、探索と pilot を分離する。

---

## 2. Phase 2 条件

| 条件       | 内容                                                                                                          |
| ---------- | ------------------------------------------------------------------------------------------------------------- |
| 正本計画   | [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](../plans/stage1_l4_phase2_milp_redesign_plan_20260615.md) |
| 採用ゴール | G-ROI · **G-YEAR hard** · G-CORR（別券種）· G-BAND（標準 PG-9 型）                                            |
| Tier       | 是正計画 §0.6 継承 — 部分達成でも evidence + 合議で pilot 検討可                                              |
| shadow     | `stage1_deploy_shadow_pilot_manifest.json` — **PG-L4 結果反映まで変更しない**                                 |
| 本番 TOML  | **触らない**                                                                                                  |
| 禁止       | MILP 前 ticket_gates · focus joint Optuna v5+ 同型 · 本番 TOML 自動反映                                       |

---

## 3. ワークパッケージ確定

| ID          | 枠         | warm-start           | 探索の芯                             |
| ----------- | ---------- | -------------------- | ------------------------------------ |
| **PG-L4-1** | 標準(堅実) | PG-9 **#7**          | G-YEAR hard · 5.0〜10 帯 · 券種自由  |
| **PG-L4-2** | 利益最大   | joint **#24**        | Q3 ROI 下限 · Decision v0_2 入力 A/B |
| **PG-L4-3** | 別券種     | PG-7 **#17**         | G-CORR 維持 · ROI ≥100%              |
| **PG-L4-4** | 3 系       | PG-L4-1〜3 固定 MILP | 系別購入後ゲート Optuna              |
| **PG-L4-5** | 監査       | PG-L4-4 後           | FPA015+ · Tier 表                    |

---

## 4. 次アクション（合議確定）

| 順  | タスク                                       | 状態                       |
| --- | -------------------------------------------- | -------------------------- |
| 1   | PG-L4-1 Optuna モジュール · task 起票        | ✅ **2026-06-15**          |
| 2   | PG-L4-2 · PG-L4-3 同型パターンで実装         | PG-L4-1 後                 |
| 3   | execution-backlog · development-posture 同期 | 合議直後                   |
| 4   | shadow pilot round 4（現行 manifest）        | 月次継続                   |
| 5   | L4-WF 並行トラック工数合議                   | 別途（ブロッカーにしない） |

---

## 5. 参照

- 起票: [`stage1_l4_phase2_milp_council_entry_20260615.md`](./stage1_l4_phase2_milp_council_entry_20260615.md)
- Phase 1: [`stage1_l4_phase1_capability_20260615.md`](./stage1_l4_phase1_capability_20260615.md)
- 是正 PG-6: [`stage1_deploy_pg6_council_minutes_20260615.md`](./stage1_deploy_pg6_council_minutes_20260615.md)
