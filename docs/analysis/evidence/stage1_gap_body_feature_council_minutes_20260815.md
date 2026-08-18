# GAP-BODY-1 特徴（C5）合議議事録 — 2026-08-15

## 要点

- **決定**: 優先1・2 が No-Go のため、特徴を **1 ブロックだけ** 足す影スモークに進む。
- **第1仮説**: 種牡馬成績ブロックを ON にする（`include_sire_stats=true`）。
- **禁止再確認**: 閾値緩和しない。本番 TOML / models 差替しない。L4 全面再開はしない。

計画正本: [`stage1_gap_body_post_c1_plan_20260815.md`](../plans/stage1_gap_body_post_c1_plan_20260815.md)  
前提: 期間追随 No-Go · 目的関数両方 No-Go

---

## 1. 出席・形式

| 項目    | 内容                                              |
| ------- | ------------------------------------------------- |
| 日時    | 2026-08-15                                        |
| 形式    | 運用者指示「特徴を1つだけ変えていく方向で続けて」 |
| L4 注意 | 執行悪化歴あり · 本スモークは影のみ · 1 仮説限定  |

---

## 2. 議決

| ID                 | 質問                                   | 議決            |
| ------------------ | -------------------------------------- | --------------- |
| **Q-GAP-BODY-6**   | 優先3（特徴）に 1 仮説で進むか         | ✅ **可決**     |
| **Q-GAP-BODY-7**   | 第1仮説は `include_sire_stats=true` か | ✅ **可決**     |
| **Q-GAP-BODY-2/3** | 閾値緩和 · 本番差替                    | ✅ **否決維持** |
| **GB-3-0b**        | スモーク `analysis:*` 許可             | ✅ **許可**     |

不合格なら次の 1 仮説（例: `include_cross=true`）を別合議または本レーン内の次バッチで選ぶ。同時に複数ブロックは載せない。

---

## 3. 第1仮説（GB-3-0）

| 項目 | 内容                                                              |
| ---- | ----------------------------------------------------------------- |
| ID   | **feat_sire_stats**                                               |
| 差分 | `[model].include_sire_stats = true` のみ（母艦=期間追随スモーク） |
| 仮説 | 血統の成績信号が勝率の尖りを助け、レース内の予測差が広がる        |
| 既知 | H15 で校正 logloss はわずかに改善歴あり（執行 ROI は別問題）      |
| KPI  | A/C1/GB-1 と同型（216R · P50≥0.08 または通過≥0.50）               |

---

## 4. スモーク仕様

| 項目    | 値                                                                              |
| ------- | ------------------------------------------------------------------------------- |
| 母艦    | `layer1_pure_wf_gap_body_period_smoke_20260815.toml`                            |
| 出力    | `artifacts/monitoring/stage1_gap_body_feature_shadow_20260815/feat_sire_stats/` |
| promote | **禁止**                                                                        |

---

## 5. 次アクション

1. GB-3-S / G / D（feat_sire_stats）を実行する ✅ **No-Go** — [evidence](stage1_gap_body_feat_sire_stats_smoke_20260815.md)
2. 次の 1 仮説 **feat_cross**（`include_cross=true`）を実行する ✅ **No-Go** — [evidence](stage1_gap_body_feat_cross_smoke_20260815.md)
3. 次の 1 仮説 **feat_mining**（mining ON）を実行する ✅ **No-Go** — [evidence](stage1_gap_body_feat_mining_smoke_20260815.md)
4. 特徴バッチ close 提案は保留（運用者指示で特徴継続）
5. **feat_prev_k** を実行する ✅ **計測無効** — [evidence](stage1_gap_body_feat_prev_k_smoke_20260815.md)
6. **feat_burden_off** を実行する ✅ **No-Go** — [evidence](stage1_gap_body_feat_burden_off_smoke_20260815.md)
7. Go なら GB-ROI · 別承認本実行
8. 連続 No-Go が続く場合はレーン close を合議する

---

## 5b. 第2仮説（feat_sire_stats No-Go 後）

| 項目 | 内容                                                                       |
| ---- | -------------------------------------------------------------------------- |
| ID   | **feat_cross**                                                             |
| 差分 | `[model].include_cross = true` のみ（母艦=期間追随スモーク · sire は戻す） |
| 仮説 | 条件×枠などの交差がレース内の識別を強め、予測差が広がる                    |
| 既知 | H14 で校正 logloss はわずかに悪化歴あり。gap は未計測だった                |

---

## 5c. 第3仮説（feat_cross No-Go 後）

| 項目 | 内容                                                                                        |
| ---- | ------------------------------------------------------------------------------------------- |
| ID   | **feat_mining**                                                                             |
| 差分 | `[run].include_mining_predictions=true` と `[model].include_mining=true`（セットで 1 仮説） |
| 仮説 | 外部マイニング予測が勝率の尖りを助け、予測差が広がる                                        |
| 既知 | H17 で校正 logloss 改善歴あり（decision FAIL）                                              |

## 5d. 第4仮説（残レバー精査後）

| 項目 | 内容                                                                               |
| ---- | ---------------------------------------------------------------------------------- |
| ID   | **feat_prev_k**                                                                    |
| 差分 | `[model].include_prev_k_pilot = true` のみ                                         |
| 根拠 | [remaining levers scrutiny](stage1_gap_body_remaining_levers_scrutiny_20260815.md) |
| 仮説 | 前走位置パイロットがレース内の識別を強める                                         |

## 5e. 第5仮説（prev_k 計測無効後）

| 項目 | 内容                                  |
| ---- | ------------------------------------- |
| ID   | **feat_burden_off**                   |
| 差分 | `[model].include_burden = false` のみ |
| 理由 | ライブで測れる「1 ブロック削除」      |

## 6. 更新履歴

| 日付       | 内容                                        |
| ---------- | ------------------------------------------- |
| 2026-08-15 | 初版（feat_sire_stats · スモーク許可）      |
| 2026-08-15 | feat_sire_stats No-Go · feat_cross 着手     |
| 2026-08-15 | feat_cross No-Go · feat_mining 着手         |
| 2026-08-15 | feat_mining No-Go · close 提案              |
| 2026-08-15 | 残レバー精査 · feat_prev_k 着手             |
| 2026-08-15 | feat_prev_k 計測無効 · feat_burden_off 着手 |
| 2026-08-15 | feat_burden_off No-Go                       |
