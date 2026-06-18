# Stage1 L4-WF — Tier S 再追求 · WF 再学習 — 合議起票 — 2026-06-17

## 要点

- **論点**: Phase 4（MILP × ゲート **320 trial tier_s 0**）closed 後 — **L4-WF** として **walk-forward 再学習 + 再採点 + 監査** レーンを起票する。
- **Phase 4 との差**: 執行層（MILP/ゲート）ノブ調整 → **予測モデル・OOF 再生成**（Layer1 **16 fold** · 2025 を検証に含む）。
- **禁止**: 本番 TOML 自動反映 · FPA011 型単窓再学習 · Tier S 候補も PG-5 PASS 前に昇格不可。

| 項目     | 値                                                                                                                                                          |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 起票日   | 2026-06-17                                                                                                                                                  |
| 計画正本 | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md)                                                     |
| 先行終了 | [`stage1_l4_phase4_tier_s_closure_20260617.md`](./stage1_l4_phase4_tier_s_closure_20260617.md)                                                              |
| 設計正本 | `build_l4_wf_shift_design()` — `stage1_l4_phase1_capability.py`                                                                                             |
| 工数試算 | `l4_wf_shift_rescore_audit` — [`stage1_deploy_retrain_cost_estimate.py`](../../../src/vanguard/analysis/stage1_deploy_retrain_cost_estimate.py) · **~45h+** |

---

## 1. 起票理由

| 事実                       | 意味                                                                    |
| -------------------------- | ----------------------------------------------------------------------- |
| Phase 3 + Phase 4 全レーン | **tier_s 0** — MILP/ゲート Optuna だけでは G-YEAR 2 スライス未達        |
| G-YEAR 残ギャップ          | **標準 2026 ~97.1%** · **別券種 2025 ~99.0%** — 執行層調整では **不変** |
| 現行 OOF                   | **v3 固定** — Phase 2 FPA015 以降 MILP/ゲートは **同一 OOF 上** の探索  |
| Phase 1 合議 Q-L4P2-7      | WF 再学習を **MILP レーンと並行** · **ブロッカー外** — **可決済**       |
| Phase 4 計画 Q-L4P8-5      | 8a〜8c 全滅時 **L4-WF 別合議** — **可決済**                             |
| PG-L4-8d 完走              | 完全 joint も **tier_s 0/80** — **執行層レーン天井**                    |

**結論**: Tier S 再追求の **次レーン** は **予測側（WF 再学習）** である。Phase 2 から繰越の並行トラックを **Tier S 目的で正式起票** する。

---

## 2. レーン定義

| 項目         | 内容                                                                                      |
| ------------ | ----------------------------------------------------------------------------------------- |
| ID           | **L4-WF** — L4 Phase 5（Tier S 再追求）· WF シフト再学習                                  |
| シナリオキー | **`l4_wf_shift_rescore_audit`**                                                           |
| 親レーン     | L4 能力再構築 · Phase 4 **closed** · Tier B 正本（FPA016 ハイブリッド）**維持**           |
| 北極星       | 新 OOF 上で **Tier S**（G-ROI · G-YEAR · G-PR · G-CORR）+ **PG-5 PASS**                   |
| 監査窓       | 4961 レース · 2025-01-01〜2026-06-07（FPA009 同型）                                       |
| WF 設計      | **16 fold** walk-forward · **2025 を検証に含む** · FPA011 単窓禁止                        |
| 列整合       | deploy **70 列** · rescore 失敗率 **0%** ゲート                                           |
| Out of scope | 本番 TOML 自動反映 · MILP focus v5+ 同型 · ticket_gates MILP 前 · exploration_lane 上書き |

---

## 3. ワークパッケージ（概要）

| 順  | WP          | 内容                                                          | 依存    |
| --- | ----------- | ------------------------------------------------------------- | ------- |
| 1   | **L4-WF-0** | 合議可決 · 計画正本 · 工数/環境確認                           | 本起票  |
| 2   | **L4-WF-1** | Layer1 **16 fold** WF 再学習                                  | L4-WF-0 |
| 3   | **L4-WF-2** | OOF / deploy CSV 再生成 · **70 列整合** ゲート                | L4-WF-1 |
| 4   | **L4-WF-3** | 枠別 isotonic **A/B** + Decision 配線評価                     | L4-WF-2 |
| 5   | **L4-WF-4** | 性能期間 **4961 レース rescore** + FPA 再監査                 | L4-WF-3 |
| 6   | **L4-WF-5** | 新 OOF 上で **MILP/ゲート再監査**（PG-L4-5 型 · Tier S 採点） | L4-WF-4 |
| 7   | **L4-WF-6** | Tier S 候補に **PG-5 封印窓** · PASS 時 **PG-6 合議**         | L4-WF-5 |

**採用判定（設計正本）**: 2025 通年非劣化必須 · 全体改善または 1 系 **+3pt ROI** · 2026 YTD 悪化 **5pt 以内**。

---

## 4. 合議票（審議項目）

| 票番         | 質問                                                                                         | 推奨     |
| ------------ | -------------------------------------------------------------------------------------------- | -------- |
| **Q-L4WF-1** | Phase 4 closed 後 **L4-WF レーン** を Tier S 再追求として起票するか                          | **可決** |
| **Q-L4WF-2** | **`l4_wf_shift_rescore_audit`** フル pass（16 fold + rescore + 監査）を着手するか            | **可決** |
| **Q-L4WF-3** | WF 実行中 **Tier B shadow pilot**（FPA016 正本）を **維持** するか                           | **可決** |
| **Q-L4WF-4** | L4-WF-5 で **新 OOF 上の MILP/ゲート再監査**（Optuna 再探索は **合議後**）を計画に含めるか   | **可決** |
| **Q-L4WF-5** | Tier S 昇格に **PG-5 封印窓 PASS** を必須とするか（Phase 3/4 同旨）                          | **可決** |
| **Q-L4WF-6** | 工数 **~45h+** · DB 読取集中 — **長時間タスク** を ops-safety 例外として **合議承認** するか | **可決** |

---

## 5. 停止条件

| レベル     | 条件                                                                    |
| ---------- | ----------------------------------------------------------------------- |
| **最小**   | L4-WF-1〜4 完走 · 新 OOF evidence · rescore 70 列ゲート PASS            |
| **目標**   | L4-WF-5 で **tier_s ≥ 1** · FPA 再監査 · PG-5 PASS                      |
| **失敗時** | Tier B 正本維持 · WF 結果を evidence 固定 · **MILP 再 Optuna は別合議** |

---

## 6. 証拠チェーン

| 段階         | 正本                                                                                                                                                         |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Phase 4 終了 | [`stage1_l4_phase4_tier_s_closure_20260617.md`](./stage1_l4_phase4_tier_s_closure_20260617.md)                                                               |
| 8d 完走      | [`stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md`](./stage1_l4_pg_l4_8d_joint_milp_gate_v8d_optuna_20260617.md)                                   |
| FPA016 比較  | [`fpa016_phase3_combo_comparison.md`](../../review/20260616_u4_production_performance_audit_fpa016_l4_phase3_combo_matrix/fpa016_phase3_combo_comparison.md) |
| Phase 2 WF   | [`stage1_l4_phase2_milp_council_entry_20260615.md`](./stage1_l4_phase2_milp_council_entry_20260615.md) Q-L4P2-7                                              |
| 工数試算     | `artifacts/monitoring/stage1_deploy_retrain/` — `stage1_deploy_retrain_cost_estimate.json`（生成 task あり）                                                 |

---

## 7. 合議

| 項目     | 状態                                                                                                                         |
| -------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 起票     | **2026-06-17** — 本 evidence                                                                                                 |
| 合議     | **2026-06-17 可決** — [`stage1_l4_wf_tier_s_council_minutes_20260617.md`](./stage1_l4_wf_tier_s_council_minutes_20260617.md) |
| 本番反映 | **禁止**                                                                                                                     |
