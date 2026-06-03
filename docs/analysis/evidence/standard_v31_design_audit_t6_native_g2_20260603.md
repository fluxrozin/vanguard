# v3.1 設計監査 (指南書 §10.1)

Status: **正本**
Generated: 2026-06-02
関連: [`standard_v3_adoption_assessment_20260602.md`](./standard_v3_adoption_assessment_20260602.md) · [`v31_production_mapping_task.md`](../../work/plan/v31_production_mapping_task.md)

---

## 総合判定

**§10.1 設計監査は条件付き通過。残課題を shadow run 前に解消すること。**

| 項目           | 値                                                             |
| -------------- | -------------------------------------------------------------- |
| overall_status | `conditional_pass`                                             |
| D6 preset      | `standard_v31_balanced`                                        |
| D3 preset      | `standard_v31_strict`                                          |
| parity         | D6/D3 とも通過済み                                             |
| JSON 正本      | `artifacts/monitoring/standard_v31_design_audit_20260602.json` |

---

## 監査対象

| ID  | preset                  | 位置づけ           | parity |
| --- | ----------------------- | ------------------ | ------ |
| D6  | `standard_v31_balanced` | 次期標準候補       | 通過   |
| D3  | `standard_v31_strict`   | 厳選プリセット候補 | 通過   |

---

## 監査項目

### 未来情報監査 (`future_information`)

**判定: 合格**

E1b-full: Layer1 OOF を t6 odds/popularity で再生成済み。pred_proba は pre-race 観測のみから生成された前提。

根拠:

- profitability_runner.ModelConfig.use_pre_race_odds_t6_for_layer1
- src/vanguard/analysis/oof_odds_contract.py

### オッズ取得時刻監査 (`odds_timing`)

**判定: 合格**

t6 契約 OOF を使用。購入判断は pre_race_odds_t6 (odds_anomaly.snapshots.t6) のみ。settlement_odds は決済参照用として分離され、legacy odds 列は含まれない。

根拠:

- src/vanguard/analysis/oof_odds_contract.py — PRE_RACE_ODDS_T6 / SETTLEMENT_ODDS 分離
- artifacts/baseline*t6/oof_predictions*\*.csv
- docs/spec/odds-time-pipeline-design.md §2.1 — 週次・BT 正本 t6

### 取消・除外・返還処理監査 (`cancellation_refund`)

**判定: 条件付き合格**

OOF 母集団は is_cancelled=false かつ exception_cd='0' で、出走取消馬は学習・評価母集団から除外される。決済は win_payout/place_payout + 補助払戻 CSV に限定し、返還を利益として加算する経路は見当たらない。購入後取消・全返還馬券の明示的損益ゼロ処理は未実装。

根拠:

- src/vanguard/analysis/data_loader.py — WHERE is_cancelled=false AND exception_cd='0'
- src/vanguard/analysis/single_race_backtest_settlement.py — payout_rows_from_predictions_race_dataframe / evaluate_prediction_tickets_only
- src/vanguard/repositories/race_repository.py — 取消のみのレースは推論対象外

対応: shadow run 前に、返還・購入後取消を損益ゼロとして分離記録する決済拡張を検討すること。

### 窓別ロバスト性 (D6 · MILP) (`window_robustness_d6`)

**判定: 合格**

D6 MILP 経路: 2023_2024 ROI 103.6% / 2024_2025 ROI 105.5%。両窓で ROI 100% 以上を満たす。ただし本項はオッズ時刻 NG により、現時点の性能信頼には使えない。

根拠:

- artifacts/monitoring/standard_v31_selector_matrix_d6_20260602.json — D6 x MILP by_window
- artifacts/monitoring/v31_production_parity_d6_20260602.json — 合算 parity 通過

### 本番写像 parity (`production_parity`)

**判定: 合格**

D6 (standard_v31_balanced) / D3 (standard_v31_strict) とも experiment ↔ production が完全一致。

根拠:

- artifacts/monitoring/v31_production_parity_d6_20260602.json
- artifacts/monitoring/v31_production_parity_d3_20260602.json
- src/vanguard/analysis/v31_production_pipeline.py

### 見送り・除外理由ログ (`skip_exclusion_logs`)

**判定: 合格**

parity レーン間で skip_reason_signature が完全一致。D6 見送り監査行数: 5492。フィルタ除外 (低オッズ・EV 帯・bet_type_min_eri) と gate/selector 見送りが audit DataFrame に記録される。

根拠:

- src/vanguard/analysis/v31_production_pipeline.py — \_skip_reason_signature / parity_checks
- artifacts/monitoring/v31_production_parity_d6_20260602.json
- artifacts/monitoring/v31_production_parity_d3_20260602.json

### D3 位置づけ (`d3_positioning`)

**判定: 合格**

D3 は standard_v31_strict として厳選プリセット候補。購入率 ~2%・件数少のため標準運用には使わない。

根拠:

- docs/analysis/evidence/standard_v3_adoption_assessment_20260602.md
- src/vanguard/analysis/v31_production_preset.py — standard_v31_strict

---

## 窓別ロバスト性 (MILP · selector matrix 正本)

### D6 (`standard_v31_balanced`)

| 窓        |    ROI | 純利益 (円) | Max DD | 購入率 | 購入レース |
| --------- | -----: | ----------: | -----: | -----: | ---------: |
| 2023_2024 | 103.6% |      20,410 | -56.6% |  10.8% |        234 |
| 2024_2025 | 105.5% |      22,720 | -56.9% |   8.4% |        172 |

### D3 (`standard_v31_strict`) — 参考 (厳選 · 件数少)

| 窓        |    ROI | 純利益 (円) | Max DD | 購入率 | 購入レース |
| --------- | -----: | ----------: | -----: | -----: | ---------: |
| 2023_2024 | 123.3% |      28,370 | -21.2% |   2.3% |         50 |
| 2024_2025 | 157.0% |      42,320 | -12.8% |   1.5% |         30 |

---

## 合格条件との対応

| 監査項目    | 合格条件                                   | 判定         |
| ----------- | ------------------------------------------ | ------------ |
| 未来情報    | 予測・選抜・gate・stake 前段に未来情報なし | 合格         |
| オッズ時刻  | 実運用時に取得可能なオッズのみ             | 合格         |
| 取消・返還  | 返還と払戻を分離、利益過大評価なし         | 条件付き合格 |
| D6 窓別     | 両窓 ROI 100% 以上                         | 合格         |
| D6 本番写像 | parity 完全一致                            | 合格         |
| D3 扱い     | 厳選として明記                             | 合格         |
| ログ        | 見送り・除外理由が監査可能                 | 合格         |

---

## 次工程

1. conditional_pass 項目の remediation を完了する

- §10.1 監査を再実行する
