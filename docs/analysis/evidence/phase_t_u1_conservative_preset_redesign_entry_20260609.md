# Phase T U1 — 保守プリセット再設計への移行記録

## 要点

- **この文書の目的**: U0 の三モデル比較結果と、保守プリセット不調の原因・次フェーズ方針を証跡として固定する。
- **読者が取る判断**: Layer1（予測モデル）の追加実験はいったん止め、保守プリセットの再設計（L3-L4）に進む。
- **いま関係あること**: v2c は確率品質の基準として維持、v2e は標準・積極・勝負向けの研究候補として記録、次は `min_odds_wide` 等の ablation を実施する。

---

## 1. エグゼクティブサマリー

Phase T U0 の三モデル比較により、Layer1モデル品質は L1-1 / v2c baseline / v2e baseline でほぼ横並びであることが確認された。

v2c baseline は ECE が最良であり、確率品質の基準モデルとして引き続き有力である。

一方、v2e baseline は標準・積極・勝負プリセットで最良ROIを示したため、標準型・高期待値型に強い研究L1候補として記録する。

ただし、保守プリセットは三モデルすべてで92%前後のROIに沈み、モデルを変えても改善しなかった。

したがって、保守不調はLayer1モデル問題ではなく、L3-L4のプリセット設計問題と判断する。

次フェーズは `conservative_preset_redesign` とする。

---

## 2. 三モデル比較の正本情報

正本比較の識別子と母集団を以下に記録する。

| 項目                       | 値                                                     |
| -------------------------- | ------------------------------------------------------ |
| experiment_id              | `phase_t_u0_three_model_full_comparison_202501_202602` |
| evaluation_set             | `full_202501_202602`                                   |
| period                     | 2025-01-01 〜 2026-02-28                               |
| race_count                 | 4013                                                   |
| horse_count                | 55446                                                  |
| race_id_alignment_verified | true                                                   |

モデル指標と5プリセットROIは同一 race_id 集合で計算済みである。

以前問題になっていた「モデル指標528レース、ROI4013レース」という評価母集団不整合は、今回の正本比較では解消済みである。

`overlap_legacy_eval`（528 レース）は参考値であり、採否判断の正本ではない。

### 参照成果物

| 種別                 | パス                                                                                                                                                                |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 比較 evidence        | [`phase_t_u0_three_model_full_comparison_202501_202602.md`](phase_t_u0_three_model_full_comparison_202501_202602.md)                                                |
| 比較 JSON            | `artifacts/monitoring/phase_t_u0_three_model_full_comparison_202501_202602.json`                                                                                    |
| PRO 五束超長レビュー | [`pro_preset_quint_backtest_review_phase_t_u0_three_model_202501_202602.md`](../../review/pro_preset_quint_backtest_review_phase_t_u0_three_model_202501_202602.md) |

---

## 3. 比較対象モデル

三モデルの識別情報を以下に記録する。

| ラベル       | candidate_id                                                                                | feature_set     | 校正                | 備考                               |
| ------------ | ------------------------------------------------------------------------------------------- | --------------- | ------------------- | ---------------------------------- |
| L1-1         | `t5_ft_pure_core_u0_snapshot_extended_top2_calibrated_v2c`                                  | FT-T-PURE-CORE  | v2c_fold_wise_platt | 現行モデル                         |
| v2c baseline | `t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c`                           | FT-T-PURE-EXT-A | v2c_fold_wise_platt | 確率品質の基準候補                 |
| v2e baseline | `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_u0_snapshot_extended_top2_calibrated_v2c` | FT-T-PURE-EXT-A | v2c_fold_wise_platt | 標準型・高期待値型に強い研究L1候補 |

注意事項:

- v2e popularity_band 校正は採用しない。
- odds_trajectory_features_t30 は採用しない。
- 今回の v2e baseline は、追加校正ではなく show/top3 系の baseline として扱う。

---

## 4. モデル指標の読み取り

正本 `full_202501_202602`（4013 レース）のモデル層指標を以下に記録する。

| モデル       |    AUC | LogLoss |  Brier |    ECE |   Top1 |   Top2 |   Top3 |
| ------------ | -----: | ------: | -----: | -----: | -----: | -----: | -----: |
| L1-1         | 0.8499 |  0.2067 | 0.0581 | 0.0136 | 33.57% | 54.92% | 68.75% |
| v2c baseline | 0.8498 |  0.2067 | 0.0581 | 0.0134 | 33.59% | 54.82% | 68.63% |
| v2e baseline | 0.8498 |  0.2069 | 0.0582 | 0.0137 | 33.57% | 54.92% | 68.65% |

### 解釈

AUC、LogLoss、Brier、Top1/Top2/Top3 は三モデルでほぼ横並びであり、Layer1モデル品質に大きな差はない。

v2c baseline は ECE が 0.0134 と最良であり、確率校正品質の観点では最も無難である。

ただし、モデル指標の差は非常に小さく、Layer1モデルをさらに細かく改修しても投資対効果は低い。

したがって、Layer1モデル追加実験は一旦停止し、L3-L4のプリセット設計に移る。

---

## 5. 5プリセット性能の読み取り

正本での回収率(ROI)比較を以下に記録する。100%未満は元本を下回る。

| モデル       |    標準 |   保守 |   分散 |    積極 |    勝負 |
| ------------ | ------: | -----: | -----: | ------: | ------: |
| L1-1         | 156.30% | 92.31% | 98.32% | 102.54% | 134.26% |
| v2c baseline | 149.99% | 92.12% | 99.83% | 102.05% | 138.89% |
| v2e baseline | 172.16% | 91.98% | 96.26% | 104.44% | 141.89% |

### 解釈

v2e baseline は標準・積極・勝負で最良ROIを示した。特に標準ROI 172.16%、勝負ROI 141.89% は強い。

一方、v2e baseline は保守・分散では弱く、全プリセット共通の本線モデルとしては採用しない。

v2c baseline はECE最良、分散ROI最良であり、確率品質の基準モデルとして引き続き有用である。

L1-1 は現行モデルとして安定しており、保守ではわずかに最良だが、保守自体が92.31%で水面下のため決定的優位ではない。

---

## 6. 保守プリセットの問題整理

保守プリセットのサマリーを以下に記録する。

| モデル       | 保守ROI | 購入率 | 平均点数 | 月次+率 | 最大DD | 最大連敗 |
| ------------ | ------: | -----: | -------: | ------: | -----: | -------: |
| L1-1         |  92.31% | 61.20% |     1.00 |  35.71% |  -0.46 |       13 |
| v2c baseline |  92.12% | 61.48% |     1.00 |  35.71% |  -0.48 |       14 |
| v2e baseline |  91.98% | 60.35% |     1.00 |  35.71% |  -0.48 |       13 |

### 判断

保守ROIは三モデルすべてで92%前後に沈んでおり、購入率も60%超でほぼ同型である。

したがって、保守不調はLayer1モデル問題ではなく、L3-L4の保守プリセット設計問題と判断する。

---

## 7. 保守不調の構造仮説

保守プリセットは、低オッズのワイドを大量購入している。特に ≤3.0倍帯に購入が集中しており、この領域のROIが90%台前半に沈んでいる。

1番人気の勝率が人気帯別校正で過大推定されているため、1番人気を含むワイド候補のEV（期待値）が膨らんでいる可能性がある。

その結果、EV 1.25以上のフィルタを通過しているにもかかわらず、実際のROIは91%台に沈んでいる。

これは、EV閾値が低すぎるという単純問題ではなく、低オッズワイドに対するEV計算・EV発火条件が歪んでいる可能性を示す。

### 保守 オッズ帯別 ROI（購入群）

| オッズ帯 | L1-1 ROI | v2c ROI | v2e ROI | L1-1 n | v2c n | v2e n |
| -------- | -------: | ------: | ------: | -----: | ----: | ----: |
| 〜3.0    |    90.6% |   92.4% |   92.8% |   2206 |  2197 |  2177 |
| 3.0〜5.0 |   108.4% |  105.2% |   93.0% |    163 |   176 |   158 |
| 10〜20   |   107.1% |   69.4% |   74.4% |     85 |    91 |    85 |
| 5.0〜10  |     0.0% |    0.0% |    0.0% |      2 |     3 |     2 |

### 保守 EV帯別 ROI（購入群）

| EV帯      | L1-1 ROI | v2c ROI | v2e ROI | L1-1 n | v2c n | v2e n |
| --------- | -------: | ------: | ------: | -----: | ----: | ----: |
| 1.10-1.25 |   100.2% |   99.5% |   90.8% |    167 |   165 |   157 |
| 1.25以上  |    91.6% |   91.5% |   92.1% |   2289 |  2302 |  2265 |

### 重要な解釈

EV 1.25以上の購入群が 91%台で水面下であるため、EV閾値を単純に上げるだけでは解決しない可能性が高い。

膨らんだEVに対して閾値を上げても、誤って膨らんだ低オッズワイドが残る可能性がある。

したがって、次の再設計では、EV閾値そのものよりも、低オッズワイド・1番人気含みワイド・ワイドEV計算補正を重点的に検証する。

---

## 8. 標準プリセットの注意点

標準プリセットは三モデルで 149.99%〜172.16% と大きく変動している。

モデル指標がほぼ横並びであるにもかかわらず、標準ROIが22pp程度開いていることから、標準プリセットは pred_proba のわずかな差を大きく増幅する設計になっている可能性がある。

今後のプリセット再設計では、ROI最大化だけではなく、モデル差分に対する安定性、月次安定性、最大DD、最大連敗、bootstrap耐性も評価基準に含める。

---

## 9. Layer1モデル改善レーンの扱い

v2e popularity_band 校正は、ECEと低確率ビンを改善したが、保守ROIを悪化させたため不採用である。参照: [`phase_t_t5_v2e_low_prob_calibration_ablation_20260609.md`](phase_t_t5_v2e_low_prob_calibration_ablation_20260609.md)

odds_trajectory_features_t30 は、99%程度のカバレッジで正常に配線されたが、ECE非改善・標準ROI悪化により不採用である。参照: [`phase_t_t6_odds_trajectory_features_t30_ablation_20260609.md`](phase_t_t6_odds_trajectory_features_t30_ablation_20260609.md)

三モデル比較でもLayer1品質がほぼ横並びであるため、現時点ではLayer1モデル追加実験への投資対効果は低い。参照: [`l1_model_improvement_lane_summary_20260609.md`](l1_model_improvement_lane_summary_20260609.md)

今後はLayer1を大きく変えるのではなく、既存モデル出力をどう使うか、すなわちL3-L4のプリセット設計を優先する。

---

## 10. 次フェーズ：conservative_preset_redesign

```text
next_phase: conservative_preset_redesign
```

### 初期方針

保守プリセットの目的を「低期待値ワイドの大量購入」ではなく、「低ボラティリティかつ期待値のある少数購入」に再定義する。

購入率60%超は高すぎる可能性があるため、購入率を15〜40%程度まで下げる案も含めて検証する。

第一候補は、ワイドの最低オッズ下限を設ける ablation である。

例: `min_odds_wide = 2.5 / 3.0 / 3.5 / 4.0`

第二候補は、1番人気を含むワイド候補または低オッズワイドに対するEV補正である。

例: `favorite_included_wide_ev_penalty = 0.90 / 0.85 / 0.80`

例: `low_odds_wide_ev_penalty = 0.90 / 0.85 / 0.80`

---

## 11. 次に実施すべき ablation 候補

### A. conservative_min_odds_wide_ablation

目的: 低オッズワイド集中が保守ROIを毀損している仮説を検証する。

候補:

```text
min_odds_wide = 2.5
min_odds_wide = 3.0
min_odds_wide = 3.5
min_odds_wide = 4.0
```

評価指標:

```text
保守ROI
購入率
購入レース数
月次プラス率
最大DD
最大連敗
オッズ帯別ROI
EV帯別ROI
スキップ候補ROI
標準・分散・積極・勝負への副作用
```

### B. conservative_favorite_wide_ev_penalty_ablation

目的: 1番人気の過大推定により、1番人気を含むワイド候補のEVが膨らんでいる仮説を検証する。

候補:

```text
favorite_included_wide_ev_penalty = 0.95
favorite_included_wide_ev_penalty = 0.90
favorite_included_wide_ev_penalty = 0.85
favorite_included_wide_ev_penalty = 0.80
```

評価指標:

```text
保守ROI
購入率
購入レース数
月次プラス率
最大DD
最大連敗
1番人気含みワイドのROI
非1番人気ワイドのROI
EV帯別ROI
スキップ候補ROI
```

### C. conservative_low_odds_wide_ev_penalty_ablation

目的: 低オッズワイドのEV過大評価を、買い目削除ではなくEV補正で抑制できるか検証する。

候補:

```text
if bet_type == wide and odds <= 3.0:
    adjusted_ev = raw_ev * penalty

penalty = 0.95 / 0.90 / 0.85 / 0.80
```

評価指標:

```text
保守ROI
購入率
購入レース数
月次プラス率
最大DD
最大連敗
低オッズ帯ROI
EV帯別ROI
スキップ候補ROI
```

---

## 12. 採用判定基準

保守プリセット再設計の採用基準を以下に記録する。

### 最低条件

```text
保守ROIが100%以上
または、少なくとも現行比 +5pp 以上改善
購入率が現行60%超から明確に低下
最大DDが悪化しない
月次プラス率が改善または非悪化
標準・積極・勝負プリセットへの副作用がない
```

### 理想条件

```text
保守ROI 105%以上
購入率 15〜40%
月次プラス率 50%以上
最大DD 現行以下
低オッズ帯への過剰集中が解消
EV 1.25以上帯の実ROIが100%以上に改善
```

### 注意

```text
ROIだけで採用しない。
購入率を下げた結果、サンプルが小さくなりすぎていないか確認する。
月次安定性、最大DD、最大連敗、スキップ候補ROIも合わせて見る。
```

---

## 13. 最終判断

```yaml
decision:
  l1_model_lane: pause_additional_model_experiments
  l1_primary_reference: v2c_baseline_for_calibration_quality
  l1_research_candidate: v2e_baseline_for_standard_aggressive_gamble
  conservative_issue_owner: L3_L4_preset_design
  next_phase: conservative_preset_redesign
```

補足:

- v2c を軸に進めるが、Layer1モデル追加実験はいったん停止する。
- `maintain_v2c_primary: false` は U0 比較 JSON の recommendation 文脈（v2e 標準型研究候補）であり、v2c の確率品質基準としての位置づけと矛盾しない。

---

## 14. 品質ゲート

| 項目                                  | 状態                                                                     |
| ------------------------------------- | ------------------------------------------------------------------------ |
| 数値と U0 正本の一致                  | 本書の表は `phase_t_u0_three_model_full_comparison_202501_202602` と一致 |
| v2e popularity_band 採用記述          | 不採用として明記                                                         |
| odds_trajectory_features_t30 採用記述 | 不採用として明記                                                         |
| 保守不調の原因帰属                    | Layer1 ではなく L3-L4 プリセット設計                                     |

---

## 15. 再現・更新

```bash
# U0 比較の再生成（本記録の数値正本）
uv run task analysis:run-phase-t-u0-three-model-full-comparison -- --mode report
```

- 本記録 JSON: `artifacts/monitoring/phase_t_u1_conservative_preset_redesign_entry_20260609.json`
- 生成日: 2026-06-09
