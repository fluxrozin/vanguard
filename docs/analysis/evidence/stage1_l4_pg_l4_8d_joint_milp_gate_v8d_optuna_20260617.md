# Stage1 L4 PG-L4-8d — 完全 joint Optuna 完走 — 2026-06-17

## 要点

- **80 trial 完走**（約 272 分 · 全窓 4961 · scoring_mode=**hard**）
- **tier_s_pass_count: 0/80** — Tier S 未達 · **Phase 4 closed**
- **best trial #0**（FPA016 完全 warm-start）— **Tier B** · G-ROI · G-PR · G-CORR ✅ · **G-YEAR ❌**
- 3 系 MILP 同時探索でも **8a/b/c と同一天井** — warm-start を上回らず

| 項目               | 値                                                                                                       |
| ------------------ | -------------------------------------------------------------------------------------------------------- |
| 完走時刻           | 2026-06-17T04:16:37Z                                                                                     |
| tier 分布          | B **16** · C **41** · — **23**                                                                           |
| hard_pass_count    | **0**                                                                                                    |
| 探索変数           | 標準 volume（14）+ 利益最大 throttle（10）+ 別券種 decouple（15）+ joint ゲート（42）≈ **81 params**     |
| 次手               | **Phase 4 closed** · Tier B 正本維持 · L4-WF **別合議**                                                  |
| JSON               | `artifacts/monitoring/stage1_l4_joint_milp_gate_v8/full_joint/stage1_l4_joint_milp_gate_v8d_optuna.json` |
| task               | `analysis:stage1-l4-joint-milp-gate-v8d-optuna`                                                          |
| 本番 TOML 自動反映 | **禁止**                                                                                                 |

---

## best trial #0（warm-start · #69 + 7d #21 + #56 + #17）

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
| 利益最大 | 118.5% | **120.2%** | **115.8%** | —                    |
| 別券種   | 100.1% | **99.0%**  | 101.9%     | **2025 通年 −1.0pt** |

**解釈**: Phase 4 **最終手段**（完全 joint）でも G-YEAR 2 スライスは **1pt も改善せず** — MILP × ゲート共同最適化レーンは **Tier S 天井到達**。

---

## 探索サマリー

| 観点                    | 結果                                                    |
| ----------------------- | ------------------------------------------------------- |
| Tier B（G-ROI 維持）    | **1/16** trial — trial #0（warm-start）のみ             |
| Tier B かつ G-YEAR 達成 | **0 件**                                                |
| warm-start 上回り       | **なし**                                                |
| 採点不能（—）           | **23 trial** — 3 系 MILP 同時再収集で購入が崩れたケース |

- Tier **A/S: 0 件**
- Phase 4 全レーン（8a〜8d）**320 trial 合計 · tier_s 0**

---

## 実装

| モジュール                                            | 内容                                       |
| ----------------------------------------------------- | ------------------------------------------ |
| `stage1_l4_joint_milp_gate_v8d_goals.py`              | lane メタ · Tier S 採点（v7 goals 再利用） |
| `stage1_l4_joint_milp_gate_v8d_optuna.py`             | PG-L4-8d Optuna 本体                       |
| `scripts/run_stage1_l4_joint_milp_gate_v8d_optuna.py` | CLI                                        |

---

## 再現

```bash
uv run task analysis:stage1-l4-joint-milp-gate-v8d-optuna -- --trials 80 --scoring-mode hard
```

ログ: `/tmp/pg_l4_8d_optuna.log`

---

## 証拠チェーン

| 段階         | 正本                                                                                                                                                         |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Phase 4 終了 | [`stage1_l4_phase4_tier_s_closure_20260617.md`](./stage1_l4_phase4_tier_s_closure_20260617.md)                                                               |
| 分割 8a/b/c  | [`stage1_l4_phase4_escalation_ladder_closure_20260617.md`](./stage1_l4_phase4_escalation_ladder_closure_20260617.md)                                         |
| 8d 合議起票  | [`stage1_l4_pg_l4_8d_tier_s_council_entry_20260617.md`](./stage1_l4_pg_l4_8d_tier_s_council_entry_20260617.md)                                               |
| FPA016 比較  | [`fpa016_phase3_combo_comparison.md`](../../review/20260616_u4_production_performance_audit_fpa016_l4_phase3_combo_matrix/fpa016_phase3_combo_comparison.md) |

---

## 判定

| 停止条件        | 結果                                                                               |
| --------------- | ---------------------------------------------------------------------------------- |
| tier_s_pass ≥ 1 | ❌ **0/80**                                                                        |
| Phase 4         | **closed** — Tier B 正本（FPA016 ハイブリッド）維持                                |
| FPA017 / PG-5   | **Tier S 候補なし** — 着手不要                                                     |
| L4-WF           | **起票済** — [entry](./stage1_l4_wf_tier_s_council_entry_20260617.md) · 合議後着手 |
