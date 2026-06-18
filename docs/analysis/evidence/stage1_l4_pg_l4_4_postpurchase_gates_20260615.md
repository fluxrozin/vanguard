# Stage1 L4 PG-L4-4 — 購入後ゲート 系別 80 trial — 2026-06-15

## 要点（`l4_postpurchase_gate_v1` · 完走）

- **L4 MILP キャッシュ再生成** — PG-L4-1 **#56** · PG-L4-2 **#16** · PG-7 **#17**
- **3 系別 study**（joint 禁止）· 各 **80 trial** · objective **v3_g_band**
- **G-BAND 未達**（best 全系）· **G-PR 順序は維持**（focus > standard > defensive）
- **標準 best #4**: Tier **C** · 2025 **106.2%** · 全窓 **103.0%**
- **利益最大 best #38**: Tier **B** · 2025 **99.0%** · 全窓 **100.0%**
- **別券種 best #49**: Tier **B** · 2025 **99.0%** · 全窓 **100.1%**
- **本番 TOML 自動反映禁止**

## MILP キャッシュ（ゲート未適用）

| 系       | 参照 trial  | 買い目数 |
| -------- | ----------- | -------- |
| 標準     | PG-L4-1 #56 | **772**  |
| 利益最大 | PG-L4-2 #16 | **2579** |
| 別券種   | PG-7 #17    | **1707** |

メタ: `artifacts/monitoring/stage1_l4_postpurchase_gates/l4_milp_purchased_cache/l4_milp_purchased_cache_meta.json`

## 80 trial 結果（系別）

| 系       | Tier 分布（B/C/—）            | best trial | 2025 ROI   | 全窓 ROI   | G-BAND |
| -------- | ----------------------------- | ---------- | ---------- | ---------- | ------ |
| 標準     | B **0** · C **15** · — **65** | **#4**     | **106.2%** | **103.0%** | ❌     |
| 利益最大 | B **33** · C **0** · — **53** | **#38**    | **99.0%**  | **100.0%** | ❌     |
| 別券種   | B **20** · C **0** · — **60** | **#49**    | **99.0%**  | **100.1%** | ❌     |

warm-start: PG-3 v3 volume_v2 **trial #89**（各系 params 抽出）

## 設計

| 項目         | 内容                                       |
| ------------ | ------------------------------------------ |
| 入力         | L4 MILP purchased cache（MILP 再実行なし） |
| 探索         | **1 系のみ** suggest · 他 2 系 identity    |
| 禁止         | joint 1 study · MILP 前 ticket_gates       |
| ベースライン | キャッシュ no-gate から算出                |

再現:

```bash
uv run task analysis:stage1-l4-milp-purchased-cache
uv run task analysis:stage1-l4-postpurchase-gate-optuna -- --trials 80 --preset all
```

成果物:

- `artifacts/monitoring/stage1_l4_postpurchase_gates/stage1_l4_postpurchase_gate_{standard,focus,defensive}_optuna.json`
- `artifacts/monitoring/stage1_l4_postpurchase_gates/stage1_l4_postpurchase_gates_summary.json`
- ログ: `run_gate_optuna_20260615.log`

## 所見

- L4 MILP 固定後も **2025 通年 100% 超は標準のみ**（ゲート後 106%）— 利益最大・別券種はゲート調整で全窓 100% 付近だが **2025 は 99% 前後**
- G-BAND（101–105% 帯）は **未達** — PG-3 型 v3_g_band でも L4 MILP ベースでは帯内に入らない
- 次段: **PG-L4-5 FPA015+ 再監査** で 3 系組み合わせ Tier を確定
