# deploy Stage1 校正 (L4) 期間別診断

- 生成: 2026-07-09T02:27:05.548398+00:00
- 比較期間: {'start': '2025-01-01', 'end': '2026-06-07'}
- 入力: `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv`
- JSON: `artifacts/monitoring/stage1_deploy_calibration_diagnostics/stage1_deploy_l4_period_diagnostics.json`

## 1. 2025 vs 2026 校正ドリフト

| 指標 | 値 |
| --- | ---: |
| ECE delta (2026-2025) [pt] | 0.09123037531369546 |
| 高確率 bin gap 2025 [pt] | 0.12947906838152723 |
| 高確率 bin gap 2026 [pt] | -0.4576624680592556 |
| ドリフト有意 | False |

## 2. EV 帯 1.25+ フラット買い (参考)

| 期間 | 回収率 % | 校正 gap pt |
| --- | ---: | ---: |
| 2025年 | 66.53717847423405 | (JSON 参照) |
| 2026 YTD | 70.25143189981556 | (JSON 参照) |

## 3. 再学習窓カウンターファクト

- 2025 ECE 最良: `{'key': 'train_2025_only', 'label': '2025年通年のみで fit', 'ece_pt': 7.879114027886658e-13}`
- 2026 YTD ECE 最良: `{'key': 'baseline_foldwise_v2', 'label': '現行 v2 (fold-wise LOO · isotonic)', 'ece_pt': 0.25295985320753195}`
- 2025 ECE 改善 (baseline 超): `True`

## 4. 次アクション

deploy 校正の再 fit 窓見直し (pre-2026 学習) と L4 再監査
