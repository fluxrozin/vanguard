# Evidence: フェーズ4.5 ROI Proxy 感度検証（2026-03-08）

- 証跡区分: 実験結果サマリ
- 証跡ID: E-13
- テーマ: ROI Proxy 重み付け感度（linear/sqrt, clip）
- 結論: Logloss悪化とROI改善のトレードオフは2窓で再現し、`linear clip=40` がROI絶対値、`sqrt clip=40` が効率で優位であった。

## 実行条件

- 共通:
  - 設定ベース: `v57_text_sc_only_reopt`
  - 評価: `odds_time_series_dependent`, `slippage=3%` の最良ROI
  - 重み: fold内平均1.0正規化、train-only適用
- 2024-2025 感度:
  - `none`, `linear clip=20/30/40`, `sqrt clip=40`
- 2023-2024 Fail-Fast:
  - `none`, `linear clip=40`

## 2024-2025 感度結果

| setting         | mean_logloss_calibrated | roi_slippage_3pct_best | delta_logloss | delta_roi3 | efficiency (`delta_roi/delta_logloss`) |
| --------------- | ----------------------: | ---------------------: | ------------: | ---------: | -------------------------------------: |
| `none`          |                0.219574 |               0.451807 |      0.000000 |   0.000000 |                                  0.000 |
| `linear_clip20` |                0.235834 |               0.583269 |      0.016260 |   0.131462 |                                  8.085 |
| `linear_clip30` |                0.239026 |               0.654729 |      0.019452 |   0.202922 |                                 10.432 |
| `linear_clip40` |                0.240249 |               0.720639 |      0.020676 |   0.268832 |                                 13.002 |
| `sqrt_clip40`   |                0.232267 |               0.649048 |      0.012694 |   0.197240 |                                 15.538 |

## 2023-2024 Fail-Fast（逆風窓）

| setting         | mean_logloss_calibrated | roi_slippage_3pct_best | delta_logloss | delta_roi3 |
| --------------- | ----------------------: | ---------------------: | ------------: | ---------: |
| `none`          |                0.219730 |               0.635366 |      0.000000 |   0.000000 |
| `linear_clip40` |                0.242510 |               0.764108 |      0.022779 |   0.128742 |

## 解釈

- 仮説検証:
  - `logloss` 悪化と `roi` 改善の交換関係は 2024-2025 / 2023-2024 の両窓で再現した。
- 設定比較:
  - `linear clip=40`: ROI絶対値が最大（`0.7206`）。
  - `sqrt clip=40`: 効率が最大（`15.538`）で、DDも相対的に改善した。
- 現時点判定:
  - いずれも `roi_slippage_3pct >= 1.00` 未達であり採用ゲートは未達。
  - したがって次段は `T4.5-02`（重み付き前提の E2E Optuna 再最適化）へ進む。

## 正本参照

- 統合判断: `docs/analysis/roadmap.md`
