# Doctrine Integration P8 — Phase 8.D odds_flow_signed — 2026-05-27

## 概要

Plan §5.8 Phase 8.D（特徴量 ix）として、Decision 専用列 `odds_flow_signed` を実装した。Layer1 純粋契約禁止列へ追加し、Decision v0.2+Pre-Off スキーマへ組み込む。

## 実装

| 項目             | 内容                                                                                            |
| ---------------- | ----------------------------------------------------------------------------------------------- |
| 計算             | `pre_off_features.compute_odds_flow_signed_array` — `log(pre_race / closing)`                   |
| Decision dataset | `build_decision_dataset_from_predictions(..., include_pre_off_extras=True)`                     |
| 禁止列           | `configs/layer1_pure/banned_feature_columns.json` に `odds_flow_signed` / `body_weight_today_z` |
| Scorer           | `decision_scorer.apply_pre_off_score_adjustment` + `apply_pre_off=True`                         |
| 契約             | `decision_contract.decision_dataset_v0_2_pre_off_column_order()`                                |

## 実行

```bash
uv run task analysis:p8-odds-flow-signed-smoke
uv run pytest tests/unit/analysis/test_pre_off_features.py -v
```

## 結果

| 指標                 | 値                                               |
| -------------------- | ------------------------------------------------ |
| 単体テスト           | **9 passed**（`test_pre_off_features.py`）       |
| Decision scorer 連携 | **PASS**（`test_decision_scorer.py` Pre-Off 節） |
| Layer1 混入          | **なし**（banned `exact` 登録済）                |

## 解釈

- `odds` (closing) と `db_pre_race_odds` (t6) から flow を算出。正=オッズ短縮（市場支持）。
- 本番 LightGBM 入力列には未追加（P5 Stage 3 待ち）。Shadow スコア調整経路のみ配線。

## 参照

- [P11 Pre-Off connect](./doctrine_integration_P11_pre_off_connect_20260527.md)
- [P8 kickoff prep](./doctrine_integration_P8_kickoff_prep_20260527.md)
- `src/vanguard/analysis/pre_off_features.py`
