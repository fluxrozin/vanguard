# COMBO-87106 開発 Shadow — 継続観察記録 — 2026-06-13

- generated_at: `2026-06-20T14:06:09.303356+00:00`
- observation_round: **6**(前回: round 5)
- 親 evidence: [`combo87106_shadow_deepening_20260609.md`](./combo87106_shadow_deepening_20260609.md)
- 前回: [`combo87106_observation_20260620_round5.md`](./combo87106_observation_20260620_round5.md)

## 要点

- **目的**: 有望な買い方設定が偶然でないか **round 6** で再確認する。
- **結論**: **REVIEW_REQUIRED** — 再生成 OOF baseline 比 ±5pp 以内: **False**
  (参照モード: `regenerated_oof_baseline`)。
- **U1 歴史参照**: **222.6%** (判定外 · 差分 **-222.6pp**)。
- **本番 TOML 変更**: **なし**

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

| 指標                    | baseline (同一 OOF) | 今回 round 6 |         差分 |
| ----------------------- | ------------------: | -----------: | -----------: |
| 標準 preset 回収率(ROI) |          **229.5%** |     **0.0%** | **-229.5pp** |
| U1 歴史参照 (判定外)    |          **222.6%** |     **0.0%** | **-222.6pp** |

**判定: FAIL** — 再生成 OOF baseline 比 ±5pp 以内かつ購入 1 件以上。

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

JSON 正本: `artifacts/monitoring/combo87106_observation_20260620_round6.json`
