# レビュー fac6a75 残タスク — 設計メモ (m-S6 / M-S4)

**日付**: 2026-06-04  
**参照**: `docs/review/vanguard_review_fac6a75.md` §3 m-S6, §3 M-S4

## M-S4（破産確率）— 採用範囲

| 項目                                                  | 方針                                                                                                          |
| ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| モンテカルロ推定                                      | **採用** — `ruin_probability.py`, 週次 JSON `ruin_probability_monitoring`                                     |
| `auto_halt_precheck` への反映                         | **採用** — `ruin_probability_mc` を履歴に載せ、`auto_halt_check` で halt/warn **ラベル**を付与                |
| 賭け停止・`staking_mode` 上書き・週次パイプライン中断 | **不採用** — Doctrine I3 / 2026-06-02 設計（[`operations-guide.md`](../../guide/operations-guide.md) §4.2.2） |

`halt_threshold` / `ruin_risk_level: halt` は **監査・合議用の語彙**であり、本番の自動停止トリガではない。実際の縮小・停止は `operation_recommendation` と運用者判断が正本である。

`resolve_staking_mode_with_auto_halt` はレガシー研究用であり、週次本番経路・ライブ PRO 推論には配線しない。

## 代替手法と現行方針 (m-S6)

| 手法                     | 現行との比較                                                  | 方針                                                     |
| ------------------------ | ------------------------------------------------------------- | -------------------------------------------------------- |
| Full Kelly               | 理論的最適成長だが `pred_proba` 誤差で破産リスクが大きい      | **不採用**。`kelly_fraction=0.125` 等の分数 Kelly が妥当 |
| 固定 1% フラット         | 実装は単純だが EV 大小を資金配分に反映できない                | **劣る**                                                 |
| MILP 目的 = Kelly 最大化 | 非線形 MINLP となり PuLP+CBC では解けにくい                   | **不採用**。MILP 選定 + Kelly サイジングの二段階を維持   |
| MILP = 期待利益最大化    | リスク中立。`kelly_max_bet_per_ticket` が実質キャップ         | **採用**（`milp_selector.py` docstring）                 |
| LambdaMART 本格活用      | 実装あり。本番無効                                            | ablation 次第                                            |
| Conformal Prediction     | 信頼不足レースのスキップに使える                              | 中長期検討                                               |
| 破産確率モンテカルロ     | M-S4 監視。週次 JSON + `*_auto_halt_precheck.json` の参考信号 | **監視のみ採用**（自動停止機構は不採用）                 |

## 実装トレース（残タスク追補 2026-06-04）

- 券種別分析 alpha: `src/vanguard/analysis/odds_slippage_alpha.py`
- Kelly 週次: 週次 JSON + mutation + `GET /portfolio/weekly-kelly-sync` + PRO UI + `uv run task ops:apply-weekly-kelly`
- `jti` リプレイ: `src/vanguard/auth/jti_store.py`（メモリ / `VANGUARD_AUTH_JTI_STORE_PATH`）
- auto-halt 解除記録: `POST /portfolio/auto-halt/release` + JSONL（自動停止は不採用）
- クローズ一覧: `docs/review/fac6a75_closure_status.md`
- jvstable 監査: `docs/analysis/evidence/jvstable_race_entry_stats_audit_checklist_20260604.md`
