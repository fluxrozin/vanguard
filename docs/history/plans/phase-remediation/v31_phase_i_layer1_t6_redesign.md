# Phase I: Layer1 t6 モデル再設計

Status: **I0–I5 完了 · Phase I クローズ (2026-06-03) · Phase N へ分岐 (AUD-15/AUD-20)**  
Related: [`v35_phase_n_strategy_layer_remediation.md`](../phase-remediation/v35_phase_n_strategy_layer_remediation.md) · [`v31_phase_g_t6_native_evaluation.md`](../phase-remediation/v31_phase_g_t6_native_evaluation.md) · [`standard_v31_t6_native_failure_analysis_20260603.md`](../../../analysis/evidence/standard_v31_t6_native_failure_analysis_20260603.md) · [`v31_phase_j3_bet_type_native_ev.md`](../phase-remediation/v31_phase_j3_bet_type_native_ev.md)

**2026-06-03**: G2-full で §10.1 は PASS だが D6 ROI ゲート未達。主因は Layer1 t6 モデル劣化と判定し、I1–I5 を完走した。**I5 後 D6 ROI 87.9% でゲート NG** → Phase N へ分岐 · Phase I **クローズ**。

## 前提 (Phase H 確定)

| 層               | 判定                              |
| ---------------- | --------------------------------- |
| 主因             | Layer1 t6 モデル劣化              |
| 副因             | odds drift、券種構成 (ワイド偏重) |
| D6 gate/selector | いきなり触らない                  |
| D6_t6 再設計     | **保留**                          |

正本: [`standard_v31_t6_native_failure_analysis_20260603.md`](../../../analysis/evidence/standard_v31_t6_native_failure_analysis_20260603.md)

## 禁止 (継続)

- D6_t6 gate 再チューニング
- EV 帯閾値再探索
- 券種調整 (ワイド除外等)
- adoption / freeze / shadow run / 本番投入

## 工程

| ID  | 内容                               | 状態              | 成果物                                                                                                                                                                                                                                                                             |
| --- | ---------------------------------- | ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| I0  | Phase H 前提で D6_t6 保留          | ✅                | 本計画                                                                                                                                                                                                                                                                             |
| I1  | Layer1 診断 (legacy vs t6)         | ✅ **2026-06-03** | [`layer1_t6_model_diagnostic_20260603.md`](../../../analysis/evidence/layer1_t6_model_diagnostic_20260603.md) · `layer1_t6_model_diagnostic.py`                                                                                                                                    |
| I1b | I1 派生比較                        | ✅ **2026-06-03** | [`layer1_t6_i1b_comparison_20260603.md`](../../../analysis/evidence/layer1_t6_i1b_comparison_20260603.md)                                                                                                                                                                          |
| I2  | t6 market 特徴量再設計             | ✅ **2026-06-03** | `layer1_t6_market_features.py` · [`layer1_t6_i2_multi_20260603.md`](../../../analysis/evidence/layer1_t6_i2_multi_20260603.md) · [`layer1_t6_i2_i2_1_vs_i2_0_20260603.md`](../../../analysis/evidence/layer1_t6_i2_i2_1_vs_i2_0_20260603.md) · `artifacts/baseline_t6_native/i2_*` |
| I3  | calibration 工程                   | ✅ **2026-06-03** | `layer1_t6_calibration.py` · [`layer1_t6_i3_calibration_20260603.md`](../../../analysis/evidence/layer1_t6_i3_calibration_20260603.md) · [`layer1_t6_i3b_calibration_20260603.md`](../../../analysis/evidence/layer1_t6_i3b_calibration_20260603.md)                               |
| I4  | odds drift 補正分析                | ✅ **2026-06-03** | `layer1_t6_odds_drift.py` · [`layer1_t6_i4_odds_drift_ev_rescale_20260603.md`](../../../analysis/evidence/layer1_t6_i4_odds_drift_ev_rescale_20260603.md) · `artifacts/baseline_t6_native/i4_ev_rescale/`                                                                          |
| I5  | 再設計 Layer1 OOF → 4 preset 再 BT | ✅ **2026-06-03** | [`layer1_t6_i5_preset_backtest_20260603.md`](../../../analysis/evidence/layer1_t6_i5_preset_backtest_20260603.md) · `layer1_t6_i5_preset_backtest.py` · D6 ROI **87.9%** (G2 +19.1pt) · **ゲート NG**                                                                              |

### I5 結果（2026-06-03 完走）

| 項目     | 結果                                                                                                              |
| -------- | ----------------------------------------------------------------------------------------------------------------- |
| evidence | [`layer1_t6_i5_preset_backtest_20260603.md`](../../../analysis/evidence/layer1_t6_i5_preset_backtest_20260603.md) |
| D6 ROI   | **87.9%**（G2 +19.1pt · **ゲート NG**）                                                                           |
| 次工程   | Phase N（N0–N4）— E5 再開不可                                                                                     |

## I1 診断観点

- legacy (G1-short OOF) vs t6 Layer1 (G2-full OOF) の pred_proba / calibration
- WF feature importance (t6 eval 窓)
- odds / popularity 系の寄与・分布
- 人気帯・オッズ帯別精度
- 窓別 TopK / NDCG 劣化

## I2 再設計候補特徴量

- `log_odds_t6`, `implied_prob_t6`, `popularity_t6`
- `odds_rank_ratio_t6`, `field_relative_implied_prob_t6`
- `t6_market_entropy`, `t6_favorite_gap`, `t6_top3_prob_share`
- `t6_odds_rank_vs_model_rank`, `ability_vs_market_t6`

## I3 calibration パイプライン (目標)

```text
raw pred_proba → race-wise calibration → odds-band calibration → EV calibration → strategy BT
```

## I4 odds drift

- settlement/t6 中央値 1.27 (Phase H)
- t6 → settlement 回帰・帯 migration 補正の可否を分析

## 次工程（Phase N へ移行 · 2026-06-03 確定）

Phase I は I5 完走で**クローズ**。D6 ゲート NG のため **Phase N（戦略層 remediation）** へ分岐する。

1. **N0** ✅ — I5 合議 · Phase I クローズ: [`layer1_t6_n0_consensus_20260603.md`](../../../analysis/evidence/layer1_t6_n0_consensus_20260603.md)
2. **N1–N4** ✅ — funnel → basket overlay → 統合 BT → D6 再判定 **NG 確定**: [`v35_phase_n_strategy_layer_remediation.md`](../phase-remediation/v35_phase_n_strategy_layer_remediation.md) · [`layer1_t6_n4_gate_decision_20260603.md`](../../../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md)
3. Phase E **E5**（t6-native adoption）は **`not_approved`** — 再開不可。
4. 券種別 EV 診断（J3→M）は並行完走済み。**Phase M 日次 shadow 継続** · 本番採用禁止。
