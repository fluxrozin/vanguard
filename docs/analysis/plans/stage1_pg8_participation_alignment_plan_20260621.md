# PG-8 参戦 alignment — Shadow Optuna — 2026-06-21

Status: **closed** — 2026-06-21 G-PC-5 完走 — [evidence](../evidence/stage1_pg8_shadow_optuna_20260621.md)  
Related: [B5 minutes](../evidence/priority_b_council_minutes_20260621.md) · [batch minutes](../evidence/v43_pending_councils_batch_minutes_20260621.md)

**本番 TOML 自動反映禁止**

---

## 要点

- **目的**: 標準スロットの PG-8 4 レバーで参戦率と ROI の trade-off を Shadow BT 契約で探索する。
- **Done**: 40 trial 完走 · evidence 起票 · 参戦 10% 未達なら **記録のみ**（本番 3 枠不変）。

---

## 1. 実行

```bash
uv run task analysis:stage1-standard-pg8-shadow-optuna
```

| 項目      | 値                                  |
| --------- | ----------------------------------- |
| 契約      | u4_production · v2c OOF · PG-8 only |
| trials    | 40                                  |
| roi_floor | 130%                                |

---

## 2. 出力

- JSON: `artifacts/monitoring/stage1_standard_pg8_shadow_optuna/pg8_shadow_optuna_v2c.json`
- evidence: `docs/analysis/evidence/stage1_pg8_shadow_optuna_20260621.md`

---

## 3. 更新履歴

| 日付       | 内容               |
| ---------- | ------------------ |
| 2026-06-21 | G-PC-5 可決 — 初版 |
