# TacticalPolicy 反映後 — プリセット MILP BT 証跡更新 — 2026-05-28

> **2026-05-30 追補**: 層 O 正本 artifact は v2 再 BT で更新済み。最新証跡: [`tactic_preset_redesign_oof_20260530.md`](./tactic_preset_redesign_oof_20260530.md)（per-tactic `selector_mode` · Kelly クランプ · Gate 2 条件付き GO）。

## 目的

`TacticalPolicy`（③ 券種マトリクス・目的関数）反映後の **4 戦術 OOF 比較**と **UI-19 連敗参照**を、正本 artifact に再計算してダッシュボードへ載せる。

## 実行コマンド

```bash
uv run task analysis:build-preset-backtest-milp
uv run task analysis:build-performance-dashboard
```

- 決済: 既存 `artifacts/monitoring/preset_backtest_milp_settlement/*.csv` を再利用（DB 再 export なし）
- OOF: `artifacts/baseline/oof_predictions_2023_2024.csv` / `2024_2025.csv`
- パラメータ: `artifacts/portfolio_opt/best_portfolio_config.toml`

## 出力 artifact

| ファイル                                          | `generated_at` (UTC)                                                        |
| ------------------------------------------------- | --------------------------------------------------------------------------- |
| `artifacts/monitoring/preset_backtest_milp.json`  | 2026-05-28T08:36:32                                                         |
| `artifacts/monitoring/performance_dashboard.json` | 2026-05-28T08:36:43（BT メタ・`presets`・`preset_streak_reference` を同期） |

## Before → After（② のみ時代 ≈ 同日朝の BT vs TacticalPolicy ③ 込み）

| 戦術 | n_bets (前→後)  | ROI (前→後)       | max_losing_streak_bets (前→後) |
| ---- | --------------- | ----------------- | ------------------------------ |
| 標準 | 5393 → 5393     | 0.822 → 0.822     | 157 → 157                      |
| 保守 | 3005 → **293**  | 0.904 → **1.180** | 132 → **103**                  |
| 分散 | 5879 → **1218** | 0.855 → **0.699** | 171 → **120**                  |
| 積極 | 5996 → **4921** | 0.818 → **0.858** | 120 → **125**                  |

標準は週次 TOML 経路のため **③ 非適用**で数値不変である。保守・分散・積極は **券種 ✗ の MILP 除外**により購入点数が大きく減少し、ROI・DD・連敗も再計算された。

## 本番運用行（変更なし）

`performance_dashboard.json` の `forward_ops`（`mvp_weekly` 集計）は **TacticalPolicy の対象外**のため、本番運用（`n_bets=1668`, `roi≈0.830`）は前回再生成と同一である。

## UI 反映

- API: `GET /api/monitoring/performance` → `artifacts/monitoring/performance_dashboard.json`
- 運用成績タブ: **4 プリセット比較**・**連敗参照**が上表の値に更新。本番運用サマリ・収支グラフは `mvp_weekly` 依存のまま。

## 関連

- [TacticalPolicy 実装](./doctrine_integration_tactical_policy_impl_20260528.md)
- `methodology-and-metrics.md` — 正本 artifact パス
