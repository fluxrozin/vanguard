# EXP-AI-EVAL-01 — 外部 hit/ret と Vanguard 指標の定義差表 — 2026-06-19

## 要点

- **目的**: AlphaImpact ブログの hit/ret と Vanguard Stage A/B 指標の **定義差を固定**し、以後の外部比較テンプレートとする。
- **方法**: 再学習なし — EXP-AI-PR-01 baseline の `predictions.csv`（80,517 行 · 9 fold）を post-hoc 集計。
- **結論**: **Top-3 的中率（56.6%）と ROI プロキシ（0.74）は弱い相関** — 片方だけ見ても外部ブログの回収率主張は検証できない。

---

## 1. 入力

| 項目        | 値                                                           |
| ----------- | ------------------------------------------------------------ |
| ソース Run  | `artifacts/backtest/exp_ai_pr01_baseline/20260619-142714/`   |
| predictions | 80,517 行 · `pred_proba` 校正後                              |
| シナリオ    | win · EV≥0.30 · slippage 3%（`scenario_summary.csv` 先頭行） |

---

## 2. 定義差表（正本）

| 外部（AlphaImpact ブログ） | Vanguard 対応                                          | 一致       | 備考                                                                                 |
| -------------------------- | ------------------------------------------------------ | ---------- | ------------------------------------------------------------------------------------ |
| hit（Top-N 的中）          | `top3_in_win_rate` — 予測 Top-3 に勝ち馬が含まれる割合 | 部分       | ブログは k-NN/券種依存。本集計は **単勝確率 Top-3**                                  |
| ret（回収率 %）            | `roi_proxy` — EV 閾値付き単勝シミュレーション ROI      | **不一致** | 控除 · 100 円固定 · 3% slip · **確定オッズは Stage B のみ**                          |
| std_ret                    | `max_drawdown` · 日次 profit 分散                      | 近似       | 週次分布の見方が異なる                                                               |
| レース内 Top-3 box ワイド  | （本 Run 未実装）                                      | —          | ブログ弥生賞例 117% は **別券種・別 N**                                              |
| Accuracy / NMI             | `mean_logloss_calibrated` · NDCG@3                     | 不一致     | 問題設定が二値/多クラス vs 周辺勝率                                                  |
| PageRank / NMF 順位        | NDCG@3 · logloss（特徴列化後）                         | 間接       | [`paper_benchmark_exp_ai_pr01_20260619.md`](paper_benchmark_exp_ai_pr01_20260619.md) |

---

## 3. Post-hoc 実測（baseline · 2026-06-19）

| 指標                            | 定義（本 Run）                                       | 値         |
| ------------------------------- | ---------------------------------------------------- | ---------- |
| `top1_hit_rate`                 | 予測 1 位＝1 着                                      | **0.259**  |
| `top3_in_win_rate`              | 予測 Top-3 に 1 着が含まれる                         | **0.566**  |
| `top3_box_trifecta_subset_rate` | 予測 Top-3 が全て 3 着以内（box 参考）               | **0.059**  |
| `ndcg_at_3_mean`                | `guide_backtest_metrics.compute_oof_ranking_metrics` | **0.437**  |
| `mean_logloss_calibrated`       | fold 平均                                            | **0.2304** |
| `roi_proxy`                     | best scenario ROI（win · EV 0.30 · slip 3%）         | **0.738**  |

---

## 4. 解釈ガードレール

1. **Stage A 改善（logloss / NDCG）≠ Stage B ROI 改善** — PR-01 で logloss −0.04% でも ROI は 0.737→0.707 と悪化。
2. **外部 ret 117% 等**は券種・閾値・期間が未固定のため **Gate 代替根拠に不可**（親 evidence §F）。
3. 以後の外部比較は **本表の行を必ず 1 行以上引用**し、未写像指標は「直接比較不可」と明記する。

---

## 5. 再現コマンド（読取のみ）

```bash
# predictions から post-hoc（analysis モジュール化は Phase 2 任意）
uv run python -c "
from pathlib import Path
import pandas as pd
from vanguard.analysis.guide_backtest_metrics import compute_oof_ranking_metrics
p = Path('artifacts/backtest/exp_ai_pr01_baseline/20260619-142714/predictions.csv')
# ... race-wise top-k 集計（本 evidence §3 値）
"
```

---

## 6. Done

| 項目                    | 状態                         |
| ----------------------- | ---------------------------- |
| EXP-AI-EVAL-01 定義差表 | **完了**                     |
| 採用判断                | **不要**（監査テンプレート） |

---

## 7. 更新履歴

| 日付       | 内容                           |
| ---------- | ------------------------------ |
| 2026-06-19 | 初版 — PR-01 baseline post-hoc |
