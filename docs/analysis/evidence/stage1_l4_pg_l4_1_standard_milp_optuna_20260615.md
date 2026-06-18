# Stage1 L4 PG-L4-1 — 標準 MILP 80 trial 本番探索 — 2026-06-15

## 要点

- **80 trial 完走**（約 88 分 · 4961 レース全窓 · scoring_mode=hard）
- **best trial #56** — 全窓 ROI **102.2%** · **2025 通年 105.1%** · G-BAND ✅ · **G-YEAR ✅**
- hard 両条件を満たした trial は **35/80** — PG-9 #7 warm-start も G-YEAR パス（全窓 105.1%）

## best trial #56（全窓 4961）

| 指標               |                            値 |
| ------------------ | ----------------------------: |
| 参戦率 (PR)        |                         13.0% |
| 全体 ROI           |                    **102.2%** |
| **2025 通年 ROI**  |                    **105.1%** |
| 2026 YTD ROI       |                         97.1% |
| 買い目数           |                           667 |
| G-BAND (101–105%)  |                            ✅ |
| G-YEAR (2025≥100%) |                            ✅ |
| FPA009 2025 比     | **+22.0pt**（83.1% → 105.1%） |

## 参考: warm-start PG-9 #7（同一評価窓）

| 指標          |     値 |
| ------------- | -----: |
| 全体 ROI      | 102.2% |
| 2025 通年 ROI | 105.1% |
| G-YEAR        |     ✅ |

## 解釈

- **G-YEAR hard** 下でも **35 trial** が有効候補 — MILP+ゲート探索空間に 2025 黒字解が存在する。
- best #56 は参戦率 **13.0%** で PG-9 #7（12.9%）と同等 — ROI 帯内で PR 最大化の目的に沿う。
- **本番 TOML 自動反映禁止** — FPA 再監査 · shadow pilot 更新は別合議。

## 再現

```bash
uv run task analysis:stage1-l4-standard-milp-optuna -- --trials 80 --max-races 0 --scoring-mode hard
```

JSON: `artifacts/monitoring/stage1_l4_standard_milp_redesign/stage1_l4_standard_milp_optuna.json`  
ログ: `artifacts/monitoring/stage1_l4_standard_milp_redesign/run_20260615.log`
