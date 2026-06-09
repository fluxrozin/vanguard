# Phase T T1 — Market Baseline Core

- generated_at: **2026-06-05**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- T0: [`phase_t_t0_eval_design_20260605.md`](./phase_t_t0_eval_design_20260605.md)
- R3 拡張元: [`phase_r_r3_market_baseline_20260605.md`](./phase_r_r3_market_baseline_20260605.md)

## 0. Verdict

| 項目             | 結果           |
| ---------------- | -------------- |
| **T1 status**    | **COMPLETE**   |
| **T-G2**         | **PASS**       |
| **T2 / T3 / T4** | **並行着手可** |

**要点**: 市場 baseline を「比較表」ではなく **新 L1 候補の採否中核ルール** として固定した。現行 **c8** は eval 窓で **implied_prob_norm より AUC が低い** — research baseline として維持し、本番候補にはしない。

---

## 1. Inputs

| 入力        | パス / 参照                                                                          |
| ----------- | ------------------------------------------------------------------------------------ |
| T0 評価設計 | [`phase_t_t0_eval_design_20260605.md`](./phase_t_t0_eval_design_20260605.md)         |
| Phase R R3  | [`phase_r_r3_market_baseline_20260605.md`](./phase_r_r3_market_baseline_20260605.md) |
| c8 OOF      | `artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band/`                     |
| l1 raw OOF  | `artifacts/baseline_q2_calibrated/c0_raw/`                                           |
| eval 窓     | `eval_2023_2024` · `eval_2024_2025`（**sealed_2026Q2 は不使用**）                    |

- stake_per_race_jpy: **3000**（R3 同型 · 単勝固定）

---

## 2. Baseline contract（固定）

| contract_key                 | 内容                                                                | R3 対応            |
| ---------------------------- | ------------------------------------------------------------------- | ------------------ |
| **market_favorite**          | 単勝 1 番人気 · 3000 円/レース                                      | `fav1_win`         |
| **market_top3**              | implied 上位 3 頭 · 1000 円×3/レース                                | `implied_top3_win` |
| **implied_prob_top1**        | 正規化 implied 1 位 · 3000 円/レース                                | `implied_top1_win` |
| **implied_prob_raw**         | **1/odds**（レース内未正規化）                                      | —                  |
| **implied_prob_norm**        | **レース内正規化 1/odds** — **採否スコアの市場基準**                | —                  |
| **market_rank**              | 人気順位 `popularity` — 帯分解                                      | —                  |
| **market_calibrated_simple** | 簡易校正 proxy（T1: implied_top1 ROI proxy · T2 で Platt 再定義可） | —                  |
| **l1_raw_current**           | Q2 **c0_raw** · I5 i2_0 系                                          | —                  |
| **c8_research_baseline**     | Q2 **c8** — **比較専用**                                            | —                  |
| **candidate_placeholder**    | T2–T4 新 L1（未学習）                                               | —                  |

---

## 3. Evaluation axes（固定）

| 軸                         | T1 での扱い                           |
| -------------------------- | ------------------------------------- |
| **race-wise**              | AUC · logloss · Brier · ECE（馬単位） |
| **popularity_band**        | 1 / 2-3 / 4-6 / 7-9 / 10+             |
| **odds_band**              | T2 以降（オッズ帯 EV 分解）           |
| **month**                  | Release B forward 到着後              |
| **score_decile**           | decile 単調性（win rate）             |
| **market_residual_bucket** | T2 market residual ターゲットと連動   |

---

## 4. Model metric comparison（eval 窓）

### 4.1 馬単位 — c8 vs l1_raw vs implied_norm

| 窓             | 实体                          |       AUC | ΔAUC vs implied_norm | Brier | ΔBrier vs implied |   ECE |
| -------------- | ----------------------------- | --------: | -------------------: | ----: | ----------------: | ----: |
| eval_2023_2024 | **implied_prob_norm**（市場） | **0.840** |                    — | 0.058 |                 — |     — |
| eval_2023_2024 | l1_raw_current                |     0.797 |           **-0.044** | 0.063 |            +0.005 |     — |
| eval_2023_2024 | **c8_research_baseline**      |     0.816 |           **-0.024** | 0.062 |            +0.004 | 0.012 |
| eval_2024_2025 | **implied_prob_norm**         | **0.843** |                    — | 0.058 |                 — |     — |
| eval_2024_2025 | l1_raw_current                |     0.791 |           **-0.052** | 0.064 |            +0.006 |     — |
| eval_2024_2025 | **c8_research_baseline**      |     0.815 |           **-0.028** | 0.062 |            +0.004 | 0.013 |

**解釈**: eval 窓では **市場正規化 implied が現行 L1/c8 より discriminative**。新 L1 は **M1–M3** を満たすまで T6-B / T-G6 に進めない。

### 4.2 c8 — 人気帯別 AUC vs implied_norm（eval_2023_2024 抜粋）

| 人気帯    |        c8 AUC | implied_norm AUC |                Δ |
| --------- | ------------: | ---------------: | ---------------: |
| 1         |         0.602 |            0.646 |       **-0.044** |
| 2-3       |         0.571 |            0.634 |           -0.063 |
| 4-6       | （JSON 正本） |    （JSON 正本） |           要監視 |
| 7-9 / 10+ | （JSON 正本） |    （JSON 正本） | R3 Q1 同型リスク |

診断 Q1（sealed_2026Q1）では pro_quint 標準が市場に負けた帯: **1, 4-6, 7-9, 10+**（R3 継承）。

---

## 5. Betting relevance comparison（単勝 3000 円/レース）

### 5.1 市場 baseline ROI（eval）

| 窓             | market_favorite | implied_top1 | market_top3 |
| -------------- | --------------: | -----------: | ----------: |
| eval_2023_2024 |           80.5% |        80.0% |       78.2% |
| eval_2024_2025 |           82.9% |        83.0% |       81.4% |

### 5.2 pro_quint 標準 vs 市場（参考 · 複合券種 BT）

| 窓                        | 最高 market ROI | pro_quint 標準 ROI | 単勝 baseline を上回るか |
| ------------------------- | --------------: | -----------------: | ------------------------ |
| eval_2023_2024            |           80.5% |         **100.9%** | Yes（参考）              |
| eval_2024_2025            |           83.0% |         **101.1%** | Yes（参考）              |
| sealed_2026Q1（診断のみ） |           73.6% |          **68.0%** | **No**                   |

**注意**: eval ROI だけでは採用しない（T0/T1 固定）。診断 Q1 で市場に負ける構造がある。

### 5.3 購入率 · 見送り

- T1 では **pro_quint 実行 BT は再跑しない**（新 L1 未作成）
- 購入率 · virtual no-bet は **T6-B / T5** で測定

---

## 6. Adoption rule for future L1（採否中核）

新 L1 候補は **T-X1（モデル viability）** で以下を満たすこと。満たさない候補は **T6-B / T-G6 に進めない**。

| ID     | ルール                                                               |
| ------ | -------------------------------------------------------------------- |
| **M1** | eval 結合で **AUC ≥ implied_prob_norm**（構造的劣化なし）            |
| **M2** | **ΔBrier vs implied_norm ≤ +0.005**（目安）                          |
| **M3** | **1 番人気帯**で AUC が market より **10pt 超の劣化なし**（R3 教訓） |
| **M4** | **ECE ≤ 0.015** かつ c8 比で校正が非悪化                             |
| **M5** | eval ROI > market は**参考のみ** — Release B/C は別ゲート            |

**c8**: **research baseline** — 本番候補・T6-B 合格の代理にならない。

**candidate_placeholder**: T2–T4 で学習した OOF を同一テンプレートに載せる。

---

## 7. Forbidden uses（T1 再確認）

1. **sealed_2026Q2** — Phase T fit/tuning · Release B/C 判定
2. **validation ROI のみ**での GO
3. **c9/c10/c11** 復活採用判断
4. **c8** を production candidate に戻す判断
5. 診断 Q1 を採用 GO/NO-GO に使用

---

## 8. Artifacts

| 種別             | パス                                                                 |
| ---------------- | -------------------------------------------------------------------- |
| 本 evidence      | 本書                                                                 |
| JSON             | `artifacts/monitoring/phase_t_t1_market_baseline_core_20260605.json` |
| 比較テンプレート | JSON 内 `adoption_rule.candidate_placeholder`                        |

---

## 9. Final decision

| 項目             | 判定                                               |
| ---------------- | -------------------------------------------------- |
| **T-G2**         | **PASS**                                           |
| **T2 / T3 / T4** | **並行着手可**                                     |
| **次工程**       | T2 target · T3 loss · T4 features（T1 契約に従う） |

JSON 正本: `artifacts/monitoring/phase_t_t1_market_baseline_core_20260605.json`
