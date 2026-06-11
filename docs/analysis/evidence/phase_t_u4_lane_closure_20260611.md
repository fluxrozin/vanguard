# Phase T U4 — プリセットラインアップ再設計 総合クローズ

## 要点

- **目的**: U4 レーン（標準・集中・守備再設計）の設計〜封印判定を横断で閉じる。
- **結論**: status = **closed** · verdict = **adopted**。
- **ラインアップ**: 標準 + 集中 + 守備（中穴は本線外）。

## 1. 最終ラインアップ

| UI                         | key         | 状態    |
| -------------------------- | ----------- | ------- |
| 標準 (ワイド除外)          | `standard`  | adopted |
| 集中 (gamble_v1)           | `focus`     | adopted |
| 守備 (def_s2_wide_exclude) | `defensive` | adopted |

## 2. フォワード検証

- ワイド除外 AB: **adopted**
- ablation: **validation_pass**

## 3. 封印窓判定

- verdict: **adopted**
- lineup_adopted: **True**

## 4. 完了チェック

- design_evidence_complete: **PASS**
- wide_ab_complete: **PASS**
- ablation_complete: **PASS**
- sealed_judgment_complete: **PASS**
- cb_monitor_only_closed: **PASS**
- production_toml_unchanged: **PASS**

## 5. 証拠チェーン

| 段階                 | 正本                                                                                  |
| -------------------- | ------------------------------------------------------------------------------------- |
| 起票                 | `docs/analysis/evidence/phase_t_u4_preset_lineup_redesign_entry_20260610.md`          |
| v2c OOF 延伸         | `docs/analysis/evidence/phase_t_u4_v2c_oof_extension_20260610.md`                     |
| 標準失敗解剖         | `docs/analysis/evidence/phase_t_u4_standard_failure_dissection_20260610.md`           |
| 標準追加分解         | `docs/analysis/evidence/phase_t_u4_standard_failure_followup_20260610.md`             |
| focus v3.1           | `docs/analysis/evidence/phase_t_u4_focus_design_v31_20260610.md`                      |
| ステーク会計統一     | `docs/analysis/evidence/phase_t_u4_stake_accounting_unification_20260610.md`          |
| 守備設計             | `docs/analysis/evidence/phase_t_u4_defensive_zerobase_design_20260610.md`             |
| 守備監査             | `docs/analysis/evidence/phase_t_u4_defensive_zerobase_design_audit_patch_20260611.md` |
| CB monitor_only 完了 | `docs/analysis/evidence/phase_t_u4_circuit_breaker_monitor_only_close_20260611.md`    |
| ワイド除外 AB        | `docs/analysis/evidence/phase_t_u4_standard_wide_exclude_ab_20260611.md`              |
| ablation             | `docs/analysis/evidence/phase_t_u4_preset_lineup_ablation_20260611.md`                |
| 封印窓最終判定       | `docs/analysis/evidence/phase_t_u4_sealed_final_judgment_20260611.md`                 |

JSON 正本: `artifacts/monitoring/phase_t_u4_lane_closure_20260611.json`
