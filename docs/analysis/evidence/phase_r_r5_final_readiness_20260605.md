# Phase R R5-final 実行準備

> **後追い（2026-06-08）**: 戦術 v3 Operator 本番試用 GO — AUD-26 **観察再開**（[`tactic_preset_v3_operator_prod_activation_20260608.md`](./tactic_preset_v3_operator_prod_activation_20260608.md)）。本書の AUD-26 pause は当時のスナップショットである。

- generated_at: `2026-06-05T02:01:53.315522+00:00`
- precheck 正本: `artifacts/monitoring/phase_r_r5_q_asset_reconnect_precheck_20260605.json`

## 1. 合議判断 — R5-precheck 固定

- verdict: **NG** (provisional_ng_near_red)
- proceed_provisional: **False**
- 採用期待 (現時点): **low_until_r5_final**

| 指標             |           precheck | 評価 |
| ---------------- | -----------------: | ---- |
| 標準 holdout ROI | 96.30643193306607% | NG   |
| 4 月 ROI         |  87.2751937984496% | NG   |
| DSR              | 0.6133255014606819 | NG   |
| PBO              |                0.2 | PASS |
| 標準破産なし     |              False | NG   |

### 特に重い所見

- 標準 holdout ROI 96.3% — 100% 閾値未達
- 4 月単月 ROI 87.3% — 月別 90% ゲート未達 (5 月回復だけでは不十分)
- 標準プリセット資金制約破産あり — R-G5 必須条件違反
- DSR 0.61 — 0.80 閾値未達

## 2. R5-final 出力契約

- コマンド: `uv run task analysis:run-phase-r5-q-asset-reconnect -- --run-mode final`
- JSON: `artifacts/monitoring/phase_r_r5_q_asset_reconnect_final_20260605.json`
- MD: `docs/analysis/evidence/phase_r_r5_q_asset_reconnect_final_20260605.md`
- L1: **c8_baseline** (= Q2 `c8_race_wise_popularity_band`)
- R4 新候補: **不使用** (`c9_favorite1_band_scale`, `c10_c8_isotonic_stack`, `c11_low_proba_then_c8`)

## 3. 標準破産の定義

- ルール: `phase_q5_capital_constraint.Q5_BASELINE_RULES`
- 初期資金: **100000** 円 · 破産閾値: **100** 円
- 定義: レース時系列で stake を差し引いた後、残高 < min_bankroll_jpy になった時点で bankrupt=True。以降の購入は停止する。

## 4. 本番非変更チェック

- params TOML: `artifacts/portfolio_opt/best_portfolio_config.toml` (exists=True)
- 本番 flag: **OFF** · AUD-26: **pause**

## 5. Phase R クローズ分岐

- R-G5 PASS → R6 合議 · staging 再検討 (別計画起票)
- R-G5 NG → Phase R NG クローズ · L1 再設計第2レーン検討

## 6. 禁止 (封印窓汚染)

- 4 月 87.3% に合わせた月別フィルタ追加
- 標準破産回避のための stake 調整
- DSR 0.61 改善のためのプリセット再選抜
- 5 月のみ良い条件の採用案 (partial holdout GO)
- c11 / c9 / c10 の R4 新候補復活
- sealed_2026Q2 fit · 閾値探索 · 校正再チューニング (封印窓汚染)
- 2026 Q1 (sealed_2026Q1) を採用 GO/NO-GO に使用
- eval 窓 ROI のみでの本番 GO

## 7. R5-final preflight

- can_run_final: **False**
- june_oof_pending: **True**
- 現 holdout: 600 races · months=['2026-04', '2026-05']

## 8. 資金制約再現性 (precheck 監査)

- 標準 bankrupt: **True** @ `202604190305`
- 再現確認: **True**

## 9. results-history テンプレート (final 後)

### 6.43 Phase R R5 Q 資産再接続 final (YYYY-MM-DD)

| 項目     | 内容                                                                      |
| -------- | ------------------------------------------------------------------------- |
| 工程     | **Phase R R5-final** — c8_baseline · sealed_2026Q2 全体                   |
| holdout  | sealed_2026Q2 · **N レース** (2026-04〜06)                                |
| **G-R5** | **PASS / NG** · proceed **True/False**                                    |
| holdout  | 標準 ROI **X%** · 月別 **…** · DSR **…** · PBO **…**                      |
| 分岐     | R-G5 PASS → R6 合議 / NG → Phase R NG クローズ                            |
| CLI      | `uv run task analysis:run-phase-r5-q-asset-reconnect -- --run-mode final` |
| 証跡     | `docs/analysis/evidence/phase_r_r5_q_asset_reconnect_final_20260605.md`   |

JSON 正本: `artifacts/monitoring/phase_r_r5_final_readiness_20260605.json`
