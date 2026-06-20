# ドキュメント横断同期 — PSY-V1 closed · preset 試験レーン active — 2026-06-20

- generated_at: `2026-06-20`
- scope: PSY-V1-0〜5 closed · preset P1/P2/P3-R1 完走 · **trial_presets 観測 active** · guide 横断同期

## 1. 同期の背景

2026-06-20 時点で **PSY-V1 ワークパッケージ**（標準 psych_v1 採用検証）は PSY-V1-4 **現行維持** · PSY-V1-5 **レベル 4 起票保留** で **closed** となった。参戦 10% 超は **trial_presets**（堅実 · 参戦 L4）へ引き継ぎ、**P3 shadow 観測 round 1** が PASS である。

**本番 TOML 自動反映は行わない。**

## 2. 確定事項（正本に載せる内容）

| 領域              | 状態                                                 | 正本 evidence                                                                                                                 |
| ----------------- | ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| **PSY-V1**        | **closed** — 現行維持 · psych 純増 0                 | [`stage1_psy_v1_4_adoption_review_20260620.md`](./stage1_psy_v1_4_adoption_review_20260620.md)                                |
| PSY-V1-5          | **closed — 起票保留**                                | [`stage1_psy_v1_5_level4_gate_review_20260620.md`](./stage1_psy_v1_5_level4_gate_review_20260620.md)                          |
| preset P1/P2      | **closed** — manifest · 参考帯                       | [`stage1_preset_p2_lane_closure_20260620.md`](./stage1_preset_p2_lane_closure_20260620.md)                                    |
| **trial_presets** | **active** — shadow 観測 round 1 PASS                | [`stage1_preset_trial_observation_20260620_round1.md`](./stage1_preset_trial_observation_20260620_round1.md)                  |
| 本番 3 枠         | **不変** — standard / focus / defensive              | [`stage1_preset_trial_manifest.json`](../../artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json) |
| Tier S レベル 4   | **保留** — preset 観測 1R 完了 · G-YEAR 仮説合議待ち | PSY-V1-5 §再開条件                                                                                                            |

## 3. 更新した正本（本バッチ）

| レイヤ    | ファイル                          | 主な変更                             |
| --------- | --------------------------------- | ------------------------------------ |
| evidence  | 本書                              | 横断同期記録                         |
| plans     | `stage1_standard_psych_v1_*`      | **closed**                           |
| guide     | `development-posture.md`          | §1 · §5 · §5.4 · §5.5 preset trial   |
| guide     | `execution-backlog.md`            | 次アクション · PSY-V1 → preset trial |
| guide     | `strategy-and-roadmap.md`         | 開発主軸 · 次担当導線                |
| docs/plan | `README.md`                       | PSY-V1 closed · preset trial active  |
| docs      | `README.md`                       | 現行計画索引                         |
| overview  | `10-safety-limits-and-roadmap.md` | §5.1 行更新                          |
| spec      | `webui-guide.md`                  | §9.4.5.4 trial preset UI（設計）     |

**意図的に §6 追記なし**: 計画キュー完走 · 本番未反映（[`docs-sync.md`](../../guide/docs-sync.md) §2）。

## 4. 次アクション

| 優先   | 内容                                      | 正本                                                                                             |
| ------ | ----------------------------------------- | ------------------------------------------------------------------------------------------------ |
| **P3** | Frontend 4+2 択 UI 設計 · dev フラグ      | [`stage1_preset_frontend_ui_design_20260620.md`](./stage1_preset_frontend_ui_design_20260620.md) |
| 継続   | trial_presets shadow 観測 round 2（月次） | `uv run task analysis:stage1-preset-p3-trial-observation -- --round 2`                           |

## 6. 追記 — P3 shadow 観測 round 2（2026-06-20）

| 項目 | 内容                                                                                                         |
| ---- | ------------------------------------------------------------------------------------------------------------ |
| 実行 | `uv run task analysis:stage1-preset-p3-trial-observation -- --round 2`                                       |
| 結果 | **CONTINUE_OBSERVATION** — 再現 PASS · 参考帯 PASS · 本番 TOML 変更なし                                      |
| 正本 | [`stage1_preset_trial_observation_20260620_round2.md`](./stage1_preset_trial_observation_20260620_round2.md) |
| 次   | Frontend UI Phase 2（API 配線 · spec 合議）· round 3 月次                                                    |

**guide 同期**: `development-posture.md` §5.5 · `execution-backlog.md` · `stage1_preset_p2_lane_closure_20260620.md` §5

## 7. 追記 — P3 shadow 観測 round 3（2026-06-20）

| 項目 | 内容                                                                                                         |
| ---- | ------------------------------------------------------------------------------------------------------------ |
| 実行 | `uv run task analysis:stage1-preset-p3-trial-observation -- --round 3`                                       |
| 結果 | **CONTINUE_OBSERVATION** — 再現 PASS · 参考帯 PASS · 本番 TOML 変更なし                                      |
| 正本 | [`stage1_preset_trial_observation_20260620_round3.md`](./stage1_preset_trial_observation_20260620_round3.md) |
| 次   | round 4 月次                                                                                                 |

**guide 同期**: `development-posture.md` §5.5 · `execution-backlog.md` · `stage1_preset_p2_lane_closure_20260620.md` §5

## 8. 追記 — P3 shadow 観測 round 4（2026-06-20）

| 項目 | 内容                                                                                                         |
| ---- | ------------------------------------------------------------------------------------------------------------ |
| 実行 | `uv run task analysis:stage1-preset-p3-trial-observation -- --round 4`                                       |
| 結果 | **CONTINUE_OBSERVATION** — 再現 PASS · 参考帯 PASS · 本番 TOML 変更なし                                      |
| 正本 | [`stage1_preset_trial_observation_20260620_round4.md`](./stage1_preset_trial_observation_20260620_round4.md) |
| 次   | round 5 月次                                                                                                 |

**guide 同期**: `development-posture.md` §5.5 · `execution-backlog.md` · `stage1_preset_p2_lane_closure_20260620.md` §5

## 9. 追記 — P3 shadow 観測 round 5（2026-06-20）

| 項目 | 内容                                                                                                         |
| ---- | ------------------------------------------------------------------------------------------------------------ |
| 実行 | `uv run task analysis:stage1-preset-p3-trial-observation -- --round 5`                                       |
| 結果 | **CONTINUE_OBSERVATION** — 再現 PASS · 参考帯 PASS · 本番 TOML 変更なし                                      |
| 正本 | [`stage1_preset_trial_observation_20260620_round5.md`](./stage1_preset_trial_observation_20260620_round5.md) |
| 次   | round 6 月次                                                                                                 |

**guide 同期**: `development-posture.md` §5.5 · `execution-backlog.md` · `stage1_preset_p2_lane_closure_20260620.md` §5

## 5. evidence 遡及改訂

**実施しない**。PSY-V1 実行記録は当時の履歴として残す。
