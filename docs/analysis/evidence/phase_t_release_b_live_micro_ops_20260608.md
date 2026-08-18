# Phase T Release B — Live Micro Manual Purchase Ops

- generated_at: **2026-08-12**
- handoff: [`phase_t_t6b_handoff_closure_20260608.md`](./phase_t_t6b_handoff_closure_20260608.md)
- readiness: [`phase_t_release_b_live_micro_experiment_readiness_20260608.md`](./phase_t_release_b_live_micro_experiment_readiness_20260608.md)

## 0. Verdict

| 項目                              | 結果                                                         |
| --------------------------------- | ------------------------------------------------------------ |
| **live_micro_ops_readiness**      | **ready**                                                    |
| **release_b_manual_purchase_ops** | **PASS**                                                     |
| **real_betting_automation**       | **False**                                                    |
| **manual_purchase_logging**       | **True**                                                     |
| **candidate**                     | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` |
| **policy**                        | `top2_per_race`                                              |

**要点**: evaluate は dry-run 固定。JRA 投票は人手。API は submitted/result の JSONL 記録のみ。

## 1. 前提ゲート

- live micro readiness: **True**
- T6-B handoff closed: **True**
- runtime active: **True**

## 2. 運用ドリル

- evaluate races: **2**
- manual purchase pairs: **1**
- log path: `var/release_b/experimental_events.jsonl`

## 3. ログ監査

- review verdict: **PASS**
- event_count: **118**
- purchase_events: **15**
- event_types: {'rollback_triggered': 58, 'recommendation_generated': 32, 'no_bet_decision': 26, 'purchase_submitted': 1, 'purchase_result': 1}

## 4. 開催日運用チェックリスト

1. `GET /api/release-b/experimental/status` で rollback / budget を確認
2. `POST /evaluate` (dry-run=true) で候補と skip 理由を確認
3. ガード OK の馬のみ JRA で人手購入
4. `POST /manual-purchase` phase=submitted を記録
5. レース後 phase=result を記録
6. 日次で JSONL 完全性・予算・rollback を確認
7. 実運用後: `uv run task analysis:run-phase-t-release-b-live-micro-ops -- --mode review --race-date YYYY-MM-DD`

## 5. 本番設定の非変更

- portfolio TOML sha256: `afc09623e3e9b14c…`
- production_activation: **False**

JSON 正本: `artifacts/monitoring/phase_t_release_b_live_micro_ops_20260608.json`
