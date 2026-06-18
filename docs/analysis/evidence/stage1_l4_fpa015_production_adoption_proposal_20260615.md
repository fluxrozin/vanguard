# Stage1 L4 FPA015 — 本番 remediation 採用提案 — 2026-06-15

## 要点

- **目的**: FPA015 **Tier B** を本番 remediation 正本（`deploy_remediation_config.json`）へ載せる。
- **判定**: **PG-L4-6 合議可決** — PG-6 Tier C shadow を **置換** · portfolio TOML **自動反映禁止**。
- **読者が取る判断**: remediation + manifest を L4 正本に切り替え · 観測・監査は FPA015 ベースラインで継続。

---

## 1. Tier 提案

| 枠（UI）       | MILP 正本       | ゲート正本      | Tier | 判定                                            |
| -------------- | --------------- | --------------- | ---- | ----------------------------------------------- |
| **標準(堅実)** | PG-L4-1 **#56** | PG-L4-4 **#4**  | C/B  | 全窓 **103.0%** · G-YEAR △ · G-CORR ❌          |
| **利益最大**   | PG-L4-2 **#16** | PG-L4-4 **#38** | B    | 全窓 **100.0%** · 2025 **99.0%** · G-CORR ❌    |
| **別券種**     | PG-7 **#17**    | PG-L4-4 **#49** | B    | 全窓 **100.1%** · PG-6 比 **+15pp** · G-BAND ❌ |

**組み合わせ Tier B** — G-ROI ✅ · G-PR ✅ · G-YEAR ❌ · G-BAND ❌ · G-CORR ❌

---

## 2. PG-6 shadow からの変更点

| 項目           | PG-6（現行 shadow）         | L4 本番（提案）              |
| -------------- | --------------------------- | ---------------------------- |
| 標準 MILP      | PG-9 **#7**                 | PG-L4-1 **#56**              |
| 利益最大 MILP  | PG-8 focus throttle（固定） | PG-L4-2 **#16**              |
| 利益最大ゲート | joint **#24**               | PG-L4-4 **#38**              |
| 別券種         | #17 参照・ゲートなし        | #17 + PG-L4-4 **#49**        |
| Tier           | **C** shadow pilot          | **B** production remediation |
| manifest 状態  | `approved_tier_c_pilot`     | `approved_tier_b_production` |

---

## 3. トレードオフ

| 選択肢               | メリット                               | デメリット                      | 推奨         |
| -------------------- | -------------------------------------- | ------------------------------- | ------------ |
| **L4 FPA015 Tier B** | 3 系全窓黒字 · Tier B · 別券種大幅改善 | G-YEAR · G-CORR 未達            | **本番採用** |
| PG-6 shadow 維持     | 利益最大単体 ROI やや高い              | Tier C · 別券種 84% · 古い MILP | **不採用**   |
| Tier S/A 待ち        | 全ゴール充足                           | 現時点候補なし                  | **時期尚早** |

---

## 4. 推奨採用（PG-L4-6）

1. **本番 remediation**: L4 MILP 3 枠を `deploy_remediation_config.json` に反映。
2. **manifest**: `stage1_l4_production_manifest.json` を正本 · shadow manifest を同期上書き。
3. **ゲート**: manifest `postpurchase_gate` に PG-L4-4 best を格納（remediation JSON には入れない — PG-6 同型）。
4. **portfolio TOML**: **触らない**。
5. **continue_review**: 維持 — G-YEAR hard 未達のため Tier S/A 解除はしない。

---

## 5. 再現

```bash
uv run task analysis:export-stage1-l4-production-config
uv run task analysis:stage1-l4-fpa015-audit
```

---

## 6. 参照

- 議事録: [`stage1_l4_fpa015_production_council_minutes_20260615.md`](./stage1_l4_fpa015_production_council_minutes_20260615.md)
- パック: [`stage1_l4_fpa015_production_council_pack_20260615.md`](./stage1_l4_fpa015_production_council_pack_20260615.md)
