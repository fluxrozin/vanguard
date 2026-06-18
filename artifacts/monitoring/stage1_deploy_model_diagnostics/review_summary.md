# deploy Stage1 生モデル (L3) 期間別診断

- 生成: 2026-06-15T05:09:59.418622+00:00
- 比較期間: {'start': '2025-01-01', 'end': '2026-06-07'}
- 入力: `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv`
- JSON: `artifacts/monitoring/stage1_deploy_model_diagnostics/stage1_deploy_l3_period_diagnostics.json`

## 1. 2025 vs 2026 ランキング/校正

| 指標 | 値 |
| --- | ---: |
| ECE delta (2026-2025) [pt] | -0.31574085925332973 |
| win AUC delta (2026-2025) | -0.004957576018479126 |
| ランキング劣化 | False |

## 2. EV 帯 1.25+ フラット買い (参考)

| 期間 | 回収率 % |
| --- | ---: |
| 2025年 | 70.36879432624113 |
| 2026 YTD | 74.85572019917211 |

## 3. 次アクション

L3 生モデル再学習または特徴量ドリフト調査 (2025 通年 EV1.25+ が 75% 未満)
