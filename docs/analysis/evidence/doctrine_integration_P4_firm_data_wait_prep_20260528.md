# Doctrine Integration P4 Firm — データ待ち期間の本番反映準備 — 2026-05-28

## 目的

データ到達前タスク **§3 P4 Firm**として、Gate 2 正式通過までの本番 TOML 方針を固定する。

## 現状（コード・証跡）

| 項目            | 状態                                                                                    |
| --------------- | --------------------------------------------------------------------------------------- |
| 層 B 候補       | **bounded** TOML — [firm bounded](./doctrine_integration_P4_firm_bounded_20260527.md)   |
| Hard Optuna     | gate10 **未達** — [hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md)    |
| 本番 `α`        | **0.0 固定**（Baseline 維持）                                                           |
| OPT 優先順      | **OPT-2 > OPT-4 > OPT-1 > OPT-3**（2026-05-28 保留合議）                                |
| 思想改訂        | **不要**（pending closure 可決）                                                        |

## データ到達前に実施済み

- [x] P4-OPT-1〜4 研究バッチ（execution-backlog 層 B follow-up）
- [x] **任意バッチ** OPT-4/2 再実行（`20260528_optional`）· OPT-1/3 単体テスト **26 passed** — [optional](./doctrine_integration_optional_items_complete_20260528.md) §3
- [x] Firm bounded 層 B gate10 PASS（Gate 2 **候補**・層 A 正式待ち）
- [x] Hard 50 trials + gate10 未達記録

## 到達後のみ実施

| タスク                         | トリガ                          |
| ------------------------------ | ------------------------------- |
| Firm 本番 `best_portfolio_config` 置換 | Gate 2 **正式**通過後           |
| Hard α=0.20 本番               | Gate 3 通過後（Plan §5.4）      |
| forward 週次 α 記録            | 層 A W2 以降（α=0.0 記録のみ）  |

## 禁止

- 層 B+ replay 結果のみを根拠に Firm 本番 ON すること（Prod GO は層 B 中期4週 + 層 A 2週）

## 関連

- [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)
- [Gate 2 formal draft](./doctrine_integration_gate2_formal_draft_20260528.md)
