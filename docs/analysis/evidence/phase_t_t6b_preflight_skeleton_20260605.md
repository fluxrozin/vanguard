# Phase T T6-B — Preflight Skeleton

- generated_at: **2026-06-05**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- T-X1: [`phase_t_t5_v2c_calibration_20260605.md`](./phase_t_t5_v2c_calibration_20260605.md)

## 0. Status

| 項目         | 内容                                       |
| ------------ | ------------------------------------------ |
| **status**   | **SUPERSEDED**（BT 完走 · handoff CLOSED） |
| **release**  | Release B · admin-only experimental        |
| **正式採用** | **不可**（T-G6 / Release C は別途）        |

**要点**: T6-B の着地点を先に固定する。馬券評価は **T6-B で初めて**実施する。

## 1. 入力候補（暫定）

| 項目                  | 値                                                               |
| --------------------- | ---------------------------------------------------------------- |
| **暫定 promoted**     | `t5_ft_pure_core_positive_residual_v2a_top2_calibrated_v2c`      |
| **EXT-A 後 (確定)**   | **`t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c`** |
| **policy**            | `top2_per_race`                                                  |
| **detection score**   | `detection_score_raw`                                            |
| **probability score** | `calibrated_score`                                               |

## 2. 評価窓・禁止事項

| 項目              | 固定                                   |
| ----------------- | -------------------------------------- |
| 窓                | 短期 forward / validation              |
| **sealed_2026Q2** | **使用禁止**                           |
| 本番 TOML / flag  | **変更禁止**                           |
| c8                | research baseline 比較のみ             |
| 購入予算          | 固定 bankroll · top2 · max 2 頭/レース |

## 3. T6-B ゲート（実行時）

| Gate     | 内容                                        |
| -------- | ------------------------------------------- |
| **T-X2** | 限定 BT · 破産なし · DD 許容 · 過剰購入なし |
| **T-X3** | admin-only · 予算固定 · experimental 表示   |

## 4. 着手条件

1. ~~EXT-A ablation 完了~~ **完了** (ext_a_promoted)
2. ~~promoted candidate 確定~~ **EXT-A v2c**
3. 本 skeleton の checklist 確認

## 5. 次アクション

1. ~~T6-B 限定 BT 実行~~ **完了**
2. ~~T-X2 / T-X3 判定~~ **PASS**
3. 送客クローズ — [`phase_t_t6b_handoff_closure_20260608.md`](./phase_t_t6b_handoff_closure_20260608.md)

JSON 正本: `artifacts/monitoring/phase_t_t6b_preflight_skeleton_20260605.json`
