# Stage1 L4 Phase 3 — PG-L4-7 Tier S 追求 — クローズ — 2026-06-16

## 要点

- **判定**: Phase 3（軸別 MILP / ゲート探索 + FPA016 組み合わせ）は **Tier S 未到達** で **closed** とする。
- **引き継ぎ**: 最有力候補 **#69 + 7d #21**（Tier B）を Phase 4 **PG-L4-8** の warm-start 正本とする。
- **後継**: [`stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md`](../plans/stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md)

---

## 1. 完走ワークパッケージ

| ID                        | 結果                                                        |
| ------------------------- | ----------------------------------------------------------- |
| PG-L4-7a 標準 MILP v7     | 80 trial · hard **0/80** · 全窓標準 2026 **~97.1%**         |
| PG-L4-7b 利益最大 MILP v7 | 80 trial · hard **43/80**（探索窓）· 全窓 Tier S **未達**   |
| PG-L4-7c 別券種 MILP v7   | 80 trial · hard **0/80**                                    |
| PG-L4-7d joint ゲート v7  | 80 trial · tier_s **0/80** · best **#21 Tier B**            |
| FPA016 横並び             | **7 variant** · tier_s **0** · 最高 **ハイブリッド Tier B** |
| PG-5 ハイブリッド         | **PARTIAL** — 封印窓 ❌                                     |

---

## 2. Phase 3 教訓

1. **軸別最適化の限界** — 7a/7b/7c/7d を別々に最適しても、FPA016 上で **3 系同時 G-YEAR** は満たせない。
2. **ゲートだけでは G-YEAR は埋まらない** — 7d tier_s 0/80（evidence 7d 20260616）。
3. **組み合わせ監査は有効** — ハイブリッド #69+#21 が #69+#38 を上回り、**共同最適化の動機** となった。
4. **PG-5 は別壁** — 全窓改善と封印窓合格は両立していない。

---

## 3. Phase 4 への入力（数値正本）

ハイブリッド `focus69_gate7d21_hybrid` — ゲート後 3 系:

| 系       |      2025 |  2026 YTD | G-YEAR |
| -------- | --------: | --------: | ------ |
| 標準     |    105.2% | **97.1%** | ❌     |
| 利益最大 |    120.2% |    115.8% | ✅     |
| 別券種   | **99.0%** |    101.9% | ❌     |

**Phase 4 の狙い**: 上記 ❌ 2 スライスを **~1〜3pt** 改善しつつ、G-CORR · G-PR · G-ROI を維持。

---

## 4. 参照

- 計画: [`stage1_l4_phase3_tier_s_pursuit_plan_20260615.md`](../plans/stage1_l4_phase3_tier_s_pursuit_plan_20260615.md)
- FPA016: [`stage1_l4_fpa016_combo_audit_20260616.md`](./stage1_l4_fpa016_combo_audit_20260616.md)
- PG-L4-8 起票: [`stage1_l4_pg_l4_8_tier_s_council_entry_20260616.md`](./stage1_l4_pg_l4_8_tier_s_council_entry_20260616.md)

**本番 TOML 自動反映**: 禁止
