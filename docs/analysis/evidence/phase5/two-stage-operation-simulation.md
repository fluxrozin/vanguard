# E-20 フェーズ5（T-60/T-30 二段運用統合シミュレーション）証跡

## 1. 目的

`T-60` 単体では `n_bets` が採用ゲートに届かず、`T-30` 単体では運用停止条件による件数減衰が大きい。  
本証跡では、`T-60 preview + T-30 execute` の統合運用で `ROI/DD/bets` を同時に満たせるかを検証した。

## 2. 追加実装

1. `src/vanguard/analysis/two_stage_operation_simulator.py` を追加した。
2. `pyproject.toml` に `analysis:two-stage-sim` タスクを追加した。
3. 同一馬券キー（`race_id + horse_number`）の重複処理を `dedupe_mode` で切替可能にした。
4. 停止ルールの適用範囲を `stop_scope`（`global` / `t60_only` / `t30_only`）で切替可能にした。

## 3. 入力固定

- T-60:
  - `artifacts/meta_model/meta_model_t503_2024_2025_t5_v3/20260309-205153/bets_detail.csv`
  - `artifacts/meta_model/meta_model_t503_2024_2025_t5_v3/20260309-205153/run_meta.json`
- T-30:
  - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_v1/20260309-201249/bets_detail.csv`
  - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_v1/20260309-201249/run_meta.json`

## 4. 実行結果

### 4.1 比較サマリ

| ケース  | dedupe_mode | stop_scope | stop閾値(loss/streak) | n_bets |    roi | max_drawdown | deduped_count | blocked_by_global_stop | 判定           |
| ------- | ----------- | ---------- | --------------------- | -----: | -----: | -----------: | ------------: | ---------------------: | -------------- |
| A       | prefer_t30  | global     | -0.03 / 6             |    103 | 1.2648 |      -0.0068 |            12 |                    181 | 件数不足       |
| B       | skip        | t60_only   | -0.03 / 6             |    149 | 1.0885 |      -0.0107 |            12 |                    135 | 件数不足(僅差) |
| C       | prefer_t30  | t60_only   | -0.03 / 6             |    153 | 1.1050 |      -0.0107 |            12 |                    131 | 採用候補       |
| D(診断) | skip        | global     | -1.01 / 99            |    284 | 1.0731 |      -0.0107 |            12 |                      0 | 緩和診断用     |

### 4.2 主要出力

- ケースA:
  - `artifacts/two_stage/t60_t30_union_20260309_prefer_t30_global/run_meta.json`
- ケースB:
  - `artifacts/two_stage/t60_t30_union_20260309_skip_t60scope/run_meta.json`
- ケースC:
  - `artifacts/two_stage/t60_t30_union_20260309_prefer_t30_t60scope/run_meta.json`
- ケースD:
  - `artifacts/two_stage/t60_t30_union_20260309_relaxed/run_meta.json`

## 5. 解釈

1. 二段統合自体は有効であり、`dedupe` と `stop_scope` の設計で `n_bets` が大きく変動する。
2. 停止を `global` にすると件数が急減し、統合の利点を打ち消す。
3. 初期運用の安全側設定としては `prefer_t30 + t60_only` が最もバランスがよい。
4. 同条件で `n_bets=153`、`roi=1.1050`、`max_drawdown=-0.0107` を満たしたため、統合運用の暫定候補とする。

## 6. 結論

`T-60` は単体採用よりも、`T-30` との二段統合で価値を発揮する。  
本証跡時点の暫定採用条件は以下とする。

- `dedupe_mode = prefer_t30`
- `stop_scope = t60_only`
- 停止閾値は既存運用値（`daily_stop_loss_rate=-0.03`, `daily_stop_consecutive_losses=6`）を維持

この条件で `n_bets>=150` と `roi_proxy_corrected>=1.00` を同時に満たすため、次段は `T60-04` 運用設計へ進める。

## 7. 実装スモーク（meta_model_runner 統合後）

`meta_model_runner` 本体へ `operation_mode/operation_lane/dedupe_mode/stop_scope` を組み込んだ後、
実ランを 2 本直列実行して、設定連携と監査項目の出力を確認した。

- 実行:
  1. `uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t503_2024_2025_t5_v3_two_stage_t60.toml`
  2. `uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_two_stage_t30.toml`
- 出力:
  - `artifacts/meta_model/meta_model_t503_2024_2025_t5_v3_two_stage_t60/20260309-211243/run_meta.json`
  - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_two_stage_t30/20260309-211256/run_meta.json`
- 確認:
  - `best_scenario.deduped_count` が `12` で出力された。
  - `operation_checks.global_state_blocked_races` が `0` で出力された。
  - 二段統合シミュレーション再実行で `n_bets=341`, `roi=0.9862`（同日サンプル）となり、実装は成立するが成績は入力窓依存である。

## 8. T-30再最適化（T-60固定）追試

`meta_model_optimizer.py` に `two_stage` 設定を追加し、`T-60` 固定ベットとの統合指標を
目的関数に含めた `T-30` 再探索を実施した。

- 最適化設定:
  - `configs/backtest/meta_model_optimizer_t503_two_stage_t30_reopt_v1.toml`
  - `two_stage.enabled = true`
  - `two_stage.t60_bets_path = artifacts/meta_model/meta_model_t503_2024_2025_t5_v3_two_stage_t60/20260309-211243/bets_detail.csv`
  - `dedupe_mode = prefer_t30`, `stop_scope = t60_only`
- 最適化出力:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_two_stage_t30_reopt_v1/20260309-211802/summary.json`
- best trial（30試行）:
  - `combined_n_bets = 166`
  - `combined_roi = 0.9881`
  - `combined_max_drawdown = -0.0158`
  - `deduped_count = 12`
- best params 反映ラン:
  - `configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_two_stage_t30_reopt_v1.toml`
  - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_two_stage_t30_reopt_v1/20260309-211919/run_meta.json`
- 再統合シミュレーション:
  - `artifacts/two_stage_sim/two_stage_20260309_2119_reoptv1/run_meta.json`
  - `n_bets = 342`, `roi = 0.9879`, `max_drawdown = -0.0278`

所見: 本探索条件（30試行）では、`combined_n_bets >= 150` を満たす候補の中で
`combined_roi >= 1.00` は未到達であった。次段では試行数拡張と探索レンジ再設計が必要である。

## 9. T-30再最適化 v2（高ROIスナイパー探索）

`threshold` 厳格化、オッズ帯の狭域化、ROI重視の目的関数へ寄せた v2 を実施した。

- 設定:
  - `configs/backtest/meta_model_optimizer_t503_two_stage_t30_reopt_v2.toml`
  - `trigger_modes = ["absolute", "race_top1", "race_topk"]`
  - `threshold = [-0.78, -0.70]`
  - `min_odds/max_odds = [4.0-8.5] / [18-35]`
  - `best_selection_roi_weight = 0.97`
- 結果:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_two_stage_t30_reopt_v2/20260309-212243/summary.json`
  - best trial: `combined_roi = 1.2567`, `combined_n_bets = 24`, `combined_max_drawdown = -0.0062`
  - `combined_n_bets >= 150` を満たす trial は 0 件

所見: 方針自体（T-30を高精度補完へ寄せる）は正しいが、現行ゲート `combined_n_bets >= 150` と同時達成するには、
T-60 側での件数底上げ（少なくとも 150 近傍）を先行させるか、T-30 側探索に件数下限制約をより強く組み込む追加設計が必要である。

## 10. Fail-Fast 実装と評価整合修正

`meta_model_optimizer.py` に以下を追加した。

1. `two_stage.prune_under_min_bets`（`combined_min_bets` 未達 trial の `TrialPruned`）
2. `stop_scope=t60_only` 時は、`T-30` への停止条件を適用しない（`meta_model_runner` と同一ロジック）

注記: 修正前は `optimizer` 側で `T-30` に停止条件を誤適用しており、
`runner` 実行結果との差分が発生していた。修正後は評価条件を統一した。

## 11. T-30 再最適化 v3（prune 適用後）

- 設定:
  - `configs/backtest/meta_model_optimizer_t503_two_stage_t30_reopt_v3_prune_fix.toml`
- 結果:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_two_stage_t30_reopt_v3_prune_fix/20260309-213426/summary.json`
  - `pruned = 12 / 30`
  - best trial: `combined_n_bets = 318`, `combined_roi = 0.9349`, `combined_max_drawdown = -0.0380`
- 所見:
  - 評価整合後は `combined_roi >= 1.00` の候補は確認できなかった。
  - 現状の最短ボトルネックは、`T-30` の再探索より `T-60` 側ベースロードの再設計である。

## 12. T-60 再設計の探索（件数150近傍を狙う追試）

### 12.1 実施内容

1. `max_bets_per_race` を `1-2` に制約した探索を実施した。
2. `min_odds/max_odds` の探索帯を `1.2-2.8 / 12-40` に絞って再探索した。
3. 文脈特徴の影響を確認するため、`race_confidence_gap_max/race_odds_cv/race_implied_prob_std` を除去した
   `t503_2024_2025_t5_nocontext.csv` を作成し、同条件で再探索した。

### 12.2 設定と出力

- 設定:
  - `configs/backtest/meta_model_optimizer_t503_2024_2025_t5_frontier_v4.toml`
  - `configs/backtest/meta_model_optimizer_t503_2024_2025_t5_frontier_v4_nocontext.toml`
- 出力:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_2024_2025_t5_frontier_v4/20260309-214003/summary.json`
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_2024_2025_t5_frontier_v4_nocontext/20260309-214055/summary.json`

### 12.3 結果

- 文脈特徴あり best:
  - `best_n_bets = 72`, `best_roi = 1.5574`
- 文脈特徴なし best:
  - `best_n_bets = 72`, `best_roi = 1.5815`
- 共通:
  - `n_bets >= 150` を満たす候補は得られなかった。
  - `max_bets_per_race=2` 許容でも件数は 150 に届かなかった。

### 12.4 所見

提案した 3 方向は有効な診断軸であるが、現データ窓では効率的フロンティアが
`high ROI / low bets` 側に強く偏っている。  
したがって、`T-60` を 150 近傍へ押し上げるには、閾値・オッズ帯の微調整ではなく、
`T-60` 専用で件数を増やせる新特徴量（例: 時点間オッズ変化率やレース内相対指標）の追加が必要である。

## 13. T-60 追加特徴量（v1）追試

### 13.1 実装

`src/vanguard/analysis/build_meta_dataset.py` に以下の相対特徴量を追加した。

- `odds_t30_log`
- `confidence_gap_rank_pct`
- `implied_prob_rank_pct`
- `base_ev_rank_pct`
- `gap_to_race_confidence_gap_max`
- `race_confidence_gap_p75`
- `race_confidence_gap_p90`
- `pred_proba_zscore_race`
- `confidence_gap_zscore_race`
- `race_confidence_gap_top2_spread`

### 13.2 追加検証

既存 `t5` データに同等特徴を付与した検証用データを作成し、最適化を実行した。

- 生成データ:
  - `artifacts/meta_dataset/t503_2024_2025_t5_enriched_v1.csv`
- 設定:
  - `configs/backtest/meta_model_optimizer_t503_2024_2025_t5_enriched_v1.toml`
- 出力:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_2024_2025_t5_enriched_v1/20260309-214636/summary.json`

### 13.3 結果

- best trial:
  - `best_roi = 1.5574`
  - `best_n_bets = 72`
- 80 trial 全体でも `n_bets >= 150` の候補は得られなかった。

所見: 追加したレース内相対特徴は ROI 側の上限改善には寄与し得るが、
件数フロンティア（150近傍）を外側へ押し広げる効果は確認できなかった。

## 14. T-60 時点間差分特徴（v2）追試

### 14.1 実装

`src/vanguard/analysis/build_meta_dataset.py` に、主スナップショットとの差分特徴を追加した。

- CLI 追加:
  - `--secondary-odds-snapshot`（例: `t6`）
- 追加特徴:
  - `odds_secondary`
  - `implied_prob_secondary`
  - `odds_delta_abs`
  - `odds_delta_ratio`
  - `implied_prob_delta`
  - `confidence_gap_secondary`
  - `confidence_gap_delta`

### 14.2 追加検証

`T-60 (t5)` を主系列、`T-30 (t6)` を副系列として差分付きデータを生成し、同一探索空間で最適化した。

- 生成データ:
  - `artifacts/meta_dataset/t503_2024_2025_t5_enriched_v2.csv`
  - `artifacts/meta_dataset/t503_2024_2025_t5_enriched_v2.summary.json`
- 設定:
  - `configs/backtest/meta_model_optimizer_t503_2024_2025_t5_enriched_v2.toml`
- 出力:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_2024_2025_t5_enriched_v2/20260309-220021/summary.json`

### 14.3 結果

- best trial:
  - `best_roi = 1.5574`
  - `best_n_bets = 72`
- 80 trial 全体でも `n_bets >= 150` の候補は得られなかった。

所見: `T-60` と `T-30` の時点差分を導入しても、今回の探索帯では件数フロンティアは拡張されなかった。
次段では、探索空間の再配分（`trigger_topk` 上限拡張、`daily_top_ratio` 下限緩和）と、
二段目的（`combined_n_bets` 制約付き）での同時最適化を組み合わせる必要がある。

## 15. 二段同時最適化（T-60再探索 / T-30固定）

### 15.1 実装

`src/vanguard/analysis/meta_model_optimizer.py` の `two_stage` を拡張し、
従来の `T-30最適化（T-60固定）` に加えて `T-60最適化（T-30固定）` を可能にした。

- 追加設定:
  - `two_stage.reference_bets_path`
  - `two_stage.reference_lane`（`t60|t30`）
  - `two_stage.optimize_lane`（`t30|t60`）
- 互換性:
  - 既存 `two_stage.t60_bets_path` は後方互換として維持

### 15.2 追加検証

- 最適化設定:
  - `configs/backtest/meta_model_optimizer_t503_two_stage_t60_reopt_v1.toml`
  - `reference_lane = "t30"`, `optimize_lane = "t60"`
  - 参照ベット: `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_two_stage_t30_reopt_v1/20260309-211919/bets_detail.csv`
- 最適化出力:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_two_stage_t60_reopt_v1/20260309-220420/summary.json`
- best params 反映ラン:
  - `configs/backtest/meta_model_t503_two_stage_t60_reopt_v1_best.toml`
  - `artifacts/meta_model/meta_model_t503_two_stage_t60_reopt_v1_best/20260309-220559/run_meta.json`
- 統合再計算:
  - `artifacts/two_stage_sim/two_stage_20260309_t60_reopt_v1/run_meta.json`

### 15.3 結果

- optimizer best（combined 指標）:
  - `best_combined_n_bets = 364`
  - `best_combined_roi = 1.0539`
  - `best_combined_max_drawdown = -0.0278`
- runner + simulator 再現:
  - `n_bets = 364`
  - `roi = 1.0539`
  - `max_drawdown = -0.0278`

所見: `T-60` 側を「少数高ROI」へ再設計し、`T-30` を基礎件数として固定する二段同時最適化で、
採用ゲート（`n_bets>=150`, `roi>=1.00`, `max_drawdown>=-0.20`）を同時に満たす候補を再現できた。

## 16. 参照レーン差替え頑健性チェック（T-60 best 固定）

### 16.1 実施内容

`T-60` best パラメータを固定し、`reference_bets_path` の `T-30` を 3 ケースで差し替えた。

1. `t30_reopt_v1`（最適化時に固定した参照）
2. `t30_baseline`（初期二段実行）
3. `t30_reopt_v3_prune_best`（別探索の高件数側）

### 16.2 設定と出力

- 追加 runner 設定:
  - `configs/backtest/meta_model_t503_two_stage_t60_reopt_v1_ref_t30_baseline.toml`
  - `configs/backtest/meta_model_t503_two_stage_t60_reopt_v1_ref_t30_reopt_v3.toml`
- 出力:
  - `artifacts/two_stage_sim/two_stage_20260309_t60_reopt_v1/run_meta.json`
  - `artifacts/two_stage_sim/two_stage_20260309_t60_reopt_v1_ref_baseline/run_meta.json`
  - `artifacts/two_stage_sim/two_stage_20260309_t60_reopt_v1_ref_reopt_v3/run_meta.json`

### 16.3 結果

| 参照T-30ケース       | n_bets |    roi | max_drawdown |
| -------------------- | -----: | -----: | -----------: |
| reopt_v1（固定参照） |    364 | 1.0539 |      -0.0278 |
| baseline             |    341 | 0.9862 |      -0.0230 |
| reopt_v3             |    364 | 0.9343 |      -0.0295 |

### 16.4 所見

`T-60` best は参照 `T-30` 分布に強く依存しており、`reopt_v1` 参照ではゲート通過するが、
`baseline` と `reopt_v3` 参照では `roi >= 1.00` を満たさない。  
従って、この候補は「単点最適解」であり、現時点では運用採用に十分な頑健性を満たさない。

## 17. 方針同期（T-30主軸維持）

本証跡は二段運用検証として保持し、運用正本は `T-30 (snapshots.t6)` を主軸として維持する。
