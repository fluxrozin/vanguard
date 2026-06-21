# W3-C5 seed 感度 — 計画 — 2026-06-21

Status: **closed** — 2026-06-21 完走 — [evidence](../evidence/p3_4_wave3_w3c5_seed_sensitivity_20260621.md)  
Related: [wave3 closure](../evidence/p3_4_wave3_lane_closure_20260621.md) · [batch minutes](../evidence/v43_pending_councils_batch_minutes_20260621.md)

**本番 TOML 自動反映禁止**

---

## 要点

- **目的**: W3-C5（mining_predictions）の logloss 改善が **seed 依存でないか** 確認する。
- **Done**: 5 seed すべて Stage A **PASS**（logloss ≥1% 改善 · NDCG 悪化 ≤0.01）。
- **次**: PASS なら **主系昇格別合議** · FAIL なら shadow 維持。

---

## 1. 実行

```bash
uv run python scripts/run_p3_4_wave3_w3c5_seed_sensitivity.py
```

| 項目     | 値                          |
| -------- | --------------------------- |
| seeds    | 42, 43, 44, 45, 46          |
| 候補     | W3-C5 のみ                  |
| baseline | 再利用（`--skip-baseline`） |

---

## 2. 出力

- JSON: `artifacts/monitoring/p3_4_wave3_layer1_ablation/w3c5_seed_sensitivity_20260621.json`
- evidence: `docs/analysis/evidence/p3_4_wave3_w3c5_seed_sensitivity_20260621.md`

---

## 3. 更新履歴

| 日付       | 内容                |
| ---------- | ------------------- |
| 2026-06-21 | G-PC-2a 可決 — 初版 |
