# Doctrine Integration P14 — plackett_luce.py 抽出 — 2026-05-27

## 概要

層 B 条件付き GO に従い、`prediction_service` 内の Plackett-Luce サンプラを共有モジュールへ抽出した。API 挙動は単体テストで permutation・重み優先・空重みを検証した。

## 変更

| 項目     | 内容                                                                                                 |
| -------- | ---------------------------------------------------------------------------------------------------- |
| 新規     | `src/vanguard/analysis/plackett_luce.py` — `sample_plackett_luce_ranking()`                          |
| 新規     | `tests/unit/analysis/test_plackett_luce.py`                                                          |
| 差し替え | `prediction_service.py` → `from vanguard.analysis.plackett_luce import sample_plackett_luce_ranking` |
| 削除     | `prediction_service._sample_plackett_luce_ranking`（ローカル関数）                                   |

## テスト

```bash
uv run pytest tests/unit/analysis/test_plackett_luce.py -q
```

## 未完了（本番 Shadow / Portfolio）

- [ ] `portfolio_simulator` の `joint_distribution_mode="plackett_luce"`
- [ ] Gate 4 前提の計算時間 ≤ 現行×1.3 計測
- [ ] 三連単・三連複 EV 改善 evidence

## checklist 連動

- Phase 1 抽出 PR: **完了**（層 B）
- P14 本番 Shadow GO: Gate 4 / P5 Stage 2 以降

## 参照

- [readiness](./doctrine_integration_P14_readiness_20260527.md)
- Plan §5.14 / runbook §14
