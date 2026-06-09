# Phase T T5 — Dual Metric Eval (Model Gate)

- generated_at: **2026-06-05**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- T0–T4: [`phase_t_t0_eval_design_20260605.md`](./phase_t_t0_eval_design_20260605.md) · [`phase_t_t4_feature_redesign_20260605.md`](./phase_t_t4_feature_redesign_20260605.md)

## 0. Verdict

| 項目          | 結果                                 |
| ------------- | ------------------------------------ |
| **T5 status** | **COMPLETE** (第一候補 **MODEL_NG**) |
| **T-X1**      | **NG**                               |
| **T6-B 送客** | **不可** (`t6_b_candidate_ids` 空)   |

**要点**: preflight・学習・評価まで完走。**市場 implied に AUC で未達 (M1)** · **過小評価符号捕捉失敗 (P4)** · **ECE 超過 (M4)**。人気コピーは **ρ(r̂,人気)≈0.71** で P3 は通過したが、**正残差を拾えていない**。T6-B には送客しない。

**注意**: T5 は**モデル指標のみ**。馬券 ROI 単独 GO は禁止 (T6-B / T-G6)。

---

## 1. Inputs

| 入力           | 参照                                     |
| -------------- | ---------------------------------------- |
| T4 feature set | **FT-T-PURE-CORE** (59 列 · layer1_pure) |
| T3 objective   | Huber δ=0.1 · $\hat{p}=p^{mkt}+\hat{r}$  |
| T1 ゲート      | M1–M5                                    |
| T3 送客        | P1–P6                                    |
| c8             | research baseline 比較のみ               |
| eval 窓        | `eval_2023_2024` · `eval_2024_2025`      |

---

## 2. Candidate

| 項目               | 値                                             |
| ------------------ | ---------------------------------------------- |
| **candidate_id**   | `t5_ft_pure_core_huber_residual_v1`            |
| **feature_set_id** | `FT-T-PURE-CORE`                               |
| **target_set**     | `market_residual_win` + `market_residual_top3` |
| **objective**      | `huber_delta_0_1`                              |
| **lane**           | `layer1_pure_to_residual_second_stage`         |
| **release_scope**  | `model_metric_only` (Release B 候補ではない)   |

TOML: `configs/backtest/phase_t_t5_ft_pure_core_huber_residual_v1.toml`

---

## 3. Preflight

| チェック                   | 結果     |
| -------------------------- | -------- |
| feature set FT-T-PURE-CORE | **PASS** |
| target residual win/top3   | **PASS** |
| Huber δ=0.1                | **PASS** |
| layer1_pure                | **PASS** |
| banned violations          | **0 件** |
| leakage guard (契約)       | **PASS** |
| sealed_2026Q2 不使用       | **PASS** |

`n_feature_columns`: **59**

---

## 4. Training / OOF

| 項目      | 値                                                              |
| --------- | --------------------------------------------------------------- |
| 期間      | 2023-04-01 〜 2025-02-23                                        |
| 行数      | **57,186** (eval 結合)                                          |
| レース数  | **4,198** (race-wise AUC)                                       |
| fold_size | 21 日                                                           |
| OOF 正本  | `artifacts/baseline_phase_t/t5_ft_pure_core_huber_residual_v1/` |

---

## 5. Combined eval metrics (eval 窓結合)

| 指標              |      候補 | implied_norm | Δ / 備考               |
| ----------------- | --------: | -----------: | ---------------------- |
| **AUC**           |     0.800 |        0.841 | **-0.042** (M1 **NG**) |
| **race-wise AUC** |     0.787 |            — | —                      |
| **Brier**         |    0.0613 |       0.0579 | +0.0034 (M2 **PASS**)  |
| **logloss**       |     0.357 |            — | —                      |
| **ECE**           | **0.059** |            — | M4 **NG** (上限 0.015) |
| **ρ(r̂,人気)**     | **0.712** |            — | P3 **PASS** (≤0.75)    |
| **sign hit**      | **0.02%** |            — | P4 **NG** (下限 55%)   |
| **residual MAE**  |     0.102 |            — | —                      |
| **Huber loss**    |    0.0077 |            — | —                      |

### 5.1 窓別 AUC

| 窓             | 候補 AUC | implied_norm | c8 AUC | c8 比    |
| -------------- | -------: | -----------: | -----: | -------- |
| eval_2023_2024 |    0.795 |        0.840 |  0.816 | **負け** |
| eval_2024_2025 |    0.805 |        0.843 |  0.815 | **負け** |

### 5.2 人気帯別 ΔAUC (結合)

| 帯  | ΔAUC vs implied | 判定     |
| --- | --------------: | -------- |
| 1   |      **+0.008** | 非劣     |
| 2-3 |          -0.004 | ほぼ同等 |
| 4-6 |          -0.044 | 劣化     |
| 7-9 |          -0.121 | 大幅劣化 |
| 10+ |          -0.266 | 大幅劣化 |

**構造的優位**: 1番人気帯のみ明確 — **全体 M1 は未達**。

### 5.3 decile

- win rate 単調性: **PASS** (非減少)

---

## 6. M1–M5 / P1–P6

| ルール | 結果     | 理由                            |
| ------ | -------- | ------------------------------- |
| **M1** | **NG**   | ΔAUC vs implied_norm **-0.042** |
| **M2** | PASS     | ΔBrier +0.0034 ≤ 0.005          |
| **M3** | PASS     | 1番人気帯 ΔAUC +0.008           |
| **M4** | **NG**   | ECE **0.059** > 0.015           |
| **M5** | 参考のみ | —                               |
| **P1** | PASS     | objective 契約準拠              |
| **P2** | PASS     | M 評価実施                      |
| **P3** | PASS     | ρ=0.712 ≤ 0.75                  |
| **P4** | **NG**   | sign hit **≈0%**                |
| **P5** | PASS     | 帯別報告済み                    |
| **P6** | PASS     | win_raw primary ではない        |

---

## 7. T-X1 / T6-B

| 項目              | 判定                                                          |
| ----------------- | ------------------------------------------------------------- |
| **T-X1**          | **NG**                                                        |
| **T6-B 送客候補** | **なし**                                                      |
| **次アクション**  | FT-T-PURE-EXT-A/B または objective/校正の再設計後に T5 再実行 |

**所見**: Huber residual v1 は **人気コピーは抑えめ**だが、**市場過小評価馬の正符号をほぼ検出できていない**。$\hat{r}$ が正になるケースが少なく、二段推論 $\hat{p}$ も implied を上回りにくい。

---

## 8. Forbidden uses (再確認)

1. sealed_2026Q2 — 未使用
2. validation ROI のみ GO — 未実施
3. c8 本番候補化 — なし
4. 馬券指標での T5 判定 — なし

---

## 9. Artifacts

| 種別        | パス                                                                                    |
| ----------- | --------------------------------------------------------------------------------------- |
| 本 evidence | 本書                                                                                    |
| JSON        | `artifacts/monitoring/phase_t_t5_dual_metric_eval_20260605.json`                        |
| OOF full    | `artifacts/baseline_phase_t/t5_ft_pure_core_huber_residual_v1/oof_predictions_full.csv` |
| OOF eval    | `.../oof_predictions_eval_2023_2024.csv` · `..._2024_2025.csv`                          |
| 実行        | `uv run task analysis:run-phase-t-t5-dual-metric`                                       |

---

## 10. Final decision

| 項目            | 判定                                  |
| --------------- | ------------------------------------- |
| **T5 工程**     | **COMPLETE** (評価完走)               |
| **T-X1**        | **NG**                                |
| **T6-B**        | **送客候補なし**                      |
| **第一候補 v1** | **MODEL_NG** — 設計は正しいが指標未達 |

JSON 正本: `artifacts/monitoring/phase_t_t5_dual_metric_eval_20260605.json`
