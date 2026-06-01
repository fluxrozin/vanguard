# Doctrine Integration C#25 — BetTypeSpec 層 B replay — 2026-06-02

## 概要

C#25 v1 multiplier 表を **フラグ ON vs OFF** で比較する層 B replay を完走した。対象週は P3 Shadow と同型の **2026w10–w13**、本番 TOML `configs/portfolio/budget_profile_5000_180000.toml`、予測 CSV `artifacts/monitoring/mvp_weekly/<week>_predictions_meta_week.csv`。

**判定: FAIL** — staging ON / prod GO は **着手しない**（`VANGUARD_BET_TYPE_SPEC` は **OFF 維持**）。

## 実行

```bash
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:bet-type-spec-layer-b
```

ログ: `logs/bet_type_spec_layer_b_20260602_r2.log`

サマリ正本: `artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_20260602/bet_type_spec_layer_b_summary.json`

週次 bets CSV: `artifacts/monitoring/mvp_weekly/<week>_bet_type_spec_{off,on}_portfolio_bets.csv`

## 方法

1. `analysis:rerun-portfolio-audit-week` を週×2（`VANGUARD_BET_TYPE_SPEC=0/1`）で subprocess 実行（`--no-sync-run-meta`）
2. `portfolio_bets.csv` から `roi_slippage_3pct`・`max_drawdown`（日次 profit 系列）を集計
3. ゲート（`optimization-design.md` §10.8.3）:
   - 週次: ROI 相対悪化 ≤5%（`roi_rel_delta >= -0.05`）
   - 週次: `max_drawdown` 非悪化（ON ≥ OFF、負値の DD 比較）
   - 週次: stake プロファイル変化必須（`mean_bet_amount` または `n_bets` の差）
   - pooled: 上記 ROI / DD の集約

## 実装修正（replay 前提）

初回 replay では ON/OFF が完全一致した。原因は **MILP 選抜経路**（`select_tickets_milp`）に BetTypeSpec が未配線であったこと（貪欲 `_select_tickets` のみ配線済み）。

- 修正: `milp_selector._apply_bet_type_spec_to_milp_result` を追加（2026-06-02）
- テスト: `tests/unit/test_phase_c.py::TestMilpSelectorDataFrame::test_milp_applies_bet_type_spec_when_enabled`

## 結果（週次 · roi_slippage_3pct）

| week    | ROI OFF | ROI ON | ROI rel Δ  | ROI PASS | max_dd OFF | max_dd ON | DD PASS | stake 変化 |
| ------- | ------- | ------ | ---------- | -------- | ---------- | --------- | ------- | ---------- |
| 2026w10 | 0.524   | 0.525  | +0.13%     | ✅       | -0.252     | -0.676    | ❌      | ✅         |
| 2026w11 | 1.156   | 1.035  | **-10.4%** | ❌       | 0.000      | 0.000     | ✅      | ✅         |
| 2026w12 | 0.445   | 0.605  | +35.9%     | ✅       | -0.681     | -0.889    | ❌      | ✅         |
| 2026w13 | 0.855   | 0.827  | -3.2%      | ✅       | -0.173     | -0.327    | ❌      | ✅         |

**pooled**: ROI 0.774 → 0.793（+2.5% ✅）、mean max_dd -0.276 → -0.473（❌）。

`gate.layer_b_pass = false`（`weeks_pass_count = 0` / `all_weeks_pass = false`）。

## 解釈

- v1 multiplier は stake を約 2 倍前後に押し上げ、**損失週の DD が全週で悪化**（w10/w12/w13）。w11 は ROI が -10.4% で週次 ROI ゲートも不通過。
- ON 時の total_bet は OFF の約 2 倍（例: w10 90,600 → 173,600 円）だが、日次・レース cap 内で multiplier のみが効いており、**券種構成は不変**（`n_bets` は全週同一）。
- 層 B パイプライン（replay・証跡・サマリ JSON）は **完了**。採用ゲートは **不通過**。

## 推奨アクション（Plan §10.8.3）

1. **本番・staging**: `VANGUARD_BET_TYPE_SPEC=0` 維持（現状どおり）
2. **合議**: [FAIL 後改定パック](./doctrine_integration_s10_25_bet_type_spec_layer_b_fail_council_pack_20260602.md)（案 A OFF 維持 / 案 B v1.1 緩和表 + 層 B 再 replay）
3. **再 replay 時**: 本ドキュメントと `bet_type_spec_layer_b_summary.json` を baseline として差分記録

## 未完了

- [ ] staging ON（層 B PASS 後）
- [ ] prod GO 三者合議
- [ ] R#21 完全整合（層 B PASS 後）

## 参照

- [C#25 議事録](./doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)
- [`optimization-design.md`](../spec/optimization-design.md) §10.8.2–§10.8.3
- `scripts/run_bet_type_spec_layer_b.py`
