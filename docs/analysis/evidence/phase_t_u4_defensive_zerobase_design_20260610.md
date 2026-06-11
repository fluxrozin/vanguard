# Phase T U4 — 守備 (defensive) ゼロベース設計

## 要点

- **目的**: 標準が崩れる局面で損失を抑える退避先プリセットをゼロベース設計する。
- **結論**: status = **adopted**
- **採用候補**: def_s2_wide_exclude

## 1. 会計モード

| 用途             | モード                           |
| ---------------- | -------------------------------- |
| 選別 ablation    | `focus_v31_portfolio_equal_3000` |
| 本評価・採用判定 | `production_pipeline`            |

## 2. 窓分割

| 区分             | 期間                   |
| ---------------- | ---------------------- |
| 候補生成窓       | 2025-01-01〜2025-08-31 |
| ホールドアウト窓 | 2025-09-01〜2026-02-28 |

## 3. 縮退解ガード (評価前宣言)

- `holdout_total_profit_jpy_min`: 0
- `holdout_roi_vs_standard_max_drop_pt`: 10.0
- `holdout_bet_race_share_vs_standard_min`: 0.25
- `holdout_monthly_min_bet_races`: 10
- `jaccard_ticket_max_for_adoption`: 0.8

- Jaccard 劣化コピー警戒: **>0.8**

## 4. ベースライン比較 (production · 設計窓全体)

| プリセット |     ROI% | 純利益 |  Max DD | 月次赤字 | worst month      |
| ---------- | -------: | -----: | ------: | -------: | ---------------- |
| 標準       | 127.7331 | 248350 | -0.3843 |        6 | 2025-10 (-60300) |
| 集中       | 133.1293 | 441150 | -0.1832 |        3 | 2026-02 (-43740) |
| 既存保守   |  76.2162 |   -880 | -0.0303 |        9 | 2025-07 (-600)   |

## 5. 本評価 (production_pipeline)

| 候補                 | 層        | 期間          |     ROI% | 純利益 |  Max DD | 月次赤字 | Jaccard | 縮退 | 判定      |
| -------------------- | --------- | ------------- | -------: | -----: | ------: | -------: | ------: | ---- | --------- |
| def_s1_ev_strict     | selection | candidate_gen | 140.0058 |  69210 | -0.5563 |        3 |  0.2942 | PASS | pending   |
| def_s1_ev_strict     | selection | holdout       | 112.0846 |  16000 | -0.2965 |        3 |  0.2942 | FAIL | reject    |
| def_s2_wide_exclude  | selection | candidate_gen |  155.448 | 115720 | -0.5219 |        3 |  0.3992 | PASS | pending   |
| def_s2_wide_exclude  | selection | holdout       | 105.3939 |   8080 | -0.3504 |        4 |  0.3992 | PASS | candidate |
| def_s3_ultra_sparse  | selection | candidate_gen | 122.4549 |  38600 | -0.6739 |        4 |  0.2859 | PASS | pending   |
| def_s3_ultra_sparse  | selection | holdout       | 109.0515 |  11070 | -0.3421 |        4 |  0.2859 | FAIL | reject    |
| def_s4_hit_stable    | selection | candidate_gen |  152.167 | 111220 | -0.5359 |        4 |  0.4227 | PASS | pending   |
| def_s4_hit_stable    | selection | holdout       | 102.7865 |   4280 | -0.3656 |        4 |  0.4227 | PASS | candidate |
| def_s5_greedy_tight  | selection | candidate_gen | 113.4643 |  22620 | -0.6331 |        4 |  0.2749 | PASS | pending   |
| def_s5_greedy_tight  | selection | holdout       | 105.6408 |   6910 | -0.2906 |        3 |  0.2749 | FAIL | reject    |
| def_c1_half_budget   | capital   | candidate_gen | 261.1504 |  72840 | -0.0911 |        3 |  0.1812 | PASS | pending   |
| def_c1_half_budget   | capital   | holdout       | 240.6667 |  42200 |  -0.073 |        3 |  0.1812 | FAIL | reject    |
| def_c2_kelly_quarter | capital   | candidate_gen | 156.2933 | 123620 | -0.4287 |        4 |  0.4627 | PASS | pending   |
| def_c2_kelly_quarter | capital   | holdout       | 103.6271 |   5680 | -0.3508 |        4 |  0.4627 | PASS | candidate |
| def_x1_s1_c1         | compound  | candidate_gen | 443.1183 |  31910 | -0.0505 |        5 |  0.0263 | PASS | pending   |
| def_x1_s1_c1         | compound  | holdout       |    720.0 |  50220 | -0.0234 |        2 |  0.0263 | FAIL | reject    |
| def_x2_s2_c2         | compound  | candidate_gen |  155.448 | 115720 | -0.5219 |        3 |  0.3992 | PASS | pending   |
| def_x2_s2_c2         | compound  | holdout       | 105.3939 |   8080 | -0.3504 |        4 |  0.3992 | PASS | candidate |

## 6. 悪局面条件付き評価

| 候補                 | 同時沈没率 | 軽減率 | 条件付き利益(守備) | 条件付き利益(標準) |
| -------------------- | ---------: | -----: | -----------------: | -----------------: |
| def_s1_ev_strict     |     29.86% | 70.14% |            -241200 |            -648110 |
| def_s2_wide_exclude  |     40.13% | 59.87% |            -255310 |            -648110 |
| def_s3_ultra_sparse  |     30.02% | 69.98% |            -233200 |            -648110 |
| def_s4_hit_stable    |     42.65% | 57.35% |            -263310 |            -648110 |
| def_s5_greedy_tight  |     27.49% | 72.51% |            -229900 |            -648110 |
| def_c1_half_budget   |     18.33% | 81.67% |              12790 |            -648110 |
| def_c2_kelly_quarter |     46.29% | 53.71% |            -249510 |            -648110 |
| def_x1_s1_c1         |      2.37% | 97.63% |              10300 |            -648110 |
| def_x2_s2_c2         |     40.13% | 59.87% |            -255310 |            -648110 |

## 7. 採用判定

- **status**: adopted
- **selected**: def_s2_wide_exclude
- **理由**: ホールドアウトで DD 改善・縮退ガード PASS・悪局面で同時沈没率低い

## 8. サーキットブレーカーへ渡す退避先

- 退避先候補: def_s2_wide_exclude (ワイド除外+EV厳格)

## 9. 再実行

```bash
uv run task analysis:run-phase-t-u4-defensive-zerobase-design
```

JSON 正本: `artifacts/monitoring/phase_t_u4_defensive_zerobase_design_20260610.json`
