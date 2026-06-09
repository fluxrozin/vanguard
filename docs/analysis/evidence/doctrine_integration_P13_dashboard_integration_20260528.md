# Doctrine Integration P13 — 思想整合 UI ダッシュボード統合 — 2026-05-28

## 概要

2026-05-27 に追加した P13 専用画面（`/pro/doctrine`・`/dev/pro/doctrine`・`V2ProDoctrineView`）を廃止し、`V2DoctrineAlignmentPanel` を **運用ダッシュボード**（`/pro`）および **Dev 統合ダッシュボード**（`/dev/pro`「今週の運用」タブ）へ統合した。Zone 配分・signed KL 6 マスは Pro でも表示する方針である。

**仕様正本**: [`webui-guide.md`](../../spec/webui-guide.md) §9.12.7

## 1. 変更サマリ

| 項目               | 変更前（〜2026-05-27）                     | 変更後（2026-05-28）                                                                     |
| ------------------ | ------------------------------------------ | ---------------------------------------------------------------------------------------- |
| Pro ナビ           | ダッシュボード / レース一覧 / **Doctrine** | ダッシュボード / レース一覧のみ                                                          |
| Pro 表示面         | `/pro/doctrine` 専用ページ                 | `/pro#doctrine-alignment`（`V2ProDashboardView` 内）                                     |
| Dev 表示面         | `/dev/pro/doctrine` 専用ページ             | `/dev/pro?section=weekly#doctrine-alignment`（`V2ProPerformanceDashboardView` 週次タブ） |
| 削除コンポーネント | `V2ProDoctrineView`                        | —（リダイレクト用 `page.tsx` のみ残す）                                                  |
| パネル             | `V2DoctrineAlignmentPanel`                 | 同上 + `embedded` プロップ（親画面との重複抑制）                                         |

## 2. 表示内容（Plan §5.13）

`GET /api/monitoring/weekly/latest` の `doctrine_alignment` ブロックを `parseDoctrineAlignmentFromLatest` で読み取る。

| カード / 領域        | 主な項目                                                                |
| -------------------- | ----------------------------------------------------------------------- |
| 思想整合（週次監視） | 的中率・平均払戻倍率・school 分類・doctrine α・**Zone 配分**・anchor 内 |
| signed KL 6 マス     | Cell A± / B± / C± 件数（観測専用）                                      |
| 戦術切替（embedded） | 週内切替回数・切替レビュー要否                                          |
| 週次損失分類         | SYSTEM / OVERRIDE / DISCIPLINE / EXTERNAL（データがある週のみ）         |

**規律**: Plan §5.13.2 — 監視専用。出力に応じた自動配分変更はしない。

**§9.3 との関係**: 性能タブの回収率生値非表示は不変。思想整合は週次運用監視の一部として Zone / signed KL を Pro でも開示する（verdict ラベルは引き続き `V2HitRateContextCard` が担う）。

## 3. 主要ファイル

| 領域       | パス                                                                                  |
| ---------- | ------------------------------------------------------------------------------------- |
| パネル     | `frontend/src/components/v2/v2-doctrine-alignment-panel.tsx`                          |
| パーサ     | `frontend/src/lib/v2-doctrine-alignment.ts`                                           |
| Pro 統合   | `frontend/src/components/v2/v2-pro-dashboard-view.tsx`                                |
| Dev 統合   | `frontend/src/components/v2/v2-pro-performance-dashboard-view.tsx`                    |
| 文言       | `frontend/src/constants/dashboard-ui-labels.ts`（`doctrineAlignmentTitle` 等）        |
| 旧 URL     | `frontend/src/app/(operator)/pro/doctrine/page.tsx`（→ `/pro#doctrine-alignment`）    |
| 旧 URL Dev | `frontend/src/app/(dev)/dev/pro/doctrine/page.tsx`（→ `/dev/pro?section=weekly#...`） |
| ナビ       | `frontend/src/components/v2/v2-nav.tsx` · `frontend/src/components/v2/dev-nav.tsx`    |

## 4. 品質ゲート

```bash
uv run task quality:frontend
```

2026-05-28 実行 — **PASS**

## 5. 関連証跡（時系列）

| 日付       | 証跡                                                                                          | 内容                           |
| ---------- | --------------------------------------------------------------------------------------------- | ------------------------------ |
| 2026-05-25 | [P13 着手](./doctrine_integration_P13_20260525.md)                                            | 週次 `doctrine_alignment` 生成 |
| 2026-05-26 | [層 B 2 週](./doctrine_integration_P13_layer_b_streak_20260526.md)                            | w19–w20 連続出力               |
| 2026-05-27 | [tactic_switch 監視](./doctrine_integration_P13_tactic_switch_review_20260527.md)             | §10 #21 案 C                   |
| 2026-05-27 | （checklist）専用画面 `/pro/doctrine` 追加                                                    | **本追補で統合・廃止**         |
| 2026-05-28 | [性能ダッシュボード](./doctrine_integration_P17_performance_dashboard_impl_20260528.md) §追補 | Dev `/dev/pro` 統合との整合    |
| 2026-05-28 | 本証跡                                                                                        | P13 UI ダッシュボード統合      |

## 6. ドキュメント同期

- [`webui-guide.md`](../../spec/webui-guide.md) §9.1 / §9.11.3 / §9.12.7
- [`performance-dashboard-design.md`](../../spec/performance-dashboard-design.md) 冒頭追補
- [`doctrine-integration-plan.md`](../../history/plans/doctrine-integration/doctrine-integration-plan.md) §5.13.4
- [`doctrine-integration-checklist.md`](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) P13 UI 行
- [`execution-backlog.md`](../../guide/execution-backlog.md) 層 B follow-up 行
