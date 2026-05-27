# Doctrine Integration P12 — `no_bet_breakdown` 層 B 週次バッチ — 2026-05-27

## 概要

prod 週次 `artifacts/monitoring/mvp_weekly/2026w{06..14}.json` に Plan §5.12.1 の `no_bet_breakdown` / `triage_breakdown` を付与した。`run_meta.json` が欠落している旧週は、**同一 JSON が参照する meta run ディレクトリの `race_decision.csv`** から直接構築（full `mvp_weekly_summary` 再実行は correction / run_meta 欠落のため未実施）。

## 実行（パッチ）

`vanguard.analysis.doctrine_weekly_transparency` の `build_no_bet_breakdown` / `build_triage_breakdown` を、週ごとの `race_decision.csv` に適用し既存 JSON を更新。

| week_label | race_decision ソース（run ディレクトリ）          | 結果   |
| ---------- | ------------------------------------------------- | ------ |
| 2026w06    | `portfolio_opt/soft_20260525`（Option B Phase 4） | **ok** |
| 2026w07    | 同上                                              | **ok** |
| 2026w08    | `meta_model_t503_weekly_w10_v1/20260310-075449`   | **ok** |
| 2026w09    | 同上                                              | **ok** |
| 2026w10    | 同上                                              | **ok** |
| 2026w11    | `meta_model_t67_..._w13/20260331-224258`          | **ok** |
| 2026w12    | `.../20260331-224444`                             | **ok** |
| 2026w13    | `.../20260331-223648`                             | **ok** |
| 2026w14    | `.../20260411-124300`                             | **ok** |

## 集計（`no_bet_breakdown`）

| week    | total_races | total_no_bet | no_bet_rate |
| ------- | ----------- | ------------ | ----------- |
| 2026w06 | 42          | 15           | 0.357       |
| 2026w07 | 96          | 28           | 0.292       |
| 2026w08 | 48          | 8            | 0.167       |
| 2026w09 | 48          | 8            | 0.167       |
| 2026w10 | 48          | 8            | 0.167       |
| 2026w11 | 72          | 15           | 0.208       |
| 2026w12 | 72          | 17           | 0.236       |
| 2026w13 | 72          | 18           | 0.250       |
| 2026w14 | 48          | 10           | 0.208       |

w19–w21 は先行バッチ済み（`no_bet_breakdown` あり）— 本バッチでは未変更。

## 再実施 2026-05-27（canonical race_decision 整合）

[Option B 修復](./doctrine_integration_w06_w10_artifacts_remediation_20260527.md) で `{week}_portfolio_bets.csv` を canonical 配置した後、**旧 t503 `race_decision` に依存していた w08–w10 の P12 値が portfolio audit 出力と不整合**だったため、w06–w14 を **層 B `rerun-portfolio-audit-week` → `{week}_race_decision_snapshot.csv` → JSON パッチ**で全週再実施した。

| week    | race_decision ソース                                      | total_races | total_no_bet | no_bet_rate | 旧 total_no_bet（初回 P12） | 変化   |
| ------- | --------------------------------------------------------- | ----------- | ------------ | ----------- | --------------------------- | ------ |
| 2026w06 | `soft_20260525` audit 出力（snapshot）                    | 42          | 15           | 0.357       | 15                          | 同     |
| 2026w07 | 同上                                                      | 96          | 28           | 0.292       | 28                          | 同     |
| 2026w08 | 同上（**旧**: t503 `20260310-075449`）                    | 72          | 18           | 0.250       | 8                           | **変** |
| 2026w09 | 同上（**旧**: t503 `20260310-075449`）                    | 72          | 13           | 0.181       | 8                           | **変** |
| 2026w10 | 同上（**旧**: t503 `20260310-075449`）                    | 48          | 9            | 0.188       | 8                           | **変** |
| 2026w11 | 同上（**旧**: t67 `20260331-224258` per-race audit 相当） | 72          | 16           | 0.222       | 15                          | **変** |
| 2026w12 | 同上（**旧**: t67 `20260331-224444`）                     | 72          | 19           | 0.264       | 17                          | **変** |
| 2026w13 | 同上（**旧**: t67 `20260331-223648`）                     | 72          | 18           | 0.250       | 18                          | 同     |
| 2026w14 | 同上（**旧**: t67 `20260411-124300`）                     | 48          | 10           | 0.208       | 10                          | 同     |

**w08–w10 要点**: canonical prod portfolio 再生成後の `race_decision` は **total_races が 48→72（w08–w09）** となり、旧 t503 スナップショット由来の no_bet 件数は過小だった。

スナップショット: `artifacts/monitoring/mvp_weekly/{week}_race_decision_snapshot.csv`（9 週分）。

## 検証

```bash
jq '.no_bet_breakdown' artifacts/monitoring/mvp_weekly/2026w10.json
jq '.no_bet_breakdown' artifacts/monitoring/mvp_weekly/2026w13.json
```

## ブロッカー

| 項目                         | 状態                                                                                                         |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------ |
| w06–w07 週次 JSON            | **Option B で canonical 配置済**（[修復](./doctrine_integration_w06_w10_artifacts_remediation_20260527.md)） |
| w08–w10 `run_meta.json` 欠落 | 層 B フォールバック `soft_20260525/run_meta.json` + audit 出力 snapshot で P12 再実施済（2026-05-27）        |
| Shadow 週次 replay           | DB + 長時間 — 本タスクでは未実施                                                                             |

## 参照

- [P12 merge_go](./doctrine_integration_P12_merge_go_20260525.md)
- runbook §0.9.2 / §12.3
