# Doctrine Integration C#25 — BetTypeSpec 層 B replay（案 C · 予算中立）— 2026-06-02

## 概要

[案 C 設計](./doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md) に従い、**v1.1 multiplier + レース合計予算中立化** で層 B replay を実行した。

**判定: PASS**（週次 4/4 · pooled ROI / DD 非悪化）— **案 C 採用合議可決** — [minutes](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) · **staging 着手可**（prod ON は GO 合議まで OFF）。

## 実行

```bash
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:bet-type-spec-layer-b -- \
  --budget-neutral \
  --output-dir artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_neutral_20260602
```

サマリ: `artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_neutral_20260602/bet_type_spec_layer_b_summary.json`

フラグ: `VANGUARD_BET_TYPE_SPEC=1` · `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1` · variant `bet_type_spec_on_neutral`

## 結果（週次 · roi_slippage_3pct）

| week    | ROI OFF | ROI ON | ROI rel Δ | ROI PASS | max_dd OFF | max_dd ON | DD PASS | total_bet Δ | week PASS |
| ------- | ------- | ------ | --------- | -------- | ---------- | --------- | ------- | ------------- | --------- |
| 2026w10 | 0.524   | 0.529  | +0.9%     | ✅       | -0.252     | -0.250    | ✅      | 0             | ✅        |
| 2026w11 | 1.156   | 1.145  | -0.9%     | ✅       | 0.000      | 0.000     | ✅      | 0             | ✅        |
| 2026w12 | 0.445   | 0.458  | +2.9%     | ✅       | -0.681     | -0.666    | ✅      | 0             | ✅        |
| 2026w13 | 0.855   | 0.856  | +0.1%     | ✅       | -0.173     | -0.168    | ✅      | 0             | ✅        |

**pooled**: ROI 0.774 → 0.776（+0.3% ✅）· mean max_dd -0.276 → -0.271（✅）· **total_bet 同一**（460,400 円）。

`gate.layer_b_pass = true` · `weeks_pass_count = 4`

## v1.1（案 B・中立化なし）との比較

| 観点              | v1.1 ON     | 案 C ON+NEUTRAL |
| ----------------- | ----------- | --------------- |
| 4週 total_bet     | 約 1.44× OFF | **1.00× OFF**   |
| 4週週次 PASS      | 1/4         | **4/4**         |
| pooled DD         | FAIL        | **PASS**        |
| 層 B 総合         | FAIL        | **PASS**        |

案 C は **総購入を OFF に固定** したうえで券種配分のみ変更し、DD 悪化の主因（総額膨張）を除去した。

## 層 B ゲート（形状変更）

予算中立では `mean_bet_amount` が OFF と一致しうるため、層 B スクリプトは **bets CSV 行単位の `bet_amount` 差分** で `stake_profile_changed` を判定する（2026-06-02 修正）。

## 運用判定

- **次手**: staging で `VANGUARD_BET_TYPE_SPEC=1` + `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1` を 1 週 PAT 目視 — [`operations-guide.md`](../../guide/operations-guide.md) §4.3.5
- **prod**: 三者合議 evidence 起票まで **OFF 維持**
- API `amount_jpy` への案 C 適用は **Phase 2**（設計正本 §5）

## 参照

- [案 C 設計](./doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md)
- [v1.1 層 B FAIL](./doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md)
- [`optimization-design.md`](../../spec/optimization-design.md) §10.8.2.6
