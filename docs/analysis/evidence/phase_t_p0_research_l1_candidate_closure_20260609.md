# Phase T P0 — 研究 L1 候補確定 · 能動レーンクローズ

- generated_at: `2026-06-08T23:43:33.367403+00:00`
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)

## 0. Verdict

| 項目                   | 結果                                                                   |
| ---------------------- | ---------------------------------------------------------------------- |
| **verdict**            | **p0_active_lane_complete_data_wait**                                  |
| **phase_t_status**     | **conditional_active**                                                 |
| **proceed_p0_active**  | **True**                                                               |
| **研究 L1 候補**       | `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c` |
| **Release B 凍結候補** | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c`           |

**要点**: v2d 能動 ablation は完走。proxy 再確認で **show/top3 v2c** を研究 L1 候補として確定した。
正式 **T-G6** は **sealed_2026Q3** 到着まで保留である。

## 1. v2d ablation 確定

| 試行                           | 期待 verdict            | 採否               |
| ------------------------------ | ----------------------- | ------------------ |
| band_conditional_residual      | ext_a_retained_v2d_fail | eval NG → 不採用   |
| show_top3_joint_target         | show_top3_promoted      | **研究 L1 へ昇格** |
| calibration_drift_guard (eval) | drift_guard_promoted    | proxy NG → 不採用  |

- 最終 L1: `t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c`

## 2. proxy 再確認

| 比較                     | recheck verdict                               |
| ------------------------ | --------------------------------------------- |
| show/top3 vs EXT-A       | `show_top3_proxy_improved_vs_ext_a`           |
| drift guard vs show/top3 | `drift_guard_proxy_not_improved_vs_show_top3` |

- show/top3 standard ROI (proxy): **127.57857974388824%** (参考)
- pipeline proceed: **True**
- adoption_reference: **NG**

## 3. sealed_2026Q3 プローブ

| 項目            | 値                             |
| --------------- | ------------------------------ |
| verdict         | `holdout_design_ok_db_pending` |
| proceed_to_seal | **False**                      |
| db_race_count   | **0**                          |
| db_ready        | **False**                      |

## 4. データ待ちゲート

| ゲート                    | トリガ                                 | ブロック対象                       |
| ------------------------- | -------------------------------------- | ---------------------------------- |
| sealed_2026Q3 封印        | 2026 Q3 DB 到着 · proceed_to_seal=True | 正式 T-G6 · Release C              |
| R5-final post-close audit | 6 月 OOF 到着 (sealed_2026Q2 拡張)     | なし (記録のみ · 採用判断変更禁止) |

## 5. Checks

- v2d_ablation_lane_complete: **True**
- proxy_recheck_lane_complete: **True**
- show_top3_ng_diagnostic_present: **True**
- t_g6_deferred: **True**
- production_toml_unchanged: **True**

## Next

- 研究 L1 候補 = t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c + top2_per_race。
- Release B 送客候補 (T6-B 凍結) = t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c — 本番 TOML 変更なし。
- v2d 能動 ablation (band / show-top3 / drift-guard eval) は完走。proxy 再確認で show/top3 v2c を維持。
- 正式 T-G6 · Release C は sealed_2026Q3 到着まで保留。
- 2026 Q3 DB は未到着 — proceed_to_seal=False を維持。

- sealed_2026Q3 DB 到着後: run-phase-t-t0-release-c-holdout-design → 封印 → holdout BT → T-G6
- 6 月 OOF 到着後: R5-final post-close audit (採用判断は変更しない)
- 新 L1 仮説が立つまで eval 窓 WF ablation はオンデマンド

JSON 正本: `artifacts/monitoring/phase_t_p0_research_l1_candidate_closure_20260609.json`
