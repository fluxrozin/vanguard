# v33 Phase L: production-like shadow run design

Status: **L0.4 完了 · Phase L 凍結**  
Related: [`v32_phase_k_prototype_shadow_diagnostic.md`](../phase-remediation/v32_phase_k_prototype_shadow_diagnostic.md) · [`t6_native_ev_prototype_shadow_diagnostic_20260603.md`](../../../analysis/evidence/t6_native_ev_prototype_shadow_diagnostic_20260603.md)

---

## 1. 背景（Phase K K0.4 凍結結論）

Phase K は prototype basket の shadow 診断を完了し、**verdict 閾値は変更せず** 以下を凍結した。

### Phase K conclusion（凍結）

- `K1_wide_core_top3` は `candidate_for_shadow_run`
- `K2_combined_conservative` は `candidate_for_shadow_run`
- `K3_wide_core_top1` は ROI 高いが coverage 薄のため sensitivity 扱い
- `K0_baseline` は `monitor_only`
- ROI は依然 100% 未満のため **adoption 不可**
- 次工程は **本番 shadow run 設計**であり、**実購入ロジック変更ではない**

`candidate_for_shadow_run` の意味: Phase L へ進める診断候補。**本番採用・gate 変更・券種構成確定ではない。**

---

## 2. 目的

K1 / K2 を実購入ロジックに組み込む**前**に、本番に近い制約で shadow 集計し、再現性 · 安定性 · 資金消化 · 券種寄与 · 外れ値耐性を確認する。

Phase K が「historical ticket frame 上の prototype 診断」であるのに対し、Phase L は **production-like 制約下の shadow 集計設計**である。

---

## 3. Non-goals

- 実購入ロジックへの採用はしない
- gate 閾値は変更しない
- 券種構成の本番変更はしない
- stake sizing はまだ最適化しない
- adoption / freeze / production 投入は行わない
- D6_t6 再設計
- Phase K verdict 閾値の後付け調整

---

## 4. shadow run 候補

| ID                              | 内容                                              | 役割                  |
| ------------------------------- | ------------------------------------------------- | --------------------- |
| L0_baseline_shadow              | 現行 J2/J3 baseline（K0 相当）                    | 比較基準              |
| L1_wide_core_top3_shadow        | wide core + top3/race（K1 相当）                  | **比較 (comparator)** |
| L2_combined_conservative_shadow | wide top3 + quin fav+fav + exacta top1（K2 相当） | **本線 (primary)**    |
| L3_sensitivity_wide_top1_top5   | wide top1（K3 top1 相当）                         | 感度分析のみ          |

K1/K2 は Phase K で `candidate_for_shadow_run` 判定済み。L1/L2 はその shadow run 実装版である。

---

## 5. 評価指標（L1/L2 必須）

| 指標                    | 目的                            |
| ----------------------- | ------------------------------- |
| ROI                     | baseline 改善の再現             |
| race_mean_recovery_rate | レース単位での安定性            |
| hit rate                | 的中率                          |
| n_races / n_tickets     | coverage                        |
| tickets_per_race        | 厚みの制御                      |
| stake utilization       | 予算消化率                      |
| max drawdown            | 連敗 · 資金毀損                 |
| rolling ROI             | 期間安定性（window / 週次）     |
| top payout exclusion    | 外れ値依存                      |
| bet-type contribution   | wide / exacta / quinella の偏り |
| skipped opportunity     | 見送った側の仮想利益            |

ROI が 100% 未満のため、**ROI 単体では採用判定しない**。baseline 比改善が window 別に再現するかを重視する。

---

## 6. 合格条件（厳しめ · 採用判定ではない）

| 判定                  | 条件                                                        |
| --------------------- | ----------------------------------------------------------- |
| ROI vs baseline       | L0 比で L1/L2 が一貫改善（window 別も確認）                 |
| race-level 安定       | ticket ROI と race_mean_recovery_rate の乖離が過大でない    |
| coverage              | n_races / tickets_per_race が過剰でない                     |
| stake utilization     | 予算枠に対する消化が異常でない                              |
| drawdown              | max drawdown が baseline より著しく悪化しない               |
| rolling ROI           | 期間別に極端な偏りがない                                    |
| top payout exclusion  | top hit 除外後も大崩れしない                                |
| bet-type contribution | L2 内で wide 単独支配にならない                             |
| skipped opportunity   | 見送り側の仮想利益で candidate が明らかに劣る場合は monitor |
| 最終判定              | L0.3 レビュー後に Phase L 結論凍結（adoption ではない）     |

---

## 7. 実装ステップ

| ID   | 内容                                          | 状態 |
| ---- | --------------------------------------------- | ---- |
| L0.0 | 本計画書起票 · K0.4 背景固定                  | ✅   |
| L0.1 | L1/L2 shadow run 定義 · 評価フレーム実装      | ✅   |
| L0.2 | フル BT shadow design 診断実行 · sanity check | ✅   |
| L0.3 | L1/L2 安定性レビュー                          | ✅   |
| L0.4 | Phase L 結論凍結                              | ✅   |

### L0.2 完了条件（凍結）

- full BT artifact / Markdown が固定されている
- L1/L2 が L0 比で ROI 改善を維持
- L1/L2 の max drawdown が L0 と同等以上
- L2 の bet-type contribution が wide だけに過度集中していない
- skipped opportunity が大きく逆転していない
- rolling ROI に極端な破綻 window がない
- adoption 判定を出していない
- `l02_full_bt.l02_complete` が artifact に記録されている

---

## 8. 成果物

| 種別          | パス                                                                           |
| ------------- | ------------------------------------------------------------------------------ |
| JSON          | `artifacts/monitoring/t6_native_ev_production_shadow_run_design_20260603.json` |
| Markdown      | `docs/analysis/evidence/t6_native_ev_production_shadow_run_design_20260603.md` |
| L0.3 JSON     | `artifacts/monitoring/t6_native_ev_shadow_run_stability_review_20260603.json`  |
| L0.3 Markdown | `docs/analysis/evidence/t6_native_ev_shadow_run_stability_review_20260603.md`  |
| 実装          | `src/vanguard/analysis/t6_native_ev_production_shadow_run_design.py`           |
| L0.3 実装     | `src/vanguard/analysis/t6_native_ev_shadow_run_stability_review.py`            |
| バッチ        | `scripts/run_phase_l_shadow_run_design_batch.py`                               |
| L0.3 バッチ   | `scripts/run_phase_l_shadow_run_stability_review_batch.py`                     |
| task          | `uv run task analysis:run-phase-l-shadow-run-design-batch`                     |
| L0.3 task     | `uv run task analysis:run-phase-l-shadow-run-stability-review-batch`           |
| L0.4 JSON     | `artifacts/monitoring/t6_native_ev_phase_l_conclusion_20260603.json`           |
| L0.4 Markdown | `docs/analysis/evidence/t6_native_ev_phase_l_conclusion_20260603.md`           |
| L0.4 task     | `uv run task analysis:run-phase-l-conclusion-freeze-batch`                     |

---

## 11. Phase L 凍結結論 (L0.4 · 2026-06-03)

`primary_shadow_run_candidate` = 次段階 shadow-run 主候補。**adoption / 本番投入 / gate 変更 / 購入ロジック変更ではない。**

| 位置づけ | scenario                        | frozen verdict                        |
| -------- | ------------------------------- | ------------------------------------- |
| 基準     | L0_baseline_shadow              | monitor_only                          |
| 本線     | L2_combined_conservative_shadow | primary_shadow_run_candidate          |
| 比較     | L1_wide_core_top3_shadow        | keep_as_simple_shadow_baseline        |
| 感度     | L3_wide_core_top1_sensitivity   | sensitivity_only_due_to_thin_coverage |

### L2 を primary とする理由

- L0 比 ROI 改善が L1 と同等以上
- skipped opportunity 差が L1 より良い
- max drawdown は L0 より悪化していない
- worst rolling ROI は L1 以上
- wide 単独支配がない
- exacta outlier 依存も検出されていない

### L1 / L3

- L1: 構造が単純で比較しやすい simple shadow baseline（本線は L2）
- L3: ROI 高いが coverage 薄 · 主候補にしない

### exacta top1 profit share 注記

top1 exacta hit profit share が負値であるため、L2 の改善は馬単の単発高配当ヒットに依存しているとは判定しない。

### L0.4 で変更しないもの

- slice / verdict 閾値 / stake budget / gate / 券種構成 / 実購入ロジック / adoption 判定

### 次工程

shadow-run 実行設計（L2 primary / L1 comparator / L3 sensitivity · 実購入ロジック変更なし）

---

## 9. 再利用

- Phase K: `build_k_scenario_frames`, slice 定義, window / bet-type contribution
- Phase J3.5: prototype slice 構築 · `_race_level_metrics` · `_payout_sensitivity`
- 既存週次 shadow 基盤: `run_weekly_pipeline.py` shadow variant（参考 · stake sizing 最適化は Non-goal）

---

## 10. 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種構成の本番確定変更
- 実購入ロジック変更
- stake sizing 最適化
- adoption / freeze / production 投入
- Phase K verdict 閾値の後付け調整
