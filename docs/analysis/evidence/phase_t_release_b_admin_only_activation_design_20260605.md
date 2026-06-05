# Phase T Release B — Admin-only Experimental Activation Design

- generated_at: **2026-06-05**
- T6-B: [`phase_t_t6b_limited_backtest_20260605.md`](./phase_t_t6b_limited_backtest_20260605.md)

## 0. Verdict

| 項目                         | 結果          |
| ---------------------------- | ------------- |
| **activation_design_status** | **ready**     |
| **Release B eligible**       | **True**      |
| **production_activation**    | **False**     |
| **admin_only experimental**  | **allowed**   |
| **production adoption**      | **forbidden** |

**要点**: 本書は **Release B 運用設計**である。**正式本番化・本番 TOML/flag 変更・一般ユーザー公開は不可**である。

## 1. Inputs

- references: {'t_x1_v2c': {'path': 'artifacts/monitoring/phase_t_t5_v2c_calibration_20260605.json', 'exists': True}, 'ext_a_ablation': {'path': 'artifacts/monitoring/phase_t_t5_ext_a_feature_ablation_20260605.json', 'exists': True}, 't6b_limited_bt': {'path': 'artifacts/monitoring/phase_t_t6b_limited_backtest_20260605.json', 'exists': True}, 't6b_preflight': {'path': 'artifacts/monitoring/phase_t_t6b_preflight_skeleton_20260605.json', 'exists': True}, 'v2c_calibration': {'path': 'artifacts/monitoring/phase_t_t5_v2c_calibration_20260605.json', 'exists': True}}

## 2. Candidate contract

- candidate_id: `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c`
- feature_set: `FT-T-PURE-EXT-A`
- policy: `top2_per_race`
- detection: `detection_score_raw`
- probability: `calibrated_score`

## 3. User and UI scope

- user_scope: **single_admin_only**
- labels: **['experimental', 'research']**
- forbidden wording: **['自信あり', '本番モデル', '勝てるモデル', 'production candidate']**

## 4. Budget and risk constraints

- stake/ticket: **100 円**
- max/race: **1000 円**
- max/day: **3400 円**
- max/week: **17000 円**
- max/month: **60000 円**
- auto expansion: **禁止**
- DD halt: **-0.1**
- consecutive loss halt: **5 レース**

## 5. Race skip conditions

- rationale: T6-B では購入率 100%・平均 2 頭/レースのため、運用時はスキップ条件で暴走を防ぐ。
- rules: 5 件 (calibrated floor · odds · lift · budget)

## 6. Logging contract

- events: ['recommendation_generated', 'no_bet_decision', 'purchase_submitted', 'purchase_result', 'daily_review_snapshot', 'rollback_triggered']
- fields: 21 必須項目

## 7. Operational guardrails

- production TOML/flag change: **False**
- sealed_2026Q2: **使用禁止 (False)**
- Release C / T-G6: **別工程**

## 8. Activation checklist

- pre: ['T-X2 PASS evidence 確認', 'T-X3 PASS evidence 確認', 'admin ユーザー 1 名のみに権限付与', 'experimental / research ラベル表示確認', '予算上限・停止閾値の設定値確認', 'ログ保存先・保持期間の確認', '本番 TOML / flag 未変更の確認']
- rollback: ['runtime_max_drawdown_halt 到達', 'bankroll_floor 到達', 'ログ欠損・整合性エラー', '本番 TOML / flag への誤反映検知', '管理者以外へ露出']

## 9. Final decision

- next: **ui_wiring_and_runtime_guard_implementation**
- not yet: ['production_toml_change', 'production_flag_change', 'general_user_release', 't_g6_execution', 'live_vote_without_guards']

JSON 正本: `artifacts/monitoring/phase_t_release_b_admin_only_activation_design_20260605.json`
