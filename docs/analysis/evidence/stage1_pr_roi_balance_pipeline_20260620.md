# 参戦×回収バランス探索パイプライン — 2026-06-20

## 要点

- **この文書の目的**: PSY-V1 レーンで **段階1（v2c グリッド）→ v3 OOF 復元 → 段階2（Optuna）→ 段階3（選定 Shadow BT）** を一括実行した結果を記録する。
- **読者が取る判断**: v2c shadow + PG-8 4 レバーだけでは **参戦 10% 超は不可**。次は **L4 hybrid 再現** または **フレーム統一した preset 設計** へ進む。
- **いま関係あること**:
  - 108 通りグリッド → **実質 2 結果**（6.3% / 0.04%）
  - v3 Optuna 40 試行 → **参戦引上げ成功 0**
  - 段階3 Shadow BT（grid / Optuna 選定）→ **B5 と完全一致**（315 点 · 235% · +339,680 円）
  - v3 監査 OOF **復元完了**（136,962 行）

---

## 1. 背景と目的

| 項目           | 内容                                                                                                                                   |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| 起点           | [stage1_psy_v1_1_baseline_comparison_20260619.md](./stage1_psy_v1_1_baseline_comparison_20260619.md) — B5 購入率 6.3% · PSY-V1-1b 未達 |
| ユーザー目標   | 参戦と回収の **非線形トレードオフ** を探索し、折衷点を remediation JSON に固定して Shadow BT で検証                                    |
| 選点ルール     | ROI ≥ **130%** の中で `購入率 × (ROI − 100)` 最大                                                                                      |
| 本番 TOML 反映 | **禁止**（PSY-V1 レーン共通）                                                                                                          |

---

## 2. パイプライン構成

| 段階 | スクリプト                                            | taskipy                                         | 入力 OOF           | 出力                                                    |
| ---- | ----------------------------------------------------- | ----------------------------------------------- | ------------------ | ------------------------------------------------------- |
| 1    | `scripts/run_stage1_standard_pr_roi_balance_grid.py`  | `analysis:stage1-standard-pr-roi-balance-grid`  | v2c 校正           | `stage1_standard_pr_roi_balance_grid_v2c_extended.json` |
| —    | `scripts/run_stage1_v3_oof_restore_pipeline.py`       | `analysis:stage1-v3-oof-restore`                | v2c → DB 再スコア  | `oof_deploy_calibrated_v3_for_audit.csv`                |
| 2+3  | `scripts/run_stage1_pr_roi_balance_stage2_stage3.py`  | `analysis:stage1-pr-roi-balance-stage2-3`       | v3 監査 CSV        | `pr_roi_balance_optuna_v3.json`                         |
| 3    | `scripts/run_stage1_pr_roi_balance_pick_shadow_bt.py` | `analysis:stage1-pr-roi-balance-pick-shadow-bt` | grid / Optuna JSON | remediation + Shadow BT JSON                            |

---

## 3. 段階1 — v2c 拡張グリッド（108 通り）

**正本**: `artifacts/monitoring/stage1_standard_pr_roi_balance_grid_v2c_extended.json`

| レバー                  | 水準                  |
| ----------------------- | --------------------- |
| `min_eri_delta`         | −0.10 · −0.22 · −0.35 |
| `ev_threshold_relief`   | 0.08 · 0.20 · 0.32    |
| `max_tickets_total`     | 8 · 20 · 32           |
| `gate_min_ticket_count` | 1 · 2                 |
| `force_milp`            | false · true          |
| `selector_mode`         | greedy · milp         |

**結果**

| 指標                               | 値                                                                   |
| ---------------------------------- | -------------------------------------------------------------------- |
| 実行数                             | 108                                                                  |
| `n_unique_outcomes`                | **2**                                                                |
| パターン A（gate_min=1 · 54 通り） | 購入率 **6.3%** · ROI **235%** · 純利益 **+339,680 円** · n_bets=315 |
| パターン B（gate_min=2 · 54 通り） | 購入率 **0.04%** · ほぼ不参戦                                        |

**解釈**: `gate_min_ticket_count` と `max_tickets_total`（gate=2 時）以外の PG-8 レバー · psych · selector · force_milp は **購入集合を動かさない**（B2〜B5b と同型の平坦台地）。

---

## 4. v3 監査 OOF 復元

**正本 CSV**: `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv`（**136,962 行**）

| ステップ        | 状態 | 備考                                                                            |
| --------------- | ---- | ------------------------------------------------------------------------------- |
| meta 生成       | ✅   | `predictions_meta_from_v2c.csv`                                                 |
| deploy 再スコア | ✅   | 9,999 レース · 失敗 0 · 約 3h                                                   |
| v2c ラベル付与  | ✅   | `race_date` · `target_win` · `fold_id` · `odds` · `win_payout` · `place_payout` |
| v3 校正         | ✅   | `stage1_deploy_calibration_v3_pre2026_restore.json`                             |

**校正品質（比較窓 · pre-2026 校正後）**

| 指標       | 値        | 意味                                |
| ---------- | --------- | ----------------------------------- |
| win_auc    | **0.751** | 順位予測はそれなり                  |
| ece_pt     | **0.561** | 確率校正は粗い（EV/ERI への影響大） |
| train_rows | 115,633   | pre-2026 学習窓                     |

**実装修正**: `run_stage1_v3_oof_restore_pipeline.py` に `enrich_rescore_with_v2c_labels()` を追加（初回失敗: 必須列不足 → ラベル・オッズ付与で解消）。

**manifest**: `artifacts/baseline_phase_t/u4_deploy_stage1_audit/v3_oof_restore_manifest.json`

---

## 5. 段階2 — v3 volume_v2 Optuna（40 試行）

**正本**: `artifacts/monitoring/stage1_deploy_standard_volume_v2_pr_roi_balance/pr_roi_balance_optuna_v3.json`

| 指標                   | 値                                                                                         |
| ---------------------- | ------------------------------------------------------------------------------------------ |
| 試行数                 | 40                                                                                         |
| `success_trials_count` | **0**（standard_uplift_success 未達）                                                      |
| best trial（スコア）   | **#36**                                                                                    |
| 探索空間               | `doctrine_mode` · `objective_mode` · `bet_type_profile` · race_gates · portfolio_levers 等 |

**ROI ≥130% かつ utility 最大の監査窓点**: **trial #3**

| 指標   | trial #3（性能監査窓 · Optuna 内評価） |
| ------ | -------------------------------------- |
| 購入率 | **1.45%**                              |
| 回収率 | **200.2%**                             |
| n_bets | 72                                     |

**解釈**: Optuna 内（v3 · volume_v2 フレーム）では参戦を動かせるが、**参戦引上げ成功条件（G-PR 順位等）は 0 件**。探索空間が **券種・doctrine まで含む** ため、標準プリセットの身分と混線しうる（[設計 plan](../plans/stage1_preset_design_and_execution_layers_20260620.md) 参照）。

---

## 6. 段階3 — 選定 → Shadow BT

**選点**: ROI 下限 130% · utility 最大 · `--psych-profile v2`

| 経路   | 選定元                       | remediation     | Shadow BT run_id             |
| ------ | ---------------------------- | --------------- | ---------------------------- |
| grid   | 108 通りのうち gate_min=1 側 | B5 同等 PG-8    | `pr_roi_balance_grid_pick`   |
| Optuna | trial **#3**                 | volume_v2 knobs | `pr_roi_balance_optuna_pick` |

**実装修正**: `_pick_from_optuna()` が `overall_recovery_rate_pct` のみ参照していたため候補 0 件で失敗 → **`recovery_rate_pct` フォールバック** を追加。

### 6.1 標準スロット横並び（全期間 Shadow BT · 4961R）

| run_id      | 選定                  | 購入率   | ROI      | 純利益（円） | n_bets |
| ----------- | --------------------- | -------- | -------- | ------------ | ------ |
| B5（現行）  | psy_v2_participation  | **6.3%** | **235%** | **+339,680** | 315    |
| grid pick   | 108 通り utility 最大 | **6.3%** | **235%** | **+339,680** | 315    |
| Optuna pick | trial #3              | **6.3%** | **235%** | **+339,680** | 315    |

**成果物**

| 種別          | パス                                                                                                |
| ------------- | --------------------------------------------------------------------------------------------------- |
| grid BT       | `artifacts/monitoring/u4_triple_preset_shadow_bt_pr_roi_balance_grid_pick.json`                     |
| Optuna BT     | `artifacts/monitoring/u4_triple_preset_shadow_bt_pr_roi_balance_optuna_pick.json`                   |
| 選定 manifest | `artifacts/monitoring/stage1_deploy_remediation/pr_roi_balance_pick_manifest.json`                  |
| remediation   | `artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_pr_roi_balance_pick.json` |

### 6.2 Optuna 選定と Shadow BT の乖離

| 評価経路                            | trial #3 購入率 | 回収     |
| ----------------------------------- | --------------- | -------- |
| Optuna 監査窓（v3 · volume_v2）     | **1.45%**       | **200%** |
| 全期間 Shadow BT（v2c · u4_triple） | **6.3%**        | **235%** |

**解釈**: 段階2 の最適点は **v3 + volume_v2 評価経路** で得たもの。段階3 Shadow BT は **v2c + u4_triple_preset_shadow_bt** 契約のため、**volume_v2 / doctrine の多くが load_deploy_remediation_config 経由で効かない** または **OOF 列が異なる**。折衷点探索は **フレーム統一後に再実行** が必要。

---

## 7. パレート型トレードオフ（再確認）

同一系統での参照値:

| 点                            | フレーム       | 購入率 | ROI    |
| ----------------------------- | -------------- | ------ | ------ |
| B5 / 本パイプライン Shadow    | v2c shadow     | 6.3%   | 235%   |
| L4 hybrid アーカイブ          | v3 + 7d ゲート | 11.3%  | 101.7% |
| Optuna trial #3（監査窓のみ） | v3 volume_v2   | 1.45%  | 200%   |

参戦↑ と ROI↓ は **非線形**。**100% 付近で参戦を大きく上げる** ルートは L4 系に寄る。

---

## 8. Done 条件と判定

| 目標                     | 条件                        | 判定               |
| ------------------------ | --------------------------- | ------------------ |
| 段階1 グリッド完走       | 108 通り · JSON 完結        | ✅                 |
| v3 OOF 復元              | audit CSV 存在 · 136,962 行 | ✅                 |
| 段階2 Optuna             | 40 試行 · JSON 出力         | ✅（success 0）    |
| 段階3 grid Shadow BT     | JSON 出力                   | ✅                 |
| 段階3 Optuna Shadow BT   | JSON 出力                   | ✅                 |
| 参戦 10% 超（PSY-V1-1b） | 購入率 >10%                 | ❌                 |
| 折衷点が B5 と異なる     | 購入集合 or ROI 差          | ❌（Shadow BT 上） |

---

## 9. 次アクション

| 優先   | 内容                                                                                                                                                                |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **P0** | **L4 hybrid 数値再現** — ✅ 2026-06-20 — [L4 調査 doc](./stage1_l4_hybrid_reproduction_investigation_20260619.md)                                                   |
| **P0** | **フレーム統一** — ✅ [frame_unified](./stage1_pr_roi_balance_frame_unified_20260620.md)                                                                            |
| **P0** | **プリセット設計方針固定** — ✅ [plan](../plans/stage1_preset_design_and_execution_layers_20260620.md) · [合議](./stage1_preset_design_council_minutes_20260620.md) |
| **P1** | 折衷目標 A/B/C/D の合議 — ✅ 2026-06-20 **D 可決** — [合議](./stage1_preset_design_council_minutes_20260620.md)                                                     |
| **P1** | evidence 横断同期 — ✅ 2026-06-20 — [横断同期](./doc_cross_sync_post_psy_v1_preset_closure_20260620.md) · PSY-V1-1 · L4 調査                                        |

---

## 10. 更新履歴

| 日付       | 内容                                                                                    |
| ---------- | --------------------------------------------------------------------------------------- |
| 2026-06-20 | 初版 — 段階1〜3 完走 · v3 復元 · 108→2 · Optuna 0 success · Shadow BT 横並び · 乖離整理 |
| 2026-06-20 | §9 P1 完走 — D 可決 · guide 横断同期                                                    |
