# Web UI 実装状況一覧（2026-03-24）

## 1. 概要

`webui-guide.md` Part 3 および next-actions P3-7 に基づき、Web UI の実装状況を確認・一覧化した。

## 2. コンポーネント単位の状況

| 項目                 | ガイドの記載                               | 実装状況 | 備考                                                                                                                                                        |
| -------------------- | ------------------------------------------ | -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **DataRefreshPanel** | §15-2 新設: 最新データ取得ボタンと状態表示 | 未抽出   | 機能は `page.tsx` 内にあり。予測実行時に `refreshRaceData` を内部実行し、失敗時は `refreshError` を表示。§17-1 により「最新のデータを取得」ボタンは廃止済み |
| **PredictionPanel**  | §15-2 新設: 予測実行ボタン、進捗、結果表示 | 未抽出   | 機能は `page.tsx` 内にあり。予測ボタン・ポーリング・結果表示を実装済み                                                                                      |
| **StrategySummary**  | §15-2 新設: 購入馬券サマリー               | 未抽出   | 機能は `page.tsx` 内にあり。`strategy_summary` の `strategy_name`, `n_tickets`, `total_recommended_bet`, `source_path`, `caution_message` を表示            |

## 3. 表示項目の状況

| 項目                              | §17-2 / §19 の要件                              | 実装状況                                |
| --------------------------------- | ----------------------------------------------- | --------------------------------------- |
| `no_bet_reason_label_by_bet_type` | 券種別見送り理由                                | 実装済み                                |
| `no_bet_next_action_by_bet_type`  | 券種別次アクション                              | 実装済み                                |
| `no_bet_status_by_bet_type`       | 券種別 WARN/STOP                                | 実装済み                                |
| `reference_tickets`               | 参考候補(購入非推奨)                            | 実装済み                                |
| `data_version` / `snapshot_at`    | データ世代表示                                  | 実装済み                                |
| ワイド2頭組表示                   | `A番 馬名A - B番 馬名B`                         | 実装済み (`formatTicketSelection`)      |
| 券種日本語表示                    | 単勝/複勝/ワイド等                              | 実装済み (`getBetTypeLabel`)            |
| `strategy_summary` 主要項目       | strategy_name, n_tickets, total_recommended_bet | 実装済み                                |
| フォールバック実行の明示          | S5 で予測時の表示                               | 実装済み (`fallback_used` に基づく表示) |

## 4. 監視対象（UI 外）

§20 の監視対象は API/バックエンド側のメトリクスであり、UI には表示しない想定である。

- `no_bet_reason_distribution`
- `no_bet_reason_distribution_by_bet_type`

## 5. 実装完了判定（DoD）§21 との照合

| #   | 項目                                      | 状態     |
| --- | ----------------------------------------- | -------- |
| 1   | §14 の 5 ステップが UI 上で完走可能       | 確認済み |
| 2   | 更新失敗時フォールバック実行が機能する    | 確認済み |
| 3   | 予測結果に `data_version` が表示される    | 確認済み |
| 4   | API 契約と UI 型定義が一致する            | 確認済み |
| 5   | 主要エラー 3 種の表示                     | 確認済み |
| 6   | NO_BET 見送り表示と理由表示               | 確認済み |
| 7   | 券種別見送り理由・次アクション・WARN/STOP | 確認済み |
| 8   | 券種名が日本語で統一                      | 確認済み |
| 9   | ワイド 2 頭組表示                         | 確認済み |
| 10  | strategy_summary 表示                     | 確認済み |

## 6. 残作業（任意）

- **コンポーネント抽出**: DataRefreshPanel, PredictionPanel, StrategySummary を `page.tsx` から分離し、責務分離を明確にする。機能は実装済みのため、リファクタリングに相当する。
