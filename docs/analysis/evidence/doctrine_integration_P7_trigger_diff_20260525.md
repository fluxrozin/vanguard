# Doctrine Integration P7 — Vol.VI 付録 B トリガ差分 — 2026-05-25

## 概要

Plan §10 合議事項 **#16** 用。現行 `auto_halt.py` 4 トリガと Vol.VI 付録 B 統合表の対照である。

## 対照表

| 時間窓 | Vol.VI / Plan トリガ   | action           | 現行実装                     | 判定                  |
| ------ | ---------------------- | ---------------- | ---------------------------- | --------------------- |
| 日次   | 日次損失率 > 5%        | halt（当日停止） | 未収載                       | **Gate 2 まで見送り** |
| 日次   | 連敗 ≥ 5 回            | halt（当日停止） | 未収載                       | **Gate 2 まで見送り** |
| 週次   | 週次 ROI < 0.80        | shrink（0.5 倍） | 未収載                       | **Gate 2 まで見送り** |
| 週次   | 週次 ROI < 0.70        | warn             | `weekly_roi_below_0_7`       | ✅ 採用済み           |
| 50 戦  | rolling 50 ROI < 0.85  | halt + 合議復帰  | `rolling_50_roi_below_0_85`  | ✅ 採用済み           |
| 100 戦 | rolling 100 DD < −0.25 | halt + 合議復帰  | `rolling_100_drawdown_25pct` | ✅ 採用済み           |
| 累積   | 連敗 ≥ 20 回           | halt + 合議復帰  | `consecutive_losses_20`      | ✅ 採用済み           |

## 合議推奨（#16）

| 項目       | 決定案                                                                         |
| ---------- | ------------------------------------------------------------------------------ |
| Gate 1     | **現行 4 トリガのみ**で通過判定（短窓 3 種は未実装のまま）                     |
| Gate 2 前  | 短窓採否を再合議。採用時は `guardrail_multiplier` 経路と runbook §7.0 へ揃える |
| 採用ゲート | ROI / DD / n_bets の数値は **緩めない**                                        |

## 根拠

- 層 B リハーサルは現行 4 トリガで PASS — [P7 rehearsal](../../docs/analysis/evidence/doctrine_integration_P7_auto_halt_rehearsal_20260525.md)
- 短窓追加は日次損失集計・shrink 乗数の新規配線が必要（runbook §7.0 将来形）
- Gate 1 クリティカルパス（⅛ Kelly・層 A 2 週）を阻害しない
