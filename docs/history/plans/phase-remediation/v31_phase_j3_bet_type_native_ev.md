# v31 Phase J3: bet-type native EV score diagnostics

Status: **J2.1 完了 · J3.0 完了 · J3.1 完了 · J3.2 完了 · J3.3 完了 · J3.4 完了 · J3.5 完了**  
Related: [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md) · [`t6_native_ev_bet_type_diagnostic_20260603.md`](../../../analysis/evidence/t6_native_ev_bet_type_diagnostic_20260603.md)

---

## 1. 背景

- Phase J2 で **全券種共通 `edge_ratio_raw` の decile 単調性が NG** と確定した
- 推奨分岐: `layer1_ev_score_back_to_drawing_board` — 共通 edge score 撤退、券種別 native EV score へ分岐
- J2.1 で top funnel の **選別ラベル表示バグ**（`excluded_beats_remaining` を OK/NG 逆表示）を修正済み
- top30 funnel（remaining 83.0% > excluded 80.2%）は厳選プロトタイプ候補として読めるが、decile 単調性 NG の大前提は不変

正本: `docs/analysis/evidence/t6_native_ev_bet_type_diagnostic_20260603.md`

---

## 2. 目的

- **win / wide / exacta / quinella** ごとに EV score 候補を生成する
- score ごとに **decile 単調性 · top funnel · bottom decile 異常** を診断する
- **購入ロジック変更前**に、券種別に使える score 候補を絞る
- J3.5 完了後に初めて D6_t6 / gate / 券種構成変更を検討する

---

## 3. Non-goals

- **D6_t6** の再学習・特徴量変更はしない
- **gate** 閾値は変更しない
- **券種構成**の採用・除外はまだ決定しない（ワイド降格は診断結論のみ）
- **実購入ロジック**は変更しない
- adoption / freeze / shadow run / 本番投入

---

## 4. 券種別の診断観点

| 券種   | 重点                                                                             |
| ------ | -------------------------------------------------------------------------------- |
| 単勝   | model vs market 乖離、bottom decile 異常 ROI（J2: 129.3%）                       |
| ワイド | 構造別制約、候補数支配、保険券種化（core / insurance / experimental / disabled） |
| 馬単   | 順序非対称、formation、1着/2着分離（A→B ≠ B→A）                                  |
| 馬連   | joint top2、人気歪み、ワイドとの役割分離                                         |

---

## 5. 実装ステップ

| ID       | 内容                                   | 状態 |
| -------- | -------------------------------------- | ---- |
| J2.1     | funnel 選別ラベル修正                  | ✅   |
| **J3.0** | score 候補生成 + 診断フレームワーク    | ✅   |
| **J3.1** | 単勝専用 EV score 深掘り (D1 構造分解) | ✅   |
| **J3.2** | ワイド構造制約つき EV score 深掘り     | ✅   |
| **J3.3** | 馬単 ordered EV score 深掘り           | ✅   |
| **J3.4** | 馬連 joint EV score 深掘り             | ✅   |
| **J3.5** | 券種別 prototype basket 横断診断       | ✅   |

### J3.0 完了条件

- bet_type ごとの score 候補を生成できる
- score ごとに decile ROI / hit / n を出せる
- score ごとに top10/20/30/50 funnel を出せる
- bottom decile 異常 ROI を検出できる
- JSON と Markdown の証跡を出力できる
- J2 証跡生成と形式互換（artifact 構造・命名規則）を保つ

---

## 6. Score 候補レジストリ（J3.0 正本）

### A. 単勝

- `win_ev_gap`, `win_ev_ratio`, `win_logit_gap`, `win_rank_gap`
- `win_favorite_overbet_penalty_score`, `win_longshot_distortion_score`

### B. ワイド

- `wide_joint_place_prob`, `wide_market_implied_pair_prob`, `wide_ev_gap`, `wide_ev_ratio`
- `wide_structure_adjusted_ev`, `wide_fav_mid_only_score`, `wide_no_long_long_score`, `wide_odds_band_score`

構造 tier（診断ラベル）:

| tier         | 構造             |
| ------------ | ---------------- |
| core         | fav+mid, mid+mid |
| insurance    | fav+fav          |
| experimental | fav+long         |
| disabled     | long+long        |

### C. 馬単

- `exacta_first_prob`, `exacta_second_prob`, `exacta_ordered_joint_prob`, `exacta_market_pair_prob`
- `exacta_ordered_ev_gap`, `exacta_ordered_ev_ratio`, `exacta_reverse_penalty`
- `exacta_favorite_head_score`, `exacta_upset_head_score`, `exacta_formation_score`

### D. 馬連

- `quinella_joint_top2_prob`, `quinella_market_pair_prob`, `quinella_ev_gap`, `quinella_ev_ratio`
- `quinella_rank_spread_score`, `quinella_popularity_mismatch_score`

---

## 7. 合格条件（J3 全体）

| 判定          | 条件                                          |
| ------------- | --------------------------------------------- |
| decile 単調性 | 逆転 0〜2 程度                                |
| top30 funnel  | remaining ROI > excluded ROI                  |
| bottom decile | 異常 ROI（>100% または top 超え）の有無を明示 |
| ワイド        | 候補数支配の有無を明示                        |
| 最終          | 券種別に「採用候補 / 保留 / 棄却」を出す      |

---

## 8. 成果物

| 種別     | パス                                                                               |
| -------- | ---------------------------------------------------------------------------------- |
| JSON     | `artifacts/monitoring/t6_native_ev_bet_type_native_score_diagnostic_YYYYMMDD.json` |
| Markdown | `docs/analysis/evidence/t6_native_ev_bet_type_native_score_diagnostic_YYYYMMDD.md` |
| 実装     | `src/vanguard/analysis/t6_native_ev_bet_type_native_score.py`                      |
| バッチ   | `scripts/run_phase_j3_native_score_batch.py`                                       |

### J3.1 成果物

| 種別     | パス                                                                 |
| -------- | -------------------------------------------------------------------- |
| JSON     | `artifacts/monitoring/t6_native_ev_win_score_deepdive_20260603.json` |
| Markdown | `docs/analysis/evidence/t6_native_ev_win_score_deepdive_20260603.md` |
| 実装     | `src/vanguard/analysis/t6_native_ev_win_score_deepdive.py`           |
| バッチ   | `scripts/run_phase_j3_1_win_score_deepdive_batch.py`                 |
| task     | `uv run task analysis:run-phase-j3-1-win-score-deepdive-batch`       |

J3.1 完了判定: D1 高 ROI の odds/人気/model×market 偏り · 外れ値除去 ROI · score 方向性 · 次工程 recommendation を説明できること（gate/購入ロジック変更は対象外）。

### J3.2 成果物

| 種別     | パス                                                                  |
| -------- | --------------------------------------------------------------------- |
| JSON     | `artifacts/monitoring/t6_native_ev_wide_score_deepdive_20260603.json` |
| Markdown | `docs/analysis/evidence/t6_native_ev_wide_score_deepdive_20260603.md` |
| 実装     | `src/vanguard/analysis/t6_native_ev_wide_score_deepdive.py`           |
| バッチ   | `scripts/run_phase_j3_2_wide_score_deepdive_batch.py`                 |
| task     | `uv run task analysis:run-phase-j3-2-wide-score-deepdive-batch`       |

J3.2 完了判定: structure/tier 別 ticket+r race ROI · top-k per race · 候補数支配 · tier verdict を説明できること。

### J3.3 成果物

| 種別     | パス                                                                    |
| -------- | ----------------------------------------------------------------------- |
| JSON     | `artifacts/monitoring/t6_native_ev_exacta_score_deepdive_20260603.json` |
| Markdown | `docs/analysis/evidence/t6_native_ev_exacta_score_deepdive_20260603.md` |
| 実装     | `src/vanguard/analysis/t6_native_ev_exacta_score_deepdive.py`           |
| バッチ   | `scripts/run_phase_j3_3_exacta_score_deepdive_batch.py`                 |
| task     | `uv run task analysis:run-phase-j3-3-exacta-score-deepdive-batch`       |

J3.3 完了判定: ordered EV / formation / reverse gap / top-k / payout の構造勝ち筋有無と exacta verdict を説明できること。

### J3.4 成果物

| 種別     | パス                                                                      |
| -------- | ------------------------------------------------------------------------- |
| JSON     | `artifacts/monitoring/t6_native_ev_quinella_score_deepdive_20260603.json` |
| Markdown | `docs/analysis/evidence/t6_native_ev_quinella_score_deepdive_20260603.md` |
| 実装     | `src/vanguard/analysis/t6_native_ev_quinella_score_deepdive.py`           |
| バッチ   | `scripts/run_phase_j3_4_quinella_score_deepdive_batch.py`                 |
| task     | `uv run task analysis:run-phase-j3-4-quinella-score-deepdive-batch`       |

J3.4 完了判定: joint score / pair structure / wide overlap / top-k / payout と quinella verdict を説明できること。

### J3.5 成果物

| 種別     | パス                                                                          |
| -------- | ----------------------------------------------------------------------------- |
| JSON     | `artifacts/monitoring/t6_native_ev_prototype_basket_diagnostic_20260603.json` |
| Markdown | `docs/analysis/evidence/t6_native_ev_prototype_basket_diagnostic_20260603.md` |
| 実装     | `src/vanguard/analysis/t6_native_ev_prototype_basket_diagnostic.py`           |
| バッチ   | `scripts/run_phase_j3_5_prototype_basket_diagnostic_batch.py`                 |
| task     | `uv run task analysis:run-phase-j3-5-prototype-basket-diagnostic-batch`       |

J3.5 完了判定: P0〜P4 prototype の横断比較 · shadow 候補 · 棄却候補 · 券種別 verdict 整理。

---

## 10. Phase J3 最終結論

Status: **Phase J3 完了** — 次フェーズ: [`v32_phase_k_prototype_shadow_diagnostic.md`](../phase-remediation/v32_phase_k_prototype_shadow_diagnostic.md)

### 券種別 verdict

| 券種     | verdict                               |
| -------- | ------------------------------------- |
| win      | `monitor_only`                        |
| wide     | `keep_candidate_with_topk_constraint` |
| exacta   | `hold_with_constraints`               |
| quinella | `hold_due_to_sparse_sample`           |

### shadow 診断候補（本番採用ではない）

- `P1_wide_core_topk:top3`
- `P4_combined_conservative:wide_top3_quin_favfav_exacta_top1`

### 棄却

- all-wide baseline as EV main (`reject_as_ev_main`)
- win bottom-decile signal as outlier-driven (`reject_outlier_driven`)

### 所見（英語正本メモ）

- all-wide baseline is rejected as EV main
- win bottom signal is rejected as outlier-driven
- exacta has constrained structural hints but is not viable as broad EV main
- quinella has high baseline ROI but sparse sample and weak score selection
- next shadow candidates are P1_wide_core_top3 and P4_combined_conservative
- **no gate / bet composition / purchase logic changes were made in J3**

---

## 9. 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種構成の確定変更
- adoption / freeze / shadow run / 本番投入
