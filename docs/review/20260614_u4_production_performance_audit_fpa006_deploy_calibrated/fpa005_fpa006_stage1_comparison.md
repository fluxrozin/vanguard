# FPA005 vs FPA006 — Stage1 ソース対照表

## 要点

| 項目         | 内容                                                                                                                                                                                      |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 目的         | **deploy 生スコア vs deploy 専用 fold-wise isotonic 校正** のみを変えたとき、U4 3 プリセット性能がどう変わるかを固定する                                                                  |
| 固定条件     | 4961 レース · 2025-01-01〜2026-06-07 · U4 TOML · MILP · 均等買い 3000 円正規化                                                                                                            |
| 唯一の差分   | Stage1 入力列（下表 §1）                                                                                                                                                                  |
| 正本レビュー | FPA005: [`../20260614_u4_production_performance_audit_fpa005_deploy/review.md`](../20260614_u4_production_performance_audit_fpa005_deploy/review.md) · FPA006: [`review.md`](./review.md) |

---

## 1. 設計差分

| 項目                  | FPA005                                                   | FPA006                                                                                                                                                         |
| --------------------- | -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| review_id             | `20260614_u4_production_performance_audit_fpa005_deploy` | `20260614_u4_production_performance_audit_fpa006_deploy_calibrated`                                                                                            |
| stage1_source         | `deploy_rescore`（`pred_proba_deploy` 生）               | **`deploy_rescore_calibrated`**（fold-wise isotonic 後 `pred_proba_deploy_calibrated`）                                                                        |
| Stage1 入力 CSV       | `artifacts/.../oof_deploy_calibrated_for_audit.csv`      | `artifacts/.../oof_deploy_calibrated_v2_for_audit.csv`                                                                                                         |
| `calibrated_score` 列 | `pred_proba_deploy`                                      | `pred_proba_deploy_calibrated`                                                                                                                                 |
| deploy 専用校正器     | なし                                                     | `stage1_deploy_calibrator.joblib`（isotonic · fit 正本 [`stage1_deploy_calibration_20260614.json`](../../monitoring/stage1_deploy_calibration_20260614.json)） |
| artifact_hash         | `db7c6478…`                                              | `ccad8177…`                                                                                                                                                    |

---

## 2. 全体サマリー（4961 レース · 比較テスト期間）

| プリセット | 指標              | FPA005 (deploy 生) | FPA006 (deploy 校正) | Δ (校正 − 生) |
| ---------- | ----------------- | -----------------: | -------------------: | ------------: |
| 標準       | 回収率 (ROI+100%) |             99.82% |               81.65% | **−18.17 pt** |
| 標準       | 純利益            |             −1,390 |             −141,970 |      −140,580 |
| 標準       | 購入率            |             13.71% |               13.24% |      −0.47 pt |
| 集中       | 回収率            |             88.17% |               86.67% |      −1.50 pt |
| 集中       | 純利益            |           −588,610 |             −716,590 |      −127,980 |
| 集中       | 購入率            |             81.70% |           **88.43%** |  **+6.73 pt** |
| 守備       | 回収率            |            104.19% |               86.98% | **−17.21 pt** |
| 守備       | 純利益            |             24,440 |              −69,870 |       −94,310 |
| 守備       | 購入率            |              8.65% |                8.02% |      −0.63 pt |

**読み方**

- L1 ECE は 7.95 pt → **0.27 pt** と大幅改善したが、**3 系とも回収率は FPA005 より悪化**した。
- **守備**は FPA005 で唯一 100% 超だったが、校正後は **86.98%** に転落。
- **集中**の購入率暴走（81%→88%）は校正だけでは止まらない。

---

## 3. L1 モデル品質（win · 4961 レース窓）

| 指標             |      FPA005 |      FPA006 | 備考                               |
| ---------------- | ----------: | ----------: | ---------------------------------- |
| AUC-ROC (win)    |       0.750 |       0.749 | ほぼ同等                           |
| Race-wise AUC    |       0.758 |       0.757 | —                                  |
| Brier Score      |      0.0704 |      0.0630 | 校正後改善                         |
| ECE (平均絶対差) | **7.95 pt** | **0.27 pt** | 校正目的は達成（良好 <2.5pt 達成） |
| PR-AUC (win)     |       0.182 |       0.179 | —                                  |

---

## 4. 解釈 · 次アクション

| 論点       | 内容                                                                                                                         |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------- |
| 校正の効果 | 確率の当たり方（ECE）は直った。**収益性は別問題**である。                                                                    |
| 守備の転落 | 生 deploy の過信が「たまたま」守備プリセットの EV 選抜と相性良かった可能性。校正で確率が下がり、買い目集合が変わって赤字化。 |
| 集中       | 購入率 80% 台が継続。**MILP / 閾値の deploy 向け再最適化**が必要。                                                           |
| 採用判断   | 本表は採用ゲート入力ではない。FPA004（OOF）水準への回帰は **校正だけでは未達**。                                             |
| 次         | ① 集中プリセット再調整 ② deploy 校正 + プリセット joint 再最適化 ③ 守備の買い目 diff 分析（FPA005 vs FPA006 レース単位）     |

---

## 5. 再現（FPA006 側 · 要約）

```bash
# deploy 専用校正 fit（済みなら省略可）
uv run task analysis:fit-stage1-deploy-calibrator -- --write-audit-csv

# 性能監査
uv run python scripts/run_five_presets_performance_audit.py \
  --lineup u4_production \
  --oof-path artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v2_for_audit.csv \
  --performance-test-start 2025-01-01 \
  --performance-test-end 2026-06-07 \
  --review-id 20260614_u4_production_performance_audit_fpa006_deploy_calibrated
```

| generated_at | 2026-06-14                                      |
| ------------ | ----------------------------------------------- |
| author       | performance_audit pipeline (FPA006 deploy cal.) |
