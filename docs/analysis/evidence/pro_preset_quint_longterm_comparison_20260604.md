# Phase: 現行標準 + 四戦術 長期 OOF 決済 BT 比較

- generated_at: `2026-06-09T11:11:01.145114+00:00`
- pipeline: OOF 固定 + v3 TacticProfile (PRO 五束)
- comparison: 標準 vs 保守 vs 分散 vs 積極 vs 勝負
- test_period: OOF 窓 {'2023_2024': 'artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2023_2024.csv', '2024_2025': 'artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2024_2025.csv'} (合算 4198 レース)
- sealed_test: なし (本比較は eval window 合算)
- guide: `docs/guide/backtest_reporting_guide.md`

## フルレポート (指南書完全版)

数値・表の正本: [`docs/review/pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md`](docs/review/pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md)

---

## 1. 比較サマリー (指南書 §7.3)

| 系 ID | 回収率 | ROI | 純利益 | 購入率 | Max DD | Sharpe | 見送り ROI | 捕捉率 | AUC | 判定 |
|

## 2. エグゼクティブサマリー (指南書 §7.4)

対象は OOF 合算 4198 レース・比較系 標準 / 保守 / 分散 / 積極 / 勝負 である。合算では全系が回収率 100% 未満で、相対的 ROI 最大は **勝負** (121.23% 等) である。標準の純利益は 110,020 円・購入率 9.27%・Max DD 比率 -0.31 である。2023_2024 窓では標準のみプラス、2024_2025 では全系マイナスと窓で明暗が分かれる。モデル層は AUC 0.8523228729890885・ECE 1.38 pt で、見送り群仮想回収 108.32% は購入群より低く見送り判断は妥当な方向である。一撃依存 (標準 Top1寄与) は 10.50% である。BH-FDR 有意 (ROI!=1) は 1 系。 封印未設定。後半窓 `2024_2025` は参考のみ。 本番採用は全系合算で回収率 100% 未満のため **改善余地あり〜実用不可**。

---

## 再現手順

```bash
uv run task analysis:build-pro-preset-quint-backtest-review
```

- artifact: `artifacts/monitoring/pro_preset_quint_longterm_phase_t_adjusted_20260609.json`
- review (完全版): `docs/review/pro_preset_quint_backtest_review_phase_t_adjusted_20260609.md`

## 採用ゲート / 判定

- verdict: 合算では全系回収率 100% 未満。相対 ROI 最大は比較サマリー参照。
- proceed: False (真の封印窓・DSR・ゲート後)
- next_step: artifact に guide_comparison_stats が無い場合は再 BT。DSR/封印窓は別途。
