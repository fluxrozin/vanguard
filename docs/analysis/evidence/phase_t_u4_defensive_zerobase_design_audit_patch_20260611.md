# Phase T U4 — 守備ゼロベース設計 監査パッチ

## 要点

- **目的**: 採用論理と JSON 正本を監査に耐える形へ補完する。
- **結論**: status = **adopted**（採用維持 · 論理適正化）
- **採用候補**: def_s2_wide_exclude

## 1. 採用理由（監査修正版）

> def_s2_wide_exclude は、標準のホールドアウト悪化局面で低露出を維持しつつ黒字化し、最大DDと最悪月損失を改善したため、常用選別系 defensive として採用する。ただし、悪局面退避先としては focus / c1 系が上回る可能性があるため、サーキットブレーカー設計では focus + budget cap および c1 系深退避を比較対象に残す。

- 月次赤字**回数**は標準と同数（4回）で改善していない。
- 改善したのは**赤字の深さ**・**最悪月損失**・**最大DD**・**総露出に対する黒字維持**である。
- 候補生成窓では標準より DD が深い可能性があり、守備の頑健性主張は控えめとする。

## 2. ホールドアウト基準ベースライン (production_pipeline)

| プリセット        | 期間    | 会計                |     ROI% |  純利益 |  Max DD | 月次赤字回数 | worst month      |
| ----------------- | ------- | ------------------- | -------: | ------: | ------: | -----------: | ---------------- |
| 標準              | holdout | production_pipeline |  68.0779 | -118910 | -1.1867 |            4 | 2025-10 (-60300) |
| 集中              | holdout | production_pipeline | 104.7583 |   25400 | -0.3118 |            2 | 2026-02 (-43740) |
| ワイド除外+EV厳格 | holdout | production_pipeline | 105.3939 |    8080 | -0.3504 |            4 | 2026-01 (-26000) |

## 3. 劣化コピー判定（監査修正版）

`def_s2_wide_exclude` は Jaccard 0.39917127071823205 で完全同型ではない。一方で買い目・レースは標準の部分集合に近く（ticket subset 0.993127147766323、race subset 1.0）、構造的には標準の縮小・選別型である。非相関な独立退避先ではなく、**低露出の選別系 defensive** として扱う。

## 4. x2 と s2 の一致検証

- `x2_equals_s2`: **True**
- `x2_identity_reason`: capital_layer_noop
- `x2_action`: drop_as_duplicate

## 5. c1 資金レイヤ分析

- 主因: `per_race_budget_cap_reduced_stakes`
- 予算50% cap は賭け金半減だけでなく、MILP が低優先レース・買い目を落とす場合がある。主因: per_race_budget_cap_reduced_stakes

## 6. 悪局面条件付き評価（ホールドアウト窓のみ）

| 候補                 | 同時沈没率 | 軽減率 | 条件付きROI(守備) | 条件付き利益(守備) | 投下比 | 1円損失率(守備) |
| -------------------- | ---------: | -----: | ----------------: | -----------------: | -----: | --------------: |
| def_s2_wide_exclude  |     39.56% | 60.44% |           56.7147 |             -63110 | 0.3976 |        0.432853 |
| def_c1_half_budget   |     16.48% | 83.52% |          198.5069 |              28370 | 0.0785 |       —（黒字） |
| def_c2_kelly_quarter |     45.05% | 54.95% |           57.1832 |             -65210 | 0.4153 |        0.428168 |
| standard             |     100.0% |   0.0% |           45.0095 |            -201650 |    1.0 |        0.549905 |
| focus (参考)         |          — |      — |           84.8695 |             -37690 |      — |        0.151305 |

- 悪局面では `focus` の条件付き損益が `def_s2` を上回る可能性がある。
- `c1` 系は低参戦だが深退避候補として評価を残す。

## 7. サーキットブレーカーへ渡す候補（3系統）

- **常用守備**: def_s2_wide_exclude
- **深退避**: def_c1_half_budget
- **比較必須**: focus + budget cap

## 8. 本評価サマリ (final_verdict)

| 候補                 | 窓      | final_verdict                          | shrinkage_pass | Jaccard |
| -------------------- | ------- | -------------------------------------- | -------------- | ------: |
| def_s1_ev_strict     | holdout | reject                                 | False          |  0.2942 |
| def_s2_wide_exclude  | holdout | adopted                                | True           |  0.3992 |
| def_s3_ultra_sparse  | holdout | reject                                 | False          |  0.2859 |
| def_s4_hit_stable    | holdout | backup_not_promoted                    | True           |  0.4227 |
| def_s5_greedy_tight  | holdout | reject                                 | False          |  0.2749 |
| def_c1_half_budget   | holdout | defer_to_circuit_breaker_deep_fallback | False          |  0.1812 |
| def_c2_kelly_quarter | holdout | backup_not_promoted                    | True           |  0.4627 |
| def_x1_s1_c1         | holdout | reject                                 | False          |  0.0263 |
| def_x2_s2_c2         | holdout | drop_as_duplicate                      | True           |  0.3992 |

## 9. 再実行

```bash
uv run task analysis:run-phase-t-u4-defensive-audit-patch
```

JSON 正本: `artifacts/monitoring/phase_t_u4_defensive_zerobase_design_audit_patch_20260611.json`

旧版（参考）: `uv run task analysis:run-phase-t-u4-defensive-zerobase-design`
