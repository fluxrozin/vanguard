# FPA006 / FPA007 / FPA008 — deploy 校正 + joint 是正対照表

## 要点

| 項目          | 内容                                                                                                                                                                                                                                                                                                                                                                         |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 目的          | **deploy 専用校正のみ (FPA006)** → **joint 是正 v3 (FPA007)** → **v4 拡張探索正本 (FPA008)** の差を固定する                                                                                                                                                                                                                                                                  |
| 固定条件      | 4961 レース · 2025-01-01〜2026-06-07 · U4 TOML · MILP · Stage1 = deploy isotonic 校正 CSV (v2)                                                                                                                                                                                                                                                                               |
| FPA007 の差分 | 集中: v3 Optuna 正本 (`focus_v0_b_balanced` · min_eri +0.12 · レースゲート)                                                                                                                                                                                                                                                                                                  |
| FPA008 の差分 | 集中: v4 Optuna 正本 (`focus_v0_a_light` · min_eri +0.10 · レースゲート · **portfolio_levers**: 予算 2500 円 · EV +0.03)                                                                                                                                                                                                                                                     |
| 正本レビュー  | FPA006: [`../20260614_u4_production_performance_audit_fpa006_deploy_calibrated/review.md`](../20260614_u4_production_performance_audit_fpa006_deploy_calibrated/review.md) · FPA007: [`review.md`](./review.md) · FPA008: [`../20260614_u4_production_performance_audit_fpa008_deploy_v4/review.md`](../20260614_u4_production_performance_audit_fpa008_deploy_v4/review.md) |

---

## 1. 設計差分

| 項目            | FPA006                                                              | FPA007 (v3 正本)                                                                                                                                                       | FPA008 (v4 正本)                                                                                                                              |
| --------------- | ------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| review_id       | `20260614_u4_production_performance_audit_fpa006_deploy_calibrated` | `20260614_u4_production_performance_audit_fpa007_deploy_joint`                                                                                                         | `20260614_u4_production_performance_audit_fpa008_deploy_v4`                                                                                   |
| Stage1 入力 CSV | `oof_deploy_calibrated_v2_for_audit.csv`                            | 同一                                                                                                                                                                   | 同一                                                                                                                                          |
| 集中プリセット  | 生 `gamble_v1` MILP（v31 集中フィルタ未適用）                       | min_eri +0.12 · `focus_v0_b_balanced` · レースゲート                                                                                                                   | min_eri +0.10 · `focus_v0_a_light` · レースゲート · 予算 2500 円 · EV 閾値 +0.03                                                              |
| Optuna study    | なし                                                                | `deploy_focus_remediation_v3` (120 trial)                                                                                                                              | `deploy_focus_remediation_v4` (120 trial)                                                                                                     |
| 是正設定 JSON   | なし                                                                | [`deploy_remediation_config.json`](../../../artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json)                                             | 同一（v4 探索後に上書き）                                                                                                                     |
| 探索結果 JSON   | なし                                                                | v3 実行時 [`focus_optuna_search.json`](../../../artifacts/monitoring/stage1_deploy_remediation/focus_optuna_search.json)（上書き前ログ: `optuna_run_v3_120trial.log`） | [`focus_optuna_search.json`](../../../artifacts/monitoring/stage1_deploy_remediation/focus_optuna_search.json) · `optuna_run_v4_120trial.log` |

---

## 2. 全体サマリー（4961 レース · 比較テスト期間）

| プリセット | 指標   | FPA006 (校正のみ) | FPA007 (v3 是正) | FPA008 (v4 是正) | Δ (008 − 007) |
| ---------- | ------ | ----------------: | ---------------: | ---------------: | ------------: |
| 標準       | 回収率 |            81.65% |           81.65% |           81.65% |       0.00 pt |
| 標準       | 純利益 |          −141,970 |         −141,970 |         −141,970 |             0 |
| 集中       | 回収率 |            86.67% |       **90.58%** |       **90.76%** |  **+0.18 pt** |
| 集中       | 純利益 |          −716,590 |         −576,300 |         −588,450 |       −12,150 |
| 集中       | 購入率 |            88.43% |           41.10% |           42.79% |      +1.69 pt |
| 守備       | 回収率 |            86.98% |           86.98% |           86.98% |       0.00 pt |
| 守備       | 純利益 |           −69,870 |          −69,870 |          −69,870 |             0 |

**読み方**

- FPA006→FPA007 で集中回収率 +4 pt・購入率半減。FPA007→FPA008 は **全体 +0.18 pt の微増** にとどまる。
- v4 は 2025 通年を +1.4 pt 改善したが、**全期間・2026 YTD とも採用ゲート (回収率 ≥100%) は未達**。
- 判定はいずれも **`continue_review`**。

---

## 3. 期間別 — 集中スロット

| スライス     | FPA007 回収率 | FPA007 購入率 | FPA008 回収率 | FPA008 購入率 | Δ 回収率 |
| ------------ | ------------: | ------------: | ------------: | ------------: | -------: |
| 全体         |        90.58% |        41.10% |        90.76% |        42.79% | +0.18 pt |
| 2025年通年   |        83.36% |        28.82% |        84.73% |        30.05% | +1.37 pt |
| 2026年YTD    |       107.54% |        12.28% |       104.99% |        12.74% | −2.55 pt |
| 2026 Q2 部分 |       124.19% |         5.46% |       118.97% |         5.46% | −5.22 pt |

出典: FPA007 / FPA008 `review.md` §窓別サマリー。

---

## 4. Optuna 探索対照（2025 調整窓 · 120 trial）

| 項目                         | v3 (`deploy_focus_remediation_v3`)             | v4 (`deploy_focus_remediation_v4`)                                                  |
| ---------------------------- | ---------------------------------------------- | ----------------------------------------------------------------------------------- |
| 探索追加                     | レースゲート · min_eri 0.06〜0.26 · 封印窓評価 | 上記 + **portfolio_levers** (予算/券数/EV/券種) · min_eri 0.28〜0.34 · ゲート厳格化 |
| 2025 調整窓 trial ≥100%      | **0 / 120**                                    | **0 / 120**                                                                         |
| 2025 調整窓ベスト trial      | — (plateau 中心)                               | **90.90%** (trial 46)                                                               |
| 封印窓 trial ≥100%           | 32 / 120                                       | 8 / 120                                                                             |
| 採用 focus spec              | `focus_v0_b_balanced`                          | `focus_v0_a_light`                                                                  |
| 採用 min_eri                 | +0.12                                          | +0.10                                                                               |
| 採用 portfolio_levers        | なし                                           | 予算 2500 · max_tickets 6 · EV +0.03 · default                                      |
| 調整窓 plateau 回収率 (参考) | 83.4% · 購入率 41.4%                           | 84.7% · 購入率 (採用候補)                                                           |
| 全期間監査 (FPA007/008)      | 90.58%                                         | 90.76%                                                                              |

**結論**: ゲート厳格化 + 券種・予算レバー拡張 (v4) でも **2025 年単独 100% 超は 120 trial 中ゼロ**。探索レーンは打ち止め。次は **deploy 校正 (L4) 期間別診断** が主戦場。

---

## 5. 初期 grid 探索（FPA007 時点 · 参考）

| 項目        | 値                                               |
| ----------- | ------------------------------------------------ |
| 最良候補    | `gamble_min_eri_extra=0.10` · `focus_v0_a_light` |
| grid 購入率 | **42.81%**（目標 10–30% 帯外）                   |
| grid 回収率 | 90.72%                                           |
| 候補数      | 60（min_eri 10 点 × focus spec 6 点）            |

---

## 6. 守備 diff（FPA005 校正 v1 → FPA006 校正 v2 · 参考）

| 項目                      | 値                       |
| ------------------------- | ------------------------ |
| 守備回収率 v1 → v2        | 104.19% → 86.98%         |
| 純利益 Δ                  | −94,310 円               |
| 購入レース v1 のみ        | 336 レース（+48,580 円） |
| 購入レース v2 のみ        | 305 レース（−36,890 円） |
| 両方購入レースの profit Δ | −8,840 円                |

詳細 CSV: [`defensive_race_diff.csv`](../../../artifacts/monitoring/stage1_deploy_remediation/defensive_race_diff.csv)

---

## 7. 解釈 · 次アクション

| 論点                  | 内容                                                                                                                                                                                                                                                                                                                |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| joint 是正の効果      | FPA006→007 で集中改善。**007→008 は微増止まり**。採用ゲート未達。                                                                                                                                                                                                                                                   |
| Optuna v3/v4          | 2025 年 100% 超は **両バージョンで 0/120**。ゲート・予算・券種レバーでは限界。                                                                                                                                                                                                                                      |
| L4 期間別診断         | **完了** — [`L4 review`](../20260614_stage1_deploy_l4_period_diagnostics/review.md)。2025 ECE 0.16 pt · EV1.25+ フラット 68%。再 fit で ECE は改善するが ROI **70% 止まり**。                                                                                                                                       |
| FPA009 (v3 校正)      | **完了** — [`FPA009 review`](../20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026/review.md)。pre-2026 isotonic · v4 是正正本。集中 全体 **91.12%** (+0.36 pt vs FPA008) · 2025通年 **86.02%** (+1.29 pt) · 2026 YTD 103.34%。**100% ゲート未達**。                                                 |
| L3 モデル診断         | **完了** — [`L3 review`](../20260614_stage1_deploy_l3_period_diagnostics/review.md)。生 deploy AUC Δ −0.005 · EV1.25+ 2025 **70%**。v3 校正で MILP 側改善、**L3 再学習が次レーン**。                                                                                                                                |
| Q3 条件別深掘り       | **完了** — [`Q3 review`](../20260614_stage1_deploy_q3_condition_analysis/review.md)。集中 Q3 **55.35%** (FPA008 62.98% → **−7.6 pt**)。主因: オッズ **10〜20 倍** (275 点 · 49.3%) · **9 月** 45.5%。v3 校正は Q3 を悪化 — 構造的赤字。                                                                             |
| Q3 ゲート感度         | **完了** — [`gate review`](../20260614_stage1_deploy_q3_gate_sensitivity/review.md)。**10〜20 除外 + 8〜9 月停止** で全体 **101.2%** · 2025通年 **97.6%** · Q3 **107.5%** (カウンターファクト)。→ **FPA010 MILP 組込み** が次。                                                                                     |
| FPA010 (Q3 gates)     | **完了** — [`FPA010 review`](../20260614_u4_production_performance_audit_fpa010_deploy_q3_gates/review.md)。v3 + v4 是正 + **ticket_gates**。集中 全体 **91.97%** · 2025通年 **102.96%** (**100% 達**) · 2026 YTD **71.37%** · Q3 **133.43%** (41 点)。**continue_review** — 2026 劣化。                            |
| 2026 ゲート年次見直し | **完了** — [`2026 gate review`](../20260614_stage1_deploy_2026_gate_annual_review/review.md)。2026 劣化 **主因 MILP 再選別 (−37 pt)**。同一購入カウンターファクト 2026 **108%** · 年次限定ゲート 2026 **103%**。8〜9 月停止は 2026 弱点月と **非重複**。                                                            |
| pre-2025 再学習       | **完了** — [`pre2025 review`](../20260614_stage1_deploy_pre2025_retrain/review.md) · [`FPA011`](../20260614_u4_production_performance_audit_fpa011_deploy_pre2025_retrain/review.md)。集中 全体 **85.63%** (FPA009 **91.12%** ↓) · 2025通年 **72.62%** · 2026 YTD **116.08%**。**continue_review** — 本番反映不可。 |
| 再学習コスト見積      | **完了** — [`cost review`](../20260614_stage1_deploy_retrain_cost_estimate/review.md)。推奨: **pre2025 単一窓 ~5.2 h** · 軽量試行 **rescore_only ~2.7 h** · 本格 WF **~45 h**。                                                                                                                                     |
| 期間依存              | FPA010 MILP で 2026 **71%** だが、購入後ゲートだけなら **108%**。2026 弱点は **2月/5月/6月** (baseline) · MILP 再選別で **1月/3月** が追加崩れ。                                                                                                                                                                    |
| 守備                  | joint では未着手。v1 生 deploy ハイブリッドは別レーン。                                                                                                                                                                                                                                                             |
| **次期計画**          | **未着手** — [`stage1_deploy_remediation_next_plan_20260614.md`](../../../analysis/plans/stage1_deploy_remediation_next_plan_20260614.md) **v3**。理想: 3 系 **≥100%** · 標準最高購入率 · **\|相関\| < 0.4**。**部分達成も Tier A/B/C で採用検討可**（§0.6）。                                                      |
| 採用判断              | FPA006〜011 いずれも **`continue_review`**。FPA009: 3 系 ROI 93〜91% · 守備 vs 標準相関 0.91。本番反映禁止 — FPA012 後 **Tier 判定** で部分採用検討。                                                                                                                                                               |

---

## 8. 再現

```bash
# v4 正本で FPA008 監査（探索スキップ · 約 8 分）
uv run task analysis:stage1-deploy-remediation -- \
  --skip-focus-search \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json \
  --review-id 20260614_u4_production_performance_audit_fpa008_deploy_v4

# v4 Optuna 再探索（監査なし · 数時間）
uv run task analysis:stage1-deploy-remediation -- --skip-audit --optuna-trials 120

# FPA007 監査のみ（v3 正本に戻す場合は当該 config を指定）
uv run python scripts/run_five_presets_performance_audit.py \
  --lineup u4_production \
  --oof-path artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v2_for_audit.csv \
  --performance-test-start 2025-01-01 \
  --performance-test-end 2026-06-07 \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json \
  --review-id 20260614_u4_production_performance_audit_fpa007_deploy_joint

# L4 期間別校正診断（約 80 秒）
uv run task analysis:stage1-deploy-calibration-diagnostics

# v3 pre-2026 校正 fit + FPA009 監査
uv run task analysis:fit-stage1-deploy-calibrator-v3
uv run task analysis:stage1-deploy-remediation -- \
  --skip-focus-search \
  --oof-path artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json \
  --review-id 20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026

# L3 生モデル期間別診断
uv run task analysis:stage1-deploy-model-diagnostics

# Q3 条件別深掘り (初回 MILP 再収集 · 約 90 秒)
uv run task analysis:stage1-deploy-q3-condition-analysis

# deploy 再学習コスト見積 (即時)
uv run task analysis:stage1-deploy-retrain-cost-estimate

# Q3 ゲート感度 (購入後カウンターファクト · 即時)
uv run task analysis:stage1-deploy-q3-gate-sensitivity

# FPA010: Q3 ゲート MILP 組込み + v3 監査 (約 7 分)
uv run task analysis:fpa010-deploy-q3-gates-audit

# 2026 劣化 · 月次ゲート年次見直し (約 1 分 · MILP キャッシュ再利用)
uv run task analysis:stage1-deploy-2026-gate-annual-review -- --skip-milp-replay

# pre-2025 単一窓再学習 (~5 h · DB 必須)
uv run task analysis:stage1-deploy-pre2025-retrain

# --- 次期計画 PG-2 以降（未実装 · 予定） ---
# uv run task analysis:stage1-deploy-postpurchase-gate-optuna -- --trials 120
# uv run task analysis:fpa012-deploy-postpurchase-gates-audit
```
