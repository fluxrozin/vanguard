# Meta primary CSV — popularity 列監査 (2026-06-12)

## 要点

- **目的**: 週次 primary meta CSV に確定人気 `popularity` が載っているか確認し、M-6 修正の根拠とする。
- **結論**: **2026w23 は列あり** · **2026w22 は列なし**。runner / optimizer は **将来混入防止のため exclude 固定**。

## 確認コマンド

```bash
head -1 artifacts/monitoring/mvp_weekly/2026w23_predictions_meta_week.csv | tr ',' '\n' | rg -x popularity
head -1 artifacts/monitoring/mvp_weekly/2026w22_predictions_meta_week.csv | tr ',' '\n' | rg -x popularity
```

## 結果

| 週      | ファイル                                                            | `popularity` 列 |
| ------- | ------------------------------------------------------------------- | --------------- |
| 2026w23 | `artifacts/monitoring/mvp_weekly/2026w23_predictions_meta_week.csv` | **あり**        |
| 2026w22 | `artifacts/monitoring/mvp_weekly/2026w22_predictions_meta_week.csv` | なし            |

## コード対応

- `meta_model_runner._build_feature_columns` · `meta_model_optimizer._build_feature_columns` の exclude に `popularity` を追加。
- テスト: `tests/unit/test_meta_model_runner_popularity_exclude.py` (§G-7)。
- 再学習要否: [`meta_popularity_retrain_decision_20260612.md`](./meta_popularity_retrain_decision_20260612.md) — **即時再学習不要** · 次回 meta 再学習は exclude 済みコードで実行。
