# P2-8 Step7 実値連携検証（2026-03-31）

## 目的

`profitability_runner -> build_meta_dataset -> meta_model_runner -> mvp_weekly_summary`
の 1 系統を再実行し、`runtime_correction_monitoring` が固定 30 分補完ではなく
`snapshot_minutes_before` 由来の分布を持つことを確認する。

## 実行

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21_w13/20260330-222617/predictions.csv \
  --config configs/backtest/unified_opt_best_t67_fsd21_w13.toml \
  --output-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv \
  --return-clip-max 20.0

uv run task analysis:run-weekly-pipeline -- \
  --week-label 2026w13 \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --single-race-selector-mode milp \
  --dynamic-blend-selection-path artifacts/monitoring/mvp_weekly/2026w13_dynamic_weight_selection.json \
  --runtime-correction-profile-path configs/runtime_correction/balanced.toml \
  --continue-on-primary-stop
```

## 検証結果（w13）

- `artifacts/monitoring/mvp_weekly/2026w13_predictions_meta_week.csv` に
  `computed_minutes_before` / `applied_minutes_before` が出力された。
- `applied_minutes_before` の上位分布:
  - `29`: 226
  - `32`: 209
  - `30`: 195
  - `31`: 182
  - `28`: 120
  - `33`: 41
  - `27`: 13
- `computed_minutes_before` は今回 `applied` と同値であり、`computed_applied_gap_mean_abs=0.0`。
- `artifacts/monitoring/mvp_weekly/2026w13.json` の `runtime_correction_monitoring` で
  `runtime_data_available=true` を確認した。

## 解釈

固定 30 分補完のみの状態から、`snapshot_minutes_before` に基づく実値分布へ移行できた。
今回の `w13` はすべて `t30` バケット内（<=45分）であるため、
`runtime_minute_bucket_ratios` は `t30=1.0` のままである。

## 追加検証（w11/w12）

同一構成で `run_weekly_pipeline` を `2026w11` / `2026w12` に対して再実行した。

- `2026w11` の `applied_minutes_before` 上位分布:
  - `31`: 257
  - `29`: 239
  - `30`: 187
  - `32`: 186
  - `28`: 112
  - `33`: 57
- `2026w12` の `applied_minutes_before` 上位分布:
  - `29`: 311
  - `31`: 202
  - `32`: 179
  - `28`: 163
  - `30`: 135
  - `33`: 23

`mvp_weekly/2026w11.json` と `mvp_weekly/2026w12.json` の
`runtime_correction_monitoring.runtime_data_available=true` を確認した。

## 判定

`w11-w13` で snapshot 分前由来の runtime 監査値を確認できたため、
Step7 の「週次 JSON へ runtime 補正監査を追加する」は達成済みと判定する。
