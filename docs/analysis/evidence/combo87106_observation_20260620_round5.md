# COMBO-87106 開発 Shadow — 継続観察記録 — 2026-06-20

- generated_at: `2026-06-20T13:01:02.569712+00:00`
- observation_round: **5**(前回: round 4)
- 親 evidence: [`combo87106_shadow_deepening_20260609.md`](./combo87106_shadow_deepening_20260609.md)
- 前回: [`combo87106_observation_20260613.md`](./combo87106_observation_20260613.md)

## 要点

- **目的**: 有望な買い方設定が偶然でないか **round 5** で再確認する。
- **結論**: **REVIEW_REQUIRED** — 回収率 U1 参照 ±5pp 以内: **False**。
- **本番 TOML 変更**: **なし**
- **OOF 前提**: T6-B promoted OOF **2026-06-20 再生成** — [再生成記録](./t6b_oof_regeneration_combo_round5_20260620.md) · [乖離調査](./combo87106_round4_round5_divergence_investigation_20260620.md)

---

## 1. 実行内容

| 項目            | コマンド / 正本                                                                               |
| --------------- | --------------------------------------------------------------------------------------------- |
| COMBO BT 再実行 | `phase_p1_unreflected_impl_closure._run_combo_bt` — COMBO-87106 のみ(eval 窓 · L1 は U1 同一) |
| COMBO BT JSON   | `artifacts/monitoring/p1_unreflected_impl_closure_runs/combo87106_combo_bt.json`              |
| Shadow overlay  | `configs/portfolio/budget_profile_5000_180000_shadow_combo_firm_zone_race_kelly.toml`         |
| コード状態      | **post v41 起票 · DSR/PBSR · odds_at_decision 配線後**                                        |

---

## 2. COMBO-87106 再現(pro_quint 標準 preset)

| 指標                    |      U1 参照 | 今回 round 5 |         差分 |
| ----------------------- | -----------: | -----------: | -----------: |
| 標準 preset 回収率(ROI) |   **222.6%** |     **0.0%** | **-222.6pp** |
| baseline 比             | **+101.3pp** |   **+0.0pp** |            — |
| baseline 標準 ROI       |            — |     **0.0%** |            — |

**判定: FAIL** — U1 参照 ±5pp 以内。

---

## 3. 観察所見

| 項目      | 状態                               |
| --------- | ---------------------------------- |
| 回収率    | **0.0%**                           |
| 購入母数  | **WARN** — pro_quint 標準 **0 件** |
| 本番 TOML | **変更なし**                       |

---

## 4. 総合判定

| 項目      | 判定                                  |
| --------- | ------------------------------------- |
| 再現性    | **FAIL**                              |
| 母数      | **WARN**                              |
| **推奨**  | **REVIEW_REQUIRED**(開発 Shadow のみ) |
| 本番 TOML | **変更なし**                          |

---

JSON 正本: `artifacts/monitoring/combo87106_observation_20260620_round5.json`
