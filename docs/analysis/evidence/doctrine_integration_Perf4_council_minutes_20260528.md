# Doctrine Integration Perf-4 — 四半期合議議事録 — 2026-05-28

## 1. 開催概要

| 項目     | 内容                                                                  |
| -------- | --------------------------------------------------------------------- |
| 日時     | 2026-05-28                                                            |
| 形式     | 第1ラウンド投票 + 第2ラウンドデフォルト可決                           |
| 準備資料 | [council pack](./doctrine_integration_Perf4_council_pack_20260528.md) |
| 出席     | 運用責任者・モデル責任者・思想責任者（合議可決）                      |

---

## 2. 可決事項

| ID                | 論点                                                                       | 可決 |
| ----------------- | -------------------------------------------------------------------------- | ---- |
| **PERF-SCOPE**    | **案 B** — Perf-4 一括（条件別 + グラフ + 解釈 + モデル性能）              | ✅   |
| **PERF-PRIORITY** | 最優先 **モデル性能タブ**（AUC / キャリブレーション）                      | ✅   |
| **PERF-PRO**      | **要約拡張** — verdict + comment + 「強い条件」1 行ラベル（生 ROI 非開示） | ✅   |

---

## 3. 第2ラウンド — 詳細パラメータ可決

異論なしのため推奨デフォルトをそのまま可決する。

| 論点            | 可決                                  |
| --------------- | ------------------------------------- |
| OOF 窓          | `2023_2024` + `2024_2025` 両窓        |
| 条件別第1波     | オッズ帯 + zone + 券種                |
| 競馬場×距離     | **Perf-5** に延期                     |
| グラフ          | Dev のみ / CSS+SVG（Recharts 不導入） |
| 条件別最小 n    | 30 bets                               |
| 4 プリセット BT | スコープ外                            |
| Pro→Dev 導線    | 禁止維持（§9.11.4）                   |

---

## 4. 実装方針

### 4.1 バックエンド

- 新規 `performance_dashboard_perf4.py` — OOF モデル指標・条件別・リスク・グラフ系列
- `performance_dashboard_builder.py` — JSON 新フィールド配線 + `pro_summary.strong_condition_label`

### 4.2 フロントエンド

- Dev `/dev/pro/performance` — タブ **「モデル性能」** 追加
- Forward Ops タブ — 条件別表・リスク・グラフ（Dev）
- Pro `/pro` — `V2PerformanceProSummaryCard` に強い条件 1 行のみ追加

### 4.3 品質ゲート

- `uv run task quality:backend` + `quality:frontend`
- `uv run task analysis:build-performance-dashboard` 再生成

---

## 5. 正本反映（実装完了後）

| 正本                                | 反映内容                          |
| ----------------------------------- | --------------------------------- |
| `webui-guide.md` §9.12              | Status → Implemented（Perf-1〜4） |
| `performance-dashboard-design.md`   | Status 更新                       |
| `doctrine-integration-checklist.md` | Perf-4 行 ✅                      |
| `execution-backlog.md`              | Perf-4 完了記載                   |

---

## 6. 次アクション

- [x] 合議証跡（pack / minutes / ballot）
- [x] 実装 + [impl 証跡](./doctrine_integration_Perf4_impl_20260528.md)
- [x] Perf-5 候補（競馬場×距離）を execution-backlog に記載

---

## 7. 関連リンク

- [投票記録](./doctrine_integration_Perf4_council_ballot_20260528.md)
- [実装証跡](./doctrine_integration_Perf4_impl_20260528.md)
