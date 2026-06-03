# Layer1 I5: 再設計 OOF 凍結 + 4 preset 再 BT

- generated_at: `2026-06-03T09:41:00.925886+00:00`
- pipeline: I2-0 t6 Layer1 baseline + I3b LOO c8 (race-wise + popularity-band calibration)
- calibration: `c8_race_wise_popularity_band` (leave_one_eval_window_out (I3b))
- upstream WF: `artifacts/baseline_t6_native/full/baseline_t6_native_full_metrics.json`

## 1. Layer1 指標 (G2 raw vs I5 calibrated)

| 指標    | G2 raw |  I5 c8 |
| ------- | -----: | -----: |
| AUC-ROC | 0.7996 | 0.8028 |
| ECE     | 0.0153 | 0.0148 |
| NDCG@3  | 0.4773 | 0.4717 |
| Top1    |  29.1% |  28.2% |

## 2. 4 preset ROI (I5 vs G2-full)

| preset   | G2 ROI | I5 ROI | Δ (pt) |
| -------- | -----: | -----: | -----: |
| standard |  74.8% |  58.8% |  -16.0 |
| v3       |  69.5% |  84.7% |  +15.2 |
| D3       |  47.7% |  88.8% |  +41.1 |
| D6       |  68.7% |  87.9% |  +19.1 |

## 3. D6 採用ゲート

- all_passed: `False`
- D6 ROI (I5): `87.86026501462743`%
- D6 ROI (G2): `68.72766415500539`%
- Δ D6 (pt): `19.132600859622045`

| metric              | minimum              |  value | passed |
| ------------------- | -------------------- | -----: | ------ |
| compliance_passed   | true                 |    1.0 | OK     |
| D6 ROI (%)          | >= 100 (理想 >= 105) |   87.9 | NG     |
| D6 購入率 (%)       | >= 5                 |   37.0 | OK     |
| D6 窓別 ROI         | 片窓 90% 未満なし    |   83.1 | NG     |
| D6 Max DD vs v3 (%) | v3 より悪化しない    | -295.8 | OK     |
| D6 ROI 理想 (%)     | >= 105 (参考)        |   87.9 | NG     |
| future_info_pass    | pass                 |    1.0 | OK     |

## 4. 判定

- verdict: I5: D6 ROI ゲート未達。Layer1+calibration 再設計だけでは D6 回復に不足。本番採用・freeze 禁止継続。D6_t6 gate / EV 帯の再探索は Phase I 禁止事項のまま。
- proceed E5: `False`

## 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種調整
- adoption / freeze / shadow run / 本番投入 (ゲート PASS + 合議前)
