# Phase J3.2: wide score deepdive

- generated_at: `2026-06-03T03:11:42.699286+00:00`
- plan: `docs/history/plans/phase-remediation/v31_phase_j3_bet_type_native_ev.md`
- wide_tickets: 24840
- wide_races: 3149
- tickets_per_race: 7.9

## 1. 仮説

- **W1**: wide は候補数が多すぎて全体 EV を薄めている
- **W2**: long+long が明確に悪く、default off 候補である
- **W3**: fav+mid / mid+mid に限定すれば core wide として残せる
- **W4**: fav+fav は保険券種としては機能するが EV 主力ではない
- **W5**: wide score は raw EV ではなく structure-adjusted EV が必要
- **W6**: race あたり候補数を制限すると ROI が改善する

## 2. 候補数支配

- wide share: 66.0% (24840 / 37643)

## 3. 仮説判定

- **W1_candidate_dilution**: supported=`True` — tickets_per_race=7.9, baseline ROI=81.3%
- **W2_long_long_default_off**: supported=`True` — long+long ROI=0.7775294847920546, baseline=0.812567945751036
- **W3_core_wide_viable**: supported=`True` — core best structure ROI=0.8387210119465917
- **W4_fav_fav_insurance**: supported=`False` — fav+fav ROI=0.8240247552376604 (< baseline, hit role candidate)
- **W5_structure_adjusted_needed**: supported=`False` — structure_adjusted top30 funnel vs raw ev_ratio
- **W6_top_k_improves_roi**: supported=`True` — top3=True, top5=True

## 4. wide verdict (診断ラベル)

- `all_wide`: **reject_as_ev_main**
- `core_tier`: **keep_candidate_with_topk_constraint**
- `insurance_tier`: **monitor_only**
- `experimental_tier`: **monitor_only**
- `long_long`: **default_off_candidate**

## 5. structure tier 判定

- **core**: `keep_candidate` · tier ROI 81.5%
- **insurance**: `monitor_only` · tier ROI 82.4%
- **experimental**: `monitor_only` · tier ROI 84.2%
- **disabled**: `default_off_candidate` · tier ROI 77.8%

## 6. structure 別 (ticket recovery / race profit rate)

- fav+fav: ticket ROI 82.4% (n=6573) · race_mean_profit_rate -18.7% · race_mean_recovery_rate 81.3% (n_races=2998)
- fav+long: ticket ROI 84.2% (n=2179) · race_mean_profit_rate -5.2% · race_mean_recovery_rate 94.8% (n_races=838)
- fav+mid: ticket ROI 80.9% (n=8840) · race_mean_profit_rate -18.1% · race_mean_recovery_rate 81.9% (n_races=2467)
- long+long: ticket ROI 77.8% (n=4865) · race_mean_profit_rate -22.2% · race_mean_recovery_rate 77.8% (n_races=1388)
- mid+mid: ticket ROI 83.9% (n=2383) · race_mean_profit_rate -19.6% · race_mean_recovery_rate 80.4% (n_races=1495)

## 7. primary score 深掘り

### wide_ev_ratio

- baseline ticket ROI: 81.3% · race_mean_profit_rate: -16.1% · race_mean_recovery_rate: 83.9%
- top-k per race (virtual):
  - top1: ticket ROI 96.3% (n=3149, races=3149) ↑
  - top3: ticket ROI 89.2% (n=8921, races=3149) ↑
  - top5: ticket ROI 86.4% (n=13581, races=3149) ↑
  - top10: ticket ROI 83.4% (n=21026, races=3149) ↑
- top30 funnel: remaining 87.5% · excluded 78.6% · screening_effective=`True`

### wide_structure_adjusted_ev

- baseline ticket ROI: 81.3% · race_mean_profit_rate: -16.1% · race_mean_recovery_rate: 83.9%
- top-k per race (virtual):
  - top1: ticket ROI 90.9% (n=3149, races=3149) ↑
  - top3: ticket ROI 87.8% (n=8921, races=3149) ↑
  - top5: ticket ROI 84.9% (n=13581, races=3149) ↑
  - top10: ticket ROI 81.6% (n=21026, races=3149) ↑
- top30 funnel: remaining 84.8% · excluded 79.7% · screening_effective=`True`

### wide_ev_gap

- baseline ticket ROI: 81.3% · race_mean_profit_rate: -16.1% · race_mean_recovery_rate: 83.9%
- top-k per race (virtual):
  - top1: ticket ROI 91.1% (n=3149, races=3149) ↑
  - top3: ticket ROI 89.9% (n=8921, races=3149) ↑
  - top5: ticket ROI 86.5% (n=13581, races=3149) ↑
  - top10: ticket ROI 83.3% (n=21026, races=3149) ↑
- top30 funnel: remaining 88.7% · excluded 78.1% · screening_effective=`True`

## 8. 次工程

- tier `core`: **keep_candidate**
- tier `insurance`: **monitor_only**
- tier `experimental`: **monitor_only**
- tier `disabled`: **default_off_candidate**
- `wide_ev_ratio`: **keep_candidate**
- `wide_structure_adjusted_ev`: **keep_candidate**
- `wide_ev_gap`: **keep_candidate**

## 9. quality notes

- failed: 2 LightGBM timeout flaky tests
- unrelated_to_j3_2: `True`
- targeted_j3_2_tests: passed
- lint/format/typecheck: passed

## 10. 禁止 (継続)

- D6_t6 gate 設計
- EV 帯閾値チューニング
- 券種構成確定
- 実購入ロジック変更
- adoption 更新
- freeze / shadow run / 本番投入
