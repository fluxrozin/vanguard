# Phase J3.5: prototype basket diagnostic

- generated_at: `2026-06-03T03:29:04.650577+00:00`
- plan: `docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md`

## 1. J3 券種別 verdict (深掘り整理)

- **win**: `monitor_only`
- **wide**: `keep_candidate_with_topk_constraint`
- **exacta**: `hold_with_constraints`
- **quinella**: `hold_due_to_sparse_sample`

## 2. shadow 診断候補

- `P1_wide_core_topk:top3`
- `P4_combined_conservative:wide_top3_quin_favfav_exacta_top1`

## 3. 横断比較表

| prototype                   | variant                           | bet_types            | ticket ROI | race recovery | n     | exclude top3 | verdict                               |
| --------------------------- | --------------------------------- | -------------------- | ---------- | ------------- | ----- | ------------ | ------------------------------------- |
| P0_baseline_by_bet_type     | win_baseline                      | win                  | 86.3%      | 84.6%         | 5517  | 83.6%        | `monitor_only`                        |
| P0_baseline_by_bet_type     | wide_baseline                     | wide                 | 81.3%      | 83.9%         | 24840 | 80.1%        | `reject_as_ev_main`                   |
| P0_baseline_by_bet_type     | exacta_baseline                   | exacta               | 72.6%      | 73.9%         | 5908  | 68.0%        | `hold_with_constraints`               |
| P0_baseline_by_bet_type     | quinella_baseline                 | quinella             | 91.3%      | 91.0%         | 1378  | 87.0%        | `hold_due_to_sparse_sample`           |
| P1_wide_core_topk           | top1                              | wide                 | 87.6%      | 87.7%         | 2468  | 84.6%        | `keep_candidate_with_topk_constraint` |
| P1_wide_core_topk           | top3                              | wide                 | 81.9%      | 82.6%         | 6787  | 80.6%        | `candidate_for_shadow_diagnostic`     |
| P1_wide_core_topk           | top5                              | wide                 | 81.9%      | 82.8%         | 9245  | 80.6%        | `keep_candidate_with_topk_constraint` |
| P2_exacta_constrained       | top1_per_race                     | exacta               | 77.7%      | 77.5%         | 2661  | 73.6%        | `hold_with_constraints`               |
| P3_quinella_favfav_baseline | fav_fav_no_score_filter           | quinella             | 92.0%      | 91.7%         | 1212  | 89.1%        | `hold_due_to_sparse_sample`           |
| P4_combined_conservative    | wide_top3_quin_favfav_exacta_top1 | wide,quinella,exacta | 82.0%      | 82.3%         | 10660 | 81.0%        | `candidate_for_shadow_diagnostic`     |

## 4. prototype 詳細

### P0_baseline_by_bet_type

- 各券種現行 baseline
- **win_baseline**: ROI 86.3% · race_mean_profit_rate -15.4% · n=5517 · max_payout_share -8.0% · `monitor_only`
- **wide_baseline**: ROI 81.3% · race_mean_profit_rate -16.1% · n=24840 · max_payout_share -2.2% · `reject_as_ev_main`
- **exacta_baseline**: ROI 72.6% · race_mean_profit_rate -26.1% · n=5908 · max_payout_share -6.1% · `hold_with_constraints`
- **quinella_baseline**: ROI 91.3% · race_mean_profit_rate -9.0% · n=1378 · max_payout_share -21.5% · `hold_due_to_sparse_sample`

### P1_wide_core_topk

- wide core tier + top1/top3/top5 per race
- **top1**: ROI 87.6% · race_mean_profit_rate -12.3% · n=2468 · max_payout_share -8.4% · `keep_candidate_with_topk_constraint`
- **top3**: ROI 81.9% · race_mean_profit_rate -17.4% · n=6787 · max_payout_share -3.0% · `candidate_for_shadow_diagnostic`
- **top5**: ROI 81.9% · race_mean_profit_rate -17.2% · n=9245 · max_payout_share -2.6% · `keep_candidate_with_topk_constraint`

### P2_exacta_constrained

- exacta fav_head / fav_to_long / reverse_gap + top1 per race
- **top1_per_race**: ROI 77.7% · race_mean_profit_rate -22.5% · n=2661 · max_payout_share -6.5% · `hold_with_constraints`

### P3_quinella_favfav_baseline

- quinella fav+fav score 選別なし (sparse 注意)
- **fav_fav_no_score_filter**: ROI 92.0% · race_mean_profit_rate -8.3% · n=1212 · max_payout_share -16.8% · `hold_due_to_sparse_sample`

### P4_combined_conservative

- wide core top3 + quinella fav+fav + exacta constrained top1 (win 除外)
- **wide_top3_quin_favfav_exacta_top1**: ROI 82.0% · race_mean_profit_rate -17.7% · n=10660 · max_payout_share -2.0% · `candidate_for_shadow_diagnostic`

## 5. 棄却 prototype

- `P0_baseline_by_bet_type:wide_baseline`

## 6. 禁止 (継続)

- D6_t6 gate 設計
- EV 帯閾値チューニング
- 券種構成確定
- 実購入ロジック変更
- adoption 更新
- freeze / shadow run / 本番投入
