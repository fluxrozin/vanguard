# FPA005 レーン A 完走 — Pattern B Phase 2 — 2026-06-27

## 要点

- **この文書の目的**: FPA005 フォローアップ **レーン A（Pattern B Phase 2）** を完走記録する。
- **読者が取る判断**: **lane_a_verdict: closed_with_escalation** — 採用は拒否 · PATB-5 は defer · S2 へエスカレーション。
- **いま関係あること**:
  - 正本 JSON: [`stage1_fpa005_lane_a_closure.json`](../../artifacts/monitoring/stage1_fpa005_lane_a/stage1_fpa005_lane_a_closure.json)
  - 再実行: `uv run task analysis:stage1-fpa005-lane-a-closure`

---

## 1. 総合判定

| 項目           | 値                         |
| -------------- | -------------------------- |
| lane_a_verdict | **closed_with_escalation** |
| patb4_verdict  | **rejected**               |
| patb5          | **deferred**               |

---

## 2. 項目別完走表

| 項目               | 結果                            | 状態          |
| ------------------ | ------------------------------- | ------------- |
| **PATB-3 残 (D4)** | vs 機会最大 Jaccard **1.4%**    | **closed**    |
| **PATB-3 続き**    | 160 trial · ROI 上限 **90.97%** | **escalated** |
| **PATB-3b**        | 堅実標準差し替え済み            | **closed**    |
| **PATB-4**         | Phase 2 採用 **rejected** (D1)  | **closed**    |
| **S1/S2 合議**     | S1 解消 · S2 発動               | **closed**    |
| **PATB-5**         | Phase 2 未達のため着手禁止      | **deferred**  |

---

## 3. コード追加

| モジュール                        | 内容                                  |
| --------------------------------- | ------------------------------------- |
| `stage1_patb4_phase2_adoption.py` | D1-D5 判定 · ROI 上限スキャン · S1/S2 |
| `stage1_fpa005_lane_a_closure.py` | レーン A 6 項目完走 JSON              |

---

## 4. 再現

```bash
uv run task analysis:stage1-fpa005-lane-a-closure
```

**本番 TOML 自動反映**: **禁止**（継続）

---

## 5. 更新履歴

| 日付       | 内容                                   |
| ---------- | -------------------------------------- |
| 2026-06-27 | 初版 — レーン A 完走 · PATB-4 rejected |
