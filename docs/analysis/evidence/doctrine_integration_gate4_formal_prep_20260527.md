# Doctrine Integration Gate 4 正式判定 — 準備テンプレート — 2026-05-27

## 概要

checklist §3.4 の Gate 4 通過条件について、**層 B 完了項目** vs **層 A forward 待ち** を整理する。正式判定証跡は `doctrine_integration_gate4_<yyyymmdd>.md` に起票する。

## §3.4.1 通過条件チェックリスト

| #   | 条件                                    | 層  | 事前計算 | forward 待ち | 現状                                                                                                                                                                                                                                                                       |
| --- | --------------------------------------- | --- | -------- | ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | P4 Hard α=0.20 ROI 非悪化               | B+A | Optuna   | Gate 3 後    | **未着手**                                                                                                                                                                                                                                                                 |
| 2   | P5 Stage 3 四条件                       | A   | Shadow   | **4週必須**  | Stage 2 層 B 完走 — [sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) / [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)（mid4 gate 未達・記録済） / [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md) |
| 3   | P5 本番 4 週 FNR < 5%                   | A   | 週次     | forward      | 層 B thr≤0.10 PASS — [FNR pre_off](./doctrine_integration_P5_fnr_pre_off_20260527.md)                                                                                                                                                                                      |
| 4   | P9 READ 01/02 寄与                      | B   | shadow   | —            | 発火 0 waiver — [read_shadow](./doctrine_integration_P9_read_shadow_20260527b.md)                                                                                                                                                                                          |
| 5   | P14 時間制約 ≤ 1.3×                     | B   | bench    | —            | **PASS** 0.91× — [benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md)                                                                                                                                                                                   |
| 6   | P14 PL EV 改善                          | B   | replay   | —            | **waiver 可決** — [weekly EV replay](./doctrine_integration_P14_pl_weekly_ev_replay_20260527.md) / [minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md)（independent 維持）                                                                             |
| 7   | P17 Stage 4 リリース                    | B   | CI       | —            | **PASS** — [Stage 4](./doctrine_integration_P17_stage4_release_20260527.md)                                                                                                                                                                                                |
| 8   | P17 Stage 5 観察 1 週                   | A   | 週次     | **w23 待ち** | [kickoff](./doctrine_integration_P17_stage5_kickoff_20260527.md)                                                                                                                                                                                                           |
| 9   | Gate 4 層 A **連続4週**（短縮不可）     | A   | weekly   | **w23 待ち** | 未実行                                                                                                                                                                                                                                                                     |
| 10  | 新統計採用ゲート → 次クォーター持ち越し | —   | 合議     | —            | Plan §5.17.6.3                                                                                                                                                                                                                                                             |

## 層 B 完了サマリ（2026-05-27）

| 領域         | 状態       | 根拠                                                                                                                                                                                 |
| ------------ | ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| P5 Stage 2   | **PASS**   | 16/16 replay + adoption gate 記録 — [sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) / [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md) |
| P14 時間     | **PASS**   | 0.91× — [benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md)                                                                                                      |
| P14 EV       | **waiver** | 案 A 可決 — [minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md) / [weekly EV](./doctrine_integration_P14_pl_weekly_ev_replay_20260527.md)（`independent` 維持）  |
| P17 legacy   | **PASS**   | 410 — [prod verify](./doctrine_integration_P17_prod_legacy_410_verify_20260527.md)                                                                                                   |
| P17 PRO 統計 | **FAIL**   | w23 DB 未到達                                                                                                                                                                        |

## 2026-05-27 プローブ状況

```json
{
  "db_ready_count": 0,
  "first_db_ready_week": null,
  "w1_ready": false
}
```

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

## Gate 4 合議前タスク

1. [x] 層 B: P5 Stage 2 Shadow replay 16/16
2. [x] 層 B: P14 時間ベンチ PASS
3. [x] 層 B: P14 実週次 EV replay evidence 起票
4. [x] 層 B: Gate 4 rehearsal 更新 — [rehearsal](./doctrine_integration_gate4_rehearsal_20260527.md)
5. [x] forward 週到達前: P5 Stage 2 採用ゲート横断集計 — [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)
6. [ ] forward 週到達後: 層 A **連続4週** weekly + P17 Stage 5 統計
7. [x] P14 EV: Gate 4 部分合議で **PL 不採用 waiver 可決** — [minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md)（independent 既定維持）
8. [ ] 本テンプレートを `doctrine_integration_gate4_<判定日>.md` にコピーし判定結果を記入

## 参照

- [doctrine-integration-checklist.md](../../../work/plan/doctrine-integration-checklist.md) §3.4
- [gate3 formal prep](./doctrine_integration_gate3_formal_prep_20260527.md)（テンプレート形式の参考）
- [gate4 rehearsal](./doctrine_integration_gate4_rehearsal_20260527.md)
