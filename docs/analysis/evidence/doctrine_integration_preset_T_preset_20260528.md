# プリセット本番検証窓 — `T_preset` 固定 — 2026-05-28

## 合議

§10 **#24 案 A 可決** — [minutes](./doctrine_integration_s10_24_preset_layer_c_council_minutes_20260528.md)

## 正本値

| 項目           | 値                                                                                                  |
| -------------- | --------------------------------------------------------------------------------------------------- |
| **`T_preset`** | **2026-05-28**（UTC 運用日。日本時間運用の週次境界は `mvp_weekly` の `race_date` に従う）           |
| **含意**       | この日付**以降**に発生した本番購入のみを **層 C** の母集団とする                                    |
| **除外**       | PLAY vessel・`portfolio_bets` 上の PLAY 混入行（既存 `exclude_play_from_mvp_weekly_bet_rows` 同等） |

## 根拠（なぜこの日か）

| イベント                                   | 日付       |
| ------------------------------------------ | ---------- |
| P17 Stage 4 リリース（`/pro` 正本）        | 2026-05-27 |
| TacticalPolicy（③）本番コード反映          | 2026-05-28 |
| 層 O（OOF MILP BT）TacticalPolicy 後再実行 | 2026-05-28 |

`T_preset` より前の `mvp_weekly` 週は **③ 未反映または旧 UI 経路**が混在しうるため、層 C から**除外**する。

## 層 C クローズ条件（参照）

Plan §4.7.1b / [amendment 4.8](../../history/plans/doctrine-integration/doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md) §3.4

| ID      | 状態（2026-05-28 合議時点）                                                                                                |
| ------- | -------------------------------------------------------------------------------------------------------------------------- |
| C-1     | **PASS**                                                                                                                   |
| C-2     | **未達** — T 以降週次未蓄積                                                                                                |
| C-3     | **未達** — 集計経路整備済み・T 以降 bet 未蓄積 ([layer_c aggregate](./doctrine_integration_layer_c_aggregate_20260528.md)) |
| v1 凍結 | **延期**（二段階クローズ）                                                                                                 |

## 変更手順

`T_preset` の前倒し（より新しい実行経路のみに絞る）は §10 合議で可。後ろ倒し（古い週を層 C に含める）は **レジーム混在**のため原則禁止。

## 関連

- [S10-24 ballot](./doctrine_integration_s10_24_preset_layer_c_council_ballot_20260528.md)
- `artifacts/monitoring/preset_backtest_milp.json`（層 O）
