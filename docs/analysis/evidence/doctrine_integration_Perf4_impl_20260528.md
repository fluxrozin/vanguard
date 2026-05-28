# P17 性能ダッシュボード — Perf-4 実装完了証跡

**日付**: 2026-05-28  
**スコープ**: 四半期合議可決 — [pack](./doctrine_integration_Perf4_council_pack_20260528.md) / [minutes](./doctrine_integration_Perf4_council_minutes_20260528.md) / [ballot](./doctrine_integration_Perf4_council_ballot_20260528.md)

## 1. 可決サマリ

| ID            | 可決                                                      |
| ------------- | --------------------------------------------------------- |
| PERF-SCOPE    | 案 B — Perf-4 一括（条件別 + グラフ + 解釈 + モデル性能） |
| PERF-PRIORITY | モデル性能タブ最優先                                      |
| PERF-PRO      | verdict + comment + 強い条件 1 行（生 ROI 非開示）        |

## 2. 実装サマリ

| 領域            | パス                                                     | 内容                                                     |
| --------------- | -------------------------------------------------------- | -------------------------------------------------------- |
| Perf-4 ロジック | `src/vanguard/analysis/performance_dashboard_perf4.py`   | OOF モデル指標・条件別・リスク・グラフ系列               |
| Builder 統合    | `src/vanguard/analysis/performance_dashboard_builder.py` | JSON 新フィールド + `pro_summary.strong_condition_label` |
| Dev UI タブ     | `v2-pro-performance-dashboard-view.tsx`                  | **モデル性能** タブ追加                                  |
| Dev カード      | `v2-performance-perf4-cards.tsx`                         | モデル / 条件別 / リスク / グラフ / 解釈                 |
| Pro 要約        | `v2-performance-pro-summary-card.tsx`                    | `strongConditionLabel` 1 行                              |
| パーサ          | `v2-performance-dashboard.ts`                            | Perf-4 型・パーサ拡張                                    |
| テスト          | `test_performance_dashboard_perf4.py` 他                 | 7 + 既存 builder/pro_summary                             |

## 3. JSON 新フィールド

| フィールド                           | 内容                                               |
| ------------------------------------ | -------------------------------------------------- |
| `model_performance`                  | OOF 窓別 AUC / Log Loss / Brier / calibration_bins |
| `conditional_analysis`               | オッズ帯・zone・券種（min n=30）                   |
| `risk_analysis`                      | 連敗日数・高配当依存・Profit Factor                |
| `forward_ops_charts`                 | cumulative_equity / monthly_profit                 |
| `interpretation`                     | model / conditional / risk 解釈文                  |
| `pro_summary.strong_condition_label` | Pro 用 1 行（ROI 数値なし）                        |

## 4. Dev UI タブ構成（Perf-4 後）

1. 週次運用
2. Forward Ops — 条件別・リスク・グラフ・解釈を追加
3. **モデル性能** — OOF AUC / キャリブレーション（Dev のみ §9.3）
4. 順位・ベースライン
5. 監査

## 5. 再生成結果（2026-05-28）

```bash
uv run task analysis:build-performance-dashboard
```

- **1668 bets / 742 races / 48 正規週**
- OOF 窓: `2023_2024` + `2024_2025`
- `pro_summary.overall_verdict = caution`

## 6. 品質ゲート

- `uv run task quality:backend` — **979 passed**
- `uv run task quality:frontend` — PASS

## 7. スコープ外（Perf-5 候補）

- 競馬場×距離多軸
- 4 プリセット BT 比較
- Recharts 導入
- Pro → Dev 導線（§9.11.4 禁止維持）
