# Phase T T0-proxy — Holdout 計画改定 (案 A)

- generated_at: `2026-06-08T15:18:12.825956+00:00`
- verdict: **`proxy_holdout_design_ok`**
- proceed_to_proxy_bt: **`True`**

## 0. 要点

| 項目                | 値                                                |
| ------------------- | ------------------------------------------------- |
| **proxy 窓**        | **`proxy_gap_2024H1`** · 2024-03-01 .. 2024-07-19 |
| **ゲート**          | **T-G6-proxy** (正式 T-G6 とは別)                 |
| **OOF レース数**    | **1368**                                          |
| **eval 窓との重複** | **なし**                                          |
| **odds_anomaly t6** | **0 レース**                                      |

## 1. 計画改定

- 旧: sealed_2026Q3 (2026 Q3 · DB 待ち)
- 新: **proxy_gap_2024H1** — eval_2023_2024 と eval_2024_2025 の**間**のギャップ期間
- 正式 Release C: **`sealed_2026Q3`** は **2026-10+ も維持**

## 2. データカバレッジ

| 種別            | proxy 期間      |
| --------------- | --------------- |
| DB レース       | **1368**        |
| OOF レース      | **1368**        |
| OOF odds 行     | **18559**       |
| odds_anomaly t6 | **0**           |
| 枠連オッズ      | **1283** レース |
| 枠連欠損        | **85** レース   |

## 3. 非重複確認

| 窓             | 重複 |
| -------------- | ---: |
| eval_2023_2024 |    — |
| eval_2024_2025 |    — |
| sealed_2026Q2  |    0 |

## 4. 注意

- 計画改定: T6-proxy holdout = eval 非重複ギャップ (2024-03-01 .. 2024-07-19)。
- T-G6-proxy は開発・パイプライン検証用。Release C 正式 T-G6 (sealed_2026Q3) は 2026 Q3 DB 到着後も維持。
- sealed_2026Q2 は Phase T fit/tuning 禁止 (変更なし)。
- odds_anomaly t6 スナップショットは proxy 期間で 0 件 — BT は OOF static odds + settlement supplement。
- 枠連オッズ欠損レース: 85 件 (近似フォールバック)。

JSON 正本: `artifacts/monitoring/phase_t_t0_proxy_holdout_design_20260608.json`
