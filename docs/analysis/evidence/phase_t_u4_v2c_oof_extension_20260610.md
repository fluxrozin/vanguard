# Phase T U4 — v2c OOF 延伸

## 要点

- **この文書の目的**: v2c 正本 OOF を 2026-06-07 まで延伸した証跡である。
- **読者が取る判断**: 延伸成功なら U4 ステップ 1（標準失敗解剖）へ進む。
- **結論**: status = **extension_complete**

- generated_at: `2026-06-10`
- extension: `2026-03-01` 〜 `2026-06-07`
- prior_oof_end: `2026-02-28`

## 1. カバレッジ

| 項目                      | 値         |
| ------------------------- | ---------- |
| 延伸レース数              | 948        |
| 検証窓レース数 (3〜4月)   | 564        |
| 封印窓レース数 (5/1〜6/7) | 384        |
| 実データ終端              | 2026-06-07 |
| ギャップ                  | None       |

## 2. 出力パス

| キー       | パス                                                                                                                                           |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| full       | `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv`                          |
| validation | `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_u4_validation_202603_20260430.csv` |
| sealed     | `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_u4_sealed_202605_20260607.csv`     |

## 3. 決済サプリ

| 窓         | パス                                                                                                                   |
| ---------- | ---------------------------------------------------------------------------------------------------------------------- |
| validation | `artifacts/monitoring/phase_t_u4_v2c_oof_extension_settlement/settlement_supplement_u4_validation_202603_20260430.csv` |
| sealed     | `artifacts/monitoring/phase_t_u4_v2c_oof_extension_settlement/settlement_supplement_u4_sealed_202605_20260607.csv`     |

## 4. 注記

- DB 実データは 2026-06-07 まで到着済み。延伸対象は v2c OOF アーティファクトのみ。
- 既存 2026-02-28 以前の校正済み行は変更しない。

JSON 正本: `artifacts/monitoring/phase_t_u4_v2c_oof_extension_20260610.json`
