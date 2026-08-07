# Phase T Release B — Live Micro Ops Review

- generated_at: **2026-08-07**
- race_date: **2026-06-08**
- bootstrap: [`phase_t_release_b_live_micro_ops_20260608.md`](./phase_t_release_b_live_micro_ops_20260608.md)

## 0. Verdict

| 項目                              | 結果                 |
| --------------------------------- | -------------------- |
| **release_b_manual_purchase_ops** | **PASS**             |
| **live_micro_ops_readiness**      | **ready**            |
| **ops_window_kind**               | `race_date_explicit` |
| **race_date**                     | `2026-06-08`         |

**要点**: 実運用後の JSONL を開催日単位で再監査した記録である。
自動投票は行わない。

## 1. 監査窓

- window events: **325**
- full log events: **3338**
- purchase_submitted (window): **1**
- log path: `var/release_b/experimental_events.20260625_083658.bak.jsonl`

## 2. ログ監査

- review verdict: **PASS**
- purchase_events (window): **3**
- event_types (window): {'rollback_triggered': 319, 'recommendation_generated': 4, 'purchase_submitted': 1, 'purchase_result': 1}

## 3. 本番設定の非変更

- portfolio TOML sha256: `afc09623e3e9b14c…`
- production_activation: **False**

## 4. 再実行

```bash
uv run task analysis:run-phase-t-release-b-live-micro-ops -- --mode review --race-date 2026-06-08
```

JSON 正本: `artifacts/monitoring/phase_t_release_b_live_micro_ops_review_20260608.json`
