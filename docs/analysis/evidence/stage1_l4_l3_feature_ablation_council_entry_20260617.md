# Stage1 L4-L3 — 特徴量層改善 · Tier S 再追求 — 合議起票 — 2026-06-17

## 要点

- **論点**: L4-WF-L2 **tier_s 0** 後 — 計画 §4 **レベル 3** として **L4-L3 特徴量 ablation レーン** を起票する。
- **Phase 4 / L4-WF-L2 との差**: 執行層（MILP/ゲート）探索の延長ではなく — **Layer1 入力特徴量の最適化** → 再学習 → 新 OOF → 執行層再探索。
- **禁止**: 本番 TOML 自動反映 · Tier S 候補も PG-5 PASS 前に昇格不可 · exploration_lane 上書き。

| 項目     | 値                                                                                                                                                  |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| 起票日   | 2026-06-17                                                                                                                                          |
| 親レーン | L4-WF **レベル 2 完走** — [`stage1_l4_wf_l4_wf_l2_fpa_combo_audit_20260617.md`](./stage1_l4_wf_l4_wf_l2_fpa_combo_audit_20260617.md)                |
| 計画正本 | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md) §4.3                                        |
| 設計正本 | [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](../plans/stage1_l4_phase2_milp_redesign_plan_20260615.md) §3.2 · `build_hypothesis_inventory()` |
| 工数目安 | **~20〜40h** wall-clock（ablation 6本 + WF 再学習 + rescore + 再監査）                                                                              |

---

## 1. 起票理由

| 事実                          | 意味                                                                                      |
| ----------------------------- | ----------------------------------------------------------------------------------------- |
| L4-WF-1〜5 **完走**           | WF 再学習 · 70 列 · **tier_s 0** — 予測更新だけでは不十分                                 |
| L4-WF-L2-2 **80 trial**       | 新 OOF 上 joint Optuna **tier_s 0** — 執行層も天井                                        |
| L4-WF-L2-3 **FPA018**         | Optuna best focus 2025 **120.7%** だが **G-YEAR 等未達** — 単窓改善は局所的               |
| Phase 4（v3 OOF · 320 trial） | **tier_s 0** — 固定 OOF 上の執行層最適化も天井                                            |
| 計画 §4 レベル 3 トリガー     | L4-WF-L2 tier_s 0 → **L4-L3 別合議** — **本起票**                                         |
| Phase 1 inventory             | **H1–H5 · H9** は `inventory_only_phase1` — **WF 後が実行タイミング**（Phase 2 計画通り） |

**結論**: 残ギャップ（特に **別券種 2025 ~1pt** · **標準 2026 YTD**）は **特徴量層** の改善余地が大きい。執行層だけでは動かなかった G-YEAR を、**入力特徴量 ablation → 再学習** で狙う。

---

## 2. レーン定義

| 項目         | 内容                                                                                          |
| ------------ | --------------------------------------------------------------------------------------------- |
| ID           | **L4-L3** — L4-WF エスカレーション **レベル 3** · 特徴量層改善                                |
| シナリオキー | **`l4_l3_feature_ablation_rescore_audit`**（予定）                                            |
| 仮説範囲     | **H1–H5** 単列 ablation · **H9** 別券種教師（Phase 1 inventory 正本）                         |
| ベースライン | L4-WF 完走後の **70 列 WF OOF** · FPA016 ハイブリッド参照                                     |
| 採点         | `assess_tier_goals` — **tier_s hard** · L4-WF-L2 再実行時も同型                               |
| 監査窓       | 4961 レース · 2025-01-01〜2026-06-07                                                          |
| Out of scope | 本番 TOML 自動反映 · H6–H8（校正/Decision — L4-WF で実施済）· レベル 4 超大規模探索（別合議） |

### 仮説一覧（inventory 正本）

| ID  | 内容                       | ablation キー             |
| --- | -------------------------- | ------------------------- |
| H1  | 休養間隔・連闘負荷         | scalar_block_rest         |
| H2  | コース適性交互作用         | course_interaction        |
| H3  | 騎手×厩舎×条件の組み合わせ | category_aggregate        |
| H4  | 構造化コメント派生         | structured_comment_column |
| H5  | 前走タイム・上がり偏差     | wf_prev_time_block        |
| H9  | 別券種専用教師             | defensive_teacher_split   |

---

## 3. ワークパッケージ（概要）

| 順  | WP          | 内容                                              | 依存                                                                           |
| --- | ----------- | ------------------------------------------------- | ------------------------------------------------------------------------------ |
| 1   | **L4-L3-0** | 本合議可決 · 計画 §4.3 同期                       | 本起票                                                                         |
| 2   | **L4-L3-1** | **H1–H5** 単列 ablation 実行 · 採否判定           | L4-L3-0                                                                        |
| 3   | **L4-L3-2** | **H9** 別券種教師 ablation                        | L4-L3-0                                                                        |
| 4   | **L4-L3-3** | 改善特徴セット統合 · Layer1 WF 再学習             | ✅ **完走**                                                                    |
| 5   | **L4-L3-4** | OOF/deploy 再生成 · rescore · FPA 再監査          | ✅ **完走** — [evidence](./stage1_l4_l3_oof_fpa_audit_20260618.md)             |
| 6   | **L4-L3-5** | **L4-WF-L2 型** joint Optuna 再実行 · tier_s 採点 | ✅ **完走** — [evidence](./stage1_l4_l3_joint_optuna_20260618.md)              |
| 7   | **L4-L3-6** | tier_s ≥ 1 → **PG-5** · PASS 時 **PG-6 合議**     | **不要** — [closure](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md) |

**停止条件**: tier_s ≥ 1 → PG-5 + PG-6 · **0 → レベル 4 別合議** または **レベル 6（Tier B 維持）**。

---

## 4. 合議票（審議項目）

| 票番         | 質問                                                                                            | 推奨     |
| ------------ | ----------------------------------------------------------------------------------------------- | -------- |
| **Q-L4L3-1** | L4-WF-L2 **tier_s 0** を受け、計画 §4 **レベル 3（L4-L3）** を正式起票するか                    | **可決** |
| **Q-L4L3-2** | **H1–H5** 単列 ablation を着手するか（Phase 1 inventory 実行）                                  | **可決** |
| **Q-L4L3-3** | **H9** 別券種教師 ablation を着手するか                                                         | **可決** |
| **Q-L4L3-4** | 実行中 **Tier B shadow pilot**（FPA016 正本）を **維持** するか                                 | **可決** |
| **Q-L4L3-5** | Tier S 昇格に **PG-5 封印窓 PASS** を必須とするか（L4-WF / Phase 4 同旨）                       | **可決** |
| **Q-L4L3-6** | 工数 **~20〜40h** · DB 読取集中 — **長時間タスク** を ops-safety 例外として **合議承認** するか | **可決** |

---

## 5. 停止条件

| レベル     | 条件                                                              |
| ---------- | ----------------------------------------------------------------- |
| **目標**   | L4-L3-5 で **tier_s ≥ 1** · FPA 再監査 · PG-5 PASS                |
| **部分**   | ablation で改善特徴のみ特定 → evidence 固定 · **本番反映禁止**    |
| **失敗時** | tier_s 0 → **レベル 4 別合議** または **レベル 6（Tier B 維持）** |

---

## 6. 証拠チェーン

| 段階               | 正本                                                                                                                 |
| ------------------ | -------------------------------------------------------------------------------------------------------------------- |
| L4-WF-L2 終了      | [`stage1_l4_wf_l4_wf_l2_fpa_combo_audit_20260617.md`](./stage1_l4_wf_l4_wf_l2_fpa_combo_audit_20260617.md)           |
| L4-WF-L2 Optuna    | [`stage1_l4_wf_l4_wf_l2_joint_optuna_20260617.md`](./stage1_l4_wf_l4_wf_l2_joint_optuna_20260617.md)                 |
| L4-WF 完走         | [`stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md`](./stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md)         |
| Phase 2 並行       | [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](../plans/stage1_l4_phase2_milp_redesign_plan_20260615.md) §3.2   |
| inventory API      | `build_hypothesis_inventory()` — `stage1_l4_phase1_capability.py`                                                    |
| L4-L3-5 完走       | [`stage1_l4_l3_joint_optuna_20260618.md`](./stage1_l4_l3_joint_optuna_20260618.md)                                   |
| **レーンクローズ** | [`stage1_l4_l3_feature_ablation_lane_closure_20260618.md`](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md) |
| 計画 §4.3          | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md)              |

---

## 7. 合議

| 項目     | 状態                                                                                                                                  |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| 起票     | **2026-06-17**                                                                                                                        |
| 合議     | **可決** — [`stage1_l4_l3_feature_ablation_council_minutes_20260617.md`](./stage1_l4_l3_feature_ablation_council_minutes_20260617.md) |
| クローズ | **2026-06-18** — [`stage1_l4_l3_feature_ablation_lane_closure_20260618.md`](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md) |
| 本番反映 | **禁止**                                                                                                                              |
