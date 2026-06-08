# Phase T T6-proxy — proxy holdout Q 資産再接続 BT

- generated_at: `2026-06-08T15:52:14.394926+00:00`
- run_mode: **`full`**
- bt_status: **`PROXY_COMPLETE`**
- design: [`phase_t_t0_proxy_holdout_design_20260608.md`](./phase_t_t0_proxy_holdout_design_20260608.md)

## 0. Verdict

| 項目                             | 結果                   |
| -------------------------------- | ---------------------- |
| **pipeline (proceed 正本)**      | **PASS**               |
| **proceed (proxy)**              | **True**               |
| **adoption_reference (参考)**    | **NG**                 |
| **proxy 窓**                     | **`proxy_gap_2024H1`** |
| **標準 proxy ROI (doctrine BT)** | **87.4%**              |

**要点**: T-G6-proxy の **proceed** はパイプライン検証のみ。**Release C 採否**は sealed_2026Q3 + **T-G6 正式**。

## 1. proxy holdout

| 項目     | 値                                                                                                                   |
| -------- | -------------------------------------------------------------------------------------------------------------------- |
| 期間     | 2024-03-01 .. 2024-07-19                                                                                             |
| レース数 | **1368**                                                                                                             |
| OOF      | `artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_proxy_gap_2024H1.csv` |

## 2. pipeline (proceed 正本)

| チェック           | 結果 |
| ------------------ | ---- |
| OOF 準備完了       | True |
| proxy BT 完走      | True |
| 標準 破産なし      | True |
| 資本制約データ完備 | True |
| DSR ≥ 0.80         | True |
| PBO ≤ 0.50         | True |

## 3. adoption_reference (正式 T-G6 型 · 参考)

- verdict: **NG** (proxy proceed には不使用)
- 標準 holdout ROI: **87.37926593689633%**
- DSR: **0.99999999999791** · PBO: **0.35**

| チェック                | 結果  |
| ----------------------- | ----- |
| 標準 holdout ROI ≥ 100% | False |
| 月別 ROI ≥ 90%          | False |
| 標準破産なし            | True  |

### 月別 (標準 preset · doctrine BT)

| 月      |    ROI | 判定 |
| ------- | -----: | ---- |
| 2024-03 | 127.2% | PASS |
| 2024-04 |   0.0% | NG   |
| 2024-05 |   0.0% | NG   |
| 2024-06 |  54.3% | NG   |
| 2024-07 | 307.1% | PASS |

## 4. doctrine_reference (参考列)

standard BT は `apply_standard_bt_doctrine_policy` 適用済み (T-30 Core/Satellite/Research)。

| preset       | 合計 ROI | 扱い     |
| ------------ | -------: | -------- |
| standard     |    87.4% | 参考のみ |
| conservative |    93.1% | 参考のみ |

### 月別 (保守 preset · 参考)

| 月      |    ROI | 判定 |
| ------- | -----: | ---- |
| 2024-03 | 109.9% | PASS |
| 2024-04 |  85.3% | NG   |
| 2024-05 |  89.6% | NG   |
| 2024-06 |  94.7% | PASS |
| 2024-07 |  76.5% | NG   |

## 5. 正式 Release C (据置)

- 窓: **sealed_2026Q3** · ゲート: **T-G6** · トリガ: 2026 Q3 DB/OOF 到着後

## 6. 注意

- L1=t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c · proxy holdout=proxy_gap_2024H1。
- T-G6-proxy proceed は pipeline 正本 (BT 完走 · DSR/PBO · 破産なし)。
- standard BT は apply_standard_bt_doctrine_policy (T-30 Core/Satellite/Research) 適用済み。
- 正式 Release C は sealed_2026Q3 + T-G6 を維持。
- BT 正本: OOF static odds + DB settlement supplement (odds_anomaly 時系列なし)。
- 本番 TOML / flag 変更なし。
- proxy holdout 標準 preset ROI (doctrine BT): 87.4%。
- adoption_reference (正式 T-G6 型 · 参考): NG。

JSON 正本: `artifacts/monitoring/phase_t_t6_proxy_q_asset_reconnect_20260608.json`
