# 開発計画（plan レイヤ）

## 要点

- **この文書の目的**: 複数週にわたる開発計画の置き場と読み方を示す
- **読者が取る判断**: 今動いている計画は [`active/`](active/) と [`analysis/plans/`](../analysis/plans/)。終わった四半期計画は [`history/plans/quarterly/`](../history/plans/quarterly/)
- **いま関係あること**: **preset trial active**（shadow 観測）が開発主軸。**PSY-V1 closed**。**v41** は W5 封印窓待ち

---

## 1. レイヤの位置づけ

| レイヤ       | パス                      | 書く内容                                 |
| ------------ | ------------------------- | ---------------------------------------- |
| **guide**    | `docs/guide/`             | 直近キュー・運用手順（短い表）           |
| **plan**     | `docs/plan/`              | 複数週の計画・チェックリスト（本レイヤ） |
| **spec**     | `docs/spec/`              | 採用済みの契約・設計                     |
| **history**  | `docs/history/`           | 節目の要約・アーカイブ計画               |
| **evidence** | `docs/analysis/evidence/` | 実行結果・合議議事録                     |

直近の「今日何をするか」は [`execution-backlog.md`](../guide/execution-backlog.md) を正本とする。本ディレクトリは **Why / What / When / Gate** の詳細である。

---

## 2. ディレクトリ構成

| パス                                                         | 内容                                         |
| ------------------------------------------------------------ | -------------------------------------------- |
| [`active/`](active/)                                         | **進行中**の傘計画（起票・更新対象）         |
| [`../analysis/plans/`](../analysis/plans/)                   | **進行中**の専題計画（Stage1 採用等）        |
| [`../history/plans/quarterly/`](../history/plans/quarterly/) | **クローズ済み**四半期計画（v39 · v40）      |
| [`../history/plans/`](../history/plans/)                     | その他クローズ済み計画（Phase · 思想統合等） |

入力素材（思想 HTML）は [`docs/doctrine/`](../doctrine/) に置く。

---

## 3. 現行計画（active · analysis/plans）

| 計画                          | ファイル                                                                                                                            | 状態                                                                                    |
| ----------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| **preset 試験スロット**       | [`stage1_preset_design_and_execution_layers_20260620.md`](../analysis/plans/stage1_preset_design_and_execution_layers_20260620.md)  | **active** — P3 R1–R5 PASS · UI Phase 2                                                 |
| preset 観測 · UI              | [`stage1_preset_trial_observation_20260620_round5.md`](../analysis/evidence/stage1_preset_trial_observation_20260620_round5.md)     | ✅ R1–R5 · [UI 設計](../analysis/evidence/stage1_preset_frontend_ui_design_20260620.md) |
| **PSY-V1 標準 psych_v1 採用** | [`stage1_standard_psych_v1_adoption_plan_20260618.md`](../analysis/plans/stage1_standard_psych_v1_adoption_plan_20260618.md)        | ✅ **closed**（2026-06-20 · 現行維持）                                                  |
| PSY-V1 合議                   | [`stage1_standard_psych_v1_council_minutes_20260618.md`](../analysis/evidence/stage1_standard_psych_v1_council_minutes_20260618.md) | ✅ 可決                                                                                 |
| **v41 指南書ギャップ · M-10** | [`v41_guide_gaps_and_m10_plan_2026q2.md`](active/v41_guide_gaps_and_m10_plan_2026q2.md)                                             | **active**（W1–W4 完走 · W5 封印窓はデータ待ち）                                        |
| v41 合議                      | [`v41_quarterly_plan_council_minutes_20260613.md`](../analysis/evidence/v41_quarterly_plan_council_minutes_20260613.md)             | ✅ 可決                                                                                 |

`active/` の索引: [`active/README.md`](active/README.md)

---

## 4. 参照計画（closed · 直近）

| 計画                   | ファイル                                                                                                                        | 状態                                |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- |
| L4-WF Tier S 追求      | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../analysis/plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md)                | ✅ **closed** — PSY-V1 後に再開検討 |
| L4 能力再構築          | [`stage1_l4_capability_rebuild_plan_20260615.md`](../analysis/plans/stage1_l4_capability_rebuild_plan_20260615.md)              | ✅ **closed**                       |
| Stage1 deploy 是正計画 | [`stage1_deploy_remediation_next_plan_20260614.md`](../analysis/plans/stage1_deploy_remediation_next_plan_20260614.md)          | **closed** — pilot 観測継続         |
| Stage1 deploy 是正探索 | [`stage1_deploy_remediation_lane_closure_20260615.md`](../analysis/evidence/stage1_deploy_remediation_lane_closure_20260615.md) | ✅ **exploration_lane_closed**      |
| Phase T U4             | [`phase_t_u4_lane_closure_20260611.md`](../analysis/evidence/phase_t_u4_lane_closure_20260611.md)                               | ✅ **2026-06-11 完走**              |

---

## 5. 四半期計画アーカイブ（quarterly）

v39 · v40 は **2026-06-19 に `history/plans/quarterly/` へ移動**した。詳細索引は [`quarterly/README.md`](../history/plans/quarterly/README.md)。

| 計画                        | ファイル                                                                                                            | 状態                           |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------- | ------------------------------ |
| **v39 次四半期（2026 Q3）** | [`v39_quarterly_development_plan_2026q3.md`](../history/plans/quarterly/v39_quarterly_development_plan_2026q3.md)   | ✅ **closed**（U3 2026-06-09） |
| U1 COMBO 深掘り             | [`v39_combo87106_shadow_deepening_plan.md`](../history/plans/quarterly/v39_combo87106_shadow_deepening_plan.md)     | ✅ 完走                        |
| U2 データ待ちレーン         | [`v39_data_triggered_optional_lanes_plan.md`](../history/plans/quarterly/v39_data_triggered_optional_lanes_plan.md) | **waived**                     |
| v39 チェックリスト          | [`v39_quarterly_checklist.md`](../history/plans/quarterly/v39_quarterly_checklist.md)                               | **closed**                     |
| **v40 post-review（Q4）**   | [`v40_post_external_review_plan_2026q4.md`](../history/plans/quarterly/v40_post_external_review_plan_2026q4.md)     | ✅ **closed**（v41 引き継ぎ）  |

---

## 6. 関連正本

- 開発姿勢: [`development-posture.md`](../guide/development-posture.md)
- ドキュメント同期: [`docs-sync.md`](../guide/docs-sync.md)

---

## 7. 移行履歴

| 日付       | 内容                                                                |
| ---------- | ------------------------------------------------------------------- |
| 2026-06-09 | 計画文書を本レイヤへ統合（Phase · 思想統合は `history/plans/` へ）  |
| 2026-06-19 | v39 · v40 を `active/` から `history/plans/quarterly/` へアーカイブ |
