# COMBO firm_bounded + 標準 remediation — Shadow trial — 2026-06-21

## 要点

- **目的**: firm_bounded で標準 0 件になる問題に、**remediation 標準レバー**だけ載せると改善するか見る。
- **結論**: **SHADOW_TRIAL_PASS** — 標準 n_bets 0 → 76
- **本番 TOML**: **変更なし**

---

## 比較 - 標準 preset

| 経路               | ROI    | n_bets |
| ------------------ | ------ | ------ |
| firm_bounded のみ  | n/a    | 0      |
| + 標準 remediation | 106.4% | 76     |

JSON: `artifacts/monitoring/combo87106_firm_standard_remediation_trial.json`
