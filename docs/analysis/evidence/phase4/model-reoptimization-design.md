# Evidence: モデル再最適化設計（2026-03-08）

- 証跡区分: 実験結果サマリ
- 証跡ID: E-07
- テーマ: フェーズ4設計
- 結論: LightGBM + calibration 再最適化CLIと成果物仕様を定義した。

## 要約

- 実装: `src/vanguard/analysis/model_reoptimizer.py`
- 成果物: `model_trials.csv`, `best_model_config.toml`, `summary.json`
- 目的関数: 2窓 logloss の加重平均 + 窓差ペナルティ

## 正本参照

- 統合判断: `docs/analysis/roadmap.md`
