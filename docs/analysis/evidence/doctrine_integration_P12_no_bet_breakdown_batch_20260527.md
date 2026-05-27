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

## 検証

```bash
jq '.no_bet_breakdown' artifacts/monitoring/mvp_weekly/2026w10.json
jq '.no_bet_breakdown' artifacts/monitoring/mvp_weekly/2026w13.json
```

## ブロッカー

| 項目                         | 状態                                                                                                         |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------ |
| w06–w07 週次 JSON            | **Option B で canonical 配置済**（[修復](./doctrine_integration_w06_w10_artifacts_remediation_20260527.md)） |
| w08–w10 `run_meta.json` 欠落 | フル `mvp_weekly_summary` 再生成不可（本パッチは race_decision のみ）                                        |
| Shadow 週次 replay           | DB + 長時間 — 本タスクでは未実施                                                                             |

## 参照

- [P12 merge_go](./doctrine_integration_P12_merge_go_20260525.md)
- runbook §0.9.2 / §12.3
