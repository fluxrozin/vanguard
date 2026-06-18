# Stage1 L4 PG-5 — 封印窓 · DSR/PBSR — #69 + 7d #21 ハイブリッド

- generated_at: `2026-06-16T06:55:26.454415+00:00`
- bundle: `PG-L4-7b #69 + PG-L4-7d FPA015 best #21`
- FPA016 combo: `artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo/focus69_gate7d21_hybrid_combo_audit.json`
- JSON 正本: `artifacts/monitoring/stage1_l4_pg5_focus69_gate7d21_hybrid/stage1_l4_pg5_focus69_gate7d21_hybrid.json`

## 要点

- **判定**: **PARTIAL** — 封印窓(U4)=❌ · DSR/PBSR=✅
- **Tier 昇格 eligible**: **False**
- **本番 TOML 変更**: **なし**

## 1. 封印窓 (U4: 2026-05-01〜2026-06-07)

| プリセット |  ROI% | 純利益(円) | 購入 | 判定 |
| ---------- | ----: | ---------: | ---: | ---- |
| 標準       | 71.72 |     -14930 |   67 | FAIL |
| 集中       | 84.74 |     -26100 |   57 | FAIL |
| 守備       | 41.53 |     -11110 |   67 | FAIL |

## 2. 診断窓 (2026 Q1 · Optuna 汚染あり)

| プリセット |   ROI% | 純利益(円) | 購入 | 判定 |
| ---------- | -----: | ---------: | ---: | ---- |
| 標準       |  74.63 |     -26030 |  138 | FAIL |
| 集中       |  93.58 |     -28500 |  148 | PASS |
| 守備       | 131.15 |      13240 |  151 | PASS |

## 3. DSR / PBSR (lane 別 · eval 窓日次損益)

| プリセット | n_trials |   DSR |  PBSR | 警告 | 判定 |
| ---------- | -------: | ----: | ----: | ---- | ---- |
| 標準       |       80 | 0.000 | 0.000 | —    | PASS |
| 集中       |       80 | 0.000 | 0.000 | —    | PASS |
| 守備       |       80 | 0.000 | 0.000 | —    | PASS |

## 4. 再現

```bash
uv run task analysis:stage1-l4-pg5-hybrid-sealed-dsr-pbsr
```
