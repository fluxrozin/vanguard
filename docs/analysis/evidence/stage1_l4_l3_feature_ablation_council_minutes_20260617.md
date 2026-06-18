# Stage1 L4-L3 — 特徴量層改善 · Tier S 再追求 — 合議議事録 — 2026-06-17

## 要点

- **日付**: 2026-06-17（**レーンクローズ**: 2026-06-18）
- **判定**: **可決** — L4-L3（H1–H5 + H9 特徴量 ablation レーン）を着手する。Tier B shadow pilot **維持** · 本番 TOML 自動反映 **禁止**。
- **クローズ**: **2026-06-18** — L4-L3-5 完走 · tier_s **0** · **レベル 6（Tier B 維持）** — [closure](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md)
- **合議者**: 開発担当（L4-WF-L2 tier_s 0 · ユーザー指示「可決する」）

| 票番     | 決定                                                             | 状態    |
| -------- | ---------------------------------------------------------------- | ------- |
| Q-L4L3-1 | L4-WF-L2 tier_s 0 を受け計画 §4 **レベル 3（L4-L3）** を正式起票 | ✅ 可決 |
| Q-L4L3-2 | **H1–H5** 単列 ablation 着手（Phase 1 inventory 実行）           | ✅ 可決 |
| Q-L4L3-3 | **H9** 別券種教師 ablation 着手                                  | ✅ 可決 |
| Q-L4L3-4 | 実行中 Tier B shadow pilot（FPA016 正本）**維持**                | ✅ 可決 |
| Q-L4L3-5 | Tier S 昇格に PG-5 封印窓 PASS 必須                              | ✅ 可決 |
| Q-L4L3-6 | 長時間タスク（~20〜40h · DB 読取）ops-safety **合議承認**        | ✅ 可決 |

---

## 1. 可決理由

1. L4-WF-1〜5 · L4-WF-L2-2〜3 で **執行層・WF 再学習レーンは完走** したが、**tier_s hard 0** が継続した。
2. L4-WF-L2-3 FPA018 では Optuna best の focus 2025 **120.7%** だが **G-YEAR 等 tier_s 未達** — 執行層だけでは天井。
3. 計画 §4.3 で L4-WF-L2 未達時の **レベル 3 は別合議** と定めており、起票 [`stage1_l4_l3_feature_ablation_council_entry_20260617.md`](./stage1_l4_l3_feature_ablation_council_entry_20260617.md) の審議条件を満たす。
4. Phase 1 inventory で **H1–H5 · H9** は `inventory_only_phase1` — **WF 後が実行タイミング**（Phase 2 計画通り）。
5. Tier B 正本（FPA016 ハイブリッド）· shadow pilot は **変更しない** — 探索は監査窓内のみ。

---

## 2. L4-L3 条件

| 条件         | 内容                                                                                                                                                |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| 正本計画     | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md) §4.3                                        |
| 設計正本     | [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](../plans/stage1_l4_phase2_milp_redesign_plan_20260615.md) §3.2 · `build_hypothesis_inventory()` |
| ベースライン | L4-WF 完走後 **70 列 WF OOF** · `layer1_pure_wf_l1_1_i2_l4_wf_shift_20260617.toml`                                                                  |
| 仮説         | **H1–H5** 単列 ablation · **H9** 別券種教師                                                                                                         |
| 採点         | `assess_tier_goals` — **tier_s hard** · L4-WF-L2 再実行時も同型                                                                                     |
| 監査窓       | 4961 レース · 2025-01-01〜2026-06-07                                                                                                                |
| shadow       | FPA016 ハイブリッド正本 — **L4-L3 完走まで変更しない**                                                                                              |
| 本番 TOML    | **触らない**                                                                                                                                        |
| **失敗時**   | tier_s 0 → **レベル 4 別合議** または **レベル 6（Tier B 維持）**                                                                                   |

---

## 3. ワークパッケージ確定

| ID          | 内容                                              | 状態                                                                                      |
| ----------- | ------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| **L4-L3-0** | 合議可決 · 計画 §4.3 同期                         | ✅ **可決**                                                                               |
| **L4-L3-1** | **H1–H5** 単列 ablation · 採否判定                | ✅ **完走** — H1 のみ採用                                                                 |
| **L4-L3-2** | **H9** 別券種教師 ablation                        | ✅ **完走**                                                                               |
| **L4-L3-3** | 改善特徴セット統合 · Layer1 WF 再学習             | ✅ **完走** — H1+H9 · logloss -0.0019                                                     |
| **L4-L3-4** | OOF/deploy 再生成 · rescore · FPA 再監査          | ✅ **完走** — adoption ❌ · tier C · [evidence](./stage1_l4_l3_oof_fpa_audit_20260618.md) |
| **L4-L3-5** | **L4-WF-L2 型** joint Optuna 再実行 · tier_s 採点 | ✅ **完走** — tier_s 0 · ~5.4h · [evidence](./stage1_l4_l3_joint_optuna_20260618.md)      |
| **L4-L3-6** | tier_s ≥ 1 → **PG-5** · PASS 時 **PG-6 合議**     | **不要** — tier_s 0                                                                       |

---

## 4. 証拠チェーン

| 段階               | 正本                                                                                                                   |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------- |
| 起票               | [`stage1_l4_l3_feature_ablation_council_entry_20260617.md`](./stage1_l4_l3_feature_ablation_council_entry_20260617.md) |
| L4-WF-L2 終了      | [`stage1_l4_wf_l4_wf_l2_fpa_combo_audit_20260617.md`](./stage1_l4_wf_l4_wf_l2_fpa_combo_audit_20260617.md)             |
| L4-WF-L2 Optuna    | [`stage1_l4_wf_l4_wf_l2_joint_optuna_20260617.md`](./stage1_l4_wf_l4_wf_l2_joint_optuna_20260617.md)                   |
| L4-WF 完走         | [`stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md`](./stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md)           |
| L4-L3-5 完走       | [`stage1_l4_l3_joint_optuna_20260618.md`](./stage1_l4_l3_joint_optuna_20260618.md)                                     |
| **レーンクローズ** | [`stage1_l4_l3_feature_ablation_lane_closure_20260618.md`](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md)   |
| inventory API      | `build_hypothesis_inventory()` — `stage1_l4_phase1_capability.py`                                                      |

**本番 TOML 自動反映**: 禁止
