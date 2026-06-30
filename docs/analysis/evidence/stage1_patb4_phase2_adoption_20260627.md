# PATB-4 別券種 Phase 2 採用判定 — 2026-06-27

**親計画**: [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)  
**PATB-3**: [stage1_patb3_defensive_pg7_reaudit_20260625.md](./stage1_patb3_defensive_pg7_reaudit_20260625.md)  
**本番 TOML 自動反映**: **禁止**（継続）

## 要点

- **結論**: Phase 2 採用 **rejected** — D1（ROI ≥100%）未達
- **最良構成**: PG-7 MILP **#17** + 購入後ゲート **#77** → ROI **87.0%** · 購入率 **10.7%**
- **探索上限**: gate 80 + MILP Optuna 80 trial で **最大 90.97%** — 100% 到達 trial **0**

---

## 1. Phase 2 Done 判定

| #   | 条件                | 閾値    | 実測                       | 判定 |
| --- | ------------------- | ------- | -------------------------- | ---- |
| D1  | 別券種 ROI          | ≥ 100%  | **87.0%**                  | ❌   |
| D2  | 購入率              | 10〜14% | **10.7%**                  | ✅   |
| D3  | vs 標準 Jaccard     | < 40%   | **2.5%**                   | ✅   |
| D4  | vs 機会最大 Jaccard | < 40%   | **1.4%**                   | ✅   |
| D5  | \|収益相関\|        | < 0.4   | std **0.17** · l4 **0.17** | ✅   |

**採用 Tier**: **none** — Shadow manifest **不変** · 本番 UI **不変**

---

## 2. PG-7 ROI 探索上限

| 探索                          |  trials |   最大 ROI | ≥100% |
| ----------------------------- | ------: | ---------: | ----: |
| gate recovery Optuna          |      80 | **90.97%** |     0 |
| MILP ROI Optuna (hard G-CORR) |      80 |          — |     0 |
| **合算**                      | **160** | **90.97%** | **0** |

---

## 3. 再現

```bash
uv run task analysis:stage1-fpa005-lane-a-closure
```

正本 JSON: [`stage1_fpa005_lane_a_closure.json`](../../artifacts/monitoring/stage1_fpa005_lane_a/stage1_fpa005_lane_a_closure.json)

---

## 4. 更新履歴

| 日付       | 内容                                        |
| ---------- | ------------------------------------------- |
| 2026-06-27 | 初版 — PATB-4 rejected · 160 trial 上限確認 |
