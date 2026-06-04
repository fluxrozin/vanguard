# Phase Q Q1 — 見送り指標 (skip_metrics) 計測基盤修正

## 目的

pro_preset_quint 長期 BT レビューで、見送り仮想回収 (S04) に EV 未達候補 (below_ev) が混ざっていた不整合を修正する。

## いつ

- 2026-06-04 — Phase Q Q1 実装

## 何を

- 対象: `standard_v3_audit_collect` · `standard_v3_backtest_review` の見送り指標集計
- スコープ: 計測のみ。本番 TOML / flag は変更しない

## なぜ

- audit 収集では `below_ev` と `executable_not_selected` を別行で記録している
- 一方 `_skip_metrics` の S04 (`virtual_skipped_executable`) は `skipped_df` 全体を集計していた
- note は「EV 通過未購入のみ」と書いているのに、実数が一致していなかった

## 修正内容

1. `filter_skipped_below_ev` / `filter_skipped_executable_not_selected` を追加し、見送り候補を分離する
2. S04 正本 (`virtual_skipped_executable`) は `executable_not_selected` のみを入力とする
3. `virtual_skipped_below_ev` を追加し、below_ev 側の仮想回収を JSON に分離する
4. audit カウンタに `n_executable_not_selected` · `n_skipped_bets_total` を追加する

## 結果 (単体テストによる before/after 相当)

旧実装相当 (混在集計) と新実装 (分離) の差分を、合成 DataFrame で再現した。

| 指標              | 混在 (旧) |             分離 (新 · S04 正本) |
| ----------------- | --------: | -------------------------------: |
| 仮想回収対象件数  |         4 | 2 (executable_not_selected のみ) |
| 仮想購入合計 (円) |     1,000 |                              700 |
| 仮想回収率 (%)    |      95.0 |                            114.3 |

新実装では S04 headline が S08「選抜未採用」行と一致する。テスト: `tests/unit/analysis/test_standard_v3_skip_metrics.py`

### pro_quint 正本 BT 上の期待差分 (2026-06-04 レビュー artifact 参照)

標準プリセット例 (旧 artifact):

| 項目           | 旧 S04 (混在) | 新 S04 (executable 正本) | S08 選抜未採用 |
| -------------- | ------------: | -----------------------: | -------------: |
| 件数           |        18,929 |                   15,611 |         15,611 |
| 仮想回収率 (%) |         84.02 |                    84.52 |          84.52 |

below_ev 3,318 件が S04 から除外される。

## 次

- Q1 完了後、必要に応じて `uv run task analysis:build-pro-preset-quint-backtest-review` でレビュー MD / JSON を再生成する
- Q4 以降の G-Q4 判定は S04 正本 (executable_not_selected) を使用する
