# 標準プリセット置換候補 — 実行 Runbook

Status: **手順正本**（2026-06-02）  
計画: [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md)

## 1. 前提

| 項目                               | パス                                                                               |
| ---------------------------------- | ---------------------------------------------------------------------------------- |
| OOF 予測（2023–2024）              | `artifacts/baseline/oof_predictions_2023_2024.csv`                                 |
| OOF 予測（2024–2025）              | `artifacts/baseline/oof_predictions_2024_2025.csv`                                 |
| 連系払戻（既存）                   | `artifacts/monitoring/preset_backtest_milp_settlement/settlement_supplement_*.csv` |
| portfolio TOML                     | `artifacts/portfolio_opt/best_portfolio_config.toml`                               |
| 単体グリッド用 predictions（任意） | `artifacts/backtest/unified_opt_best_t67_fsd21/20260405-102856/predictions.csv`    |

初回のみ DB から supplement を作る場合は `--export-settlement` を付ける（下記 Phase 1）。

---

## 2. Phase 1 — 4 戦術 + 候補（本流）

### 2.1 推奨 3 ラン

```bash
# A: 正本予算・v1 と v2 併記
uv run task analysis:build-preset-experiment-comparison

# B: 全プリセット 3,000 円（公平比較）
uv run task analysis:build-preset-experiment-comparison-budget3000

# C: 全 5,000 円（候補 v2 の予算スライド確認）
uv run task analysis:build-preset-experiment-comparison-budget5000
```

| ラン | 出力 JSON                                                                       |
| ---- | ------------------------------------------------------------------------------- |
| A    | `artifacts/monitoring/preset_experiment_comparison_v2_20260602.json`            |
| B    | `artifacts/monitoring/preset_experiment_comparison_v2_budget3000_20260602.json` |
| C    | `artifacts/monitoring/preset_experiment_comparison_v2_budget5000_20260602.json` |

### 2.2 CLI オプション

```bash
uv run python scripts/build_preset_experiment_comparison.py --help
```

| オプション                    | 意味                                |
| ----------------------------- | ----------------------------------- |
| `--candidate-versions v2`     | 候補 v2 のみ（既定 task は `both`） |
| `--candidate-versions both`   | v1 + v2                             |
| `--normalize-budget-jpy 3000` | 4 戦術も同額予算                    |
| `--max-races-per-window 200`  | スモーク                            |
| `--exclude-candidate`         | 4 戦術のみ                          |

### 2.3 出力 JSON の読み方

`presets[]` の各要素:

| フィールド                          | 意味                           |
| ----------------------------------- | ------------------------------ |
| `roi` / `hit_rate` / `max_drawdown` | 従来のダッシュボード比較と同型 |
| `mean_tickets_per_bet_race`         | BET レースあたり平均点数       |
| `mean_budget_utilization`           | 平均投資 ÷ `race_budget_jpy`   |
| `pct_races_in_target_tickets`       | 6〜10 点に入ったレース比率     |
| `race_budget_jpy`                   | そのプリセットのレース予算     |
| `selector_mode`                     | `greedy` / `milp` 等           |
| `experiment_flags`                  | ゲート追い込み・scale 等       |

ルートの `candidate` オブジェクトに v2 の理論 cap（3k/5k）がある。

---

## 3. Phase 0A — 上限グリッド（標準 TOML）

計画上的には **Phase 1 の前提**。未実施なら先に実行する。

```bash
uv run task analysis:single-race-ticket-count-sweep
```

証跡: [`single_race_ticket_count_sweep_standard_20260602.md`](./single_race_ticket_count_sweep_standard_20260602.md)

積極 + 1,500 円（付録）:

```bash
uv run task analysis:single-race-ticket-count-sweep-aggressive
```

---

## 4. Phase 0B — 多点ストレス（本番外）

```bash
uv run task analysis:single-race-multi-ticket-stress-sweep
```

証跡: [`single_race_multi_ticket_stress_20260602.md`](./single_race_multi_ticket_stress_20260602.md)

---

## 5. 既存 4 戦術 BT（参考）

ダッシュボード用・係数決定には使わない（層 O 参考）。

```bash
uv run task analysis:build-preset-backtest-milp
```

出力: `artifacts/monitoring/preset_backtest_milp.json`

---

## 6. Phase 2 — 候補 v3 チューニング

計画 §7 · 証跡: [`candidate_v3_tune_20260602.md`](./candidate_v3_tune_20260602.md)

```bash
uv run task analysis:tune-candidate-v3-baseline
uv run task analysis:tune-candidate-v3-grid-quick
uv run task analysis:tune-candidate-v3-optuna
uv run task analysis:tune-candidate-v3-optuna-2stage
uv run task analysis:tune-candidate-v3-grid-rebalance
uv run task analysis:tune-candidate-v3-grid-tracks
uv run task analysis:build-preset-experiment-comparison-v3
```

| タスク           | 出力 JSON                                                             |
| ---------------- | --------------------------------------------------------------------- |
| `grid-tracks`    | `artifacts/monitoring/candidate_v3_tune_three_tracks_20260602.json`   |
| `grid-rebalance` | `artifacts/monitoring/candidate_v3_tune_grid_rebalance_20260602.json` |
| `comparison-v3`  | `artifacts/monitoring/preset_experiment_comparison_v3_20260602.json`  |

スモーク: 各コマンドに `--max-races-per-window 400` を付与する。

### 6.1 標準 vs v3 長期比較（2 プリセットのみ）

証跡: [`standard_v3_longterm_comparison_20260602.md`](./standard_v3_longterm_comparison_20260602.md)

```bash
uv run task analysis:build-standard-v3-longterm-comparison
```

| 出力                                                                 | 内容                            |
| -------------------------------------------------------------------- | ------------------------------- |
| `artifacts/monitoring/standard_v3_longterm_comparison_20260602.json` | 合算・窓別・月次・券種別・差分  |
| `docs/analysis/evidence/standard_v3_longterm_comparison_20260602.md` | サマリ（`--write-md` で再生成） |

4 戦術を含めない専用 BT。比較定義は証跡 §4 を参照すること。

---

## 7. トラブルシュート

| 症状            | 対処                                                                                     |
| --------------- | ---------------------------------------------------------------------------------------- |
| OOF CSV が無い  | `artifacts/baseline/` に 2 窓があるか確認                                                |
| supplement 無し | `--export-settlement` または既存 CSV を `preset_backtest_milp_settlement/` に配置        |
| 所要長い        | `--max-races-per-window` でスモーク後フルラン                                            |
| 候補だけ試す    | `--candidate-versions v2 --exclude-candidate` は不可。4 戦術のみは `--exclude-candidate` |

---

## 8. 品質

docs 編集後:

```bash
uv run task docs:lint && uv run task docs:format:check
```

Python 変更後:

```bash
uv run task quality:backend
```
