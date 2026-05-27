# Doctrine Integration P14 — PL Shadow ベンチマーク — 2026-05-27

## 概要

`joint_distribution_mode="plackett_luce"` の層 B ベンチマークを実施した。計算時間制約（≤ 現行 × 1.3）は **未達** である。

## 実行

```bash
uv run task analysis:p14-pl-shadow-benchmark
```

スクリプト: `scripts/run_p14_pl_shadow_benchmark.py`  
成果物: `artifacts/portfolio_sim_shadow/P14_pl_benchmark_20260527/p14_pl_shadow_benchmark.json`

## 条件

| 項目                 | 値   |
| -------------------- | ---- |
| 合成レース数         | 120  |
| 出走頭数/レース      | 16   |
| MC サンプル          | 1000 |
| topk (trio/trifecta) | 6    |

## 結果

| 指標             | independent | plackett_luce | 判定                  |
| ---------------- | ----------- | ------------- | --------------------- |
| 経過時間 (秒)    | 0.76        | 134.92        | —                     |
| 時間比 PL/indep  | —           | **178.4×**    | **FAIL**（上限 1.3×） |
| trio 平均 EV     | -0.618      | -0.842        | PL 側がより保守的     |
| trifecta 平均 EV | -0.604      | -0.945        | PL 側がより保守的     |

## 所見

- 現実装は組合せごとに MC を独立実行しており、レース単位キャッシュがないため大幅に遅い。
- **本番採用 GO 不可**。Gate 4 前に per-race MC キャッシュまたはサンプル数削減の最適化 PR が必要。
- 既定 `independent` へのロールバック方針は runbook §14.6 どおり維持。

## 参照

- [PL connect](./doctrine_integration_P14_portfolio_pl_connect_20260527.md)
- Plan §5.14 / runbook §14.4
