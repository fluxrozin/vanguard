# T6-B promoted OOF 再生成 — COMBO round 5 前提 — 2026-06-20

## 要点

- **目的**: COMBO round 5 が要求する T6-B 校正 OOF を **walk-forward 再学習**で復元する。
- **結果**: 校正 OOF 3 ファイル生成 **成功** · ablation verdict **ext_a_promoted**。
- **COMBO round 5**: BT 完走 · 再現 **FAIL**（round 4 参照 222.6% → 0.0% · n_bets=0）— [R5](./combo87106_observation_20260620_round5.md)

---

## 1. 実行コマンド

| 段階      | コマンド                                                                          | 所要時間目安 |
| --------- | --------------------------------------------------------------------------------- | ------------ |
| preflight | `uv run python scripts/run_phase_t_t5_ext_a_feature_ablation.py --mode preflight` | ~7s          |
| 学習+校正 | `uv run python scripts/run_phase_t_t5_ext_a_feature_ablation.py --mode full`      | ~20min       |
| COMBO R5  | `uv run python scripts/run_combo87106_observation.py --round 5 ...`（BT 再実行）  | ~5min        |

TOML 正本: `configs/backtest/phase_t_t5_ft_pure_ext_a_positive_residual_v2a.toml`

---

## 2. 生成物

| パス                                                                                                                       | 内容                            |
| -------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| `artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a/`                                                       | raw walk-forward OOF            |
| `artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c/oof_predictions_eval_2023_2024.csv` | 校正 eval 窓 1                  |
| `.../oof_predictions_eval_2024_2025.csv`                                                                                   | 校正 eval 窓 2                  |
| `.../oof_predictions_full.csv`                                                                                             | 校正 full                       |
| `artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/`                                           | pro_quint 互換 materialize 出力 |

ablation JSON: `artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json`（status=COMPLETE · promoted 一致）

---

## 3. COMBO round 5 との関係

| 項目       | round 4（2026-06-13）    | round 5（再生成 OOF 後） |
| ---------- | ------------------------ | ------------------------ |
| OOF ソース | 当時凍結 CSV（後日削除） | 本日 walk-forward 再生成 |
| 標準 ROI   | **222.6%**               | **0.0%**                 |
| n_bets     | 16（WARN）               | 0（WARN）                |
| 判定       | CONTINUE_OBSERVATION     | **REVIEW_REQUIRED**      |

**解釈**: OOF ファイル欠損は解消した。round 4 数値との乖離は **凍結 OOF 消失が主因**（[調査](./combo87106_round4_round5_divergence_investigation_20260620.md)）。本番 TOML 変更は **なし**。

---

## 4. 更新履歴

| 日付       | 内容                            |
| ---------- | ------------------------------- |
| 2026-06-20 | 初版 — OOF 再生成完走 · R5 記録 |
