# P17 旧週次モニタリング — Dev ダッシュボード統合証跡

**日付**: 2026-05-28  
**スコープ**: `/legacy/monitoring` の必須 UI を Dev `/dev/pro` 週次タブへ統合

## 1. 背景

- 旧 UI `frontend/src/app/legacy/monitoring/page.tsx` は CG-1・推奨アクション 5 週・ローリング・券種別を表示していた。
- Dev 性能ダッシュボード（`V2ProPerformanceDashboardView`）の週次タブにはローリング・券種別・traceability 等は既にあったが、**CG-1 今週増分**と**推奨 5 週テーブル**が不足していた（直近 1 週の短文のみ）。

## 2. 統合方針

| 観点                 | 決定                                                         |
| -------------------- | ------------------------------------------------------------ |
| 正本                 | Dev **`/dev/pro`** · `?section=weekly`（「今週の運用」タブ） |
| `/pro`               | 簡易運用サマリのまま（5 週表は Dev のみ）                    |
| `/legacy/monitoring` | 削除しない。共有カードを再利用する参照用                     |
| 二重配置             | Pro 週次タブと同内容の全面コピーは行わない（§9.12.2）        |

## 3. 実装サマリ

| 旧 monitoring          | 新配置                        | コンポーネント / ヘルパ                                                   |
| ---------------------- | ----------------------------- | ------------------------------------------------------------------------- |
| CG-1 達成度 + 今週増分 | `V2DevDashboardOpsSection` 内 | `V2Cg1ProgressDetailCard` · `parseCg1WeeklyIncrement`                     |
| 推奨アクション 5 週    | 同上                          | `V2WeeklyRecentActionsCard` · `fetchWeeklyRecentActions()` の `rows` 全件 |
| ローリング / 券種別    | 週次タブ後段（既存）          | `V2RollingStabilityCard` · `V2BetTypeMetricsCard`                         |

**新規ファイル**:

- `frontend/src/lib/v2-weekly-monitoring-display.ts`
- `frontend/src/components/v2/v2-cg1-progress-detail-card.tsx`
- `frontend/src/components/v2/v2-weekly-recent-actions-card.tsx`

**更新**:

- `v2-dev-dashboard-ops-section.tsx` — `latest` + `recentActions[]`
- `v2-pro-performance-dashboard-view.tsx` — `recentActions` 状態
- `legacy/monitoring/page.tsx` — 上記カードへリファクタ
- `constants/dashboard-ui-labels.ts` — `cg1DetailTitle` / `recentActionsTitle` 等

## 4. 文書正本

- [`webui-guide.md`](../../spec/webui-guide.md) §9.12.8
- [`performance-dashboard-design.md`](../../spec/performance-dashboard-design.md) §12.3
- [`api-and-data-contract.md`](../../spec/api-and-data-contract.md) §4.12（`recent-actions` / `latest`）
- [`results-history.md`](../../history/results-history.md) §6.23

## 5. 品質ゲート

- `uv run task quality:frontend` — PASS（2026-05-28）
