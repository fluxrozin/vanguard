# P2-8 Step6 runtime profile shadow 比較（2026-03-31）

## 目的

`baseline / balanced / conservative` の 3 つの runtime 補正プロファイルで
`w11-w13` の週次 shadow 比較を実行し、`roi_proxy_corrected` と `n_bets` の差分を確認すること。

## 実行コマンド

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --shadow-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml \
  --week-labels 2026w11,2026w12,2026w13 \
  --runtime-correction-profile-path configs/runtime_correction/baseline.toml \
  --comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p28_step6_baseline_20260331

uv run task analysis:run-weekly-shadow-batch -- \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --shadow-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml \
  --week-labels 2026w11,2026w12,2026w13 \
  --runtime-correction-profile-path configs/runtime_correction/balanced.toml \
  --comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p28_step6_balanced_20260331

uv run task analysis:run-weekly-shadow-batch -- \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --shadow-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml \
  --week-labels 2026w11,2026w12,2026w13 \
  --runtime-correction-profile-path configs/runtime_correction/conservative.toml \
  --comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p28_step6_conservative_20260331
```

## 結果

3 実行の `summary.csv` は同一であり、差分は発生しなかった。

- baseline: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p28_step6_baseline_20260331/summary.csv`
- balanced: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p28_step6_balanced_20260331/summary.csv`
- conservative: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p28_step6_conservative_20260331/summary.csv`

要約値（共通）:

- `mean_delta_roi_proxy_corrected_vs_primary = 0.0`
- `mean_delta_n_bets_vs_primary = -0.666666...`
- `decision = 保留(週数不足)`

## 解釈

`run_weekly_shadow_batch.py` は `--runtime-correction-profile-path` を受け取りログには残るが、
現行の週次評価指標（`metrics_t30` 起点）には runtime 補正の `f(n, odds_band)` がまだ反映されない。
このため、profile を切り替えても現時点では同一結果になる。

## 次アクション

Step6 を完了させるには、週次評価に `f(n, odds_band)` を反映する replay 指標
（`runtime_minute_bucket` / `odds_band` 単位の補正後 ROI・件数）を追加し、
同じ 3 profile を再比較する必要がある。
