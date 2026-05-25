# Doctrine Integration P1 — ⅛ Kelly Prod GO — 2026-05-25

## 概要

Gate 1 セッション A（[議事録](./doctrine_integration_gate1_council_minutes_20260525.md)）に基づき、本番 portfolio 正本を **⅛ Kelly 半移行**に切替えた。

## 合議

| 項目    | 内容                                                                                                      |
| ------- | --------------------------------------------------------------------------------------------------------- |
| 決議 ID | G1-A2                                                                                                     |
| 三者    | 運用・モデル・思想 — すべて承認                                                                           |
| 前提    | 層 B 中期 w10–w13 Shadow 4/4 PASS — [P1 mid4](./doctrine_integration_P1_mid4_shadow_merge_go_20260525.md) |

## 設定変更

| キー                       | 変更前           | 変更後             |
| -------------------------- | ---------------- | ------------------ |
| `staking_mode`             | `fixed`          | `fractional_kelly` |
| `kelly_fraction`           | `0.25`（未使用） | `0.125`            |
| `kelly_bankroll`           | 857000           | 857000（維持）     |
| `kelly_max_bet_per_ticket` | 5000             | 5000（維持）       |

**正本**: `configs/portfolio/budget_profile_5000_180000.toml`  
**参照候補**: `configs/portfolio/budget_profile_5000_180000_eighth_kelly.toml`

## 未着手

- [ ] 層 A 連続2週での採用ゲート PASS（2026w23–w24）
- [ ] Gate 1 正式（セッション B）→ ¼ Kelly フル（`kelly_fraction=0.25`）

## ロールバック

- 条件: `roi_proxy_corrected < 1.00` が **2 週連続**
- 手順: runbook §1.7 — `staking_mode=fixed` へ戻す
- 復帰: 合議のみ（operations-guide §4.3.4）
