# Phase B 正規検証（profitability_runner）

## 実施内容（2026-03-23）

1. **設定**: `configs/backtest/unified_opt_phase_b_best_t67_local.toml`  
   - `artifacts/phase_b_t67_local/best_unified_config.toml`（Optuna trial 22）のモデル・オッズ帯を、正本 T67 と同一の `[run]` / `[period]` / `ev_thresholds` / `odds_slippage_rates` に載せ替えたものである。

2. **実行ログ**: `artifacts/phase_b_validation/profitability_phase_b_best.log`

3. **成果物ディレクトリ**: `artifacts/backtest/unified_opt_phase_b_best_t67_local/20260323-141026/`  
   - `decision`: **PASS**（`run_meta.json`）  
   - `scenario_summary.csv`: slippage × ev_threshold 全グリッド

4. **Slippage 感度ピボット更新**（T67 正本 run と併記）:

   ```bash
   uv run python scripts/analyze_slippage.py \
     --scenario-csvs \
       artifacts/backtest/unified_opt_best_t67_fsd21/20260322-184257/scenario_summary.csv \
       artifacts/backtest/unified_opt_phase_b_best_t67_local/20260323-141026/scenario_summary.csv \
     --output-dir artifacts/slippage_analysis
   ```

   出力: `artifacts/slippage_analysis/slippage_sensitivity_pivot.csv`（5 列 slippage + 2 trial 行）

## 次ステップ: seed 頑健性

正本 T67 と同様、採否前に複数 seed で揺らぎを見る。

```bash
uv run python scripts/run_seed_robustness.py \
  --config configs/backtest/unified_opt_phase_b_best_t67_local.toml \
  --seeds "0,7,42,123,456" \
  --output-dir artifacts/robustness
```

再開時は `operations-guide.md` の Phase B 近傍を参照する。

## 比較の注意

- Phase B の Optuna 目的は **e2e の合成スコア**であり、`ev_threshold=0.34`・`slippage=3%` の ROI 単体では正本 T67 に劣る行がある。  
- ピボット上では **5% slippage 付近の selection_score** 等で Phase B 行が有利なセルがある。採用は運用 slippage 仮定とゲートに合わせて判断する。
