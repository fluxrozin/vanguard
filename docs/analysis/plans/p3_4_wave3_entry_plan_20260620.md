# P3-4 全カラム探索 — 第3波 — 起票計画 — 2026-06-20

Status: **closed** — 2026-06-21 — [closure](../evidence/p3_4_wave3_lane_closure_20260621.md)  
Related: [`full-column-wave2-t67-20260331.md`](../evidence/phase45/full-column-wave2-t67-20260331.md) · [`execution-backlog.md`](../../guide/execution-backlog.md) P3-4

**本番 TOML 自動反映禁止** — shadow · evidence 完走後にのみ採否合議。

---

## 要点

- **この文書の目的**: 第2波で主系昇格保留となった P3-4 に、**第3波の仮説と Done 条件**を固定する。
- **読者が取る判断**: 主レーンは **Layer1 pure 単列 ablation**（メタ T67 再探索は第2波で飽和）。長時間 BT は **ユーザー明示許可後**。
- **いま関係あること**: 第2波は境界 1 チケット改善のみ · stable3 でも再現せず — 同型メタ探索は **優先度低**

---

## 0. 第2波の結論（再掲）

| 事実              | 意味                                       |
| ----------------- | ------------------------------------------ |
| 13 週 shadow 比較 | 差分週は **w08 のみ** · 構造改善と判定不可 |
| stable3 再比較    | Round2 と **同一結論**                     |
| 主系昇格          | **保留** · 現行 T67 維持                   |

---

## 1. 第3波仮説（正本）

**H-P34-3**: メタ第2段の列追加ではなく、**Layer1 pure レーン**で未使用 DB 列（棚卸 shortlist ∩ banned 外）を **単列 ablation** し、Stage A（logloss）改善候補を 1〜3 列に絞る。

| 項目   | 内容                                                                                     |
| ------ | ---------------------------------------------------------------------------------------- |
| 対照   | `layer1_pure_lane_reference_prefer_full_dataset_prev_on_ranking_aux_blend_20260424.toml` |
| 候補源 | `artifacts/feature_exploration/feature_column_inventory_shortlist.csv` ∩ Layer1 未使用   |
| 除外   | banned JSON · 市場列 · 確定結果列 · 欠損率 >40%                                          |
| 成功   | logloss **≥1% 相対改善** · NDCG@3 悪化 **≤0.01**                                         |
| 失敗   | 改善列 0 · または Gate FAIL                                                              |

**第2波との差**: T67 メタ空間（41 列）ではなく **Stage1 特徴空間** を拡張する。

---

## 2. フェーズ

| Phase | 内容                                     | Gate                                                                    | 長時間 BT |
| ----- | ---------------------------------------- | ----------------------------------------------------------------------- | --------- |
| **0** | 本計画（H3 起票）                        | **可決**                                                                | —         |
| **1** | 棚卸再生成 · Layer1 差分リスト           | DB 接続 · CSV 出力                                                      | 不要      |
| **2** | 上位 5 列まで shadow WF ablation         | **closed** · tier_s=1                                                   | **完走**  |
| **3** | evidence · 採否（主系昇格は **別合議**） | **closed** · [closure](../evidence/p3_4_wave3_lane_closure_20260621.md) | —         |

---

## 3. Done 条件

1. Phase 1 で **候補列リスト**（≥1 列）を evidence 1 枚に固定
2. Phase 2 完走または「候補 0 → レーン abort」evidence
3. 本番 TOML / メタ CSV **自動反映なし**

---

## 4. コマンド（Phase 1）

```bash
uv run python scripts/build_feature_column_inventory.py
# 出力: artifacts/feature_exploration/feature_column_inventory_shortlist.csv
```

Phase 2 以降は `feature-selection-protocol.md` · `ci:layer1-pure-guard` 必須。

```bash
uv run task analysis:p3-4-wave3-layer1-ablation-inventory
uv run task analysis:p3-4-wave3-layer1-ablation
# baseline 再利用: uv run python scripts/run_p3_4_wave3_layer1_ablation.py --skip-baseline
```

---

## 5. 更新履歴

| 日付       | 内容                                                                                            |
| ---------- | ----------------------------------------------------------------------------------------------- |
| 2026-06-21 | Phase 3 closed — W3-C5 shadow 採用 — [closure](../evidence/p3_4_wave3_lane_closure_20260621.md) |
| 2026-06-21 | Phase 2 closed — [evidence](../evidence/p3_4_wave3_phase2_ablation_20260621.md)                 |
| 2026-06-20 | 初版 — H3 起票 · Layer1 pure 仮説                                                               |
