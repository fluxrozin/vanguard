# Doctrine Integration P2 — Layer1 OOF Brier 不変 evidence — 2026-05-25

## 概要

Gate 1 §3.1.1「`zone_filter_enabled=False` のままで Layer1 OOF Brier が完全一致」を、**rank_ratio の Layer1 非侵入**により担保した。Portfolio 層の zone 列付与は Layer1 学習パイプラインと独立である。

## 論理

1. `rank_ratio` は `zone.py` で Portfolio 候補にのみ付与される（`portfolio_simulator.attach_zone_columns_to_candidates`）
2. `get_feature_columns()` の出力に `rank_ratio` は**存在しない**（`odds_rank_ratio` のみ features 側にあり、layer1_pure で除外 + banned）
3. `configs/layer1_pure/banned_feature_columns.json` への `rank_ratio` 追加は**防御的登録**であり、既存学習列集合を変えない
4. よって WF 再実行なしでも OOF Brier 不変が成立する（runbook §2.5・§2.6）

## 自動検証

```bash
uv run python scripts/verify_doctrine_p2_layer1_brier_invariant.py
uv run pytest tests/unit/test_layer1_pure_guard.py tests/unit/analysis/test_portfolio_zone.py -v
```

出力 JSON: `artifacts/doctrine_integration/p2_layer1_brier_invariant_20260525.json`

## 検証結果（2026-05-25）

| 項目                                     | 結果                     |
| ---------------------------------------- | ------------------------ |
| `rank_ratio` ∈ banned exact              | ✅                       |
| `rank_ratio` ∈ Layer1 training cols      | ❌（不在＝期待）         |
| `odds_rank_ratio` ∈ Layer1 training cols | ❌（layer1_pure で除外） |
| `assert_layer1_training_columns_pure`    | ✅ PASS                  |
| `structural_invariant`                   | ✅ **true**              |

## Portfolio 側リグレッション

`zone_filter_enabled=False` 時の候補無変更は `tests/unit/analysis/test_portfolio_zone.py::TestZoneEvFilterRegression` で固定済み。

## Gate 1 判定

**P2 Layer1 OOF Brier 一致: PASS**（構造的不変 + 単体テスト）
