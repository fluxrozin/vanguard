# EXP-CAL-01 — 校正（ECE）改善 shadow レーン — 設計計画 — 2026-06-20

Status: **closed** — 2026-06-20 shadow ablation 完走 — [closure](../evidence/exp_cal01_shadow_ablation_closure_20260620.md)  
Related: [`stage1_preset_design_and_execution_layers_20260620.md`](./stage1_preset_design_and_execution_layers_20260620.md) §3 · [`fpa003_fpa004_performance_audit_20260613.md`](../evidence/fpa003_fpa004_performance_audit_20260613.md)

**本番 TOML 自動反映禁止** — shadow ablation · evidence 完走後にのみ採否合議。

---

## 要点

- **この文書の目的**: BT 伸び悩みの主因候補である **校正ズレ（ECE）** を、専用 shadow レーンで検証する前にプロトコルを固定する。
- **読者が取る判断**: deploy 専用 isotonic 校正の slice 効果を shadow で測る。ROI 悪化が大きければ **採用見送り**。
- **いま関係あること**: v42 **X4** 研究レーン · CAL-01

---

## 0. 背景

| 項目        | 内容                                                    |
| ----------- | ------------------------------------------------------- |
| 症状        | モデル AUC ~0.75 だが BT ROI が伸び悩む — 設計 plan §3  |
| ECE         | **0.56pt** 級 — ERI/EV 閾値がズレる可能性               |
| FPA006 先例 | deploy 校正で ECE **7.95→0.27pt** だが ROI は悪化例あり |
| 成功基準    | ECE **<2.5pt** かつ 標準スロット ROI **前後 ±5pp 以内** |

---

## 1. 実験プロトコル

| 項目    | 内容                                                             |
| ------- | ---------------------------------------------------------------- |
| 実験 ID | **EXP-CAL-01**                                                   |
| 対照    | 現行 v2c OOF + 既存校正                                          |
| 処理    | deploy 専用 fold-wise isotonic（FPA006 型）を shadow BT に載せる |
| 指標    | ECE · 標準スロット ROI · 購入率                                  |
| 評価窓  | 4961R · u4_production 同一契約                                   |
| 失敗    | ECE 改善 <1pt **または** ROI −5pp 超                             |

---

## 2. フェーズ

| Phase | 内容                                     | Gate           |
| ----- | ---------------------------------------- | -------------- |
| **0** | 本計画（v42 合議）                       | **可決**       |
| **1** | 校正器 fit スクリプト確認 · unit test    | pytest         |
| **2** | shadow BT 2 本（baseline / +deploy_cal） | ユーザー許可後 |
| **3** | evidence 起票 · 採否                     | CAL-01 closure |

Phase 2 以降は **長時間 BT = ユーザー明示許可必須**（ops-safety）。

---

## 3. 他レーンとの関係

| レーン                   | 関係                                  |
| ------------------------ | ------------------------------------- |
| G-YEAR pilot（X5）       | CAL-01 結果次第で H-GYEAR-02 を再検討 |
| preset maintenance（X2） | 独立 · 月次観測は継続                 |
| Tier S full L4           | **対象外**                            |

---

## 4. Done 条件

1. 本ファイルが v42 合議で **active** 化されている
2. shadow ablation 完走 evidence 1 枚
3. 採否は **層 A Gate 非代替**

---

## 5. 更新履歴

| 日付       | 内容                  |
| ---------- | --------------------- |
| 2026-06-20 | 初版 — v42 V42-5 可決 |
