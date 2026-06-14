# FPA009 ↔ FPA012 対照 (購入後ゲート #200)

| 項目          | 内容                                                                                                                                                  |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| FPA009 review | [`20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026`](../20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026/review.md) |
| FPA012 review | [`20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates`](./review.md)                                                            |
| PG-3 trial    | **#200** (Tier **B**)                                                                                                                                 |
| MILP          | FPA009 同一 (v3 OOF · v4 是正 · ticket_gates=null)                                                                                                    |
| ゲート        | **購入後のみ** — PG-3 best #200                                                                                                                       |

## 1. 全体回収率 · 購入率

| プリセット | FPA009 回収率 | FPA012 回収率 |   Δ pt | FPA009 購入率 | FPA012 購入率 |
| ---------- | ------------: | ------------: | -----: | ------------: | ------------: |
| 標準       |        93.77% |       116.87% | +23.10 |        13.73% |         6.19% |
| 集中       |        91.12% |       111.08% | +19.95 |        42.81% |        21.35% |
| 守備       |        92.54% |       107.25% | +14.70 |         8.22% |         5.83% |

## 2. 採用ゴール充足 (§0.6)

| ゴール                    | 充足  | 備考                                        |
| ------------------------- | ----- | ------------------------------------------- | --- | -------- |
| G-ROI (3 系 ≥100%)        | ✅    | 全体 4961 レース                            |
| G-YEAR (2025 + 2026 YTD)  | ❌    | 年次スライス                                |
| G-PR (標準 > 集中 > 守備) | ❌    | pr_std=6.19% · pr_foc=21.35% · pr_def=5.83% |
| G-CORR (                  | 相関  | < 0.4)                                      | ❌  | §11 参照 |
| **Tier 判定**             | **B** | PG-3 Optuna と同一ロジック                  |

## 3. ゲート設定 (#200)

### 標準 (`standard`)

```json
{
  "exclude_odds_under_3": true,
  "exclude_odds_3_5": false,
  "exclude_odds_5_10": true,
  "exclude_odds_10_20": false,
  "exclude_odds_20_plus": true,
  "halt_month_07": false,
  "halt_month_08": false,
  "halt_month_09": true,
  "halt_month_10": false,
  "stake_scale_month_07": 0.0,
  "stake_scale_month_08": 0.5,
  "stake_scale_month_09": 0.0,
  "stake_scale_month_10": 0.0,
  "apply_mode": "global"
}
```

### 集中 (`focus`)

```json
{
  "exclude_odds_under_3": false,
  "exclude_odds_3_5": false,
  "exclude_odds_5_10": true,
  "exclude_odds_10_20": true,
  "exclude_odds_20_plus": false,
  "halt_month_07": false,
  "halt_month_08": true,
  "halt_month_09": true,
  "halt_month_10": false,
  "stake_scale_month_07": 1.0,
  "stake_scale_month_08": 0.5,
  "stake_scale_month_09": 1.0,
  "stake_scale_month_10": 0.0,
  "apply_mode": "year_2025_only"
}
```

### 守備 (`defensive`)

```json
{
  "exclude_odds_under_3": true,
  "exclude_odds_3_5": false,
  "exclude_odds_5_10": true,
  "exclude_odds_10_20": false,
  "exclude_odds_20_plus": false,
  "halt_month_07": true,
  "halt_month_08": false,
  "halt_month_09": false,
  "halt_month_10": true,
  "stake_scale_month_07": 0.5,
  "stake_scale_month_08": 0.5,
  "stake_scale_month_09": 1.0,
  "stake_scale_month_10": 0.5,
  "apply_mode": "year_2025_only"
}
```

## 4. 再現

```bash
uv run task analysis:fpa012-deploy-postpurchase-gates-audit -- --review-id 20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates
```
