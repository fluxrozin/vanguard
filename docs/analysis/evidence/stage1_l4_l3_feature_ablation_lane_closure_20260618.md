# Stage1 L4-L3 — 特徴量層改善レーン — クローズ — 2026-06-18

## 要点

- **レーン**: L4-L3（H1–H5 + H9 特徴量 ablation · 統合 WF · 執行層再探索）
- **判定**: **`exploration_lane_closed`** — tier_s **0** · **レベル 6（Tier B 正本維持）**
- **正本**: Tier B shadow pilot（FPA016 ハイブリッド）**維持** · 本番 TOML 自動反映 **禁止**

| 項目     | 値                                                                                  |
| -------- | ----------------------------------------------------------------------------------- |
| 合議可決 | 2026-06-17 — [minutes](./stage1_l4_l3_feature_ablation_council_minutes_20260617.md) |
| 成果物   | `artifacts/monitoring/stage1_l4_l3_feature_ablation/`                               |
| 総工数   | **~12h+**（ablation ~2.5h · 統合 WF · rescore ~3h · Optuna ~5.4h · 他）             |

---

## ワークパッケージ完走表

| WP          | 内容                  | 状態     | evidence                                                               |
| ----------- | --------------------- | -------- | ---------------------------------------------------------------------- |
| **L4-L3-0** | 合議可決              | ✅       | [minutes](./stage1_l4_l3_feature_ablation_council_minutes_20260617.md) |
| **L4-L3-1** | H1–H5 ablation        | ✅ 完走  | H1 のみ採用                                                            |
| **L4-L3-2** | H9 ablation           | ✅ 完走  | target_show blend 採用                                                 |
| **L4-L3-3** | 統合 WF 再学習        | ✅ 完走  | logloss -0.0019 · 67 列                                                |
| **L4-L3-4** | rescore · FPA019      | ✅ 完走  | [evidence](./stage1_l4_l3_oof_fpa_audit_20260618.md) · adoption ❌     |
| **L4-L3-5** | joint Optuna 80 trial | ✅ 完走  | [evidence](./stage1_l4_l3_joint_optuna_20260618.md) · tier_s **0**     |
| **L4-L3-6** | PG-5 · PG-6           | **不要** | tier_s ≥ 1 未達                                                        |

---

## 主要な学び

| 観点         | 結果                                                             |
| ------------ | ---------------------------------------------------------------- |
| 予測品質     | H1+H9 統合で logloss 改善 — **執行層シミュレーションには未転換** |
| FPA019       | focus **-15.4pt** vs FPA015 — 採用不合格                         |
| joint Optuna | 80 trial · tier_s **0** — L4-WF-L2 と同型の天井                  |
| 停止条件     | **tier_b_maintain** — レベル 4（超大規模探索）は **別合議**      |

---

## 次アクション

| 区分 | 内容                                                                                                                                                                                                    |
| ---- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 本番 | **変更なし** — FPA016 ハイブリッド正本 · shadow pilot 継続                                                                                                                                              |
| 開発 | Tier S 再追求は **PSY-V1 完了後 · レベル 4 別合議** — [plan](../plans/stage1_standard_psych_v1_adoption_plan_20260618.md) · [横断同期](./doc_cross_sync_post_l4_tier_s_pause_psych_v1_lane_20260618.md) |
| 文書 | 計画 §4.3 · backlog · minutes 同期済み（本クローズ）                                                                                                                                                    |

**本番 TOML 自動反映**: 禁止
