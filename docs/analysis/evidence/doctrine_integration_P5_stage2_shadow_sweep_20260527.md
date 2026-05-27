# Doctrine Integration P5 — Stage 2 Shadow スイープ — 2026-05-27

## 概要

runbook §5.3 Phase 5.C（4 段階閾値 Shadow）の **実行計画 + FNR 層 B 集計** を完了した。portfolio 週次 replay は Shadow TOML 未接続のためスキップ。

## スクリプト

`scripts/run_p5_stage2_shadow_sweep.py`

```bash
uv run task analysis:p5-stage2-shadow-sweep
```

計画 JSON: `artifacts/decision_dataset/p5_stage2_shadow_sweep_20260527/p5_stage2_shadow_sweep_plan.json`

## 計画内容

| 項目       | 値                                      |
| ---------- | --------------------------------------- |
| 閾値       | 0.05, 0.10, 0.20, 0.50                  |
| 週         | 2026w10–w13（層 B mid4）                |
| コマンド数 | 16（4 閾値 × 4 週）                     |
| 状態       | **FNR_LAYER_B**（replay は DRAFT 維持） |

## FNR 層 B（thr ≤ 0.10）

| 週      | portfolio_bet_races | FNR @0.05 | FNR @0.10 |
| ------- | ------------------- | --------- | --------- |
| 2026w10 | 39                  | 0.0%      | 0.0%      |
| 2026w11 | 56                  | 0.0%      | 0.0%      |
| 2026w12 | 53                  | 0.0%      | 0.0%      |
| 2026w13 | 54                  | 0.0%      | 0.0%      |

**thr ≤ 0.10 で全週 FNR < 5%** — [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) と整合。

## 残ブロッカー（本番 Stage 2 GO 前）

1. Shadow TOML への `decision_score_threshold` 反映（portfolio 週次 audit 経路）
2. P3 Prod GO（checklist §2 P5 本番着手判定）
3. 不一致レース（disagreement）事後解析テンプレ

## 参照

- runbook §5.3 Phase 5.C
- [P5 prep](./doctrine_integration_P5_prep_20260527.md)
