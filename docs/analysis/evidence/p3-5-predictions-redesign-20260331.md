# P3-5 再設計（predictions.csv 起点）結果（2026-03-31）

> 証跡区分: 研究トラック（P3-5 再設計）  
> 参照: `docs/analysis/evidence/p3-5-distillation-acceptance-20260331.md`

## 1. 目的

`meta_dataset` 単独の蒸留で ROI 劣化が解消しなかったため、
`predictions.csv` 起点（`odds`, `win_payout`, `place_payout` を伴う評価系）で再設計する。

## 2. 実装

1. 追加スクリプト:
   - `scripts/run_p3_5_predictions_redesign.py`
2. 方針:
   - 補助分類器（`target_win` 学習）を作成する
   - `pred_proba` と補助分類器出力をブレンドする
   - teacher 比率をグリッド探索し、ROI と件数の差分を比較する

## 3. 実行コマンド

```bash
uv run python scripts/run_p3_5_predictions_redesign.py
```

## 4. 成果物

出力先:

- `artifacts/models/p3_5_predictions_redesign/20260331-102502/`

主要ファイル:

1. `distill_aux_classifier.joblib`
2. `redesign_report.json`
3. `test_predictions.csv`

## 5. 結果（redesign_report.json）

1. 補助分類器:
   - `auc=0.8294`
   - `logloss=0.2071`
2. teacher best:
   - `roi_proxy_corrected=0.9436`, `n_bets=850`
3. 最良候補（全候補最大 ROI 差分）:
   - `blend_weight_teacher=0.6`
   - `roi_delta=+0.4597`
   - `n_bets_ratio=0.6447`
4. 実運用候補（件数比 0.9 以上を満たす範囲）:
   - `blend_weight_teacher=0.3`
   - `roi_delta=+0.2449`
   - `n_bets_ratio=1.0106`
   - `max_drawdown_delta=+0.0023`

## 6. 判定

1. `blend_weight_teacher=0.3` は暫定受入基準（`roi_delta >= -0.02`, `n_bets_ratio >= 0.9`, `p10_delta >= -0.02`）を満たす。
2. よって `P3-5` は **predictions.csv 起点の再設計で改善余地を確認**したと判定する。
3. 次は `P3-6` 接続前に、複数 run/seed で同傾向を再現することを必須とする。
