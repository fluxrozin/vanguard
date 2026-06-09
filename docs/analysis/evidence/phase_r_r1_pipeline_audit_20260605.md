# Phase R R1 — t6-native データ管線監査

- verified_at: **2026-06-04**
- plan: [`v37_phase_r_l1_pipeline_rebuild.md`](../../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)
- 目的: Phase I 以降の t6-native 管線を end-to-end 監査し **R4 着手 go/no-go** を固定する

## 1. 判定サマリー

| 項目                 | 結果                      |
| -------------------- | ------------------------- |
| **G-R1 verdict**     | **`pipeline_audit_pass`** |
| **proceed**          | **True** — R4 着手前提    |
| blocker 件数         | **0**                     |
| waiver 件数          | **1**                     |
| t6 契約検査          | **PASS**                  |
| 窓 slicing           | **PASS**                  |
| settlement/t6 中央値 | **1.2695**                |

## 2. 管線 lineage

| 項目        | 値                                                                             |
| ----------- | ------------------------------------------------------------------------------ |
| OOF ソース  | `i2_0`                                                                         |
| 校正        | `c8_race_wise_popularity_band`                                                 |
| ラベル      | I2-0 t6 Layer1 baseline + I3b LOO c8 (race-wise + popularity-band calibration) |
| upstream WF | `artifacts/baseline_t6_native/full/baseline_t6_native_full_metrics.json`       |
| I5 manifest | `artifacts/baseline_t6_native/i5/baseline_t6_native_i5_metrics.json`           |

## 3. 特徴量生成パス

- 採用 stage: **i2_0** · t6 market 列 12 件
- 全 WF t6 Layer1: **True**
- legacy odds 由来: **False**

## 4. OOF · 窓 slicing

| 窓          | 実データ範囲             |  行数 | 判定 |
| ----------- | ------------------------ | ----: | ---- |
| eval_2025H2 | 2025-07-05 〜 2025-12-28 | 23125 | PASS |
| eval_2026H1 | 2026-01-04 〜 2026-05-31 | 20642 | PASS |

## 5. t6 vs settlement 整合

- settlement/t6 中央値: **1.2695**(I1 診断参照 ~1.27)
- 購入 odds = settlement: **False**(False 必須)

## 6. リーク候補

- **eval_2026H1_sealed_2026Q2_overlap** (waiver): eval_2026H1 に sealed_2026Q2 期間のレース 600/600 が含まれる。校正 fit · WF eval に holdout 候補が混在。
- **diagnostic_q1_vs_sealed_q2** (info): 診断 Q1 と sealed_2026Q2 の重複 0 レース(0 必須 · R0 確認済)
- **settlement_odds_in_oof_columns** (info): settlement_odds は OOF 列として BT 決済参照のみ。購入 odds は pre_race_odds_t6 固定。

## 7. blocker 一覧

- (なし)

## 8. waiver 一覧

- **eval_2026H1_sealed_2026Q2_overlap**: eval_2026H1 に sealed_2026Q2 期間のレース 600/600 が含まれる。校正 fit · WF eval に holdout 候補が混在。 — remediation: R4 で eval fit 窓から sealed_2026Q2 期間を除外した新 WF · 校正第3ラウンドを実施する。R-G5 判定は sealed スライスのみを使用する。

## 9. 注意 · 次アクション

- R4 着手前の go/no-go 監査。本番 TOML / flag は変更しない。
- 採用 holdout 窓: sealed_2026Q2(2026-04-01 〜 2026-06-30)。
- 2026 Q1 は診断専用 · 採用 GO/NO-GO 不可。
- 参照: layer1_t6_model_diagnostic_20260603 · standard_v31_t6_native_failure_analysis_20260603
- G-R1 PASS — R4 着手前提を満たす(waiver は R4 で remediation)。

- **R2 + R3**: 2026 Q1 失敗分解 · 市場 baseline(並行可)
- **R4**: L1 再 WF · 校正第3(eval/holdout 分離 remediation 含む)

JSON 正本: `artifacts/monitoring/phase_r_r1_pipeline_audit_20260605.json`
