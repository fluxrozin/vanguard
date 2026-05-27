# Doctrine Integration P5 — Stage 2 採用ゲート横断集計 — 2026-05-27

## 概要

runbook §5.4 Phase 5.C の **ROI / DD / n_bets 三採用ゲート横断集計** を層 B（w10–w13 replay 16/16）で実行した。本番 `decision_score_threshold=0` との差分を閾値別に記録する。

## 実行

```bash
uv run task analysis:p5-stage2-adoption-gate-report
```

正本 JSON: `artifacts/decision_dataset/p5_stage2_adoption_gate_20260527/p5_stage2_adoption_gate_report.json`

スクリプト: `scripts/run_p5_stage2_adoption_gate_report.py`

採用ゲート閾値: `roi_proxy_corrected ≥ 1.00` / `max_drawdown ≥ -0.20` / `n_bets ≥ 150`（`doctrine_layer_a_config.py` 正本）

## prod ベースライン（4 週合算）

| 指標                   | 値        | PASS |
| ---------------------- | --------- | ---- |
| n_bets                 | 277       | ✅   |
| roi_proxy_corrected    | 0.750     | ❌   |
| max_drawdown           | -1.194    | ❌   |
| **adoption_gate_pass** | **false** | —    |

## 閾値別 4 週合算

| threshold | n_bets | ROI   | max DD | gate PASS | Δn vs prod |
| --------- | ------ | ----- | ------ | --------- | ---------- |
| 0.05      | 277    | 0.750 | -1.194 | ❌        | 0          |
| 0.10      | 277    | 0.750 | -1.194 | ❌        | 0          |
| 0.20      | 267    | 0.756 | -1.111 | ❌        | -10        |
| 0.50      | 73     | 1.068 | -0.236 | ❌        | -204       |

## 解釈

- **層 B mid4 窓全体**で prod ベースラインも採用ゲート **未達**（ROI < 1.0・DD 深い）— 本番 GO 判定には **層 A forward 4 週** が必要
- **thr ≤ 0.10**: n_bets / ROI / DD が prod と **同一** — 当該 replay 週では Decision 閾値が ticket 選定に実質影響なし（FNR 0% と整合）
- **thr 0.50**: ROI 改善（1.068）だが **n_bets 73 < 150** で gate 未達 — Stage 3 候補閾値 0.05 とはトレードオフが異方向
- 層 B として **集計パイプライン完了**。Gate 4 / P5 Stage 3 合議では層 A 週次 + ROI 付き disagreement を再評価する

## checklist / runbook 影響

- [x] runbook §5.4 Phase 5.C 採用ゲート集計
- [x] [P5 prep](./doctrine_integration_P5_prep_20260527.md) ROI/DD/n_bets 行
- [x] [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) 残ブロッカー解消

## 参照

- [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)
- [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md)
- runbook §5.3 Phase 5.C / §5.4
