# P3-5 Step3 蒸留受入判定（2026-03-31）

> 証跡区分: 研究トラック（P3-5 Step3）  
> 参照: `docs/analysis/evidence/p3-5-distillation-baseline-20260331.md`

## 1. 目的

`P3-5 Step2` で作成した単一モデルを、現行 teacher（`pred_proba`）と同一条件で比較し、
`P3-6` 接続可否を判定すること。

## 2. 実行コマンド

```bash
uv run python scripts/evaluate_p3_5_distillation_acceptance.py
```

## 3. 出力

1. 判定 JSON:
   - `artifacts/backtest/p3_5_distillation_acceptance_20260331-101407.json`
2. 使用モデル:
   - `artifacts/models/p3_5_distill_baseline/20260331-101110/distill_lgbm.joblib`

## 4. 最良シナリオ比較（JSON 要約）

1. teacher_best:
   - `ev_threshold=0.1`, `slippage_rate=0.0`
   - `roi_proxy_corrected=1.4386`
   - `n_bets=1303`
   - `max_drawdown=-0.5464`
2. distill_best:
   - `ev_threshold=0.1`, `slippage_rate=0.0`
   - `roi_proxy_corrected=1.3187`
   - `n_bets=1367`
   - `max_drawdown=-0.4323`

## 5. 受入判定

1. 差分:
   - `roi_delta=-0.1199`
   - `n_bets_ratio=1.0491`
   - `p10_race_roi_delta=0.0`
   - `max_drawdown_delta=+0.1142`
2. 判定:
   - `pass_roi=false`
   - `pass_n_bets=true`
   - `pass_p10=true`
   - `pass_overall=false`

## 6. 結論

1. `P3-5 Step3` は実施完了である。
2. ただし ROI 劣化が許容範囲を超過したため、受入判定は **不合格（No-Go）** とする。
3. `P3-6` への接続は保留とし、次ラウンドでは以下を再設計する。
   - 教師信号の定義（確率近似のみでなく選抜整合を加味）
   - 学習目的（回帰損失 + 選抜順位整合の複合化）
   - 特徴量集合（蒸留専用の安定列再選定）

## 7. 追加再実験（同日）

同日に、`quantile(alpha=0.9) + ev_tail 重み` で蒸留モデルを再学習し、同一判定を再実施した。

1. 再学習:
   - 実行: `uv run python scripts/run_p3_5_distillation_baseline.py --objective quantile --quantile-alpha 0.9 --weight-mode ev_tail`
   - 成果物: `artifacts/models/p3_5_distill_baseline/20260331-101617/`
2. 再判定:
   - 実行: `uv run python scripts/evaluate_p3_5_distillation_acceptance.py --distill-run-dir artifacts/models/p3_5_distill_baseline/20260331-101617`
   - 成果物: `artifacts/backtest/p3_5_distillation_acceptance_20260331-101655.json`
3. 結果:
   - `roi_delta=-0.1198`（不合格）
   - `n_bets_ratio=1.2318`（合格）
   - `pass_overall=false`

結論として、重み付けと quantile 化のみでは ROI ギャップを解消できなかったため、次ラウンドでは目的関数・教師定義の再設計が必須である。

## 8. 再設計 v2（EV proxy 教師）結果

再設計として、教師を `pred_proba` 直接ではなく EV proxy（`pred_proba * odds - 1`）へ変更し、
`quantile(alpha=0.9) + ev_tail 重み` で再学習・再判定した。

1. 再学習:
   - 実行:
     `uv run python scripts/run_p3_5_distillation_baseline.py --target-mode ev_proxy --objective quantile --quantile-alpha 0.9 --weight-mode ev_tail`
   - 成果物: `artifacts/models/p3_5_distill_baseline/20260331-101933/`
2. 再判定:
   - 実行:
     `uv run python scripts/evaluate_p3_5_distillation_acceptance.py --distill-run-dir artifacts/models/p3_5_distill_baseline/20260331-101933`
   - 成果物: `artifacts/backtest/p3_5_distillation_acceptance_20260331-102026.json`
3. 結果:
   - `roi_delta=-0.7491`（不合格）
   - `n_bets_ratio=0.9094`（合格）
   - `max_drawdown_delta=-0.0352`（悪化）
   - `pass_overall=false`

結論として、EV proxy 教師への変更は本データでは逆効果であり、`P3-5` の再設計は別方針（教師の多目的化、選抜整合の直接最適化）へ切り替えることが妥当である。

## 9. 再設計 v3（teacher+label 混合）結果

再設計として、教師を `pred_proba` と `target_win` の混合ターゲットへ変更し、
選抜整合を直接反映する近似を試行した。

1. 再学習:
   - 実行:
     `uv run python scripts/run_p3_5_distillation_baseline.py --target-mode hybrid_teacher_label --hybrid-label-weight 0.25 --objective quantile --quantile-alpha 0.9 --weight-mode ev_tail`
   - 成果物: `artifacts/models/p3_5_distill_baseline/20260331-102227/`
2. 再判定:
   - 実行:
     `uv run python scripts/evaluate_p3_5_distillation_acceptance.py --distill-run-dir artifacts/models/p3_5_distill_baseline/20260331-102227`
   - 成果物: `artifacts/backtest/p3_5_distillation_acceptance_20260331-102253.json`
3. 結果:
   - `roi_delta=-0.3775`（不合格）
   - `n_bets_ratio=1.3392`（合格）
   - `max_drawdown_delta=-0.0032`（わずかに悪化）
   - `pass_overall=false`

結論として、teacher+label 混合でも ROI 劣化を解消できず、`P3-5` は引き続き No-Go である。
