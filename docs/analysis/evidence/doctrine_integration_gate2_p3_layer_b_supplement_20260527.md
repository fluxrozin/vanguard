# Doctrine Integration Gate 2 — P3 層 B 補完（Cell B+ ROI・計算時間）— 2026-05-27

## 概要

[gate2 rehearsal](./doctrine_integration_gate2_rehearsal_20260527.md) 完了後の **層 B 事前計算** として、§3.2.1 #2（Cell B+ ROI）・#5（計算時間）を補完した。Gate 2 正式判定は層 A forward 待ちのままである。

## 実行

```bash
uv run python scripts/analyze_gate2_p3_layer_b_supplement.py
```

正本 JSON: `artifacts/portfolio_sim_shadow/gate2_rehearsal_20260527/p3_layer_b_supplement.json`

## §3.2.1 #2 — Cell B+（zone=B, signed_kl≥0）ROI

| 指標                                                   | 値                                                 |
| ------------------------------------------------------ | -------------------------------------------------- |
| 対象週                                                 | w06–w14（9 週・gate2 variant 付き portfolio_bets） |
| mid4（w10–w13）で P3 の Cell B+ ROI が prod より高い週 | **1 / 4**                                          |
| 全週平均 `b_plus_roi_delta`（P3 − prod）               | **+0.0029**                                        |
| ヒューリスティック PASS                                | **true**（mid4≥2 週改善 or 平均 delta>0）          |

**所見**: 層 B では **改善傾向は弱いが平均 delta はプラス**。Cell A- 専用券（prod の zone A・skl<0）は本レンジで **0 件** のため、A- 事後不的中検証は SKIP 含有週または forward で再評価する。

## §3.2.1 #5 — 計算時間（P3 KL portfolio audit）

代表週 **2026w10**:

| variant         | wall time (sec) |
| --------------- | --------------: |
| prod（⅛ Kelly） |            2.72 |
| P3 KL Shadow    |            2.77 |
| 比率 P3/prod    |        **1.02** |
| 制約 ≤ 1.3×     |        **PASS** |

`predictions_meta_week.csv` 行数: 666。

Decision scorer 単体計測は **OOF pickle 未生成** のため保留（P5 Phase 5.B 本格学習後）。

## Gate 2 合議前タスク（formal prep）更新

| #   | 項目                              | 状態                                      |
| --- | --------------------------------- | ----------------------------------------- |
| 1   | `run_doctrine_gate2_rehearsal.py` | ✅ 2026-05-27 完走済                      |
| 2   | P3 計算時間ベンチ                 | ✅ 本証跡                                 |
| 3   | Cell B+ ROI 集計                  | ✅ 本証跡（正式は forward 前の層 B 参考） |
| 4   | forward 後 層 A weekly            | 待ち                                      |

## 参照

- [gate2 formal prep](./doctrine_integration_gate2_formal_prep_20260527.md)
- `scripts/analyze_gate2_p3_layer_b_supplement.py`
