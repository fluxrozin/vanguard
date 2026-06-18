# Stage1 L4 FPA015 — 本番 remediation 採用合議 — 起票 — 2026-06-15

## 要点

- **論点**: PG-L4-5 FPA015 **Tier B** を `deploy_remediation_config.json`（本番 remediation 正本）へ載せるか。
- **前提**: L4 Phase 2 MILP + 系別ゲート完走 · 3 系全窓 ROI ≥100% · **G-YEAR · G-CORR 未達**。
- **禁止**: portfolio TOML / `artifacts/models` **自動反映** — remediation JSON + manifest のみ。

| 項目     | 値                                                                                                               |
| -------- | ---------------------------------------------------------------------------------------------------------------- |
| 起票日   | 2026-06-15                                                                                                       |
| 監査正本 | FPA015 — `docs/review/20260615_u4_production_performance_audit_fpa015_l4_phase2_milp_gates/`                     |
| 置換対象 | PG-6 Tier C shadow（PG-9 #7 · joint #24）                                                                        |
| パック   | [`stage1_l4_fpa015_production_council_pack_20260615.md`](./stage1_l4_fpa015_production_council_pack_20260615.md) |

---

## 起票理由

1. FPA015 で **3 系組み合わせ Tier B** が確定 — PG-6（Tier C）より **1 段階上**。
2. L4 Phase 2 合議（Q-L4P2-6）で shadow 維持としたが、**探索完走後の本番 remediation 更新は別合議** と明記済み。
3. ユーザー指示「**本番に載せる合議をいまする**」。

---

## 参照

- PG-L4-5 evidence: [`stage1_l4_pg_l4_5_fpa015_audit_20260615.md`](./stage1_l4_pg_l4_5_fpa015_audit_20260615.md)
- PG-6 議事録: [`stage1_deploy_pg6_council_minutes_20260615.md`](./stage1_deploy_pg6_council_minutes_20260615.md)
- L4 Phase 2 議事録: [`stage1_l4_phase2_milp_council_minutes_20260615.md`](./stage1_l4_phase2_milp_council_minutes_20260615.md)
