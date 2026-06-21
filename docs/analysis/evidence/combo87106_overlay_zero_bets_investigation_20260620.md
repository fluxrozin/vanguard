# COMBO overlay 0 件調査 — 2026-06-20

## 要点

- **結論**: COMBO **標準 preset 0 件**の主因は **firm_bounded ベース TOML** である。zone / race_type / ¼ Kelly の追加悪化は **なし**。
- **機序**: 買い候補は **2077 件**あるが、標準 preset の **選抜器が 1 件も選ばない**。積極 preset は **2077 件**購入。
- **コード退行: なし** — round 6 baseline **229.5% · 30 件**は正常。観測設計（default vs firm_bounded）の差が REVIEW_REQUIRED を固定化している。

関連: [R6](./combo87106_observation_20260620_round6.md) · [P2 closure](./materialize_t6_pro_quint_score_column_closure_20260620.md) · [乖離調査](./combo87106_round4_round5_divergence_investigation_20260620.md)

JSON: `artifacts/monitoring/_work_combo_overlay_ablation/overlay_ablation_manifest.json`

---

## 1. 調査背景

round 6（P2 後）で baseline **229.5%** に回復した一方、COMBO-87106 **標準 preset 0 件 · REVIEW_REQUIRED** が継続。

---

## 2. round 6 スナップショット

| 経路                                  |   標準 ROI | 標準 n_bets | 備考                    |
| ------------------------------------- | ---------: | ----------: | ----------------------- |
| baseline（`DEFAULT_PARAMS_TOML`）     | **229.5%** |      **30** | round 6 正本            |
| COMBO-87106（firm_bounded + overlay） |     **0%** |       **0** | 積極 preset **2077 件** |

COMBO skip_metrics（標準）:

| 指標                           |         値 |
| ------------------------------ | ---------: |
| skip_rate                      |    **1.0** |
| n_executable_not_selected      |   **2077** |
| virtual_skipped_executable ROI | **120.5%** |

**解釈**: EV 通過後の候補は存在するが、**標準 preset の greedy 選抜が全レースで 0 件**。

---

## 3. overlay 段階 ablation（同一再生成 OOF）

| ケース                     |   標準 ROI | 標準 n_bets | skip_rate | n_exec_not_selected | 積極 n_bets |
| -------------------------- | ---------: | ----------: | --------: | ------------------: | ----------: |
| baseline_default           | **229.5%** |      **30** |     0.996 |                3334 |        3366 |
| **firm_bounded_only**      |     **0%** |       **0** |   **1.0** |            **2077** |    **2077** |
| + zone                     |         0% |           0 |       1.0 |                2077 |        2077 |
| + race_type                |         0% |           0 |       1.0 |                2077 |        2077 |
| + ¼ Kelly（= COMBO-87106） |         0% |           0 |       1.0 |                2077 |        2077 |

artifact: `artifacts/monitoring/_work_combo_overlay_ablation/*_bt.json`

**判定**: **firm_bounded ベースへ切替えた時点**で標準 preset が 0 件。以降の overlay 3 件は **数値不変**。

---

## 4. 総合判定

| 仮説                                  | 結果                                |
| ------------------------------------- | ----------------------------------- |
| materialize / OOF 列                  | **否定**（P2 後 baseline 回復済み） |
| zone / race / Kelly overlay           | **否定**（firm_bounded 単体で再現） |
| **firm_bounded + 標準 greedy 非適合** | **主因 ✅**                         |
| コード退行                            | **否定 ❌**                         |

round 4 歴史値（222.6% · 16 件）は **凍結 OOF + 当時 baseline 791 件**の組合せであり、再生成 OOF（baseline 30 件）では **再現期待しない**。

---

## 5. 推奨アクション

| 優先 | アクション                                                                                                                  | 種別     |
| ---- | --------------------------------------------------------------------------------------------------------------------------- | -------- |
| P4   | 月次観測の **比較軸見直し** — baseline を firm_bounded 単体に揃える、または COMBO 側指標を **積極 preset** に拡張するか合議 | 観測設計 |
| P5   | firm_bounded × 標準 preset の **選抜パラメータ調整**（開発 Shadow のみ · 本番 TOML 禁止）                                   | 研究     |
| —    | round 6 **REVIEW_REQUIRED 維持**（現行定義では妥当）                                                                        | 観測     |

**本番 TOML 自動反映: 禁止**

---

## 6. 更新履歴

| 日付       | 内容        |
| ---------- | ----------- |
| 2026-06-20 | 初版 — 完走 |
