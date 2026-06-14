# FPA006 vs FPA007 — deploy 校正 + joint 是正対照表

## 要点

| 項目          | 内容                                                                                                                                                                                                            |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 目的          | **deploy 専用校正のみ (FPA006)** と **校正 + 集中 joint 是正 (FPA007)** の差を固定する                                                                                                                          |
| 固定条件      | 4961 レース · 2025-01-01〜2026-06-07 · U4 TOML · MILP · 均等買い 3000 円正規化 · Stage1 = deploy isotonic 校正 CSV (v2)                                                                                         |
| FPA007 の差分 | 集中スロットに `gamble_min_eri_extra=0.10` + `focus_v0_a_light` 集中フィルタ（是正 JSON 正本）                                                                                                                  |
| 正本レビュー  | FPA006: [`../20260614_u4_production_performance_audit_fpa006_deploy_calibrated/review.md`](../20260614_u4_production_performance_audit_fpa006_deploy_calibrated/review.md) · FPA007: [`review.md`](./review.md) |

---

## 1. 設計差分

| 項目              | FPA006                                                              | FPA007                                                                                                            |
| ----------------- | ------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| review_id         | `20260614_u4_production_performance_audit_fpa006_deploy_calibrated` | `20260614_u4_production_performance_audit_fpa007_deploy_joint`                                                    |
| Stage1 入力 CSV   | `oof_deploy_calibrated_v2_for_audit.csv`                            | 同一                                                                                                              |
| deploy 専用校正器 | `stage1_deploy_calibrator.joblib`                                   | 同一                                                                                                              |
| 集中プリセット    | 生 `gamble_v1` MILP（v31 集中フィルタ未適用）                       | **是正後**: min_eri +0.10 · `focus_v0_a_light` 後段フィルタ                                                       |
| 是正設定 JSON     | なし                                                                | [`deploy_remediation_config.json`](../../monitoring/stage1_deploy_remediation/deploy_remediation_config.json)     |
| grid 探索結果     | なし                                                                | [`focus_grid_search.json`](../../monitoring/stage1_deploy_remediation/focus_grid_search.json)（60 候補）          |
| 守備 diff 分析    | なし                                                                | [`defensive_race_diff_summary.json`](../../monitoring/stage1_deploy_remediation/defensive_race_diff_summary.json) |

---

## 2. 全体サマリー（4961 レース · 比較テスト期間）

| プリセット | 指標              | FPA006 (校正のみ) | FPA007 (joint 是正) | Δ (007 − 006) |
| ---------- | ----------------- | ----------------: | ------------------: | ------------: |
| 標準       | 回収率 (ROI+100%) |            81.65% |              81.65% |       0.00 pt |
| 標準       | 純利益            |          −141,970 |            −141,970 |             0 |
| 標準       | 購入率            |            13.24% |              13.24% |       0.00 pt |
| 集中       | 回収率            |            86.67% |          **90.72%** |  **+4.05 pt** |
| 集中       | 純利益            |          −716,590 |            −591,450 |  **+125,140** |
| 集中       | 購入率            |        **88.43%** |          **42.81%** | **−45.62 pt** |
| 守備       | 回収率            |            86.98% |              86.98% |       0.00 pt |
| 守備       | 純利益            |           −69,870 |             −69,870 |             0 |
| 守備       | 購入率            |             8.02% |               8.02% |       0.00 pt |

**読み方**

- joint 是正は **集中スロットのみ** 変更。標準・守備は FPA006 と同一。
- 集中の購入率は 88% → 43% まで低下したが、**目標帯 10–30% には未達**（grid 60 候補すべて帯外）。
- 集中回収率は +4 pt 改善したが、**依然 90% 台で実用不可**。

---

## 3. 集中 grid 探索（是正前分析 · 4961 レース）

| 項目        | 値                                               |
| ----------- | ------------------------------------------------ |
| 最良候補    | `gamble_min_eri_extra=0.10` · `focus_v0_a_light` |
| grid 購入率 | **42.81%**（目標 10–30% 帯外）                   |
| grid 回収率 | 90.72%                                           |
| 候補数      | 60（min_eri 10 点 × focus spec 6 点）            |
| 採用理由    | 帯内候補ゼロのため ROI 最大候補を採用            |

---

## 4. 守備 diff（FPA005 校正 v1 → FPA006 校正 v2 · 参考）

FPA007 では守備設定は変更していない。FPA006 で観測された守備転落の原因分析正本:

| 項目                      | 値                       |
| ------------------------- | ------------------------ |
| 守備回収率 v1 → v2        | 104.19% → 86.98%         |
| 純利益 Δ                  | −94,310 円               |
| 購入レース v1 のみ        | 336 レース（+48,580 円） |
| 購入レース v2 のみ        | 305 レース（−36,890 円） |
| 両方購入レースの profit Δ | −8,840 円                |

詳細 CSV: [`defensive_race_diff.csv`](../../monitoring/stage1_deploy_remediation/defensive_race_diff.csv)

---

## 5. 解釈 · 次アクション

| 論点             | 内容                                                                                                   |
| ---------------- | ------------------------------------------------------------------------------------------------------ |
| joint 是正の効果 | 集中の暴走は **半減** した。回収率も小幅改善。**採用ゲートは未達**。                                   |
| 購入率目標       | deploy 校正 OOF 上では **10–30% 帯に入る候補が存在しない**。より厳しい spec / レース単位ゲートが必要。 |
| 守備             | 校正で買い目集合が入れ替わる構造問題は joint では未着手。v1 生 deploy とのハイブリッド検討は別途。     |
| 採用判断         | 本表は採用ゲート入力ではない。FPA004（OOF）水準への回帰は **未達**。                                   |

---

## 6. 再現

```bash
# 1–2. 集中 grid + 守備 diff（約 25 分 · 4961 レース × MILP）
uv run task analysis:stage1-deploy-remediation -- --skip-audit

# 3. FPA007 性能監査
uv run python scripts/run_five_presets_performance_audit.py \
  --lineup u4_production \
  --oof-path artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v2_for_audit.csv \
  --performance-test-start 2025-01-01 \
  --performance-test-end 2026-06-07 \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json \
  --review-id 20260614_u4_production_performance_audit_fpa007_deploy_joint
```
