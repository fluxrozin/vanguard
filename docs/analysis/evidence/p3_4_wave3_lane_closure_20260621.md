# P3-4 第3波 — レーンクローズ — 2026-06-21

## 要点

- **レーン**: P3-4 全カラム探索 · 第3波（Layer1 pure ablation）
- **判定**: **`exploration_lane_closed`** — tier_s **1**（W3-C5）· **shadow 研究採用**
- **主系昇格**: **延期** — 別合議 · seed 感度 BT 後
- **本番 TOML 変更**: **なし**

Related: [minutes](./p3_4_wave3_council_minutes_20260621.md) · [Phase 2](./p3_4_wave3_phase2_ablation_20260621.md) · [plan](../plans/p3_4_wave3_entry_plan_20260620.md)

---

## 1. フェーズ完走表

| Phase | 内容                      | 状態 | evidence                                                         |
| ----- | ------------------------- | ---- | ---------------------------------------------------------------- |
| **0** | H-P34-3 起票              | ✅   | [plan](../plans/p3_4_wave3_entry_plan_20260620.md)               |
| **1** | 棚卸 · shortlist 241 行   | ✅   | [Phase 1](./p3_4_wave3_phase1_inventory_20260620.md)             |
| **2** | 5 候補 shadow WF ablation | ✅   | [Phase 2](./p3_4_wave3_phase2_ablation_20260621.md)              |
| **3** | 採否合議 · クローズ       | ✅   | [minutes](./p3_4_wave3_council_minutes_20260621.md) · 本ファイル |

---

## 2. 成果サマリ

| 項目              | 結果                                              |
| ----------------- | ------------------------------------------------- |
| 候補 BT           | 5 本 + baseline 再利用                            |
| Stage A PASS      | **W3-C5 のみ**（logloss +2.32% · NDCG +0.015）    |
| shadow 採用       | W3-C5 — 研究 TOML 固定                            |
| 主系 Layer1       | **現行母艦維持**（ranking_aux_blend 20260424 系） |
| 第2波（T67 メタ） | 変更なし — 主系昇格保留継続                       |

---

## 3. 正本パス

| 種別      | パス                                                                               |
| --------- | ---------------------------------------------------------------------------------- |
| 結果 JSON | `artifacts/monitoring/p3_4_wave3_layer1_ablation/p3_4_wave3_ablation_results.json` |
| 研究 TOML | `configs/backtest/layer1_pure/p3_4_wave3_w3c5_mining_20260621.toml`                |
| W3-C5 run | `artifacts/backtest/p3_4_wave3_w3-c5_mining_predictions/20260621-054926/`          |
| baseline  | `artifacts/backtest/exp_ai_pr01_baseline/20260619-142714/`                         |

---

## 4. 次アクション（レーン外）

| 区分     | 内容                                                  |
| -------- | ----------------------------------------------------- |
| 任意研究 | W3-C5 **seed 感度**（BT 許可後）· 主系昇格 **別合議** |
| 月次     | v43 Y1 保守継続（preset · COMBO · FPA · deploy）      |
| 禁止     | 本番 TOML / メタ CSV 自動反映                         |

---

## 5. 更新履歴

| 日付       | 内容                                    |
| ---------- | --------------------------------------- |
| 2026-06-21 | 初版 — 第3波 closed · W3-C5 shadow 採用 |
