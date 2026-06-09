# Phase R R0 — 新 holdout 封印宣言 · 母数確認

- verified_at: **2026-06-04**
- plan: [`v37_phase_r_l1_pipeline_rebuild.md`](../../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)
- Phase Q クローズ: [`phase_q_q7_no_go_closure_20260605.md`](./phase_q_q7_no_go_closure_20260605.md)
- 目的: 新 holdout **2026-04-01 〜 2026-06-30** の母数確認と **封印宣言**

## 1. 判定サマリー

| 項目                 | 結果                     |
| -------------------- | ------------------------ |
| 封印窓キー           | **`sealed_2026Q2`**      |
| 暦上の期間           | 2026-04-01 〜 2026-06-30 |
| OOF ユニークレース数 | **600**                  |
| OOF 実データ範囲     | 2026-04-04 〜 2026-05-31 |
| 2026-06 OOF          | **未到着 (pending)**     |
| 目安 500 レース      | **PASS**                 |
| 決済カバレッジ       | **600/600** (100.0%)     |
| eval/Q1 非重複       | **PASS**                 |
| **verdict**          | **`holdout_sealed_ok`**  |
| **proceed**          | **True** — R1/R2/R3 着手 |

## 2. 封印宣言

| 項目             | 内容                              |
| ---------------- | --------------------------------- |
| 封印日           | 2026-06-04                        |
| fit 禁止         | **はい**                          |
| 閾値探索禁止     | **はい**                          |
| 中間採用判断禁止 | **はい**                          |
| 採用判定         | **R-G5 のみ** (新 holdout)        |
| 2026 Q1          | **診断専用** · 採用 GO/NO-GO 不可 |

## 3. データ源

| 種別             | パス                                                                                           |
| ---------------- | ---------------------------------------------------------------------------------------------- |
| OOF ソース       | `artifacts/baseline_t6_native/i5/oof_predictions_eval_2026H1.csv`                              |
| holdout スライス | `artifacts/baseline_t6_native/i5/oof_predictions_sealed_2026Q2.csv`                            |
| 決済 supplement  | `artifacts/monitoring/preset_backtest_milp_settlement/settlement_supplement_sealed_2026Q2.csv` |

## 4. 月別内訳

| 月      | ユニークレース数 |
| ------- | ---------------: |
| 2026-04 |              264 |
| 2026-05 |              336 |

## 5. 非重複確認

| 対象              | 重複レース数 |
| ----------------- | -----------: |
| 診断 Q1 (2026 Q1) |            0 |
| eval 2023_2024    |            0 |
| eval 2024_2025    |            0 |

## 6. 注意 · 次アクション

- 封印後は fit · 閾値探索 · 中間採用判断に使用しない (R-G5 のみ)。
- 2026 Q1 (sealed_2026Q1) は診断専用 · 採用 GO/NO-GO 不可。
- 2026-06 OOF 到着後は母数 evidence を更新するが、封印方針は維持する。

- **R1**: t6-native 管線監査
- **R2 + R3**: 2026 Q1 失敗分解 · 市場 baseline (並行可)

JSON 正本: `artifacts/monitoring/phase_r_r0_new_holdout_seal_20260605.json`
