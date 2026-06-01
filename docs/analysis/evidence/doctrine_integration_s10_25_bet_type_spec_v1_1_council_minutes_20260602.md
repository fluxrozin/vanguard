# Doctrine Integration C#25 — v1.1 改定合議 議事録 — 2026-06-02

## 概要

層 B replay **FAIL**（v1 multiplier）を受け、[改定合議パック](./doctrine_integration_s10_25_bet_type_spec_layer_b_fail_council_pack_20260602.md) の **案 B** を三者合議で可決した。v1.1 緩和表をコード正本に反映し、層 B を再実行した。

## 可決内容

| 項目     | 決議                                                                          |
| -------- | ----------------------------------------------------------------------------- |
| **案 B** | **可決** — v1.1 multiplier を `bet_type_spec.py` 正本とする                   |
| **案 A** | 否決（v1 OFF 維持のみ）— v1.1 再検証の機会を優先                              |
| staging  | **層 B PASS まで着手しない**（v1.1 再 replay も **FAIL** のため継続ブロック） |

## v1.1 multiplier 正本（可決値）

| bet_type       | v1（参考） | **v1.1（採用）** |
| -------------- | ---------- | ---------------- |
| win            | 2.5        | **1.5**          |
| show           | 3.0        | **1.75**         |
| frame_quinella | 2.0        | **1.25**         |
| quinella       | 2.0        | **1.25**         |
| wide           | 3.0        | **1.75**         |
| exacta         | 2.5        | **1.5**          |
| trio           | 1.0        | **1.0**          |
| trifecta       | 1.0        | **1.0**          |

実装: `src/vanguard/analysis/bet_type_spec.py` · 定数名 `STAKE_UNIT_MULTIPLIER_V1` は歴史的互換のため維持（値は v1.1）。

## 層 B 再 replay 結果（v1.1）

正本: [layer B v1.1 evidence](./doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md) · `artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_v1_1_20260602/bet_type_spec_layer_b_summary.json`

| 指標             | v1（初回）      | v1.1（再実行）   |
| ---------------- | --------------- | ---------------- |
| 週次 PASS 数     | 0 / 4           | **1 / 4**（w11） |
| w11 ROI rel Δ    | **-10.4%** FAIL | **-2.9%** PASS   |
| pooled ROI rel Δ | +2.5%           | +2.4%            |
| pooled DD        | FAIL            | **FAIL**         |
| `layer_b_pass`   | false           | **false**        |

**解釈**: 緩和により購入総額の増加は v1 比で抑制され、w11 の ROI 悪化はゲート内に収まった。一方 **max_drawdown 非悪化**は w10/w12/w13 および pooled で未達のため、**本番 ON は引き続き不可**。

## 可決後アクション

| 優先 | アクション                          | 状態                                                                                                            |
| ---- | ----------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| 1    | v1.1 コード・spec 表の同期          | **完了**                                                                                                        |
| 2    | 層 B 再 replay                      | **完了·FAIL**                                                                                                   |
| 3    | `VANGUARD_BET_TYPE_SPEC=0` 本番維持 | **継続**                                                                                                        |
| 4    | 次回合議: 案 C（予算中立化）採用    | **完了** — [option C minutes](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) |

## 参照

- [v1 層 B FAIL](./doctrine_integration_bet_type_spec_layer_b_20260602.md)
- [初回 C#25 議事録](./doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)
- [`optimization-design.md`](../../spec/optimization-design.md) §10.8.2–§10.8.3

## 署名

三者合議により **C#25 層 B FAIL 後の案 B（v1.1 改定 + 層 B 再 replay）** を可決する（2026-06-02）。**staging ON は層 B PASS 条件を満たさないため実施しない。**
