# Doctrine Integration P4 — Firm DOCTRINE_BOUNDS follow-up（clip vs bounded Optuna）— 2026-05-27

## 概要

Gate 2 部分合議（案 A+B 可決）に従い、raw best（w_exacta=0.324 違反）を研究証跡に残したうえで **clip 版**と **制約 Optuna 版**の両方で層 B replay を実施した。bounds 内 replay 勝者は **制約 Optuna（案 B）** とする。

**本番 `best_portfolio_config.toml` への置換は禁止**（Layer B only）。Gate 2 正式判定は層 A forward 待ち。

## 合議参照

- [Gate 2 P4 部分合議 minutes](./doctrine_integration_gate2_p4_council_minutes_20260527.md)
- raw Optuna: [P4 firm optuna](./doctrine_integration_P4_firm_optuna_20260527.md)

## 案 A — clip（w_exacta → 0.30）

| 項目        | 値                                                                                             |
| ----------- | ---------------------------------------------------------------------------------------------- |
| スクリプト  | `scripts/clip_p4_firm_portfolio_config.py`                                                     |
| 入力        | `artifacts/portfolio_opt/firm_20260527/best_portfolio_config.toml`                             |
| 出力 TOML   | `artifacts/portfolio_opt/firm_20260527/best_portfolio_config_clipped.toml`                     |
| w_exacta    | **0.30**（clip）                                                                               |
| 層 B replay | `artifacts/portfolio_sim_shadow/p4_firm_clipped_20260527/p4_firm_shadow_20260527_clipped.json` |

### 層 B 集計（w10–w13 vs Soft）

| 指標        | Soft   | Firm clip  | 改善   |
| ----------- | ------ | ---------- | ------ |
| mean ROI    | 0.450  | **0.514**  | ✅     |
| worst maxDD | -40462 | **-25705** | ✅     |
| n_bets 合計 | 854    | 484        | —      |
| gate10_pass | —      | —          | **✅** |

## 案 B — 制約 Optuna（`--enforce-doctrine-bounds-sampling`）

| 項目        | 値                                                                                                                                                                                                        |
| ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コマンド    | `uv run python -m vanguard.analysis.portfolio_optimizer --doctrine-alpha-stage firm --enforce-doctrine-bounds-sampling --trials 50 --output-root artifacts/portfolio_opt/firm_bounded_20260527/ --jobs 4` |
| trials      | **50 COMPLETE**（best #39, score=0.150）                                                                                                                                                                  |
| best config | `artifacts/portfolio_opt/firm_bounded_20260527/best_portfolio_config.toml`                                                                                                                                |
| study DB    | `artifacts/portfolio_opt/firm_bounded_20260527/optuna_study.db`                                                                                                                                           |
| 層 B replay | `artifacts/portfolio_sim_shadow/p4_firm_bounded_20260527/p4_firm_shadow_20260527_bounded.json`                                                                                                            |

### DOCTRINE_BOUNDS（bounded best trial）

| 制約               | 閾値 | 値        | 判定 |
| ------------------ | ---- | --------- | ---- |
| w_quinella ≥       | 0.10 | 0.430     | OK   |
| w_trio ≥           | 0.10 | 0.127     | OK   |
| w_show ≥           | 0.05 | 0.269     | OK   |
| w_exacta ≤         | 0.30 | **0.283** | OK   |
| w_trifecta ≤       | 0.30 | 0.222     | OK   |
| w_frame_quinella ≤ | 0.20 | 0.174     | OK   |

**doctrine_penalty（α=0.10）**: ≈ **0**（bounds 内）

### 層 B 集計（w10–w13 vs Soft）

| 指標        | Soft   | Firm bounded | 改善   |
| ----------- | ------ | ------------ | ------ |
| mean ROI    | 0.450  | **1.273**    | ✅     |
| worst maxDD | -40462 | **-10099**   | ✅     |
| n_bets 合計 | 854    | 683          | —      |
| gate10_pass | —      | —            | **✅** |

## clip vs bounded 比較

| 指標        | clip（案 A）      | bounded（案 B）   | 勝者        |
| ----------- | ----------------- | ----------------- | ----------- |
| mean ROI    | 0.514             | **1.273**         | **bounded** |
| worst maxDD | -25705            | **-10099**        | **bounded** |
| w_exacta    | 0.30（強制 clip） | 0.283（探索）     | bounded     |
| bounds 遵守 | clip 後 OK        | サンプリング内 OK | 同等        |
| gate10_pass | ✅                | ✅                | 同等        |

**Gate 2 候補 TOML**: `artifacts/portfolio_opt/firm_bounded_20260527/best_portfolio_config.toml`（合議「同点なら制約 Optuna 優先」に整合）

## Gate 2 #10 向け判定

| 条件                              | 状態                       |
| --------------------------------- | -------------------------- |
| 案 A clip + 層 B replay           | **PASS**                   |
| 案 B bounded Optuna + 層 B replay | **PASS**（50 trials 完走） |
| bounds 内 replay 勝者選定         | **bounded**                |
| Prod GO                           | **禁止**                   |
| 層 A forward 正式判定             | **未着手**                 |

## 次アクション

- [x] bounded Optuna 50 trials 完走 — best TOML / replay 再評価済み（2026-05-27 16:59）
- [ ] 層 A forward 到達後 Gate 2 正式判定
- [ ] Prod GO は Gate 2 通過 + 合議後

## 参照

- checklist §4.17c / §3.2.1
- P4 Hard 層 B（gate10 未達・本番 Hard 見送り）— [hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md) / [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)
- `src/vanguard/analysis/portfolio_optimizer.py` — `DOCTRINE_BOUNDS`, `--enforce-doctrine-bounds-sampling`
