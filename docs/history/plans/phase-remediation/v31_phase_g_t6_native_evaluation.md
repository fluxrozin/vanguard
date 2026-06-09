# Phase G: t6-native OOF evaluation

Status: **G1-short 完了 · G2-full 完走 (2026-06-03) · D6 ROI ゲート未達 · §10.1 PASS → Phase I**  
Related: [`v31_phase_f_t6_history_remediation.md`](../phase-remediation/v31_phase_f_t6_history_remediation.md) · [`v31_phase_e_pre_race_odds_remediation.md`](../phase-remediation/v31_phase_e_pre_race_odds_remediation.md) · [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md)

**2026-06-03 確定**:

- G1-short: D6 ROI **87.0%**（暫定ゲート未達）→ G2-full へ進行。
- G2-full: Layer1 t6 WF 再生成 + batch **完走**。
- §10.1 設計監査: **PASS** — [`standard_v31_design_audit_t6_native_g2_20260603.md`](../../../analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md)。
- D6 本判定ゲート: **未達** — [`standard_v31_t6_native_failure_analysis_20260603.md`](../../../analysis/evidence/standard_v31_t6_native_failure_analysis_20260603.md) → **Phase I** へ。

---

## 背景

| 項目                                    | 判定                                                                               |
| --------------------------------------- | ---------------------------------------------------------------------------------- |
| Branch A: 2023-07 以降 true t6 backfill | **不可** (`odds_anomaly.snapshots.t6` / `odds_win_history` は 2025-01-05 以降のみ) |
| race_entries.odds からの疑似 t6 復元    | **禁止継続**                                                                       |
| legacy 2 窓 BT との同列比較             | **禁止**                                                                           |
| adoption / freeze / shadow run          | **G2-full 通過まで禁止**                                                           |

---

## t6-native v1 評価窓（仮固定）

| 窓            | 期間                     | 役割                              |
| ------------- | ------------------------ | --------------------------------- |
| `source`      | 2025-01-05 〜 2026-05-31 | t6 データ存在期間                 |
| `warmup`      | 2025-01-05 〜 2025-06-30 | 学習 seed / warm-up（G2-full 用） |
| `eval_2025H2` | 2025-07-01 〜 2025-12-31 | 評価窓 1                          |
| `eval_2026H1` | 2026-01-01 〜 2026-05-31 | 評価窓 2                          |

実装: `src/vanguard/analysis/t6_native_window.py`

評価窓は t6 カバレッジ >= 95% を fail-fast 検証する。warmup は計測のみ。

---

## G1-short — conditional evaluation

**位置づけ**: legacy `pred_proba` + `pre_race_odds_t6` 購入判断。D6 暫定ゲート確認用。**採用確定不可**。

| 項目          | 内容                                                             |
| ------------- | ---------------------------------------------------------------- |
| mode          | `short`                                                          |
| pred_proba    | legacy OOF (v55/v52 baseline + extended predictions で gap fill) |
| purchase odds | `pre_race_odds_t6`                                               |
| 比較対象      | standard / v3 / D3 / D6 **同一窓**                               |

### pred_proba ソース (G1-short)

1. `artifacts/baseline/oof_predictions_2023_2024.csv`
2. `artifacts/baseline/oof_predictions_2024_2025.csv` (〜2025-02-23)
3. `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260601-184216/predictions.csv` (〜2026-05-31)

extended 区間は G1-short の interim 措置である。manifest に記録する。

### 出力

| 成果物          | パス                                                                       |
| --------------- | -------------------------------------------------------------------------- |
| OOF eval_2025H2 | `artifacts/baseline_t6_native/short/oof_predictions_eval_2025H2.csv`       |
| OOF eval_2026H1 | `artifacts/baseline_t6_native/short/oof_predictions_eval_2026H1.csv`       |
| manifest        | `artifacts/baseline_t6_native/short/baseline_t6_native_short_metrics.json` |
| 窓定義          | `artifacts/monitoring/t6_native_window_definition_20260603.json`           |
| unified quad    | `artifacts/monitoring/standard_v3_unified_quad_t6_native_g1_20260603.json` |
| compliance      | `artifacts/monitoring/phase_g_t6_native_g1_compliance_20260603.json`       |
| D6 gate         | `artifacts/monitoring/phase_g_t6_native_g1_d6_gate_20260603.json`          |

### 実行

```bash
uv run task analysis:freeze-oof-baseline-t6-native-g1
uv run task analysis:run-phase-g-t6-native-g1-batch
```

### D6 暫定ゲート (G1-short)

| 指標       | 閾値              |
| ---------- | ----------------- |
| compliance | pass              |
| ROI        | >= 100%           |
| 購入率     | >= 5%             |
| 窓別 ROI   | 片窓 90% 未満なし |
| Max DD     | v3 以下           |

G1-short 通過でも **adoption 更新不可**。G2-full へ進む条件のみ。

---

## G1-short 実行結果 (2026-06-03)

| preset   |       ROI | 購入率 |
| -------- | --------: | -----: |
| standard |     74.7% |  35.9% |
| v3       |     82.5% |  32.5% |
| D3       |     80.2% |   9.3% |
| D6       | **87.0%** |  27.3% |

D6 暫定ゲート: **未達** (ROI / 窓別)。G2-full へ進行。

---

## G2-full — Layer1 t6 WF 再生成 (本判定)

| 項目           | 内容                                             |
| -------------- | ------------------------------------------------ |
| mode           | `full`                                           |
| Layer1         | `use_pre_race_odds_t6_for_layer1=true`           |
| WF 設定        | v52 系パラメータ固定 (再チューニング禁止)        |
| eval_2025H2 WF | train 2025-01-05〜06-30 / test 2025-07-01〜12-31 |
| eval_2026H1 WF | train 2025-01-05〜12-31 / test 2026-01-01〜05-31 |

### 実行

```bash
uv run task analysis:freeze-oof-baseline-t6-native-g2
uv run task analysis:run-phase-g-t6-native-g2-batch
```

`--force-wf-rerun` で Layer1 WF を強制再実行可能。

### 出力

| 成果物          | パス                                                                            |
| --------------- | ------------------------------------------------------------------------------- |
| OOF (full)      | `artifacts/baseline_t6_native/full/oof_predictions_*.csv`                       |
| manifest        | `artifacts/baseline_t6_native/full/baseline_t6_native_full_metrics.json`        |
| Layer1 manifest | `artifacts/monitoring/layer1_feature_manifest_audit_t6_native_g2_20260603.json` |
| unified quad    | `artifacts/monitoring/standard_v3_unified_quad_t6_native_g2_20260603.json`      |
| compliance      | `artifacts/monitoring/phase_g_t6_native_g2_compliance_20260603.json`            |
| D6 gate         | `artifacts/monitoring/phase_g_t6_native_g2_d6_gate_20260603.json`               |
| 設計監査        | `docs/analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md`     |

### D6 本判定ゲート (G2-full)

| 指標        | 閾値                   |
| ----------- | ---------------------- |
| compliance  | pass                   |
| future_info | pass                   |
| ROI         | >= 100% (理想 >= 105%) |
| 購入率      | >= 5%                  |
| 窓別 ROI    | 片窓 90% 未満なし      |
| Max DD      | v3 以下                |

**G2-full 通過** → t6-native full 条件付き候補 (legacy adoption とは別系列)。  
**G2-full 未達** → t6-native 前提の再探索 (分解分析後) — **2026-06-03 確定: D6 ROI 未達 · §10.1 は PASS**。

G2-full **D6 ROI ゲート通過まで** freeze / shadow run / 本番投入判断は行わない。  
§10.1 PASS 後も **Phase J3→M の shadow 診断**は research レーンとして実施済み（adoption ではない）。

---

## G2-full 実行結果 (2026-06-03)

| 項目           | 判定     | 正本                                                                                                                                  |
| -------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| compliance     | pass     | `phase_g_t6_native_g2_compliance_20260603.json`                                                                                       |
| §10.1 設計監査 | **pass** | [`standard_v31_design_audit_t6_native_g2_20260603.md`](../../../analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md) |
| D6 ROI ゲート  | **未達** | `phase_g_t6_native_g2_d6_gate_20260603.json` · failure_analysis                                                                       |
| 次工程         | Phase I  | [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md)                                         |

---

## 禁止事項

- 2025-01〜02 interim 成績で採用判断
- race_entries.odds から t6 疑似復元
- D6 のみ新窓評価
- G1-short のみで adoption 更新
- full OOF なしで freeze / shadow run
- t6-native BT 前の D6 再チューニング

---

## 実装マップ

| モジュール                                    | 役割                                  |
| --------------------------------------------- | ------------------------------------- |
| `t6_native_window.py`                         | 窓定義・カバレッジ・race/runner count |
| `oof_baseline_t6_native.py`                   | G1-short / G2-full OOF 凍結           |
| `t6_native_evaluation.py`                     | compliance ラッパ・D6 gate            |
| `scripts/freeze_oof_baseline_t6_native_g1.py` | G1 freeze CLI                         |
| `scripts/run_phase_g_t6_native_g1_batch.py`   | G1 バッチ                             |
| `scripts/freeze_oof_baseline_t6_native_g2.py` | G2 Layer1 WF + freeze CLI             |
| `scripts/run_phase_g_t6_native_g2_batch.py`   | G2 バッチ                             |

---

## 最短ルート

```
t6-native window 定義                    ✅
  → G1-short 同一窓 BT (4 preset)        ✅
  → D6 暫定ゲート確認                    ❌ (87.0%)
  → G2-full Layer1 OOF 再生成            ✅
  → §10.1 full 再監査                    ✅ PASS
  → D6 本判定ゲート                      ❌
  → Phase I (Layer1 再設計)              I0–I4 ✅ · I5 ⏳
  → adoption 更新可否判断                E5 部分
```
