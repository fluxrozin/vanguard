# v35 Phase N: 戦略層 remediation（Phase I 完走後）

Status: **Phase N 正式クローズ (2026-06-03) · N0–N4 完走 · E5 再開不可**  
Related: [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md) · [`layer1_t6_i5_consensus_decision_20260603.md`](../../../analysis/evidence/layer1_t6_n0_consensus_20260603.md) · [`v34_phase_m_shadow_run_execution_design.md`](../phase-remediation/v34_phase_m_shadow_run_execution_design.md)

**2026-06-03**: Phase I（I0–I5）完走 → **Phase N（N0–N4）完走 · `phase_n_closed_ng` 確定** · E5 再開不可。N4 で D6 gate 再判定 NG を正式固定（ROI 87.86% · 窓別 min 83.09%）。**次レーンは Phase Q に統合起票**（2026-06-04）— [`v36_phase_q_execution_remediation.md`](../phase-remediation/v36_phase_q_execution_remediation.md)。

---

## Phase N 正式クローズ（確定 · 2026-06-03）

| 項目                    | 値                       |
| ----------------------- | ------------------------ |
| `phase_n_closure`       | `phase_n_closed_ng`      |
| `n4_verdict`            | `d6_gate_recheck_failed` |
| `e5_reopen`             | `not_approved`           |
| `adoption`              | `not_approved`           |
| `production_activation` | `not_approved`           |

正本: [`layer1_t6_n4_gate_decision_20260603.md`](../../../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md)

### N0–N4 verdict 一覧

| Phase | verdict                                 | 意味                               |
| ----- | --------------------------------------- | ---------------------------------- |
| N0    | `consensus_fixed`                       | Phase I 後の分岐合議を固定         |
| N1    | `funnel_inversion_detected`             | funnel 上の問題は残存              |
| N2    | `overlay_insufficient_for_d6_gate`      | L2/P1 overlay は D6 改善に不十分   |
| N3    | `win_focus_signal_found_but_gate_unmet` | win 寄りシグナルはあるが gate 未達 |
| N4    | `d6_gate_recheck_failed`                | E5 再開不可 · Phase N NG クローズ  |

### D6 gate 失敗要因（N4 再判定）

| metric       | 結果   | N4                  |
| ------------ | ------ | ------------------- |
| D6 ROI       | 87.86% | **NG**（100% 未満） |
| 窓別 ROI min | 83.09% | **NG**（90% 未満）  |
| 購入率       | 37.01% | PASS                |
| compliance   | true   | PASS                |
| Max DD vs v3 | PASS   | PASS                |

**主因**: ROI 絶対水準と窓別安定性。win_focus（ROI 100.3% · window min 89.7%）は **sensitivity only**（採用候補ではない）。

### 次レーン（Phase N 外 → **Phase Q に統合 · 2026-06-04**）

| レーン              | 位置づけ                                                                                                                     |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| **Phase Q**         | **執行スタック再校正** — [`v36_phase_q_execution_remediation.md`](../phase-remediation/v36_phase_q_execution_remediation.md) |
| P0 / Doctrine W1    | w23 DB 到達後 · Phase Q と並行                                                                                               |
| 新 selector 設計    | → **Q4**                                                                                                                     |
| preset 再設計       | → **Q4**（pro_preset_quint 正本 BT）                                                                                         |
| Phase M 日次 shadow | L2 定義を変えず運用監査として継続                                                                                            |

---

## 1. 背景（Phase I クローズ）

| 項目                     | 結果                                               |
| ------------------------ | -------------------------------------------------- |
| I5 D6 ROI                | **87.9%**（G2 68.7% から +19.1pt）                 |
| D6 ゲート                | **NG** — ROI 100% 未満 · 窓別 min 83.1%            |
| Layer1 指標              | AUC +0.003 · ECE 改善 · NDCG/Top1 微減             |
| standard preset          | I5 で **-16.0pt** 悪化（calibration が D6 に不適） |
| Phase H 主因仮説         | model → **I1–I5 で対処済み · 効果不足**            |
| 残因（failure analysis） | bet_type · selector · gate · odds_drift            |

正本: [`layer1_t6_i5_preset_backtest_20260603.md`](../../../analysis/evidence/layer1_t6_i5_preset_backtest_20260603.md) · [`standard_v31_t6_native_failure_analysis_20260603.md`](../../../analysis/evidence/standard_v31_t6_native_failure_analysis_20260603.md)

### Phase I で確定したこと

1. t6-native Layer1 の AUC/ECE は I2–I4 + I3b c8 で改善可能だが、**D6 ROI 100% には届かない**
2. calibration は v3/D3/D6 に偏って効き、**standard は悪化**する
3. J3→M の券種別 shadow 診断（L2 primary）は**並行完走済み** — 購入ロジック変更は未実施

### Phase N で解禁するもの（オフライン限定）

| 解禁                     | 条件                                                 |
| ------------------------ | ---------------------------------------------------- |
| D6 funnel counterfactual | I5 凍結 OOF を入力 · 本番 TOML 変更なし              |
| gate / selector 逆転分析 | 閾値グリッド探索は **N1 で 1 回限りの診断** に限定   |
| 券種構成 overlay         | J3/K/L shadow basket（L2 / P1 top3）のオフライン適用 |
| D6 preset 再 BT          | I5 OOF + N2 overlay の組み合わせ                     |

### Phase N で引き続き禁止

- 本番 TOML / portfolio 差替
- adoption / freeze / 本番 shadow run 本番化
- Phase M L2 slice 定義の変更
- Layer1 学習行列への確定オッズ混入
- 実購入ロジック変更（N4 合議 PASS まで）

---

## 2. 目的

I5 凍結 OOF（I2-0 + I3b c8）を固定入力とし、**戦略層の counterfactual** で D6 ROI 100% 到達の可否を診断する。通過時のみ Phase E **E5**（t6-native adoption）再評価へ進む。

---

## 3. 工程

| ID  | 内容                                                         | 状態              | 成果物                                                                                                                                                                  |
| --- | ------------------------------------------------------------ | ----------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| N0  | I5 合議 · Phase I クローズ · Phase N 解禁範囲固定            | ✅ **2026-06-03** | [`layer1_t6_n0_consensus_20260603.md`](../../../analysis/evidence/layer1_t6_n0_consensus_20260603.md) · `layer1_t6_n0_consensus.py`                                     |
| N1  | D6 funnel counterfactual（gate/selector/券種段階の逆転 ROI） | ✅ **2026-06-03** | [`layer1_t6_n1_funnel_counterfactual_20260603.md`](../../../analysis/evidence/layer1_t6_n1_funnel_counterfactual_20260603.md) · `layer1_t6_n1_funnel_counterfactual.py` |
| N2  | I5 OOF + J3/K/L basket overlay オフライン BT                 | ✅ **2026-06-03** | [`layer1_t6_n2_basket_overlay_20260603.md`](../../../analysis/evidence/layer1_t6_n2_basket_overlay_20260603.md) · `layer1_t6_n2_basket_overlay.py`                      |
| N3  | 戦略層統合 4 preset counterfactual 再 BT（I5 + N1/N2 知見）  | ✅ **2026-06-03** | [`layer1_t6_n3_strategy_backtest_20260603.md`](../../../analysis/evidence/layer1_t6_n3_strategy_backtest_20260603.md) · `layer1_t6_n3_strategy_backtest.py`             |
| N4  | D6 ゲート再判定 → E5 可否 · Phase N 正式クローズ             | ✅ **2026-06-03** | [`layer1_t6_n4_gate_decision_20260603.md`](../../../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md) · `layer1_t6_n4_gate_decision.py`                         |

---

## 4. N1 診断観点（funnel counterfactual）

Phase H §8 funnel（G2-full D6）を I5 系列で再現し、各段階の**除外/通過 ROI 逆転**を定量化する。

| 段階                    | Phase H 所見              | N1 で測ること                   |
| ----------------------- | ------------------------- | ------------------------------- |
| after_weak_ev_exclusion | 除外 84.3% > 残存 72.3%   | EV 弱除外の逆転幅               |
| after_gate              | 除外 74.0% > 通過 65.9%   | gate 通過/除外の counterfactual |
| selector_adopted        | 見送り 74.0% > 購入 68.7% | selector 逆転の上限 ROI         |
| bet_type (wide 70%)     | wide ROI 70.0%            | topk / tier 制約 overlay 効果   |

**Non-goal**: 閾値の本番採用 · グリッド最適化の自動探索

---

## 5. N2 overlay 候補（J3/K/L 凍結）

| ID                       | 由来                   | 扱い            |
| ------------------------ | ---------------------- | --------------- |
| L2_combined_conservative | Phase L primary shadow | N2 本線 overlay |
| P1_wide_core_top3        | J3.5 shadow 候補       | N2 比較 overlay |
| D6 baseline funnel       | I5 現行 preset         | N2 基準         |

slice 定義は Phase L `build_l_scenario_frames` を変更しない。

### N2 結果 (2026-06-03)

| scenario                | ticket ROI | vs baseline | 所見                                       |
| ----------------------- | ---------: | ----------: | ------------------------------------------ |
| D6 baseline (purchased) |      87.9% |           — | I5 一致                                    |
| L2 overlay              |      67.8% |     -20.1pt | skipped ROI 99.5% — 利益候補を落としている |
| P1 wide top3            |      69.9% |     -18.0pt | wide 単独では D6 回復不可                  |
| win_only (感度)         |     100.3% |     +12.5pt | 参考のみ · overlap 25%                     |
| win+wide (感度)         |      90.2% |      +2.3pt | 参考のみ                                   |

- **n2_verdict**: `overlay_insufficient_for_d6_gate`
- overlay universe: after_gate 6032 件 · J3 突合 5416 件
- **次**: N4 D6 gate 再判定

### N3 結果 (2026-06-03)

| scenario                        | D6/cf ROI | window min | gate proxy | 所見                          |
| ------------------------------- | --------: | ---------: | ---------- | ----------------------------- |
| current 4 preset (D6)           |     87.9% |      83.1% | False      | I5 基準                       |
| win_focus (感度)                |    100.3% |      89.7% | False      | ROI>=100% だが窓別 90% 未満   |
| win+wide (感度)                 |     90.2% |      78.2% | False      | D6 gate 不足                  |
| preset rebalanced (D6→win+wide) |     90.2% |          — | False      | 4 preset 合算も PASS 候補なし |
| L2/P1                           |         — |          — | —          | N2 固定で本線から除外         |

- **n3_verdict**: `win_focus_signal_found_but_gate_unmet`
- **次レーン**: **Phase Q**（執行スタック再校正）— P0 / Doctrine W1 · selector/preset 上位方針 · Phase M shadow 継続

### N4 結果 (2026-06-03)

| 判定                  | 結果                     |
| --------------------- | ------------------------ |
| n4_verdict            | `d6_gate_recheck_failed` |
| e5_reopen             | `not_approved`           |
| adoption              | `not_approved`           |
| production_activation | `not_approved`           |
| phase_n_closure       | `phase_n_closed_ng`      |

**Phase N 結論**: I5 D6 は adoption gate 未達。N3 counterfactual に valid pass candidate なし。E5 再開不可。

---

## 6. 合格条件（N4 · D6 ゲート）

I5 と同一ゲート（[`t6_native_evaluation.py`](../../src/vanguard/analysis/t6_native_evaluation.py) `evaluate_d6_gates_g2_full`）:

| metric            | minimum           |
| ----------------- | ----------------- |
| compliance_passed | true              |
| D6 ROI (%)        | >= 100            |
| D6 購入率 (%)     | >= 5              |
| D6 窓別 ROI       | 片窓 90% 未満なし |
| D6 Max DD vs v3   | v3 より悪化しない |
| future_info_pass  | pass              |

---

## 7. 成果物

| 種別        | パス                                                                             |
| ----------- | -------------------------------------------------------------------------------- |
| 計画書      | `docs/history/plans/phase-remediation/v35_phase_n_strategy_layer_remediation.md` |
| N0 実装     | `src/vanguard/analysis/layer1_t6_n0_consensus.py`                                |
| N0 バッチ   | `scripts/run_phase_n0_batch.py`                                                  |
| N0 JSON     | `artifacts/monitoring/layer1_t6_n0_consensus_20260603.json`                      |
| N0 evidence | `docs/analysis/evidence/layer1_t6_n0_consensus_20260603.md`                      |
| N1 実装     | `src/vanguard/analysis/layer1_t6_n1_funnel_counterfactual.py`                    |
| N1 バッチ   | `scripts/run_phase_n1_batch.py`                                                  |
| N1 JSON     | `artifacts/monitoring/layer1_t6_n1_funnel_counterfactual_20260603.json`          |
| N1 evidence | `docs/analysis/evidence/layer1_t6_n1_funnel_counterfactual_20260603.md`          |
| N2 実装     | `src/vanguard/analysis/layer1_t6_n2_basket_overlay.py`                           |
| N2 バッチ   | `scripts/run_phase_n2_batch.py`                                                  |
| N2 JSON     | `artifacts/monitoring/layer1_t6_n2_basket_overlay_20260603.json`                 |
| N2 evidence | `docs/analysis/evidence/layer1_t6_n2_basket_overlay_20260603.md`                 |
| N3 実装     | `src/vanguard/analysis/layer1_t6_n3_strategy_backtest.py`                        |
| N3 バッチ   | `scripts/run_phase_n3_batch.py`                                                  |
| N3 JSON     | `artifacts/monitoring/layer1_t6_n3_strategy_backtest_20260603.json`              |
| N3 evidence | `docs/analysis/evidence/layer1_t6_n3_strategy_backtest_20260603.md`              |
| N4 実装     | `src/vanguard/analysis/layer1_t6_n4_gate_decision.py`                            |
| N4 バッチ   | `scripts/run_phase_n4_batch.py`                                                  |
| N4 JSON     | `artifacts/monitoring/layer1_t6_n4_gate_decision_20260603.json`                  |
| N4 evidence | `docs/analysis/evidence/layer1_t6_n4_gate_decision_20260603.md`                  |
| task        | `uv run task analysis:run-phase-n0-batch` … `analysis:run-phase-n4-batch`        |

---

## 8. 工程分岐

```text
Phase I (I0–I5) ── D6 NG ──→ Phase N (N0–N4)
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
              N4 PASS                          N4 NG (2026-06-03)
                    │                               │
            Phase E E5 再開                  Phase N NG クローズ
            (t6-native adoption)             E5 再開不可 · 別レーンへ

Phase M 日次 shadow ── 並行継続（AUD-16）
P0 / Doctrine 層 A ── w23 DB 到達後（AUD-1〜4）
```

---

## 9. 禁止 (継続)

- 本番 TOML / portfolio 差替
- adoption / freeze / 本番 shadow run 本番化
- Phase M L2/L1/L3 slice 定義変更
- Layer1 確定オッズ学習行列への混入
- N4 PASS + 合議前の実購入ロジック変更
