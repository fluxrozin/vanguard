# 層 C 集計パイプライン初回実行 — 2026-05-28

## 目的

§10 **#24** 可決に伴い、`T_preset=2026-05-28` 以降の本番 `portfolio_bets` を戦術別に集計し、§4.27 の C-2/C-3 クローズゲートを機械判定する。

## 実装

| 項目               | パス                                                             |
| ------------------ | ---------------------------------------------------------------- |
| 集計モジュール     | `src/vanguard/analysis/performance_dashboard_layer_c.py`         |
| CLI                | `scripts/build_preset_layer_c.py`                                |
| taskipy            | `uv run task analysis:build-preset-layer-c`                      |
| dashboard 埋め込み | `performance_dashboard_builder._build_layer_c_block` → `layer_c` |

戦術紐付け: `portfolio_bets` に列がないため、採用予測スナップショット (`load_adopted_prediction_snapshot_from_disk`) の `pro_race_tactic` を race_id 単位で解決する。PLAY 行は `_load_portfolio_bets_csv` 経由で既に除外される。

## 初回実行結果

実行: `uv run task analysis:build-preset-layer-c`（2026-05-28）

正本: `artifacts/monitoring/preset_layer_c.json`

| 項目                    | 値                       |
| ----------------------- | ------------------------ |
| `t_preset`              | 2026-05-28               |
| `reason`                | `no_bets_after_t_preset` |
| `n_bets_total`          | **0**                    |
| `week_labels_in_window` | `[]`                     |

### closure_gates

| ID            | 閾値                             | 結果                                        |
| ------------- | -------------------------------- | ------------------------------------------- |
| C-1 層 O 更新 | `preset_backtest_milp.json` 存在 | **PASS** (`c1_layer_o_updated: true`)       |
| C-2           | `n_bets` ≥ 50                    | **未達** (`c2_met: false`)                  |
| C-3           | 保守/分散/積極 各 ≥ 10           | **未達** (`c3_met: false`)                  |
| v1 数値凍結   | C-1〜C-3 全 PASS                 | **未達** (`v1_numeric_freeze_ready: false`) |

## 解釈

`mvp_weekly` の最新本番週は 2026-05-24 までであるため、`T_preset` 以降の購入行は **0 件**であり、C-2/C-3 未達は想定内である。§4.27 **v1 数値凍結合議は延期**のままとする。

次の再実行トリガ: `race_date >= 2026-05-28` を含む正規 CG1 週の `portfolio_bets` が `mvp_weekly` に蓄積された時点（想定: 2026w23 以降の週次サマリ生成後）。

## テスト

`tests/unit/analysis/test_performance_dashboard_layer_c.py` — 3 件 PASS（空窓・C-2/C-3 充足モック）。

## 関連

- [T_preset](./doctrine_integration_preset_T_preset_20260528.md)
- [S10-24 minutes](./doctrine_integration_s10_24_preset_layer_c_council_minutes_20260528.md)
- `artifacts/monitoring/performance_dashboard.json` の `layer_c` ブロック（同上数値）
