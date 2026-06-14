# FPA009 ↔ FPA012 ↔ FPA013 対照 (組み合わせ是正)

| 項目             | 内容                                                                                                                                                                  |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FPA009 review    | [`20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026`](../20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026/review.md)                 |
| FPA012 review    | [`20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates`](../20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates/review.md) |
| FPA013 review    | [`20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates`](./review.md)                                                                              |
| MILP 標準        | volume_v2 **#15**                                                                                                                                                     |
| MILP 守備        | PG-7 **#17**                                                                                                                                                          |
| ゲート源         | **joint_v2_gates**                                                                                                                                                    |
| ゲート 標準+集中 | joint volume_v2 **#24**                                                                                                                                               |
| ゲート 守備      | PG-7 gate recovery **#64**                                                                                                                                            |

## 1. 全体回収率 · 購入率

| プリセット | FPA009 回収率 | FPA013 回収率 |   Δ pt | FPA009 購入率 | FPA013 購入率 |
| ---------- | ------------: | ------------: | -----: | ------------: | ------------: |
| 標準       |        93.77% |        73.12% | -20.66 |        13.73% |        17.29% |
| 集中       |        91.12% |       101.59% | +10.47 |        42.81% |        31.40% |
| 守備       |        92.54% |        96.88% |  +4.34 |         8.22% |         7.74% |

## 2. 採用ゴール充足 (§0.6)

| ゴール                          | 充足  | 備考                                         |
| ------------------------------- | ----- | -------------------------------------------- |
| G-ROI (3 系 ≥100%)              | ❌    | 全体 4961 レース                             |
| G-YEAR (2025 + 2026 YTD)        | ❌    | 年次スライス                                 |
| G-PR (利益最大 > 標準 > 別券種) | ✅    | pr_foc=31.40% · pr_std=17.29% · pr_def=7.74% |
| G-BAND (指南書帯)               | ❌    | v3_g_band 参照帯                             |
| G-CORR (相関の絶対値 < 0.4)     | ❌    | §11 参照                                     |
| **Tier 判定**                   | **C** | assign_adoption_tier · v3_g_band baseline    |

## 3. ゲート設定

### 標準 (`standard`)

```json
{
  "exclude_odds_under_3": false,
  "exclude_odds_3_5": true,
  "exclude_odds_5_10": true,
  "exclude_odds_10_20": false,
  "exclude_odds_20_plus": true,
  "halt_month_07": true,
  "halt_month_08": true,
  "halt_month_09": false,
  "halt_month_10": true,
  "stake_scale_month_07": 0.0,
  "stake_scale_month_08": 0.0,
  "stake_scale_month_09": 0.0,
  "stake_scale_month_10": 0.5,
  "apply_mode": "year_2025_q3_only"
}
```

### 集中 (`focus`)

```json
{
  "exclude_odds_under_3": true,
  "exclude_odds_3_5": true,
  "exclude_odds_5_10": false,
  "exclude_odds_10_20": true,
  "exclude_odds_20_plus": true,
  "halt_month_07": true,
  "halt_month_08": true,
  "halt_month_09": true,
  "halt_month_10": true,
  "stake_scale_month_07": 1.0,
  "stake_scale_month_08": 0.0,
  "stake_scale_month_09": 1.0,
  "stake_scale_month_10": 0.0,
  "apply_mode": "year_2025_q3_only"
}
```

### 守備 (`defensive`)

```json
{
  "exclude_odds_under_3": true,
  "exclude_odds_3_5": true,
  "exclude_odds_5_10": true,
  "exclude_odds_10_20": false,
  "exclude_odds_20_plus": true,
  "halt_month_07": true,
  "halt_month_08": false,
  "halt_month_09": true,
  "halt_month_10": true,
  "stake_scale_month_07": 0.0,
  "stake_scale_month_08": 0.0,
  "stake_scale_month_09": 0.0,
  "stake_scale_month_10": 1.0,
  "apply_mode": "year_2025_only"
}
```

## 4. 再現

```bash
uv run task analysis:fpa013-deploy-combined-remediation-audit -- --review-id 20260615_u4_production_performance_audit_fpa013_deploy_combined_remediation
```
