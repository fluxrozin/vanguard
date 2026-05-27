# Doctrine Integration P11 — Pre-Off 配線 — 2026-05-27

## 概要

Plan §5.11 に従い、Pre-Off 骨格（[skeleton](./doctrine_integration_P11_pre_off_skeleton_20260527.md)）から **dataset 書き出し** と **decision_scorer 配線** を完了した。

## 実装

| 項目           | 内容                                                                       |
| -------------- | -------------------------------------------------------------------------- |
| モジュール     | `src/vanguard/analysis/pre_off_features.py`                                |
| dataset        | `include_pre_off_extras=True` → `body_weight_today_z` / `odds_flow_signed` |
| CLI            | `build_decision_dataset.py --include-pre-off-extras`                       |
| scorer         | `score_predictions(..., apply_pre_off=True)` + 寄与上限 0.20               |
| 単一ソース規律 | `pre_off_contribution_scale` — 1 ソース=0.5×、2 ソース方向一致=1.0×        |
| 禁止列         | `body_weight_today_z` / `odds_flow_signed` を banned `exact` に追加        |

## 検証

```bash
uv run pytest tests/unit/analysis/test_pre_off_features.py tests/unit/test_decision_scorer.py -k pre_off -v
uv run task quality:backend
```

| 指標                  | 値                                                           |
| --------------------- | ------------------------------------------------------------ |
| Pre-Off 単体          | **9 passed**                                                 |
| 契約 cap テスト       | **PASS**（`test_decision_contract.py`）                      |
| 単一ソース < 複数一致 | **PASS**（`test_single_source_pre_off_weaker_than_aligned`） |

## 未完了（本番）

- [x] `decision_train` feature_set 拡張（v0_2_pre_off / v0_2_race_meta_pre_off）— [pre_off batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md)
- [ ] 本番 `decision_score_threshold > 0` 有効化 — P3 Prod GO **充足済**・**P5 合議待ち**

## 参照

- Plan §5.11.3 / runbook §11
- [P8 Phase 8.D](./doctrine_integration_P8_odds_flow_signed_20260527.md)
