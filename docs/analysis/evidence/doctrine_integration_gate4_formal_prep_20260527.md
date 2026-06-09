# Doctrine Integration Gate 4 正式判定 — 準備テンプレート — 2026-05-27

**最終更新**: 2026-05-28（P4 Hard 50t・層 B gate10 未達・最適化手法レビュー追記）

## 概要

checklist §3.4 の Gate 4 通過条件について、**層 B 完了項目** vs **層 A forward 待ち** を整理する。正式判定証跡は `doctrine_integration_gate4_<yyyymmdd>.md` に起票する。

**P4 Hard（2026-05-28）**: Optuna 50t **完走**・層 B replay **完走**・gate10 **未達** → **Firm bounded 維持**（本番 Hard 置換なし）。根因整理: [portfolio opt methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)

## §3.4.1 通過条件チェックリスト

| #   | 条件                                    | 層  | 事前計算 | forward 待ち | 現状                                                                                                                                                                                                    |
| --- | --------------------------------------- | --- | -------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | P4 Hard α=0.20 ROI 非悪化               | B+A | Optuna   | Gate 3 後    | **層 B 未達**（50t best trial 36）/ **Firm 維持** — [hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md) / [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md) |
| 2   | P5 Stage 3 四条件                       | A   | Shadow   | **4週必須**  | Stage 2 層 B 完走 — [minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md)（**#1 可決 / #2–4 延期**）· D1-R1 待ち                                                                      |
| 3   | P5 本番 4 週 FNR < 5%                   | A   | 週次     | forward      | 層 B thr≤0.10 PASS — [FNR pre_off](./doctrine_integration_P5_fnr_pre_off_20260527.md)                                                                                                                   |
| 4   | P9 READ 01/02 寄与                      | B   | shadow   | —            | 発火 0 waiver — [read_shadow](./doctrine_integration_P9_read_shadow_20260527b.md)                                                                                                                       |
| 5   | P14 時間制約 ≤ 1.3×                     | B   | bench    | —            | **PASS** 0.91× — [benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md)                                                                                                                |
| 6   | P14 PL EV 改善                          | B   | replay   | —            | **waiver 可決** — [weekly EV replay](./doctrine_integration_P14_pl_weekly_ev_replay_20260527.md) / [minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md)（independent 維持）          |
| 7   | P17 Stage 4 リリース                    | B   | CI       | —            | **PASS** — [Stage 4](./doctrine_integration_P17_stage4_release_20260527.md)                                                                                                                             |
| 8   | P17 Stage 5 観察 1 週                   | A   | 週次     | **w23 待ち** | [kickoff](./doctrine_integration_P17_stage5_kickoff_20260527.md)                                                                                                                                        |
| 9   | Gate 4 層 A **連続4週**（短縮不可）     | A   | weekly   | **w23 待ち** | 未実行                                                                                                                                                                                                  |
| 10  | 新統計採用ゲート → 次クォーター持ち越し | —   | 合議     | —            | **可決** — [stats deferral minutes](./doctrine_integration_gate4_p17_stats_deferral_minutes_20260528.md) / [handover](./doctrine_integration_P17_next_quarter_handover_20260527.md)（2026-05-28）       |

## 層 B 完了サマリ（2026-05-28 更新）

| 領域         | 状態       | 根拠                                                                                                                                                                                                            |
| ------------ | ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P4 Hard      | **FAIL**   | 50t 完走・replay OK・gate10 未達 — [hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md) / [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)（**Firm bounded 維持**） |
| P5 Stage 2   | **PASS**   | 16/16 replay + adoption gate 記録 — [sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) / [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)                            |
| P14 時間     | **PASS**   | 0.91× — [benchmark](./doctrine_integration_P14_pl_shadow_benchmark_20260527.md)                                                                                                                                 |
| P14 EV       | **waiver** | 案 A 可決 — [minutes](./doctrine_integration_gate4_p14_council_minutes_20260527.md) / [weekly EV](./doctrine_integration_P14_pl_weekly_ev_replay_20260527.md)（`independent` 維持）                             |
| P17 legacy   | **PASS**   | 410 — [prod verify](./doctrine_integration_P17_prod_legacy_410_verify_20260527.md)                                                                                                                              |
| P17 PRO 統計 | **FAIL**   | w23 DB 未到達                                                                                                                                                                                                   |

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
9. [x] P5 Phase 5.D 合議パック — [stage3 pack](./doctrine_integration_P5_stage3_council_pack_20260528.md) / overlay `configs/portfolio/portfolio_prod_decision_overlay.toml`
10. [x] P17 新統計採用ゲート — 次クォーター持ち越し議事録 — [stats deferral minutes](./doctrine_integration_gate4_p17_stats_deferral_minutes_20260528.md)（2026-05-28）
11. [x] P14 本番 Shadow 着手判定 — 案 A 完結（checklist §2 反映）
12. [x] P4 Hard 層 B — 50t Optuna + replay + gate10 判定 — [hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md)
13. [ ] P4 最適化改善（P4-OPT-1〜4）— [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)（合議優先度待ち・本番置換なし）

## 参照

- [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §3.4
- [gate3 formal prep](./doctrine_integration_gate3_formal_prep_20260527.md)（テンプレート形式の参考）
- [gate4 rehearsal](./doctrine_integration_gate4_rehearsal_20260527.md)
