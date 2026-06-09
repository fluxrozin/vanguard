# Phase T T3 — Objective Redesign

- generated_at: **2026-06-05**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- T0: [`phase_t_t0_eval_design_20260605.md`](./phase_t_t0_eval_design_20260605.md)
- T1: [`phase_t_t1_market_baseline_core_20260605.md`](./phase_t_t1_market_baseline_core_20260605.md)
- T2: [`phase_t_t2_target_expansion_20260605.md`](./phase_t_t2_target_expansion_20260605.md)

## 0. Verdict

| 項目          | 結果                          |
| ------------- | ----------------------------- |
| **T3 status** | **COMPLETE**                  |
| **T-G4**      | **PASS**                      |
| **T4**        | **feature contract 確定可**   |
| **T5**        | **モデル指標評価 着手準備可** |

**要点**: T2 で **residual と人気の相関 ≈ +0.65** が残る。T3 では **Huber/MAE + レース内正規化 + 帯別評価 + 人気コピー検出** で、market residual を学習しつつ **市場人気コピーに戻らない** objective を正本化した。**本工程では新 L1 を学習しない**（loss 契約のみ）。

---

## 1. Inputs

| 入力           | 参照                                                                |
| -------------- | ------------------------------------------------------------------- |
| T0 窓          | eval のみ中間 · `sealed_2026Q2` 禁止                                |
| T1 採否        | M1–M5 · `implied_prob_norm` 基準                                    |
| T2 target      | primary = residual win/top3 · secondary = rank/pairwise             |
| c8 research    | 比較専用 · eval で implied_norm より AUC 劣後（T1）                 |
| 既存ランキング | `model.py` — `LGBMRanker(objective="lambdarank")` · `race_id` group |

T2 診断（eval 結合）: $\rho(r^{win}, \text{popularity}) \approx 0.65$ — **放っておくと residual モデルも人気構造をなぞる**。

---

## 2. Objective map（固定）

| target                   | loss（採用）                                     | 役割        | primary?  |
| ------------------------ | ------------------------------------------------ | ----------- | --------- |
| **market_residual_win**  | **Huber**（$\delta=0.1$）· MAE を sensitivity 用 | 回帰        | **Yes**   |
| **market_residual_top3** | **Huber**（同上）                                | 回帰        | **Yes**   |
| **racewise_rank**        | **LambdaRank**（NDCG@k）· ListNet は ablation 可 | リスト wise | secondary |
| **pairwise_ranking**     | **pairwise logistic** · hinge は ablation 可     | ペア wise   | secondary |
| **win_raw**              | binary **logloss**                               | diagnostic  | **No**    |
| **top3_raw**             | binary **logloss**                               | diagnostic  | **No**    |

**出力再構成**: $\hat{p}_i = \text{clip}(p^{mkt}_i + \hat{r}_i,\ \epsilon,\ 1-\epsilon)$ → T1 の M1/M2/M4 評価に載せる。

**win_raw / top3_raw を primary にしない** — T1 で市場 implied に AUC 劣後する経路に戻る。

### 2.1 Huber（primary residual）

| 項目     | 値                                                                           |
| -------- | ---------------------------------------------------------------------------- |
| 教師     | $r = y - p^{mkt}$（T2 固定）                                                 |
| クリップ | $r \in [-1,\ 1]$（学習前）                                                   |
| $\delta$ | **0.1**（eval 窓で sensitivity · 固定）                                      |
| 実装     | LightGBM `objective="huber"` または sklearn HuberRegressor + レース group CV |

### 2.2 LambdaRank（secondary rank）

| 項目       | 値                                                |
| ---------- | ------------------------------------------------- |
| group      | `race_id`                                         |
| label      | 着順を gain に変換（1着=高 gain）                 |
| metric     | **NDCG@3** · MAP@3（T5 報告）                     |
| 正本コード | `_build_lgbm_ranker` · `run_walk_forward_ranking` |

### 2.3 Pairwise（secondary）

| 項目     | 値                                                               |
| -------- | ---------------------------------------------------------------- |
| サンプル | 同一 `race_id` 内の $(i,j)$ · $y_{ij}=1$ iff $i$ が上位          |
| loss     | logistic: $\log(1+\exp(-(\hat{s}_i-\hat{s}_j)\cdot(2y_{ij}-1)))$ |
| 上限     | レースあたりペア数 cap（過学習防止）                             |

### 2.4 Diagnostic logloss

- **比較用のみ** — c8 · l1_raw · implied_norm との AUC/Brier 表（T1 テンプレート）
- **T5/T6-B 送客条件には使わない**

---

## 3. Residual-specific constraints（人気コピー制御）

### 3.1 問題の正体

| 信号                             | eval 窓の目安           | 意味                     |
| -------------------------------- | ----------------------- | ------------------------ |
| $\rho(r^{win}, \text{pop})$      | **≈ +0.65**             | 残差教師自体が人気と連動 |
| $\rho(\hat{r}, \text{pop})$ 上限 | **≤ 0.75**（T5 で計測） | 予測残差が人気なぞり     |
| $\rho(\hat{p}, \text{pop})$ 棄却 | **> 0.85**（T2 R3）     | 人気コピー確定棄却       |

### 3.2 学習・サンプリング制御（固定）

| ID     | 制御                 | 内容                                                                                                  |
| ------ | -------------------- | ----------------------------------------------------------------------------------------------------- |
| **L1** | **帯別損失重み**     | 人気帯（1 / 2-3 / 4-6 / 7-9 / 10+）ごとに Huber 重みを逆人数比で正規化（1番人気帯の過剰勾配を抑える） |
| **L2** | **残差符号バランス** | 各 fold で $r>0$（過小評価）サンプルの最低比率 **≥ 15%** を維持                                       |
| **L3** | **市場特徴の除外**   | Layer1 純粋レーンでは $p^{mkt}$・人気・オッズを **入力特徴に入れない**（教師にのみ使用）              |
| **L4** | **二段推論**         | 推論時 $\hat{p}=p^{mkt}+\hat{r}$ — 市場を明示的ベースに残す（暗黙コピーを防ぐ）                       |
| **L5** | **帯別 promotion**   | 1番人気帯で M3 違反 · 4-6/7-9/10+ で市場より **>10pt AUC 劣化** → 候補棄却                            |

### 3.3 Underpriced horse detection（評価固定）

| チェック                | 定義                                                         | PASS 目安（T5）                     |
| ----------------------- | ------------------------------------------------------------ | ----------------------------------- |
| **sign hit**            | $r^{win}>0.05$ の馬で $\hat{r}>0$ の率                       | **> 55%**（eval 結合）              |
| **top-k residual rank** | レース内 $\hat{r}$ 上位 $k$ に実際の勝ち馬/3着内が含まれる率 | 市場 top1 より **+2pt** 以上        |
| **band lift**           | 4-6 / 7-9 帯の race-wise AUC                                 | implied_norm 比 **非劣**（M3 継承） |

### 3.4 Overfit to favorite band

- 学習 loss が 1番人気帯に集中すると eval ROI は見えても **診断 Q1 帯で崩れる**（T1/R3）
- T5 では **帯別 Huber 平均** と **1番人気帯 AUC 下限** を必須報告

---

## 4. Race-wise design

| 項目                 | 契約                                                                        |
| -------------------- | --------------------------------------------------------------------------- |
| **正規化**           | レース内で $\hat{r}$ または $\hat{s}$ を z-score または softmax（確率化時） |
| **group split**      | WF は **日付単位** · group=`race_id` は学習内のみ                           |
| **per-race ranking** | 各レースで $\hat{r}$ 降順 · top-k residual 馬を候補化                       |
| **top-k**            | **k=3** を T5 既定（top3 residual との整合）                                |
| **禁止**             | レース横断で raw score を閾値化（頭数バイアス）                             |

---

## 5. Evaluation metrics（T5 第1関門）

| 区分             | 指標                                                          |
| ---------------- | ------------------------------------------------------------- |
| **residual**     | Huber loss · MAE · $\rho(\hat{r},\text{pop})$ · sign hit rate |
| **ranking**      | NDCG@3 · MAP@3 · Spearman($\hat{s}$, 着順)                    |
| **calibration**  | Brier · ECE · $\Delta$Brier vs implied_norm（M2）             |
| **market delta** | race-wise AUC vs implied_norm（M1）                           |
| **band delta**   | 人気帯別 AUC · オッズ帯（T4 後）                              |
| **diagnostic**   | win/top3 raw の logloss/AUC（参考）                           |

**c8 参考**（eval_2023_2024）: $\rho(\text{pred\_proba}, \text{popularity}) \approx -0.88$ — 人気とは強い結合があるが **M1 未達** のため採用不可。

---

## 6. Candidate promotion rule

### 6.1 T5（モデル viability · T-X1）に送れる条件

候補は **eval 窓結合**で以下を**すべて**満たすこと。

| ID     | 条件                                                          |
| ------ | ------------------------------------------------------------- |
| **P1** | T3 objective map に従い学習（primary = Huber residual）       |
| **P2** | M1–M5（T1）— 特に AUC ≥ implied_norm · $\Delta$Brier ≤ +0.005 |
| **P3** | $\rho(\hat{r}, \text{pop}) \leq 0.75$                         |
| **P4** | sign hit rate ≥ **55%**（$r^{win}>0.05$ 帯）                  |
| **P5** | 帯別 AUC — M3 違反なし                                        |
| **P6** | win_raw primary で学習した候補は **送客不可**                 |

### 6.2 T6-B に送れない条件（T3 時点で固定）

| 条件                               | 理由                   |
| ---------------------------------- | ---------------------- |
| P2 未達                            | 市場構造に勝てない     |
| P3 超過                            | 人気コピー             |
| diagnostic-only 学習               | 採用主軸外             |
| sealed_2026Q2 で調整した loss/閾値 | 封印汚染               |
| c8 を候補の代理合格                | research baseline のみ |

**T6-B / 馬券 ROI** は T5 PASS 後 · T6-B 専用ゲート（T0/T1 M5）。

---

## 7. Forbidden uses

1. **sealed_2026Q2** — fit · tuning · loss $\delta$ 調整 · Release B/C
2. **validation ROI のみ**での objective GO
3. **c8/c9/c10/c11** 復活に伴う loss 巻き戻し
4. **holdout 結果を見た target/loss の後修正**
5. **T3 内での新 L1 本格学習**（契約固定のみ）
6. **win_raw / top3_raw を primary objective にすること**

---

## 8. Artifacts

| 種別             | パス                                                               |
| ---------------- | ------------------------------------------------------------------ |
| 本 evidence      | 本書                                                               |
| JSON 正本        | `artifacts/monitoring/phase_t_t3_objective_redesign_20260605.json` |
| objective config | JSON 内 `objective_map` · `popularity_leakage_control`             |
| T2 入力          | `artifacts/monitoring/phase_t_t2_target_expansion_20260605.json`   |

---

## 9. Final decision

| 項目       | 判定                                                 |
| ---------- | ---------------------------------------------------- |
| **T-G4**   | **PASS**                                             |
| **T4**     | **feature contract 確定可**（T3 objective を受ける） |
| **T5**     | **着手準備可**（P1–P6 · 指標 §5）                    |
| **次工程** | T4 as-of 契約 · T5 二階評価第1関門                   |

JSON 正本: `artifacts/monitoring/phase_t_t3_objective_redesign_20260605.json`
