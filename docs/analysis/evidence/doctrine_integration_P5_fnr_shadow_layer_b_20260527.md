# Doctrine Integration P5 — FNR Shadow 層 B — 2026-05-27

## 概要

`decision_fnr.py` と `scripts/run_p5_fnr_shadow_layer_b.py` で、mvp_weekly w10–w13 の portfolio_bets に対する **false negative rate** を閾値別に集計した（層 B・本番 threshold=0 維持）。

## 実行

```bash
uv run task analysis:p5-fnr-shadow-layer-b
# または
uv run task analysis:p5-stage2-shadow-sweep
```

正本: `artifacts/decision_dataset/p5_fnr_shadow_layer_b_20260527/p5_fnr_shadow_summary.json`

## 方法

1. 全 OOF `oof_predictions_combined.csv` から v0_1 Decision モデルを学習
2. 週次 `predictions_meta_week.csv` を `normalize_weekly_predictions_for_decision` 経由でスコア
3. `portfolio_bets.csv` の race 単位 profit と max `decision_score` で FNR 算出

**FNR 定義**: Portfolio 購入レースのうち、閾値未満でブロックされかつ race profit > 0 の割合。

## 結果サマリ（閾値 0.05 / 0.10 / 0.20 / 0.50）

| week    | bet races | thr=0.05 FNR | thr=0.10 FNR | thr=0.20 FNR | thr=0.50 FNR |
| ------- | --------- | ------------ | ------------ | ------------ | ------------ |
| 2026w10 | 39        | 0%           | 0%           | 0%           | 7.7%         |
| 2026w11 | 56        | 0%           | 0%           | 5.4%         | 26.8%        |
| 2026w12 | 53        | 0%           | 0%           | 0%           | 18.9%        |
| 2026w13 | 54        | 0%           | 0%           | 3.7%         | 25.9%        |

- **thr ≤ 0.10**: 全週 FNR = 0%（< 5% PASS）
- **thr = 0.20**: w11 のみ 5.4%（境界）
- **thr = 0.50**: 全週 > 5%（Shadow 高閾値は本番候補外）

## 解釈

- 層 B パイプラインは完走。低閾値（0.05–0.10）では FNR ゲートを満たす。
- v0_1 モデル・本番 Stage 3 反映は **P5 本番着手判定合議**後（Plan §5.5.4）。P3 Prod GO は **充足済**。

## 未完了（Gate / 本番）

- [x] v0_2 + signed KL / pre_off 入力での FNR 再評価 — [FNR pre_off](./doctrine_integration_P5_fnr_pre_off_20260527.md)
- [ ] 本番 threshold>0 配線 — P3 Prod GO **充足済**・**P5 合議待ち**

## 参照

- [P5 全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md)
- `src/vanguard/analysis/decision_fnr.py`
