# FPA005 レーン C 完走 — 系別改善課題 — 2026-06-27

## 要点

- **この文書の目的**: FPA005 性能監査で洗い出した **5 系の改善課題**を、完走またはエスカレーションで閉じる記録である。
- **読者が取る判断**: **4 系は closed** · **別券種のみ ROI 未達で PATB-4 へ委譲** · 監査コードを修正済み。
- **いま関係あること**:
  - 正本 JSON: [`stage1_fpa005_lane_c_closure.json`](../../artifacts/monitoring/stage1_fpa005_lane_c/stage1_fpa005_lane_c_closure.json)
  - 再実行: `uv run task analysis:stage1-fpa005-lane-c-closure`
  - FPA005 再監査: `uv run task analysis:run-u4-plus-trial-presets-performance-audit -- --review-id 20260625_u4_plus_trial_presets_performance_audit_fpa005`

---

## 1. 総合判定

| 項目           | 値                            |
| -------------- | ----------------------------- |
| lane_c_verdict | **closed_with_escalation**    |
| closed         | 標準 · 堅実 · 機会最大 · 集中 |
| escalated      | 守備（別券種）— ROI のみ      |

---

## 2. 系別完走表

| 系           | FPA005 課題               | 完走方法                                                                      | 解消後指標                                     | 状態                       |
| ------------ | ------------------------- | ----------------------------------------------------------------------------- | ---------------------------------------------- | -------------------------- |
| **標準**     | 購入率 4.98% · 捕捉 58.5% | Pattern B: **堅実 `steady_trial_v1` を標準正本に固定** · 監査収集も堅実経路へ | PR **6.31%** · ROI **234.8%** · 帯 **6-8% 内** | **closed**                 |
| **堅実**     | 標準と Jaccard 99%        | `presets.standard` へ昇格 · 試験スロットは BT 凍結のみ                        | 標準と同一                                     | **closed**                 |
| **機会最大** | ROI 92.3%（gate #21）     | PATB-1 **gate #79** · 監査は manifest hybrid 参照                             | PR **11.27%** · ROI **101.4%**                 | **closed**                 |
| **集中**     | 標準と重複 60%            | Pattern B **PATB-5** で UI 降格予定                                           | 監査専用継続                                   | **closed**                 |
| **守備**     | PR 3.49% · 機会損失 93%   | PATB-3 **PG-7 gate #77** で PR・独立性解消                                    | PR **10.7%** · vs 機会最大 Jaccard **1.4%**    | **購入率 closed**          |
| **守備**     | （同上）                  | ROI **87%** — 80 trial 探索でも 100% 未達                                     | —                                              | **ROI escalated → PATB-4** |

---

## 3. コード修正（監査正本）

| 変更          | ファイル                                     | 内容                                                            |
| ------------- | -------------------------------------------- | --------------------------------------------------------------- |
| 標準＝堅実    | `u4_plus_trial_presets_performance_audit.py` | `standard` スロットを `_collect_steady_slot_frames` へ委譲      |
| 機会最大＝#79 | 同上 + `preset_trial_runtime.py`             | `resolve_l4_participation_hybrid_json()` で manifest 正本を参照 |
| レーン C 判定 | `stage1_fpa005_lane_c_closure.py`            | 5 系完走 · 別券種 vs 機会最大独立性（**D4 PASS**）              |

---

## 4. 別券種 vs 機会最大 独立性（PATB-3 残タスク完走）

| 指標      |        値 | Phase 2 D4 閾値 |
| --------- | --------: | --------------- |
| Jaccard   | **1.45%** | < 40% **PASS**  |
| overlap_n |        22 | —               |

---

## 5. 次レーン（レーン C 外）

| 優先 | 内容                                                         |
| ---- | ------------------------------------------------------------ |
| 1    | **PATB-4** — 別券種 ROI ≥100%（PG-7 追加探索 or S1/S2 合議） |
| 2    | **PATB-5** — 集中 UI 降格 · 本番 3 枠切替                    |
| 3    | FPA005 **再監査** — 修正後の `review.md` 更新                |

**本番 TOML 自動反映**: **禁止**（継続）

---

## 6. 再現

```bash
uv run task analysis:stage1-fpa005-lane-c-closure
uv run task analysis:run-u4-plus-trial-presets-performance-audit -- --review-id 20260625_u4_plus_trial_presets_performance_audit_fpa005
```

---

## 7. 更新履歴

| 日付       | 内容                                                  |
| ---------- | ----------------------------------------------------- |
| 2026-06-27 | 初版 — レーン C 5 系完走 · 監査収集修正 · D4 横断計測 |
