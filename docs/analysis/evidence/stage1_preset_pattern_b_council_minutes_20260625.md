# PATB Pattern B ラインアップ再定義 — 合議議事録 — 2026-06-25

**正本 plan**: [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)  
**起票**: [stage1_preset_pattern_b_council_entry_20260625.md](./stage1_preset_pattern_b_council_entry_20260625.md)  
**入力正本**: [preset_four_independence_audit_20260625.json](../../artifacts/monitoring/preset_four_independence_audit_20260625.json) · [FPA005 性能監査](../../review/20260625_u4_plus_trial_presets_performance_audit_fpa005/review.md)

## 要点

- **結論**: **Pattern B を開発レーンの正とする** — Phase 1（標準固定 ＋ 参戦 ROI 改善）に **着手可決**
- **本番3枠の最終形**: 標準 · 参戦(L4) · 別券種（再設計後）— 利益最大は Phase 3 で UI から外す
- **いま変えないこと**: 本番 UI 3 枠（標準 / 利益最大 / 別券種）· manifest 本番切替 · **本番 TOML 自動反映禁止**

---

## 1. 開催

| 項目   | 内容                                                                         |
| ------ | ---------------------------------------------------------------------------- |
| 合議日 | **2026-06-25**                                                               |
| レーン | **PATB**（Pattern B ラインアップ再定義）                                     |
| 前提   | 標準 **堅実（steady_trial_v1）** 採用済み · 4枠独立性監査完走 · 計画起票済み |

**固定正本（再探索禁止）**: **標準 = 堅実 `steady_trial_v1`** — 本合議でも変更なし。

**親レーン**: preset trial P3 **maintenance** · COMP-P2 **closed**（3枠維持）— 本合議で **方針転換**（段階的再編）を可決。

---

## 2. 機械判定サマリー（独立性 · 4961レース）

| プリセット   | 購入率 |       ROI | vs 標準 Jaccard | 判定               |
| ------------ | -----: | --------: | --------------: | ------------------ |
| 標準（堅実） |  6.31% |    234.8% |               — | アンカー           |
| 利益最大     |  6.55% |    192.4% |           53.6% | 同一系に近い       |
| 別券種       |  1.61% |    304.1% |  25.4%（100%⊂） | 独立軸として不成立 |
| 参戦(L4)     | 11.71% | **92.3%** |            0.4% | **独立 · ROI未達** |

**読み方**: 分散目的のセット再編には **参戦** が唯一の独立候補である。ただし ROI <100% のため **即本番昇格は不可** — Phase 1 で改善する。

---

## 3. 決議

| 票番         | 質問                                                            | 結果     | 採用内容                                                             |
| ------------ | --------------------------------------------------------------- | -------- | -------------------------------------------------------------------- |
| **Q-PATB-1** | Pattern B を開発レーンの正とするか                              | **可決** | 最終3枠 = **標準 · 参戦 · 別券種** · 段階移行（Phase 1→2→3）         |
| **Q-PATB-2** | Phase 1（標準固定 ＋ 参戦 ROI 改善）に着手するか                | **可決** | **PATB-1** 即時開始 · Done 条件は plan §3.3 正本                     |
| **Q-PATB-3** | 標準 **堅実** をレーン内で再探索しないか                        | **可決** | `steady_trial_v1` **固定** — 参戦・別券種のみ探索                    |
| **Q-PATB-4** | Phase 2（別券種 PG-7 再監査）の開始条件                         | **可決** | **Phase 1 Done 全充足後** のみ — 並行着手 **禁止**                   |
| **Q-PATB-5** | Phase 3 で **利益最大** を本番 UI から外すか                    | **可決** | Phase 3 まで UI **維持** · 切替時 `focus` API **後方互換**           |
| **Q-PATB-6** | 本番 manifest / UI を **今すぐ** 切り替えるか                   | **否**   | Phase 1 Done 後 **Shadow manifest のみ** 更新可 · 本番 UI は Phase 3 |
| **Q-PATB-7** | 旧 **G-PR**（利益最大 > 標準 > 別券種）を本レーンの必須とするか | **否**   | **新目安**: 参戦 > 標準 > 別券種（参戦率）— G-PR-legacy は参考のみ   |
| **Q-PATB-8** | **本番 TOML 自動反映** を禁止し続けるか                         | **可決** | `production_toml_auto_apply: false` **継続**                         |
| **Q-PATB-9** | PATB-0 を **closed** とし Phase 1 を **active** とするか        | **可決** | plan Status → **Phase 1 active**                                     |

### 3.1 Q-PATB-6 の理由（即時切替否決）

参戦 ROI **92.3%** · 別券種は標準の部分集合 — **現状のまま UI を3枠化しても分散にならない**。Phase 1 Done までは trial / Shadow で検証する。

---

## 4. 本番状態（合議後 · 即時）

| 項目               | 合議後                                                        |
| ------------------ | ------------------------------------------------------------- |
| 標準               | **堅実**（`steady_trial_v1`）— コード・manifest 反映済み      |
| 利益最大           | **本番 UI 維持** — Phase 3 まで降格しない                     |
| 別券種             | **旧 defensive 維持** — Phase 2 再設計まで差替なし            |
| 参戦(L4)           | **trial_presets 維持** — Phase 1 完了後に昇格候補             |
| UI 表示名          | **凍結継続** — 標準 / 利益最大 / 別券種（参戦は試験 UI のみ） |
| 本番 TOML 自動反映 | **禁止** 継続                                                 |

---

## 5. 合議後アクション

| 決議     | アクション                                                                                  | 担当レーン | 状態             |
| -------- | ------------------------------------------------------------------------------------------- | ---------- | ---------------- |
| Q-PATB-2 | **PATB-1** 参戦 ROI 改善 · 独立性維持                                                       | Phase 1    | **着手**         |
| Q-PATB-2 | ベースライン: `uv run task analysis:stage1-preset-p3-trial-observation -- --round 11`       | Phase 1    | ✅ round 11 PASS |
| Q-PATB-2 | gate7d Optuna 80 · 候補 **#79** — [evidence](./stage1_patb1_l4_roi_improvement_20260625.md) | Phase 1    | ✅ Tier C        |
| Q-PATB-9 | plan · backlog · entry を **Phase 1 active** に同期                                         | 文書       | ✅ 本議事録      |
| Q-PATB-4 | Phase 2 起票                                                                                | —          | **保留**         |
| Q-PATB-5 | Phase 3 UI 切替                                                                             | —          | **保留**         |

**Phase 1 停止時**: plan §3.4 のいずれか — **合議再開** · レーン中断を記録する。

---

## 6. 関連文書

| 文書   | パス                                                                                                                    |
| ------ | ----------------------------------------------------------------------------------------------------------------------- |
| 計画   | [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)             |
| 起票   | [stage1_preset_pattern_b_council_entry_20260625.md](./stage1_preset_pattern_b_council_entry_20260625.md)                |
| 独立性 | [preset_four_independence_audit_20260625.json](../../artifacts/monitoring/preset_four_independence_audit_20260625.json) |

---

## 7. 記録

| 項目     | 内容                                           |
| -------- | ---------------------------------------------- |
| **いつ** | 2026-06-25                                     |
| **何を** | Pattern B 合議可決 · Phase 1 着手              |
| **なぜ** | 独立性データに沿った分散重視の3枠再編          |
| **結果** | Q-PATB-1〜3,5,8,9 **可決** · Q-PATB-6,7 **否** |
| **次**   | PATB-1 参戦(L4) ROI ≥100% 探索                 |
