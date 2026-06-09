# Phase R R5 — Q 資産再接続 BT (precheck)

- generated_at: `2026-06-05T01:30:52.488702+00:00`
- run_mode: **`precheck`**
- plan: [`v37_phase_r_l1_pipeline_rebuild.md`](../../history/plans/phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)

## 1. R4 → R5 引き継ぎ

| 項目           | 値                                                      |
| -------------- | ------------------------------------------------------- |
| R4 overall     | **NG**                                                  |
| R4 best_method | **なし (c8 温存)**                                      |
| R5 L1 正本     | **`c8_baseline`** (= Q2 `c8_race_wise_popularity_band`) |
| R4 新候補使用  | **False**                                               |

棄却候補: `c9_favorite1_band_scale`, `c10_c8_isotonic_stack`, `c11_low_proba_then_c8`

## 2. R5 方針

- L1: **c8_baseline 温存** (R4 新候補は使わない)
- 再接続: Q2 c8 · Q3 券種 · Q4 プロファイル · Q5 資金制約
- holdout: **`sealed_2026Q2`** のみ · 2026 Q1 は採用判定に使わない
- 本番 flag / TOML: **変更なし**

## 3. sealed holdout カバレッジ (precheck)

| 項目     | 値                       |
| -------- | ------------------------ |
| レース数 | **600**                  |
| 期間     | 2026-04-04 〜 2026-05-31 |
| 月       | ['2026-04', '2026-05']   |
| 6 月 OOF | **pending**              |

## 4. R-G5 precheck

- verdict: **NG**
- proceed (正式): **False**
- proceed_provisional: **False**
- 標準 holdout ROI: **96.30643193306607%**
- DSR: **0.6133255014606819** · PBO: **0.2**

| チェック                | 結果  |
| ----------------------- | ----- |
| 標準 holdout ROI ≥ 100% | False |
| 月別 ROI ≥ 90%          | False |
| 標準破産なし            | False |
| DSR ≥ 0.80              | False |
| PBO ≤ 0.50              | True  |

### 月別 (標準 preset)

| 月      |    ROI | 判定 |
| ------- | -----: | ---- |
| 2026-04 |  87.3% | NG   |
| 2026-05 | 103.7% | PASS |

## 5. eval 参考 · G-Q4 構造

- eval BT (c8_baseline): `artifacts/monitoring/phase_r_r5_pro_quint_bt_eval_c8_baseline_20260605.json` · ROI **101.0%**
- G-Q4 構造ゲート (eval): **PASS** — 分散復活は G-Q4 + 見送り逆転解消が両方必要

## 6. holdout BT

- `artifacts/monitoring/phase_r_r5_pro_quint_bt_holdout_sealed_2026Q2_20260605.json`

## 7. 注意

- R4 新校正候補 (c9/c10/c11) は使用しない — c8_baseline 温存。
- R4 handoff: G-R4 NG · baseline=c8_race_wise_popularity_band。
- Q2 c8 + Q4 profile + Q5 capital constraint を pro_quint に再接続 (本番 TOML/flag 変更なし)。
- 2026 Q1 (sealed_2026Q1) は採用判定に使用しない。
- holdout: sealed_2026Q2 · 600 races · months=['2026-04', '2026-05']。
- 6 月 OOF pending — 本 run は R5-precheck · 正式 R-G5 は R5-final 待ち。
- precheck 暫定条件未達 — holdout 改善または 6 月分待ち。**合議: NG 固定 · 非適応改善禁止**

## 8. 合議判断 (固定)

- **R-G5 precheck**: 赤に近い暫定 **NG** — proceed_provisional **False**
- **重い所見**: 4 月 ROI **87.3%** (月別 90% 未達) · 標準資金制約**破産あり**
- **方針**: c8_baseline 継続 · R4 新候補棄却 · 本番反映不可 · holdout 結果に合わせた調整禁止
- **次**: 6 月 OOF 到着後 **R5-final** のみ (判定方針は変更しない)

JSON 正本: `artifacts/monitoring/phase_r_r5_q_asset_reconnect_precheck_20260605.json`
