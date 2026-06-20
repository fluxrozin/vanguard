# Stage1 標準 psych_v1 採用レーン — 計画 — 2026-06-18

Status: **closed** — PSY-V1-4 現行維持 · PSY-V1-5 起票保留（2026-06-20）  
Related: [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](stage1_l4_wf_tier_s_pursuit_plan_20260617.md)（**closed** · レベル 6）· [`stage1_l4_l3_feature_ablation_lane_closure_20260618.md`](../evidence/stage1_l4_l3_feature_ablation_lane_closure_20260618.md) · [`stage1_psy_v1_4_adoption_review_20260620.md`](../evidence/stage1_psy_v1_4_adoption_review_20260620.md)

**本番 TOML 自動反映禁止** — 開発 Shadow · evidence のみ。Tier S 候補も PG-5 PASS · PG-6 合議後にのみ昇格検討。

---

## 要点

- **この文書の目的**: **標準(堅実)** の買い方オーバーレイ **psych_v1** を検証し、shadow 採用可否を決める。Tier S 全達成は **本レーンの成功条件に含めない**。
- **読者が取る判断**: remediation 要否 · 標準のみ shadow 更新 or 現行維持 · **完了後** Tier S **レベル 4** 再挑戦の起票可否。
- **いま関係あること**:
  - **Tier S 追求（L4-WF / L2 / L3）は一時停止** — レベル 6（Tier B 維持）— [L4-L3 closure](../evidence/stage1_l4_l3_feature_ablation_lane_closure_20260618.md)
  - **psych_v1 はコード上すでに標準 PRO 正本** — `apply_standard_production_preset` · 計画外の単発 BT を本レーンに取り込む
  - **WP-0 予備 BT**（2026-06-18）: remediation **なし** → 標準ほぼ不参戦 · remediation **あり** → 標準 ROI **235%** · 購入率 **6.3%** · 利益最大・別券種は未評価に足りない

---

## 0. 背景

### 0.1 方針転換

| 項目         | 内容                                                                                   |
| ------------ | -------------------------------------------------------------------------------------- |
| **停止**     | Tier S 追求レベル 1〜3（L4-WF · L4-WF-L2 · L4-L3）— **完走 · tier_s 0**                |
| **優先**     | **標準 psych_v1** — 執行層（的中体験と期待値のバランス · 多点化 · greedy）             |
| **再開予定** | psych_v1 レーン **closed** 後 — 更新ベースライン上で **Tier S レベル 4**（**別合議**） |
| **参照正本** | 利益最大 · 別券種は **FPA016 ハイブリッド維持**（本レーンでは変更しない）              |

### 0.2 psych_v1 の定義（コード正本）

| パラメータ                                  | 値     | 意味（平易）                     |
| ------------------------------------------- | ------ | -------------------------------- |
| `single_race_objective_or_hit_weight`       | 0.20   | 的中しやすさを少し重視           |
| `single_race_objective_ticket_count_weight` | 0.12   | 1 レースあたりの点数を少し増やす |
| `single_race_min_distinct_horses`           | ≥ 2    | 同じ馬に偏りすぎない             |
| `single_race_max_tickets_total`             | ≥ 8    | 点数の下限を引き上げ             |
| `single_race_gate_min_ticket_count`         | ≥ 2    | ゲート後も最低 2 点              |
| `single_race_selector_mode`                 | greedy | 貪欲選択                         |

正本: `src/vanguard/services/tactic_profile.py` — `standard_psych_v1_overrides` · `apply_standard_production_preset`

**注意**: 心理吸収 UI #19–#21（最大連敗表示 · 裁量枠）とは **別物** である。

### 0.3 WP-0 予備 BT（2026-06-18 · 4961 レース）

| 条件                        | 標準 ROI | 標準購入率 | 利益最大 | 別券種   |
| --------------------------- | -------- | ---------- | -------- | -------- |
| psych_v1 · remediation なし | ~0%      | ~0.02%     | （別途） | （別途） |
| psych_v1 · remediation あり | **235%** | **6.3%**   | 68% · 3R | 購入なし |

成果物:

- `artifacts/monitoring/u4_triple_preset_shadow_bt_psych_v1_20260618.json`
- `artifacts/monitoring/u4_triple_preset_shadow_bt_psych_v1_remediation_20260618.json`

---

## 1. レーン構成

```mermaid
flowchart LR
  subgraph PHASE_A["フェーズA 本レーン"]
    P0[WP-0 起票]
    P1[WP-1 ベースライン]
    P2[WP-2 標準深掘り]
    P3[WP-3 3枠方針]
    P4[WP-4 採用判定]
    P0 --> P1 --> P2 --> P3 --> P4
  end

  subgraph PHASE_B["フェーズB 別合議"]
    L4[Tier S レベル4]
  end

  P4 -->|"引き継ぎ"| L4
```

| フェーズ | 層       | 対象          | Tier S との関係     |
| -------- | -------- | ------------- | ------------------- |
| **A**    | 執行層   | **標準のみ**  | 中間の足場          |
| **B**    | 3 枠横断 | G-YEAR 残り等 | psych_v1 後に再挑戦 |

---

## 2. ワークパッケージ

| ID           | 内容                                          | 状態                                                                                  |
| ------------ | --------------------------------------------- | ------------------------------------------------------------------------------------- |
| **PSY-V1-0** | 合議起票 · 計画 · WP-0 BT 取り込み            | ✅ **可決** — [entry](../evidence/stage1_standard_psych_v1_council_entry_20260618.md) |
| **PSY-V1-1** | ベースライン横並び比較                        | ✅ **完走** — [evidence](../evidence/stage1_psy_v1_1_baseline_comparison_20260619.md) |
| **PSY-V1-2** | 標準深掘り — 2025 · 2026 · 封印窓 · 連敗      | ✅ B2 スライス記録済み（evidence §3）                                                 |
| **PSY-V1-3** | 3 枠方針固定 — **標準のみ変更**               | ✅ 標準のみ psych 検討 · 他枠 FPA016 維持                                             |
| **PSY-V1-4** | 採用判定 · shadow 更新 or 現行維持            | ✅ **現行維持** — [evidence](../evidence/stage1_psy_v1_4_adoption_review_20260620.md) |
| **PSY-V1-5** | **引き継ぎ** — ギャップ表 · レベル 4 起票可否 | PSY-V1-4 出口                                                                         |

### PSY-V1-1 比較対象（必須）

| ID  | ラベル                      | 用途                 |
| --- | --------------------------- | -------------------- |
| B1  | psych_v1 · remediation なし | 単体の参戦可否       |
| B2  | psych_v1 · remediation あり | WP-0 再現 · 採用候補 |
| B3  | FPA016 ハイブリッド · 標準  | Tier B 参照          |
| B4  | deploy shadow pilot · 標準  | 是正探索 pilot 参照  |

### PSY-V1-4 採用判定（標準のみ · Tier S ではない）

| Tier  | 条件（概要）                         | 検討                            |
| ----- | ------------------------------------ | ------------------------------- |
| **—** | FPA016 標準比悪化 · 2026 大幅劣化    | 採用不可 · 現行維持             |
| **C** | 標準のみ改善 · 他枠は触らない        | shadow 標準 **限定**更新        |
| **B** | 標準 G-ROI 充足 · 年次スライス改善   | shadow 更新 · 観測継続          |
| **S** | 3 枠横断で G-ROI/PR/CORR/YEAR 全充足 | **本レーン範囲外** — フェーズ B |

**合議**: shadow 更新は **開発 manifest のみ** — 本番 TOML 自動反映禁止。

---

## 3. 制約（継承）

| 項目                    | 内容                                           |
| ----------------------- | ---------------------------------------------- |
| 監査窓                  | 4961 レース · 2025-01-01〜2026-06-07           |
| 本番 TOML               | 自動反映 **禁止**                              |
| Tier S 同時追求         | **禁止** — フェーズ B は本レーン **closed** 後 |
| L4-WF / L4-L3 再開      | **禁止** — レベル 4 は **別合議**              |
| exploration_lane_closed | deploy 是正探索の上書きではない                |
| ops-safety              | 長時間タスク · DB 書込 — **合議承認**          |

---

## 4. フェーズ B — Tier S レベル 4（本レーン完了後）

| 項目                                       | 内容                                                                                                         |
| ------------------------------------------ | ------------------------------------------------------------------------------------------------------------ |
| **条件**                                   | PSY-V1-4 **closed** · PSY-V1-5 ギャップ表 · **別合議可決**                                                   |
| **親計画**                                 | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](stage1_l4_wf_tier_s_pursuit_plan_20260617.md) §4.4 レベル 4 |
| **入力**                                   | psych_v1 採用結果を反映した **標準正本** · FPA016 系（利益最大・別券種）· v3 OOF（再学習は原則しない）       |
| **残ギャップ**（Tier B · 2026-06-17 正本） | 標準 2026 **97.1%→100%** · 別券種 2025 **99.0%→100%** · 封印窓 PG-5 PARTIAL                                  |
| **探索**                                   | 200+ trial · 3 枠 joint 等 — 合議で具体化                                                                    |
| **停止**                                   | tier_s ≥ 1 → PG-5/6 · **0 → レベル 5 または Tier B 維持**                                                    |

---

## 5. Done 条件

| レベル       | 条件                                                  |
| ------------ | ----------------------------------------------------- |
| **最小**     | PSY-V1-1 完走 · evidence · 比較表                     |
| **目標**     | PSY-V1-4 で shadow 標準 **更新 or 現行維持** を文書化 |
| **引き継ぎ** | PSY-V1-5 — レベル 4 起票可否 · ギャップ表             |

---

## 6. 再現

```bash
# WP-0 予備 BT（起票時に完走済）
uv run task analysis:run-u4-triple-preset-shadow-bt -- \
  --run-id psych_v1_20260618

uv run task analysis:run-u4-triple-preset-shadow-bt -- \
  --run-id psych_v1_remediation_20260618 \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json

# PSY-V1-1 B3/B4（OOF 復元後）
uv run python scripts/run_u4_triple_preset_shadow_bt.py \
  --run-id psy_v1_1_b3_fpa016 --no-standard-psych-v1 \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json

uv run python scripts/run_u4_triple_preset_shadow_bt.py \
  --run-id psy_v1_1_b4_deploy_pilot --no-standard-psych-v1 \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config_pg9_t7_standard_pilot.json
```

---

## 7. 変更履歴

| 日付       | 内容                                                                                                                               |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-18 | 初版 — L4 Tier S 一時停止 · psych_v1 採用レーン起票 · WP-0 BT 取り込み · フェーズ B 定義                                           |
| 2026-06-19 | PSY-V1-1 部分完走 — B1/B2 evidence · `--no-standard-psych-v1` 追加 · B3/B4 OOF 待ち                                                |
| 2026-06-20 | **closed** — PSY-V1-4 現行維持 · PSY-V1-5 起票保留 · [横断同期](../evidence/doc_cross_sync_post_psy_v1_preset_closure_20260620.md) |
