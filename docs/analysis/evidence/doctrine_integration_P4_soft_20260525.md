# Doctrine Integration P4 — Soft Optuna（α=0.05 探索）— 2026-05-25

## 概要

Plan §5.4 Phase 4.B（Soft）の **W0 オフライン Optuna** を 50 trials で完走した。`_doctrine_penalty` 注入済みの `portfolio_optimizer` で `doctrine_alpha ∈ {0.0, 0.05}` を探索した。

**結論**: 最良 trial は **`doctrine_alpha=0.0`（Baseline 相当）**。Soft penalty（0.05）は本 run では目的関数を改善しなかった。Gate 1 の「Shadow 4 週採用ゲート」は **未着手**（W1 forward 以降）。

## 実行条件

| 項目     | 値                                                                                                                                                             |
| -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コマンド | `uv run python -m vanguard.analysis.portfolio_optimizer --doctrine-alpha-stage soft --trials 50 --output-root artifacts/portfolio_opt/soft_20260525/ --jobs 4` |
| 入力 OOF | `artifacts/baseline/oof_predictions_2024_2025.csv` / `2023_2024.csv`                                                                                           |
| trials   | 50 COMPLETE（+4 FAIL 初期 `popularity out of range`、修正後レジューム）                                                                                        |
| 完了時刻 | 2026-05-25 18:40                                                                                                                                               |

## 成果物

| ファイル    | パス                                                               |
| ----------- | ------------------------------------------------------------------ |
| trials CSV  | `artifacts/portfolio_opt/soft_20260525/portfolio_trials.csv`       |
| best config | `artifacts/portfolio_opt/soft_20260525/best_portfolio_config.toml` |
| metrics     | `artifacts/portfolio_opt/soft_20260525/portfolio_metrics.csv`      |
| study DB    | `artifacts/portfolio_opt/soft_20260525/optuna_study.db`            |

再集計:

```bash
uv run task analysis:summarize-doctrine-auto-halt-rehearsal  # 別用途
# trials は portfolio_trials.csv を正本とする
```

## Best trial（#36, doctrine_alpha=0.0）

| 指標              | 2023_2024 | 2024_2025 |
| ----------------- | --------- | --------- |
| roi_slippage_3pct | **1.812** | **0.851** |
| max_drawdown      | -0.149    | -0.352    |
| sharpe            | 3.45      | -0.87     |
| n_bets            | 915       | 862       |
| objective score   | **1.196** | —         |

### DOCTRINE_BOUNDS（best trial 生 w）

| 制約               | 閾値 | 値    | 判定 |
| ------------------ | ---- | ----- | ---- |
| w_quinella ≥       | 0.10 | 0.186 | OK   |
| w_trio ≥           | 0.10 | 0.137 | OK   |
| w_show ≥           | 0.05 | 0.335 | OK   |
| w_exacta ≤         | 0.30 | 0.062 | OK   |
| w_trifecta ≤       | 0.30 | 0.295 | OK   |
| w_frame_quinella ≤ | 0.20 | 0.198 | OK   |

## Soft（α=0.05）vs Baseline（α=0.0）

| 段階   | trials | best score | best mean roi3\* |
| ------ | ------ | ---------- | ---------------- |
| α=0.0  | 37     | **1.196**  | 1.332            |
| α=0.05 | 13     | -0.421     | 0.824            |

\* `(2023_2024_roi3 + 2024_2025_roi3) / 2`

**解釈**: α=0.05 の penalty が探索空間内の最適解を Baseline より劣化させた。Plan §5.4.2 の Soft 段階は「制約違反が最適解と拮抗」する想定だが、本 50 trials では Soft 採用には至らない。**本番 `best_portfolio_config.toml` の置換は行わない**。

## Phase 4.A（Baseline ±2%）について

- `doctrine_alpha=0.0` では `_doctrine_penalty` は常に 0（リグレッション経路なし）— 実装意図どおり。
- 旧 `artifacts/portfolio_opt/portfolio_trials.csv`（3 券種・score 4.61）との roi3 平均差は **-7.5%** であり、**8 券種・目的関数・探索空間が異なるため直接比較不可**。
- Phase 4.A の正式 ±2% 判定は、**現行本番 params を固定した Baseline-only study（同一 8 券種パイプライン）** で W2 に実施する。

## Gate 1 向け判定

| 条件                              | W0 状態                     |
| --------------------------------- | --------------------------- |
| Soft Optuna 完走                  | **PASS**（50/50 COMPLETE）  |
| best が DOCTRINE_BOUNDS 充足      | **PASS**                    |
| Soft α=0.05 が Baseline を上回る  | **未達**（best=α=0.0）      |
| Shadow 4 週採用ゲート PASS        | **未着手**（層 A・W1 以降） |
| `best_portfolio_config.toml` 置換 | **見送り**                  |

## 次アクション

1. W1 以降: 現行本番 TOML + `doctrine_alpha=0.05` Shadow で forward 4 週採用ゲート（Gate 1 §3.1.1）
2. W2: Baseline-only Optuna（α=0 固定）で Phase 4.A ±2% を同一パイプラインで再検証
3. Soft が Shadow でも未改善の場合: runbook §4.6 に従い Baseline 固定を合議

## 検証コマンド

```bash
uv run pytest tests/unit/analysis/test_doctrine_penalty.py -v
uv run task quality:backend
```
