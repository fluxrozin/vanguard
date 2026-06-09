# Phase K: prototype shadow diagnostic

- generated_at: `2026-06-03T03:34:48.348036+00:00`
- plan: `docs/history/plans/phase-remediation/v32_phase_k_prototype_shadow_diagnostic.md`

## 1. J3 最終結論 (参照)

- **win**: `monitor_only`
- **wide**: `keep_candidate_with_topk_constraint`
- **exacta**: `hold_with_constraints`
- **quinella**: `hold_due_to_sparse_sample`

### shadow 候補 (J3.5)

- `P1_wide_core_topk:top3`
- `P4_combined_conservative:wide_top3_quin_favfav_exacta_top1`

### 棄却

- all-wide baseline as EV main
- win bottom-decile signal as outlier-driven

## 2. 横断比較

| scenario                 | ticket ROI | Δ baseline | race recovery | gap  | exclude top3 | tickets/race       | verdict                    |
| ------------------------ | ---------- | ---------- | ------------- | ---- | ------------ | ------------------ | -------------------------- |
| K0_baseline              | 81.0%      | —          | 82.4%         | 1.3% | 80.2%        | 11.82626453031731  | `monitor_only`             |
| K0_non_win_baseline      | 80.1%      | —          | 81.8%         | 1.7% | 79.2%        | 10.092994030788564 | `monitor_only`             |
| K1_wide_core_top3        | 81.9%      | 0.6%       | 82.6%         | 0.7% | 80.6%        | 2.75               | `candidate_for_shadow_run` |
| K2_combined_conservative | 82.0%      | 1.9%       | 82.3%         | 0.3% | 81.0%        | 3.35748031496063   | `candidate_for_shadow_run` |
| K3_wide_core_top1        | 87.6%      | 6.3%       | 87.7%         | 0.1% | 84.6%        | 1.0                | `monitor_only`             |
| K3_wide_core_top5        | 81.9%      | 0.6%       | 82.8%         | 0.9% | 80.6%        | 3.7459481361426255 | `monitor_only`             |
| K3_combined_top1_wide    | 84.3%      | 4.2%       | 84.1%         | 0.2% | 82.6%        | 1.9971653543307086 | `monitor_only`             |

## 3. primary scenario 詳細

### K0_baseline

- shadow_verdict: `monitor_only`
- window ROI spread: 0.2%
  - eval_2025H2: ROI 81.1% (n=19814)
  - eval_2026H1: ROI 80.9% (n=17829)
- bet-type contribution:
  - exacta: profit share 22.4% · ROI 72.6%
  - quinella: profit share 1.7% · ROI 91.3%
  - wide: profit share 65.3% · ROI 81.3%
  - win: profit share 10.6% · ROI 86.3%

### K0_non_win_baseline

- shadow_verdict: `monitor_only`
- window ROI spread: 0.1%
  - eval_2025H2: ROI 80.1% (n=16767)
  - eval_2026H1: ROI 80.1% (n=15359)
- bet-type contribution:
  - exacta: profit share 25.1% · ROI 72.6%
  - quinella: profit share 1.9% · ROI 91.3%
  - wide: profit share 73.1% · ROI 81.3%

### K1_wide_core_top3

- shadow_verdict: `candidate_for_shadow_run`
- window ROI spread: 3.1%
  - eval_2025H2: ROI 80.4% (n=3426)
  - eval_2026H1: ROI 83.5% (n=3361)

### K2_combined_conservative

- shadow_verdict: `candidate_for_shadow_run`
- window ROI spread: 2.1%
  - eval_2025H2: ROI 81.1% (n=5716)
  - eval_2026H1: ROI 83.1% (n=4944)
- bet-type contribution:
  - exacta: profit share 30.8% · ROI 77.7%
  - quinella: profit share 5.1% · ROI 92.0%
  - wide: profit share 64.1% · ROI 81.9%

## 4. sensitivity (K3)

- **K3_wide_core_top1**: ROI 87.6% · Δ 6.3% · `monitor_only`
- **K3_wide_core_top5**: ROI 81.9% · Δ 0.6% · `monitor_only`
- **K3_combined_top1_wide**: ROI 84.3% · Δ 4.2% · `monitor_only`

## 5. Phase K 結論（K0.4 凍結）

> `candidate_for_shadow_run` = Phase L shadow run 設計へ進める候補。**adoption / 本番採用ではない。**

- K1: `candidate_for_shadow_run`
- K2: `candidate_for_shadow_run`
- K3_wide_core_top1: ROI 高いが coverage 薄 → sensitivity 扱い（`monitor_only`）
- K0_baseline: `monitor_only`
- candidate_for_shadow_run: ['K1_wide_core_top3', 'K2_combined_conservative']
- ROI は依然 100% 未満 → **adoption 不可**
- verdict 閾値: **変更しない**（後付け最適化を避ける）
- next_step: `Phase L: production-like shadow run design`（実購入ロジック変更ではない）

## 6. 禁止 (継続)

- D6_t6 gate 設計
- EV 帯閾値チューニング
- 券種構成確定
- 実購入ロジック変更
- adoption 更新
- freeze / 本番 shadow run / 本番投入
