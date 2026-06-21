# H-GYEAR-01 — G-YEAR pilot — クローズ — 2026-06-20

- generated_at: `2026-06-20T11:14:17.829448+00:00`
- 合議: [`stage1_tier_s_l4_gyear_council_minutes_20260620.md`](./stage1_tier_s_l4_gyear_council_minutes_20260620.md)

## 要点

- **目的**: 標準 2026 · 別券種 2025 の年次スライス回収を PG-8 緩和探索で改善できるか pilot 検証する。
- **結論**: **pilot_abort** — halt_full_l4_escalation
- **本番 TOML 変更**: **なし**

## 1. 最良 trial

| スライス           |       ROI | 目標    |
| ------------------ | --------: | ------- |
| 標準 year_2026_ytd | **86.1%** | ≥100.0% |
| 別券種 year_2025   |  **0.0%** | ≥100.0% |

## 2. pilot 判定

| 項目           | 値                          |
| -------------- | --------------------------- |
| trials         | **40**                      |
| 両 slice ≥100% | **False**                   |
| 推奨           | **halt_full_l4_escalation** |

JSON 正本: `artifacts/monitoring/stage1_gyear_pilot/gyear_pilot_optuna_20260620.json`
