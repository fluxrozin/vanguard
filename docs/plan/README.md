# 開発計画（plan レイヤ）

## 要点

- **この文書の目的**: 複数週にわたる開発計画の置き場と読み方を示す
- **読者が取る判断**: 今動いている計画は `active/`、終わった計画は `history/plans/` を読む
- **いま関係あること**: **PSY-V1 active**（標準 psych_v1 採用）が現行の開発主軸である。v41 は W5 封印窓待ち。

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

| パス                                     | 内容                               |
| ---------------------------------------- | ---------------------------------- |
| [`active/`](active/)                     | **進行中**の計画（起票・更新対象） |
| [`../history/plans/`](../history/plans/) | **クローズ済み**計画の保管庫       |

入力素材（思想 HTML）は [`docs/doctrine/`](../doctrine/) に置く。

---

## 3. 進行中計画（active）

| 計画                           | ファイル                                                                                                                            | 状態                                                      |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| **PSY-V1 標準 psych_v1 採用**  | [`stage1_standard_psych_v1_adoption_plan_20260618.md`](../analysis/plans/stage1_standard_psych_v1_adoption_plan_20260618.md)        | **active**（2026-06-18 可決）                             |
| PSY-V1 合議                    | [`stage1_standard_psych_v1_council_minutes_20260618.md`](../analysis/evidence/stage1_standard_psych_v1_council_minutes_20260618.md) | ✅ 可決                                                   |
| **v41 指南書ギャップ · M-10**  | [`v41_guide_gaps_and_m10_plan_2026q2.md`](active/v41_guide_gaps_and_m10_plan_2026q2.md)                                             | **active**（2026-06-13 合議可決 · W1–W4 完走）            |
| L4-WF Tier S 追求（参照）      | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../analysis/plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md)                    | ✅ **closed** — レベル 6 一時停止 · レベル 4 は PSY-V1 後 |
| L4 能力再構築（参照）          | [`stage1_l4_capability_rebuild_plan_20260615.md`](../analysis/plans/stage1_l4_capability_rebuild_plan_20260615.md)                  | ✅ **closed**                                             |
| v41 合議                       | [`v41_quarterly_plan_council_minutes_20260613.md`](../analysis/evidence/v41_quarterly_plan_council_minutes_20260613.md)             | ✅ 可決                                                   |
| **v40 post-review（Q4）**      | [`v40_post_external_review_plan_2026q4.md`](active/v40_post_external_review_plan_2026q4.md)                                         | ✅ **closed**（v41 引き継ぎ）                             |
| **v39 次四半期（2026 Q3）**    | [`v39_quarterly_development_plan_2026q3.md`](active/v39_quarterly_development_plan_2026q3.md)                                       | ✅ **closed**（U3 2026-06-09）                            |
| U1 COMBO 深掘り                | [`v39_combo87106_shadow_deepening_plan.md`](active/v39_combo87106_shadow_deepening_plan.md)                                         | ✅ 完走                                                   |
| U2 データ待ちレーン            | [`v39_data_triggered_optional_lanes_plan.md`](active/v39_data_triggered_optional_lanes_plan.md)                                     | **waived**                                                |
| U3 合議                        | [`v39_u3_quarterly_review_council_minutes_20260609.md`](../analysis/evidence/v39_u3_quarterly_review_council_minutes_20260609.md)   | ✅ 完走                                                   |
| v39 チェックリスト             | [`v39_quarterly_checklist.md`](active/v39_quarterly_checklist.md)                                                                   | U1–U3 追跡                                                |
| **Phase T U4**                 | [`phase_t_u4_lane_closure_20260611.md`](../analysis/evidence/phase_t_u4_lane_closure_20260611.md)                                   | ✅ **2026-06-11 完走** · 開発反映                         |
| **Stage1 deploy 是正探索**     | [`stage1_deploy_remediation_lane_closure_20260615.md`](../analysis/evidence/stage1_deploy_remediation_lane_closure_20260615.md)     | ✅ **2026-06-15 exploration_lane_closed** · pilot 継続    |
| Stage1 deploy 是正計画（参照） | [`stage1_deploy_remediation_next_plan_20260614.md`](../analysis/plans/stage1_deploy_remediation_next_plan_20260614.md)              | **closed** — 探索完走 · pilot 観測継続                    |

---

## 4. 関連正本

- 開発姿勢: [`development-posture.md`](../guide/development-posture.md)
- ドキュメント同期: [`docs-sync.md`](../guide/docs-sync.md)

---

## 5. 移行（2026-06-09）

2026-06-09 に計画文書を本レイヤへ統合した。思想統合・Phase Q/R/T 等のクローズ済み計画は [`history/plans/`](../history/plans/README.md) を参照する。
