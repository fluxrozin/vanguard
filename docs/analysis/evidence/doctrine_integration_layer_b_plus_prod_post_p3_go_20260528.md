# Doctrine Integration 層 B+ B+-4 — prod TOML 後 w10–w13 再 replay — 2026-05-28

## 概要

Plan §4.7.1a / 改定案 §3.2 **B+-4** に基づき、P3 Prod GO（`kl_filter` 本番 ON）後の現行 prod TOML で **w10–w13** を再 replay した。本証跡は **層 B+** 専用であり、Gate 1 正式 evidence の **§A / §B と混在させない**（§10 #22 可決）。

## 実行コマンド

週次 JSON の `run_meta_path` がディスク上に存在しないため、Gate 1 rehearsal と同様に **fallback run_meta** を全週で共用した。

```bash
FALLBACK=artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260526-010822/run_meta.json

for w in 2026w10 2026w11 2026w12 2026w13; do
  uv run task analysis:rerun-portfolio-audit-week -- \
    --week-label "$w" \
    --run-meta-path "$FALLBACK" \
    --portfolio-config-path configs/portfolio/budget_profile_5000_180000.toml \
    --variant-label prod_post_p3_go \
    --no-sync-run-meta
done
```

## 規律遵守

| 項目                   | 結果                                  |
| ---------------------- | ------------------------------------- |
| `progress.json` 非更新 | ✅ `--no-sync-run-meta`               |
| 本番週次 JSON 非上書き | ✅ variant `prod_post_p3_go` 分離     |
| 層 B+ / 層 A 分離      | ✅ 本ファイルは `layer_b_plus_*` 命名 |
| Gate §A 代用禁止       | ✅ forward 判定には使用しない         |

## 入力

| 項目                 | 値                                                                 |
| -------------------- | ------------------------------------------------------------------ |
| prod TOML            | `configs/portfolio/budget_profile_5000_180000.toml`                |
| run_meta（fallback） | `.../20260526-010822/run_meta.json`                                |
| 予測 CSV             | `artifacts/monitoring/mvp_weekly/<week>_predictions_meta_week.csv` |

## 週次結果（prod_post_p3_go）

| 週  | n_bets | ROI   | auto_halt | rehearsal n_bets（2026-05-25） | Δ n_bets |
| --- | ------ | ----- | --------- | ------------------------------ | -------- |
| w10 | 52     | 0.541 | **halt**  | 62                             | −10      |
| w11 | 73     | 1.192 | **halt**  | 75                             | −2       |
| w12 | 81     | 0.459 | **halt**  | 91                             | −10      |
| w13 | 71     | 0.881 | **halt**  | 77                             | −6       |

**解釈**: P3 `kl_filter` 本番 ON により候補・ベット数が rehearsal（Prod GO 前）より **週あたり 2–10 件減少**。auto_halt は全週 **halt**（履歴累積トリガ）。ROI は週次ばらつきが大きく、Gate 採用ゲートの判定対象ではない（層 B+ 差分記録のみ）。

## 券種別内訳

| 週  | show (n / ROI) | wide (n / ROI) | win (n / ROI) |
| --- | -------------- | -------------- | ------------- |
| w10 | 33 / 0.696     | 2 / 0.000      | 17 / 0.385    |
| w11 | 53 / 0.978     | 5 / 1.304      | 15 / 1.623    |
| w12 | 51 / 0.828     | 9 / 0.000      | 21 / 0.000    |
| w13 | 52 / 0.911     | 3 / 1.144      | 16 / 0.797    |

## 成果物

| 週  | metrics JSON                                                                       | bets CSV                                         |
| --- | ---------------------------------------------------------------------------------- | ------------------------------------------------ |
| w10 | `artifacts/monitoring/mvp_weekly/2026w10_prod_post_p3_go_metrics_by_bet_type.json` | `.../2026w10_prod_post_p3_go_portfolio_bets.csv` |
| w11 | `artifacts/monitoring/mvp_weekly/2026w11_prod_post_p3_go_metrics_by_bet_type.json` | `.../2026w11_prod_post_p3_go_portfolio_bets.csv` |
| w12 | `artifacts/monitoring/mvp_weekly/2026w12_prod_post_p3_go_metrics_by_bet_type.json` | `.../2026w12_prod_post_p3_go_portfolio_bets.csv` |
| w13 | `artifacts/monitoring/mvp_weekly/2026w13_prod_post_p3_go_metrics_by_bet_type.json` | `.../2026w13_prod_post_p3_go_portfolio_bets.csv` |

## 関連

| テーマ                       | パス                                                                                                          |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------- |
| §10 #22 可決                 | [minutes](./doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md)                             |
| 改定案 B+-4                  | [amendment](../../history/plans/doctrine-integration/doctrine-integration-plan-amendment-4.7-layer-b-plus.md) |
| Gate 1 rehearsal（比較基準） | [rehearsal](./doctrine_integration_gate1_rehearsal_20260525.md)                                               |
| P3 Prod GO                   | [prod go](./doctrine_integration_P3_prod_go_20260527.md)                                                      |
