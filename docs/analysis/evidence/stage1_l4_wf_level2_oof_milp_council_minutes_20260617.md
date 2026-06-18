# Stage1 L4-WF-L2 — 新 OOF 上 MILP/ゲート Optuna — 合議議事録 — 2026-06-17

## 要点

- **日付**: 2026-06-17
- **判定**: **可決** — L4-WF-L2（新 WF OOF 上 joint Optuna 80 trial）を着手する。Tier B shadow pilot **維持** · 本番 TOML 自動反映 **禁止**。
- **合議者**: 開発担当（L4-WF-5 tier_s 0 · ユーザー指示「可決する」）

| 票番       | 決定                                                     | 状態    |
| ---------- | -------------------------------------------------------- | ------- |
| Q-L4WFL2-1 | L4-WF-5 tier_s 0 を受けレベル 2 を正式起票               | ✅ 可決 |
| Q-L4WFL2-2 | 新 WF OOF 上 PG-L4-8d 型 joint Optuna（80 trial）着手    | ✅ 可決 |
| Q-L4WFL2-3 | warm-start を FPA016 ハイブリッド + v8d ベストとする     | ✅ 可決 |
| Q-L4WFL2-4 | 実行中 Tier B shadow pilot（FPA016 正本）**維持**        | ✅ 可決 |
| Q-L4WFL2-5 | Tier S 昇格に PG-5 封印窓 PASS 必須                      | ✅ 可決 |
| Q-L4WFL2-6 | 長時間タスク（~5〜15h · DB 読取）ops-safety **合議承認** | ✅ 可決 |

---

## 1. 可決理由

1. L4-WF-1〜5 で **WF 再学習レーンは完走** したが、既知 MILP/ゲート組合せは **tier_s hard 0/4** だった。
2. Phase 4（固定 v3 OOF · 320 trial）も **tier_s 0** — 執行層最適化は **新 OOF 上では未実施**。
3. 計画 §4.2 で L4-WF-5 未達時の **レベル 2 は別合議** と定めており、起票 [`stage1_l4_wf_level2_oof_milp_council_entry_20260617.md`](./stage1_l4_wf_level2_oof_milp_council_entry_20260617.md) の審議条件を満たす。
4. Tier B 正本（FPA016 ハイブリッド）· shadow pilot は **変更しない** — 探索は監査窓内のみ。

---

## 2. L4-WF-L2 条件

| 条件            | 内容                                                                                                                                                    |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 正本計画        | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md) §4.2                                            |
| 入力 OOF        | `artifacts/monitoring/stage1_l4_wf/oof_deploy_calibrated_l4_wf_for_audit.csv`                                                                           |
| MILP キャッシュ | L4-WF-4 生成 `l4_milp_purchased_cache/`                                                                                                                 |
| 探索            | **80 trial** · tier_s **hard** · PG-L4-8d 同型                                                                                                          |
| warm-start      | FPA016 ハイブリッド enqueue · Phase 4 **v8d ベスト trial** 追加 enqueue                                                                                 |
| 採用ゴール      | **Tier S** — G-ROI · G-YEAR · G-PR · G-CORR + **PG-5 PASS**                                                                                             |
| shadow          | FPA016 ハイブリッド正本 — **L4-WF-L2 完走まで変更しない**                                                                                               |
| 本番 TOML       | **触らない**                                                                                                                                            |
| **失敗時**      | tier_s 0 → **レベル 3（L4-L3）** — [minutes](./stage1_l4_l3_feature_ablation_council_minutes_20260617.md) · **可決** または **レベル 6（Tier B 維持）** |

---

## 3. ワークパッケージ確定

| ID             | 内容                             | 状態        |
| -------------- | -------------------------------- | ----------- |
| **L4-WF-L2-0** | 合議可決 · 計画 §4.2 同期        | ✅ **可決** |
| **L4-WF-L2-1** | joint Optuna · 新 OOF 入力適応   | ✅ 実装完了 |
| **L4-WF-L2-2** | 80 trial 実行 · tier_s hard      | **進行中**  |
| **L4-WF-L2-3** | 上位候補 FPA combo 監査          | ✅ 完走     |
| **L4-WF-L2-4** | PG-5 · PG-6（tier_s ≥ 1 時のみ） | **不要**    |

---

## 4. 証拠チェーン

| 段階       | 正本                                                                                                                       |
| ---------- | -------------------------------------------------------------------------------------------------------------------------- |
| 起票       | [`stage1_l4_wf_level2_oof_milp_council_entry_20260617.md`](./stage1_l4_wf_level2_oof_milp_council_entry_20260617.md)       |
| L4-WF-5    | [`stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md`](./stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md)               |
| Phase 4 8d | [`stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md`](./stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md) |

**本番 TOML 自動反映**: 禁止
