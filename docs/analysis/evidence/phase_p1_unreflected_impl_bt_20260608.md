# P1 — 未反映実装 BT (AUD-6〜10)

- generated_at: `2026-06-08T14:39:01.731753+00:00`
- bt_status: **`COMPLETE`**
- backlog: [`execution-backlog.md`](../../guide/execution-backlog.md)

## 0. 要点

| 項目                             | 値                       |
| -------------------------------- | ------------------------ |
| **baseline (本番相当) 標準 ROI** | **121.3%**               |
| **完了 variant 数**              | **5 / 5**                |
| **OOF**                          | Phase T promoted eval 窓 |

## 1. Variant 比較 (標準 preset 合算 ROI)

| ID         | 機能               | 本番                           | Shadow                                 | 判定            | 標準 ROI | Δ baseline |
| ---------- | ------------------ | ------------------------------ | -------------------------------------- | --------------- | -------: | ---------: |
| **AUD-6**  | quarter_kelly      | kelly_fraction=0.125           | kelly_fraction=0.25                    | **BT_COMPLETE** |    99.6% |    -21.7pp |
| **AUD-7**  | zone_filter        | zone_filter_enabled=false      | zone_filter_enabled=true               | **BT_COMPLETE** |   145.5% |    +24.2pp |
| **AUD-8**  | firm_bounded       | doctrine_alpha=0.0             | doctrine_alpha=0.10 (firm_bounded opt) | **BT_COMPLETE** |   165.2% |    +43.9pp |
| **AUD-9**  | decision_threshold | decision_score_threshold=0.0   | decision_score_threshold=0.05          | **BT_COMPLETE** |   107.5% |    -13.8pp |
| **AUD-10** | race_type_filter   | race_type_filter_enabled=false | race_type_filter_enabled=true          | **BT_COMPLETE** |   145.5% |    +24.2pp |

## 2. baseline

- JSON: `artifacts/monitoring/p1_unreflected_impl_bt_runs/baseline_pro_quint_bt.json`
- 標準 ROI: **121.3%**

## 3. 注意

- eval 窓 = Phase T promoted L1 (t5 ext_a v2c top2 calibrated) · T6 materialize OOF。
- baseline = 本番相当 (DEFAULT_PARAMS + budget_profile ⅛ Kelly)。
- 本番 TOML / flag は変更しない (開発 Shadow BT のみ)。
- AUD-9 は pro_quint 非対応のため MILP simulate_window (標準 preset 相当) で評価。
- 結果は Gate 合議前の参考 BT。採用判断は execution-backlog / checklist を参照。

JSON 正本: `artifacts/monitoring/phase_p1_unreflected_impl_bt_20260608.json`
