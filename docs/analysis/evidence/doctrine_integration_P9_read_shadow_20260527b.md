# Doctrine Integration P9 — READ 01/02 Shadow 評価（脚質列同梱後）— 2026-05-27

## 概要

週次 `predictions_meta_week.csv` への **脚質確率列同梱**（`weekly_predictions_export.ensure_decision_style_columns`）後、層 B w10–w13 で READ Shadow を再評価した。

## 実行コマンド

```bash
# w10–w13 週次 CSV を脚質列付きで再抽出
for w in 2026w10 2026w11 2026w12 2026w13; do
  uv run task analysis:filter-weekly-predictions -- \
    --week-label "$w" \
    --input-path artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260526-011328/predictions_meta.csv \
    --output-path "artifacts/monitoring/mvp_weekly/${w}_predictions_meta_week.csv"
done

uv run python scripts/evaluate_p9_read_shadow.py --eval-id 20260527b
```

## 脚質列同梱

| 列                        | ソース                                 |
| ------------------------- | -------------------------------------- |
| `horse_front_runner_prob` | DB `entry_stats` + `race_entries` JOIN |
| `horse_stalker_prob`      | 脚質カウント / `horse_race_count`      |
| `horse_closer_prob`       | 同上                                   |

w10 診断: `style_pred` 分布 — 差し 264 / 追込 246 / 逃げ 156（666 rows）。

## 週次結果

| 週  | n_rows | READ 01 fired | READ 02 fired | READ 01 rate | READ 02 rate |
| --- | ------ | ------------- | ------------- | ------------ | ------------ |
| w10 | 666    | 0             | 0             | 0.0          | 0.0          |
| w11 | 1038   | 0             | 0             | 0.0          | 0.0          |
| w12 | 1013   | 0             | 0             | 0.0          | 0.0          |
| w13 | 986    | 0             | 0             | 0.0          | 0.0          |

**合計**: 3703 rows — READ 01/02 発火 **0 件**（脚質列修正前と同数）

## 所見

### READ 01（差し × ハイペース +0.04）

- 脚質列同梱により `style_pred == "差し"` は **264+ 行/週で成立**するが、`pace_scenario_prob_HIGH` の **max ≈ 0.32**（w10）であり閾値 **0.50 を一度も超えない**。
- 発火 0 の主因は **race-meta モデル出力の conservative 性**（脚質列欠損ではない）。

### READ 02

- 前回同様、閾値同時充足 0 件。

## Gate 3 checklist 向け判定

| 条件                     | 状態                            |
| ------------------------ | ------------------------------- |
| 週次 export 脚質列       | ✅ 実装済                       |
| READ 01/02 Shadow 再評価 | ✅ 本 replay 完了               |
| READ 01 非ゼロ発火       | ❌ — pace HIGH 閾値 ablation 要 |

## 集計 JSON

`artifacts/decision_shadow/p9_read_20260527b/p9_read_shadow_20260527b.json`

## 次アクション

- [ ] READ 01 閾値感度（HIGH 0.40 / 0.35）ablation
- [ ] READ 02 閾値感度（controller 0.70 / SUPER_SLOW 0.25）
- [x] P5 Stage 2 Shadow TOML + portfolio replay — [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md)（**16/16 OK**・Decision scorer delta 合成は未）

## 参照

- [初回 Shadow（脚質未同梱）](doctrine_integration_P9_read_shadow_20260527.md)
- `src/vanguard/analysis/weekly_predictions_export.py`
