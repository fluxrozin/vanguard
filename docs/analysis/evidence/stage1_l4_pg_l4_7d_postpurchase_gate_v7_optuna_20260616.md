# Stage1 L4 PG-L4-7d — 購入後ゲート束 Tier S Optuna 完走 — 2026-06-16

## 要点

- **80 trial 完走**（約 11 秒 · hard · joint 3 系ゲート · MILP 固定 FPA015）
- **tier_s_pass_count: 0/80** — G-YEAR 未達が全 trial でボトルネック
- **best trial #21** — Tier **B** · G-ROI ✅ · G-PR ✅ · G-CORR ✅ · G-YEAR ❌
- **FPA015 ゲート warm-start より G-CORR 改善** — overlap 別券種–利益最大 **27.6%→1.0%** 級の trial あり

## 実装

| モジュール                                 | 内容                                             |
| ------------------------------------------ | ------------------------------------------------ |
| `stage1_l4_postpurchase_gate_v7_goals.py`  | Tier S 採点共通化 · joint ゲート束スコア         |
| `stage1_l4_postpurchase_gate_v7_optuna.py` | PG-L4-7d joint Optuna · FPA015 MILP 固定         |
| task                                       | `analysis:stage1-l4-postpurchase-gate-v7-optuna` |

## best #21（全窓 4961）

| ゴール   | 結果  | 備考                     |
| -------- | ----- | ------------------------ |
| G-ROI    | ✅    | 3 系全窓 ≥100%           |
| G-YEAR   | ❌    | 年次スライス未達（主因） |
| G-PR     | ✅    | 利益最大 > 標準 > 別券種 |
| G-CORR   | ✅    | 全ペア overlap <40%      |
| **Tier** | **B** | Tier S 未到達            |

## 解釈

- **ゲートだけでは G-YEAR は埋まらない** — MILP 固定（#56/#16/#17）のまま 80 trial では Tier S 0 件
- **G-CORR はゲート探索で改善可能** — best 付近で FPA015 の 65.6% overlap を大幅に下げられる
- **次手**: `--milp-input focus69_v7` で #69 MILP + 7d ゲート joint 再探索 · または trial 数拡大

## 再現

```bash
# FPA015 MILP 固定（既定）
uv run task analysis:stage1-l4-postpurchase-gate-v7-optuna -- --trials 80 --scoring-mode hard

# 利益最大 #69 MILP 固定
uv run task analysis:stage1-l4-postpurchase-gate-v7-optuna -- --milp-input focus69_v7 --trials 80
```

JSON: `artifacts/monitoring/stage1_l4_postpurchase_gate_v7/stage1_l4_postpurchase_gate_v7_optuna.json`

**本番 TOML 自動反映**: 禁止

---

## focus69_v7 追記（2026-06-16）

| 項目             | 値                                                        |
| ---------------- | --------------------------------------------------------- |
| MILP             | **#56/#69/#17**（利益最大 PG-L4-7b #69）                  |
| tier_s_pass      | **0/80**                                                  |
| Optuna best      | **#44** — G-ROI ❌ · G-YEAR ❌ · G-PR ❌ · G-CORR ✅      |
| g_roi 達成 trial | **6/80** — 代表 **#1**（G-PR ✅ · G-CORR ✅ · G-YEAR ❌） |

### best #44 指標（ゲート後）

| 系       |   全窓 ROI |       2025 |   2026 YTD |    PR |
| -------- | ---------: | ---------: | ---------: | ----: |
| 標準     |     100.9% |     102.9% |      97.9% | 11.4% |
| 利益最大 | **136.9%** | **139.9%** | **132.3%** | 10.6% |
| 別券種   |      99.9% |      98.8% |     101.9% |  8.1% |

### 解釈

- **利益最大 #69 + ゲート探索** は年次 ROI を一時的に押し上げるが、**参戦率順序（G-PR）** と **別券種 G-ROI** を同時には満たせない
- FPA015 #16 固定の 7d より **G-YEAR 単体は改善余地** があるが、**Tier S 束ね条件は依然 0 件**
- JSON: `artifacts/monitoring/stage1_l4_postpurchase_gate_v7/focus69_v7/stage1_l4_postpurchase_gate_v7_optuna.json`

```bash
uv run task analysis:stage1-l4-postpurchase-gate-v7-optuna -- --milp-input focus69_v7 --trials 80 --output-root artifacts/monitoring/stage1_l4_postpurchase_gate_v7/focus69_v7
```
