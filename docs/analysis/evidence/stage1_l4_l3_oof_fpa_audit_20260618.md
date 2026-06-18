# L4-L3-4 — 統合 OOF rescore · FPA 再監査 — evidence — 2026-06-18

## 要点

- **WP**: L4-L3-4 — 統合特徴（H1+H9）OOF 上の deploy 再スコア · 校正 · MILP キャッシュ · FPA 再監査
- **判定**: **完走** — **adoption_criteria 不合格** · adoption_tier **C** → Tier B 正本維持
- **次手**: [L4-L3 レーンクローズ](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md) — 計画 §4 **レベル 6**

| 項目     | 値                                                                                            |
| -------- | --------------------------------------------------------------------------------------------- |
| manifest | `artifacts/monitoring/stage1_l4_l3_feature_ablation/stage1_l4_l3_oof_fpa_audit_manifest.json` |
| fpa_json | `artifacts/monitoring/stage1_l4_l3_feature_ablation/fpa019_l4_l3_integrated_audit.json`       |
| review   | `docs/review/20260618_u4_production_performance_audit_fpa019_l4_l3_integrated/`               |
| 統合 run | `artifacts/monitoring/stage1_l4_l3_feature_ablation/runs/integrated/`                         |
| 所要     | **~3.0h**（rescore ~2h55m · 校正 ~1.5m · MILP ~3.5m · FPA 含む）                              |
| 再現     | `uv run task analysis:stage1-l4-l3-oof-fpa-audit`                                             |

---

## パイプライン各段階

| 段階        | 状態 | 要点                                                                                                |
| ----------- | ---- | --------------------------------------------------------------------------------------------------- |
| WF2 rescore | ✅   | 9999 レース · 136962 行 · **失敗 0%** · 列整合ゲートは **スキップ**（69 列 · `interval_days` 欠落） |
| WF3 校正    | ✅   | 枠別 isotonic A/B · `oof_deploy_calibrated_l4_wf.csv`                                               |
| WF4 MILP    | ✅   | standard 818 · focus 2534 · defensive 1668 ベット                                                   |
| FPA019      | ✅   | adoption_tier **C** · adoption_criteria **pass: false**                                             |

---

## 採用判定（FPA015 型 · 監査窓 4961 レース）

| ゲート                                   | 結果   | 備考                                                |
| ---------------------------------------- | ------ | --------------------------------------------------- |
| gate_2025_non_inferior_vs_phase0         | ❌     | **focus** 悪化 · standard/defensive は非劣          |
| gate_improvement_or_non_inferior_overall | ❌     | focus **-15.4pt** · defensive **-10.7pt** vs FPA015 |
| gate_2026_ytd_within_5pt                 | ✅     | 全 preset 許容内                                    |
| **総合**                                 | **❌** | **tier_b_maintain**                                 |

### preset 別 overall 回収率（%）

| preset    | 統合 OOF | FPA015 参照 | Δ vs FPA015 |
| --------- | -------: | ----------: | ----------: |
| standard  |    103.3 |       103.0 |        +0.3 |
| **focus** | **84.6** |   **100.0** |   **-15.4** |
| defensive |     89.3 |       100.1 |       -10.7 |

### preset 別 year_2025 回収率（%）

| preset    | 統合 OOF | 備考                          |
| --------- | -------: | ----------------------------- |
| standard  |     96.7 | 非劣                          |
| focus     |     85.0 | **悪化** — ゲート不合格の主因 |
| defensive |     91.2 | 非劣                          |

---

## 解釈

1. L4-L3-3 で **logloss 改善**（0.2151 → 0.2132）は確認済みだが、**執行層シミュレーションでは focus が大幅悪化**。
2. 特徴量統合単体では **Tier S 採用条件未達** — 計画 §4.3 停止条件どおり **Tier B 正本（FPA016 ハイブリッド）維持**。
3. **本番 TOML 自動反映禁止** — shadow pilot 変更なし。
4. L4-L3-5 でも tier_s **0** — [joint Optuna evidence](./stage1_l4_l3_joint_optuna_20260618.md) · **レーンクローズ** [closure](./stage1_l4_l3_feature_ablation_lane_closure_20260618.md)。

---

## 証拠チェーン

| 段階      | 正本                                                                                                                       |
| --------- | -------------------------------------------------------------------------------------------------------------------------- |
| L4-L3-3   | `artifacts/monitoring/stage1_l4_l3_feature_ablation/stage1_l4_l3_integrated_feature_manifest.json`                         |
| L4-L3-4   | 本書 · manifest 正本                                                                                                       |
| 合議      | [`stage1_l4_l3_feature_ablation_council_minutes_20260617.md`](./stage1_l4_l3_feature_ablation_council_minutes_20260617.md) |
| 計画 §4.3 | [`stage1_l4_wf_tier_s_pursuit_plan_20260617.md`](../plans/stage1_l4_wf_tier_s_pursuit_plan_20260617.md)                    |
