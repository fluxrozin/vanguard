# FPA009 ↔ FPA013 ↔ FPA014 (PG-9 標準新設計 trial #7)

| 項目             | 内容                                                                                                                                                                      |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FPA009 review    | [`20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026`](../20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026/review.md)                     |
| FPA012 review    | [`20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates`](../20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates/review.md)     |
| FPA013 review    | [`20260615_u4_production_performance_audit_fpa013_deploy_combined_remediation`](../20260615_u4_production_performance_audit_fpa013_deploy_combined_remediation/review.md) |
| FPA013b review   | [`20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates`](../20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates/review.md)         |
| FPA014 review    | [`20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7`](./review.md)                                                                          |
| PG-9 trial       | **#7**                                                                                                                                                                    |
| PG-9 Optuna JSON | `artifacts/monitoring/stage1_deploy_standard_redesign_fullwindow_hard/standard_redesign_optuna.json`                                                                      |

## 1. 標準プリセット (PG-9 #7)

| 指標       | FPA009 | FPA014 (PG-9) |
| ---------- | -----: | ------------: |
| 購入率     | 13.73% |        12.94% |
| 全体回収率 | 93.77% |       101.85% |

## 2. PG-9 ゴール

| ゴール                          | 充足  | 備考                 |
| ------------------------------- | ----- | -------------------- |
| PG-9 ROI 帯 (101-105%)          | ✅    | 標準のみ             |
| PG-9 参戦目標 (10-14%)          | ✅    | 標準のみ             |
| 指南書 G-BAND (標準 14-20%)     | ❌    | 3 系全体: ❌         |
| G-YEAR (標準)                   | ❌    | 2025 + 2026 YTD      |
| G-PR (利益最大 > 標準 > 別券種) | ✅    | 製品デフォルト       |
| G-PR 緩和 (標準 > 別券種)       | ✅    | PG-9 lane            |
| G-CORR                          | ❌    | §11 参照             |
| **3 系 Tier**                   | **C** | assign_adoption_tier |
| **PG-9 標準 Tier**              | **C** | 標準 pilot 候補      |

## 3. 月別購入件数 (標準 · ゲート後)

| 月    | 件数 |
| ----- | ---: |
| 1 月  |   71 |
| 2 月  |   63 |
| 3 月  |   97 |
| 4 月  |   72 |
| 5 月  |   93 |
| 6 月  |   45 |
| 7 月  |    0 |
| 8 月  |   52 |
| 9 月  |   37 |
| 10 月 |   48 |
| 11 月 |   37 |
| 12 月 |   43 |

## 4. 標準ゲート設定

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
  "halt_month_10": false,
  "stake_scale_month_07": 0.0,
  "stake_scale_month_08": 0.5,
  "stake_scale_month_09": 0.5,
  "stake_scale_month_10": 0.5,
  "apply_mode": "global"
}
```

## 5. 再現

```bash
uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit -- --review-id 20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7
```

**本番 TOML 自動反映**: 禁止
