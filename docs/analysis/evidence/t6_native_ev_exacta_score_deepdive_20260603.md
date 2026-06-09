# Phase J3.3: exacta score deepdive

- generated_at: `2026-06-03T03:08:44.621080+00:00`
- plan: `docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md`
- exacta_tickets: 5908
- exacta_races: 2741
- tickets_per_race: 2.2

## 1. 仮説

- **E1**: 馬単は unordered pair / product score では復活しない
- **E2**: 1着側の人気・モデル順位・市場順位が ROI を強く左右する
- **E3**: 2着側は「強い馬」より「相手として残る馬」の条件が重要
- **E4**: A→B と B→A の reverse gap に EV 情報がある
- **E5**: favorite head / upset head で別 regime が存在する
- **E6**: formation 制約を入れると top-k per race の ROI が改善する

## 2. 仮説判定

- **E1_unordered_pair_fails**: supported=`False` — ordered vs joint_prob top30 screening
- **E2_head_popularity_drives_roi**: supported=`True` — head band ROIs={'fav': 0.7495479094605255, 'long': 0.0, 'mid': 0.43207792207792206}
- **E3_tail_partner_conditions**: supported=`True` — tail band ROIs={'fav': 0.8060672514619883, 'long': 0.8518529862174579, 'mid': 0.5486563178100484}
- **E4_reverse_gap_signal**: supported=`True` — high-low reverse penalty ROI diff=0.14832857601830562
- **E5_regime_split**: supported=`True` — fav_head ROI=0.7495479094605255, upset_head ROI=0.0
- **E6_formation_topk_improves**: supported=`True` — top3_improves=False, best_formation=fav_to_long ROI=0.9044878048780488

## 3. exacta verdict (診断ラベル)

- **exacta**: `hold_with_constraints`
- structural_edge_found: `True`
- top_k_per_race_viable: `False`
- payout_outlier_sensitive: `True`

## 4. baseline

- ticket ROI: 72.6% (n=5908) · race_mean_profit_rate: -26.1% · race_mean_recovery_rate: 73.9%

## 5. primary score 深掘り

### exacta_ordered_ev_gap

- baseline ticket ROI: 72.6%
- top-k per race (virtual):
  - top1: ROI 82.4% (n=2741) ↑
  - top3: ROI 72.0% (n=5569) —
  - top5: ROI 72.8% (n=5895) —
  - top10: ROI 72.6% (n=5908) —
- top formations:
  - fav_to_long: ROI 90.4% (n=1039)
  - fav_to_fav: ROI 82.2% (n=2562)
  - mid_to_fav: ROI 75.6% (n=148)
  - fav_to_mid: ROI 57.1% (n=1974)
  - long_to_fav: ROI 0.0% (n=42)
- payout sensitivity (exclude top hits):
  - top 1 excluded: ROI 71.0% (n=5907)
  - top 3 excluded: ROI 68.0% (n=5905)
  - top 5 excluded: ROI 65.8% (n=5903)
  - top 10 excluded: ROI 61.6% (n=5898)

### exacta_ordered_ev_ratio

- baseline ticket ROI: 72.6%
- top-k per race (virtual):
  - top1: ROI 77.3% (n=2741) ↑
  - top3: ROI 73.3% (n=5569) —
  - top5: ROI 72.8% (n=5895) —
  - top10: ROI 72.6% (n=5908) —
- top formations:
  - fav_to_long: ROI 90.4% (n=1039)
  - fav_to_fav: ROI 82.2% (n=2562)
  - mid_to_fav: ROI 75.6% (n=148)
  - fav_to_mid: ROI 57.1% (n=1974)
  - long_to_fav: ROI 0.0% (n=42)
- payout sensitivity (exclude top hits):
  - top 1 excluded: ROI 71.0% (n=5907)
  - top 3 excluded: ROI 68.0% (n=5905)
  - top 5 excluded: ROI 65.8% (n=5903)
  - top 10 excluded: ROI 61.6% (n=5898)

### exacta_formation_score

- baseline ticket ROI: 72.6%
- top-k per race (virtual):
  - top1: ROI 75.8% (n=2741) ↑
  - top3: ROI 73.5% (n=5569) —
  - top5: ROI 72.8% (n=5895) —
  - top10: ROI 72.6% (n=5908) —
- top formations:
  - fav_to_long: ROI 90.4% (n=1039)
  - fav_to_fav: ROI 82.2% (n=2562)
  - mid_to_fav: ROI 75.6% (n=148)
  - fav_to_mid: ROI 57.1% (n=1974)
  - long_to_fav: ROI 0.0% (n=42)
- payout sensitivity (exclude top hits):
  - top 1 excluded: ROI 71.0% (n=5907)
  - top 3 excluded: ROI 68.0% (n=5905)
  - top 5 excluded: ROI 65.8% (n=5903)
  - top 10 excluded: ROI 61.6% (n=5898)

### exacta_reverse_penalty

- baseline ticket ROI: 72.6%
- top-k per race (virtual):
  - top1: ROI 80.4% (n=2741) ↑
  - top3: ROI 75.2% (n=5569) —
  - top5: ROI 72.8% (n=5895) —
  - top10: ROI 72.6% (n=5908) —
- top formations:
  - fav_to_long: ROI 90.4% (n=1039)
  - fav_to_fav: ROI 82.2% (n=2562)
  - mid_to_fav: ROI 75.6% (n=148)
  - fav_to_mid: ROI 57.1% (n=1974)
  - long_to_fav: ROI 0.0% (n=42)
- payout sensitivity (exclude top hits):
  - top 1 excluded: ROI 71.0% (n=5907)
  - top 3 excluded: ROI 68.0% (n=5905)
  - top 5 excluded: ROI 65.8% (n=5903)
  - top 10 excluded: ROI 61.6% (n=5898)

## 6. 禁止 (継続)

- D6_t6 gate 設計
- EV 帯閾値チューニング
- 券種構成確定
- 実購入ロジック変更
- adoption 更新
- freeze / shadow run / 本番投入
