# Stage1 L4 PG-L4-8b — 標準 MILP エスカレーション Optuna 完走 — 2026-06-16

## 要点

- **80 trial 完走**（約 206 分 · 全窓 4961 · scoring_mode=**hard**）
- **tier_s_pass_count: 0/80** — Tier S 未達 · **PG-L4-8c** へエスカレーション
- **best trial #0**（8a best + 標準 #56 warm-start）— **Tier B** · G-ROI · G-PR · G-CORR ✅ · **G-YEAR ❌**
- 標準 volume knobs を追加しても **8a と同一の G-YEAR 2 スライス** — warm-start を上回らず

| 項目               | 値                                                                                                                |
| ------------------ | ----------------------------------------------------------------------------------------------------------------- |
| 完走時刻           | 2026-06-16T12:59:42Z                                                                                              |
| tier 分布          | B **33** · C **18** · — **29**                                                                                    |
| hard_pass_count    | **0**                                                                                                             |
| 固定利益最大       | PG-L4-8a best trial **#0**                                                                                        |
| 次手               | **PG-L4-8c** — 別券種 MILP ノブ追加（7c 型）                                                                      |
| JSON               | `artifacts/monitoring/stage1_l4_joint_milp_gate_v8/standard_escalation/stage1_l4_joint_milp_gate_v8b_optuna.json` |
| task               | `analysis:stage1-l4-joint-milp-gate-v8b-optuna`                                                                   |
| 本番 TOML 自動反映 | **禁止**                                                                                                          |

---

## best trial #0（warm-start · 8a best + 標準 #56 volume）

| ゴール   | 判定  |
| -------- | ----- |
| G-ROI    | ✅    |
| G-YEAR   | ❌    |
| G-PR     | ✅    |
| G-CORR   | ✅    |
| Tier S   | ❌    |
| adoption | **B** |

### ゲート後回収率（best · 全窓）

| 系       | 全窓   | 2025 通年  | 2026 YTD   | G-YEAR ボトルネック  |
| -------- | ------ | ---------- | ---------- | -------------------- |
| 標準     | 101.7% | 105.2%     | **97.1%**  | **2026 YTD −2.9pt**  |
| 利益最大 | 118.5% | **120.2%** | **115.8%** | —（8a 固定）         |
| 別券種   | 100.1% | **99.0%**  | 101.9%     | **2025 通年 −1.0pt** |

**解釈**: 標準 MILP（volume_v2 · 14 params）を joint ゲートと同時探索しても、**標準 2026 YTD は 97.1% のまま**。別券種 2025 の 99.0% も不変 — **8a 天井を横滑り**。

---

## 探索サマリー

| 観点                    | 結果                                                    |
| ----------------------- | ------------------------------------------------------- |
| Tier B（G-ROI 維持）    | **24/33** trial — 8a（3 件）より Tier B は増加          |
| Tier B かつ G-YEAR 達成 | **0 件**                                                |
| warm-start 上回り       | **なし** — best score は trial #0 のまま                |
| 採点不能（—）           | **29 trial** — 標準 MILP 再収集で有効購入が崩れたケース |

- Tier **A/S: 0 件** — 8a 同型の天井
- 標準 2026 単独軸（8b 狙い）は **80 trial 全滅**

---

## 実装

| モジュール                                            | 内容                                       |
| ----------------------------------------------------- | ------------------------------------------ |
| `stage1_l4_joint_milp_gate_v8b_goals.py`              | lane メタ · Tier S 採点（v7 goals 再利用） |
| `stage1_l4_joint_milp_gate_v8b_optuna.py`             | PG-L4-8b Optuna 本体                       |
| `scripts/run_stage1_l4_joint_milp_gate_v8b_optuna.py` | CLI                                        |

**探索変数**: 標準 volume_v2（14）+ joint 3 系ゲート束（42）  
**固定 MILP**: 利益最大 **8a best #0** · 別券種 **#17**

---

## 再現

```bash
uv run task analysis:stage1-l4-joint-milp-gate-v8b-optuna -- --trials 80 --scoring-mode hard
```

ログ: `/tmp/pg_l4_8b_optuna.log`

---

## 証拠チェーン

| 段階         | 正本                                                                                                                                                         |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Phase 4 計画 | [`stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md`](../plans/stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md)                                  |
| 先行 8a      | [`stage1_l4_pg_l4_8a_joint_milp_gate_v8_optuna_20260616.md`](./stage1_l4_pg_l4_8a_joint_milp_gate_v8_optuna_20260616.md)                                     |
| 合議起票     | [`stage1_l4_pg_l4_8_tier_s_council_entry_20260616.md`](./stage1_l4_pg_l4_8_tier_s_council_entry_20260616.md)                                                 |
| FPA016 比較  | [`fpa016_phase3_combo_comparison.md`](../../review/20260616_u4_production_performance_audit_fpa016_l4_phase3_combo_matrix/fpa016_phase3_combo_comparison.md) |

---

## 判定

| 停止条件           | 結果                                                                                 |
| ------------------ | ------------------------------------------------------------------------------------ |
| tier_s_pass ≥ 1    | ❌ **0/80**                                                                          |
| 次 WP              | **PG-L4-8c** — 別券種 decouple knobs 追加                                            |
| FPA017 / PG-5 着手 | **8d 合議後**（[closure](./stage1_l4_phase4_escalation_ladder_closure_20260617.md)） |
