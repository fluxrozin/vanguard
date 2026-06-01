# Doctrine Integration C#25 — BetTypeSpec 層 B replay（v1.1）— 2026-06-02

## 概要

[案 B 合議](./doctrine_integration_s10_25_bet_type_spec_v1_1_council_minutes_20260602.md) に従い、**v1.1 緩和 multiplier** で層 B replay を再実行した。

**判定: FAIL**（週次 PASS 1/4 · pooled DD 非悪化未達）— **staging / prod ON は着手しない**。

## 実行

```bash
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:bet-type-spec-layer-b -- \
  --output-dir artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_v1_1_20260602
```

ログ: `logs/bet_type_spec_layer_b_v1_1_20260602.log`

サマリ: `artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_v1_1_20260602/bet_type_spec_layer_b_summary.json`

## 結果（週次 · roi_slippage_3pct）

| week    | ROI OFF | ROI ON | ROI rel Δ | ROI PASS | max_dd OFF | max_dd ON | DD PASS | week PASS |
| ------- | ------- | ------ | --------- | -------- | ---------- | --------- | ------- | --------- |
| 2026w10 | 0.524   | 0.529  | +0.9%     | ✅       | -0.252     | -0.419    | ❌      | ❌        |
| 2026w11 | 1.156   | 1.122  | -2.9%     | ✅       | 0.000      | 0.000     | ✅      | ✅        |
| 2026w12 | 0.445   | 0.519  | +16.6%    | ✅       | -0.681     | -0.833    | ❌      | ❌        |
| 2026w13 | 0.855   | 0.846  | -1.0%     | ✅       | -0.173     | -0.245    | ❌      | ❌        |

**pooled**: ROI 0.774 → 0.792（+2.4% ✅）· mean max_dd -0.276 → -0.374（❌）· total_bet 約 **1.44×**（v1 ON 時 約 2× より抑制）。

`gate.layer_b_pass = false` · `weeks_pass_count = 1`

## v1 との比較

| 観点          | v1 ON       | v1.1 ON    |
| ------------- | ----------- | ---------- |
| w11 ROI rel Δ | -10.4% FAIL | -2.9% PASS |
| 4週週次 PASS  | 0           | 1          |
| pooled DD     | FAIL        | FAIL       |
| 層 B 総合     | FAIL        | FAIL       |

## 運用判定

- **`VANGUARD_BET_TYPE_SPEC=0` 維持**
- 次手: 合議パック案 C（予算中立化）または multiplier 再改定 — [FAIL 後パック](./doctrine_integration_s10_25_bet_type_spec_layer_b_fail_council_pack_20260602.md) §4

## 参照

- [v1 層 B](./doctrine_integration_bet_type_spec_layer_b_20260602.md)
