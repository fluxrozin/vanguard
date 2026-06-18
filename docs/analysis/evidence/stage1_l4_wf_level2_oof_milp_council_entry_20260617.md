# Stage1 L4-WF-L2 — 新 OOF 上 MILP/ゲート Optuna — 合議起票 — 2026-06-17

## 要点

- **論点**: L4-WF-5 **tier_s 0** 後 — 計画 §4 **レベル 2** として **新 WF OOF 上で MILP × ゲート共同 Optuna** を起票する。
- **Phase 4 との差**: 固定 v3 OOF · 320 trial tier_s 0 → **L4-WF 新 OOF** · **80 trial**（PG-L4-8d 同型）で再探索。
- **禁止**: 本番 TOML 自動反映 · Tier S 候補も PG-5 PASS 前に昇格不可 · exploration_lane 上書き。

| 項目     | 値                                                                                                                                     |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| 起票日   | 2026-06-17                                                                                                                             |
| 親レーン | L4-WF **レベル 1 完走** — [`stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md`](./stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md) |
| 計画正本 | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md) §4.2                           |
| 採点正本 | `assess_tier_goals` — `stage1_l4_tier_s_goals.py` · **tier_s hard**                                                                    |
| 工数目安 | **~5〜15h** wall-clock（Phase 4 8d 実測 ~8h · 80 trial 基準）                                                                          |

---

## 1. 起票理由

| 事実                          | 意味                                                                              |
| ----------------------------- | --------------------------------------------------------------------------------- |
| L4-WF-1〜5 **完走**           | WF 再学習 · 70 列 · rescore 0% · 校正 · FPA · **tier_s hard 全 variant 0**        |
| 新 OOF + 既知 combo           | ハイブリッド focus 2025 **90.0%**（v3 OOF 上 **120.2%** から **−30pt** 級の低下） |
| L4-WF-4 採用判定              | **未達** — Phase 0 2025 非劣化 · FPA015 比改善なし                                |
| Phase 4（v3 OOF · 320 trial） | **tier_s 0** — 執行層だけでは G-YEAR 未達                                         |
| 計画 §4 レベル 2 トリガー     | L4-WF-5 tier_s 0 → **別合議で Optuna 再探索** — **本起票**                        |

**結論**: 予測側（WF）は更新済みだが **執行層の最適解は新 OOF 上で未探索**。Phase 4 と同型の **joint Optuna** を **新 OOF 入力** で再実行する根拠がある。

---

## 2. レーン定義

| 項目            | 内容                                                                                                                                |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| ID              | **L4-WF-L2** — L4-WF エスカレーション **レベル 2**                                                                                  |
| シナリオキー    | **`l4_wf_oof_joint_milp_gate_optuna`**（予定）                                                                                      |
| 入力 OOF        | [`oof_deploy_calibrated_l4_wf_for_audit.csv`](../../../artifacts/monitoring/stage1_l4_wf/oof_deploy_calibrated_l4_wf_for_audit.csv) |
| MILP キャッシュ | L4-WF-4 生成 [`l4_milp_purchased_cache/`](../../../artifacts/monitoring/stage1_l4_wf/l4_milp_purchased_cache/)（再生成可）          |
| warm-start      | FPA016 **#69 + 7d #21** ハイブリッド · Phase 4 **v8d** ベスト trial パラメータ                                                      |
| 探索            | **80 trial** 既定（Phase 4 8d 同型 · 合議で 120 まで拡張可）                                                                        |
| 採点            | `assess_tier_goals` — G-ROI · G-YEAR · G-PR · G-CORR 全達でのみ tier_s PASS                                                         |
| 監査窓          | 4961 レース · 2025-01-01〜2026-06-07                                                                                                |
| Out of scope    | 本番 TOML 自動反映 · Layer1 再学習 · L4-L3 特徴量 ablation（レベル 3 · **別合議**）                                                 |

---

## 3. ワークパッケージ（概要）

| 順  | WP             | 内容                                             | 依存       |
| --- | -------------- | ------------------------------------------------ | ---------- |
| 1   | **L4-WF-L2-0** | 本合議可決 · 計画 §4.2 同期                      | 本起票     |
| 2   | **L4-WF-L2-1** | joint Optuna モジュールを **新 OOF 入力** に適応 | L4-WF-L2-0 |
| 3   | **L4-WF-L2-2** | **80 trial** 実行（tier_s hard 採点）            | L4-WF-L2-1 |
| 4   | **L4-WF-L2-3** | 上位候補 **FPA combo 監査**（PG-L4-5 型）        | L4-WF-L2-2 |
| 5   | **L4-WF-L2-4** | tier_s ≥ 1 → **PG-5** · PASS 時 **PG-6 合議**    | L4-WF-L2-3 |

**停止条件**: tier_s ≥ 1 → PG-5 + PG-6 検討 · **0 → レベル 3（L4-L3）別合議** または Tier B 維持。

---

## 4. 合議票（審議項目）

| 票番           | 質問                                                                                       | 推奨     |
| -------------- | ------------------------------------------------------------------------------------------ | -------- |
| **Q-L4WFL2-1** | L4-WF-5 **tier_s 0** を受け、計画 §4 **レベル 2** を正式起票するか                         | **可決** |
| **Q-L4WFL2-2** | 新 WF OOF 上で **PG-L4-8d 型 joint Optuna（80 trial）** を着手するか                       | **可決** |
| **Q-L4WFL2-3** | warm-start を **FPA016 ハイブリッド + v8d ベスト** とするか                                | **可決** |
| **Q-L4WFL2-4** | 実行中 **Tier B shadow pilot**（FPA016 正本）を **維持** するか                            | **可決** |
| **Q-L4WFL2-5** | Tier S 昇格に **PG-5 封印窓 PASS** を必須とするか（L4-WF / Phase 4 同旨）                  | **可決** |
| **Q-L4WFL2-6** | 工数 **~5〜15h** · DB 読取 — **長時間タスク** を ops-safety 例外として **合議承認** するか | **可決** |

---

## 5. 停止条件

| レベル     | 条件                                                                      |
| ---------- | ------------------------------------------------------------------------- |
| **目標**   | L4-WF-L2-2 で **tier_s ≥ 1** · L4-WF-L2-3 FPA 監査 · PG-5 PASS            |
| **部分**   | Tier A/B 改善のみ → evidence 固定 · **本番反映禁止** · Tier B 正本維持    |
| **失敗時** | tier_s 0 → **レベル 3（L4-L3）別合議** または **レベル 6（Tier B 維持）** |

---

## 6. 証拠チェーン

| 段階           | 正本                                                                                                                       |
| -------------- | -------------------------------------------------------------------------------------------------------------------------- |
| L4-WF-5 終了   | [`stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md`](./stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md)               |
| L4-WF manifest | [`stage1_l4_wf_shift_wf5_manifest.json`](../../../artifacts/monitoring/stage1_l4_wf/stage1_l4_wf_shift_wf5_manifest.json)  |
| Phase 4 8d     | [`stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md`](./stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md) |
| FPA016 正本    | [`stage1_l4_fpa016_combo_audit_20260616.md`](./stage1_l4_fpa016_combo_audit_20260616.md)                                   |
| 計画 §4.2      | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md)                    |
| 実装参照       | `stage1_l4_joint_milp_gate_v8d_optuna.py` — **OOF パス差し替えが L4-WF-L2-1 の主作業**                                     |

---

## 7. 合議

| 項目     | 状態                                                                                                                                           |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 起票     | **2026-06-17**                                                                                                                                 |
| 合議     | **2026-06-17 可決** — [`stage1_l4_wf_level2_oof_milp_council_minutes_20260617.md`](./stage1_l4_wf_level2_oof_milp_council_minutes_20260617.md) |
| 本番反映 | **禁止**                                                                                                                                       |
