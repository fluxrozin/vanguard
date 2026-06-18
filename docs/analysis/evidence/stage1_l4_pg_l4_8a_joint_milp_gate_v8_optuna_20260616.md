# Stage1 L4 PG-L4-8a — MILP x ゲート共同 Optuna 完走 — 2026-06-16

## 要点

- **80 trial 完走**（約 112 分 · 全窓 4961 · scoring_mode=**hard**）
- **tier_s_pass_count: 0/80** — Tier S 未達 · **PG-L4-8b** へエスカレーション
- **best trial #0**（ハイブリッド warm-start）— **Tier B** · G-ROI · G-PR · G-CORR ✅ · **G-YEAR ❌**
- 探索は warm-start を上回らず — **利益最大 MILP + ゲート共同調整だけでは G-YEAR 2 スライスを埋められない**

| 項目               | 値                                                                                           |
| ------------------ | -------------------------------------------------------------------------------------------- |
| 完走時刻           | 2026-06-16T09:13:20Z                                                                         |
| tier 分布          | B **3** · C **37** · — **40**                                                                |
| hard_pass_count    | **0**                                                                                        |
| 次手               | **PG-L4-8b** — 標準 MILP ノブ追加（7a 型）                                                   |
| JSON               | `artifacts/monitoring/stage1_l4_joint_milp_gate_v8/stage1_l4_joint_milp_gate_v8_optuna.json` |
| task               | `analysis:stage1-l4-joint-milp-gate-v8-optuna`                                               |
| 本番 TOML 自動反映 | **禁止**                                                                                     |

---

## best trial #0（warm-start · FPA016 ハイブリッド）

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

**解釈**: Phase 3 FPA016 ハイブリッドと同一水準 — 共同探索 80 trial でも **標準 2026** · **別券種 2025** の 2 スライスが不変。

---

## 探索サマリー

| trial | tier | G-ROI | G-YEAR | 備考                           |
| ----: | ---- | ----- | ------ | ------------------------------ |
|     0 | B    | ✅    | ❌     | best · warm-start              |
|    44 | B    | ❌    | ❌     | G-ROI 喪失のため Tier B 止まり |
|    52 | B    | ❌    | ❌     | 同上                           |

- Tier **A/S: 0 件** — Phase 3（軸別）と同型の天井
- 40 trial は採点不能（—）— ゲート/MILP 組合せで有効購入が崩れた

---

## 実装

| モジュール                                           | 内容                                       |
| ---------------------------------------------------- | ------------------------------------------ |
| `stage1_l4_joint_milp_gate_v8_goals.py`              | lane メタ · Tier S 採点（v7 goals 再利用） |
| `stage1_l4_joint_milp_gate_v8_optuna.py`             | PG-L4-8a Optuna 本体                       |
| `scripts/run_stage1_l4_joint_milp_gate_v8_optuna.py` | CLI                                        |

**探索変数**: 利益最大 throttle（10）+ joint 3 系ゲート束（42）  
**固定 MILP**: 標準 **#56** · 別券種 **#17**

---

## 再現

```bash
uv run task analysis:stage1-l4-joint-milp-gate-v8-optuna -- --trials 80 --scoring-mode hard
```

ログ: `/tmp/pg_l4_8a_optuna.log`

---

## 証拠チェーン

| 段階         | 正本                                                                                                                                                         |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Phase 4 計画 | [`stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md`](../plans/stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md)                                  |
| 合議起票     | [`stage1_l4_pg_l4_8_tier_s_council_entry_20260616.md`](./stage1_l4_pg_l4_8_tier_s_council_entry_20260616.md)                                                 |
| FPA016 比較  | [`fpa016_phase3_combo_comparison.md`](../../review/20260616_u4_production_performance_audit_fpa016_l4_phase3_combo_matrix/fpa016_phase3_combo_comparison.md) |
| Phase 3 終了 | [`stage1_l4_phase3_tier_s_closure_20260616.md`](./stage1_l4_phase3_tier_s_closure_20260616.md)                                                               |

---

## 判定

| 停止条件           | 結果                                                                                                                    |
| ------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| tier_s_pass ≥ 1    | ❌ **0/80**                                                                                                             |
| 次 WP              | **PG-L4-8b** — 標準 volume knobs 追加                                                                                   |
| FPA017 / PG-5 着手 | **8d 合議後**（分割エスカレーション tier_s 全滅 — [closure](./stage1_l4_phase4_escalation_ladder_closure_20260617.md)） |
