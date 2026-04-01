# 結果履歴（統合版）

## 1. 目的

本書は過去の主要結果と採否判断の履歴を集約する。現行仕様の正本は `docs/guide` と `docs/spec` を参照すること。

## 2. 基準線履歴

### 2026-03-07 フェーズ0基準線

| window    | best_roi | roi_slippage_3pct | best_max_drawdown | best_sharpe_ratio | best_n_bets |
| --------- | -------: | ----------------: | ----------------: | ----------------: | ----------: |
| 2024_2025 |    0.907 |             0.930 |            -0.003 |            -1.205 |         285 |
| 2023_2024 |    0.855 |             0.852 |            -0.004 |            -2.516 |         350 |

要点:

- 2窓とも ROI < 1.0 で FAIL 判定であった
- 以降の統合最適化の比較基準として固定した

## 3. 統合最適化履歴

### 2026-03-21 Phase 5 統合最適化

要点:

1. 特徴量、モデル、戦略、Walk-Forward 構造を単一 study で同時最適化した
2. Trial 67 / Trial 82 の候補を抽出し、両者とも採用ゲートを充足した
3. その後の安定性判定で Trial 67 を主軸候補として運用した

主要結果:

| trial | best_roi | best_n_bets | best_max_drawdown | best_selection_score | 判定 |
| ----- | -------: | ----------: | ----------------: | -------------------: | ---- |
| 67    |    1.381 |         170 |             -0.1% |                0.504 | PASS |
| 82    |    1.522 |         153 |             -0.1% |                0.616 | PASS |

補足:

- Trial 82 は高スコアだが、後続の安定性評価で運用主軸には採用しなかった

## 4. 位置づけ（現行との関係）

- 本書は履歴参照専用であり、現行運用判断を保持しない
- 現行の採用ゲート、停止条件、運用導線は `docs/guide` を正本とする
- 詳細証跡は `docs/analysis/evidence` を参照する

## 5. 詳細ログ（転記統合）

### 5.1 フェーズ0基準線の実行ディレクトリ

| window    | run_dir                                                                                                      |
| --------- | ------------------------------------------------------------------------------------------------------------ |
| 2024_2025 | `artifacts/backtest/profitability_estimation_stage2_operation_neutral_hold_v52_2024_2025_v1/20260307-035723` |
| 2023_2024 | `artifacts/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024_v1/20260307-042118` |

### 5.2 統合最適化（Phase 5）詳細比較

| 指標              | BL 2024_2025 | BL 2023_2024 | Trial 67 | Trial 82 |
| ----------------- | -----------: | -----------: | -------: | -------: |
| best_roi          |        0.907 |        0.855 |    1.381 |    1.522 |
| best_n_bets       |          285 |          350 |      170 |      153 |
| best_max_drawdown |       -0.003 |       -0.004 |   -0.001 |   -0.001 |

改善幅（BL 2024_2025 比）:

- Trial 67: ROI `+0.474`（約 `+52%`）、`n_bets -115`（約 `-40%`）
- Trial 82: ROI `+0.615`（約 `+68%`）、`n_bets -132`（約 `-46%`）

### 5.3 採用ゲート充足状況（当時判定）

| ゲート                        | Trial 67      | Trial 82      |
| ----------------------------- | ------------- | ------------- |
| `roi_proxy_corrected >= 1.00` | 充足          | 充足          |
| `max_drawdown >= -0.20`       | 充足（-0.1%） | 充足（-0.1%） |
| `n_bets >= 150`               | 充足（170）   | 充足（153）   |

### 5.4 実行時間記録

- Trial 67 profitability 検証: `2026-03-21 02:55` 〜 `07:00`（約 4 時間）
- Trial 82 profitability 検証: `2026-03-21 11:41` 〜 `23:35`（約 12 時間）

### 5.5 Slippage 感度分析（要約転記）

分析で確認した論点は以下である。

1. 最適 `ev_threshold` は slippage 率に依存する
2. 低 `ev_threshold` 帯では 3%→5% で ROI が上昇するケースがある
3. 高 `ev_threshold` 帯では 3%→5% で ROI が低下しやすい
4. T82 は slippage 変動に対する耐性が相対的に高い傾向を示した

主要成果物:

- `artifacts/slippage_analysis/slippage_sensitivity_pivot.csv`
- `artifacts/slippage_analysis/slippage_sensitivity_detail.csv`
- `artifacts/slippage_analysis/actual_slippage_summary.json`

### 5.6 再現コマンド（履歴用）

```bash
uv run python -m vanguard.analysis.model_reoptimizer \
  --config-2024-2025 configs/backtest/unified_opt_long_oof_2023_2026w11.toml \
  --trials 150 --objective-mode e2e --single-window \
  --storage "sqlite:///artifacts/unified_opt/study.db" \
  --study-name unified_optimization_phase5
```

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21.toml
```

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t82_fsd7.toml
```

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_phase_b_best_t67_local.toml
```

### 5.7 探索空間（22次元）転記

#### 特徴量フラグ（5次元）

| パラメータ           | 型   | 候補値          |
| -------------------- | ---- | --------------- |
| `include_expanded`   | bool | `[true, false]` |
| `include_cross`      | bool | `[true, false]` |
| `include_sire_stats` | bool | `[true, false]` |
| `include_mining`     | bool | `[true, false]` |
| `include_burden`     | bool | `[true, false]` |

#### モデルパラメータ（12次元）

| パラメータ              | 型          | 範囲                      | スケール |
| ----------------------- | ----------- | ------------------------- | -------- |
| `calibration_method`    | categorical | `[isotonic, platt, none]` | —        |
| `num_leaves`            | int         | `[15, 63]`                | 線形     |
| `max_depth`             | int         | `[4, 8]`                  | 線形     |
| `min_child_samples`     | int         | `[30, 150]`               | 線形     |
| `min_child_weight`      | float       | `[1e-3, 10.0]`            | 対数     |
| `learning_rate`         | float       | `[0.01, 0.1]`             | 対数     |
| `subsample`             | float       | `[0.6, 1.0]`              | 線形     |
| `colsample_bytree`      | float       | `[0.3, 1.0]`              | 線形     |
| `reg_alpha`             | float       | `[0.01, 10.0]`            | 対数     |
| `reg_lambda`            | float       | `[0.1, 50.0]`             | 対数     |
| `n_estimators`          | int         | `[300, 900]`              | 線形     |
| `roi_proxy_weight_mode` | categorical | `[none, linear, sqrt]`    | —        |

#### ランキング補助（1次元）

| パラメータ           | 型    | 範囲         | 備考                                |
| -------------------- | ----- | ------------ | ----------------------------------- |
| `ranking_aux_weight` | float | `[0.0, 0.3]` | `>0.01` で `ranking_aux_mode=blend` |

#### 戦略パラメータ（3次元）

| パラメータ          | 型    | 範囲          |
| ------------------- | ----- | ------------- |
| `min_odds`          | float | `[1.5, 5.0]`  |
| `max_odds`          | float | `[8.0, 30.0]` |
| `max_bets_per_race` | int   | `[1, 3]`      |

#### 構造パラメータ（1次元）

| パラメータ       | 型          | 候補値            |
| ---------------- | ----------- | ----------------- |
| `fold_size_days` | categorical | `[7, 14, 21, 30]` |

### 5.8 Slippage 感度詳細表（転記）

#### T67（fold=21）

| ev_threshold | slippage=0% ROI | slippage=3% ROI | slippage=5% ROI | 3%→5% 変化 |
| ------------ | --------------: | --------------: | --------------: | ---------- |
| 0.30         |           0.838 |           1.148 |           1.302 | +15.4pp    |
| 0.32         |           0.852 |           1.236 |           1.375 | +13.9pp    |
| 0.34         |           0.861 |       **1.381** |           1.330 | -5.1pp     |
| 0.36         |           0.869 |           1.361 |           1.191 | -17.1pp    |
| 0.38         |           0.883 |           1.310 |           1.155 | -15.5pp    |
| 0.40         |           0.888 |           1.188 |           1.172 | -1.6pp     |

#### T82（fold=7）

| ev_threshold | slippage=0% ROI | slippage=3% ROI | slippage=5% ROI | 3%→5% 変化 |
| ------------ | --------------: | --------------: | --------------: | ---------- |
| 0.30         |           0.825 |           1.157 |           1.261 | +10.4pp    |
| 0.32         |           0.826 |           1.157 |           1.353 | +19.7pp    |
| 0.34         |           0.829 |           1.293 |           1.349 | +5.6pp     |
| 0.36         |           0.827 |       **1.522** |           1.504 | -1.8pp     |
| 0.38         |           0.832 |           1.417 |           1.355 | -6.2pp     |
| 0.40         |           0.837 |           1.452 |           1.469 | +1.7pp     |

#### 実測 slippage（オッズ帯別）

| オッズ帯 |      N | 平均 slippage |  中央値 | オッズ下降率 | 平均 T-30 | 平均確定 |
| -------- | -----: | ------------: | ------: | -----------: | --------: | -------: |
| 1-3 倍   |  2,380 |         +1.4% |   +3.8% |        52.1% |      2.20 |     2.15 |
| 3-5 倍   |  4,368 |         +3.4% |   +8.6% |        64.6% |      4.00 |     3.87 |
| 5-10 倍  | 10,174 |         -2.7% |   +5.3% |        56.0% |      7.25 |     7.50 |
| 10-20 倍 | 11,844 |        -22.5% |  -13.2% |        35.4% |     14.56 |    18.03 |
| 20-50 倍 | 15,055 |        -62.4% |  -48.7% |        15.4% |     32.34 |    53.77 |
| 50 倍+   | 13,840 |       -111.5% | -104.2% |         4.2% |     98.15 |   209.66 |

### 5.9 基準線再現確認（転記）

- 許容差分: `1.0e-06`
- `2024_2025`: `pass=True` / `artifact_consistency_pass=True`
- `2023_2024`: `pass=True` / `artifact_consistency_pass=True`

### 5.10 受入重み・slippage グリッド（転記）

受入判定の合成重み（`AcceptanceConfig`）:

- `roi_weight=0.8`
- `dd_weight=0.15`
- `bets_weight=0.05`

slippage 感度の評価グリッド:

- `slippage=[0.0, 0.03, 0.05]`

### 5.11 legacy 比 2 窓平均差分（M3 校正+30trial 再検証）

`legacy` 比 2 窓平均の差分（履歴値）:

- `ROI=-0.1934`
- `max_drawdown=-0.0634`
- `skip_rate=+0.3020`

上記差分により当時判定は No-Go 継続であり、本番配分は `w_quinella=0`, `w_exacta=0` を維持した。
