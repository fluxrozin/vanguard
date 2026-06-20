# Stage1 L4-WF — Tier S 再追求 · WF 再学習 — 計画 — 2026-06-17

Status: **closed** — レベル 1〜3 完走 · **レベル 6 一時停止**（2026-06-18）· 後続は [`stage1_standard_psych_v1_adoption_plan_20260618.md`](stage1_standard_psych_v1_adoption_plan_20260618.md) → フェーズ B **レベル 4**  
Related: [`stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md`](stage1_l4_phase4_tier_s_joint_pursuit_plan_20260616.md)（**closed**）· [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](stage1_l4_phase2_milp_redesign_plan_20260615.md) · [`stage1_l4_l3_feature_ablation_lane_closure_20260618.md`](../evidence/stage1_l4_l3_feature_ablation_lane_closure_20260618.md)

**本番 TOML 自動反映禁止** — Tier S 候補も PG-5 PASS · PG-6 合議後にのみ昇格検討。

---

## 要点

- **この文書の目的**: L4-WF 傘計画（レベル 1〜3）の完走記録と、Tier S 再開条件（レベル 4）の正本である。
- **読者が取る判断**: **2026-06-18 時点で能動追求は停止** — 先に [`stage1_standard_psych_v1_adoption_plan_20260618.md`](stage1_standard_psych_v1_adoption_plan_20260618.md) を完走し、**レベル 4 は別合議**で再開する。
- **いま関係あること**: レベル 1〜3 **tier_s 0** · **レベル 6（Tier B 維持）** · **PSY-V1 closed** · **preset trial active**（2026-06-20 以降）。

---

## 0. 残ギャップ（Phase 4 正本 · ゲート後）

| ゴール | Tier B 正本   | L4-WF で必要なこと                                      |
| ------ | ------------- | ------------------------------------------------------- |
| G-ROI  | ✅            | 維持                                                    |
| G-PR   | ✅            | 維持                                                    |
| G-CORR | ✅            | 維持                                                    |
| G-YEAR | ❌ 2 スライス | **標準 2026: 97.1%→100%** · **別券種 2025: 99.0%→100%** |

**仮説**: 残ギャップは **OOF/予測品質** に起因する可能性 — MILP/ゲートだけでは動かなかった 1〜3pt を **再学習後 rescore** で埋める。

---

## 1. ワークパッケージ L4-WF

| ID          | 内容                                     | 状態                                                                                                 |
| ----------- | ---------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| **L4-WF-0** | 合議起票 · 計画 · 工数確認               | ✅ **可決** — [minutes](../evidence/stage1_l4_wf_tier_s_council_minutes_20260617.md)                 |
| **L4-WF-1** | Layer1 **16 fold** WF 再学習             | ✅ v2 完走 — [evidence](../evidence/stage1_l4_wf_l4_wf1_shift_retrain_20260617.md) · 70 列 · 15 fold |
| **L4-WF-2** | OOF/deploy 再生成 · **70 列整合** ゲート | ✅ 完走 — [evidence](../evidence/stage1_l4_wf_l4_wf2_shift_oof_deploy_20260617.md) · 0% 失敗         |
| **L4-WF-3** | 枠別 isotonic A/B + Decision 配線        | ✅ 完走 — [evidence](../evidence/stage1_l4_wf_l4_wf3_shift_calibration_20260617.md)                  |
| **L4-WF-4** | 4961 rescore + FPA 再監査                | ✅ 完走 — [evidence](../evidence/stage1_l4_wf_l4_wf4_shift_fpa_audit_20260617.md) · 採用判定未達     |
| **L4-WF-5** | 新 OOF 上 MILP/ゲート **Tier S 再監査**  | ✅ 完走 — [evidence](../evidence/stage1_l4_wf_l4_wf5_shift_tier_s_audit_20260617.md) · tier_s **0**  |
| **L4-WF-6** | PG-5 · PG-6（Tier S 候補時のみ）         | **不要** — tier_s 0 · Tier B 維持                                                                    |

### レベル 2（L4-WF-L2）— 合議可決

| ID             | 内容                               | 状態                                                                                                                                                                        |
| -------------- | ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **L4-WF-L2-0** | 合議可決 · 計画 §4.2 同期          | ✅ **可決** — [minutes](../evidence/stage1_l4_wf_level2_oof_milp_council_minutes_20260617.md) · [entry](../evidence/stage1_l4_wf_level2_oof_milp_council_entry_20260617.md) |
| **L4-WF-L2-1** | joint Optuna · **新 OOF** 入力適応 | ✅ 実装 — `analysis:stage1-l4-wf-l2-joint-milp-gate-optuna`                                                                                                                 |
| **L4-WF-L2-2** | **80 trial** · tier_s hard         | ✅ 完走 — [evidence](../evidence/stage1_l4_wf_l4_wf_l2_joint_optuna_20260617.md) · tier_s **0** · ~5.1h                                                                     |
| **L4-WF-L2-3** | 上位候補 FPA combo 監査            | ✅ 完走 — [evidence](../evidence/stage1_l4_wf_l4_wf_l2_fpa_combo_audit_20260617.md) · tier_s **0**                                                                          |
| **L4-WF-L2-4** | PG-5 · PG-6（tier_s ≥ 1 時のみ）   | **不要** — tier_s 0 · Tier B 維持                                                                                                                                           |

---

## 2. L4-WF-1〜4 仕様（`l4_wf_shift_rescore_audit`）

| 列           | 内容                                                                   |
| ------------ | ---------------------------------------------------------------------- |
| シナリオキー | `l4_wf_shift_rescore_audit`                                            |
| WF           | **16 fold** · walk-forward · **2025 を検証に含む**                     |
| 禁止         | FPA011 型 **pre2025 単窓のみ** · MILP 前 ticket_gates · focus v5+ 同型 |
| 列ゲート     | production **70 列** · rescore 失敗率 **0%**                           |
| 校正         | 系別 isotonic **A/B** → Decision 配線評価                              |
| 監査窓       | **4961** レース · 2025-01-01〜2026-06-07                               |
| 工数目安     | **~45h+** wall-clock（`stage1_deploy_retrain_cost_estimate`）          |
| 設計 API     | `build_l4_wf_shift_design()` — `stage1_l4_phase1_capability.py`        |
| 成果物       | `artifacts/monitoring/stage1_l4_wf/`（予定）                           |

### 採用判定（L4-WF-4 出口）

| 条件         | 内容                                    |
| ------------ | --------------------------------------- |
| 2025 通年    | **非劣化必須**（Phase 0 baseline 対比） |
| 全体 or 1 系 | 改善 **または** 1 系 **+3pt ROI**       |
| 2026 YTD     | overall 比 **5pt 以内** の悪化に留める  |

---

## 3. L4-WF-5 仕様（執行層再監査）

| 列   | 内容                                                                    |
| ---- | ----------------------------------------------------------------------- |
| 入力 | L4-WF-4 完走後の **新 OOF** · FPA016 ハイブリッドを **warm-start 参考** |
| 採点 | `assess_tier_goals` — **tier_s hard**（Phase 3/4 同型）                 |
| 範囲 | 原則 **FPA015+ 再監査**（PG-L4-5 型）— **大規模 Optuna は別合議**       |
| 停止 | **tier_s ≥ 1** → L4-WF-6 · **0** → Tier B 維持 · WF evidence 固定       |

---

## 4. Tier S 追求エスカレーションパス（全体戦略）

L4-WF は **Phase 4 後の次レーン** だが、L4-WF-5 で tier_s 0 時にも **複数の後続選択肢** が残る。

### 4.1 エスカレーションレベル

| レベル | 施策                                 | 確率  | 工数目安 | トリガー条件                     | 停止条件                          |
| ------ | ------------------------------------ | ----- | -------- | -------------------------------- | --------------------------------- |
| **1**  | L4-WF（本レーン）                    | 中    | ~45h     | Phase 4 closed                   | L4-WF-5 tier_s ≥ 1 → L4-WF-6      |
| **2**  | 新 OOF 上 MILP/ゲート大規模 Optuna   | 中    | ~5-15h   | L4-WF-5 tier_s 0                 | tier_s ≥ 1 → FPA + PG-5           |
| **3**  | **L4-L3 レーン**（特徴量層改善）     | 中-高 | ~20-40h  | レベル 2 tier_s 0                | tier_s ≥ 1 → FPA + PG-5           |
| **4**  | 超大規模探索（200+ trials · 新手法） | 低    | ~20-50h  | レベル 3 tier_s 0 · 合議可決     | tier_s ≥ 1 or 探索尽きる          |
| **5**  | 構造的改善（別合議）                 | 不明  | ~数百 h  | レベル 4 失敗 · 中長期計画として | 別途設定                          |
| **6**  | **Tier B 正本維持**                  | —     | —        | 上記全レベル失敗                 | Tier B で十分安定（G-ROI 等達成） |

---

### 4.2 レベル 2 — 新 OOF 上 MILP/ゲート大規模 Optuna

| 項目       | 内容                                                                                                                                                                                                                        |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **条件**   | L4-WF-5 で tier_s 0 · **別合議必要**（§3 行 75 記載済み）                                                                                                                                                                   |
| **起票**   | [`stage1_l4_wf_level2_oof_milp_council_entry_20260617.md`](../evidence/stage1_l4_wf_level2_oof_milp_council_entry_20260617.md) · **可決** — [minutes](../evidence/stage1_l4_wf_level2_oof_milp_council_minutes_20260617.md) |
| **差分**   | Phase 4（固定 v3 OOF · 320 trial tier_s 0）→ **新 OOF 上** で MILP/ゲート再探索                                                                                                                                             |
| **入力**   | L4-WF-4 完走後の **新 OOF** · FPA016 ハイブリッド warm-start                                                                                                                                                                |
| **探索**   | 80〜120 trial（Phase 4 同型 · PG-L4-8 系）                                                                                                                                                                                  |
| **仮説**   | OOF 品質改善で **最適解の位置が変わる** — Phase 4 で見つからなかった組み合わせ発見の可能性                                                                                                                                  |
| **停止**   | tier_s ≥ 1 → FPA + PG-5 · **0 → レベル 3**                                                                                                                                                                                  |
| **成果物** | `artifacts/monitoring/stage1_l4_wf_oof_milp_optuna/`（予定）                                                                                                                                                                |

---

### 4.3 レベル 3 — **L4-L3 レーン**（特徴量層改善 · 計画済み）

| 項目             | 内容                                                                                                                                                                                                                           |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **条件**         | レベル 2 で tier_s 0 · **合議必要**                                                                                                                                                                                            |
| **起票**         | [`stage1_l4_l3_feature_ablation_council_entry_20260617.md`](../evidence/stage1_l4_l3_feature_ablation_council_entry_20260617.md) · **可決** — [minutes](../evidence/stage1_l4_l3_feature_ablation_council_minutes_20260617.md) |
| **正本**         | [`stage1_l4_phase2_milp_redesign_plan_20260615.md`](stage1_l4_phase2_milp_redesign_plan_20260615.md) §3.2 並行トラック — **L4-L3**                                                                                             |
| **状態**         | **✅ レーンクローズ** — L4-L3-5 tier_s 0 · **レベル 6（Tier B 維持）** — [closure](../evidence/stage1_l4_l3_feature_ablation_lane_closure_20260618.md)                                                                         |
| **内容**         | **H1–H5 単列 ablation** · **H9 別券種教師**                                                                                                                                                                                    |
| **狙い**         | Layer1 入力特徴量の最適化 · **別券種 2025 スライス**（残 1.0pt）直接改善 · OOF 品質さらなる向上                                                                                                                                |
| **ワークフロー** | 特徴量 ablation → 改善特徴セット特定 → Layer1 再学習 → 新 OOF 生成 → **レベル 2 再実行**                                                                                                                                       |
| **相乗効果**     | 特徴量改善 × 新 OOF → MILP/ゲート最適化で **新たな最適解発見** の可能性                                                                                                                                                        |
| **停止**         | tier_s ≥ 1 → FPA + PG-5 · **0 → レベル 4 または別合議**                                                                                                                                                                        |
| **成果物**       | `artifacts/monitoring/stage1_l4_l3_feature_ablation/` — [closure](../evidence/stage1_l4_l3_feature_ablation_lane_closure_20260618.md)                                                                                          |

**重要**: L4-L3 は **予測側の根本改善** — レベル 1（WF 再学習）の延長線上で、Phase 4（執行層 320 trial）とは **別軸**。

### L4-L3 ワークパッケージ — 合議起票済み

| ID          | 内容                                    | 状態                                                                                                                        |
| ----------- | --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| **L4-L3-0** | 合議可決 · 計画 §4.3 同期               | ✅ **可決** — [minutes](../evidence/stage1_l4_l3_feature_ablation_council_minutes_20260617.md)                              |
| **L4-L3-1** | **H1–H5** 単列 ablation                 | ✅ **完走** — 5/5 WF 再学習 · ~1.3h · n_folds=15                                                                            |
| **L4-L3-2** | **H9** 別券種教師 ablation              | ✅ **完走** — target_show blend · n_folds=15                                                                                |
| **L4-L3-3** | 改善特徴セット · Layer1 WF 再学習       | ✅ **完走** — H1+H9 統合 · logloss -0.0019 · n_folds=15                                                                     |
| **L4-L3-4** | OOF/rescore · FPA 再監査                | ✅ **完走** — FPA019 · adoption ❌ · focus -15.4pt · ~3.0h — [evidence](../evidence/stage1_l4_l3_oof_fpa_audit_20260618.md) |
| **L4-L3-5** | L4-WF-L2 型 Optuna 再実行 · tier_s 採点 | ✅ **完走** — tier_s 0 · ~5.4h — [evidence](../evidence/stage1_l4_l3_joint_optuna_20260618.md)                              |
| **L4-L3-6** | PG-5 · PG-6（tier_s ≥ 1 時のみ）        | **不要** — [closure](../evidence/stage1_l4_l3_feature_ablation_lane_closure_20260618.md)                                    |

---

### 4.4 レベル 4〜6 — 最終手段

| レベル | 内容                                                                                  | 備考                                                        |
| ------ | ------------------------------------------------------------------------------------- | ----------------------------------------------------------- |
| **4**  | 超大規模探索（trial 200+）· 異なる最適化アルゴリズム（Optuna 以外）                   | 合議可決必須 · コスト大 · 成功確率低                        |
| **5**  | 構造的改善 — Layer1 アーキテクチャ変更 · 校正手法高度化 · データ品質改善 · 中長期計画 | 過去 Phase N/Q/R で類似試み失敗 — 慎重な設計必要            |
| **6**  | **Tier B 正本維持**（FPA016 ハイブリッド）                                            | G-ROI/G-PR/G-CORR 達成済み · shadow pilot 継続 · 実用上十分 |

---

### 4.5 過去の教訓（参考）

複数の Phase で Tier S 級目標に失敗した履歴あり。**段階的アプローチと明確な停止条件** が重要。

| Phase   | 試み内容                           | 結果                    | 学び                                                                                                                  |
| ------- | ---------------------------------- | ----------------------- | --------------------------------------------------------------------------------------------------------------------- |
| Phase N | Layer1 改善                        | D6 ROI 87.9% 未達       | 予測品質改善の難しさ                                                                                                  |
| Phase Q | 執行スタック再校正                 | NO-GO                   | 執行層単独では限界                                                                                                    |
| Phase R | L1 管線再設計                      | NG · R5 deferred        | 構造的改善は慎重な設計必要                                                                                            |
| Phase 4 | MILP × ゲート 320 trial            | tier_s 0/320            | **固定 OOF 上** の執行層最適化は天井到達                                                                              |
| L4-L3   | **特徴量 ablation + 執行層再探索** | tier_s 0 · **レベル 6** | 予測 logloss 改善も執行層・FPA 未転換 — [closure](../evidence/stage1_l4_l3_feature_ablation_lane_closure_20260618.md) |
| L4-WF   | **予測側（OOF 再生成）**           | tier_s 0                | 執行層と予測層の **両輪** が鍵                                                                                        |

---

## 5. 制約（継承）

| 項目                    | 内容                                  |
| ----------------------- | ------------------------------------- |
| shadow pilot            | **継続** — WF 中も Tier B 正本        |
| 本番 TOML               | 自動反映 **禁止**                     |
| exploration_lane_closed | **上書きしない**                      |
| ops-safety              | 長時間タスク · DB 読取 — **合議承認** |

---

## 6. Done 条件

| レベル     | 条件                                                             |
| ---------- | ---------------------------------------------------------------- |
| **最小**   | L4-WF-1〜4 完走 · evidence · 70 列ゲート PASS                    |
| **目標**   | L4-WF-5 **tier_s ≥ 1** · PG-5 PASS · PG-6 合議                   |
| **失敗時** | Tier B 正本維持 · **§4 エスカレーション**（レベル 2〜 は別合議） |

---

## 7. 変更履歴

| 日付       | 内容                                                                                                                                                                                                                            |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-17 | L4-WF 合議起票 · Phase 4 closed 後 Tier S 再追求                                                                                                                                                                                |
| 2026-06-17 | §4 Tier S 追求エスカレーションパス追加 — L4-L3 · レベル 2〜6 · 過去教訓を体系化                                                                                                                                                 |
| 2026-06-17 | L4-WF-L2 合議起票 — L4-WF-5 tier_s 0 後 · 新 OOF 上 joint Optuna 80 trial                                                                                                                                                       |
| 2026-06-17 | L4-L3 合議起票 — L4-WF-L2 tier_s 0 後 · H1–H5 + H9 特徴量 ablation レーン                                                                                                                                                       |
| 2026-06-18 | **L4-L3 レーンクローズ** — L4-L3-5 tier_s 0 · レベル 6 Tier B 維持 · L4-L3-6 不要                                                                                                                                               |
| 2026-06-18 | L4-L3-4 完走 — FPA019 adoption 不合格 · focus 悪化                                                                                                                                                                              |
| 2026-06-17 | L4-L3 **可決** — minutes · L4-L3-1 inventory 着手                                                                                                                                                                               |
| 2026-06-18 | **傘計画 closed** — レベル 6 一時停止 · psych_v1 レーンへ — [minutes](../evidence/stage1_standard_psych_v1_council_minutes_20260618.md) · [横断同期](../evidence/doc_cross_sync_post_l4_tier_s_pause_psych_v1_lane_20260618.md) |
