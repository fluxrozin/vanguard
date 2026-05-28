# P17 性能ダッシュボード — Perf-1〜3 実装完了証跡

**日付**: 2026-05-28  
**スコープ**: 設計正本 [`performance-dashboard-design.md`](../../spec/performance-dashboard-design.md) §15.1 MVP · [`webui-guide.md`](../../spec/webui-guide.md) §9.12

## 1. 実装サマリ

| 段階   | 内容                                                                               | 状態                                                                            |
| ------ | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Perf-0 | 設計正本 + §9.12 起票                                                              | ✅                                                                              |
| Perf-1 | Dev `/dev/pro` 週次タブ — traceability・券種別・ローリング 8 週（既存 weekly API） | ✅（`/dev/pro/performance` は 301 互換）                                        |
| Perf-2 | `performance_dashboard.json` + `GET /api/monitoring/performance` + Dev 4 タブ UI   | ✅                                                                              |
| Perf-3 | Pro ホーム `/pro` 要約カード（`pro_summary` verdict のみ・生値非表示 §9.3）        | ✅                                                                              |
| Perf-4 | 条件別分析・グラフ・解釈・モデル性能（§15.2）                                      | ✅ [impl](./doctrine_integration_Perf4_impl_20260528.md)（2026-05-28 合議可決） |

## 2. 主要ファイル

| 領域         | パス                                                                                                                                                                                                              |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dev 画面     | `frontend/src/app/(dev)/dev/pro/page.tsx`（統合ダッシュボード）                                                                                                                                                   |
| 旧 URL       | `frontend/src/app/(dev)/dev/pro/performance/page.tsx`（301）                                                                                                                                                      |
| P13 パネル   | `frontend/src/components/v2/v2-doctrine-alignment-panel.tsx`                                                                                                                                                      |
| 共有 View    | `frontend/src/components/v2/v2-pro-performance-dashboard-view.tsx`                                                                                                                                                |
| 週次運用監視 | `v2-dev-dashboard-ops-section.tsx` · `v2-cg1-progress-detail-card.tsx` · `v2-weekly-recent-actions-card.tsx` · [legacy monitoring 統合](./doctrine_integration_P17_legacy_monitoring_dev_integration_20260528.md) |
| Pro 要約     | `frontend/src/components/v2/v2-performance-pro-summary-card.tsx`                                                                                                                                                  |
| Pro ホーム   | `frontend/src/components/v2/v2-pro-dashboard-view.tsx`                                                                                                                                                            |
| パーサ       | `frontend/src/lib/v2-performance-dashboard.ts`                                                                                                                                                                    |
| ラベル       | `frontend/src/constants/performance-summary-labels.ts`                                                                                                                                                            |
| API          | `src/vanguard/api/routes/monitoring.py` — `GET .../performance`                                                                                                                                                   |
| 生成         | `src/vanguard/analysis/performance_dashboard_builder.py`                                                                                                                                                          |
| CLI          | `uv run task analysis:build-performance-dashboard`                                                                                                                                                                |

## 3. Dev UI タブ構成（設計 §12 相当）

**2026-05-28 追補**: Dev の正本ルートは **`/dev/pro`**（旧 `/dev/pro/performance` は 301）。「週次運用」タブに **P13 思想整合**（`V2DoctrineAlignmentPanel`・`#doctrine-alignment`）を統合 — [P13 dashboard integration](./doctrine_integration_P13_dashboard_integration_20260528.md) · [`webui-guide.md`](../../spec/webui-guide.md) §9.12.7

1. **週次運用** — **CG-1 KPI・詳細・推奨 5 週表**（旧 `/legacy/monitoring` 統合 · §9.12.8）/ traceability / hit_rate_context / auto-halt / **思想整合（Zone・signed KL）** / 券種別 / ローリング 8 週 / `DevInternalMetricsPanel`
2. **Forward Ops** — 検証期間・プリセット別成績・券種別横断・条件別・リスク・グラフ
3. **モデル性能** — OOF AUC / Log Loss / キャリブレーション（Perf-4）
4. **順位・ベースライン** — 予測順位別・人気順比較（MVP §15.1）
5. **監査** — バックテスト条件・読込ファイルパス（Dev のみ生 JSON 可）

## 4. Pro / Dev 開示差（§9.12.2）

- `/pro`: `V2PerformanceProSummaryCard` の verdict ラベル + **強い条件 1 行**（回収率・AUC 生値なし）+ **`#doctrine-alignment`**（P13 Zone・signed KL 等）
- `/dev/pro`: `showExpandedMetrics=true` で券種別収支列・生 JSON パネル・思想整合フル（規律カード含む）
- ~~`/dev/pro/performance`~~: **301** → `/dev/pro`（2026-05-28 以前の記述は本追補で置換）

## 5. 品質ゲート

- `uv run task quality:frontend` — PASS（2026-05-28）
- `frontend` production build — `/dev/pro` 統合ダッシュボード + P13 `#doctrine-alignment`
- `uv run pytest tests/unit/analysis/test_performance_dashboard_builder.py tests/unit/analysis/test_performance_pro_summary.py tests/unit/test_monitoring_api.py` — 9 passed

## 6. 運用手順

```bash
# Forward Ops 集計 JSON 生成（Perf-2）
uv run task analysis:build-performance-dashboard

# 週次パイプライン（Perf-1 週次タブ + 完了時に上記 JSON を自動再生成）
uv run task analysis:run-weekly-pipeline -- --week-label YYYYwWW ...
```

`performance_dashboard.json` 未生成時: Dev Forward Ops / 監査タブは 404 案内を表示。Pro 要約カードは非表示または「データなし」文言。

## 7. 保守（2026-05-28）

| 項目         | 内容                                                                               |
| ------------ | ---------------------------------------------------------------------------------- |
| JSON 再生成  | **1668 bets / 742 races**（58→**48** 正規週、`fast-r*` variant 10 件除外）         |
| variant 除外 | `is_canonical_cg1_week_label` — `2026wNN` のみ集計（`-fast-r3` 等は audit に記録） |
| 週次連動     | `run_weekly_pipeline.py` 完了時に `refresh_performance_dashboard_json()`           |
| pro_summary  | `overall_verdict=caution`（再生成時点）                                            |

## 8. Perf-4（2026-05-28 完了）

- [Perf-4 impl](./doctrine_integration_Perf4_impl_20260528.md) — モデル性能タブ・条件別・リスク・グラフ・Pro 強い条件 1 行
- **Perf-5 候補**: 競馬場×距離多軸・4 プリセット BT
