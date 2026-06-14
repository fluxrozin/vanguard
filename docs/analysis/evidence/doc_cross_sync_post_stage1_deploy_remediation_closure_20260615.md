# ドキュメント横断同期 — Stage1 deploy 是正レーン探索完走後 — 2026-06-15

- generated_at: `2026-06-15`
- scope: Stage1 deploy 是正探索レーン完走 · shadow pilot 継続 · 横断 doc 同期

## 1. 同期の背景

2026-06-15 時点で **Stage1 deploy 是正レーン（探索）** が完走した。PG-6 合議可決 · shadow manifest · pilot 初回観測 round 1 まで完了。**本番 TOML 自動反映は行わない**。

探索は **exploration_lane_closed**。pilot 観測は **継続** である。

## 2. 実装・合議の確定事項（正本に載せる内容）

| 領域                     | 状態                                                         | 正本 evidence                                                                                                |
| ------------------------ | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------ |
| Stage1 deploy 探索レーン | **exploration_lane_closed** · pilot **continue_observation** | [`stage1_deploy_remediation_lane_closure_20260615.md`](./stage1_deploy_remediation_lane_closure_20260615.md) |
| PG-6 shadow pilot        | **approved_tier_c_pilot** · manifest export 済               | [`stage1_deploy_pg6_council_minutes_20260615.md`](./stage1_deploy_pg6_council_minutes_20260615.md)           |
| pilot 初回観測           | **round 1 PASS** · CONTINUE_OBSERVATION                      | [`stage1_deploy_shadow_pilot_observation_20260615.md`](./stage1_deploy_shadow_pilot_observation_20260615.md) |
| 別券種正本               | PG-7 **#17** 維持 · #45 未改善                               | `defensive_decouple_pg7_hard_gcorr_t45_full_window.json`                                                     |

## 3. 更新した正本（本バッチ）

| レイヤ    | ファイル                                          | 主な変更                                |
| --------- | ------------------------------------------------- | --------------------------------------- |
| guide     | `development-posture.md`                          | §5 · §5.1 Stage1 deploy 探索完走        |
| guide     | `strategy-and-roadmap.md`                         | Stage1 deploy pilot 行追加              |
| guide     | `execution-backlog.md`                            | 探索完走 · pilot 観測 R1 · 次アクション |
| guide     | `docs/README.md`                                  | 横断同期リンク · 探索完走               |
| overview  | `10-safety-limits-and-roadmap.md`                 | §5.5 Stage1 deploy 探索完走表           |
| docs/plan | `README.md`                                       | 是正計画 closed 追記                    |
| plans     | `stage1_deploy_remediation_next_plan_20260614.md` | v5.15 探索完走                          |
| evidence  | 本書                                              | 横断同期記録                            |

**意図的に §6 追記なし**: 開発レーン完走 · 本番未反映（[`docs-sync.md`](../../guide/docs-sync.md) §2「開発レーン実装バッチ」）。

## 4. 次アクション（探索完走後）

| 優先 | 内容                          | 正本 / トリガ                                                                                                |
| ---- | ----------------------------- | ------------------------------------------------------------------------------------------------------------ |
| 継続 | shadow pilot 観測（月次目安） | [`stage1_deploy_shadow_pilot_observation_20260615.md`](./stage1_deploy_shadow_pilot_observation_20260615.md) |
| 任意 | PG-5 封印窓 · DSR/PBSR        | Tier 昇格検討時                                                                                              |
| 任意 | 本番 TOML 手動反映            | 合議可決後のみ · 自動反映禁止                                                                                |
| 常時 | 品質サイクル                  | コード編集時                                                                                                 |
| 保留 | 本番運用 · Gate · Release B   | **本番再開合議まで**                                                                                         |

## 5. evidence 遡及改訂

**実施しない**。過去 evidence は当時の履歴として残す。
