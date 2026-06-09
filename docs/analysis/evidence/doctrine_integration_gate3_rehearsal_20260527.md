# Doctrine Integration Gate 3 層 B リハーサル — 2026-05-27

## 概要

Plan §4.7 / runbook §0.8.2 に基づき、Gate 3 前の **層 B（過去週 replay / 準備検証）** を P8 / P5 関連ストラタで整理した。本証跡は Gate 正式判定（層 A）の **前提条件** であり、Gate 通過の **代替** ではない。

**2026-05-27 P12 canonical redo**: w06–w14 の `no_bet_breakdown` を canonical `{week}_portfolio_bets.csv` と整合する audit 出力 `race_decision` から再パッチ済 — [P12 batch §再実施](./doctrine_integration_P12_no_bet_breakdown_batch_20260527.md)（w08–w10 no_bet 件数修正）。

**2026-05-27 即時プローブ**（本バッチ）:

| コマンド                                            | 結果                                                      |
| --------------------------------------------------- | --------------------------------------------------------- |
| `uv run task analysis:probe-doctrine-forward-weeks` | `w1_ready: false`, `db_ready_count: 0`（w23–w26 DB 0 行） |
| `uv run task analysis:probe-p6-skip-races`          | `any_skip: false`                                         |
| `uv run pytest`（P10 gate2 / PLAY 隔離）            | **8 passed**                                              |

正本 JSON: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

## 規律遵守

| 項目                   | 結果                                                                           |
| ---------------------- | ------------------------------------------------------------------------------ |
| `progress.json` 非更新 | ✅ P5 parquet / Decision スキーマ検証は shadow 出力のみ                        |
| 本番週次 JSON 非上書き | ✅ 層 B 週次 CSV を入力に v0.2 parquet を `artifacts/decision_dataset/` へ分離 |
| 層 B / 層 A 分離       | ✅ 本ファイルは `*_rehearsal_*` 命名                                           |

## 関連 evidence（リンク）

| 論点                         | 証跡                                                                                                                                                |
| ---------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| P5 Phase 5.A 準備            | [P5 prep](./doctrine_integration_P5_prep_20260527.md)                                                                                               |
| P5 Phase 5.B OOF サンプル    | [5.B sample](./doctrine_integration_P5_phase5b_oof_sample_20260527.md)（v0.2 +0.006 悪化・正式 Brier 未）                                           |
| P9 READ Shadow               | [read_shadow 20260527b](./doctrine_integration_P9_read_shadow_20260527b.md)（発火 0 — waiver）                                                      |
| Gate 3 部分合議（P9 Brier）  | [minutes](./doctrine_integration_gate3_p9_council_minutes_20260527.md) / [pack](./doctrine_integration_gate3_p9_council_pack_20260527.md)           |
| Gate 3 部分合議（READ 閾値） | [minutes](./doctrine_integration_gate3_p9_read_council_minutes_20260527.md) / [pack](./doctrine_integration_gate3_p9_read_council_pack_20260527.md) |
| 層 B P13 連続出力            | [P13 layer B streak](./doctrine_integration_P13_layer_b_streak_20260526.md)（w19–w20 2 週 PASS）                                                    |
| P2 zone_share WF（参照）     | [P2 zone_share WF](./doctrine_integration_P2_zone_share_wf_20260525.md)                                                                             |

## 層 B ステータス（P8 / P5）

| Phase | 層 B 対象                                            | 状態          | 根拠                                                                                                                                                             |
| ----- | ---------------------------------------------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P8    | Phase 8.A i–ii + 8.B v–vii + 8.C viii–x + **8.D ix** | **層 B PASS** | [8.D ix](./doctrine_integration_P8_odds_flow_signed_20260527.md) / [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md)                        |
| P5    | v0.2 列 + parquet + LightGBM hook                    | **PASS**      | [prep](./doctrine_integration_P5_prep_20260527.md) — w10 666×25、単体 4 tests PASS                                                                               |
| P5    | Phase 5.B 全 OOF batch                               | **PASS**      | [全 OOF batch](./doctrine_integration_P5_oof_full_batch_20260527.md)                                                                                             |
| P5    | Phase 5.B pre_off feature_set                        | **PASS**      | [pre_off batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md)（Brier 同等）                                                                           |
| P11   | Pre-Off 配線 + 寄与上限                              | **PASS**      | [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)                                                                                                |
| P5    | `false_negative_rate < 5%` Shadow                    | **PASS**      | thr ≤ 0.10 — [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) / [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) |
| P9    | race-meta / READ（Gate 3 関連）                      | **部分**      | 部分合議 4 件可決・正式 Gate 3 は **延期**（層 A forward 待ち）                                                                                                  |

## ストラタ別結果（runbook §0.8.2）

標準レンジ **2026w06–w14**。P8 未着手のため P5 準備検証と P13 層 B を主記録とする。

### 早期（w06〜w08）— P5 準備 / P13 スキーマ — PASS

| 週  | P5 v0.2 parquet | P13 doctrine_alignment | P8 SHAP | 判定 |
| --- | --------------- | ---------------------- | ------- | ---- |
| w06 | 未実行（任意）  | Gate 1 rehearsal 済    | 未着手  | PASS |
| w07 | 未実行（任意）  | Gate 1 rehearsal 済    | 未着手  | PASS |
| w08 | 未実行（任意）  | Gate 1 rehearsal 済    | 未着手  | PASS |

**確認**: P2 `zone` 列・P13 `zone_share` スキーマが Gate 1 層 B で PASS 済であること。

### 中期（w10〜w13）— P5 Decision v0.2 — 部分 PASS

| 週  | v0.2 parquet export   | LightGBM v0_2 hook               | P8 ablation                                                               | 判定          |
| --- | --------------------- | -------------------------------- | ------------------------------------------------------------------------- | ------------- |
| w10 | **PASS**（666 rows）  | single_class（教師なし・想定内） | [8.A i](./doctrine_integration_P8_body_weight_z_3runs_20260527.md) 等     | **部分 PASS** |
| w11 | **PASS**（1038 rows） | single_class                     | 8.B v–vii スモーク完走                                                    | PASS          |
| w12 | **PASS**（1013 rows） | single_class                     | 同上                                                                      | PASS          |
| w13 | **PASS**（986 rows）  | single_class                     | [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) | PASS          |

**確認**: `decision_dataset` ビルダが v0.2 + race-meta 列を shadow 週次 CSV から書き出せること（[prep](./doctrine_integration_P5_prep_20260527.md)）。

### 後期（w18〜w20）— P13 層 B 連続 — PASS

| 週  | doctrine_alignment | hit_rate verdict | 判定 |
| --- | ------------------ | ---------------- | ---- |
| w19 | available=true     | normal           | PASS |
| w20 | available=true     | above_high       | PASS |

正本: [P13 layer B streak](./doctrine_integration_P13_layer_b_streak_20260526.md)

## 全体判定（runbook §0.8.2 PASS/FAIL 表）

| ストラタ / 項目      | 状態          | 備考                                                                                                         |
| -------------------- | ------------- | ------------------------------------------------------------------------------------------------------------ |
| early（P13/P2 装置） | **PASS**      | Gate 1 層 B 継承                                                                                             |
| mid（P5 v0.2）       | **部分 PASS** | w10 のみ検証済                                                                                               |
| late（P13 連続）     | **PASS**      | w19–w20 2 週                                                                                                 |
| P8 Phase A–D         | **PASS**      | 8.D ix 完了 — [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md)                         |
| P5 Phase 5.B 正式    | **PASS**      | 全 OOF + pre_off + FNR 層 B                                                                                  |
| P11 Pre-Off          | **PASS**      | connect + v0_2_pre_off feature_set                                                                           |
| P9 部分合議          | **proceed**   | 正式 Gate 3 は層 A 待ち                                                                                      |
| **合計**             | **層 B PASS** | Gate 3 **正式判定**は層 A forward 待ち — [formal prep](./doctrine_integration_gate3_formal_prep_20260527.md) |

## 未了（層 A / Gate 3 正式）

- [x] P8 Phase D 完了（`odds_flow_signed`）— [8.D](./doctrine_integration_P8_odds_flow_signed_20260527.md) / [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md)
- [x] P5 Phase 5.B 全 OOF Brier 比較 + pre_off feature_set + `false_negative_rate < 5%` Shadow
- [x] P11 `DecisionInputContract` 時間軸ガード単体 + 寄与上限 — [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)
- [ ] forward 連続2週（加速）での Gate 3 合議判定（§3.3）— [formal prep](./doctrine_integration_gate3_formal_prep_20260527.md)

## 参照

- [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §2.2 / §3.3
- [gate2 rehearsal 20260527](./doctrine_integration_gate2_rehearsal_20260527.md)（P3/P6 層 B 正本）
