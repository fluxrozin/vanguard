# Stage1 L4 PG-L4-7c — 別券種 MILP v7 Optuna 完走 — 2026-06-15

## 要点

- **80 trial 完走**（約 12 分 · max-races **500** · scoring_mode=hard）
- **hard_pass_count: 0/80** — Tier S 単系 hard は未達（PG-L4-3 同型）
- **best trial #45** — 探索窓で利益最大 overlap **9.1%** ✅ · 2025 **193.9%**（n_bets=11 · サンプル薄）
- **全窓 4961 再評価** — 別券種 ROI **79.2%** · 2025 **63.8%** · vs 利益最大 overlap **2.8%** ✅ · vs 標準 **52.8%** ❌

## 採点共通化（起票済み）

| モジュール                             | 内容                                          |
| -------------------------------------- | --------------------------------------------- |
| `stage1_l4_tier_s_goals.py`            | `assign_adoption_tier` 同型の G-YEAR · G-CORR |
| `stage1_l4_defensive_milp_v7_goals.py` | 2026 YTD + 利益最大 overlap hard              |

## best #45（探索窓 500 レース）

| 指標                | 値                           |
| ------------------- | ---------------------------- |
| 別券種 PR           | 2.2%                         |
| 全窓 ROI            | 193.9%（n_bets 極小）        |
| G-ROI               | ✅                           |
| G-YEAR              | ❌（2026 YTD スライス null） |
| vs 利益最大 overlap | **9.1%** ✅                  |
| vs 標準 overlap     | 45.5% ❌                     |
| combined_tier       | **B**                        |

## best #45（全窓 4961 再評価）

| 指標                | 値           |
| ------------------- | ------------ |
| 別券種 PR           | 3.5%         |
| 全窓 ROI            | **79.2%**    |
| 2025 通年           | **63.8%**    |
| 2026 YTD            | 119.6%       |
| vs 利益最大 overlap | **2.8%** ✅  |
| vs 標準 overlap     | **52.8%** ❌ |
| combined_tier       | **C**        |

## 解釈

- **利益最大との直交化**は探索窓で改善したが、全窓では **標準との overlap が再悪化**（トレードオフ）
- **G-YEAR hard（2025+2026）** と **G-ROI 全窓** を同時に満たす trial は **0 件** — PG-L4-7a/b（標準·利益最大 MILP）と併走が必要
- 次手: **4961 全窓で 80+ trial 再実行**（長時間）· 探索空間に **標準 overlap ペナルティ強化** を検討

## 再現

```bash
# 探索（約 12 分）
uv run task analysis:stage1-l4-defensive-milp-v7-optuna -- --trials 80 --max-races 500 --scoring-mode hard

# 全窓（数時間 — 別途）
uv run task analysis:stage1-l4-defensive-milp-v7-optuna -- --trials 80 --max-races 0 --scoring-mode hard
```

JSON: `artifacts/monitoring/stage1_l4_defensive_milp_v7/stage1_l4_defensive_milp_v7_optuna.json`  
ログ: `artifacts/monitoring/stage1_l4_defensive_milp_v7/run_20260616_maxraces500.log`

## 参照

- 起票: [`stage1_l4_pg_l4_7_tier_s_council_entry_20260615.md`](./stage1_l4_pg_l4_7_tier_s_council_entry_20260615.md)
- 計画: [`stage1_l4_phase3_tier_s_pursuit_plan_20260615.md`](../plans/stage1_l4_phase3_tier_s_pursuit_plan_20260615.md)
