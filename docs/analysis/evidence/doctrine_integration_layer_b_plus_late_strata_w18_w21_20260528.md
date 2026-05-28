# Doctrine Integration 層 B+ B+-3 — 後期ストラタ w18–w21 再 replay — 2026-05-28

## 概要

Plan §4.7.1a / 改定案 §3.2 **B+-3** に基づき、現行 prod TOML（⅛ Kelly + `kl_filter` ON）で **w18–w21** を再 replay した。Gate rehearsal の late ストラタ（w18–w20）との差分記録および合議資料補強が目的である。本証跡は **層 B+** 専用であり、Gate 正式 evidence の **§A / §B と混在させない**。

## 実行コマンド

```bash
FALLBACK=artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260526-010822/run_meta.json

for w in 2026w18 2026w19 2026w20 2026w21; do
  uv run task analysis:rerun-portfolio-audit-week -- \
    --week-label "$w" \
    --run-meta-path "$FALLBACK" \
    --portfolio-config-path configs/portfolio/budget_profile_5000_180000.toml \
    --variant-label late_strata_b_plus \
    --no-sync-run-meta
done
```

## 規律遵守

| 項目                   | 結果                              |
| ---------------------- | --------------------------------- |
| `progress.json` 非更新 | ✅ `--no-sync-run-meta`           |
| 出力分離               | ✅ variant `late_strata_b_plus`   |
| Gate §A 代用禁止       | ✅ forward 判定には使用しない     |

## 週次結果（late_strata_b_plus）

| 週  | n_bets | 粗 ROI（return/bet） | auto_halt（週次） |
| --- | ------ | -------------------- | ----------------- |
| w18 | 74     | 0.473                | halt              |
| w19 | 72     | 0.458                | warn              |
| w20 | 72     | 2.241                | （ログなし）      |
| w21 | 77     | 0.645                | （ログなし）      |

**解釈**: w20 は win 券種の高払戻が粗 ROI を押し上げている（層 B+ 観測のみ）。採用ゲートの `roi_proxy_corrected` とは別指標である。

## 成果物

| 週  | metrics JSON                                                                              | bets CSV                                                          |
| --- | ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| w18 | `artifacts/monitoring/mvp_weekly/2026w18_late_strata_b_plus_metrics_by_bet_type.json`     | `.../2026w18_late_strata_b_plus_portfolio_bets.csv`               |
| w19 | `artifacts/monitoring/mvp_weekly/2026w19_late_strata_b_plus_metrics_by_bet_type.json`     | `.../2026w19_late_strata_b_plus_portfolio_bets.csv`               |
| w20 | `artifacts/monitoring/mvp_weekly/2026w20_late_strata_b_plus_metrics_by_bet_type.json`     | `.../2026w20_late_strata_b_plus_portfolio_bets.csv`               |
| w21 | `artifacts/monitoring/mvp_weekly/2026w21_late_strata_b_plus_metrics_by_bet_type.json`     | `.../2026w21_late_strata_b_plus_portfolio_bets.csv`               |

## 関連

| テーマ           | パス                                                                                    |
| ---------------- | --------------------------------------------------------------------------------------- |
| B+-4（中期再監査） | [prod post P3](./doctrine_integration_layer_b_plus_prod_post_p3_go_20260528.md)       |
| Gate 1 rehearsal | [rehearsal](./doctrine_integration_gate1_rehearsal_20260525.md)（late w18–w20）         |
| §10 #22          | [minutes](./doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md)       |
