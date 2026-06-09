# v3.1 設計監査 (指南書 §10.1)

Status: **正本**
Generated: 2026-06-02
関連: [`standard_v3_adoption_assessment_20260602.md`](./standard_v3_adoption_assessment_20260602.md) · [`v31_production_mapping_task.md`](../../history/plans/phase-remediation/v31_production_mapping_task.md)

---

## 総合判定

**§10.1 設計監査は未通過。主因はデータ監査 (オッズ時刻)。v3.1 性能評価をリセットし、pre-race オッズで再 BT すること。**

| 項目           | 値                                                             |
| -------------- | -------------------------------------------------------------- |
| overall_status | `fail`                                                         |
| D6 preset      | `standard_v31_balanced`                                        |
| D3 preset      | `standard_v31_strict`                                          |
| parity         | D6/D3 とも通過済み                                             |
| JSON 正本      | `artifacts/monitoring/standard_v31_design_audit_20260602.json` |

### Blockers

- オッズ取得時刻: 確定寄り odds 依存

---

## 監査対象

| ID  | preset                  | 位置づけ           | parity |
| --- | ----------------------- | ------------------ | ------ |
| D6  | `standard_v31_balanced` | 次期標準候補       | 通過   |
| D3  | `standard_v31_strict`   | 厳選プリセット候補 | 通過   |

---

## 監査項目

### 未来情報監査 (`future_information`)

**判定: 条件付き合格**

OOF pred_proba は walk-forward 時系列分割で生成され、win_payout/place_payout は決済段階のみ参照する。ただし Layer1 学習・OOF 行の odds/popularity は data_division='7' 由来であり、pred_proba 生成入力にも確定寄り市場情報が含まれる。

根拠:

- src/vanguard/analysis/model.py — run_walk_forward: test 行を fold 単位で予測、output_cols に odds/popularity/win_payout
- src/vanguard/analysis/data_loader.py — data_division='7' かつ is_cancelled=false で race_entries を抽出
- src/vanguard/analysis/performance_dashboard_preset_backtest_milp.py — win_payout/place_payout は try_settle 経由の決済のみ
- docs/spec/api-and-data-contract.md §7.2 — data_division='7' は成績(月曜)/確定寄り区分

対応: 購入判断前段の odds/popularity を odds_anomaly.snapshots.t6 等の pre-race 観測へ置換し、Layer1 OOF を再生成して pred_proba を更新すること。

### オッズ取得時刻監査 (`odds_timing`)

**判定: 不合格**

v3.1 フィルタ (低オッズ除外・EV 帯除外・ERI) は OOF CSV の odds 列を直接使用する。当該列は baseline freezer 経由で walk-forward predictions の race_entries.odds を引き継ぎ、data_division='7' (= 確定寄り成績区分) 由来である。ヘッダに snapshot 時刻 (t6/t30) はなく、購入前取得可能オッズとの対応が証明できない。

根拠:

- artifacts/baseline/oof*predictions*\*.csv — 列: odds (snapshot メタなし)
- src/vanguard/analysis/baseline_freezer.py — predictions.csv から odds を必須列として凍結
- src/vanguard/analysis/performance_dashboard_preset_backtest_milp.py — \_build_runners_for_race が odds を runner に渡す
- src/vanguard/analysis/standard_v3_ablation.py — excluded_odds_bands / excluded_ev_bands が implied_odds (≒ odds 由来) で判定
- docs/spec/odds-time-pipeline-design.md §2.1 — 週次・BT 正本は t6/odds_t30、確定 data_kbn は購入判断に使わない
- docs/history/archived-logs.md — data_division='7' ベースの確定オッズ export 記録

対応: OOF を odds_anomaly.snapshots.t6 (または本番と同じ pre-race τ) で再構築し、v3.1 BT・parity・selector matrix を全面再実行すること。確定オッズ依存が残る間は v3.1 性能評価をリセットする。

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

parity レーン間で skip_reason_signature が完全一致。D6 見送り監査行数: 7560。フィルタ除外 (低オッズ・EV 帯・bet_type_min_eri) と gate/selector 見送りが audit DataFrame に記録される。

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
| 未来情報    | 予測・選抜・gate・stake 前段に未来情報なし | 条件付き合格 |
| オッズ時刻  | 実運用時に取得可能なオッズのみ             | 不合格       |
| 取消・返還  | 返還と払戻を分離、利益過大評価なし         | 条件付き合格 |
| D6 窓別     | 両窓 ROI 100% 以上                         | 合格         |
| D6 本番写像 | parity 完全一致                            | 合格         |
| D3 扱い     | 厳選として明記                             | 合格         |
| ログ        | 見送り・除外理由が監査可能                 | 合格         |

---

## 次工程

1. OOF baseline を odds_anomaly.snapshots.t6 ベースで再凍結する

- v3.1 D6/D3 BT・selector matrix・parity を再実行する
- オッズ置換後に §10.1 監査を再実施する
- 監査通過まで freeze / shadow run は行わない

---

## 監査 NG 分岐 (確定)

オッズ時刻 NG のため、以下を適用する。

| NG 項目        | 対応                                                  |
| -------------- | ----------------------------------------------------- |
| 確定オッズ依存 | 購入前オッズ (t6) に置換して再 BT · v3.1 評価リセット |

freeze · shadow run · 本番投入判断は **すべて保留** とする。
