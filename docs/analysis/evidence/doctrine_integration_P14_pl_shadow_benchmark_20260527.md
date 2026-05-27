# Doctrine Integration P14 — PL Shadow ベンチマーク — 2026-05-27

## 概要

`joint_distribution_mode="plackett_luce"` の層 B ベンチマークを再計測した。**per-race MC キャッシュ**（`PlackettLuceMcCache`）導入後、計算時間制約（≤ 現行 × 1.3）を **PASS** した。

## 実行

```bash
uv run task analysis:p14-pl-shadow-benchmark
```

スクリプト: `scripts/run_p14_pl_shadow_benchmark.py`  
成果物: `artifacts/portfolio_sim_shadow/P14_pl_benchmark_20260527/p14_pl_shadow_benchmark.json`

## 最適化

- `src/vanguard/analysis/plackett_luce.py`: レース単位で ranking MC を1回生成し trio/trifecta 確率を数える `PlackettLuceMcCache`
- `portfolio_simulator._build_trio_trifecta_candidates`: 組合せごとの独立 MC 呼び出しをキャッシュ参照に置換

## 条件

| 項目                 | 値   |
| -------------------- | ---- |
| 合成レース数         | 120  |
| 出走頭数/レース      | 16   |
| MC サンプル          | 1000 |
| topk (trio/trifecta) | 6    |

## 結果（2026-05-27 再計測）

| 指標             | independent | plackett_luce | 判定              |
| ---------------- | ----------- | ------------- | ----------------- |
| 経過時間 (秒)    | 2.02        | 1.83          | —                 |
| 時間比 PL/indep  | —           | **0.91×**     | **PASS**（≤1.3×） |
| trio 平均 EV     | -0.618      | -0.842        | PL 側がより保守的 |
| trifecta 平均 EV | -0.604      | -0.945        | PL 側がより保守的 |

## 前回 vs 今回

| 版   | 時間比 | 原因                                          |
| ---- | ------ | --------------------------------------------- |
| 初回 | 178.4× | 組合せごとに MC 独立実行                      |
| 今回 | 0.91×  | per-race キャッシュ（1レース1×MC + 集計のみ） |

## 所見

- **時間制約は解消**。本番 GO 判定は EV 改善・Gate 4 合議が別途必要（現行は `independent` 既定維持）。
- PL 確率は independent より保守的（trio/trifecta 平均 EV がより負）。採用時は校正・閾値の再調整が必要。

## 参照

- [PL connect](./doctrine_integration_P14_portfolio_pl_connect_20260527.md)
- Plan §5.14 / runbook §14.4
