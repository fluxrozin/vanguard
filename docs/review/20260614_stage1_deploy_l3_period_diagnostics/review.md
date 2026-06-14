# deploy Stage1 生モデル (L3) 期間別診断

| 項目      | 内容                                                                                                                                                   |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| review_id | `20260614_stage1_deploy_l3_period_diagnostics`                                                                                                         |
| 生成      | 2026-06-14 (L4/FPA009 後続)                                                                                                                            |
| 目的      | **生 deploy 確率** (`pred_proba_deploy`) の期間別ランキング · EV 品質を評価する                                                                        |
| 入力      | `artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_rescore.csv`                                                                             |
| 比較期間  | 2025-01-01〜2026-06-07                                                                                                                                 |
| JSON 正本 | [`stage1_deploy_l3_period_diagnostics.json`](../../../artifacts/monitoring/stage1_deploy_model_diagnostics/stage1_deploy_l3_period_diagnostics.json)   |
| 関連      | FPA009 · [`fpa006_fpa007_stage1_comparison.md`](../20260614_u4_production_performance_audit_fpa007_deploy_joint/fpa006_fpa007_stage1_comparison.md) §7 |

---

## 0. 結論（要約）

| 論点                    | 判定                                                                                            |
| ----------------------- | ----------------------------------------------------------------------------------------------- |
| 2025 vs 2026 ランキング | win AUC Δ **−0.005** — 軽微劣化だが閾値未達                                                     |
| 2025 vs 2026 未校正 ECE | Δ **−0.32 pt** (2026 側がやや良い) — 生確率の bin 構造は期間差小                                |
| EV 1.25+ フラット ROI   | 2025 **70.4%** · 2026 YTD **74.9%** — **75% 未満**                                              |
| 採用判断                | **L3 再学習候補** — v3 校正 + MILP 再監査 (FPA009) で全体 +0.36 pt だが 2025 通年 100% 超は未達 |

---

## 1. 期間別 — 生 deploy 確率

| スライス      | win AUC | ECE [pt] |
| ------------- | ------: | -------: |
| 2025年通年    |  0.7519 |     8.04 |
| 2026年YTD     |  0.7470 |     7.73 |
| Δ (2026−2025) | −0.0050 |    −0.32 |

**読み方**

- ランキング力 (AUC) は期間で大きく崩れていない。
- 未校正 ECE は 8 pt 前後 — L4 校正 (v2/v3) で 0.2 pt 台まで圧縮される。
- 2025 通年の EV1.25+ フラット ROI **70%** は、FPA009 集中 **86%** との差が **MILP 選別 + v3 校正** によるもの。

---

## 2. EV 帯 1.25+ フラット買い (参考)

| 期間       |      n | 予測勝率 % | 実勝率 % | gap [pt] |    ROI % |
| ---------- | -----: | ---------: | -------: | -------: | -------: |
| 2025年通年 | 22,390 |       6.88 |     2.29 |    −4.60 | **70.4** |
| 2026年YTD  |  9,831 |       6.51 |     2.26 |    −4.25 | **74.9** |

**読み方**

- 高 EV 帯で予測が実勝率より約 4.5 pt 高い — L4 診断と同型。
- 生モデルだけでは 100% 回収に届かない。**再学習 or 特徴量ドリフト調査** が L3 レーンの次候補。

---

## 3. FPA009 (v3 校正) との関係

| 指標          | FPA008 (v2 校正) | FPA009 (v3 pre-2026) |        Δ |
| ------------- | ---------------: | -------------------: | -------: |
| 集中 全体     |           90.76% |           **91.12%** | +0.36 pt |
| 集中 2025通年 |           84.73% |           **86.02%** | +1.29 pt |
| 集中 2026 YTD |          104.99% |              103.34% | −1.65 pt |

v3 校正は **2025 通年を +1.3 pt 改善** したが、採用ゲート (100%) には未到達。

---

## 4. 次アクション

| 優先 | 内容                                                                 |
| ---- | -------------------------------------------------------------------- |
| 1    | 2025 Q3 集中赤字 (FPA009: 55%) の **条件別深掘り** — 特徴量/オッズ帯 |
| 2    | deploy モデル **期間別再学習** のコスト見積 (L3 本格)                |
| 3    | v3 校正の **本番反映は禁止** — `continue_review` 維持                |

---

## 5. 再現

```bash
uv run task analysis:fit-stage1-deploy-calibrator-v3
uv run task analysis:stage1-deploy-remediation -- \
  --skip-focus-search \
  --oof-path artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json \
  --review-id 20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026
uv run task analysis:stage1-deploy-model-diagnostics
```
