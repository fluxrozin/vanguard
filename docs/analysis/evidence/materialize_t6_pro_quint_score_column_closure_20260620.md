# materialize pro_quint スコア列 — P2 クローズ — 2026-06-20

## 要点

- **決定**: pro_quint 入力は **元 CSV の `pred_proba` 列を優先**する。無い場合のみ `calibrated_score` にフォールバック。
- **根拠**: 乖離調査 A/B — materialize 写像 0%·6 件 vs `pred_proba` 直接 **229.5%·30 件**。
- **COMBO round 6**: baseline **229.5%** に回復。COMBO overlay は **0 件 · REVIEW_REQUIRED 維持**（別要因）。

関連: [P2 計画](../plans/materialize_t6_pro_quint_score_column_review_20260620.md) · [R6](./combo87106_observation_20260620_round6.md)

---

## 1. コード変更

| 項目       | 内容                                                                        |
| ---------- | --------------------------------------------------------------------------- |
| モジュール | `phase_t_t6_q_asset_reconnect.py`                                           |
| 定数       | `PROMOTED_OOF_PRO_QUINT_SCORE_COLUMNS = ("pred_proba", "calibrated_score")` |
| 関数       | `_resolve_pro_quint_score_series()` · `_normalize_promoted_oof_frame()`     |

---

## 2. round 6 検証（P2 後 · 新判定ロジック）

| 指標         | round 5 (旧 materialize) | round 6 (pred_proba 優先) |
| ------------ | -----------------------: | ------------------------: |
| baseline ROI |                     0.0% |                **229.5%** |
| COMBO ROI    |                     0.0% |                  **0.0%** |
| COMBO n_bets |                        0 |                     **0** |
| 総合         |          REVIEW_REQUIRED |       **REVIEW_REQUIRED** |

JSON: `artifacts/monitoring/combo87106_observation_20260620_round6.json`

**解釈**: materialize 列選択の副次要因は **解消**。COMBO overlay 0 件は **凍結 OOF 非復元 + overlay 設定**の残課題。

---

## 3. 更新履歴

| 日付       | 内容                     |
| ---------- | ------------------------ |
| 2026-06-20 | P2 決定 · 実装 · R6 検証 |
