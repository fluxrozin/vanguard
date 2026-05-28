# Doctrine Integration 層 B+ B+-5 — P5 disagreement / FNR 再集計 — 2026-05-28

## 概要

DB 待ち期間の **層 B+** タスクとして、P5 Phase 5.C disagreement 集計と FNR Shadow（v0_2）を再実行し、Gate 4 / P5 Stage 3 合議準備を更新した。本番 `decision_score_threshold=0` は変更しない。

## 実行

```bash
# disagreement（v0_2 モデル・w10–w13）
uv run python scripts/run_p5_disagreement_shadow_report.py \
  --output-dir artifacts/decision_dataset/p5_disagreement_shadow_20260528 \
  --model-path artifacts/decision_dataset/p5_fnr_shadow_v0_2_20260527/decision_lgbm_v0_2.pkl

# FNR（v0_2 再学習・w10–w13）
uv run python scripts/run_p5_fnr_shadow_layer_b.py \
  --feature-set v0_2 \
  --output-dir artifacts/decision_dataset/p5_fnr_shadow_v0_2_layer_b_20260528

# Stage 2 採用ゲート横断（既存スクリプト再実行）
uv run task analysis:p5-stage2-adoption-gate-report
```

## disagreement 集計（4 週合算）

正本: `artifacts/decision_dataset/p5_disagreement_shadow_20260528/p5_disagreement_shadow_report.json`

| 指標                         | 値    |
| ---------------------------- | ----- |
| 分析レース数                 | 264   |
| 一致率（agreement_rate）     | 38.6% |
| Portfolio BET / Decision NO  | 160   |
| Portfolio NO / Decision BET  | 2     |

**解釈**: Portfolio ルールが BET し Decision が NO_BET と判定するケースが多数（thr=0.05）。本番 threshold=0 のため執行は Portfolio 正本のまま。Gate 4 の D1-R1 再合議資料として保持する。

## FNR（v0_2・thr ≤ 0.10 — Gate 基準）

正本: `artifacts/decision_dataset/p5_fnr_shadow_v0_2_layer_b_20260528/p5_fnr_shadow_summary.json`

| week    | bet races | FNR @0.05 | FNR @0.10 |
| ------- | --------- | --------- | --------- |
| 2026w10 | 39        | 0%        | 0%        |
| 2026w11 | 56        | 0%        | 0%        |
| 2026w12 | 53        | 0%        | 0%        |
| 2026w13 | 54        | 0%        | 0%        |

**判定**: thr ≤ 0.10 で **全週 FNR < 5%** — [2026-05-27 正本](./doctrine_integration_P5_fnr_v0_2_20260527.md) と整合。

## Stage 2 採用ゲート

正本: `artifacts/decision_dataset/p5_stage2_adoption_gate_20260527/p5_stage2_adoption_gate_report.json`（再実行で更新なし・参照維持）

## 関連

| テーマ              | パス                                                                                          |
| ------------------- | --------------------------------------------------------------------------------------------- |
| Stage 2 sweep       | [sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)                          |
| adoption gate       | [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)                   |
| disagreement 初回 | [disagreement](./doctrine_integration_P5_disagreement_shadow_20260527.md)                 |
| Gate 4 prep         | [formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)                           |
