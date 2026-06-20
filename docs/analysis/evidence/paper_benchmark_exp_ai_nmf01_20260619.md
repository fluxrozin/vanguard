# EXP-AI-NMF-01 — NMF コース適性 ablation — 2026-06-19

## 要点

- **実験 ID**: EXP-AI-NMF-01（AlphaImpact 型 NMF コース適性を Layer1 純粋レーンに追加）
- **判定**: **FAIL** — 全体 `mean_logloss_calibrated` が **−0.15%**（悪化）。芝長距離 slice も **−0.03%** で成功基準未達
- **副次**: NDCG@3 は **−0.0019**（悪化 ≤0.01 以内）。`horse_nmf_course_aptitude` は gain 重要度 **42 位 / 57 列**
- **本番反映**: **不可** — 層 A Gate 非代替 · 本番 TOML 自動反映禁止（計画 §10）

---

## 1. 仮説

馬×コース複勝率行列の NMF（K=5 · 月次 as-of T-3）から得た `horse_nmf_course_aptitude` を Layer1 に足すと、
`mean_logloss_calibrated` が **≥1% 相対改善**（または芝長距離 slice **≥2%**）し、NDCG@3 が **0.01 以内**の悪化に留まる。

正本: [`exp_ai_nmf01_course_aptitude_design_20260619.md`](../plans/exp_ai_nmf01_course_aptitude_design_20260619.md)

---

## 2. 実行条件

| 項目     | baseline                                                                | +NMF                                                          |
| -------- | ----------------------------------------------------------------------- | ------------------------------------------------------------- |
| TOML     | `configs/backtest/layer1_pure/exp_ai_nmf01_baseline_20260619.toml`      | `configs/backtest/layer1_pure/exp_ai_nmf01_nmf_20260619.toml` |
| 差分     | `include_horse_nmf=false`                                               | `include_horse_nmf=true`                                      |
| 母艦     | EXP-AI-PR-01 baseline と同一                                            | 同上                                                          |
| 期間     | train 2023-04-01〜2024-10-31 · test 2025-01-01〜2025-03-31 · fold 21 日 | 同上                                                          |
| コマンド | `uv run python -m vanguard.analysis.profitability_runner --config ...`  | 同上                                                          |

---

## 3. 成果物パス

| Arm      | run_dir                                                     |
| -------- | ----------------------------------------------------------- |
| baseline | `artifacts/backtest/exp_ai_nmf01_baseline/20260619-170300/` |
| +NMF     | `artifacts/backtest/exp_ai_nmf01_nmf/20260619-174739/`      |

---

## 4. Stage A 結果

| 指標                         | baseline  | +NMF      | Δ (abs) | Δ (rel)    | 基準                           | 判定     |
| ---------------------------- | --------- | --------- | ------- | ---------- | ------------------------------ | -------- |
| `mean_logloss_calibrated`    | 0.2304    | 0.2307    | +0.0003 | **−0.15%** | rel **≥1%** 改善               | **FAIL** |
| NDCG@3（predictions 再集計） | 0.4372    | 0.4354    | −0.0019 | —          | 悪化 **≤0.01**                 | PASS     |
| 芝長距離 slice logloss       | 0.2370    | 0.2371    | +0.0001 | **−0.03%** | rel **≥2%** 改善（slice 代替） | **FAIL** |
| slice 行数                   | 11,729    | 11,729    | —       | —          | track_cd 10–22 · distance≥2000 | —        |
| `n_features`                 | 56        | 57        | +1      | —          | I1 guard PASS                  | PASS     |
| `n_folds` / predictions      | 9 / 80517 | 9 / 80517 | —       | —          | —                              | —        |

logloss 相対改善の算式: `(0.2304 − 0.2307) / 0.2304 ≈ −0.0015` → **−0.15%**（悪化）。

---

## 5. Stage B（参考 · 非採否）

| 指標                         | baseline | +NMF  |
| ---------------------------- | -------- | ----- |
| `decision`                   | FAIL     | FAIL  |
| best ROI (EV 0.30 · slip 3%) | 0.737    | 0.709 |
| best_n_bets                  | 5272     | 5186  |

ROI は探索参考のみ。Stage A 未達のため採用判断には使わない。

---

## 6. 特徴量寄与

| 列                          | gain rank   | 備考                                  |
| --------------------------- | ----------- | ------------------------------------- |
| `horse_nmf_course_aptitude` | **42 / 57** | `horse_course_show_rate`(下位) より低 |

`horse_course_show_rate` との完全共線は本 Run では顕著ではないが、logloss 改善は検出限界以下どころか微悪化。

---

## 7. 運用メモ

- NMF 付与（94,288 行 · **24 月次スナップショット**）に **約 14 秒**（baseline データロード後）。PageRank（~15 分）より大幅に軽い。
- WF 9 fold 学習は baseline ~37 分 · +NMF ~63 分（ranking_aux blend 込み）。
- BT が `artifacts/models/stage1_feature_columns.json` を ablation 列数で上書きする — 本番 70 列は L4-WF backup から復元済み。

---

## 8. 結論と次アクション

| 項目          | 内容                                                               |
| ------------- | ------------------------------------------------------------------ |
| 実験判定      | **FAIL**（全体 logloss · 芝長距離 slice とも未達）                 |
| Layer1 採用   | **見送り** — 現行母艦への列追加は行わない                          |
| 再試行条件    | K 変更 · `horse_course_show_rate` 除外 ablation · 四半期 snap 簡略 |
| evidence §I-4 | 降級馬 shadow BT は **独立レーン** で継続可                        |

---

## 9. 更新履歴

| 日付       | 内容                               |
| ---------- | ---------------------------------- |
| 2026-06-19 | 初版 — EXP-AI-NMF-01 ablation 完走 |
