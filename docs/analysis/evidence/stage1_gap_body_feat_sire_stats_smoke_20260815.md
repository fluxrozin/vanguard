# GAP-BODY-1 特徴スモーク feat_sire_stats 結果 — 2026-08-15

## 要点

- **目的**: 種牡馬成績ブロックだけを足し、予測差が広がるか確かめる。
- **判定**: **No-Go**。期間追随スモークより差は縮み、目標未達。
- **本番**: 未変更（mtime 一致）。
- **次**: 次の 1 仮説（`include_cross=true`）へ。

---

## 1. 実行概要

| 項目   | 値                                                                                                           |
| ------ | ------------------------------------------------------------------------------------------------------------ |
| 合議   | [`stage1_gap_body_feature_council_minutes_20260815.md`](stage1_gap_body_feature_council_minutes_20260815.md) |
| 設定   | `configs/backtest/layer1_pure_wf_gap_body_feat_sire_stats_smoke_20260815.toml`                               |
| 差分   | `include_sire_stats=true` のみ                                                                               |
| 特徴数 | **77**（母艦 70 + 種牡馬ブロック）                                                                           |
| 出力   | `artifacts/monitoring/stage1_gap_body_feature_shadow_20260815/feat_sire_stats/`                              |
| 比較窓 | 2026w30–w32（216R）                                                                                          |

---

## 2. KPI（eval_lomo）

| 参照                |   gap P50 | 通過≈0.10 | decision  |
| ------------------- | --------: | --------: | --------- |
| A                   |     0.061 |     0.329 | —         |
| 期間追随スモーク    |     0.073 |     0.380 | no_go     |
| **feat_sire_stats** | **0.062** | **0.380** | **no_go** |
| Go 目安             |     ≥0.08 |     ≥0.50 | —         |

読み方: 種牡馬ブロックは通過率をほぼ変えず、差の中央値は期間追随より悪化する。

---

## 3. 安全確認

| 確認       | 結果   |
| ---------- | ------ |
| promote    | 未使用 |
| 本番 mtime | 一致   |

---

## 4. 次アクション

1. feat_sire_stats を No-Go close ✅
2. 次の 1 仮説 `include_cross=true`（feat_cross）を実行する

---

## 5. 更新履歴

| 日付       | 内容         |
| ---------- | ------------ |
| 2026-08-15 | 完走 · No-Go |
