# Doctrine Integration P10 — `loss_trouble_count_3runs` Gate 3 再確認 — 2026-05-27

## 概要

Gate 2 案 B 可決（counts 3 列のみ Layer1）に伴い、`loss_trouble_count_3runs` の **符号・寄与**を counts-only スモークで再確認した。one-hot `prev_loss_trouble` 単列 ablation との対照も記録する。

## 実行

既存 run を再利用（本日完走・再実行不要）。

| 項目     | 値                                                                                                              |
| -------- | --------------------------------------------------------------------------------------------------------------- |
| task     | `uv run task analysis:p10-prev-loss-counts-smoke`                                                               |
| config   | `configs/backtest/layer1_pure_P10_prev_loss_counts_only_20260527.toml`                                          |
| run_dir  | `artifacts/backtest/layer1_pure_P10_prev_loss_counts_only_smoke_P10_prev_loss_counts_20260527/20260527-183520/` |
| 監査 CSV | `feature_importance_shap_signed.csv` / `feature_importance_shap.csv`                                            |

## `loss_trouble_count_3runs`（counts-only run）

| 指標                      | 値                                                                 |
| ------------------------- | ------------------------------------------------------------------ |
| SHAP 符号付き             | **+1.93e-04**（わずかにプラス）                                    |
| SHAP abs                  | **0.02954**（counts 3 列中最大・rank **9**）                       |
| `mean_logloss_calibrated` | **0.2359**（fold 平均・ablation batch 正本）                       |
| `n_features`              | **59**                                                             |
| `decision`                | **FAIL**（ROI 1.004 < 1.030・DD -39.7% < -30% — 研究スモーク想定） |

## 対照（one-hot `prev_loss_trouble` 単列）

| 指標                      | 値                                         |
| ------------------------- | ------------------------------------------ |
| SHAP 符号付き             | **+5.19e-04**（プラス・counts より大）     |
| `mean_logloss_calibrated` | **0.2362**（counts より **+0.0003** 悪化） |

## 他 counts 列（同一 run）

| 列                          | SHAP 符号付き | 解釈メモ                         |
| --------------------------- | ------------- | -------------------------------- |
| `loss_pace_count_3runs`     | **-0.0151**   | Gate 2 #8 思想整合（マイナス）   |
| `loss_position_count_3runs` | **-0.0043**   | Gate 2 #8 思想整合（マイナス）   |
| `loss_trouble_count_3runs`  | **+1.93e-04** | 極小プラス・abs 寄与は相対的に大 |

## 推奨（Gate 2 案 B vs Gate 3 フォロー）

| 判定軸          | 結論                                                                                                                                 |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| Layer1 採用     | **維持（keep）** — Gate 2 案 B で counts 3 列一括採用済み。trouble 単独除外の根拠はない（logloss は counts run が最良）              |
| 符号フォロー    | **Gate 3 フォロー完了（waiver）** — 符号はプラスだが **極小（~2e-4）** で pace/position のマイナスと比べ無視可能。再 ablation は不要 |
| one-hot trouble | **Layer1 除外維持** — 符号プラス・logloss 劣化。Decision / 温存コードのみ                                                            |
| Gate 2 #8       | pace/position で **部分充足** のまま。trouble は #8 厳密マイナスには寄与しないが、採用セットから外す理由にならない                   |

## 参照

- [P10 ablation batch](./doctrine_integration_P10_prev_loss_ablation_batch_20260527.md)
- [counts-only adoption](./doctrine_integration_P10_counts_only_layer1_adoption_20260527.md)
- [Gate 2 P10 minutes](./doctrine_integration_gate2_p10_council_minutes_20260527.md)
