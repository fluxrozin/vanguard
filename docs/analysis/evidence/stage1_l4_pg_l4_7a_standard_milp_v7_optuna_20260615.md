# Stage1 L4 PG-L4-7a — 標準 MILP v7 Optuna 完走 — 2026-06-15

## 要点

- **80 trial 完走**（約 15 分 · max-races **500** · scoring_mode=hard · 全窓 best 再評価含む）
- **hard_pass_count: 0/80** — G-YEAR hard（2025 + 2026 YTD）未達 trial **0 件**
- **best trial #0**（warm-start PG-L4-1 **#56**）— 探索窓では標準 2026 YTD **n_bets=0**（採点不能）
- **全窓 4961 再評価** — 標準 ROI **102.2%** · 2025 **105.1%** ✅ · 2026 YTD **97.1%** ❌（FPA015 と同値）

## 実装

| モジュール                             | 内容                                         |
| -------------------------------------- | -------------------------------------------- |
| `stage1_l4_standard_milp_v7_goals.py`  | G-ROI 全窓 + G-YEAR（2025+2026 YTD）hard     |
| `stage1_l4_standard_milp_v7_optuna.py` | PG-L4-7a Optuna · 固定 L4 #16/#17            |
| task                                   | `analysis:stage1-l4-standard-milp-v7-optuna` |

## best #0（探索窓 500 レース）

| 指標               | 値                      |
| ------------------ | ----------------------- |
| 標準 PR            | 11.4%                   |
| 全窓 ROI（探索窓） | 134.2%                  |
| 2025 通年          | 134.2%                  |
| 2026 YTD           | **null**（n_bets=0）    |
| G-ROI              | ✅                      |
| G-YEAR             | ❌（2026 スライス欠損） |
| combined_tier      | **C**                   |

## best #0（全窓 4961 再評価）

| 指標          | 値            |
| ------------- | ------------- |
| 標準 PR       | 13.0%         |
| 全窓 ROI      | **102.2%**    |
| 2025 通年     | **105.1%** ✅ |
| 2026 YTD      | **97.1%** ❌  |
| G-ROI         | ✅            |
| G-YEAR        | ❌            |
| combined_tier | **C**         |

## 解釈

- **探索窓 500 レース**では標準の 2026 YTD ベットが **0 件** — hard 採点が全 trial で 2026 未達となり **探索が実質ブラインド**
- 80 trial いずれも **warm-start #56 付近**に留まり、全窓 2026 YTD **97.1%** の壁は突破できず
- **次手**: PG-L4-7b（利益最大 · 2025 hard）併走 · 探索窓を **2026 含有サンプル**に偏らせるか **max-races 0** で再実行を検討

## 再現

```bash
# 探索 + best 全窓再評価（約 15 分）
uv run task analysis:stage1-l4-standard-milp-v7-optuna -- --trials 80 --max-races 500 --scoring-mode hard

# 全窓探索（数時間 — 別途）
uv run task analysis:stage1-l4-standard-milp-v7-optuna -- --trials 80 --max-races 0 --scoring-mode hard
```

JSON: `artifacts/monitoring/stage1_l4_standard_milp_v7/stage1_l4_standard_milp_v7_optuna.json`  
ログ: `artifacts/monitoring/stage1_l4_standard_milp_v7/run_20260615.log`

## 参照

- 起票: [`stage1_l4_pg_l4_7_tier_s_council_entry_20260615.md`](./stage1_l4_pg_l4_7_tier_s_council_entry_20260615.md)
- 計画: [`stage1_l4_phase3_tier_s_pursuit_plan_20260615.md`](../plans/stage1_l4_phase3_tier_s_pursuit_plan_20260615.md)
- 7c 完走: [`stage1_l4_pg_l4_7c_defensive_milp_v7_optuna_20260615.md`](./stage1_l4_pg_l4_7c_defensive_milp_v7_optuna_20260615.md)
