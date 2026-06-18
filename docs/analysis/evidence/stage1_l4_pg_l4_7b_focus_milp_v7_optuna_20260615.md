# Stage1 L4 PG-L4-7b — 利益最大 MILP v7 Optuna 完走 — 2026-06-15

## 要点

- **80 trial 完走**（約 15 分 · max-races **500** · scoring_mode=hard · 全窓 best 再評価含む）
- **hard_pass_count: 43/80** — 探索窓で G-ROI + **2025 通年 hard** を同時達成
- **best trial #69** — 探索窓 ROI **203.4%** · 2025 **203.4%** · PR **14.2%**
- **全窓 4961 再評価** — 利益最大 ROI **109.8%** · 2025 **140.3%** ✅ · warm-start #16（2025 **98.6%**）から改善

## 実装

| モジュール                          | 内容                                         |
| ----------------------------------- | -------------------------------------------- |
| `stage1_l4_focus_milp_v7_goals.py`  | G-ROI 全窓 + G-YEAR（**2025 通年のみ**）hard |
| `stage1_l4_focus_milp_v7_optuna.py` | PG-L4-7b Optuna · 固定 L4 #56/#17            |
| task                                | `analysis:stage1-l4-focus-milp-v7-optuna`    |

## best #69（探索窓 500 レース）

| 指標               | 値             |
| ------------------ | -------------- |
| 利益最大 PR        | 14.2%          |
| 全窓 ROI（探索窓） | 203.4%         |
| 2025 通年          | 203.4%         |
| G-ROI              | ✅             |
| G-YEAR（2025）     | ✅             |
| combined_tier      | 探索窓のみ参照 |

## best #69（全窓 4961 再評価）

| 指標                            | 値                             |
| ------------------------------- | ------------------------------ |
| 利益最大 PR                     | 17.3%                          |
| 全窓 ROI                        | **109.8%**                     |
| 2025 通年                       | **140.3%** ✅                  |
| 2026 YTD                        | 89.9%                          |
| G-ROI（7b hard）                | ✅                             |
| G-YEAR 2025（7b hard）          | ✅                             |
| combined_tier（6 スライス監査） | **—**（G-YEAR 全スライス未達） |

## warm-start #16（全窓参考）

| 指標      | 値           |
| --------- | ------------ |
| 2025 通年 | **98.6%** ❌ |
| 全窓 ROI  | 99.8% ❌     |
| PR        | 33.5%        |

## 解釈

- **2025 通年 hard** は探索・全窓の両方で best #69 が達成 — FPA015 の利益最大 2025 ギャップ（99%）を **140%** まで押し上げ
- 探索窓は **2025 データに偏りやすい** — 全窓でも 140% と十分だが、2026 YTD **89.9%** は Tier S 6 スライス監査では未達
- **7a（標準 2026）· 7c（別券種 G-CORR）** と併せ、**7d（系別ゲート · Tier S 採点）** へ進むのが次手

## 再現

```bash
# 探索 + best 全窓再評価（約 15 分）
uv run task analysis:stage1-l4-focus-milp-v7-optuna -- --trials 80 --max-races 500 --scoring-mode hard

# 全窓探索（数時間 — 別途）
uv run task analysis:stage1-l4-focus-milp-v7-optuna -- --trials 80 --max-races 0 --scoring-mode hard
```

JSON: `artifacts/monitoring/stage1_l4_focus_milp_v7/stage1_l4_focus_milp_v7_optuna.json`  
ログ: `artifacts/monitoring/stage1_l4_focus_milp_v7/run_20260615.log`

## 参照

- 起票: [`stage1_l4_pg_l4_7_tier_s_council_entry_20260615.md`](./stage1_l4_pg_l4_7_tier_s_council_entry_20260615.md)
- 計画: [`stage1_l4_phase3_tier_s_pursuit_plan_20260615.md`](../plans/stage1_l4_phase3_tier_s_pursuit_plan_20260615.md)
- 7a 完走: [`stage1_l4_pg_l4_7a_standard_milp_v7_optuna_20260615.md`](./stage1_l4_pg_l4_7a_standard_milp_v7_optuna_20260615.md)
