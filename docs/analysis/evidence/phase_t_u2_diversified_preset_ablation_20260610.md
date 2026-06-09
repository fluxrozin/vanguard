# Phase T U2 — 分散プリセット再設計 ablation

## 要点

- **この文書の目的**: 分散プリセットの買い方を直したとき、回収率(ROI)が改善するかを検証した結果である。
- **読者が取る判断**: 第一候補 compound 案で採用レビューに進む。本番反映・封印解除はまだしない。
- **いま関係あること**: 現行 ROI 98.32%（純利益 -14,180 円）で元本割れ。compound 案で 105.22%（+15,190 円）まで改善。

- generated_at: **2026-06-09T17:51:47.309424+00:00**
- experiment_id: `phase_t_u2_diversified_preset_ablation`
- evaluation_set: `full_202501_202602` · race_count: **4013**

## 1. エグゼクティブサマリー

- **A の効果**: 低オッズワイド除外だけで ROI は 100% 超えたが、S04 見送り判断が崩れた。
- **B の効果**: EV 厳格化単独では ROI 100% 未満のまま。薄利帯の削減効果は限定的。
- **A+B compound**: min_odds_wide=2.5 + wide_ev_add=+0.10 が ROI 105.22% · S04 OK · DD 改善。
- **C の結果**: 券種重み変更は ROI をほぼ動かさず、馬連・三連複も増えなかった。
- **E の結果**: 1番人気ワイド EV ペナルティ 0.95 も最低条件 PASS、ROI 100.62%。
- **次 phase**: diversified_preset_adoption_review · 第一候補: `compound_mow_2_5_ev_0_10`

## 2. 現行ベースライン (分散 · L1-1)

- ROI: **98.32%**
- 純損益: **-14,180 円**
- 購入率: **28.63%**
- 平均点数: **2.73**
- 最大DD: **-0.3583**

## 3. 仮説

- 低オッズワイド (≤3.0倍) 集中が ROI 98% 台の主因である。
- EV 1.10〜1.25 の薄いワイド帯を削れば改善余地がある。
- 10〜20倍帯は黒字のため、低オッズ除外で壊さないことが重要である。

## 4. Ablation A — min_odds_wide 除外

| variant                  |     ROI | 純利益(円) | 購入率 | 平均点数 |  最大DD | S04 | 最低条件 |
| ------------------------ | ------: | ---------: | -----: | -------: | ------: | --- | -------- |
| min_odds_wide=2.5 (除外) | 100.75% |      3,380 | 15.33% |     2.76 | -0.3423 | NG  | NG       |
| min_odds_wide=3.0 (除外) | 101.63% |      3,520 |  7.60% |     2.59 | -0.3294 | NG  | NG       |
| min_odds_wide=3.5 (除外) |  85.97% |    -17,850 |  4.63% |     2.42 | -0.3810 | NG  | NG       |
| min_odds_wide=4.0 (除外) |  75.35% |    -24,110 |  3.59% |     2.39 | -0.3244 | NG  | NG       |

## 5. A 結果診断

### a_min_odds_wide_2_5

- 10〜20倍帯: {'band': '10〜20', 'n_bets': 488, 'recovery_rate_pct': 97.28878648233487, 'hit_rate': 0.03483606557377049, 'total_profit': -3530}
- 馬連+三連複購入数: 0
- S04 維持: False

### a_min_odds_wide_3_0

- 10〜20倍帯: {'band': '10〜20', 'n_bets': 384, 'recovery_rate_pct': 94.74217311233886, 'hit_rate': 0.033854166666666664, 'total_profit': -5710}
- 馬連+三連複購入数: 1
- S04 維持: False

### a_min_odds_wide_3_5

- 10〜20倍帯: {'band': '10〜20', 'n_bets': 331, 'recovery_rate_pct': 65.28125, 'hit_rate': 0.02416918429003021, 'total_profit': -33330}
- 馬連+三連複購入数: 1
- S04 維持: False

### a_min_odds_wide_4_0

- 10〜20倍帯: {'band': '10〜20', 'n_bets': 306, 'recovery_rate_pct': 63.030303030303024, 'hit_rate': 0.02287581699346405, 'total_profit': -32940}
- 馬連+三連複購入数: 2
- S04 維持: False

## 6. Ablation B — wide EV 閾値加算

| variant                     |    ROI | 純利益(円) | 購入率 | 平均点数 |  最大DD | S04 | 最低条件 |
| --------------------------- | -----: | ---------: | -----: | -------: | ------: | --- | -------- |
| wide_ev_threshold_add=+0.08 | 94.78% |    -32,860 | 21.41% |     2.61 | -0.4322 | OK  | NG       |
| wide_ev_threshold_add=+0.10 | 97.92% |    -12,040 | 19.51% |     2.62 | -0.3344 | OK  | NG       |
| wide_ev_threshold_add=+0.12 | 96.11% |    -20,680 | 17.82% |     2.61 | -0.2901 | OK  | NG       |
| wide_ev_threshold_add=+0.14 | 99.12% |     -4,400 | 16.67% |     2.61 | -0.2557 | OK  | NG       |

## 7. A+B compound

| variant                               |     ROI | 純利益(円) | 購入率 | 平均点数 |  最大DD | S04 | 最低条件 |
| ------------------------------------- | ------: | ---------: | -----: | -------: | ------: | --- | -------- |
| min_odds_wide=2.5 + wide_ev_add=+0.08 |  99.45% |     -1,740 | 10.69% |     2.65 | -0.2877 | NG  | NG       |
| min_odds_wide=2.5 + wide_ev_add=+0.10 | 105.22% |     15,190 |  9.74% |     2.66 | -0.2304 | OK  | OK       |
| min_odds_wide=3.0 + wide_ev_add=+0.08 | 100.56% |        700 |  4.36% |     2.53 | -0.2018 | NG  | NG       |
| min_odds_wide=3.0 + wide_ev_add=+0.10 | 109.57% |     10,180 |  3.74% |     2.53 | -0.1524 | NG  | NG       |
| min_odds_wide=3.0 + wide_ev_add=+0.12 | 106.31% |      6,040 |  3.36% |     2.50 | -0.1449 | NG  | NG       |

## 8. Ablation C — 券種リバランス (実施時)

| variant               |    ROI | 純利益(円) | 購入率 | 平均点数 |  最大DD | S04 | 最低条件 |
| --------------------- | -----: | ---------: | -----: | -------: | ------: | --- | -------- |
| bet_type_rebalance #1 | 99.62% |     -2,430 | 28.63% |     2.73 | -0.2537 | OK  | NG       |
| bet_type_rebalance #2 | 98.72% |    -10,570 | 28.63% |     2.73 | -0.3315 | OK  | NG       |
| bet_type_rebalance #3 | 99.62% |     -2,430 | 28.63% |     2.73 | -0.2537 | OK  | NG       |

## 9. Ablation E — 1番人気ワイド EV ペナルティ (実施時)

| variant                                |     ROI | 純利益(円) | 購入率 | 平均点数 |  最大DD | S04 | 最低条件 |
| -------------------------------------- | ------: | ---------: | -----: | -------: | ------: | --- | -------- |
| favorite_included_wide_ev_penalty=0.95 | 100.62% |      4,930 | 26.71% |     2.73 | -0.2866 | OK  | OK       |
| favorite_included_wide_ev_penalty=0.9  |  99.64% |     -2,640 | 24.92% |     2.72 | -0.2965 | OK  | NG       |
| favorite_included_wide_ev_penalty=0.85 |  96.95% |    -20,590 | 22.83% |     2.70 | -0.3375 | NG  | NG       |
| favorite_included_wide_ev_penalty=0.8  |  99.15% |     -5,170 | 20.86% |     2.66 | -0.2597 | NG  | NG       |

## 10. Ablation D — 点数上限 (実施時)

- (未実行)

## 11. 他プリセット副作用 (baseline 時点 ROI)

- standard: 156.30%
- conservative: 111.92%
- aggressive: 102.54%
- gamble: 134.26%

## 12. Q4 封印状態

- 本タスクでは **封印解除・本番 TOML 反映は行わない**。
- 採用候補確定後に `diversified_preset_unseal_review` を別起票する。

## 13. 最終推奨

- next_phase: **diversified_preset_adoption_review**
- 最低条件を満たす variant が 2 件ある。
- A 後診断: 券種分散未回復のため C を実施。
- 低オッズ帯損失が残るため E を実施。

## 14. 品質ゲート

- race_count_4013: **PASS**
- race_id_alignment: **PASS**
- evidence_md_generated: **PASS**
- detail_json_generated: **PASS**
- no_layer1_change: **PASS**
- no_live_unseal: **PASS**
- tests_pass: **PASS**
