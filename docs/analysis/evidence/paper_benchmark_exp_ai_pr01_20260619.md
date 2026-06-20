# EXP-AI-PR-01 — PageRank 特徴 ablation — 2026-06-19

## 要点

- **実験 ID**: EXP-AI-PR-01（AlphaImpact 型対戦 PageRank を Layer1 純粋レーンに追加）
- **判定**: **FAIL** — `mean_logloss_calibrated` の相対改善が **0.04%** で、成功基準 **≥1%** を大幅に下回る
- **副次**: NDCG@3 は **非悪化**（+0.0001）。`horse_pagerank_raw` は gain 重要度 **6 位 / 58 列**
- **本番反映**: **不可** — 層 A Gate 非代替 · 本番 TOML 自動反映禁止（計画 §9）

---

## 1. 仮説

過去レースの「負け馬 → 勝ち馬」有向グラフ PageRank（d=0.85 · T-1 日次 as-of）を Layer1 に足すと、
`mean_logloss_calibrated` が **≥1% 相対改善**し、NDCG@3 が **0.01 以内**の悪化に留まる。

正本: [`exp_ai_pr01_pagerank_feature_design_20260619.md`](../plans/exp_ai_pr01_pagerank_feature_design_20260619.md)

---

## 2. 実行条件

| 項目     | baseline                                                                                        | +PageRank                                                         |
| -------- | ----------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| TOML     | `configs/backtest/layer1_pure/exp_ai_pr01_baseline_20260619.toml`                               | `configs/backtest/layer1_pure/exp_ai_pr01_pagerank_20260619.toml` |
| 差分     | `include_horse_pagerank=false`                                                                  | `include_horse_pagerank=true`                                     |
| 母艦     | `layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml` と同一 | 同上                                                              |
| 期間     | train 2023-04-01〜2024-10-31 · test 2025-01-01〜2025-03-31 · fold 21 日                         | 同上                                                              |
| コマンド | `uv run python -m vanguard.analysis.profitability_runner --config ...`                          | 同上                                                              |

---

## 3. 成果物パス

| Arm       | run_dir                                                    |
| --------- | ---------------------------------------------------------- |
| baseline  | `artifacts/backtest/exp_ai_pr01_baseline/20260619-142714/` |
| +PageRank | `artifacts/backtest/exp_ai_pr01_pagerank/20260619-143549/` |

---

## 4. Stage A 結果

| 指標                         | baseline  | +PageRank | Δ (abs) | Δ (rel)    | 基準             | 判定     |
| ---------------------------- | --------- | --------- | ------- | ---------- | ---------------- | -------- |
| `mean_logloss_calibrated`    | 0.2304    | 0.2303    | −0.0001 | **−0.04%** | rel **≥1%** 改善 | **FAIL** |
| NDCG@3（predictions 再集計） | 0.4372    | 0.4373    | +0.0001 | —          | 悪化 **≤0.01**   | PASS     |
| `n_features`                 | 56        | 58        | +2      | —          | I1 guard PASS    | PASS     |
| `n_folds` / predictions      | 9 / 80517 | 9 / 80517 | —       | —          | —                | —        |

logloss 相対改善の算式: `(0.2304 − 0.2303) / 0.2304 ≈ 0.00043` → **0.04%**。

---

## 5. Stage B（参考 · 非採否）

| 指標                         | baseline | +PageRank |
| ---------------------------- | -------- | --------- |
| `decision`                   | FAIL     | FAIL      |
| best ROI (EV 0.30 · slip 3%) | 0.737    | 0.707     |
| best_n_bets                  | 5272     | 5300      |

ROI は探索参考のみ。Stage A 未達のため採用判断には使わない。

---

## 6. 特徴量寄与

| 列                     | gain rank  | 備考                          |
| ---------------------- | ---------- | ----------------------------- |
| `horse_pagerank_raw`   | **6 / 58** | `horse_show_rate`(4) より下位 |
| `horse_pagerank_log1p` | 48 / 58    | log1p 列は冗長寄り            |

`horse_win_rate` との完全共線は本 Run では顕著ではないが、logloss 改善は検出限界以下。

---

## 7. 運用メモ

- PageRank 付与（94,288 行 · 215 日次スナップショット）に **約 15 分**（baseline データロード後 ~0 分）。本番パイプライン投入前にキャッシュ設計が必要。
- WF 9 fold 学習は baseline ~8 分 · +PageRank ~54 分（ranking_aux blend 込み）。

---

## 8. 結論と次アクション

| 項目          | 内容                                                                   |
| ------------- | ---------------------------------------------------------------------- |
| 実験判定      | **FAIL**（logloss ≥1% 未達）                                           |
| Layer1 採用   | **見送り** — 現行母艦への列追加は行わない                              |
| 再試行条件    | スナップショットキャッシュ · `horse_win_rate` 除外 ablation · 期間拡張 |
| evidence §I-3 | NMF コース ID 正規化調査は **独立レーン** で継続可                     |

---

## 9. 更新履歴

| 日付       | 内容                              |
| ---------- | --------------------------------- |
| 2026-06-19 | 初版 — EXP-AI-PR-01 ablation 完走 |
