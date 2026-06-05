# Phase T T5-v1 Failure Diagnostic

- generated_at: **2026-06-05**
- candidate: `t5_ft_pure_core_huber_residual_v1`
- T5 eval: [`phase_t_t5_dual_metric_eval_20260605.md`](./phase_t_t5_dual_metric_eval_20260605.md)

## 0. Verdict

**結論**: 実装・符号・join は正常。
**Huber が r_hat をほぼ全馬で負に縮退**し、正残差検出に失敗。次は **v2a/v2b**。

| 診断軸                 | 結果                   |
| ---------------------- | ---------------------- |
| residual 契約          | **PASS**               |
| r_hat 分布             | **COLLAPSED_NEGATIVE** |
| sign hit (underpriced) | **0.0179%**            |
| top-3 race recall      | **4.5%**               |

## 1. Residual contract

- 再計算 vs 保存: max |Δ| = **0.00e+00**
- 符号反転率: **0%**
- レース内 implied 合計≈1: **100.0%**

## 2. Target distribution

- 勝率: **7.36%**
- 正残差率 (r>0): **7.36%**
- underpriced (r>0.05): **7.36%**

## 3. r_hat distribution

- mean: **-0.0596** · max: **0.0089**
- positive rate: **0.34%**

**解釈**: 平均回帰により **r_hat が負一色**。max も **0.0089** と閾値未満。

## 4. Sign hit 定義の切り分け

| 定義                     |      値 | 注意                     |
| ------------------------ | ------: | ------------------------ |
| 全サンプル r_hat>0       |   0.34% | —                        |
| underpriced のみ r_hat>0 | 0.0179% | **T5 P4 採用**           |
| 全サンプル符号一致       |   92.3% | 負残差多数で見かけ上高い |

## 5. Top-k positive residual recall

- top-1 race recall: **0.70%**
- top-3 race recall: **4.5%**
- top-5 race recall: **11.3%**

## 6. Root cause

- implementation_sign_join_ok
- huber_mean_regression_negative_collapse
- positive_residual_detection_failed

## 7. Recommended next

1. **v2a_positive_residual_detection**
2. **v2b_residual_ranking**

## 8. v2 sketch

- **v2a**: `positive_market_residual_flag` + weighted BCE/focal
- **v2b**: レース内 residual ranking (LambdaRank / pairwise)
- **v2c**: calibration は v2a/v2b 改善後
- **EXT-A**: v2 で sign/recall 改善後

JSON 正本: `artifacts/monitoring/phase_t_t5_v1_failure_diagnostic_20260605.json`
