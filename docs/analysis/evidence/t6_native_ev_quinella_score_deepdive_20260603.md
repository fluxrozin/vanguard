# Phase J3.4: quinella score deepdive

- generated_at: `2026-06-03T03:22:07.501462+00:00`
- plan: `docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md`
- quinella_tickets: 1378
- quinella_races: 1255
- tickets_per_race: 1.1

## 1. 仮説

- **Q1**: 馬連は wide より EV が高く、exacta より安定する中間券種である
- **Q2**: joint_top2_prob / market_pair_prob の乖離に選別力がある
- **Q3**: popularity mismatch、人気馬+中穴・中穴+中穴に勝ち筋がある
- **Q4**: fav+fav は安定するが EV は伸びにくい
- **Q5**: long+long は高配当依存で、再現性が低い
- **Q6**: top-k per race 制限で ROI が改善する
- **Q7**: wide core tier と重複しすぎるなら、役割分離が必要

## 2. 券種横断 baseline (ticket ROI)

- quinella: ROI 91.3% (n=1378)
- wide: ROI 81.3% (n=24840)
- exacta: ROI 72.6% (n=5908)
- win: ROI 86.3% (n=5517)

## 3. 仮説判定

- **Q1_mid_risk_mid_return**: supported=`True` — quinella ROI=91.3%, wide=81.3%, exacta=72.6%
- **Q2_joint_market_divergence**: supported=`False` — ev_gap / ev_ratio top30 funnel
- **Q3_popularity_mismatch_edge**: supported=`False` — fav+mid=0.8180124223602484, mid+mid=0.0
- **Q4_fav_fav_stable_low_ev**: supported=`True` — fav+fav ROI=0.9198019801980198
- **Q5_long_long_outlier**: supported=`True` — long+long ROI=0.0
- **Q6_top_k_improves**: supported=`False` — top1=False, top3=False
- **Q7_wide_role_overlap**: supported=`False` — core_share=0.11756168359941944, roi_gap=0.002303531100067091

## 4. quinella verdict (診断ラベル)

- **quinella**: `hold_due_to_sparse_sample`
- sparse_sample: `True` (n=1378)
- top_k_viable: `False`
- payout_stable_after_top3_exclusion: `False`

## 5. baseline

- ticket ROI: 91.3% (n=1378) · race_mean_profit_rate: -9.0% · race_mean_recovery_rate: 91.0%

## 6. wide core overlap (Q7)

- quinella core structure share: 11.8%
- wide core ROI: 81.5%
- role_separation_needed: `False`

## 7. primary score 深掘り

### quinella_ev_gap

- baseline ticket ROI: 91.3%
- top-k per race (virtual):
  - top1: ROI 91.0% (n=1255) —
  - top3: ROI 91.3% (n=1378) —
  - top5: ROI 91.3% (n=1378) —
- pair structure:
  - fav+long: ROI 390.0% (n=3)
  - fav+fav: ROI 92.0% (n=1212)
  - fav+mid: ROI 81.8% (n=161)
  - long+long: ROI 0.0% (n=1)
  - mid+mid: ROI 0.0% (n=1)
- payout sensitivity:
  - top 1 excluded: ROI 89.4% (n=1377)
  - top 3 excluded: ROI 87.0% (n=1375)
  - top 5 excluded: ROI 85.1% (n=1373)
  - top 10 excluded: ROI 81.6% (n=1368)

### quinella_ev_ratio

- baseline ticket ROI: 91.3%
- top-k per race (virtual):
  - top1: ROI 92.1% (n=1255) —
  - top3: ROI 91.3% (n=1378) —
  - top5: ROI 91.3% (n=1378) —
- pair structure:
  - fav+long: ROI 390.0% (n=3)
  - fav+fav: ROI 92.0% (n=1212)
  - fav+mid: ROI 81.8% (n=161)
  - long+long: ROI 0.0% (n=1)
  - mid+mid: ROI 0.0% (n=1)
- payout sensitivity:
  - top 1 excluded: ROI 89.4% (n=1377)
  - top 3 excluded: ROI 87.0% (n=1375)
  - top 5 excluded: ROI 85.1% (n=1373)
  - top 10 excluded: ROI 81.6% (n=1368)

### quinella_joint_top2_prob

- baseline ticket ROI: 91.3%
- top-k per race (virtual):
  - top1: ROI 90.8% (n=1255) —
  - top3: ROI 91.3% (n=1378) —
  - top5: ROI 91.3% (n=1378) —
- pair structure:
  - fav+long: ROI 390.0% (n=3)
  - fav+fav: ROI 92.0% (n=1212)
  - fav+mid: ROI 81.8% (n=161)
  - long+long: ROI 0.0% (n=1)
  - mid+mid: ROI 0.0% (n=1)
- payout sensitivity:
  - top 1 excluded: ROI 89.4% (n=1377)
  - top 3 excluded: ROI 87.0% (n=1375)
  - top 5 excluded: ROI 85.1% (n=1373)
  - top 10 excluded: ROI 81.6% (n=1368)

### quinella_popularity_mismatch_score

- baseline ticket ROI: 91.3%
- top-k per race (virtual):
  - top1: ROI 90.4% (n=1255) —
  - top3: ROI 91.3% (n=1378) —
  - top5: ROI 91.3% (n=1378) —
- pair structure:
  - fav+long: ROI 390.0% (n=3)
  - fav+fav: ROI 92.0% (n=1212)
  - fav+mid: ROI 81.8% (n=161)
  - long+long: ROI 0.0% (n=1)
  - mid+mid: ROI 0.0% (n=1)
- payout sensitivity:
  - top 1 excluded: ROI 89.4% (n=1377)
  - top 3 excluded: ROI 87.0% (n=1375)
  - top 5 excluded: ROI 85.1% (n=1373)
  - top 10 excluded: ROI 81.6% (n=1368)

## 8. 禁止 (継続)

- D6_t6 gate 設計
- EV 帯閾値チューニング
- 券種構成確定
- 実購入ロジック変更
- adoption 更新
- freeze / shadow run / 本番投入
