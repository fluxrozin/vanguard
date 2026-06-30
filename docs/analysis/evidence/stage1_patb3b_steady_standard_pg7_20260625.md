# PATB-3b 堅実標準ベース PG-7 — 実行記録 — 2026-06-25

**親計画**: [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)  
**前提**: [PATB-3](./stage1_patb3_defensive_pg7_reaudit_20260625.md)（G1 ギャップ対応）  
**本番 TOML 自動反映**: **禁止**

## 要点

- **結論**: PG-7 の G-CORR 基準を **`collect_steady_standard_purchased`**（堅実 manifest 正本）へ差し替えた。**v3 性能監査 OOF 上では旧 FPA009 標準と購入集合が完全一致**のため、PATB-3 数値は変わらない
- **v2c プローブ**: 堅実標準 **315 bets** は再現できたが、v3 向け PG-7 trial #17 は別券種 **3 bets（0.02%）** に崩壊 — **v3 探索成果の v2c 転用は不可**
- **Phase 2 Done**: 引き続き **未達**（v3 最良 ROI 87%）

---

## 1. コード変更

| 項目       | 内容                                                                                                          |
| ---------- | ------------------------------------------------------------------------------------------------------------- |
| 新関数     | `collect_steady_standard_purchased` — `trial_presets.steady` の remediation + `bt_psych_profile` で標準収集   |
| PG-7 配線  | `defensive_decouple_full_window_eval` · `defensive_decouple_optuna`（G-CORR 評価）· `pg7_roi_recovery_optuna` |
| メタデータ | 成果 JSON に `standard_baseline: steady_trial_v1` · 全窓 eval に `oof_path`                                   |
| テスト     | `test_collect_steady_standard_purchased_uses_manifest_remediation`                                            |

FPA009 参照用の `collect_baseline_standard_purchased` は **decouple optuna の fpa009_baseline 比較**に残置。

---

## 2. v3 性能監査（本番 PG-7 フレーム）

**OOF**: `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv`

| 検証                      | 結果                                                                                    |
| ------------------------- | --------------------------------------------------------------------------------------- |
| steady vs FPA009（v3）    | **Jaccard 100%** · 各 910 bets                                                          |
| PATB-3b baseline T17 全窓 | PATB-3 と同一 — ROI **76.7%** · PR **12.5%** · vs 標準 J **2.2%**                       |
| JSON                      | `artifacts/monitoring/stage1_patb3b_defensive_pg7/patb3b_baseline_t17_full_window.json` |

**所見**: v3 上では「堅実差し替え」は **意味的に正しいが数値的に等価**。PATB-3 の ROI / gate 探索結果をそのまま引き継ぐ。

---

## 3. v2c プローブ（FPA005 / 独立性監査フレーム）

**OOF**: `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv`

| 指標            | v2c + T17 全窓 | Phase 2 閾値 |
| --------------- | -------------: | ------------ |
| 堅実標準 n_bets |        **315** | —            |
| 別券種 ROI      |       283.3%\* | ≥ 100%       |
| 別券種購入率    |      **0.02%** | 10〜14%      |
| vs 堅実 Jaccard |         **0%** | < 40%        |
| Tier            |          **S** | —            |

\* 3 bets のため統計として無意味

**JSON**: `artifacts/monitoring/stage1_patb3b_defensive_pg7_v2c/patb3b_v2c_baseline_t17_full_window.json`

**所見**: 堅実 315 は再現するが、**別券種 MILP は v3 で再探索した #17 を v2c に持ち込めない**。v2c で Phase 2 を進めるなら **decouple から再 Optuna** が必要（本タスク範囲外）。

---

## 4. Phase 2 判定（v3 正本 · 変更なし）

| #   | 条件            | PATB-3b 後                                                                                  |
| --- | --------------- | ------------------------------------------------------------------------------------------- |
| D1  | ROI ≥ 100%      | **❌** 87.0%（#17 + gate #77 · [PATB-3](./stage1_patb3_defensive_pg7_reaudit_20260625.md)） |
| D2  | 購入率 10〜14%  | **✅**                                                                                      |
| D3  | vs 標準 J < 40% | **✅**                                                                                      |

---

## 5. 次手（合議）

| #   | 提案                                                                                   |
| --- | -------------------------------------------------------------------------------------- |
| N1  | **v3 正本**で PG-7 追加探索（ROI / gate）または **S1/S2 エスカレーション**             |
| N2  | v2c 整合が必須なら **PG-7 decouple 再 Optuna（v2c OOF）** を別チケットで起票           |
| N3  | 参戦 #79 固定のまま **別券種 vs 参戦** 独立性を P3 round で横断計測（PATB-3 残タスク） |
