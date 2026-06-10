# Phase T U レーン — U0–U2 クローズ

- generated_at: `2026-06-09T19:26:42.356596+00:00`
- backlog: [`execution-backlog.md`](../../guide/execution-backlog.md)

## 0. Verdict

| 項目                 | 結果                                          |
| -------------------- | --------------------------------------------- |
| **verdict**          | **phase_t_u_lane_complete_monitoring_active** |
| **phase_t_u_status** | **u_lane_closed**                             |
| **proceed_u_lane**   | **True**                                      |

**要点**: U0 三モデル比較から U1 保守 v1 · U2 分散 v1 まで完走した。
分散 v1 は accumulate 監視付きで運用確認フェーズへ移行する。

## 1. U0 — 三モデル比較

| 項目              | 値                                                                                                                     |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------- |
| race_count        | **4013**                                                                                                               |
| recommendation    | `v2e_standard_research_only`                                                                                           |
| next_phase (当時) | `conservative_preset_redesign`                                                                                         |
| 正本              | [`phase_t_u0_three_model_full_comparison_202501_202602.md`](./phase_t_u0_three_model_full_comparison_202501_202602.md) |

## 2. U1 — 保守 v1

| 項目              | 値                                                                                                                           |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| primary_candidate | `min_odds_wide_3_0`                                                                                                          |
| status            | **adopted_v1**                                                                                                               |
| code_applied_at   | **2026-06-10**                                                                                                               |
| 正本              | [`phase_t_u1_conservative_preset_adoption_review_20260610.md`](./phase_t_u1_conservative_preset_adoption_review_20260610.md) |

## 3. U2 — 分散 v1 · Q4 封印解除

| 項目                | 値                                                                                                                     |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| candidate           | `compound_mow_2_5_ev_0_10`                                                                                             |
| unseal_decision     | **unseal_with_monitoring**                                                                                             |
| monitoring_required | **True**                                                                                                               |
| 正本                | [`phase_t_u2_diversified_preset_unseal_review_20260610.md`](./phase_t_u2_diversified_preset_unseal_review_20260610.md) |

## 4. コード反映

| 項目               | 値                                                                              |
| ------------------ | ------------------------------------------------------------------------------- |
| conservative_v1    | `{'min_odds_wide': 3.0, 'wide_min_odds_exclude_enabled': True}`                 |
| diversified_v1     | `{'min_odds_wide': 2.5, 'wide_min_odds_exclude_enabled': True}` + wide EV +0.10 |
| Q4_SEALED_TACTICS  | `[]`                                                                            |
| diversify_unsealed | **True**                                                                        |

## 5. 分散 v1 accumulate 監視

| 項目        | 値                                                                                                                       |
| ----------- | ------------------------------------------------------------------------------------------------------------------------ |
| status      | **monitoring_registered_pending_live_data**                                                                              |
| checkpoints | **[100, 200, 300, 500]**                                                                                                 |
| 正本        | [`phase_t_u2_diversified_v1_accumulate_monitor_20260610.md`](./phase_t_u2_diversified_v1_accumulate_monitor_20260610.md) |

## 6. U3 — 残プリセット起票 (任意)

| 項目    | 値                                                                                                                   |
| ------- | -------------------------------------------------------------------------------------------------------------------- |
| status  | **shelved_on_demand**                                                                                                |
| shelved | `['aggressive', 'gamble']`                                                                                           |
| 正本    | [`phase_t_u3_remaining_preset_redesign_entry_20260610.md`](./phase_t_u3_remaining_preset_redesign_entry_20260610.md) |

## 7. Checks

- u0_complete: **True**
- u1_adopted_v1: **True**
- u2_unsealed_with_monitoring: **True**
- code_v1_applied: **True**
- accumulate_monitor_registered: **True**
- u3_entry_shelved: **True**
- production_toml_unchanged: **True**

## Next

- U0 三モデル比較 (4013 レース) 完走 → U1 保守 v1 · U2 分散 v1 へ接続した。
- U1: min_odds_wide=3.0 を adopt_with_warning でコード反映済み。
- U2: compound_mow_2_5_ev_0_10 を unseal_with_monitoring で Q4 封印解除済み。
- 分散 v1 accumulate 監視: monitoring_registered_pending_live_data。
- 標準・積極・勝負は U3 起票で shelved_on_demand。
- 本番 TOML 自動反映は対象外 (開発姿勢 2026-06-08)。

- 分散 v1: shadow/live で checkpoint 100 到達時に accumulate 評価
- U1 compound (3.0 + favorite EV penalty) は第2優先 ablation
- L1 切替時は U2 S04 / bootstrap 警告を再確認
- 積極/勝負/標準再設計は U3 reopen_triggers 満たすまで保留

JSON 正本: `artifacts/monitoring/phase_t_u_lane_closure_20260610.json`
