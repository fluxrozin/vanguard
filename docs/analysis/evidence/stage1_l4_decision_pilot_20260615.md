# Stage1 L4 — Decision v0_2 パイロット — 2026-06-15

## 要点

- **目的**: v3 校正 OOF から Decision v0_2 を学習し、**行単位**の参考指標を得る（MILP 未配線）。
- **結果**: 学習 **ok** · test ROC-AUC **0.829** · EV>1.0 行のフラット ROI は **参考値のみ**（全馬行ベースのため執行 ROI とは直結しない）。
- **次**: Phase 1 で枠別 Decision + MILP 配線を検討する。

## 学習メトリクス

| 指標        |        値 |
| ----------- | --------: |
| status      |        ok |
| feature_set |      v0_2 |
| n_rows      |     69156 |
| n_test      |     17289 |
| roc_auc     |     0.829 |
| accuracy    | 参照 JSON |

## 注意

テスト分割の「全行フラット買い ROI」は **購入済み買い目に限定していない**。Phase 1 では利益最大の購入キャッシュ行にスコアを適用して 4961 窓 ROI を再評価する。

JSON: `artifacts/monitoring/stage1_l4_decision_pilot/stage1_l4_decision_pilot_20260615.json`
