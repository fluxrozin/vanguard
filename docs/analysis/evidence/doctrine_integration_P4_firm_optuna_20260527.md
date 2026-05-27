# Doctrine Integration P4 — Firm Optuna（α=0.10 固定）— 2026-05-27

## 概要

Gate 2 #10 向けに **doctrine_alpha=0.10 固定**（`--doctrine-alpha-stage firm`）で W0 オフライン Optuna を 50 trials 完走した。Soft shadow replay では DOCTRINE_BOUNDS 内重みにより penalty≈0 だったが、本 run では **w_exacta 上限超過**により penalty が発火し、層 B replay で Soft 比 **ROI/DD とも改善**を確認した。

**本番 `best_portfolio_config.toml` への置換は禁止**（Layer B only）。

## 実行条件

| 項目     | 値                                                                                                                                                             |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コマンド | `uv run python -m vanguard.analysis.portfolio_optimizer --doctrine-alpha-stage firm --trials 50 --output-root artifacts/portfolio_opt/firm_20260527/ --jobs 4` |
| 入力 OOF | `artifacts/baseline/oof_predictions_2024_2025.csv` / `2023_2024.csv`                                                                                           |
| α 探索   | `[0.10]` のみ（Firm 固定）                                                                                                                                     |
| trials   | **50 COMPLETE**                                                                                                                                                |

## 成果物

| ファイル    | パス                                                                                         |
| ----------- | -------------------------------------------------------------------------------------------- |
| trials CSV  | `artifacts/portfolio_opt/firm_20260527/portfolio_trials.csv`                                 |
| best config | `artifacts/portfolio_opt/firm_20260527/best_portfolio_config.toml`                           |
| metrics     | `artifacts/portfolio_opt/firm_20260527/portfolio_metrics.csv`                                |
| study DB    | `artifacts/portfolio_opt/firm_20260527/optuna_study.db`                                      |
| 層 B replay | `artifacts/portfolio_sim_shadow/p4_firm_optuna_20260527/p4_firm_shadow_20260527_optuna.json` |

## Best trial（#32, score=0.597, doctrine_alpha=0.10）

| 指標              | 2023_2024 | 2024_2025 |
| ----------------- | --------- | --------- |
| roi_slippage_3pct | 1.049     | 0.986     |
| max_drawdown      | -0.421    | -0.265    |
| sharpe            | 0.931     | 0.274     |
| n_bets            | 1514      | 1428      |

### DOCTRINE_BOUNDS（best trial 生 w）

| 制約               | 閾値 | 値        | 判定     |
| ------------------ | ---- | --------- | -------- |
| w_quinella ≥       | 0.10 | 0.458     | OK       |
| w_trio ≥           | 0.10 | 0.352     | OK       |
| w_show ≥           | 0.05 | 0.458     | OK       |
| w_exacta ≤         | 0.30 | **0.324** | **違反** |
| w_trifecta ≤       | 0.30 | 0.255     | OK       |
| w_frame_quinella ≤ | 0.20 | 0.110     | OK       |

**doctrine_penalty（α=0.10）**: ≈ **5.67e-05**（w_exacta 超過由来）

## 層 B replay（w10–w13, Soft vs Firm Optuna best）

| 指標            | Soft   | Firm Optuna | 改善        |
| --------------- | ------ | ----------- | ----------- |
| mean ROI (4週)  | 0.450  | **0.510**   | ✅          |
| worst maxDD     | -40462 | **-25705**  | ✅          |
| n_bets 合計     | 854    | 482         | —           |
| **gate10_pass** | —      | —           | **✅ 達成** |

## 実装上の修正

- `_to_toml_value`: `set` を TOML 配列へシリアライズ（`race_type_skip_set` 読込失敗を解消）
- `save_results`: `run_meta.json` 内 set を list 化（JSON 直列化エラー解消）

## Gate 2 #10 向け判定

| 条件                  | 状態                      |
| --------------------- | ------------------------- |
| Firm Optuna 完走      | **PASS**                  |
| penalty > 0 の best   | **PASS**（w_exacta 超過） |
| 層 B ROI or DD 改善   | **PASS**                  |
| Prod GO               | **禁止**                  |
| 層 A forward 正式判定 | **未着手**                |

## 次アクション

- [ ] 層 A forward 到達後 Gate 2 正式判定
- [ ] w_exacta 上限付近の合議（Plan §5.4 / future-work-track §4.4）
- [ ] Prod GO は Gate 2 通過 + 合議後

## 参照

- [Firm shadow（旧 Soft 重み + α 固定）](doctrine_integration_P4_firm_shadow_20260527.md)
- [Soft Optuna](doctrine_integration_P4_soft_20260525.md)
