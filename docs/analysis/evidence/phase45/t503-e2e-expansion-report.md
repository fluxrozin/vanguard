# E-15 フェーズ4.5 T4.5-03 E2E拡張検証（2026-03-09）

> 証跡区分: 実験結果サマリ  
> 正本参照: `docs/analysis/roadmap.md`

## 1. 目的

Vanguard の `T4.5-03` において、`roi_slippage_3pct` を維持したまま `n_bets >= 150` を達成するため、以下を同時に検証した。

1. メタモデル本体の E2E 最適化（LightGBMRegressor + 執行トリガー同時探索）
2. 執行トリガーの網拡張（`race_topk<=5`, `daily_top_ratio<=0.40`）
3. 制約分離（`daily_top_ratio` 時の絶対閾値無効化）
4. 件数上限の緩和（`max_bets_per_race` を探索対象化）

## 2. 変更実装

### 2.1 `build_meta_dataset.py`

- 既存の馬単体特徴に加え、レース文脈特徴を追加した。
  - `base_pred_proba_rank`
  - `race_confidence_gap_max`
  - `race_implied_prob_std`
  - `race_odds_cv`

### 2.2 `meta_model_optimizer.py`

- E2E で学習・執行を同時探索する構成を維持しつつ、探索空間を拡張した。
  - `trigger_topk_max=5`
  - `daily_top_ratio_max=0.40`
  - `max_bets_per_race` を trial ごとに探索（`1..3`）
- `trigger_mode="daily_top_ratio"` のとき、`threshold` は固定値 `-0.99` を採用し、相対評価モードとして運用した。

### 2.3 `meta_model_runner.py`

- `evaluate_meta_scenario()` を以下に変更した。
  - `daily_top_ratio` では `pred_return > threshold` の事前足切りを行わない
  - `race_topk` は `max_bets_per_race` で上限制約する
  - `daily_top_ratio` でも最終的に race 単位の `max_bets_per_race` 上限を適用する

## 3. 実行条件

- 入力データ:
  - `artifacts/meta_dataset/t503_enriched_2024_2025.csv`
- 最適化設定:
  - `configs/backtest/meta_model_optimizer_t503_2024_2025.toml`
- trial 数:
  - 50
- 乱数:
  - `seed=42`
- 並列制御:
  - `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`

## 4. 実行結果

### 4.1 Run-A（網拡張 + 文脈特徴追加）

- 出力:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_2024_2025_v1/20260309-091732`
- best:
  - `trigger_mode=race_topk`, `trigger_topk=3`, `threshold=-0.9385`
  - `roi3_best=1.1424`
  - `best_n_bets=108`
- 集計:
  - `max_n_bets=110`
  - `trials_roi3>=1.0 = 39/50`
  - `trials_n_bets>=150 = 0/50`

### 4.2 Run-B（制約分離 + `max_bets_per_race` 探索追加）

- 出力:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_2024_2025_v1/20260309-092216`
- best:
  - `trigger_mode=absolute`, `max_bets_per_race=3`, `threshold=-0.9445`
  - `roi3_best=1.3274`
  - `best_n_bets=108`
- 集計:
  - `max_n_bets=108`
  - `trials_roi3>=1.0 = 31/50`
  - `trials_n_bets>=150 = 0/50`

### 4.3 比較表

| run   | 主要変更                                                | roi3_best | best_n_bets | max_n_bets | trials_roi3>=1.0 | trials_n_bets>=150 |
| ----- | ------------------------------------------------------- | --------: | ----------: | ---------: | ---------------: | -----------------: |
| Run-A | `topk<=5`, `daily_top_ratio<=0.40`, 文脈特徴追加        |    1.1424 |         108 |        110 |            39/50 |               0/50 |
| Run-B | `daily_top_ratio` の閾値分離 + `max_bets_per_race` 探索 |    1.3274 |         108 |        108 |            31/50 |               0/50 |

## 5. 重要インサイト

1. ROI は 3% スリッページ下でも大幅改善可能であり、メタモデルが高品質候補群を捉える能力は確認できた。
2. 一方で `n_bets` は 108〜110 で頭打ちとなり、執行パラメータ緩和だけでは `min_bets=150` に到達しない。
3. `max_bets_per_race` を探索対象化しても件数の上限は伸びず、主ボトルネックは執行ロジックではなく候補母集団の不足である。
4. ログ上 `min_train_days` は `effective=17` に自動調整され続けており、実効的な学習日数不足が順位分解能の上限を作っている可能性が高い。

## 6. 判断

- Go（継続）:
  - `T4.5-03` の E2E 最適化基盤（モデル + 執行同時探索）は有効である。
  - ROI 目標に対する改善余地は実証できた。
- No-Go（現時点採用）:
  - `n_bets>=150` を満たせず、本採用は不可である。

## 7. 次アクション

1. OOF 入力の対象期間を拡張し、メタデータセットの実効日数を増やす。
2. fold 数と学習日数を増やした状態で同一 E2E（50〜100 trial）を再実行する。
3. その上で `n_bets` と `roi3` の同時成立可否を再判定する。

## 8. 追加検証（2026-03-09: OOF拡張 + 補正係数再推定）

### 8.1 実施内容

1. 第1段 OOF を長期化
   - 設定: `configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2025.toml`
   - 出力: `artifacts/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2025_v1/20260309-094149`
2. メタデータセットを再構築
   - 出力: `artifacts/meta_dataset/t503_enriched_long_oof_2023_2025.csv`
   - サマリ: `artifacts/meta_dataset/t503_enriched_long_oof_2023_2025.summary.json`
3. `meta_model_runner.py` の `min_train_days` 下限を `30` 固定から `1` に修正
   - 疎な日次データでも設定値を尊重できるよう修正した。
4. 補正係数推定を再実行
   - 出力: `artifacts/correction_factor/correction_factor_meta_t503_long_oof_2023_2025_mintrain8/20260309-095626`

### 8.2 結果

- メタデータセット:
  - `input_rows=75745`
  - `merged_rows=7609`
  - `dropped_missing_t30=68136`
  - `race_date unique=18`（`2025-01-05`〜`2025-02-23`）
- メタモデル予測:
  - `predictions_meta rows=4522`
  - `race_date unique=10`（`2025-01-26`〜`2025-02-23`）
- 補正係数:
  - `roi_t30_overlap=0.8376`
  - `roi_confirmed_overlap=0.7208`
  - `correction_factor_point=1.1620`
  - `correction_factor_ci95=[1.1277, 1.1857]`
  - `correction_factor_conservative=1.1277`
  - `ratio_days_used=10`

### 8.3 解釈

1. 先行ランで問題だった `ratio_days_used=1` は、`min_train_days` の下限修正後に `10` まで改善した。
2. 依然として `snapshots.t6` 実データの有効日数が短く、補正係数の不確実性は残る。
3. それでも CI を伴う保守係数を算出できる状態に移行し、`roi_proxy_corrected` 運用の前提が一段階強化された。

## 9. 長期窓ゲート判定（2026-03-09）

### 9.1 実施内容

1. `build_meta_dataset.py` に `--force-predictions-odds-fallback` を追加し、`predictions.odds` を `odds_t30` 代理として長期母集団を構築した。
2. 長期代理データセットを生成した。
   - `artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.csv`
   - `output_rows=75745`
   - `used_predictions_odds_fallback=true`
3. 長期窓メタモデル評価を固定条件で実行した。
   - 設定: `configs/backtest/meta_model_t503_proxy_long_2023_2025.toml`
   - 条件: `threshold=-0.8`, `trigger_mode=absolute`, `max_bets_per_race=3`, `slippage=0.03`
   - 出力: `artifacts/meta_model/meta_model_t503_proxy_long_2023_2025_v1/20260309-100851`
4. 補正係数を長期ROIへ適用した。
   - 出力: `artifacts/correction_factor/correction_factor_meta_t503_proxy_long_gate/20260309-100906`

### 9.2 結果

- 補正係数（重複窓）:
  - `correction_factor_conservative=1.1277`
  - `ratio_days_used=10`
- 長期窓（確定オッズ代理）:
  - `n_bets_long=1426`
  - `roi_confirmed_long=0.8299`
  - `max_drawdown=-0.2555`
- 補正後:
  - `roi_proxy_corrected=0.9359`

### 9.3 判定

1. `n_bets_long>=150` は達成した。
2. `roi_proxy_corrected>=1.00` は未達である。
3. `max_drawdown` は許容上限 `-0.20` を下回った。
4. よって、現時点の `T4.5-03` は Vanguard 採用ゲート No-Go とする。

## 10. 長期窓E2E再最適化（補正後ROI目的, 2026-03-09）

### 10.1 実装

1. `meta_model_optimizer.py` の受入設定を拡張した。
   - `roi_correction_factor`
   - `use_corrected_roi_for_objective`
   - ペナルティ係数（件数/ドローダウン/ROI不足）を設定化
2. Trial 評価で `roi_corrected = roi * roi_correction_factor` を計算し、補正後ROIを目的関数へ適用可能にした。
3. 長期代理データ専用設定を追加した。
   - `configs/backtest/meta_model_optimizer_t503_proxy_long_2023_2025.toml`
   - `input_path=artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.csv`
   - `roi_correction_factor=1.1277085507263416`
   - `use_corrected_roi_for_objective=true`

### 10.2 実行結果

- 実行:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_proxy_long_2023_2025_v1/20260309-101505`
  - `trials=60`
- best trial (`#52`):
  - `trigger_mode=race_top1`
  - `threshold=-0.8926`
  - `max_bets_per_race=1`
  - `n_bets=931`
  - `max_drawdown=-0.1513`
  - `roi3_best=0.8598`
  - `roi3_corrected_best=0.9696`
- trial 全体:
  - `max roi3_corrected_best = 0.9696`
  - `roi3_corrected_best >= 1.00` の trial 数: `0/60`
  - `n_bets` 範囲: `399..2754`
  - `max_drawdown < -0.20` の trial 数: `8/60`

### 10.3 判定

1. 補正後ROIを目的関数に直接入れても、`roi_proxy_corrected>=1.00` の解は得られなかった。
2. `n_bets>=150` は全trialで満たせる一方、ROI上振れ余地が不足している。
3. 長期代理データ固定での現行探索空間において、`T4.5-03` は引き続き No-Go とする。

## 11. 探索空間再設計（オッズ制約導入, 2026-03-09）

### 11.1 実装

1. `meta_model_optimizer.py` に以下の探索軸を追加した。
   - `min_odds`（`min_odds_min..max`）
   - `max_odds`（`max_odds_min..max`）
   - `max_odds_gap_min`（`max_odds > min_odds` を担保）
2. `threshold` 探索範囲を厳格側へ再設計した。
   - `[-0.98, -0.75]`
3. 長期代理データ向け v2 設定を追加した。
   - `configs/backtest/meta_model_optimizer_t503_proxy_long_2023_2025_v2.toml`
   - `trials=80`

### 11.2 実行結果

- 出力:
  - `artifacts/meta_model_opt/meta_model_optimizer_t503_proxy_long_2023_2025_v2/20260309-125652`
- best trial (`#63`):
  - `trigger_mode=race_top1`
  - `threshold=-0.7894`
  - `min_odds=3.5`, `max_odds=75.0`
  - `n_bets=340`
  - `max_drawdown=-0.0230`
  - `roi3_best=0.9891`
  - `roi3_corrected_best=1.1154`
  - `penalty=0.0`
- 全trialサマリ:
  - `roi3_corrected_best>=1.00`: `32/80`
  - `max_drawdown>=-0.20`: `74/80`
  - `n_bets>=150`: `74/80`

### 11.3 判定

1. オッズ制約導入と閾値厳格化により、`roi_proxy_corrected>=1.00` と `n_bets>=150` と `max_drawdown>=-0.20` の同時成立解を確認した。
2. 長期代理データ固定の最適化課題としては Go 判定とする。
3. 以降は当該パラメータを固定候補として再現検証（seed差分・期間差分）へ進む。

## 12. 再現性検証（seed差分 + 期間ロール差分, 2026-03-09）

### 12.1 固定条件

- 固定パラメータ（Trial #63）:
  - `trigger_mode=race_top1`
  - `threshold=-0.7894`
  - `min_odds=3.5`
  - `max_odds=75.0`
  - LGBM: `n_estimators=742`, `learning_rate=0.03455`, `max_depth=2`, `num_leaves=17` ほか
- 補正係数:
  - `correction_factor_conservative=1.1277085507263416`
- 検証成果物:
  - `artifacts/meta_model_robustness/t503_best63_robustness_20260309/summary.json`
  - `seed_summary.csv`
  - `quarter_summary_by_seed.csv`
  - `quarter_summary_aggregate.csv`

### 12.2 Seed差分（5 seed）

- seed: `7, 21, 42, 84, 168`
- 結果:
  - `roi3_corrected` 範囲: `1.1154 .. 1.1594`
  - `n_bets` 範囲: `317 .. 340`
  - `max_drawdown` 範囲: `-0.0230 .. -0.0197`
  - 全seedで `roi3_corrected>=1.00` かつ `n_bets>=150` かつ `max_drawdown>=-0.20` を満たした。

### 12.3 期間ロール差分（四半期）

- 四半期集計（seed平均）:
  - `2024Q4`: `mean roi_corrected=1.1118`（min `1.0849`）
  - `2025Q1`: `mean roi_corrected=1.1609`（min `1.1371`）
- いずれの四半期でも補正後ROIは `1.00` を上回り、単一期間依存の崩壊は観測されない。

### 12.4 最終判定

1. Trial #63 固定戦略は seed 変動に対して頑健である。
2. 四半期分割でも補正後ROIは安定して `1.00` を超過した。
3. よって、長期代理データ運用における `T4.5-03` 最終判定は Go とする。
