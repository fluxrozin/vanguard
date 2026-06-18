# Stage1 L4 PG-L4-7 — Tier S 一括追求 — 合議起票 — 2026-06-15

## 要点

- **論点**: Phase 2 FPA015 **Tier B** を経由せず **Tier S** を一括で狙う PG-L4-7 レーンを起票する。
- **前提**: 採点共通化（`stage1_l4_tier_s_goals.py`）で探索と監査の G-YEAR · G-CORR 定義を一致させる。
- **禁止**: portfolio TOML 自動反映 · 本番 remediation 自動昇格（Tier S 候補も合議）。

| 項目     | 値                                                                                                              |
| -------- | --------------------------------------------------------------------------------------------------------------- |
| 起票日   | 2026-06-15                                                                                                      |
| 計画正本 | [`stage1_l4_phase3_tier_s_pursuit_plan_20260615.md`](../plans/stage1_l4_phase3_tier_s_pursuit_plan_20260615.md) |
| 先行作業 | **PG-L4-7c** 別券種 MILP v7 Optuna                                                                              |

---

## 起票理由

1. ユーザー指示「**一気に Tier S を狙う**」「**起票 + 採点共通化 + PG-L4-7c 実行**」。
2. FPA015 の G-CORR 未達主因は **別券種–利益最大 overlap 65.6%** — PG-L4-3 は標準直交のみ評価。
3. G-YEAR 未達（利益最大 · 別券種 2025 99% · 標準 2026 YTD 97%）— 探索 hard も **2026 YTD** を追加。

---

## 参照

- FPA015: [`stage1_l4_pg_l4_5_fpa015_audit_20260615.md`](./stage1_l4_pg_l4_5_fpa015_audit_20260615.md)
- Phase 2: [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](../plans/stage1_l4_phase2_milp_redesign_plan_20260615.md)
