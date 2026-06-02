# 単体レース: 点数グリッド比較（少数 vs 多点）実行ガイド

Status: **手順正本**（2026-06-02 更新: 標準主軸）  
親計画: [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md)（Phase 0A）

| 証跡                                                                                                           | 条件                         |
| -------------------------------------------------------------------------------------------------------------- | ---------------------------- |
| [`single_race_ticket_count_sweep_standard_20260602.md`](./single_race_ticket_count_sweep_standard_20260602.md) | **標準**（本ガイド §3 正本） |
| [`single_race_ticket_count_sweep_20260602.md`](./single_race_ticket_count_sweep_20260602.md)                   | 付録: 積極 + 1,500 円        |

## 1. 目的

同一 `predictions.csv`・同一決済データのもとで、`single_race_max_tickets_total`（レースあたり点数上限）を変えたときの次を長期比較する。

- 期待利益（`mean_expected_profit_sum`）
- 実現損益・ROI・Max DD（`--with-settlement` 時）
- 平均点数・集中度

**正本**: 戦術プリセットは標準（週次 TOML）を基準とするため、多点効果の主判定は **`--pro-race-tactic` なし** で行う。積極 + 1,500 円は PRO 付録（§4）。

## 2. 前提

| 項目           | 推奨パス                                                                        |
| -------------- | ------------------------------------------------------------------------------- |
| predictions    | `artifacts/backtest/unified_opt_best_t67_fsd21/20260405-102856/predictions.csv` |
| 連系払戻 CSV   | `artifacts/backtest/settlement_payouts_supplement_t67_20260405.csv`             |
| portfolio TOML | `artifacts/portfolio_opt/best_portfolio_config.toml`                            |

`run_single_race_opt_experiments.py` は `load_params_from_toml` 経由で **予算正本**（`configs/portfolio/budget_profile_5000_180000.toml`）をマージする。`predictions.csv` に `race_date` 列があると、決済 DD を日次集計できる。

## 3. フル期間（標準・正本）

- **戦術**: なし（`standard` = 週次 TOML、`TacticProfile` / `apply_tactic_stake_policy` 非適用）
- **予算**: 正本マージ（`max_bet_per_race` = 5,000 円）。`--single-race-budget-jpy` は付けない
- **選抜**: `greedy`（TOML `or_hit=3520`・標準に近い）と `milp` + `or_hit=0`（上限のみの対照）の 2 系統
- **点数グリッド**: 3, 4, 6, 8, 10, 12, 15

```bash
uv run python scripts/run_single_race_opt_experiments.py \
  --predictions artifacts/backtest/unified_opt_best_t67_fsd21/20260405-102856/predictions.csv \
  --portfolio-config-path artifacts/portfolio_opt/best_portfolio_config.toml \
  --selector-modes greedy,milp \
  --lgbm-weights 1.0 \
  --with-settlement \
  --settlement-payouts-csv artifacts/backtest/settlement_payouts_supplement_t67_20260405.csv \
  --objective-or-hit-weights 3520,0 \
  --max-tickets-total-grid 3,4,6,8,10,12,15 \
  --dd-initial-capital-jpy 100000 \
  --output-json artifacts/backtest/single_race_ticket_count_sweep_standard_20260602.json
```

taskipy:

```bash
uv run task analysis:single-race-ticket-count-sweep
```

所要: レース数 ~9,000 × グリッド 28 セル（7 点数 × 2 `or_hit` × 2 selector）— 三十数分〜1時間程度（環境依存）。`milp` + `or_hit=3520` は内部で貪欲に落ちるため `greedy`+3520 と重複しうる。

## 4. 付録（積極 + 1,500 円）

PRO 本番に近い条件。主判定には使わない。

```bash
uv run task analysis:single-race-ticket-count-sweep-aggressive
```

## 5. ホールドアウトのみ

```bash
uv run python scripts/run_single_race_opt_experiments.py \
  ...（§3 と同じ、--pro-race-tactic なし） \
  --race-date-gte 2026-02-01 \
  --output-json artifacts/backtest/single_race_ticket_count_sweep_standard_holdout_20260602.json
```

## 6. 出力 JSON の読み方

各 `runs[]` 要素:

| フィールド                               | 意味                                                |
| ---------------------------------------- | --------------------------------------------------- |
| `max_tickets_total`                      | そのセルの点数上限                                  |
| `selector_mode`                          | `greedy` / `milp`                                   |
| `objective_or_hit_weight`                | 3520 = TOML 既定 OR 目的、`0` = MILP 期待利益最大化 |
| `pro_race_tactic`                        | `null` = 標準                                       |
| `summary.mean_ticket_count`              | 実際に採用された平均点数                            |
| `summary.mean_expected_profit_sum`       | 期待利益（モデル内）                                |
| `summary.mean_realized_profit_jpy`       | 決済コホートのレース平均実現損益                    |
| `summary.roi_realized_settlement_cohort` | 総払戻 / 総投資                                     |

**判定のすすめ（標準）**:

1. `selector_mode=greedy` かつ `objective_or_hit_weight=3520` で `max_tickets_total` を横軸にプロット（運用近似）
2. `selector_mode=milp` かつ `objective_or_hit_weight=0` で上限感度のみを見る
3. 平均点数が上限とともに増えるか。増えない場合は予算・Kelly 固定額・候補プールを疑う

## 7. 解釈上の注意

- 標準では **8 券種**・`quinella_pair_topk=8` 等が効く（積極の券種 ✗ マトリクスとは別）
- `--pro-race-tactic aggressive` 時のみ `apply_tactic_stake_policy` が効く
- 分散戦術（v2）は標準の多点版ではない。比較は `--pro-race-tactic diversify` を別ランで行う

## 8. 多点差の一時可視化（ストレスプロファイル）

上限だけでは点数が動かない場合、**本番外**のレバー束で差を見る。

```bash
uv run task analysis:single-race-multi-ticket-stress-sweep
```

| レバー         | stress 時の典型値                                             |
| -------------- | ------------------------------------------------------------- |
| EV 閾値        | 全券種 **-0.05** シフト                                       |
| 候補           | `pair_topk=10`                                                |
| 1 点上限       | `kelly_max_bet_per_ticket=350`                                |
| 目的           | `or_hit=600`, `ticket_count_weight=0.5`, 貪欲                 |
| ゲート追い込み | `min_distinct=3`, `min_tickets=2`（`--enforce-tactic-gates`） |
| 予算消化       | `--scale-stakes-to-budget`（既定 ON）                         |

証跡: [`single_race_multi_ticket_stress_20260602.md`](./single_race_multi_ticket_stress_20260602.md)

## 9. 関連

- 標準候補実験（Phase 1）: [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md)
- `scripts/run_single_race_opt_experiments.py`
- `docs/analysis/evidence/single-race-opt-deep-optimization-20260331.md`
- `docs/analysis/evidence/tactic_preset_redesign_oof_20260530.md`
