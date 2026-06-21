# COMBO round 4 ↔ round 5 乖離調査 — 2026-06-20

## 要点

- **結論**: 乖離の主因は **凍結 OOF 消失** である。COMBO BT コードは round 4 以降 **変更なし**。
- **round 5 REVIEW_REQUIRED** は妥当。再生成 OOF では round 4（222.6% · 16 件）を **再現できない**。
- **次手**: promoted L1 OOF の **バックアップ義務化** · materialize 列選択の **合議見直し**。

関連: [R4](./combo87106_observation_20260613.md) · [R5](./combo87106_observation_20260620_round5.md) · [OOF 再生成](./t6b_oof_regeneration_combo_round5_20260620.md)

JSON: `artifacts/monitoring/combo87106_round4_round5_divergence_investigation_20260620.json`

---

## 1. 調査目的

round 5（OOF 再生成後）で標準 ROI **0.0%** · 購入 **0 件** となった原因を、OOF · コード · BT 入力の 3 軸で切り分ける。

---

## 2. round 4 正本（git コミット `94144a3`）

| 指標   | baseline 標準 | COMBO-87106 標準 |
| ------ | ------------: | ---------------: |
| ROI    |    **137.8%** |       **222.6%** |
| n_bets |       **791** |           **16** |
| 購入率 |     **17.9%** |        **0.38%** |

artifact: `artifacts/monitoring/p1_unreflected_impl_closure_runs/combo87106_combo_bt.json`（当時コミット）

---

## 3. 切り分け結果

### 3.1 コード差分（round 4 → HEAD）

| モジュール                             | 差分     |
| -------------------------------------- | -------- |
| `combo87106_observation.py`            | **なし** |
| `phase_p1_unreflected_impl_bt.py`      | **なし** |
| `phase_p1_unreflected_impl_closure.py` | **なし** |
| `standard_v3_unified_comparison.py`    | **なし** |

**判定**: COMBO BT 経路の **コード退行は否定**。

### 3.2 OOF 再生成 + materialize（round 5 実経路）

`materialize_t6_eval_oof_paths()` — `calibrated_score` → `pred_proba` 写像。

| 指標   | baseline |    COMBO |
| ------ | -------: | -------: |
| ROI    | **0.0%** | **0.0%** |
| n_bets |    **6** |    **0** |

**判定**: 再生成 OOF + 現行 materialize では **round 4 と桁が違う**。

### 3.3 A/B — pred_proba 列を直接使う場合

同一再生成校正 OOF で `pred_proba` 列を pro_quint 入力にした場合（`_work_combo_ab_test`）。

| 指標   |   baseline |                COMBO |
| ------ | ---------: | -------------------: |
| ROI    | **229.5%** | **再現不可（0 件）** |
| n_bets |     **30** |                **0** |

**判定**: baseline は round 4 COMBO（222.6%）に **近づく** が、COMBO overlay は依然 **0 件**。凍結 OOF 完全復元には至らない。

### 3.4 snapshot ablation OOF

`snapshot_ablation_baseline_top2_calibrated_v2c` でも materialize 経路は **baseline 6 件 · 0%** — 再生成 OOF と同型。

---

## 4. 総合判定

| 仮説                     | 結果                                                                    |
| ------------------------ | ----------------------------------------------------------------------- |
| **OOF 凍結ファイル消失** | **主因 ✅** — 6/19 頃 `t5`/`t6` 配下 CSV 空 · 再学習では round 4 非再現 |
| **コード退行**           | **否定 ❌** — round 4 コミット以降 COMBO 経路に diff なし               |
| **materialize 列選択**   | **副次要因 ⚠️** — `calibrated_score` 写像は購入をさらに希薄化           |

**round 5 REVIEW_REQUIRED を維持**する。round 4 参照値（222.6%）は **git JSON 正本として参照専用** とする。

---

## 5. 推奨アクション

| 優先 | アクション                                                                          | 種別 | 状態                                                                                                                              |
| ---- | ----------------------------------------------------------------------------------- | ---- | --------------------------------------------------------------------------------------------------------------------------------- |
| P1   | promoted L1 OOF（`t5_*` · `t6_*`）の **月次/再生成前バックアップ**                  | 運用 | **✅** [`combo87106_divergence_followup_p1_p3_20260620.md`](./combo87106_divergence_followup_p1_p3_20260620.md)                   |
| P2   | `materialize_t6_eval_oof_paths` の **pred_proba 列選択**を spec 合議                | 設計 | **✅** [`materialize_t6_pro_quint_score_column_closure_20260620.md`](./materialize_t6_pro_quint_score_column_closure_20260620.md) |
| P3   | COMBO 月次観測は **再生成 OOF 正本**に切替 · U1 参照 222.6% は **歴史参照**に格下げ | 観測 | **✅** 同上                                                                                                                       |

**本番 TOML 自動反映: 禁止**（変更なし）

---

## 6. 更新履歴

| 日付       | 内容                  |
| ---------- | --------------------- |
| 2026-06-20 | 初版 — A 切り分け完走 |
