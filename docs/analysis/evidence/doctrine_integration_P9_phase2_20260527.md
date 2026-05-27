# Doctrine Integration P9 — Phase 2 Decision 配線 — 2026-05-27

## 概要

Gate 3 部分合議 **案 A 可決**（[minutes](doctrine_integration_gate3_p9_council_minutes_20260527.md)）に続き、Plan §5.9 Phase 2 の **学習済みモデル接続・Decision dataset JOIN・READ 01/02 配線**を実装した。P5 本番 parquet 書き出しは未着手（Phase 2 範囲外）。

## 実装

| 成果物          | パス                                                 | 状態                     |
| --------------- | ---------------------------------------------------- | ------------------------ |
| 共有定数        | `src/vanguard/analysis/race_meta_constants.py`       | 完了                     |
| 推論モジュール  | `src/vanguard/analysis/race_meta_inference.py`       | 完了                     |
| 契約 API        | `src/vanguard/analysis/race_meta.py`                 | Phase 2 モデル接続       |
| Decision JOIN   | `src/vanguard/analysis/decision_dataset.py`          | `include_race_meta=True` |
| READ 01/02      | `src/vanguard/analysis/decision_race_meta_wiring.py` | 閾値凍結済               |
| Layer1 因果保護 | `configs/layer1_pure/banned_feature_columns.json`    | prefix 済                |

## モデル接続

- pickle 正本: `artifacts/race_meta/phase1/models/*.pkl`（Phase 1 学習済み）
- `predict_race_meta()` は pickle 存在時 LightGBM 推論、未配置時スタブ（一様 pace + controller ヒューリスティクス）
- キャッシュ: `get_cached_race_meta_model_bundle()` / `invalidate_race_meta_model_cache()`

## Decision dataset JOIN

```python
build_decision_dataset_from_predictions(
    predictions,
    include_race_meta=True,
    race_meta_model_dir=Path("artifacts/race_meta/phase1/models"),  # 任意
)
```

- `aggregate_race_features_from_predictions()` で race_id 単位集約
- race-meta 列は **ラベル直前**に broadcast（`decision_dataset_v0_2_race_meta_column_order` 整合）

## DECISION READ 01/02（Plan §5.9.3）

| READ | 条件                                  | delta |
| ---- | ------------------------------------- | ----- |
| 01   | style=差し × pace HIGH > 0.50         | +0.04 |
| 02   | controller > 0.80 × SUPER_SLOW > 0.30 | -0.05 |

P5 Decision scorer への score 寄与 Shadow 評価は **Gate 3 正式**待ち。

## 単体テスト

```bash
uv run pytest \
  tests/unit/analysis/test_race_meta_inference.py \
  tests/unit/analysis/test_race_meta.py \
  tests/unit/test_decision_contract.py \
  tests/unit/test_decision_dataset_race_meta.py \
  tests/unit/test_layer1_pure_guard.py -v
```

**28 ケース PASS**（2026-05-27 実行）

## Layer1 因果方向保護

- `pace_scenario_prob_*` / `track_bias_pred_*` は Layer1 入力禁止（prefix）
- `test_p9_race_meta_outputs_not_in_layer1_pure` で get_feature_columns(layer1_pure=True) を検証

## 未了（P5 / Gate 3 正式）

- [ ] P5 Decision 学習特徴量への race-meta 列本番書き出し
- [ ] DECISION READ 01/02 の Shadow スコア寄与評価
- [ ] Gate 3 正式 evidence

## 参照

- [Phase 2 prep](doctrine_integration_P9_phase2_prep_20260527.md)
- [Phase 1 evidence](doctrine_integration_P9_phase1_20260527.md)
- [Brier ablation](doctrine_integration_P9_brier_ablation_20260527.md)
- Plan §5.9.3 / runbook §9 Phase 2
