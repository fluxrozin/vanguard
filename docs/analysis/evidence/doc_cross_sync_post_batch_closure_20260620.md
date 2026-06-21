# ドキュメント横断同期 — バッチクローズ — 2026-06-20

- generated_at: `2026-06-20`
- scope: P3 / preset 設計 / v41 / 総合レビュー follow-up / L4-P2 / EXP-AI / deploy 是正 plan の **closed** 同期

## 1. 同期の背景

2026-06-20 時点で、初回検証・設計・四半期傘計画・レビュー follow-up など **着手目的を達したレーン** を一括で **closed** とした。試験プリセットの **月次観測** は **maintenance_observation** として backlog に残す。

**本番 TOML 自動反映は行わない。**

## 2. クローズ一覧

| レーン                     | 状態                          | 正本 evidence                                                                                                             |
| -------------------------- | ----------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| **P3 初回検証**            | **closed** → maintenance 観測 | [`stage1_preset_p3_lane_closure_20260620.md`](./stage1_preset_p3_lane_closure_20260620.md)                                |
| **preset 設計 plan**       | **closed**                    | [`stage1_preset_design_and_execution_layers_20260620.md`](../plans/stage1_preset_design_and_execution_layers_20260620.md) |
| **Frontend UI 設計**       | **closed**                    | [`stage1_preset_frontend_ui_design_20260620.md`](./stage1_preset_frontend_ui_design_20260620.md)                          |
| **v41 傘計画**             | **closed** · W5 waived        | [`v41_quarterly_plan_closure_20260620.md`](./v41_quarterly_plan_closure_20260620.md)                                      |
| **総合レビュー follow-up** | **closed**                    | [`comprehensive_review_repo_head_20260620_closure.md`](./comprehensive_review_repo_head_20260620_closure.md)              |
| **L4 Phase 2 MILP plan**   | **closed**                    | [`stage1_l4_l3_feature_ablation_lane_closure_20260618.md`](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md) 系   |
| **deploy 是正 plan**       | **closed**（探索済）          | [`stage1_deploy_remediation_lane_closure_20260615.md`](./stage1_deploy_remediation_lane_closure_20260615.md)              |
| **P2 修正 plan**           | **closed**                    | [`p2_closure_report_20260613.md`](./p2_closure_report_20260613.md)                                                        |
| **EXP-AI-PR-01**           | **closed** · 採用見送り       | [`paper_benchmark_alphaimpact_blog_2017_20260619.md`](./paper_benchmark_alphaimpact_blog_2017_20260619.md)                |
| **EXP-AI-NMF-01**          | **closed** · 採用見送り       | 同上                                                                                                                      |

## 3. 継続（closed ではない）

| 項目                       | 状態                        | 備考                                                                                |
| -------------------------- | --------------------------- | ----------------------------------------------------------------------------------- |
| trial_presets 月次観測     | **maintenance_observation** | round 7 以降                                                                        |
| COMBO / FPA / deploy pilot | **定期（月次目安）**        | backlog 継続                                                                        |
| Tier S レベル 4            | **保留**                    | G-YEAR 仮説 **可決** — [合議](./stage1_tier_s_l4_gyear_council_minutes_20260620.md) |
| 本番運用系                 | **保留**                    | §4 development-posture                                                              |

## 4. 更新した正本

| レイヤ                  | ファイル                                                                      |
| ----------------------- | ----------------------------------------------------------------------------- |
| evidence                | 本書 + 上表 closure 群                                                        |
| plans                   | Status: **closed** 追記（設計 · L4-P2 · deploy · P2 · EXP-AI）                |
| plan/active → history   | v41 → `history/plans/quarterly/`                                              |
| guide                   | `development-posture.md` · `execution-backlog.md` · `strategy-and-roadmap.md` |
| docs/plan               | `README.md` · `active/README.md`                                              |
| history/plans/quarterly | `README.md`                                                                   |
| overview                | `10-safety-limits-and-roadmap.md`                                             |

**意図的に §6 追記なし**: 計画キュー完走 · 本番未反映（[`docs-sync.md`](../../guide/docs-sync.md) §2）。

## 5. 更新履歴

| 日付       | 内容                                             |
| ---------- | ------------------------------------------------ |
| 2026-06-20 | 初版 — 10 レーン closed · maintenance 観測へ移行 |
