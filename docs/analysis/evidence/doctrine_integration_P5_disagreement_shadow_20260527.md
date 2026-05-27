# Doctrine Integration P5 — disagreement shadow report — 2026-05-27

## 概要

runbook §5.3 Phase 5.C の **不一致レース事後解析テンプレ** を層 B（w10–w13）で実行した。Portfolio ルール判定（`race_decision_snapshot.csv`）と Decision v0_2 モデル（thr=0.05）のレース推奨を `compare_decisions()` で突合する。

## 実行

```bash
uv run task analysis:p5-disagreement-shadow-report
```

正本 JSON: `artifacts/decision_dataset/p5_disagreement_shadow_20260527/p5_disagreement_shadow_report.json`

スクリプト: `scripts/run_p5_disagreement_shadow_report.py`

| パラメータ | 値                                                                              |
| ---------- | ------------------------------------------------------------------------------- |
| モデル     | `artifacts/decision_dataset/p5_fnr_shadow_v0_2_20260527/decision_lgbm_v0_2.pkl` |
| 閾値       | 0.05（Shadow Stage 3 候補）                                                     |
| 週         | 2026w10–w13（層 B mid4）                                                        |

## 集計結果（4 週合計）

| 指標                    | 値    |
| ----------------------- | ----- |
| total_races             | 264   |
| agreement_rate          | 38.6% |
| rule_bet_decision_nobet | 160   |
| rule_nobet_decision_bet | 2     |

## 週別サマリ

| week    | n_races | 一致率 | Portfolio BET / Decision NO_BET | Portfolio NO_BET / Decision BET |
| ------- | ------- | ------ | ------------------------------- | ------------------------------- |
| 2026w10 | 48      | 41.7%  | 27                              | 1                               |
| 2026w11 | 72      | 31.9%  | 48                              | 1                               |
| 2026w12 | 72      | 44.4%  | 40                              | 0                               |
| 2026w13 | 72      | 37.5%  | 45                              | 0                               |

## 解釈

- **主不一致パターン**: Portfolio BET だが Decision NO_BET（160/264）。本番 `decision_score_threshold=0` のため Portfolio は広く BET する一方、Shadow thr=0.05 では Decision が保守的。
- **逆不一致は稀**（2 件のみ）— Decision が Portfolio より積極的になるケースは限定的。
- 層 B テンプレとして **解析パイプライン完了**。Stage 3 合議条件 #4「思想的妥当性」は **層 A forward 4 週** で ROI 付き事後解析を再実行する（runbook §5.3 Phase 5.D）。
- w10 snapshot は 48 レース（部分週）— 他週は 72 レース。

## checklist / runbook 影響

- [x] runbook §5.4 Phase 5.C disagreement evidence 保存
- [x] checklist §3.4 P5 Stage 3 条件 #4 — **層 B テンプレ完了**（正式判定は層 A 待ち）
- [ ] P5 Stage 3 四条件すべて — 層 A forward + 合議待ち

## 参照

- [P5 stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)
- [FNR v0_2](./doctrine_integration_P5_fnr_v0_2_20260527.md)
- runbook §5.3 Phase 5.C / §5.4
