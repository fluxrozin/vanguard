# Doctrine Integration P4 — ポートフォリオ Optuna 手法レビュー — 2026-05-28

## 概要

P4 Hard（50 trials 完走・層 B gate10 未達）を契機に、**現行 `portfolio_optimizer` の最適化設計**と **層 B 採用ゲート**の整合を整理する。結論は **アルゴリズム不全ではなく、学習分布と採用ゲートの乖離 + `study.best` 一発選定** が主因である。

正本コード: `src/vanguard/analysis/portfolio_optimizer.py`（`_objective_value`・`simulate_windows`）

## 1. データ源の不一致（最大要因）

| 段階               | 予測 CSV                                                                   | 期間（実測）         |
| ------------------ | -------------------------------------------------------------------------- | -------------------- |
| Optuna 目的関数    | `artifacts/baseline/oof_predictions_2023_2024.csv` / `2024_2025.csv`       | **2023-07〜2025-02** |
| 層 B Shadow replay | `artifacts/monitoring/mvp_weekly/{2026w10..w13}_predictions_meta_week.csv` | **2026-03**          |

予測の**モデル世代・市場環境・メタ/run_meta 鎖**が異なる。OOF で最良の trial が mid4 で劣化するのは、TPE の欠陥というより **検証分布の不一致** で説明できる。

Firm bounded も同一 OOF パイプラインだが層 B gate10 **PASS** しているため、「Optuna 自体が常に無効」ではない。**Hard best（trial 36）は OOF に過適合し、採用ゲート分布では Firm に負けた** と読む。

## 2. 目的関数と採用基準の二重性

```text
Optuna 最大化: mean(roi_slippage_3pct) - λ_dd·dd_pen - μ·sharpe - ν·turnover - bets_pen - doctrine_penalty
層 B gate10:   Firm bounded 比で mid4 mean ROI 改善 or worst maxDD 改善（w10–w13 replay）
```

- **`study.best_trial` は OOF スコアのみ**で決まる。gate10 は目的関数に**未登場**。
- **Hard ステージ**で `doctrine_alpha=0.20` を固定しても、**DOCTRINE_BOUNDS 内**では `doctrine_penalty ≈ 0` のため、実質は ROI 競争になる（bounds サンプリングは探索空間の制約のみ）。
- **`min_bets` 未満の罰は 0.5 固定**（2 窓合計 150 未満）。trial 36 は OOF 券数 2400+ で罰なし。

### trial 1 vs 36（OOF 窓別・`portfolio_trials.csv`）

| trial | OOF score | 2024_2025 roi3 | 2023_2024 roi3 | n_bets 合計 | w_trio | min_race_ev |
| ----- | --------- | -------------- | -------------- | ----------- | ------ | ----------- |
| 1     | ≈0.389    | 0.96           | 0.79           | 1294        | 0.137  | 0.092       |
| 36    | ≈1.056    | 1.07           | 1.01           | 2422        | 0.386  | 0.012       |

50t 完走後の study best は trial 36。層 B 正本 replay では Firm bounded に劣化（[hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md)）。**36 trial 時点の暫定 best（trial 1）** は別 JSON で gate10 PASS だったが、**OOF 採用基準では trial 36 が正しい best** — 合議・ドキュメントでは **50t 正本のみ**を Gate 4 #1 に使うこと。

## 3. 運用上の教訓（手法外だが再発防止）

| 事象                       | 原因                                      | 対処                                                                       |
| -------------------------- | ----------------------------------------- | -------------------------------------------------------------------------- |
| `UpdateFinishedTrialError` | 中断後 FAIL trial を `--jobs 4` が再利用  | 再開は **`--jobs 1`**。壊れた study は FAIL 行削除 or **新 `output-root`** |
| replay 全週 FAIL           | `decision_model_path = None` が TOML 無効 | optimizer で出力除外・既存 TOML 手修正済                                   |

## 4. 合議・Gate 4 への含意

| 項目                    | 判定                                                                                              |
| ----------------------- | ------------------------------------------------------------------------------------------------- |
| P4 Hard α=0.20 本番採用 | **層 B 根拠不足** — Firm bounded 維持を推奨                                                       |
| Optuna 50t 完走         | **PASS**（実験完了として記録）                                                                    |
| Gate 4 #1 ROI 非悪化    | **未達**（層 B 正本）                                                                             |
| 思想改訂                | Hard 不通過は Plan §9 のロールバック手順候補。数値が思想に勝ったわけではなく **ゲート分布で負け** |

## 5. 改善バックログ（2026-05-28 実装済み: OPT-1〜4）

優先度は合議で再調整可能である。実装・層 B 実走: [P4 opt gate10 evidence](./doctrine_integration_P4_opt_gate10_20260528.md)

| ID       | 内容                                                                                            | 状態 |
| -------- | ----------------------------------------------------------------------------------------------- | ---- |
| P4-OPT-1 | 層 B と同じ `mvp_weekly` 週を **holdout 窓**として objective に追加（学習 2 窓 + holdout 1 窓） | ✅   |
| P4-OPT-2 | OOF top-K → 全件同一 `run_p4_firm_shadow_replay` → **gate10 PASS のみ** best 化                 | ✅   |
| P4-OPT-3 | Hard 段階で bounds 内にも **zone/KL 常時ペナルティ**を効かせる（α の意味を目的関数に反映）      | ✅   |
| P4-OPT-4 | trial 1 / 36 / Firm bounded の **横並び replay スクリプト**（監査用）                           | ✅   |

実装・スモーク: [OPT-1/3 holdout interior](./doctrine_integration_P4_opt_holdout_interior_20260528.md) · [OPT-2/4 gate10](./doctrine_integration_P4_opt_gate10_20260528.md)

**Prod GO**: 上記いずれも本番 TOML 置換の前提にはしない（Layer B / 合議後）。

## 参照

- [P4 Hard bounded 層 B](./doctrine_integration_P4_hard_bounded_20260528.md)
- [P4 firm bounded](./doctrine_integration_P4_firm_bounded_20260527.md)
- [gate4 formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)
- [short slot 20260528](./doctrine_integration_short_slot_batch_20260528.md)
- [checklist §3.4](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
