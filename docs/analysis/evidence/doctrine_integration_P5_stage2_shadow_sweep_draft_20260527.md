# Doctrine Integration P5 — Stage 2 Shadow スイープ草案 — 2026-05-27

## 概要

runbook §5.3 Phase 5.C（4 段階閾値 Shadow）の **実行計画草案** を起票した。P3 Prod GO 前のため **dry-run のみ** とし、本番 `decision_score_threshold` は 0 のままである。

## スクリプト

`scripts/run_p5_stage2_shadow_sweep.py`

```bash
uv run python scripts/run_p5_stage2_shadow_sweep.py --dry-run
```

計画 JSON: `artifacts/decision_dataset/p5_stage2_shadow_sweep_20260527/p5_stage2_shadow_sweep_plan.json`

## 計画内容

| 項目 | 値 |
| --- | --- |
| 閾値 | 0.05, 0.10, 0.20, 0.50 |
| 週 | 2026w10–w13（層 B mid4） |
| コマンド数 | 16（4 閾値 × 4 週） |
| 状態 | **DRAFT** |

## ブロッカー（実行前に解消）

1. Shadow TOML への `decision_score_threshold` 反映（portfolio 週次 audit 経路）
2. P3 Prod GO（checklist §2 P5 本番着手判定）
3. 不一致レース（disagreement）事後解析テンプレ

## 次アクション

- [ ] `budget_profile_*_shadow_decision_thr_*.toml` 追加 + rerun-portfolio-audit-week 接続
- [ ] P3 Prod GO 後に `--dry-run` なしで w10–w13 実行
- [ ] false_negative_rate Shadow 集計

## 参照

- runbook §5.3 Phase 5.C
- [P5 prep](./doctrine_integration_P5_prep_20260527.md)
