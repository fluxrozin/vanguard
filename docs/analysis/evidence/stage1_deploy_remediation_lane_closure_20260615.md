# Stage1 deploy 是正レーン — 探索完走 · pilot 継続クローズ

## 要点

- **目的**: FPA006〜014 · PG-1〜9 探索レーンを横断で閉じ、pilot 観測フェーズへ移行する。
- **結論**: status = **exploration_lane_closed** · pilot = **continue_observation**。
- **本番 TOML 自動反映**: **禁止**（合議可決後の手動のみ）。

## 1. 最終 pilot ラインアップ

| UI 表示    | key         | Tier | 状態          |
| ---------- | ----------- | ---- | ------------- |
| 標準(堅実) | `standard`  | C    | shadow pilot  |
| 利益最大   | `focus`     | C    | shadow pilot  |
| 別券種     | `defensive` | 参照 | PG-7 #17 維持 |

正本 manifest: `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json`

## 2. 探索レーン完了チェック

| 項目                      | 状態     |
| ------------------------- | -------- |
| PG-6 合議可決             | **PASS** |
| shadow manifest export    | **PASS** |
| PG-7 #45 全窓（#17 維持） | **PASS** |
| pilot 初回観測 round 1    | **PASS** |
| production_toml_unchanged | **PASS** |

## 3. 探索打ち止め（後回し固定）

| 項目               | 理由                                   |
| ------------------ | -------------------------------------- |
| WF 全 fold 再学習  | FPA011 悪化 · 45h · pilot 結果待ち     |
| PG-7 #45 以降探索  | #17 が G-CORR/G-BAND 正本 · #45 未改善 |
| 枠別 isotonic 校正 | 3 枠共通 v3 校正で十分 · 優先度低      |
| 本番 TOML 自動反映 | ops-safety · 合議可決後の手動のみ      |

## 4. 証拠チェーン

| 段階          | 正本                                                                                                                                       |
| ------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| 是正計画      | [`stage1_deploy_remediation_next_plan_20260614.md`](../plans/stage1_deploy_remediation_next_plan_20260614.md)                              |
| PG-6 合議     | [`stage1_deploy_pg6_council_minutes_20260615.md`](./stage1_deploy_pg6_council_minutes_20260615.md)                                         |
| pilot 観測 R1 | [`stage1_deploy_shadow_pilot_observation_20260615.md`](./stage1_deploy_shadow_pilot_observation_20260615.md)                               |
| 横断 doc 同期 | [`doc_cross_sync_post_stage1_deploy_remediation_closure_20260615.md`](./doc_cross_sync_post_stage1_deploy_remediation_closure_20260615.md) |
