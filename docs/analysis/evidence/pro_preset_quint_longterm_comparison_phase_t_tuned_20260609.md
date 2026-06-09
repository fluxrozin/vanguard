# Phase T (Optuna 調整後): 現行標準 + 四戦術 長期 OOF 決済 BT 比較

- generated_at: `2026-06-09T08:29:57.028580+00:00`
- pipeline: Phase T OOF 固定 + v3 TacticProfile (保守・積極 Optuna 反映)
- comparison: 標準 vs 保守 vs 分散 vs 積極 vs 勝負
- test_period: OOF 窓 2023_2024 + 2024_2025 (合算 4198 レース)
- guide: `docs/guide/backtest_reporting_guide.md`

## フルレポート (指南書完全版)

数値・表の正本: [`docs/review/pro_preset_quint_backtest_review_phase_t_tuned_20260609.md`](../review/archives/pro_preset_quint_backtest_review_phase_t_tuned_20260609.md)（アーカイブ）

---

## 1. 比較サマリー (指南書 §7.3)

| 系 ID |  回収率 |    ROI |  純利益 | 購入率 | Max DD | Sharpe | 見送り ROI | 捕捉率 |   AUC | 判定     |
| ----- | ------: | -----: | ------: | -----: | -----: | -----: | ---------: | -----: | ----: | -------- |
| 標準  | 121.23% | 21.23% | 110,020 |  9.27% | -0.315 |  1.311 |    108.32% |   4.3% | 0.852 | 強い     |
| 保守  | 103.74% |  3.74% |  22,810 | 62.98% | -0.226 |  0.938 |    102.29% |   8.5% | 0.852 | 実用候補 |
| 分散  | 109.31% |  9.31% |  86,410 | 30.06% | -0.233 |  2.492 |    100.52% |  62.6% | 0.852 | 実用水準 |
| 積極  | 128.50% | 28.50% | 106,160 | 29.85% | -0.091 |  3.651 |    138.20% |  33.6% | 0.852 | 強い     |
| 勝負  | 124.95% | 24.95% | 297,520 | 42.93% | -0.187 |  3.411 |    271.36% |  19.0% | 0.852 | 実用水準 |

## 2. エグゼクティブサマリー (指南書 §7.4)

Phase T OOF・保守・積極に Optuna 最適化を反映した再 BT である。**5/5 系が回収率 100% 超**を達成した。積極は購入率 14.6%→29.9%・回収率 128.5%。保守は 90.4%→103.7%。購入率順は保守(63%)＞勝負(43%)＞分散(30%)≈積極(30%)である。

---

## 再現手順

```bash
uv run python scripts/build_pro_preset_quint_backtest_review.py \
  --oof-2023 artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2023_2024.csv \
  --oof-2024 artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2024_2025.csv \
  --json-path artifacts/monitoring/pro_preset_quint_longterm_phase_t_tuned_20260609.json \
  --review-md docs/review/archives/pro_preset_quint_backtest_review_phase_t_tuned_20260609.md \
  --evidence-md docs/analysis/evidence/pro_preset_quint_longterm_comparison_phase_t_tuned_20260609.md
```

- artifact: `artifacts/monitoring/pro_preset_quint_longterm_phase_t_tuned_20260609.json`
- Optuna: `artifacts/monitoring/tactic_profile_tune_aggressive_phase_t_20260609.json`（積極）・初回 run（保守）

## 採用ゲート / 判定

- verdict: Phase T で **5/5 回収率 100% 超**達成
- proceed: 封印窓・DSR の確認後に採用判断
- next_step: 実運用反映前の封印窓再検証
