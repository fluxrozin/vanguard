# EXP-AI-DEG-01 — 降級馬 shadow BT — 2026-06-19

## 要点

- **実験 ID**: EXP-AI-DEG-01（AlphaImpact 型「降級馬」分析の Vanguard shadow 検証）
- **方法**: 既存 baseline OOF（`exp_ai_nmf01_baseline`）に **post-hoc** で `class_change<0` フィルタを適用。再学習なし。
- **判定**: **参考 FAIL** — 降級馬 subset で ROI は全頭より **やや改善** するが、サブセット Gate（`roi≥1.05` · `n_bets≥50`）未達。ブログ 142% とは定義不一致。
- **本番反映**: **不可** — shadow preset のみ · 本番 TOML 自動反映禁止。

---

## 1. 仮説

前走よりクラスが下がった馬（`class_change<0`）に購入候補を絞ると、複勝(place) ROI が全頭 baseline より改善し、
夏競馬 holdout で `roi_proxy ≥ 1.05` · `n_bets ≥ 50` を満たす。

正本: 親 evidence [`paper_benchmark_alphaimpact_blog_2017_20260619.md`](paper_benchmark_alphaimpact_blog_2017_20260619.md) §G · §I-4

---

## 2. 実行条件

| 項目        | 値                                                                                                 |
| ----------- | -------------------------------------------------------------------------------------------------- |
| ソース Run  | `artifacts/backtest/exp_ai_nmf01_baseline/20260619-170300/`                                        |
| 予測        | 80,517 行 · 校正後 `pred_proba`（再学習なし）                                                      |
| フィルタ    | `class_change < 0`（降級馬 · 6,296 行 · **7.8%**）                                                 |
| 券種        | win / place · EV グリッド · slippage 3%                                                            |
| shadow TOML | `configs/backtest/layer1_pure/exp_ai_deg01_degraded_shadow_20260619.toml`（runner フィルタ配線済） |
| 夏 holdout  | **未評価** — ソース test 窓が 2025-01〜03 のため 6–8 月データなし                                  |

---

## 3. Stage B 結果（post-hoc · slip 3%）

| シナリオ                         | 券種  | EV     | ROI       | n_bets | hit率 | 備考                 |
| -------------------------------- | ----- | ------ | --------- | ------ | ----- | -------------------- |
| 全頭                             | win   | 0.30   | 0.737     | 5272   | 0.029 | baseline 再掲        |
| **降級馬**                       | win   | 0.30   | **0.770** | 780    | 0.044 | subset やや改善      |
| 全頭                             | place | 0.15\* | 0.707     | 5522   | 0.148 | \*グリッド最良       |
| **降級馬**                       | place | 0.30\* | **0.758** | 780    | 0.160 | \*グリッド最良       |
| AlphaImpact 型（降級+pred≥0.40） | place | 0.0    | 0.913     | **23** | 0.609 | n_bets **Gate 未達** |

Gate 参照: `roi ≥ 1.05` **かつ** `n_bets ≥ 50` → **FAIL**（ROI · 件数とも未達）。

---

## 4. Stage A 参考（降級 subset logloss）

| 指標                | 全頭   | 降級馬 |
| ------------------- | ------ | ------ |
| logloss（post-hoc） | 0.2303 | 0.2538 |

降級馬は予測難度が高く logloss 悪化 — ROI 改善は **券種・閾値探索の偶然** の可能性あり。

---

## 5. ブログとの定義差

| AlphaImpact（AI-DEG）           | 本 Run                                        |
| ------------------------------- | --------------------------------------------- |
| LR 複勝率 ≥40% · 回収 142%      | Layer1 `pred_proba` ≥0.40 · ROI 0.91（23 件） |
| 確定オッズ · クラス降格パターン | EV+slippage 3% · `class_change<0` のみ        |
| 夏競馬 holdout                  | test 窓 2025 Q1 のみ                          |

[`paper_benchmark_exp_ai_eval01_definition_map_20260619.md`](paper_benchmark_exp_ai_eval01_definition_map_20260619.md) の写像表を参照。

---

## 6. 実装メモ

- `StrategyConfig.entry_class_change_max` を `profitability_runner` に追加（学習は全頭 · シナリオのみフィルタ）。
- predictions CSV には `class_change` 列を付与（shadow 再現用）。
- 長時間 WF 再実行は **不要** — post-hoc で §I-4 要件を満たす。

---

## 7. 結論

| 項目        | 内容                                                             |
| ----------- | ---------------------------------------------------------------- |
| shadow 判定 | **参考 FAIL** — Gate 未達 · 夏 holdout 未評価                    |
| Layer1 採用 | **見送り** — 降級専用モデル・本番 preset 反映なし                |
| 再試行条件  | test 窓を 6–8 月に拡張 · 高位最小着差等の AlphaImpact 型特徴追加 |

---

## 8. 更新履歴

| 日付       | 内容                                            |
| ---------- | ----------------------------------------------- |
| 2026-06-19 | 初版 — post-hoc shadow BT + runner フィルタ配線 |
