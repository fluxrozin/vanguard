# Doctrine Integration P5 — Stage 2 Shadow スイープ — 2026-05-27

## 概要

runbook §5.3 Phase 5.C（4 段階閾値 Shadow）の **Shadow TOML 接続 + portfolio 週次 replay** を完了した。本番 `decision_score_threshold=0` は維持。

## スクリプト

| スクリプト                                      | 用途                                    |
| ----------------------------------------------- | --------------------------------------- |
| `scripts/run_p5_stage2_shadow_sweep.py`         | FNR + portfolio replay 一括             |
| `scripts/run_p5_stage2_adoption_gate_report.py` | 採用ゲート横断集計（ROI / DD / n_bets） |
| `scripts/run_p5_disagreement_shadow_report.py`  | 不一致レース事後解析                    |

```bash
# FNR + replay 一括
uv run task analysis:p5-stage2-shadow-sweep

# replay のみ
uv run python scripts/run_p5_stage2_shadow_sweep.py --run-replay

# 採用ゲート横断集計
uv run task analysis:p5-stage2-adoption-gate-report

# 不一致レース事後解析
uv run task analysis:p5-disagreement-shadow-report
```

計画 JSON: `artifacts/decision_dataset/p5_stage2_shadow_sweep_20260527/p5_stage2_shadow_sweep_plan.json`

## 実装

| 項目              | 内容                                                                             |
| ----------------- | -------------------------------------------------------------------------------- |
| `PortfolioParams` | `decision_score_threshold` / `decision_model_path` 追加                          |
| Shadow TOML       | `configs/portfolio/budget_profile_5000_180000_shadow_decision_thr_*.toml`（4本） |
| 週次 audit        | `run_weekly_pipeline._run_portfolio_audit` で decision_scores ロード             |
| ヘルパ            | `decision_fnr.load_race_decision_scores_for_portfolio`                           |

## 計画内容

| 項目       | 値                                   |
| ---------- | ------------------------------------ |
| 閾値       | 0.05, 0.10, 0.20, 0.50               |
| 週         | 2026w10–w13（層 B mid4）             |
| コマンド数 | 16（4 閾値 × 4 週）                  |
| replay     | **16/16 OK**（`status=REPLAY_DONE`） |

## FNR 層 B（thr ≤ 0.10）

| 週      | portfolio_bet_races | FNR @0.05 | FNR @0.10 |
| ------- | ------------------- | --------- | --------- |
| 2026w10 | 39                  | 0.0%      | 0.0%      |
| 2026w11 | 56                  | 0.0%      | 0.0%      |
| 2026w12 | 53                  | 0.0%      | 0.0%      |
| 2026w13 | 54                  | 0.0%      | 0.0%      |

**thr ≤ 0.10 で全週 FNR < 5%** — [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) と整合。

## 残ブロッカー（本番 Stage 3 GO 前）

1. P3 Prod GO（checklist §2 P5 本番着手判定）
2. ~~不一致レース（disagreement）事後解析テンプレ~~ — [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md)（層 B 完了）
3. ~~採用ゲート横断集計~~ — [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)（層 B 記録済・gate 未達）

- [x] v0_2 + signed KL 入力での FNR 再評価 — [FNR v0_2](./doctrine_integration_P5_fnr_v0_2_20260527.md) / [FNR pre_off](./doctrine_integration_P5_fnr_pre_off_20260527.md)

## 参照

- runbook §5.3 Phase 5.C
- [P5 prep](./doctrine_integration_P5_prep_20260527.md)
