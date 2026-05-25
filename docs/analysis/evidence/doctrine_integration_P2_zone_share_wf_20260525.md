# Doctrine Integration P2 — zone_share WF 集計（Gate 2 前）— 2026-05-25

## 概要

Plan §10 #2 フォローとして、Gate 1 層 B リハーサル（10 週 prod）の `zone_share` を anchor 照合した。Gate 1〜2 観測期は anchor 違反を**警報のみ**とする合議決議（2026-05-25）に基づく記録である。

## データソース

| 項目            | パス                                                                                    |
| --------------- | --------------------------------------------------------------------------------------- |
| リハーサル JSON | `artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/gate1_rehearsal_20260525.json` |
| 集計 JSON       | `artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/zone_share_wf_summary.json`    |
| 再生成          | `uv run task analysis:summarize-doctrine-zone-share`                                    |

## Anchor（合議確定・現行 PortfolioParams）

| Zone | min  | max  |
| ---- | ---- | ---- |
| A    | 0.10 | 0.40 |
| B    | 0.30 | 0.70 |
| C    | 0.00 | 0.20 |

## 週別結果

| 週  | ストラタ | A    | B    | C    | anchor     |
| --- | -------- | ---- | ---- | ---- | ---------- |
| w06 | early    | 0.21 | 0.55 | 0.24 | **外** (C) |
| w07 | early    | 0.22 | 0.65 | 0.12 | 内         |
| w08 | early    | 0.20 | 0.70 | 0.10 | 内         |
| w10 | mid      | 0.20 | 0.65 | 0.14 | 内         |
| w11 | mid      | 0.30 | 0.70 | 0.00 | **外** (B) |
| w12 | mid      | 0.26 | 0.62 | 0.11 | 内         |
| w13 | mid      | 0.23 | 0.70 | 0.07 | 内         |
| w18 | late     | 0.19 | 0.65 | 0.17 | 内         |
| w19 | late     | 0.63 | 0.36 | 0.01 | **外** (A) |
| w20 | late     | 0.20 | 0.63 | 0.17 | 内         |

**集計**: 10 週中 **7 週が anchor 内**、**3 週が anchor 外**（w06 / w11 / w19）。

## 解釈

- Zone B が主シェア（約 0.55〜0.70）で、合議想定どおりの分布である。
- w19 の Zone A 偏重（0.63）は後期レジーム外挿の例として記録する。
- 観測期は `zone_filter_enabled=False` のため、anchor 外れは Gate 不通過理由にしない（`operations-guide.md` §4.3.2）。

## Gate 2 前の再合議（2026-05-25 完了）

- walk-forward 標準レンジ w06–w14（9 週）再集計 — [anchor 再合議](./doctrine_integration_P2_anchor_review_20260525.md)
- **決議**: anchor **現行維持**（C_max は P3 Shadow 後に再議）
- 全 12 週集計: 8 内 / 4 外（w09 追加で C 上限超過 1 週増）

## 解釈
