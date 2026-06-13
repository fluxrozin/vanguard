# 再現手順

## 要点

- **目的**: 完成済み五プリセットの長期性能監査を再現する
- **判断**: 採用テストではない。結果後の設定変更は禁止
- **いま関係あること**: 同一コマンドで `docs/review/archives/20260610_five_presets_performance_audit_fpa001/` が再生成される

## コマンド

```bash
uv run python scripts/run_five_presets_performance_audit.py \
  --review-id 20260610_five_presets_performance_audit_fpa001 \
  --output-root docs/review/archives
```

## 入力

- OOF: `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv`
- 設定: `artifacts/portfolio_opt/best_portfolio_config.toml`
- 期間: `2025-01-01--2026-06-07`

## 注意

- OOF 実データは `2026-02-28` まで。以降は N/A。
- 封印テストは実施しない (`sealed_test_period: null`)。
