# Phase T U1 — 保守プリセット再設計 ablation

## 要点

- **この文書の目的**: 保守プリセット再設計 ablation (A→B→C) の結果を記録する。
- **読者が取る判断**: 採用候補があるか、次 phase に進むか。
- **いま関係あること**: 正本 eval `full_202501_202602` · モデル v2c baseline。

- generated_at: **2026-06-09T16:20:28.175166+00:00**
- experiment_id: `phase_t_u1_conservative_preset_ablation`
- phases_run: ['A', 'B', 'C', 'baseline']

## 1. ベースライン (現行保守)

- ROI: **92.12%**
- 購入率: **61.48%**
- 最大DD: **-0.4768**

## 2. Ablation A — min_odds_wide 除外

| variant                  |     ROI | 購入率 |  最大DD | 最低条件 | 理想 |
| ------------------------ | ------: | -----: | ------: | -------- | ---- |
| min_odds_wide=2.5 (除外) |  99.82% | 26.16% | -0.2187 | OK       | —    |
| min_odds_wide=3.0 (除外) | 109.99% | 15.33% | -0.1773 | OK       | —    |
| min_odds_wide=3.5 (除外) | 132.39% | 10.44% | -0.1156 | OK       | —    |
| min_odds_wide=4.0 (除外) | 134.13% |  8.40% | -0.1202 | OK       | —    |

## 3. Ablation B — 1番人気ワイド EV ペナルティ

| variant                                |     ROI | 購入率 |  最大DD | 最低条件 | 理想 |
| -------------------------------------- | ------: | -----: | ------: | -------- | ---- |
| favorite_included_wide_ev_penalty=0.95 |  92.70% | 57.61% | -0.4453 | NG       | —    |
| favorite_included_wide_ev_penalty=0.9  |  98.63% | 54.22% | -0.2006 | OK       | —    |
| favorite_included_wide_ev_penalty=0.85 |  98.08% | 50.76% | -0.2092 | OK       | —    |
| favorite_included_wide_ev_penalty=0.8  | 100.83% | 44.63% | -0.1604 | OK       | —    |

## 4. Ablation C — 低オッズワイド EV ペナルティ

| variant                                   |    ROI | 購入率 |  最大DD | 最低条件 | 理想 |
| ----------------------------------------- | -----: | -----: | ------: | -------- | ---- |
| low_odds_wide_ev_penalty=0.95 (odds<=3.0) | 93.10% | 58.44% | -0.4330 | NG       | —    |
| low_odds_wide_ev_penalty=0.9 (odds<=3.0)  | 94.67% | 55.25% | -0.3365 | NG       | —    |
| low_odds_wide_ev_penalty=0.85 (odds<=3.0) | 93.04% | 52.11% | -0.4017 | NG       | —    |
| low_odds_wide_ev_penalty=0.8 (odds<=3.0)  | 93.84% | 46.47% | -0.3414 | NG       | —    |

## 5. 推奨

- next_phase: **conservative_preset_adoption_review**
- best_variant: **a_min_odds_wide_4_0**

- 最低条件を満たす variant が 7 件ある。
- ROI 最大: min_odds_wide=4.0 (除外) (134.13%)。
