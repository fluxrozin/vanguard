# Doctrine Integration P10 — prev_loss_pace 1 列 ablation — 2026-05-27

## 概要

Gate 2 条件 **P10: 敗因 6 値 SHAP 方向整合** の第一歩として、`prev_loss_pace` **1 列のみ**を Layer1 学習に追加した ablation である。

## 実装

| 成果物               | パス                                                                                  |
| -------------------- | ------------------------------------------------------------------------------------- |
| 前走敗因特徴量ビルダ | `src/vanguard/analysis/prev_loss_features.py`                                         |
| ホワイトリスト       | `get_feature_columns(..., include_prev_loss_block=True, include_prev_loss_pace=True)` |
| Run フラグ           | `[run].include_prev_loss_features = true`                                             |
| TOML                 | `configs/backtest/layer1_pure_P10_prev_loss_pace_only_20260527.toml`                  |
| タスク               | `uv run task analysis:p10-prev-loss-pace-smoke`                                       |

## スモーク実行

```bash
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:p10-prev-loss-pace-smoke
```

| 指標                      | 値                                                                                                          |
| ------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `run_dir`（正本）         | `artifacts/backtest/layer1_pure_P10_prev_loss_pace_only_smoke_P10_prev_loss_pace_20260527/20260527-172559/` |
| `n_features` (fold)       | **57**（母艦比 +1 = `prev_loss_pace`）                                                                      |
| `mean_logloss_calibrated` | **0.2361**                                                                                                  |
| `decision`                | **FAIL**（ROI/DD ゲート — 研究スモークとして想定内）                                                        |

## SHAP / 方向（run `20260527-172559`）

| 指標                 | `prev_loss_pace`                              | 解釈                                      |
| -------------------- | --------------------------------------------- | ----------------------------------------- |
| SHAP (abs, rank)     | **0.0072**（全体 24 位 / 57 特徴）            | 寄与は小さいがゼロではない                |
| SHAP 符号付き平均    | **+2.57e-05**                                 | ドクトリン期待（マイナス）とは **不一致** |
| Permutation Δlogloss | （`feature_importance_permutation.csv` 参照） | 置換悪化量で補助判定                      |

### Gate 2 判定メモ（Plan §5.10.4 / runbook §10.6）

- 期待: 前走が展開不利（`PACE_UNFAVOR`）のとき Layer1 勝率見込みが **低下** → SHAP 平均寄与 **マイナス**
- 現状: 符号付き SHAP は **わずかにプラス** — **Gate 2 の「思想整合」は未達**（判定ロジック・`pace_scenario` 代理特徴の見直しが runbook §10.6 ロールバック候補）

### 発火率（2024-01〜02・7956 行・DB 集計 2026-05-27）

| 列                     | rate      | count |
| ---------------------- | --------- | ----- |
| `prev_loss_pace`       | **2.85%** | 227   |
| `prev_loss_normal`     | 42.55%    | 3385  |
| `prev_loss_position`   | 5.27%     | 419   |
| `prev_loss_trouble`    | 5.03%     | 400   |
| `prev_loss_track_bias` | 0.90%     | 72    |
| `prev_loss_condition`  | 32.89%    | 2617  |

`pace` は **低密度**（SHAP 寄与が小さいことと整合しうる）。次手: ルール閾値調整、残り 5 列 ablation との比較後に合議。

## 次の 1 列（TOML 準備済・2026-05-27）

runbook §10.3 に従い、残り 5 one-hot を **1 列ずつ**同型 ablation する。設定と taskipy のみ先行整備済（スモーク未実行）。

| 列                     | TOML                                                      | タスク                                    |
| ---------------------- | --------------------------------------------------------- | ----------------------------------------- |
| `prev_loss_trouble`    | `layer1_pure_P10_prev_loss_trouble_only_20260527.toml`    | `analysis:p10-prev-loss-trouble-smoke`    |
| `prev_loss_normal`     | `layer1_pure_P10_prev_loss_normal_only_20260527.toml`     | `analysis:p10-prev-loss-normal-smoke`     |
| `prev_loss_position`   | `layer1_pure_P10_prev_loss_position_only_20260527.toml`   | `analysis:p10-prev-loss-position-smoke`   |
| `prev_loss_track_bias` | `layer1_pure_P10_prev_loss_track_bias_only_20260527.toml` | `analysis:p10-prev-loss-track-bias-smoke` |
| `prev_loss_condition`  | `layer1_pure_P10_prev_loss_condition_only_20260527.toml`  | `analysis:p10-prev-loss-condition-smoke`  |
| `loss_*_count_3runs`   | `layer1_pure_P10_prev_loss_counts_only_20260527.toml`     | `analysis:p10-prev-loss-counts-smoke`     |

実行例（LAN DB・各 ~7–8 分）:

```bash
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:p10-prev-loss-trouble-smoke
```

## 参照

- [P10 merge_go](doctrine_integration_P10_merge_go_20260525.md)
- [Gate 2 formal prep](doctrine_integration_gate2_formal_prep_20260527.md)
- [P17 Stage 5 monitor](doctrine_integration_P17_stage5_monitor_20260527.md)
