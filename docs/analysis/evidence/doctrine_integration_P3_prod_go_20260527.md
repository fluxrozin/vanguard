# Doctrine Integration P3 — signed KL Prod GO — 2026-05-27

## 概要

Gate 2 / P3 Prod GO 合議（[議事録](./doctrine_integration_gate2_p3_council_minutes_20260527.md)）に基づき、本番 portfolio 実験 TOML に **signed KL × Zone 6 マス filter** を有効化した。

## 合議

| 項目    | 内容                                                                                                      |
| ------- | --------------------------------------------------------------------------------------------------------- |
| 決議 ID | G2-P3-1（Prod GO）/ G2-P3-2〜3（forward waiver）/ G2-P3-4（着手判定解禁）                                 |
| 三者    | 運用・モデル・思想 — すべて承認                                                                           |
| 前提    | 層 B 中期 w10–w13 Shadow 4/4 PASS — [P3 shadow 4w](./doctrine_integration_P3_shadow_4w_20260527.md)      |
| パック  | [P3 prod go council pack](./doctrine_integration_P3_prod_go_council_pack_20260527.md)                     |

## 設定変更

| キー                 | 変更前           | 変更後   |
| -------------------- | ---------------- | -------- |
| `kl_filter_enabled`  | `false`（既定）  | `true`   |
| `kl_theta_high`      | `0.10`（既定）   | `0.10`   |
| `kl_gamma`           | `2.0`（既定）    | `2.0`    |

**正本**: `artifacts/portfolio_opt/best_portfolio_config.toml`  
**参照 overlay**: `configs/portfolio/portfolio_prod_kl_overlay.toml`  
**Shadow 正本**: `configs/portfolio/budget_profile_5000_180000_shadow_kl.toml`（同一 3 キー）

## 層 B 根拠（再掲）

| 指標              | 値                                              |
| ----------------- | ----------------------------------------------- |
| mid4 n_bets       | prod 305 → P3 291（−14、4.6%）                  |
| Cell C- skip      | w10/w12/w13 で観測                             |
| 計算時間比        | 1.02×（≤1.3× PASS）                             |
| Cell B+ ROI delta | 平均 +0.0029（層 B 参考）                       |

## 未了（forward 監視）

- [ ] Gate 2 正式 #1: Cell A- 事後不的中（G2-P3-2 waiver — 層 A W1–W4）
- [ ] Gate 2 正式 #4: Zone Brier/ECE（G2-P3-3 waiver — 層 A 週次）
- [ ] Gate 2 正式通過判定（G2-FULL 延期）

## ロールバック

- **第一段**: `kl_theta_high = 0.05` に下げて Shadow 再評価（runbook §3.6）
- **第二段**: `kl_filter_enabled = false` に戻す
- **復帰**: 三者合議のみ（operations-guide §4.3.4）

## デプロイ後

- API 再起動または `invalidate_portfolio_params_cache()` で portfolio 再読込
- 週次: `mvp_weekly` + `signed_kl_distribution` 監視
