# Doctrine Integration P2 — Gate 2 前 anchor 四半期再合議 — 2026-05-25

## 概要

Plan §10 #2 フォロー「四半期合議で walk-forward 集計に応じて anchor を調整」の **Gate 2 前ミニ再合議** である。層 B リハーサル prod の zone_share を walk-forward 集計し、現行 anchor の維持を決議した。

## 参加者・形式

- 形式: 第 1 回合議（2026-05-25）のフォローアップ（非同期合議）
- 根拠: [第 1 回合議議事録](./doctrine_integration_s10_council_minutes_20260525.md)

## データソース

| 項目            | パス                                                                                    |
| --------------- | --------------------------------------------------------------------------------------- |
| リハーサル JSON | `artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/gate1_rehearsal_20260525.json` |
| zone_share 集計 | `artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/zone_share_wf_summary.json`    |
| 再生成          | `uv run task analysis:summarize-doctrine-zone-share`                                    |
| w09/w14 追加    | `scripts/run_doctrine_gate1_rehearsal.py --strata gap --merge-json ...`                 |

## 標準レンジ w06–w14（9 週 prod）

| 週  | A    | B    | C    | anchor          |
| --- | ---- | ---- | ---- | --------------- |
| w06 | 0.21 | 0.55 | 0.24 | **外** (C)      |
| w07 | 0.22 | 0.65 | 0.12 | 内              |
| w08 | 0.20 | 0.70 | 0.10 | 内              |
| w09 | 0.20 | 0.60 | 0.20 | **外** (C)      |
| w10 | 0.20 | 0.65 | 0.14 | 内              |
| w11 | 0.30 | 0.70 | 0.00 | **外** (B 上限) |
| w12 | 0.26 | 0.62 | 0.11 | 内              |
| w13 | 0.23 | 0.70 | 0.07 | 内              |
| w14 | 0.32 | 0.60 | 0.08 | 内              |

**集計**: 9 週中 **6 週 anchor 内**、**3 週 anchor 外**（w06 / w09 / w11）。

## 全 12 週（3 ストラタ + gap）

- 12 週中 8 週 anchor 内、4 週 anchor 外（上記 3 週 + w19 Zone A 偏重）
- Zone B 主シェア（0.55–0.70）は合議想定どおり

## 議論

1. **C 上限 0.20 超過**（w06, w09）: 観測期（`zone_filter_enabled=False`）のため Gate 不通過理由にしない。P3 着手後に `doctrine_penalty` が C シェアを抑制する見込み。
2. **B 上限 0.70 超過**（w11 の 0.704）: 边际超過（+0.004）。±0.05 調整の必要性は低い。
3. **w19 A 偏重**（0.63）: 後期レジーム外挿。Gate 2 判定対象外（標準レンジ外）。

## 決議（P0）

| 項目              | 決定                                                                 |
| ----------------- | -------------------------------------------------------------------- |
| zone_share anchor | **現行維持**（A:0.10–0.40, B:0.30–0.70, C:0.00–0.20）                |
| rank_ratio 境界   | **維持**（0.25 / 0.60）                                              |
| Gate 2 再検討     | P3 Shadow 4 週完了後、penalty 効果を見て C_max のみ ±0.05 調整を再議 |

## 正本反映

- `docs/guide/operations-guide.md` §4.3.2（四半期調整手順追記）
- checklist §4.2 anchor 調整項目を完了
