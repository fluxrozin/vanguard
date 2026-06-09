# Doctrine Integration Gate 3 正式判定 — 準備テンプレート — 2026-05-27

## 概要

checklist §3.3 の Gate 3 通過条件について、**層 B 完了項目** vs **層 A forward 待ち** を整理する。正式判定証跡は `doctrine_integration_gate3_<yyyymmdd>.md` に起票する。

## §3.3.1 通過条件チェックリスト

| #   | 条件                                        | 層  | 事前計算 | forward 待ち  | 現状                                                                                                              |
| --- | ------------------------------------------- | --- | -------- | ------------- | ----------------------------------------------------------------------------------------------------------------- |
| 1   | P8 Phase A i・ii SHAP top-30                | B   | Layer1   | —             | **PASS** — rank 19/57 — [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md)                    |
| 2   | P8 Phase B v–vii WF スモーク                | B   | ablation | —             | **PASS** — vi/vii 低寄与 waiver                                                                                   |
| 3   | P8 Phase C viii・x WF スモーク              | B   | ablation | —             | **PASS**                                                                                                          |
| 4   | P8 Phase D `odds_flow_signed`               | B   | dataset  | —             | **PASS** — [8.D](./doctrine_integration_P8_odds_flow_signed_20260527.md)                                          |
| 5   | P9 pace_scenario OOF Brier                  | B   | 学習     | —             | **部分合議可決** — [minutes](./doctrine_integration_gate3_p9_council_minutes_20260527.md)                         |
| 6   | P9 race-meta 因果方向保護                   | B   | banned   | —             | **PASS**                                                                                                          |
| 7   | P9 Phase 2 配線                             | B   | wiring   | —             | **PASS** — [Phase 2](./doctrine_integration_P9_phase2_20260527.md)                                                |
| 8   | P9 READ 01/02 Shadow                        | B   | shadow   | —             | **waiver** — 発火 0 — [read_shadow](./doctrine_integration_P9_read_shadow_20260527b.md)                           |
| 9   | P5 Phase 5.B v0.2 OOF Brier ≥ v0.1          | B   | OOF      | —             | **PASS** — [全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md)                                   |
| 10  | P5 Phase 5.B pre_off feature_set Brier 同等 | B   | OOF      | —             | **PASS** — [pre_off batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md)                               |
| 11  | P5 FNR Shadow < 5%                          | B   | shadow   | —             | **PASS** — [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md)                                |
| 12  | P11 時間軸ガード + 寄与上限 0.20            | B   | 単体     | —             | **PASS** — [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)                                      |
| 13  | 凍結: 調教タイム系 iii・iv 未着手           | B   | 確認     | —             | **PASS** — [P8 prep](./doctrine_integration_P8_kickoff_prep_20260527.md)                                          |
| 14  | P17 Stage 2 Frontend 完了                   | B   | CI       | —             | **PASS** — PR #4 マージ済                                                                                         |
| 15  | Gate 3 層 A 連続2週（加速）正式判定         | A   | weekly   | **w23 待ち**  | 未実行                                                                                                            |
| 16  | P8 / P11 **本番着手判定**                   | B   | 合議     | 層 A 正式待ち | **2026-05-28 可決** — [minutes](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)（P5 含む） |

## 層 A forward データが必要な項目

- **層 A 週次**: W1–W2（2026w23–w24）連続2週 — `scripts/run_doctrine_layer_a_weekly.sh`
- **Gate 3 合議**: 運用責任者 + モデル責任者 + 思想責任者
- **P8 / P11 Prod 配線**: P3 Prod GO **充足済** — threshold>0 は P5 / P8 / P11 **着手判定合議**後

## 層 B 完了サマリ（2026-05-27）

| 領域 | 状態             | 根拠                                                                                                                                                                                  |
| ---- | ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P8   | **層 B PASS**    | Phase 8.A–D 全完 — [rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md)                                                                                                    |
| P5   | **層 B PASS**    | Stage2 replay + adoption gate 記録 — [sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) / [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md) |
| P11  | **層 B PASS**    | skeleton + connect — [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)                                                                                                |
| P9   | **部分 proceed** | 部分合議 4 件可決 — 正式は層 A 待ち                                                                                                                                                   |

## 2026-05-27 プローブ状況

```json
{
  "db_ready_count": 0,
  "first_db_ready_week": null,
  "w1_ready": false
}
```

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

**w23–w26**: DB 0 行 — 層 A weekly は **未実行**（データ未到達のため正しい）。

## Gate 3 合議前タスク

1. [x] 層 B: P8 Phase A–D + SHAP review
2. [x] 層 B: P5 全 OOF Brier + pre_off feature_set
3. [x] 層 B: P11 Pre-Off 配線 + 寄与上限
4. [x] 層 B: Gate 3 rehearsal evidence — [rehearsal](./doctrine_integration_gate3_rehearsal_20260527.md)
5. [ ] forward 週到達後: `bash scripts/run_doctrine_layer_a_weekly.sh 2026w23`（連続2週）
6. [ ] 本テンプレートを `doctrine_integration_gate3_<判定日>.md` にコピーし判定結果を記入

## 部分合議（2026-05-27 済）

- P9 pace_scenario Brier — **案 A 可決** — [minutes](./doctrine_integration_gate3_p9_council_minutes_20260527.md)
- P9 DECISION READ 01/02 — **waiver** — [read minutes](./doctrine_integration_gate3_p9_read_council_minutes_20260527.md)
- P8 vi/vii SHAP — **低寄与 waiver** — [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md)

## 参照

- [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §3.3
- [gate3 rehearsal 20260527](./doctrine_integration_gate3_rehearsal_20260527.md)
- [gate2 formal prep](./doctrine_integration_gate2_formal_prep_20260527.md)（テンプレート形式の参考）
