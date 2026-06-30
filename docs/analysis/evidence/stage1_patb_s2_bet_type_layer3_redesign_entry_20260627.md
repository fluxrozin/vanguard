# PATB-S2 券種固定③（別券種）設計変更 — 起票 — 2026-06-27

**親計画**: [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)  
**合議**: [stage1_patb_s1s2_council_20260627.md](./stage1_patb_s1s2_council_20260627.md) — **S2 発動**  
**本番 TOML 自動反映**: **禁止**（継続）

## 要点

- **目的**: PG-7 decouple で **S1（100%⊂標準）は解消済み** だが、**ROI≥100% と独立性（G-CORR）が両立しない**（160 trial 上限 90.97%）ため、**券種固定③の設計変更**を Shadow で再探索する。
- **現状**: [PATB-4](./stage1_patb4_phase2_adoption_20260627.md) **rejected** — D1 ROI **86.97%** · 本番 manifest **不変**。
- **本起票**: Phase 2 停止条件 S2 に基づく **別レーン**。PATB-5（manifest/UI）は **Phase 2 Done まで禁止**。

---

## 1. 背景

| 条件   | 状態      | 内容                                      |
| ------ | --------- | ----------------------------------------- |
| **S1** | resolved  | vs 標準 Jaccard **2.5%**（PG-7 decouple） |
| **S2** | triggered | ROI≥100% が G-CORR と両立しない           |

**参照**

- [PATB-3 PG-7 再監査](./stage1_patb3_defensive_pg7_reaudit_20260625.md)
- [FPA005 lane A closure](./stage1_fpa005_lane_a_closure_20260627.md)

---

## 2. レーン定義

| 項目             | 値                                                             |
| ---------------- | -------------------------------------------------------------- |
| **Lane ID**      | **PATB-S2**                                                    |
| **Phase**        | Phase 2 **設計変更**（本番切替なし）                           |
| **対象スロット** | `trial_presets.steady`（別券種 / API defensive）               |
| **固定**         | 本番 3 枠（standard / focus / defensive）· 本番 TOML · UI 3 択 |
| **探索上限**     | Optuna **160 trial**（PATB-4 同上限）· Shadow manifest のみ    |

---

## 3. Done 条件（案）

| ID  | 条件                                          |
| --- | --------------------------------------------- |
| D1  | 比較窓全体 ROI **≥ 100%**                     |
| D2  | vs 標準 Jaccard **≤ 5%**（S1 維持）           |
| D3  | 後半窓 holdout proxy で ROI **≥ 95%**（参考） |
| D4  | FPA005 再監査 **continue_review** 維持        |

**未達時**: evidence のみ · manifest 触らない · PATB-5 禁止（継続）

---

## 4. 停止条件

| ID   | 条件                              | アクション                      |
| ---- | --------------------------------- | ------------------------------- |
| S2-R | 160 trial 上限でも D1 未達        | **rejected** 確定 · Shadow 維持 |
| S2-M | 本番 TOML / manifest 自動反映要求 | **即停止**                      |

---

## 5. 次アクション

| 優先 | 内容                                                         | 状態                                                                                                                  |
| ---- | ------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| 1    | 設計案 2 本以上（券種集合 · PG-7 制約 · stake ルール）を合議 | **closed** — [minutes](./stage1_patb_s2_design_council_minutes_20260627.md)                                           |
| 2    | WP-0 設計 manifest 固定                                      | **closed** — [`patb_s2_design_manifest.json`](../../artifacts/monitoring/stage1_patb_s2/patb_s2_design_manifest.json) |
| 3    | S2-D1 / S2-D2 Shadow Optuna 実行（各 160 trial 上限）        | **closed** — [execution](./stage1_patb_s2_shadow_execution_20260628.md) · **S2-R**                                    |
| 4    | PATB-4 形式の採用判定 evidence                               | **closed** — 両設計 rejected                                                                                          |
| 5    | S2-D3 再合議（F/G ハイブリッド）                             | **次**                                                                                                                |

---

## 6. 更新履歴

| 日付       | 内容                                                                                          |
| ---------- | --------------------------------------------------------------------------------------------- |
| 2026-06-27 | 初版 — S1/S2 合議に基づく起票                                                                 |
| 2026-06-27 | 設計合議完走 — S2-D1/D2 可決 — [minutes](./stage1_patb_s2_design_council_minutes_20260627.md) |
| 2026-06-28 | Shadow 実行完走 — S2-R — [execution](./stage1_patb_s2_shadow_execution_20260628.md)           |
