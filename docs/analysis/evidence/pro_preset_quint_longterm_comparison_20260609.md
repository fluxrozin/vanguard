# Phase: 現行標準 + 四戦術 長期 OOF 決済 BT 比較

- generated_at: `2026-06-09T06:39:49.569615+00:00`
- pipeline: OOF 固定 + v3 TacticProfile (PRO 五束)
- comparison: 標準 vs 保守 vs 分散 vs 積極 vs 勝負
- test_period: OOF 窓 2023_2024 + 2024_2025 (合算 4198 レース)
- sealed_test: なし (本比較は eval window 合算)
- guide: `docs/guide/backtest_reporting_guide.md`

## フルレポート (指南書完全版)

数値・表の正本: [`docs/review/pro_preset_quint_backtest_review_20260609.md`](../review/archives/pro_preset_quint_backtest_review_20260609.md)（アーカイブ）

---

## 1. 比較サマリー (指南書 §7.3)

| 系 ID |  回収率 |     ROI |   純利益 | 購入率 | Max DD |  Sharpe | 見送り ROI | 捕捉率 |   AUC | 判定     |
| ----- | ------: | ------: | -------: | -----: | -----: | ------: | ---------: | -----: | ----: | -------- |
| 標準  | 100.60% |   0.60% |    6,260 | 18.44% | -1.083 |   0.053 |     81.05% | 100.0% | 0.816 | 実用候補 |
| 保守  |  80.19% | -19.81% |  -87,430 | 72.44% | -0.872 |  -8.525 |     78.71% |      — | 0.816 | 実用不可 |
| 分散  |  76.23% | -23.77% | -321,780 | 59.48% | -3.275 | -12.456 |     80.45% |      — | 0.816 | 実用不可 |
| 積極  |  85.18% | -14.82% | -167,710 | 49.74% | -1.913 |  -4.251 |     88.40% |      — | 0.816 | 実用不可 |
| 勝負  |  84.54% | -15.46% | -659,770 | 81.82% | -5.891 |  -5.829 |     34.43% |      — | 0.816 | 実用不可 |

## 2. エグゼクティブサマリー (指南書 §7.4)

対象は OOF 合算 4198 レース・比較系 標準 / 保守 / 分散 / 積極 / 勝負 である。合算では全系が回収率 100% 未満で、相対的 ROI 最大は **標準** (100.60% 等) である。標準の純利益は 6,260 円・購入率 18.44%・Max DD 比率 -1.08 である。2023_2024 窓では標準のみプラス、2024_2025 では全系マイナスと窓で明暗が分かれる。モデル層は AUC 0.816・ECE 1.17 pt で、見送り群仮想回収 81.05% は購入群より低く見送り判断は妥当な方向である。一撃依存 (標準 Top1寄与) は 11.28% である。BH-FDR 有意 (ROI!=1) は 4 系。封印未設定。後半窓 `2024_2025` は参考のみ。本番採用は全系合算で回収率 100% 未満のため **改善余地あり〜実用不可**。

---

## 再現手順

```bash
uv run python scripts/build_pro_preset_quint_backtest_review.py \
  --normalize-budget-jpy 3000 \
  --max-races-per-window 0 \
  --json-path artifacts/monitoring/pro_preset_quint_longterm_20260609.json \
  --review-md docs/review/archives/pro_preset_quint_backtest_review_20260609.md \
  --evidence-md docs/analysis/evidence/pro_preset_quint_longterm_comparison_20260609.md
```

- artifact: `artifacts/monitoring/pro_preset_quint_longterm_20260609.json`
- review (完全版): `docs/review/archives/pro_preset_quint_backtest_review_20260609.md`（アーカイブ）

## 採用ゲート / 判定

- verdict: 合算では全系回収率 100% 未満。相対 ROI 最大は標準 (100.60%)。
- proceed: False (真の封印窓・DSR・ゲート後)
- next_step: DSR/PBSR・真の封印窓の確保、ゲート後の再評価。
