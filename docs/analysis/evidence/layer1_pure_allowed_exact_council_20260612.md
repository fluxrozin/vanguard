# Layer1 pure — `allowed_exact` 合議（2026-06-12）

## 要点

- **目的**: P0 B-1 で「`allowed_exact` は spec 正式化 + 合議必須」を満たす。
- **結論**: 現行 **2 列を維持** — 追加・削除は行わない。

## 対象列

| 列名                       | 禁止規則との関係             | 維持理由                                                                                                  |
| -------------------------- | ---------------------------- | --------------------------------------------------------------------------------------------------------- |
| `implied_prob_delta_t2_t6` | `_t6` 接尾辞 · `implied_` 系 | T-2→T-6 の **オッズ軌道デルタ**（確定結果列ではない）。Meta/Layer1 比較で既存利用                         |
| `implied_prob_delta_t5_t6` | 同上                         | T-5→T-6 デルタ。契約は [`odds-time-pipeline-design.md`](../../spec/odds-time-pipeline-design.md) の時点列 |

正本 JSON: `configs/layer1_pure/banned_feature_columns.json` · spec: [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §5。

## 合議決定

| #   | 質問                                | 決定                                                                   |
| --- | ----------------------------------- | ---------------------------------------------------------------------- |
| 1   | 2 列を pure 例外として維持するか    | **はい** — 削除しない                                                  |
| 2   | 新規 `allowed_exact` 追加           | **今回なし** — 追加は別途四半期合議 + 衝突 grep 必須                   |
| 3   | guard 拡充（prefix/suffix）との整合 | **整合** — 2 列のみ `allowed_exact` で許可、他市場列 25 本は violation |

## 根拠（B-1 修正後）

- §G-1a: 市場列 27 本のうち allowed 2 列以外は **全件 violation**
- §G-1b: 本番 pure TOML 相当特徴列は **violation 0**
- P0 計画制約: 禁止列の安易追加はしない · `allowed_exact` 変更も同級承認

## 参照

- P0 完了: [`p0_closure_report_20260612.md`](./p0_closure_report_20260612.md)
- PR #7 B-1
