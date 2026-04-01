# P2-8 runtime profile replay（t30 差分候補, 2026-03-31）

## 目的

- `w11-w13` が実質 `t30` 帯に集中する状況でも比較可能なように、`t30` 側へ差分を持つ候補 profile を追加し、Step6 の初期係数推奨値を絞り込む。

## 追加候補

- `configs/runtime_correction/balanced_t30.toml`
- `configs/runtime_correction/conservative_t30.toml`

## 実行

```bash
uv run python scripts/evaluate_runtime_profile_replay.py \
  --week-labels 2026w11,2026w12,2026w13 \
  --runtime-profile-path configs/runtime_correction/baseline.toml \
  --runtime-profile-path configs/runtime_correction/balanced.toml \
  --runtime-profile-path configs/runtime_correction/conservative.toml \
  --runtime-profile-path configs/runtime_correction/balanced_t30.toml \
  --runtime-profile-path configs/runtime_correction/conservative_t30.toml \
  --output-path artifacts/monitoring/mvp_weekly/runtime_profile_replay_summary_t30_candidates_20260331.json
```

## 結果

- `n_bets` は全 profile で同値（平均 54.0, 最小 52）であった。
- `mean_roi_runtime` は以下であった。
  - `baseline` / `balanced` / `conservative`: `0.725844`
  - `balanced_t30`: `0.717950`
  - `conservative_t30`: `0.716360`
- `late_ratio` は全 profile・全週で `0.0` であった。
- replay 出力 JSON へ `ranking_by_mean_roi_runtime` と `recommended_profile` を追加し、同一ポリシーで再現可能な推奨判定を記録した（今回の推奨は `baseline`）。

## 判定

- Step6 の運用初期値は `baseline.toml` を暫定推奨とする。
- 理由は、比較区間で `n_bets` を維持しつつ `mean_roi_runtime` が最上位であり、保守側 `t30` 補正を入れると ROI が一貫して低下したためである。
- `t60/default` 帯の実運用カバレッジが増えた時点で再評価すること。
