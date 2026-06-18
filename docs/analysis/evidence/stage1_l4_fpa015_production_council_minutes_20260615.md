# Stage1 L4 FPA015 — 本番 remediation 採用合議議事録 — 2026-06-15

## 要点

- **日付**: 2026-06-15
- **判定**: **可決** — FPA015 **Tier B** を本番 remediation 正本へ採用 · PG-6 Tier C shadow **置換**。
- **合議者**: 開発担当（PG-L4-5 完走 · ユーザー指示「本番に載せる合議をいまする」）

| 票番        | 決定                                            | 状態    |
| ----------- | ----------------------------------------------- | ------- |
| Q-L4-PROD-1 | `deploy_remediation_config.json` を Tier B 更新 | ✅ 可決 |
| Q-L4-PROD-2 | L4 MILP #56/#16/#17 + ゲート #4/#38/#49         | ✅ 可決 |
| Q-L4-PROD-3 | portfolio TOML **触らない**                     | ✅ 可決 |
| Q-L4-PROD-4 | `export-stage1-l4-production-config` 正本化     | ✅ 可決 |
| Q-L4-PROD-5 | **continue_review** 維持                        | ✅ 可決 |
| Q-L4-PROD-6 | shadow manifest を L4 本番で上書き              | ✅ 可決 |

---

## 1. 可決理由

1. FPA015 で **3 系組み合わせ Tier B** が JSON · review に固定済み — PG-6（Tier C）より **1 段階上**。
2. **3 系全窓 ROI ≥100%**（G-ROI ✅）— FPA009 比 **+7〜9pt** · 別券種は PG-6 比 **+15pp**。
3. G-YEAR · G-CORR は未達だが、是正計画 §0.6 どおり **Tier B は合議可決で本番 remediation 採用可**。
4. L4 Phase 2 合議で shadow 維持としたが、**探索完走後の remediation 更新は別合議** — 本議事録で完結。
5. portfolio TOML 自動反映は **禁止維持** — remediation JSON + manifest のみ。

---

## 2. 本番反映条件

| 条件             | 内容                                                                                |
| ---------------- | ----------------------------------------------------------------------------------- |
| remediation 正本 | `artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json`     |
| named export     | `deploy_remediation_config_l4_fpa015_tier_b.json`                                   |
| manifest 正本    | `artifacts/monitoring/stage1_deploy_remediation/stage1_l4_production_manifest.json` |
| shadow 同期      | `stage1_deploy_shadow_pilot_manifest.json` — L4 本番 manifest で上書き              |
| 監査再現         | `analysis:stage1-l4-fpa015-audit`                                                   |
| portfolio TOML   | **触らない**                                                                        |
| 解除条件         | Tier S/A または G-YEAR hard 達成後の再合議                                          |

---

## 3. 次アクション（合議確定）

| 順  | タスク                                                    | 状態     |
| --- | --------------------------------------------------------- | -------- |
| 1   | `uv run task analysis:export-stage1-l4-production-config` | 合議直後 |
| 2   | L4 plan · evidence · PG-L4-6 起票同期                     | 合議直後 |
| 3   | shadow pilot 観測 — **L4 ベースライン**で round 4 継続    | 月次継続 |
| 4   | portfolio TOML 手動反映                                   | **禁止** |

---

## 4. 参照

- パック: [`stage1_l4_fpa015_production_council_pack_20260615.md`](./stage1_l4_fpa015_production_council_pack_20260615.md)
- 採用提案: [`stage1_l4_fpa015_production_adoption_proposal_20260615.md`](./stage1_l4_fpa015_production_adoption_proposal_20260615.md)
- FPA015 evidence: [`stage1_l4_pg_l4_5_fpa015_audit_20260615.md`](./stage1_l4_pg_l4_5_fpa015_audit_20260615.md)
