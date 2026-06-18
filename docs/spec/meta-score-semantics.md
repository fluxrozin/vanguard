# Meta スコア意味論（M-10）

## 要点

- Meta モデルは **期待リターン回帰** を学習する。出力は **確率ではない**。
- **M-10 案 A（2026-06-13 完走 · 本番既定）**: `meta_ev_separation_enabled=true` — EV / `confidence` は **Stage1 校正確率**を正本とし、Meta スコアは MILP `selection_weight`（選抜順位）のみに使う。
- `meta_ev_separation_enabled=false` のときのみ、旧経路どおり Stage1 確率を Meta スコアで置換・正規化して EV に渡す（レガシー · 非推奨）。

## 用語

| 名称           | 意味                                                               |
| -------------- | ------------------------------------------------------------------ |
| Stage1 確率    | LightGBM 等 + キャリブレーション後の勝率推定。OOF で校正器を学習   |
| Meta スコア    | `pred_return` をレース内 min-shift した **非負の順位用スコア**     |
| 正規化後スコア | Meta 適用後、レース内合計 1 に再スケールした値（**勝率ではない**） |

## 現行 live パイプライン（`meta_ev_separation_enabled=true` · 既定）

1. Stage1 が `(馬番, pred_proba)` を返す。
2. Meta が配置されていれば `apply_meta_to_stage1_predictions` が **selection_weight**（min-shift スコア）を付与する。**win_probability は Stage1 正本のまま**。
3. `_build_realtime_candidates` が Stage1 確率を **ERI・複勝近似** に使う。MILP / 貪欲選抜は `selection_weight` を順位に使う。

## レガシー live パイプライン（`meta_ev_separation_enabled=false`）

1. Stage1 が `(馬番, pred_proba)` を返す。
2. Meta がスコアに **差し替え**、レース内合計 1 に再スケールする。
3. 正規化後値を **win_probability として** ERI・複勝近似に使う（§設計上の問題を参照）。

## 設計上の問題（PL-M1 · レガシー経路）

`meta_ev_separation_enabled=false` 時の Meta 置換経路に限る。

- min-shift スコアは **校正済み勝率の意味論を保持しない**。
- 全馬の pred_return が近いとき **擬似一様分布** になりうる。
- EV 閾値は Stage1 確率前提で調整されているため、Meta 置換時は **閾値の解釈が変わる**。

## 採用方針（P1 合議 · 文書固定）

**短期（現行維持 + 明示）**

- コードコメント・本 spec で「Meta 経路の win_probability は選抜重みであり真の勝率ではない」と明記する。
- `meta_scores_from_pred_return` の docstring を正本とする。

**中期（案 A · 2026-06-13 実装）**

- **live 経路**: Stage1 確率を EV / `confidence` に使い、Meta スコアは `selection_weight`（MILP/貪欲順位）のみ — [`m10_meta_ev_separation_20260613.md`](../analysis/evidence/m10_meta_ev_separation_20260613.md)
- `PortfolioParams.meta_ev_separation_enabled` 既定 **true**（false でレガシー置換）

**中期（案 B · 2026-06-13 実装）**

- **温度 softmax**: `meta_selection_weights.py` — OOF 格子探索で温度 T を学習し `meta_softmax_temperature.json` に保存
- **live / OOF**: `meta_selection_weight_mode=softmax` 時は selection_weight に softmax 確率を使用（EV は Stage1 正本）
- **OOF BT**: `performance_dashboard_preset_backtest_milp` — `pred_return` / `meta_pred_return` 列があれば selection_weight を付与

**中期（未実装）**

- （なし — 案 B 初版完走）

## テスト固定

- `tests/unit/test_meta_feature_derivation.py`: min-shift スコアが `[0,1]` 確率ではないこと。
- 一様 pred_return 入力で正規化後も **校正勝率と一致しない** ことを assert する。

## 改訂履歴

| 日付       | 内容                                                                                                                              |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-12 | P1 M-10 初版                                                                                                                      |
| 2026-06-13 | 案 B softmax 写像 · OOF 経路 — [`m10_meta_ev_separation_20260613.md`](../analysis/evidence/m10_meta_ev_separation_20260613.md) §4 |
