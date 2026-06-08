# Doctrine Integration C#25 — C25-GO-2 forward 目視 — 2026-06-08

## 概要

**2026w23** の P0-A（L1 鎖）完走後、BetTypeSpec 案 C の **forward 初回目視**（C25-GO-2）を実施した。

| 項目       | 状態                                                                              |
| ---------- | --------------------------------------------------------------------------------- |
| 前提       | [P0-A w23 L1 鎖](./l1_p0_w23_prep_20260602.md) · `mvp_weekly/2026w23.json` 生成済 |
| 週次 JSON  | `artifacts/monitoring/mvp_weekly/2026w23.json`                                    |
| 買い目 CSV | `artifacts/monitoring/mvp_weekly/2026w23_portfolio_bets.csv`                      |
| 判定       | **PASS**（異常なし · rollback 不要）                                              |

---

## 目視チェックリスト

| #   | 項目                                                           | 結果                                                             |
| --- | -------------------------------------------------------------- | ---------------------------------------------------------------- |
| 1   | `recommended_action` が `stop` でない                          | ✅ **shrink**                                                    |
| 2   | `portfolio_bets` に `bet_amount_before_bet_type_spec` 列がある | ✅                                                               |
| 3   | 券種別掛け金比が **1 行以上** 反映されている                   | ✅ **147 / 190 行（77.4%）**                                     |
| 4   | レース予算中立（案 C）— 同一レース内合計が大きく崩れていない   | ✅ サンプル 3 レースで差分 ±200〜400 円（中立化の範囲）          |
| 5   | 8 券種以外の券種が出ていない                                   | ✅ win / show / exacta / trio / wide / trifecta / frame_quinella |
| 6   | misconfig（`SPEC=1` のみ · `NEUTRAL=0`）の痕跡なし             | ✅ 週次監査経路で multiplier 反映を確認                          |

---

## 数値サマリ

| 指標                                      | 値                                                                |
| ----------------------------------------- | ----------------------------------------------------------------- |
| 買い目行数                                | 190                                                               |
| BetTypeSpec 反映行                        | 147                                                               |
| 週次 `recommended_action`                 | shrink                                                            |
| 週次 `realized_roi`（ポートフォリオ監査） | 40.2%（補正層 n_bets=0 · 別系統）                                 |
| ローカル settings API                     | `bet_type_spec=True` · `budget_neutral=True`（verify smoke PASS） |

### レース予算中立サンプル

| race_id      | 反映後合計 (円) | 反映前合計 (円) |
| ------------ | --------------- | --------------- |
| 202606060501 | 2400            | 2200            |
| 202606060502 | 3600            | 3400            |
| 202606060505 | 4000            | 3800            |

---

## 判定

- **C25-GO-2 完走** — forward 週次目視を記録した。
- **rollback 不要** — 券種別掛け金比の異常・予算暴走は見当たらない。
- **NAS 本番** — env は [C25-GO-1](./doctrine_integration_bet_type_spec_prod_go_20260602.md) 済。本番 API ログの追加確認は運用任意（週次 C25-GO-4）。

---

## 参照

- [prod GO](./doctrine_integration_bet_type_spec_prod_go_20260602.md)
- [`operations-guide.md`](../../guide/operations-guide.md) §4.3.5
- [`execution-backlog.md`](../../guide/execution-backlog.md) AUD-4
