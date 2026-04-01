# P2-8 runtime profile replay 評価（2026-03-31）

## 目的

- Step6 の「`runtime_minute_bucket × odds_band` 補正後指標」を週次比較に追加するため、既存 `mvp_weekly` 成果物 (`w11-w13`) から replay 指標を再計算する。
- `baseline` / `balanced` / `conservative` の 3 profile を同一執行条件で比較し、初期推奨値化の可否を確認する。

## 実装

- 追加: `scripts/evaluate_runtime_profile_replay.py`
  - 入力: `mvp_weekly/<week>.json`, `mvp_weekly/<week>_predictions_meta_week.csv`, runtime profile TOML
  - 処理:
    - `applied_minutes_before` から `t30/t60/default` バケットを再判定
    - `odds_t30` から `lt3_5/3_5_10/10_30/30_plus` を判定
    - `f(n, odds_band)` で `runtime_odds_factor`, `runtime_slippage_scale` を解決
    - 補正後 `odds_runtime_adj` を用いて、`correction_summary` の閾値・トリガー設定で bet 選抜を replay
    - `roi_runtime`, `n_bets`, `late_ratio`, selected bet のバケット分布を出力
- 出力: `artifacts/monitoring/mvp_weekly/runtime_profile_replay_summary_20260331.json`

## 実行コマンド

```bash
uv run python scripts/evaluate_runtime_profile_replay.py \
  --week-labels 2026w11,2026w12,2026w13 \
  --runtime-profile-path configs/runtime_correction/baseline.toml \
  --runtime-profile-path configs/runtime_correction/balanced.toml \
  --runtime-profile-path configs/runtime_correction/conservative.toml \
  --output-path artifacts/monitoring/mvp_weekly/runtime_profile_replay_summary_20260331.json
```

## 結果サマリ

- 3 profile とも `w11-w13` の `roi_runtime` / `n_bets` は同値であった。
- selected bet の runtime バケットは全件 `t30` であった（`t60/default=0`）。
- 平均値:
  - `mean_roi_runtime = 0.725844`
  - `mean_n_bets = 54.0`

## 解釈

- 今回の比較区間では `applied_minutes_before` が `t30` に集中しており、`balanced/conservative` で差分を持つ `t60` 側補正が発火しなかった。
- Step6 を前進させるには、`t30` 側にも差分を持つ候補 profile 追加、または `t60` カバレッジを含む週で再評価する必要がある。
