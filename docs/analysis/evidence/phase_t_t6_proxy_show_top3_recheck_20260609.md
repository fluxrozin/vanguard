# Phase T T6-proxy show/top3 再確認

- generated_at: `2026-06-08T17:45:07.510645+00:00`
- candidate: **`t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c`**
- baseline: **`t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c`**
- ablation:
  [`phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.md`](./phase_t_t5_v2d_show_top3_joint_target_ablation_20260609.md)

## 0. Verdict

| 項目                          | 結果                                  |
| ----------------------------- | ------------------------------------- |
| **recheck verdict**           | **show_top3_proxy_improved_vs_ext_a** |
| **pipeline (proceed 正本)**   | **PASS**                              |
| **proceed (proxy)**           | **True**                              |
| **adoption_reference (参考)** | **NG**                                |
| **show/top3 standard ROI**    | **127.6%**                            |
| **vs EXT-A proxy delta**      | **+40.2pp**                           |

## 1. EXT-A proxy との月別比較 (standard · doctrine BT)

| 月      | show/top3 |  EXT-A |    delta |
| ------- | --------: | -----: | -------: |
| 2024-03 |    132.9% | 127.2% |   +5.7pp |
| 2024-04 |     96.9% |   0.0% |  +96.9pp |
| 2024-05 |     46.8% |   0.0% |  +46.8pp |
| 2024-06 |    156.0% |  54.3% | +101.7pp |
| 2024-07 |    257.3% | 307.1% |  -49.8pp |

## 2. pipeline (proceed 正本)

| チェック      | 結果 |
| ------------- | ---- |
| proxy BT 完走 | True |
| 標準 破産なし | True |
| DSR ≥ 0.80    | True |
| PBO ≤ 0.50    | True |

## 3. 月別 (show/top3 · standard)

| 月      |    ROI | 判定 |
| ------- | -----: | ---- |
| 2024-03 | 132.9% | PASS |
| 2024-04 |  96.9% | PASS |
| 2024-05 |  46.8% | NG   |
| 2024-06 | 156.0% | PASS |
| 2024-07 | 257.3% | PASS |

## 4. doctrine_reference

| preset       | 合計 ROI | 備考 |
| ------------ | -------: | ---- |
| standard     |   127.6% | 参考 |
| conservative |    93.3% | 参考 |

## 5. 注意

- L1=t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c · proxy holdout=proxy_gap_2024H1 再確認。
- baseline=t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c · 参考 JSON=phase_t_t6_proxy_q_asset_reconnect_20260608.json。
- T-G6-proxy proceed は pipeline 正本。adoption_reference は参考。
- standard BT は apply_standard_bt_doctrine_policy 適用済み。
- 正式 Release C は sealed_2026Q3 + T-G6 を維持。
- standard doctrine ROI delta vs EXT-A proxy: +40.2pp。
- recheck_verdict: show_top3_proxy_improved_vs_ext_a。

JSON 正本: `artifacts/monitoring/phase_t_t6_proxy_show_top3_recheck_20260609.json`
