# 再現手順

## 要点

- **目的**: U4 本番ラインアップ (標準/集中/守備) の長期性能監査を再現する
- **判断**: 採用テストではない。結果後の設定変更は禁止
- **いま関係あること**: 同一コマンドで `docs/review/20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7/` が再生成される

## コマンド

```bash
uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit -- --review-id 20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7
```

## 入力

- OOF: `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c/oof_predictions_full.csv`
- 設定: `artifacts/portfolio_opt/best_portfolio_config.toml`
- 期間: `2025-01-01--2026-06-07`
- ラインアップ: `u4_production`

## 注意

- OOF 実データ終端: `2026-06-07`
- 封印テストは実施しない (`sealed_test_period: null`)。
- settlement supplement は OOF レース数と乖離時に自動再出力される。
