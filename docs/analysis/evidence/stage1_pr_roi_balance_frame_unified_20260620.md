# フレーム統一 — Shadow 契約 Optuna — 2026-06-20

## 要点

- **この文書の目的**: Optuna 評価と Shadow BT を **同一契約** に揃え、折衷点探索の乖離を解消した結果を記録する。
- **読者が取る判断**: **volume_v2 Optuna（v3）は Shadow BT 選定に使わない**。今後は **PG-8 Shadow Optuna** を正本とする。
- **いま関係あること**:
  - 40 試行 · **2 結果のみ**（6.3%/235% または 0.04%）— グリッドと同型
  - 選定 trial #2 → Shadow BT **完全一致**（315 点 · 235% · +339,680 円）
  - volume_v2 trial #3 は **1.45%/200%（監査窓）→ 6.3%/235%（Shadow）** と乖離 — 再発防止

---

## 1. 問題（統一前）

| 評価経路               | trial #3 購入率 | 回収率   | 契約                         |
| ---------------------- | --------------- | -------- | ---------------------------- |
| volume_v2 Optuna（v3） | **1.45%**       | **200%** | MILP · doctrine · v3 OOF     |
| Shadow BT（v2c）       | **6.3%**        | **235%** | u4_triple · remediation JSON |

正本: [stage1_pr_roi_balance_pipeline_20260620.md](./stage1_pr_roi_balance_pipeline_20260620.md) §6.2

---

## 2. 統一パイプライン

| 段階    | スクリプト                                                           | taskipy                                      |
| ------- | -------------------------------------------------------------------- | -------------------------------------------- |
| Optuna  | `run_stage1_standard_pg8_shadow_optuna.py`                           | `analysis:stage1-standard-pg8-shadow-optuna` |
| 選定+BT | `run_stage1_pr_roi_balance_pick_shadow_bt.py --source shadow-optuna` | —                                            |
| 一括    | `run_stage1_pr_roi_balance_unified.py`                               | `analysis:stage1-pr-roi-balance-unified`     |

**評価契約**: v2c OOF · `collect_u4_production_audit_run` · PG-8 4 レバーのみ · psych v2

---

## 3. 実行結果（2026-06-20）

### 3.1 Shadow Optuna（40 試行）

**正本**: `artifacts/monitoring/stage1_standard_pg8_shadow_optuna/pg8_shadow_optuna_v2c.json`

| 指標                  | 値         |
| --------------------- | ---------- |
| 試行数                | 40         |
| `n_unique_outcomes`   | **2**      |
| best trial            | **#2**     |
| best 購入率           | **6.31%**  |
| best 回収率           | **234.8%** |
| best n_bets（監査窓） | 315 相当   |

### 3.2 選定 → Shadow BT 整合

| 経路                            | 購入率    | ROI        | n_bets  | 純利益（円） |
| ------------------------------- | --------- | ---------- | ------- | ------------ |
| Optuna #2（監査窓評価）         | **6.31%** | **234.8%** | —       | —            |
| Shadow BT `shadow_unified_pick` | **6.31%** | **234.8%** | **315** | **+339,680** |
| B5（現行）                      | **6.3%**  | **235%**   | **315** | **+339,680** |

**判定**: Optuna 選定と Shadow BT が **一致** — フレーム統一 **✅**

**成果物**

| 種別        | パス                                                                                                |
| ----------- | --------------------------------------------------------------------------------------------------- |
| Optuna JSON | `artifacts/monitoring/stage1_standard_pg8_shadow_optuna/pg8_shadow_optuna_v2c.json`                 |
| remediation | `artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_pr_roi_balance_pick.json` |
| Shadow BT   | `artifacts/monitoring/u4_triple_preset_shadow_bt_pr_roi_balance_shadow_unified_pick.json`           |
| manifest    | `artifacts/monitoring/stage1_deploy_remediation/pr_roi_balance_pick_manifest.json`                  |

---

## 4. 解釈

1. **フレーム統一は達成** — PG-8 Shadow Optuna の選定点は Shadow BT と一致する。
2. **探索は飽和** — 40 試行でも購入集合は B5 と同一（参戦 10% 未達はフレーム問題ではなく v2c+PG-8 の上限）。
3. **参戦引上げ** は L4 hybrid フレーム側 — [L4 再現](./stage1_l4_hybrid_reproduction_investigation_20260619.md) · [preset 合議](./stage1_preset_design_council_minutes_20260620.md)。

---

## 5. Done 条件

| 条件                                 | 判定                                                                                |
| ------------------------------------ | ----------------------------------------------------------------------------------- |
| Shadow 契約 Optuna 実装              | ✅                                                                                  |
| 選定 → Shadow BT 数値一致            | ✅                                                                                  |
| volume_v2 乖離の再発防止ルール文書化 | ✅ [preset plan](../plans/stage1_preset_design_and_execution_layers_20260620.md) §4 |

---

## 6. 更新履歴

| 日付       | 内容                                                   |
| ---------- | ------------------------------------------------------ |
| 2026-06-20 | 初版 — Shadow Optuna 40 試行 · 整合検証 PASS · B5 同一 |
