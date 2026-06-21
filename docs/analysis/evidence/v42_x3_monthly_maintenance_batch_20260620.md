# v42 X3 — 月次保守バッチ — 2026-06-20

## 要点

- **この文書の目的**: v42 X3（COMBO · FPA · deploy · preset 月次）の 2026-06 実施結果を1枚にまとめる。
- **結論**: preset round 8 · deploy round 4 **PASS** · COMBO round 6 **REVIEW_REQUIRED** · FPA **continue_review**（2026-06-20 完走）。
- **本番 TOML**: **変更なし**

---

## 1. 実施サマリ

| 項目                     | ラウンド       | 判定                     | 正本                                                                                                                                                                                                                              |
| ------------------------ | -------------- | ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| preset trial 観測        | **8**          | **CONTINUE_OBSERVATION** | [R8](./stage1_preset_trial_observation_20260620_round8.md)                                                                                                                                                                        |
| deploy shadow pilot      | **4**          | **CONTINUE_OBSERVATION** | [R4](./stage1_deploy_shadow_pilot_observation_20260620_round4.md)                                                                                                                                                                 |
| COMBO-87106 観察         | **6**          | **REVIEW_REQUIRED**      | [R6](./combo87106_observation_20260620_round6.md) · [overlay 調査](./combo87106_overlay_zero_bets_investigation_20260620.md)                                                                                                      |
| FPA 5 プリセット性能監査 | **2026-06-20** | **continue_review**      | [FPA](./fpa003_fpa004_performance_audit_20260620.md) · [FPA004 review](../review/20260620_u4_production_performance_audit_fpa004/review.md) · [FPA003 review](../review/20260620_five_presets_performance_audit_fpa003/review.md) |

---

## 2. COMBO round 5 — 完走（再現 FAIL）

| 項目       | 内容                                                                                                                        |
| ---------- | --------------------------------------------------------------------------------------------------------------------------- |
| OOF 再生成 | ✅ **2026-06-20** — EXT-A `--mode full` ~20min — [evidence](./t6b_oof_regeneration_combo_round5_20260620.md)                |
| COMBO BT   | ✅ 完走 · **REVIEW_REQUIRED** — 標準 ROI **0.0%**（round 4 参照 222.6% · n_bets=0）                                         |
| 正本       | [round 5](./combo87106_observation_20260620_round5.md) · `artifacts/monitoring/combo87106_observation_20260620_round5.json` |
| 次手       | ✅ [乖離調査](./combo87106_round4_round5_divergence_investigation_20260620.md) — OOF バックアップ · materialize 合議        |

### 2a. 当初 blocked（解消済み · 参考）

| 項目       | 内容                                                                         |
| ---------- | ---------------------------------------------------------------------------- |
| 当初エラー | `FileNotFoundError: T6-B OOF が無い: .../oof_predictions_eval_2023_2024.csv` |
| 解消       | EXT-A walk-forward 再学習 + v2c 校正で OOF 復元                              |

---

## 3. FPA 完走（2026-06-20）

| 項目   | 内容                                                                                                                      |
| ------ | ------------------------------------------------------------------------------------------------------------------------- |
| FPA004 | ✅ **continue_review** — 集中 **205.17%** · [review](../review/20260620_u4_production_performance_audit_fpa004/review.md) |
| FPA003 | ✅ **continue_review** — 勝負 **205.17%** · [review](../review/20260620_five_presets_performance_audit_fpa003/review.md)  |
| 正本   | [fpa003_fpa004_performance_audit_20260620.md](./fpa003_fpa004_performance_audit_20260620.md)                              |

---

## 4. 更新履歴

| 日付       | 内容                                  |
| ---------- | ------------------------------------- |
| 2026-06-20 | 初版 — X3 月次バッチ記録              |
| 2026-06-20 | COMBO R5/R6 · overlay 調査 · FPA 完走 |
