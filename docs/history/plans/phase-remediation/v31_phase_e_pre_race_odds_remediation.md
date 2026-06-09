# Phase E: pre-race odds remediation

Status: **t6-native 経路 E0–E4 完了 · E5 再開不可 (Phase N NG クローズ) · legacy E1-short は未成立のまま**  
Related: [`v31_phase_f_t6_history_remediation.md`](../phase-remediation/v31_phase_f_t6_history_remediation.md) · [`v31_phase_g_t6_native_evaluation.md`](../phase-remediation/v31_phase_g_t6_native_evaluation.md) · [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md) · [`v35_phase_n_strategy_layer_remediation.md`](../phase-remediation/v35_phase_n_strategy_layer_remediation.md) · [`standard_v31_design_audit_20260602.md`](../../../analysis/evidence/standard_v31_design_audit_20260602.md) (legacy NG 正本) · [`standard_v31_design_audit_t6_native_g2_20260603.md`](../../../analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md) (t6-native §10.1 PASS) · [`v31_production_mapping_task.md`](../phase-remediation/v31_production_mapping_task.md)

**2026-06-03 経緯**:

1. legacy 2 窓（2023–2024）での公式 E1-short は **t6 履歴不足のため未成立** → Phase F Branch B へ（変更なし）。
2. t6-native 窓（Phase F→G）で **E1b-full（E1c）完走** · **E3/E4（parity + §10.1）PASS** — 正本 [`standard_v31_design_audit_t6_native_g2_20260603.md`](../../../analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md)。
3. **D6 ROI ゲートは G2-full で未達** → Phase I（Layer1 再設計）→ Phase N（N0–N4）→ **N4 NG クローズ**。E5（t6-native adoption）は **再開不可** — [`layer1_t6_n4_gate_decision_20260603.md`](../../../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md)。

---

## 背景

§10.1 設計監査で **オッズ時刻 NG** が確定した。v3.1 D6/D3 の本番写像 parity は通過しているが、
購入判断が `race_entries.odds` (確定寄り) に依存していたため、現行 ROI は採用根拠として凍結不可である。

---

## 方針

| 項目                | 判定                                                    |
| ------------------- | ------------------------------------------------------- |
| 追加チューニング    | **禁止**                                                |
| D6/D3 採用判断      | **保留**                                                |
| freeze / shadow run | **禁止**                                                |
| 次工程              | t6 pre-race odds による OOF 再凍結 → 全面再 BT → 再監査 |

---

## E0 — odds データ契約

| 列名                     | 用途                                           |
| ------------------------ | ---------------------------------------------- |
| `pre_race_odds_t6`       | 購入判断・EV・低オッズ除外・ERI                |
| `pre_race_popularity_t6` | t6 オッズ由来のレース内人気                    |
| `settlement_odds`        | 決済参照用（払戻は win_payout / place_payout） |
| `odds`                   | **購入判断経路では使用禁止**                   |

実装: `src/vanguard/analysis/oof_odds_contract.py`

BT ローダー: `performance_dashboard_preset_backtest_milp._load_oof_predictions` が t6 列を自動検出。

---

## E1 — OOF baseline t6 再凍結

### 分岐

| ケース                                            | 対応                                                  |
| ------------------------------------------------- | ----------------------------------------------------- |
| odds/popularity が Layer1 特徴量に **含まれない** | 既存 pred_proba 維持 + 購入判断 odds のみ t6 差し替え |
| odds/popularity が Layer1 特徴量に **含まれる**   | **特徴量生成 + OOF 予測を再生成**（安全側の前提）     |

現行 baseline (v55/v52) は `include_odds=true` のため、**後者を前提**とする。

### 手順

#### 経路と判定の分離

| 経路     | 内容                                                  | 判定上の扱い                              |
| -------- | ----------------------------------------------------- | ----------------------------------------- |
| E1-short | 既存 pred_proba 維持 + 購入判断 odds のみ t6 差し替え | **暫定評価**（購入判断 odds remediation） |
| E1b-full | Layer1 OOF を t6 odds / popularity で再生成           | **本判定用**                              |
| E2/E4    | t6 BT + parity + 再監査                               | short / full を別々に出す                 |

**E1-short だけで §10.1 完全通過としない。** pred_proba が legacy odds / popularity を特徴量に含む可能性があるため、
Layer1 OOF 再生成 (E1b-full) まで `adoption_assessment` 更新不可。

#### 短期経路 (E1-short) — DB 接続後

```bash
uv run task analysis:freeze-oof-baseline-t6
```

出力: `artifacts/baseline_t6/oof_predictions_*.csv`

#### 理想経路 (E1b-full)

- `model.use_pre_race_odds_t6_for_layer1 = true`（`profitability_runner.ModelConfig`）
- walk-forward 再実行 → `baseline_freezer` で t6 契約列付き OOF を凍結

---

## E2 — BT 全面再実行 (E1-short)

```bash
uv run task analysis:run-phase-e-t6-batch
```

バッチ先頭で **t6 OOF 契約検証** を実行し、NG なら fail-fast する。

成果物:

| ファイル                                                           | 内容                                |
| ------------------------------------------------------------------ | ----------------------------------- |
| `artifacts/monitoring/phase_e_t6_oof_compliance_20260602.json`     | t6 OOF 契約検証 + **odds 参照宣言** |
| `artifacts/monitoring/layer1_feature_manifest_audit_20260602.json` | Layer1 odds/popularity 特徴量監査   |
| `docs/analysis/evidence/layer1_feature_manifest_audit_20260602.md` | 上記 MD                             |
| `artifacts/monitoring/phase_e_t6_diff_report_20260602.json`        | legacy vs t6-short 差分             |
| `docs/analysis/evidence/phase_e_t6_diff_report_20260602.md`        | 差分 MD                             |
| `artifacts/monitoring/standard_v3_unified_quad_t6_20260602.json`   | standard / v3 / v3.1 D3/D6          |
| `artifacts/monitoring/v31_production_parity_d6_t6_20260602.json`   | D6 parity                           |
| `artifacts/monitoring/v31_production_parity_d3_t6_20260602.json`   | D3 parity                           |
| `artifacts/monitoring/standard_v31_design_audit_t6_20260602.json`  | §10.1 再監査 (conditional_pass)     |
| `docs/analysis/evidence/standard_v31_design_audit_t6_20260602.md`  | 再監査 MD                           |

**旧 NG 正本 (`standard_v31_design_audit_20260602.md`) は上書きしない。**

### 実行後の確認順

1. t6 OOF に legacy `odds` 列がない
2. `_purchase_odds` = `pre_race_odds_t6`
3. settlement は `settlement_odds` / payout のみ
4. v3.1 フィルタが pre_race 側のみ参照
5. D6/D3 parity
6. ROI / 購入率 / 窓別

### t6 contract mode

- `pre_race_odds_t6` 欠損候補は購入不可
- legacy odds への自動 fallback **禁止**

---

## E3/E4 — parity 再確認 / §10.1 再監査

`run-phase-e-t6-batch` に含まれる。再監査は `--odds-contract t6 --remediation-path e1_short` で
odds 時刻 pass・future_info conditional_pass・overall conditional_pass とする。

---

## E5 — adoption_assessment 更新

**t6-native 系列の §10.1 PASS 後**に `standard_v3_adoption_assessment_*.md` へ追記する。

| 系列                | E5 状態    | 備考                                                                                                                                                                                   |
| ------------------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| legacy 2 窓         | **対象外** | E1-short 未成立のため                                                                                                                                                                  |
| t6-native (G2-full) | **不可**   | §10.1 PASS · D6 ROI 87.86% **ゲート NG** — Phase N4 **`not_approved`** — [`layer1_t6_n4_gate_decision_20260603.md`](../../../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md) |

Phase I5 完走・Phase N4 NG 確定により **E5 再開不可**。正本は [`standard_v3_adoption_assessment_20260602.md`](../../../analysis/evidence/standard_v3_adoption_assessment_20260602.md)（legacy 前提）のまま。

---

## D6 再評価ゲート (t6 後)

| 指標         | 最低条件          | 理想           |
| ------------ | ----------------- | -------------- |
| ROI          | 100% 以上         | 105% 以上      |
| 純利益       | プラス            | +3 万円以上    |
| 購入率       | 5% 以上           | 8〜15%         |
| 両窓 ROI     | 片窓大崩れなし    | 両窓 100% 以上 |
| Max DD       | v3 より悪化しない | 旧 D6 に近い   |
| 月次プラス率 | 40% 以上          | 50% 前後       |

D6 が t6 で ROI 100% 未満 → v3.1 は条件付き Go から研究候補へ差し戻し。

---

## 実装タスク

| ID  | 内容                                           | legacy 2 窓            | t6-native 窓 (F→G) | 正本                                                                                                                                  |
| --- | ---------------------------------------------- | ---------------------- | ------------------ | ------------------------------------------------------------------------------------------------------------------------------------- |
| E0  | odds データ契約モジュール + BT ローダー        | ✅                     | ✅                 | `oof_odds_contract.py`                                                                                                                |
| E1a | t6 OOF 再凍結 CLI (legacy pred + t6 merge)     | ✅ CLI                 | ✅ G1-short        | `analysis:freeze-oof-baseline-t6` · `...-t6-native-g1`                                                                                |
| E1b | Layer1 WF 用 `use_pre_race_odds_t6_for_layer1` | ✅                     | ✅                 | `ModelConfig`                                                                                                                         |
| E1c | Layer1 OOF 再生成 + 凍結 (E1b-full)            | ⏳ 履歴不足            | ✅ **2026-06-03**  | `analysis:freeze-oof-baseline-t6-native-g2` · `artifacts/baseline_t6_native/full/`                                                    |
| E2  | unified quad + parity + audit batch            | ✅ CLI                 | ✅ G1/G2 batch     | `analysis:run-phase-e-t6-batch` · `...-g2-batch`                                                                                      |
| E3  | parity 再確認                                  | ⏳                     | ✅                 | `v31_production_parity_d6_t6_native_g2_*.json`                                                                                        |
| E4  | §10.1 再監査                                   | conditional (20260602) | ✅ **PASS**        | [`standard_v31_design_audit_t6_native_g2_20260603.md`](../../../analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md) |
| E5  | adoption 更新                                  | 禁止                   | **不可**           | Phase N4 NG · `e5_reopen=not_approved`                                                                                                |

**次工程**: E5 は **クローズ**。v31 本番採用は別レーン（P0/Doctrine · selector/preset 上位再設計）— [`v35_phase_n_strategy_layer_remediation.md`](../phase-remediation/v35_phase_n_strategy_layer_remediation.md)。
