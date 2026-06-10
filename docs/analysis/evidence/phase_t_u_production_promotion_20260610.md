# Phase T U — 本番全面昇格プラン

## 要点

- **目的**: 標準 TOML を U0 窓 + v2c OOF で再最適化し、L1 を v2c に統一、戦術 v1 を本番コード正本として使う。
- **自動予測**: 標準固定のまま（TOML + v2c L1 のみ反映）。
- **status**: **`promoted`**

- generated_at: `2026-06-10T00:11:28.920808+00:00`

## 1. 方針 (合意)

| 項目       | 選択                                                 |
| ---------- | ---------------------------------------------------- |
| 標準ベース | `reopt_on_u0_window_v2c_oof`                         |
| L1         | `v2c_all`                                            |
| 自動予測   | `standard_only`                                      |
| 本番 TOML  | `artifacts/portfolio_opt/best_portfolio_config.toml` |

## 2. L1 (v2c 統一)

| 項目         | 値                                                                                           |
| ------------ | -------------------------------------------------------------------------------------------- |
| candidate_id | `t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c`                            |
| OOF root     | `artifacts/baseline_phase_t/t5_ft_pure_ext_a_snapshot_ablation_baseline_top2_calibrated_v2c` |
| live models  | `artifacts/models (VANGUARD_MODELS_DIR)`                                                     |

OOF は v2c 正本。live 推論は v2c 学習済み stage1 成果物を models へ配置すること

## 3. 標準 TOML 再最適化

| 項目       | 値                                                              |
| ---------- | --------------------------------------------------------------- |
| reopt_root | `artifacts/portfolio_opt/phase_t_u_v2c_standard_reopt_20260610` |
| U0 split   | `2025-08-01`                                                    |
| reopt 完了 | **True**                                                        |
| 本番昇格済 | **True**                                                        |

## 4. 戦術プリセット (コード正本 · TOML 外)

| 項目            | 値                                                                        |
| --------------- | ------------------------------------------------------------------------- |
| conservative_v1 | `{'min_odds_wide': 3.0, 'wide_min_odds_exclude_enabled': True}`           |
| diversified_v1  | `{'min_odds_wide': 2.5, 'wide_min_odds_exclude_enabled': True}` + EV +0.1 |
| Q4 sealed       | `[]`                                                                      |

## 5. 自動予測

| 項目            | 値              |
| --------------- | --------------- |
| mode            | `standard_only` |
| pro_race_tactic | `null`          |

## 6. Checks

- tactic_v1_in_code: **True**
- diversify_unsealed: **True**
- reopt_toml_present: **True**
- production_toml_promoted: **True**

## 実行手順

- uv run task analysis:run-phase-t-u-production-portfolio-reopt
- v2c stage1 モデルを VANGUARD_MODELS_DIR に配置
- uv run task analysis:run-phase-t-u-production-promotion --promote
- prediction_service キャッシュ再起動 · 手動/自動予測スモーク
- 分散 v1 accumulate 監視を継続

- U レーン v1 (保守 3.0 / 分散 compound) は tactic_profile コード正本。TOML には書かない。
- 標準 TOML のみ portfolio_optimizer 再最適化で差し替える。
- v2c へ統一するには artifacts/models を v2c 学習成果物で上書きする運用作業が別途必要。
- 自動予測は標準固定のまま — 新 TOML と v2c L1 のみ反映される。

JSON 正本: `artifacts/monitoring/phase_t_u_production_promotion_20260610.json`
