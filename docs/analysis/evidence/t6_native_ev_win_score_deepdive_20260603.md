# Phase J3.1: win score deepdive

- generated_at: `2026-06-03T02:45:12.936865+00:00`
- plan: `docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md`
- win_tickets: 5517

## 1. 仮説

- **H1**: 現行 score が市場過小評価馬を下位 decile に落としている
- **H2**: longshot / 中穴帯の払戻外れ値で D1 ROI が膨らんでいる
- **H3**: 特定 race 条件・odds 帯・人気帯にだけ D1 高 ROI が集中している
- **H4**: win_ev_gap と win_longshot_distortion_score は逆方向 signal を拾っている
- **H5**: 単勝では ratio 系より gap / distortion / rank gap 系を別設計すべき

## 2. 仮説判定 (構造分解)

- **H1_market_undervalued_in_d1**: supported=`False` — model decile 高 x market decile 低 の D1 ROI を確認
- **H2_longshot_payout_outlier**: supported=`True` — D1 longshot シェア / top hit 除外後 ROI
- **H3_conditional_concentration**: supported=`False` — odds 帯 / 人気帯 / field_size 別偏り
- **H4_gap_vs_longshot_divergence**: supported=`False` — gap-longshot 相関が低い = 逆方向 signal の可能性
- **H5_ratio_vs_gap_redesign**: supported=`True` — D1 ROI: gap/longshot > ratio なら ratio 単独設計は非優先

## 3. 次工程 (score 単位)

- `win_ev_gap`: **reject_outlier_driven**
- `win_longshot_distortion_score`: **reject_outlier_driven**
- `win_ev_ratio`: **hold_monitor**
- `win_logit_gap`: **hold_pending_structure**
- `win_rank_gap`: **hold_monitor**
- `win_favorite_overbet_penalty_score`: **reject_outlier_driven**

## 4. primary score 深掘り

### win_ev_gap

- D1 ROI: 101.7% (n=551) · D10 ROI: 86.8% · bottom_decile_anomaly_detected=`True` · higher_is_better=`True`
- payout sensitivity (exclude top hits):
  - top 1 excluded: ROI 90.3% (n=550)
  - top 3 excluded: ROI 76.5% (n=548)
  - top 5 excluded: ROI 66.8% (n=546)
  - top 10 excluded: ROI 46.5% (n=541)
- D1 by popularity:
  - fav_1_3: ROI 40.5% (n=33)
  - mid_4_6: ROI 107.4% (n=317)
  - long_7_plus: ROI 102.3% (n=201)
- D1 longshot popularity share: 36.5%

### win_longshot_distortion_score

- D1 ROI: 180.5% (n=67) · D10 ROI: 52.4% · bottom_decile_anomaly_detected=`True` · higher_is_better=`True`
- payout sensitivity (exclude top hits):
  - top 1 excluded: ROI 83.5% (n=66)
- D1 by popularity:
  - fav_1_3: ROI — (n=0)
  - mid_4_6: ROI — (n=0)
  - long_7_plus: ROI 180.5% (n=67)
- D1 longshot popularity share: 100.0%

### win_ev_ratio

- D1 ROI: 70.1% (n=551) · D10 ROI: 96.9% · bottom_decile_anomaly_detected=`False` · higher_is_better=`True`
- payout sensitivity (exclude top hits):
  - top 1 excluded: ROI 65.8% (n=550)
  - top 3 excluded: ROI 59.1% (n=548)
  - top 5 excluded: ROI 54.2% (n=546)
  - top 10 excluded: ROI 46.4% (n=541)
- D1 by popularity:
  - fav_1_3: ROI 69.7% (n=350)
  - mid_4_6: ROI 74.2% (n=164)
  - long_7_plus: ROI 55.4% (n=37)
- D1 longshot popularity share: 6.7%

## 5. H4 cross-score (gap vs longshot)

- correlation: 1.0
- D1 overlap n: 67

## 6. 禁止 (継続)

- D6_t6 gate 設計
- EV 帯閾値チューニング
- 券種構成確定
- 実購入ロジック変更
- adoption 更新
- freeze / shadow run / 本番投入
