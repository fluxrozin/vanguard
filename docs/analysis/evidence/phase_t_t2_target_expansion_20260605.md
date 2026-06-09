# Phase T T2 — Target Expansion

- generated_at: **2026-06-05**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- T0: [`phase_t_t0_eval_design_20260605.md`](./phase_t_t0_eval_design_20260605.md)
- T1: [`phase_t_t1_market_baseline_core_20260605.md`](./phase_t_t1_market_baseline_core_20260605.md)

## 0. Verdict

| 項目          | 結果           |
| ------------- | -------------- |
| **T2 status** | **COMPLETE**   |
| **T-G3**      | **PASS**       |
| **T3 / T4**   | **本格着手可** |

**要点**: 「勝ち馬を当てる」だけでは市場に構造的に勝てない（T1 所見）。T2 では **市場が過小評価している馬を検出する** ための target 契約と **market residual** 定義を正本化した。**新 L1 の学習は T3/T4 設計確定後**（本工程では行わない）。

---

## 1. Inputs

| 入力               | 参照                                                                                                     |
| ------------------ | -------------------------------------------------------------------------------------------------------- |
| T0 窓台帳          | eval 窓のみ中間ゲート · `sealed_2026Q2` は Phase T fit 禁止                                              |
| T1 市場 baseline   | `implied_prob_norm` = 採否スコア基準 · M1–M5                                                             |
| 現行 L1 教師       | `target_win`（`build_training_dataset`）                                                                 |
| 既存 residual 実験 | `scripts/strategy1_dirt_poc.py` · `phase_a_backtest.py`（`pred - implied` 閾値ベット）                   |
| Layer1 仕様        | [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) — 市場列は Decision 側が原則 |

eval 窓 OOF: `artifacts/baseline/oof_predictions_2023_2024.csv` · `..._2024_2025.csv`

---

## 2. Target candidates（列挙）

| key                      | 定義（馬単位）                                                 | 役割案      | T2 判定  |
| ------------------------ | -------------------------------------------------------------- | ----------- | -------- |
| **win**                  | `post_final_position == 1`                                     | diagnostic  | 比較用   |
| **top2**                 | 着順 ≤ 2                                                       | auxiliary   | 候補     |
| **top3**                 | 着順 ≤ 3                                                       | diagnostic  | 比較用   |
| **place**                | `target_show`（複勝圏）または着順 ≤ 3                          | auxiliary   | 候補     |
| **rank**                 | レース内着順 `post_final_position`                             | secondary   | 採用     |
| **pairwise_ranking**     | 同一レース内の馬対 $(i,j)$: $y_{ij}=1$ iff $i$ が $j$ より上位 | secondary   | 採用     |
| **market_residual_win**  | $r^{win}_i = y^{win}_i - p^{mkt}_i$                            | **primary** | **採用** |
| **market_residual_top3** | $r^{t3}_i = y^{t3}_i - p^{mkt}_i$                              | **primary** | **採用** |
| **exact_order**          | 着順そのもの（多クラス）                                       | non-primary | **棄却** |
| **ticket_outcome**       | 馬券的中（複合券種）                                           | non-primary | **棄却** |

$p^{mkt}_i$ = T1 固定の **implied_prob_norm**（レース内 $\sum_i p^{mkt}_i = 1$）。未正規化 **implied_prob_raw** は補助指標のみ。

---

## 3. Market residual contract（固定）

### 3.1 定義

| 記号         | 式                                            | 説明                                |
| ------------ | --------------------------------------------- | ----------------------------------- |
| $y^{win}_i$  | $\mathbb{1}[\text{1着}]$                      | 単勝的中教師                        |
| $y^{t3}_i$   | $\mathbb{1}[\text{3着以内}]$                  | 複勝圏近似教師                      |
| $p^{raw}_i$  | $1/\text{odds}_i$                             | 未正規化                            |
| $p^{mkt}_i$  | $p^{raw}_i / \sum_j p^{raw}_j$                | **採否・残差の市場基準**（T1 固定） |
| $r^{win}_i$  | $y^{win}_i - p^{mkt}_i$                       | **主 residual（単勝）**             |
| $r^{t3}_i$   | $y^{t3}_i - p^{mkt}_i$                        | **主 residual（3着内）**            |
| $z^{rank}_i$ | $(N - \text{pos}_i + 1)/N$ または逆順位スコア | レース内順位教師（連続化）          |

**解釈**: $r > 0$ は「市場 implied より実績が良い」= **過小評価**のシグナル。学習・評価では **$r$ または $\hat{r}$** を主に見る。

### 3.2 eval 窓診断（人気なぞり検証）

| 窓             | $\rho$(win, 人気) | $\rho$(win, implied_norm) | $\rho$($r^{win}$, 人気) |
| -------------- | ----------------: | ------------------------: | ----------------------: |
| eval_2023_2024 |            -0.294 |                     0.308 |                   0.654 |
| eval_2024_2025 |            -0.297 |                     0.309 |                   0.651 |

- **win 単体**は市場 implied と正の相関（≈0.31）— 人気1番を当てるだけでは M1 を満たしにくい（T1 と整合）。
- **$r^{win}$** は人気と強い相関が残る — **帯別・残差閾値**で過小評価馬を切り出す（T3/T5 で評価）。

1番人気の勝率・3着内率（eval_2023_2024）: 勝率 **33.9%** · 3着内 **64.9%**（JSON 正本）。

### 3.3 バケット（T1 軸連動）

| bucket_key               | 用途                                                 |
| ------------------------ | ---------------------------------------------------- |
| `market_residual_bucket` | $r^{win}$ または $\hat{r}^{win}$ の分位（5–10 分位） |
| `popularity_band`        | T1 固定（1 / 2-3 / 4-6 / 7-9 / 10+）                 |
| `odds_band`              | T4 以降 EV 分解                                      |

---

## 4. Role separation（primary / secondary / diagnostic）

| 役割            | target                                             | 理由                                             |
| --------------- | -------------------------------------------------- | ------------------------------------------------ |
| **primary**     | **market_residual_win** · **market_residual_top3** | 市場過小評価の検出が Phase T の目的              |
| **secondary**   | **race-wise rank** · **pairwise_ranking**          | レース内相対比較 · LambdaRank/ListNet 前提（T3） |
| **diagnostic**  | **win** · **top3** raw                             | c8 · l1_raw · implied_norm との比較（T1 M1–M5）  |
| **auxiliary**   | **top2** · **place**                               | 主 residual の頑健性確認                         |
| **non-primary** | **exact_order** · **ticket_outcome**               | ノイズ大 · 執行層（T6）で扱う                    |

**最短リリース方針**: primary は **2 本（win/top3 residual）** に絞る。secondary は **rank + pairwise** のみ。広げすぎない。

---

## 5. Rejection criteria（市場なぞり棄却）

以下を満たす target / 学習設定は **T3 以降も採用しない**。

| ID     | ルール                                                                                 |
| ------ | -------------------------------------------------------------------------------------- |
| **R1** | **人気順位をそのまま教師**にする（`target = 1/popularity` 等）— 市場 baseline の再実装 |
| **R2** | **win 単体のみ**で GO 判断 — T1 で implied_norm に AUC 劣後                            |
| **R3** | eval 窓で **$\rho(\hat{y}, \text{popularity}) > 0.85$** — 人気なぞり（T-X1 で再検査）  |
| **R4** | **1 番人気帯**の AUC が market より **10pt 超劣化**（M3 継承）                         |
| **R5** | **validation ROI のみ**で target 採用                                                  |
| **R6** | **exact_order / 券種 outcome** を Layer1 主 target にする                              |

**T2 時点の棄却確定**: `exact_order` · `ticket_outcome` · 人気順コピー教師。

---

## 6. Handoff to T3（loss 設計入力）

| target                  | 推奨 loss（T3 で確定）                                      | 備考                                 |
| ----------------------- | ----------------------------------------------------------- | ------------------------------------ |
| market_residual_win     | **Huber / MAE on $r^{win}$** または binary-on-residual-sign | 外れ値耐性                           |
| market_residual_top3    | 同上（$r^{t3}$）                                            | top3 は陽性率が高い                  |
| race-wise rank          | **LambdaRank / ListNet**（group=`race_id`）                 | 現行 `run_walk_forward_ranking` 延長 |
| pairwise_ranking        | **pairwise logistic** / RankNet                             | レース内ペアサンプリング             |
| win / top3 (diagnostic) | binary logloss                                              | **比較用のみ** · 採用主軸にしない    |
| 校正                    | **calibration-aware**（ECE · M4）                           | 出力は $p^{mkt}+\hat{r}$ 再構成可    |

**T3 必須出力**: 各 target ↔ loss の 1:1 マップ · race-wise `group` 定義 · residual のクリップ範囲（例: $r \in [-1,1]$）。

---

## 7. Handoff to T4（特徴量要求）

residual 検出に **必須カテゴリ**（as-of · リーク禁止）:

| カテゴリ             | 例                                     | 理由                   |
| -------------------- | -------------------------------------- | ---------------------- |
| **市場・オッズ時点** | t−30 implied · 人気変動 · オッズフロー | $p^{mkt}$ のずれを説明 |
| **能力・フォーム**   | 近走 · 上がり · ペース · 休養          | 市場未織り込み能力     |
| **条件適性**         | 距離 · 馬場 · コース · 斤量 · 枠       | 帯別劣化（M3）対策     |
| **レース文脈**       | 頭数 · クラス · ペースシナリオ         | rank / pairwise の文脈 |

**Layer1 純粋レーン**: 上記のうち **確定後オッズ・配当**は入力禁止（`layer1-decision-layer-spec.md`）。市場列は **発走前スナップ**のみ。

**T4 並行可**: 棚卸し · リーク監査準備 — **target 依存の採用判断は T2 後（本 PASS 以降）**。

---

## 8. Forbidden uses（再確認）

1. **sealed_2026Q2** — Phase T fit / tuning / Release B/C
2. **validation ROI のみ**での target GO
3. **c8/c9/c10/c11** 復活に伴う target 巻き戻し
4. **T2 内での新 L1 本格学習**（target 契約のみ）
5. 診断 Q1 を target 選定の GO に使用

---

## 9. Artifacts

| 種別        | パス                                                             |
| ----------- | ---------------------------------------------------------------- |
| 本 evidence | 本書                                                             |
| JSON 正本   | `artifacts/monitoring/phase_t_t2_target_expansion_20260605.json` |
| 入力 OOF    | `artifacts/baseline/oof_predictions_2023_2024.csv` 等            |

---

## 10. Final decision

| 項目       | 判定                                            |
| ---------- | ----------------------------------------------- |
| **T-G3**   | **PASS**                                        |
| **T3**     | **本格着手可**（loss ↔ target マップ）          |
| **T4**     | **本格着手可**（特徴量契約 · 棚卸し並行継続可） |
| **次工程** | T3 objective · T4 features · その後 T5 二階評価 |

JSON 正本: `artifacts/monitoring/phase_t_t2_target_expansion_20260605.json`
