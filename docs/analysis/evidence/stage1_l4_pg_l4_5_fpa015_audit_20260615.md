# Stage1 L4 PG-L4-5 — FPA015+ 3 系組み合わせ Tier 確定 — 2026-06-15

## 要点

- **3 系組み合わせ Tier: B** — G-ROI ✅ · G-PR ✅ · G-YEAR ❌ · G-BAND ❌ · G-CORR ❌
- MILP: PG-L4-1 **#56** · PG-L4-2 **#16** · PG-7 **#17**
- ゲート: PG-L4-4 系別 best — 標準 **#4** · 利益最大 **#38** · 別券種 **#49**
- **全窓回収**: 標準 **103.0%** · 利益最大 **100.0%** · 別券種 **100.1%**（ゲート後）
- **2025 通年**: 標準 **106.2%** · 利益最大 **99.0%** · 別券種 **99.0%**
- FPA009 比で全系 **+7〜9pt** 改善（全窓）— **G-YEAR は利益最大・別券種が 100% 未達**
- **本番 TOML 自動反映禁止**

## 3 系組み合わせ Tier

| 項目     | 結果                                         |
| -------- | -------------------------------------------- |
| **Tier** | **B**                                        |
| G-ROI    | ✅ 3 系全窓 ≥100%                            |
| G-YEAR   | ❌ 2025 または 2026 YTD 未達あり             |
| G-PR     | ✅ 利益最大 34.3% > 標準 14.1% > 別券種 7.5% |
| G-BAND   | ❌                                           |
| G-CORR   | ❌ 標準–利益最大 overlap **65.6%**           |

## PG-L4-4 系別 Tier（参考）

| 系       | 単系 study Tier | gate trial |
| -------- | --------------- | ---------: |
| 標準     | C               |         #4 |
| 利益最大 | B               |        #38 |
| 別券種   | B               |        #49 |

組み合わせで **Tier B** — FPA013b（Tier C）より **1 段階上**。

## 再現

```bash
uv run task analysis:stage1-l4-fpa015-audit
```

成果物:

- JSON: `artifacts/monitoring/stage1_l4_fpa015_audit/fpa015_l4_milp_gates_audit.json`
- review: `docs/review/20260615_u4_production_performance_audit_fpa015_l4_phase2_milp_gates/`
- 対照表: `fpa009_fpa012_fpa013_fpa015_comparison.md`

## 所見

- L4 MILP + 系別ゲートで **全窓黒字化** は達成 — **年次 hard（G-YEAR）** は未達のため Tier S/A 不可
- G-CORR 未達の主因は **標準–利益最大の買い目重複 65%** — MILP 再設計（L4-1/L4-2）とのトレードオフ
- shadow pilot 更新は **✅ PG-L4-6 合議可決** — [`stage1_l4_fpa015_production_council_minutes_20260615.md`](./stage1_l4_fpa015_production_council_minutes_20260615.md)
- **本番 TOML 自動反映禁止**
