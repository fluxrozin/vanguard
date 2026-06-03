# Layer1 I4: odds drift / expected settlement odds / EV 再スケール診断

- generated_at: `2026-06-03T01:41:24.544898+00:00`
- protocol: leave_one_eval_window_out drift fit; c0_raw primary; c8 reference
- 主軸: c0_raw / 参考: c8 race+pop

## 1. drift model LOO 結果

### expected_settlement_odds_v1

- eval_2025H2: log_mae=0.2766, r2=0.9398, settle_corr=0.9258
- eval_2026H1: log_mae=0.2940, r2=0.9337, settle_corr=0.9074
- leak_risk: `high` flags=['的中/外れで drift 予測比が大きく乖離 (>0.15)']

### expected_settlement_odds_v2

- eval_2025H2: log_mae=0.2666, r2=0.9423, settle_corr=0.9256
- eval_2026H1: log_mae=0.2831, r2=0.9367, settle_corr=0.9070
- leak_risk: `high` flags=['的中/外れで drift 予測比が大きく乖離 (>0.15)']

### expected_settlement_odds_v3

- eval_2025H2: log_mae=0.2659, r2=0.9426, settle_corr=0.9282
- eval_2026H1: log_mae=0.2819, r2=0.9373, settle_corr=0.9099
- leak_risk: `high` flags=['的中/外れで drift 予測比が大きく乖離 (>0.15)']

## 2. EV 帯別 ROI / 単調性

| pattern | EV単調 | 逆転数 | 1.00-1.10 ROI | 1.10-1.25 ROI | 1.25+ ROI |
| ------- | ------ | -----: | ------------: | ------------: | --------: |
| E0      | NG     |      1 |         90.9% |         98.0% |     75.2% |
| E1      | NG     |      1 |         83.8% |         74.8% |     77.2% |
| E2      | NG     |      1 |         75.9% |         65.8% |     77.9% |
| E3      | NG     |      2 |         70.3% |         65.0% |     79.4% |
| E4      | OK     |      0 |         74.5% |         83.3% |     88.8% |
| E5      | NG     |      2 |         79.5% |         71.4% |     76.8% |

## 3. D6 funnel 再評価 (E0 vs E3)

### E0

- 弱EV除外: excluded=75.7% remaining=81.2% 逆転=NG
- gate: excluded=79.1% pass=84.8% 逆転=NG
- 購入=84.2% 見送り=—

### E3

- 弱EV除外: excluded=76.3% remaining=81.5% 逆転=NG
- gate: excluded=80.5% pass=83.0% 逆転=NG
- 購入=82.4% 見送り=—

### E5

- 弱EV除外: excluded=73.8% remaining=80.8% 逆転=NG
- gate: excluded=81.1% pass=80.2% 逆転=OK
- 購入=81.3% 見送り=—

## 4. 次工程判定

- E0 EV単調: `False` / D6購入=84.2%
- raw+drift (E1-E3) 単調性改善: `False`
- raw+drift で I5 へ: `False`
- c8 参考 (E4/E5) のみ改善: `True`
- t6-native EV 再設計 (Branch B): `True`

I4 主問い: raw + expected_settlement で EV 単調性/D6 が修復するか。 raw drift (E1-E3) が改善しない場合は t6-native EV 再設計へ (Branch B)。 c8 参考 (E4/E5) の単調性改善は calibration 効果であり drift 単独の成功ではない。

## 5. I4 結論固定 → Phase J へ

- raw + drift 補正では EV 単調性は回復しない。
- drift 補正は settlement との相関が高く、的中/外れで乖離も大きいため **leak risk high**。
- **expected_settlement_odds は本線 EV に採用しない**（診断用・分析用の補助変数に留める）。
- drift 補正後も D6 funnel の逆転（弱EV除外・gate で excluded > pass/remaining）が残る。
- **次工程: Phase J — t6-native EV 再設計**（旧 D6 gate/EV 帯の微調整ではなく、EV スコア自体の再設計）。
