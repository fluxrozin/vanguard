# Doctrine Integration P13 — §10 #21 案 C 監視 — 2026-05-27

## 概要

Plan §10 #21 案 C「同一日 3 種以上の tactic 切替を四半期合議レビュー対象」とする監視を `doctrine_alignment` 週次ブロックに追加した。

## 実装

| フィールド                      | 内容                                           |
| ------------------------------- | ---------------------------------------------- |
| `tactic_distinct_per_day_max`   | 週内の同一日 distinct `pro_race_tactic` 最大数 |
| `tactic_switch_review_required` | 上記 ≥ 3 で `true`                             |

関数: `compute_tactic_distinct_per_day_max` / `compute_tactic_switch_review_required`

## 検証

```bash
uv run pytest tests/unit/analysis/test_doctrine_alignment.py -q -k "TacticSwitchReview"
```

## 運用

- `mvp_weekly` JSON の `doctrine_alignment` ブロックに自動出力（`build_doctrine_alignment_block`）
- `tactic_switch_review_required=true` の週は四半期合議アジェンダに載せる（監視のみ・配分自動変更なし）

## 参照

- Plan §5.13 / §10 #21
- [doctrine_alignment.py](../../src/vanguard/analysis/doctrine_alignment.py)

## 追補（2026-05-28）

`tactic_switch_count` / `tactic_switch_review_required` は思想整合パネル「戦術切替（週内）」に表示する（`/pro#doctrine-alignment`）— [dashboard integration](./doctrine_integration_P13_dashboard_integration_20260528.md)
