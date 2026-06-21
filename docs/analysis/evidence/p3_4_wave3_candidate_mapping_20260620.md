# P3-4 第3波 — 候補マッピング表 — 2026-06-20

## 要点

- **この文書の目的**: Phase 2 ablation 対象 5 列（ブロック）の shortlist 由来を固定する。
- **読者が取る判断**: shortlist と Layer1 学習行列の **交差は小さい**。BT 可能な候補は **ローダ未使用列 + 既存 TOML フラグ** に限定した。
- **本番 TOML 変更**: **なし**

Related: [`p3_4_wave3_entry_plan_20260620.md`](../plans/p3_4_wave3_entry_plan_20260620.md) · Phase 1 [`p3_4_wave3_phase1_inventory_20260620.md`](./p3_4_wave3_phase1_inventory_20260620.md)

---

## 1. 棚卸し再突合（2026-06-20）

| 項目                                | 値                       |
| ----------------------------------- | ------------------------ |
| shortlist（リーク除外 · 欠損 ≤40%） | **77 行**                |
| Layer1 参照列数（母艦 TOML 相当）   | **54 列**                |
| shortlist ∩ Layer1 未使用           | **76 行**                |
| ローダ SQL 参照あり · Layer1 未使用 | **9 行**（多くはキー列） |
| ローダ出力 · モデル未採用（§2.2）   | **17 列**                |

コマンド:

```bash
uv run task analysis:report-feature-inventory-loader-gap
uv run task analysis:p3-4-wave3-layer1-ablation-inventory
```

---

## 2. Phase 2 採用候補（上位 5 · BT 実行）

shortlist 単列名と 1:1 で載せられないため、**ローダ未使用列を束ねる既存フラグ**を ablation 単位とした。

| ID        | ablation 単位     | shortlist / ローダ根拠                                      | TOML 差分                                                 | 列数 Δ |
| --------- | ----------------- | ----------------------------------------------------------- | --------------------------------------------------------- | ------ |
| **W3-C1** | prev_k パイロット | `prev1_position`〜`prev5_position`, `prev_runs_available_5` | `include_prev_k_pilot=true`                               | +6     |
| **W3-C2** | 種牡 PiT 統計     | `sire_cd`, `dam_sire_cd`                                    | `include_sire_stats=true`                                 | +2     |
| **W3-C3** | expanded 統計     | `horse_total_prize` 等                                      | `include_expanded=true`                                   | +8     |
| **W3-C4** | クロス特徴        | 騎手×厩舎×条件（shortlist 由来カテゴリ）                    | `include_cross=true`                                      | +6     |
| **W3-C5** | マイニング予測    | マイニング系 DB 列                                          | `include_mining=true` · `include_mining_predictions=true` | +3     |

対照 TOML: `configs/backtest/layer1_pure/exp_ai_pr01_baseline_20260619.toml`（母艦 `layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml` と同一）

成果物 TOML: `artifacts/monitoring/p3_4_wave3_layer1_ablation/configs/`

---

## 3. 除外した shortlist 行（代表）

| 区分         | 例                                       | 理由                        |
| ------------ | ---------------------------------------- | --------------------------- |
| 結合キー     | `horse_cd`, `race_id`, `course_cd`       | 高基数 · 投入禁止           |
| ローダ未参照 | `courses.course_description` 等          | SQL 未 SELECT · BT 不可     |
| 率で要約済み | `horse_total_wins`, `jockey_career_wins` | win_rate 列が Layer1 に存在 |

---

## 4. 成功条件（計画 H-P34-3 再掲）

| 指標                      | 基準                         |
| ------------------------- | ---------------------------- |
| `mean_logloss_calibrated` | baseline 比 **≥1% 相対改善** |
| NDCG@3                    | 悪化 **≤0.01 絶対**          |

---

## 5. 更新履歴

| 日付       | 内容                                  |
| ---------- | ------------------------------------- |
| 2026-06-20 | 初版 — 候補 5 件固定 · inventory 生成 |
