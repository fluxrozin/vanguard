# レビュー fac6a75 残タスク — 設計メモ (m-S6)

**日付**: 2026-06-04  
**参照**: `work/review/vanguard_review_fac6a75.md` §3 m-S6

## 代替手法と現行方針

| 手法                     | 現行との比較                                                | 方針                                                     |
| ------------------------ | ----------------------------------------------------------- | -------------------------------------------------------- |
| Full Kelly               | 理論的最適成長だが `pred_proba` 誤差で破産リスクが大きい    | **不採用**。`kelly_fraction=0.125` 等の分数 Kelly が妥当 |
| 固定 1% フラット         | 実装は単純だが EV 大小を資金配分に反映できない              | **劣る**                                                 |
| MILP 目的 = Kelly 最大化 | 非線形 MINLP となり PuLP+CBC では解けにくい                 | **不採用**。MILP 選定 + Kelly サイジングの二段階を維持   |
| MILP = 期待利益最大化    | リスク中立。`kelly_max_bet_per_ticket` が実質キャップ       | **採用**（`milp_selector.py` docstring）                 |
| LambdaMART 本格活用      | 実装あり。本番無効                                          | ablation 次第                                            |
| Conformal Prediction     | 信頼不足レースのスキップに使える                            | 中長期検討                                               |
| 破産確率モンテカルロ     | M-S4。週次 `ruin_probability_monitoring` + auto_halt トリガ | **監視導入済み**（停止の自動執行はなし）                 |

## 実装トレース

- 券種別分析 alpha: `src/vanguard/analysis/odds_slippage_alpha.py`（`PortfolioParams` スリッページと整合）
- Kelly 週次更新案: `update_kelly_bankroll_from_weekly_pnl` + 週次 JSON `kelly_bankroll_recommendation`
- `jti` リプレイ: `src/vanguard/auth/hmac.py`（プロセス内キャッシュ）
