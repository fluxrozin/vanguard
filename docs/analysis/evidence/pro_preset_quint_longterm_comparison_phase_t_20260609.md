# Phase T: 現行標準 + 四戦術 長期 OOF 決済 BT 比較

- generated_at: `2026-06-09T07:17:15.537425+00:00`
- pipeline: Phase T OOF 固定 + v3 TacticProfile (PRO 五束)
- comparison: 標準 vs 保守 vs 分散 vs 積極 vs 勝負
- test_period: OOF 窓 2023_2024 + 2024_2025 (合算 4198 レース)
- oof: `artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/`
- sealed_test: なし (本比較は eval window 合算)
- guide: `docs/guide/backtest_reporting_guide.md`

## フルレポート (指南書完全版)

数値・表の正本: [`docs/review/pro_preset_quint_backtest_review_phase_t_20260609.md`](../review/archives/pro_preset_quint_backtest_review_phase_t_20260609.md)（アーカイブ）

---

## 1. 比較サマリー (指南書 §7.3)

| 系 ID |  回収率 |    ROI |  純利益 | 購入率 | Max DD | Sharpe | 見送り ROI | 捕捉率 |   AUC | 判定         |
| ----- | ------: | -----: | ------: | -----: | -----: | -----: | ---------: | -----: | ----: | ------------ |
| 標準  | 121.23% | 21.23% | 110,020 |  9.27% | -0.315 |  1.311 |    108.32% |   4.3% | 0.852 | 強い         |
| 保守  |  90.43% | -9.57% | -23,330 | 19.39% | -0.273 | -3.863 |    100.74% |      — | 0.852 | 改善余地あり |
| 分散  | 109.31% |  9.31% |  86,410 | 30.06% | -0.233 |  2.492 |    100.52% |  62.6% | 0.852 | 実用水準     |
| 積極  | 136.21% | 36.21% |  65,790 | 14.63% | -0.064 |  3.908 |    117.64% |  14.6% | 0.852 | 強い         |
| 勝負  | 124.95% | 24.95% | 297,520 | 42.93% | -0.187 |  3.411 |    271.36% |  19.0% | 0.852 | 実用水準     |

## 2. エグゼクティブサマリー (指南書 §7.4)

Phase T 予測（昇格候補 L1）を本番相当 BT に載せた結果である。合算 4198 レースで **4/5 系が回収率 100% 超**。保守のみ 90.43%（購入率 19.39%）。相対 ROI 最大は積極 (136.21%)。P1 baseline（修正前保守）と比較すると、標準・分散・積極・勝負はほぼ再現、保守は購入率 63%→19% に下がったが回収率は 95.1%→90.4% に悪化した。

---

## 再現手順

```bash
uv run python scripts/build_pro_preset_quint_backtest_review.py \
  --oof-2023 artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2023_2024.csv \
  --oof-2024 artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2024_2025.csv \
  --normalize-budget-jpy 3000 --max-races-per-window 0 \
  --json-path artifacts/monitoring/pro_preset_quint_longterm_phase_t_20260609.json \
  --review-md docs/review/archives/pro_preset_quint_backtest_review_phase_t_20260609.md \
  --evidence-md docs/analysis/evidence/pro_preset_quint_longterm_comparison_phase_t_20260609.md
```

- artifact: `artifacts/monitoring/pro_preset_quint_longterm_phase_t_20260609.json`
- review (完全版): `docs/review/archives/pro_preset_quint_backtest_review_phase_t_20260609.md`（アーカイブ）

## 採用ゲート / 判定

- verdict: Phase T で 4/5 系が回収率 100% 超。保守のみ未達（90.43%）。
- proceed: 保守再設計後に再評価（Step 2）
- next_step: 保守プリセットの閾値再調整、封印窓再検証
