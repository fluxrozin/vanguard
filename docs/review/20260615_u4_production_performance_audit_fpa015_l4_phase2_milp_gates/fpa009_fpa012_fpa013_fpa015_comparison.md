# FPA009 ↔ FPA012 ↔ FPA013 ↔ FPA015 (L4 Phase 2 MILP + 系別ゲート)

| 項目            | 内容                                                                                                                                                                      |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FPA009 review   | [`20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026`](../20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026/review.md)                     |
| FPA012 review   | [`20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates`](../20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates/review.md)     |
| FPA013 review   | [`20260615_u4_production_performance_audit_fpa013_deploy_combined_remediation`](../20260615_u4_production_performance_audit_fpa013_deploy_combined_remediation/review.md) |
| FPA013b review  | [`20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates`](../20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates/review.md)         |
| FPA015 review   | [`20260615_u4_production_performance_audit_fpa015_l4_phase2_milp_gates`](./review.md)                                                                                     |
| MILP 標準       | PG-L4-1 **#56**                                                                                                                                                           |
| MILP 利益最大   | PG-L4-2 **#16**                                                                                                                                                           |
| MILP 別券種     | PG-7 **#17**                                                                                                                                                              |
| ゲート 標準     | PG-L4-4 **#4**                                                                                                                                                            |
| ゲート 利益最大 | PG-L4-4 **#38**                                                                                                                                                           |
| ゲート 別券種   | PG-L4-4 **#49**                                                                                                                                                           |

## 1. 全体回収率 · 購入率

| プリセット | FPA009 回収率 | FPA015 回収率 |  Δ pt | FPA009 購入率 | FPA015 購入率 |
| ---------- | ------------: | ------------: | ----: | ------------: | ------------: |
| 標準       |        93.77% |       103.04% | +9.27 |        13.73% |        14.09% |
| 集中       |        91.12% |       100.02% | +8.90 |        42.81% |        34.27% |
| 守備       |        92.54% |       100.09% | +7.54 |         8.22% |         7.52% |

## 2. 採用ゴール充足 (§0.6)

| ゴール                          | 充足  | 備考                                         |
| ------------------------------- | ----- | -------------------------------------------- |
| G-ROI (3 系 ≥100%)              | ✅    | 全体 4961 レース                             |
| G-YEAR (2025 + 2026 YTD)        | ❌    | 年次スライス                                 |
| G-PR (利益最大 > 標準 > 別券種) | ✅    | pr_foc=34.27% · pr_std=14.09% · pr_def=7.52% |
| G-BAND (指南書帯)               | ❌    | v3_g_band baseline                           |
| G-CORR (相関の絶対値 < 0.4)     | ❌    | §11 参照                                     |
| **3 系組み合わせ Tier**         | **B** | assign_adoption_tier · v3_g_band             |

## 3. PG-L4-4 系別 Tier (参考)

| 系       | 単系 study best Tier | trial |
| -------- | -------------------- | ----: |
| 標準     | **C**                |    #4 |
| 利益最大 | **B**                |   #38 |
| 別券種   | **B**                |   #49 |

## 4. ゲート設定

### 標準 (`standard`)

```json
{
  "exclude_odds_under_3": false,
  "exclude_odds_3_5": true,
  "exclude_odds_5_10": false,
  "exclude_odds_10_20": false,
  "exclude_odds_20_plus": false,
  "halt_month_07": true,
  "halt_month_08": false,
  "halt_month_09": false,
  "halt_month_10": true,
  "stake_scale_month_07": 1.0,
  "stake_scale_month_08": 0.5,
  "stake_scale_month_09": 1.0,
  "stake_scale_month_10": 0.5,
  "apply_mode": "year_2025_q3_only"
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
  "stake_scale_month_08": 1.0,
  "stake_scale_month_09": 0.5,
  "stake_scale_month_10": 1.0,
  "apply_mode": "year_2025_q3_only"
}
```

### 守備 (`defensive`)

```json
{
  "exclude_odds_under_3": true,
  "exclude_odds_3_5": false,
  "exclude_odds_5_10": true,
  "exclude_odds_10_20": false,
  "exclude_odds_20_plus": true,
  "halt_month_07": true,
  "halt_month_08": true,
  "halt_month_09": false,
  "halt_month_10": true,
  "stake_scale_month_07": 0.0,
  "stake_scale_month_08": 0.5,
  "stake_scale_month_09": 0.0,
  "stake_scale_month_10": 1.0,
  "apply_mode": "global"
}
```

## 5. 再現

```bash
uv run task analysis:stage1-l4-fpa015-audit -- --review-id 20260615_u4_production_performance_audit_fpa015_l4_phase2_milp_gates
```

**本番 TOML 自動反映**: 禁止
