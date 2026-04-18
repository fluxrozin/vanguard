# 特徴量探索（c02 ベース・2026-04-19）

## 1. 目的

本番の c02 列セット（`structured_comment_ablation = "custom"`・9 列保持）をベースラインとし、次の 2 つの変更の効果を Stage1（1×1・`ev=0.30` / `slippage=3%`）で確認する。

- **2-A**: `sc_equipment_change` を追加で落とす（3 列落とし → 8 列保持）
- **2-B**: `include_prev_k_pilot = true`（前走順位パイロット列を追加）

## 2. ベースライン（B0: 本日の脚切り分け実験で取得）

| 条件                      | `mean_logloss_cal` | `best_roi` | `roi_slippage_3pct` | `best_n_bets` | `best_sharpe_ratio` | `decision` | `run_dir`                                                           |
| ------------------------- | -----------------: | ---------: | ------------------: | ------------: | ------------------: | ---------- | ------------------------------------------------------------------- |
| **c02（9 列・現行本番）** |             0.2057 |      1.135 |               1.135 |           236 |               1.599 | PASS       | `artifacts/backtest/leg_isolation_b0_c02_lgbm_only/20260419-033022` |

## 3. 結果

| 条件                                |          列数 | `n_features` | `mean_logloss_cal` | `best_roi` | `roi_slippage_3pct` | `best_n_bets` | `best_sharpe_ratio` | `decision` | `run_dir`                                                       |
| ----------------------------------- | ------------: | -----------: | -----------------: | ---------: | ------------------: | ------------: | ------------------: | ---------- | --------------------------------------------------------------- |
| **c02 baseline**                    |          9 sc |           83 |             0.2057 |  **1.135** |           **1.135** |           236 |           **1.599** | PASS       | （§2 参照）                                                     |
| **2-A: sc_equipment_change 落とし** |          8 sc |           82 |             0.2056 |      1.034 |               1.034 |           232 |               0.418 | PASS       | `artifacts/backtest/feature_c02_drop_equipment/20260419-044124` |
| **2-B: prev_k パイロット追加**      | 9 sc + 6 prev |           89 |             0.2056 |      1.047 |               1.047 |           239 |               0.601 | PASS       | `artifacts/backtest/feature_c02_prev_k_pilot/20260419-045449`   |

## 4. 所見

1. **logloss**: 3 条件とも **0.2056〜0.2057** で差なし（3 脚実験と同様のパターン）。
2. **`sc_equipment_change` 落とし（2-A）**: ROI が **1.135→1.034**（−10.1pp）、Sharpe が **1.599→0.418** と**大幅に悪化**した。段階 1 の単列 ablation（`sc_only` 全列からの単列落とし）では equipment 落としが唯一 PASS だったが、**c02 の列組み合わせ（既に 2 列落とし済み）では逆効果**である。列間の相互作用により、単列結果が組み合わせに外挿できないことを示している。
3. **prev_k パイロット（2-B）**: ROI が **1.135→1.047**（−8.8pp）、Sharpe が **1.599→0.601** と**悪化**した。P4-5 のセル A（`sc_only`）では prev_k 追加で +0.144 だったが、**c02 列では逆効果**である。列セットと prev_k の相互作用が存在し、追加が常にプラスではないことを示した。
4. **結論**: **現行 c02（9 列・`include_prev_k_pilot = false`）が最も ROI / Sharpe が高く**、今回の 2 変更はいずれも本番載せ替えの根拠にならない。c02 の列構成は**当面維持が妥当**である。

## 5. TOML パス

| 条件 | TOML                                                             |
| ---- | ---------------------------------------------------------------- |
| 2-A  | `configs/backtest/leg_isolation/feature_c02_drop_equipment.toml` |
| 2-B  | `configs/backtest/leg_isolation/feature_c02_prev_k_pilot.toml`   |

## 6. 次の研究方針

本実験と並行した脚切り分け実験（[`ensemble_leg_isolation_plan_20260419.md`](ensemble_leg_isolation_plan_20260419.md) §9–§10）で、**GBDT 族のアンサンブルは logloss を改善しない**ことが確定した。特徴量の追加・削除でも logloss は不変（§4 所見）であった。

これらを踏まえ、次の研究は **モデルの多様性**に焦点を移す。

- **c02 列構成は当面維持**（§4 結論のとおり）
- **P5-1（異種モデルアンサンブル）** として、LGBM + 線形 + バギング木 + MLP（PyTorch）の OOF スタッキングを検証する
- 正本: [`future-work-track.md`](../../spec/future-work-track.md) §8
- 計画書: [`diverse_ensemble_research_plan_20260419.md`](diverse_ensemble_research_plan_20260419.md)

## 7. 改訂履歴

| 日付       | 内容                                                             |
| ---------- | ---------------------------------------------------------------- |
| 2026-04-19 | 初版（c02 ベースの equipment 落とし・prev_k 追加の Stage1 結果） |
| 2026-04-19 | §6 追記: 次の研究方針（P5-1 索引）                               |
