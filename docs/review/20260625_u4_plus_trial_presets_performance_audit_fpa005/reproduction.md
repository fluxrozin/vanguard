# 再現手順

## 要点

- **目的**: U4 本番 3 + 試験 2 (標準/利益最大/別券種/堅実/参戦L4) の長期性能監査を再現する
- **判断**: 採用テストではない。結果後の設定変更は禁止
- **いま関係あること**: 同一コマンドで `docs/review/20260625_u4_plus_trial_presets_performance_audit_fpa005/` が再生成される

## コマンド

```bash
uv run task analysis:run-u4-plus-trial-presets-performance-audit -- --review-id 20260625_u4_plus_trial_presets_performance_audit_fpa005
```

## 入力

- OOF: `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv`
- 設定: `artifacts/portfolio_opt/best_portfolio_config.toml`
- 期間: `2025-01-01--2026-06-07`
- ラインアップ: `u4_plus_trial`

## 注意

- OOF 実データ終端: `2026-06-07`
- 封印テストは実施しない (`sealed_test_period: null`)。
- settlement supplement は OOF レース数と乖離時に自動再出力される。
