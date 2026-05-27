# Doctrine Integration P9 — READ 01/02 Shadow 評価 — 2026-05-27

## 概要

Plan §5.9.3 の **DECISION READ 01/02** delta 関数を層 B（w10–w13 週次 predictions）で Shadow 評価した。本番 Decision スコア配線前の **寄与件数・発火率**を記録する。P5 Phase 5.A（v0.2 + race-meta 列）に依存する。

## 実行コマンド

```bash
uv run python scripts/evaluate_p9_read_shadow.py --eval-id 20260527
```

## 規律

| 項目    | 結果                          |
| ------- | ----------------------------- |
| 層      | B（過去週 replay）            |
| Prod GO | **禁止**                      |
| P5 依存 | v0.2 + race-meta 列（準備済） |

## 週次結果

| 週  | n_rows | READ 01 fired | READ 02 fired | READ 01 rate | READ 02 rate |
| --- | ------ | ------------- | ------------- | ------------ | ------------ |
| w10 | 666    | 0             | 0             | 0.0          | 0.0          |
| w11 | 1038   | 0             | 0             | 0.0          | 0.0          |
| w12 | 1013   | 0             | 0             | 0.0          | 0.0          |
| w13 | 986    | 0             | 0             | 0.0          | 0.0          |

**合計**: 3703 rows — READ 01/02 発火 **0 件**

## 所見

### READ 01（差し × ハイペース +0.04）

- 発火条件: `style_pred == "差し"` かつ `pace_scenario_prob_HIGH > 0.50`
- 週次 `predictions_meta_week.csv` に **`horse_stalker_prob` 等の脚質列が未同梱**のため、`style_pred` は全行「逃げ」相当（front prob デフォルト 0）となり READ 01 は発火しない。

### READ 02（逃げ独走 × 超スロー -0.05）

- 発火条件: `pace_controller_strength > 0.80` かつ `pace_scenario_prob_SUPER_SLOW > 0.30`
- race-meta モデル（Phase 1 pickle）出力では当該閾値を同時満たすレースが **0 件**（heuristic / 学習済みモデルともに conservative）。

## Gate 3 checklist 向け判定

| 条件                      | 状態                                                    |
| ------------------------- | ------------------------------------------------------- |
| READ 01/02 delta 関数配線 | ✅ コード済（P9 Phase 2）                               |
| Shadow スコア寄与評価     | ✅ **本 replay 完了**（発火 0 — データ/閾値要因を記録） |
| Gate 3 正式 PASS          | ❌ — 発火 0 では思想整合の実効検証不足                  |

## 集計 JSON

`artifacts/decision_shadow/p9_read_20260527/p9_read_shadow_20260527.json`

## 次アクション

- [ ] 週次 predictions export に `horse_front_runner_prob` / `horse_stalker_prob` / `horse_closer_prob` を同梱（Layer1 学習列ではなく Decision Shadow 専用 export）
- [ ] READ 02 閾値感度（controller 0.70 / SUPER_SLOW 0.25）の ablation
- [ ] P5 Stage 2 Shadow 時に Decision scorer へ delta 合成配線

## 参照

- [P9 Phase 2 prep](doctrine_integration_P9_phase2_prep_20260527.md)
- [P5 prep](doctrine_integration_P5_prep_20260527.md)
