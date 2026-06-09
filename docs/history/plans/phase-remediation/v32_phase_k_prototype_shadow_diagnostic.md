# v32 Phase K: prototype shadow diagnostics

Status: **K0.0〜K0.3 完了 · K0.4 結論固定済み**  
Related: [`v31_phase_j3_bet_type_native_ev.md`](../phase-remediation/v31_phase_j3_bet_type_native_ev.md) · [`t6_native_ev_prototype_basket_diagnostic_20260603.md`](../../../analysis/evidence/t6_native_ev_prototype_basket_diagnostic_20260603.md)

---

## 1. 背景

- Phase J3 完了: 共通 edge score 撤退 → 券種別 deepdive → prototype basket 横断比較まで完了
- J3.5 shadow 候補: `P1_wide_core_topk:top3`, `P4_combined_conservative`（**本番候補ではない**）
- J3 中は gate / 券種構成 / 実購入ロジック変更を Non-goal とした
- Phase K から **候補 basket の shadow 評価**（再現性・外れ値耐性・期間安定性）

---

## 2. 目的

P1 / P4 が既存 baseline に対して、ROI · 安定性 · 外れ値耐性 · レース分散 · 資金消化の面で次段階に進める改善を持つか **shadow 集計で確認**する。

---

## 3. Non-goals

- gate 閾値変更
- 券種構成確定
- 実購入ロジック変更
- adoption / freeze / 本番 shadow run 投入
- P1/P4 の即採用

---

## 4. 比較候補

| ID                       | 内容                                   | 目的                       |
| ------------------------ | -------------------------------------- | -------------------------- |
| K0_baseline              | 現行 J2/J3 baseline（全券種）          | 比較基準                   |
| K0_non_win_baseline      | win 除外 baseline                      | P4 比較基準                |
| K1_wide_core_top3        | wide core + top3/race                  | ワイド補助券種検証（本線） |
| K2_combined_conservative | wide top3 + quin fav+fav + exacta top1 | 保守 basket 検証           |
| K3_sensitivity           | wide top1 / top5、P4 variants          | 感度分析                   |

---

## 5. 合格条件

| 判定                  | 条件                                                     |
| --------------------- | -------------------------------------------------------- |
| ROI 改善              | baseline より一貫して改善                                |
| top hit 除外          | top3 除外後も大崩れしない                                |
| race-level            | race_mean_recovery_rate と ticket ROI の乖離が過大でない |
| n/race                | tickets_per_race が過剰でない                            |
| window 別             | 期間別に極端な偏りがない                                 |
| bet-type contribution | P4 内で wide だけが支配していない                        |
| 最終判定              | candidate_for_shadow_run / monitor_only / reject         |

---

## 6. 実装ステップ

| ID   | 内容                                         | 状態 |
| ---- | -------------------------------------------- | ---- |
| K0.0 | 本計画書起票                                 | ✅   |
| K0.1 | P1/P4 shadow diagnostic 実装                 | ✅   |
| K0.2 | window 別 · race-level · payout contribution | ✅   |
| K0.3 | P1/P4 sensitivity 診断                       | ✅   |
| K0.4 | Phase K 結論固定                             | ✅   |

---

## 7. 成果物

| 種別     | パス                                                                          |
| -------- | ----------------------------------------------------------------------------- |
| JSON     | `artifacts/monitoring/t6_native_ev_prototype_shadow_diagnostic_20260603.json` |
| Markdown | `docs/analysis/evidence/t6_native_ev_prototype_shadow_diagnostic_20260603.md` |
| 実装     | `src/vanguard/analysis/t6_native_ev_prototype_shadow_diagnostic.py`           |
| バッチ   | `scripts/run_phase_k_prototype_shadow_diagnostic_batch.py`                    |
| task     | `uv run task analysis:run-phase-k-prototype-shadow-diagnostic-batch`          |

---

## 8. 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種構成の確定変更
- 実購入ロジック変更
- adoption / freeze / 本番 shadow run / 本番投入

---

## 9. K0.4 結論（凍結 · 2026-06-03）

Phase K 判定は **verdict 閾値を変更せず** 以下で凍結する。`candidate_for_shadow_run` は **本番採用 (adoption) ではなく**、Phase L 本番 shadow run 設計へ進める候補を意味する。

### Phase K conclusion

- `K1_wide_core_top3` は `candidate_for_shadow_run`
- `K2_combined_conservative` は `candidate_for_shadow_run`
- `K3_wide_core_top1` は ROI 高いが coverage 薄のため sensitivity 扱い
- `K0_baseline` は `monitor_only`
- ROI は依然 100% 未満のため adoption 不可
- 次工程は **Phase L: production-like shadow run design**（実購入ロジック変更ではない）

### verdict 閾値ポリシー

| ケース                                          | 対応                       |
| ----------------------------------------------- | -------------------------- |
| 判定ロジックが明らかに逆                        | 修正する                   |
| 指標名・意味が曖昧                              | 修正する                   |
| K1/K2 を通したいから閾値を緩める                | **やらない**               |
| ROI 100% 未満なので全部 reject                  | **やらない**               |
| `candidate_for_shadow_run` が adoption に見える | 文言を補強する（実施済み） |

### 次フェーズ

→ [`v33_phase_l_shadow_run_design.md`](../phase-remediation/v33_phase_l_shadow_run_design.md)

---
