# P3-5 固定重み評価（2026-03-31）

> 証跡区分: 研究トラック（P3-5 固定運用評価）  
> 参照: `docs/analysis/evidence/p3-5-predictions-repro-20260331.md`

## 1. 目的

再設計 v4 の候補重みについて、固定重み運用（単一値）での再現性を確認すること。

## 2. 入力

1. `artifacts/models/p3_5_predictions_redesign/repro_20260331/*/redesign_report.json`
2. 評価出力:
   - `artifacts/backtest/p3_5_predictions_fixed_weight_03_repro_20260331.json`

## 3. 固定 `w=0.3` の結果

1. `n_runs=5`
2. `n_pass=4`（`pass_rate=0.8`）
3. `mean_roi_delta=+0.0649`
4. 失敗 run:
   - `unified_opt_best_t67_fsd21_seed456`
   - `roi_delta=-0.0509`（基準 `-0.02` を下回る）

## 4. 重みスイープ要約（5 seed）

1. `w=0.5`:
   - 平均 `roi_delta=+0.0796`（最良）
   - ただし `pass_rate=0.8`
2. `w=1.0`:
   - `pass_rate=1.0`
   - ただし `roi_delta=0.0`（改善なし）
3. したがって「改善を保ちながら 5/5 pass」の固定重みは現時点で確認できない。

## 5. 結論

1. 固定重み運用は **未確定** とする（`w=0.3` は 4/5 pass）。
2. `P3-6` へ接続する場合は次のいずれかを前提とする。
   - 可変重み（run ごとの最適化）を監査可能な形で導入する
   - 固定重みで保守的に運用し、改善幅より安定性を優先する
