# materialize_t6 pro_quint スコア列選択 — 合議レビュー — 2026-06-20

Status: **closed** — 2026-06-20 P2 決定 · [closure evidence](../evidence/materialize_t6_pro_quint_score_column_closure_20260620.md)  
Related: [COMBO round4↔5 乖離調査](../evidence/combo87106_round4_round5_divergence_investigation_20260620.md)

---

## 要点

- **論点**: `materialize_t6_eval_oof_paths()` が **calibrated_score → pred_proba** に写す設計が、pro_quint BT の購入母数を希薄化する可能性がある。
- **現状**: コード変更は **保留**。A/B 結果を踏まえ spec 合議後に決定する。
- **本番 TOML 自動反映**: **禁止**

---

## 1. 背景

| 経路             | 列                                | round 5 baseline |
| ---------------- | --------------------------------- | ---------------: |
| 現行 materialize | `calibrated_score` → `pred_proba` |        0% · 6 件 |
| A/B（直接列）    | 元 CSV の `pred_proba`            |   229.5% · 30 件 |

round 4 の COMBO **222.6%** は **凍結 OOF 消失**が主因であり、列選択だけでは round 4 完全復元には至らない。

---

## 2. 合議結果（2026-06-20）

**決定**: pro_quint 入力は **`pred_proba` 列優先** · 無ければ `calibrated_score` フォールバック。

根拠: A/B で baseline が 0%→229.5% に回復。COMBO overlay 0 件は本変更では解消せず（R6 確認済み）。

実装: `_resolve_pro_quint_score_series()` — 詳細は [closure evidence](../evidence/materialize_t6_pro_quint_score_column_closure_20260620.md)。

---

## 3. 合議で決めること（archive）

1. pro_quint 入力の **正本列** — `calibrated_score`（v2c Platt）か **検出スコア列 `pred_proba`**（v2a）か
2. T6bCandidateSpec の `probability_score_col` と materialize 写像の **整合**
3. 列変更時の **回帰テスト** — COMBO · T-G6 · preset 監査への影響範囲

---

## 3. 推奨手順（archive · 完走）

1. spec（`phase_t_t6_q_asset_reconnect` 節）に列契約を明記
2. `_normalize_promoted_oof_frame` を合議結果に合わせて変更
3. COMBO round 6 で **再生成 OOF 正本**上の baseline / COMBO を再観測
4. evidence 1 枚で Done 条件を固定

---

## 4. 更新履歴

| 日付       | 内容                                   |
| ---------- | -------------------------------------- |
| 2026-06-20 | 初版 — 起票                            |
| 2026-06-20 | **closed** — pred_proba 優先 · R6 検証 |
