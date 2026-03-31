# P3-6 週次パイプライン接続（可変重み）実装メモ（2026-03-31）

> 証跡区分: 研究トラック（P3-6 Step3）  
> 参照: `docs/analysis/evidence/p3-6-dynamic-weight-policy-20260331.md`

## 1. 目的

`run_weekly_pipeline.py` から可変重み選定結果を読込み、`mvp_weekly_summary.py` へ伝搬して
週次 JSON に監査情報を残せるようにすること。

## 2. 実装差分

1. `scripts/run_weekly_pipeline.py`
   - 追加オプション:
     - `--dynamic-blend-selection-path`
     - `--dynamic-blend-report-path`
     - `--dynamic-blend-selector-script`
     - `--dynamic-blend-roi-delta-min`
     - `--dynamic-blend-n-bets-ratio-min`
     - `--dynamic-blend-p10-delta-min`
     - `--dynamic-blend-max-drawdown-delta-min`
   - 追加処理:
     - `dynamic_blend_selection_path` を解決（直指定または report から自動生成）
     - `_run_weekly_summary()` 呼び出し時に選定 JSON パスを引き渡す
2. `scripts/mvp_weekly_summary.py`
   - 追加オプション:
     - `--dynamic-blend-selection-path`
   - 追加処理:
     - 選定 JSON から `selected_weight`, `roi_delta`, `n_bets_ratio`, `selection_reason` 等を抽出
     - 週次 JSON の `dynamic_blend_monitoring` へ格納

## 3. スモークテスト

1. 実行:
   - `uv run python scripts/mvp_weekly_summary.py --week-label 2026w13_dyn_test --run-meta-path ... --correction-summary-path ... --predictions-path ... --dynamic-blend-selection-path artifacts/models/p3_5_predictions_redesign/20260331-102502/dynamic_weight_selection.json`
2. 出力:
   - `artifacts/monitoring/mvp_weekly/2026w13_dyn_test.json`
3. 確認:
   - `single_race_opt_monitoring` と並列で `dynamic_blend_monitoring` が出力されることを確認した。

## 4. 次ステップ

1. `P3-6 Step4` として、primary/shadow 並走で可変重み接続 PoC を実施する。
2. 週次比較レポートで `roi_proxy_corrected` / `n_bets` / `recommended_action` への副作用を確認する。
