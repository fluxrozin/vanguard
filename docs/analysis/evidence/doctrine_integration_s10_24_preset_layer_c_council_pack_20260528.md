# Doctrine Integration §10 #24 — 層 C（T_preset）合議パック — 2026-05-28

## 論点

プリセット係数（§4.27）の検証に **本番基準点 `T_preset` を過去に置けるか**。層 A（Gate）・層 O（OOF）との役割分離。

## 背景（要約）

| 事実                                | 根拠                                                                                     |
| ----------------------------------- | ---------------------------------------------------------------------------------------- |
| TacticalPolicy（③）実装済           | [impl](./doctrine_integration_tactical_policy_impl_20260528.md)                          |
| 層 O（OOF MILP BT）再実行済         | [preset BT](./doctrine_integration_tactical_policy_preset_bt_20260528.md)                |
| 層 A は w23 未到達                  | [lane batch](./doctrine_integration_lane1_lane2_batch_20260528.md)                       |
| #22 で過去週の Gate §A 代用は禁止済 | [S10-22 minutes](./doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md) |

## 選択肢

| 案            | 内容                                                                                                |
| ------------- | --------------------------------------------------------------------------------------------------- |
| **A（推奨）** | **層 C** 採用。`T_preset=2026-05-28`。§4.27 は層 C 合議で v1 凍結可（C-1〜C-5）。Gate 層 A 代替不可 |
| B             | 現状維持 — §4.27 は次クォーター層 A のみ                                                            |
| C             | 層 C を Gate §A 代用に拡張 — **非推奨**（#22 矛盾）                                                 |

## 層 C クローズ条件（案 A 付帯）

| ID  | 条件                     | 現状（2026-05-28）                                                            |
| --- | ------------------------ | ----------------------------------------------------------------------------- |
| C-1 | 層 O 更新済              | **PASS**                                                                      |
| C-2 | T 以降本番 `n_bets` ≥ 50 | **未達見込**（`T_preset` 当日以降の週次が未蓄積）                             |
| C-3 | 戦術別各 ≥ 10            | **未達見込**（`portfolio_bets` に `pro_race_tactic` 列なし — 集計経路は別途） |
| C-4 | 券種シェア乖離レビュー   | 層 O + 合議で継続                                                             |
| C-5 | bounded 係数変更         | 合議パックに明記                                                              |

**合議での切り分け**: 案 A は **制度（層 C 採用）を可決**し、**数値 v1 凍結は C-2/C-3 充足まで延期**とする（二段階クローズ）。

## 推奨

**案 A 可決** — 改定案 [4.8](../../history/plans/doctrine-integration/doctrine-integration-plan-amendment-4.8-preset-calibration-reference.md)

## 関連

- Plan §4.7.1b（起票済）
- checklist §4.28
