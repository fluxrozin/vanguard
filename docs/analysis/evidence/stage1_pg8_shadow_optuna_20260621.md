# PG-8 Shadow Optuna — 2026-06-21

## 要点

- **目的**: 標準スロット PG-8 4 レバーの参戦 alignment を Shadow BT 契約で探索する（G-PC-5 可決）。
- **結論**: 40 trial 完走 · **参戦 6.31%** · ROI **234.8%** — **10% 未達** · 本番 3 枠 **不変**。
- **本番 TOML 変更**: **なし**

Related: [plan](../plans/stage1_pg8_participation_alignment_plan_20260621.md) · [batch minutes](./v43_pending_councils_batch_minutes_20260621.md)

---

## 1. 実行条件

| 項目      | 値                                                                                  |
| --------- | ----------------------------------------------------------------------------------- |
| trials    | 40                                                                                  |
| seed      | 42                                                                                  |
| roi_floor | 130%                                                                                |
| 契約      | u4_production · v2c OOF · PG-8 only                                                 |
| JSON      | `artifacts/monitoring/stage1_standard_pg8_shadow_optuna/pg8_shadow_optuna_v2c.json` |

---

## 2. 最良 trial（#2）

| 指標              | 値                |
| ----------------- | ----------------- |
| purchase_rate     | **6.31%**         |
| roi_pct           | **234.8%**        |
| n_bets            | 315               |
| n_unique_outcomes | **2**（探索飽和） |

| レバー                | 値     |
| --------------------- | ------ |
| min_eri_delta         | -0.109 |
| ev_threshold_relief   | 0.124  |
| max_tickets_total     | 10     |
| gate_min_ticket_count | 1      |
| force_milp            | true   |

---

## 3. 判定

| 項目          | 結果                                |
| ------------- | ----------------------------------- |
| 参戦 10% 目標 | **未達** — PG-8 単独では上限 ~6.3%  |
| 本番反映      | **禁止** — 記録のみ                 |
| 次            | preset trial L4 hybrid 月次観測継続 |

---

## 4. 更新履歴

| 日付       | 内容                        |
| ---------- | --------------------------- |
| 2026-06-21 | G-PC-5 可決 · 40 trial 完走 |
