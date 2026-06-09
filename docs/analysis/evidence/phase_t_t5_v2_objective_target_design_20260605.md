# Phase T T5-v2 — Objective / Target 設計

- generated_at: **2026-06-05**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- T5 v1 eval: [`phase_t_t5_dual_metric_eval_20260605.md`](./phase_t_t5_dual_metric_eval_20260605.md)
- T5-v1 診断: [`phase_t_t5_v1_failure_diagnostic_20260605.md`](./phase_t_t5_v1_failure_diagnostic_20260605.md)
- T2/T3 正本: [`phase_t_t2_target_expansion_20260605.md`](./phase_t_t2_target_expansion_20260605.md) · [`phase_t_t3_objective_redesign_20260605.md`](./phase_t_t3_objective_redesign_20260605.md)

## 0. Verdict

| 項目                    | 結果                                |
| ----------------------- | ----------------------------------- |
| **T5-v2 design status** | **COMPLETE**                        |
| **本命 pilot**          | **v2a** — 正残差検出（分類）        |
| **副 pilot**            | **v2b** — レース内 residual ranking |
| **後回し**              | **v2c** 校正 · **EXT-A** 特徴量     |
| **v1 Huber primary**    | **送客不可**（比較専用）            |

**要点**: v1 診断で **実装・符号・join は正常** と確定した。失敗原因は **Huber 回帰の平均回帰により r_hat が負一色**（正残差 recall 4.5%）である。EXT-A に直行せず、**検出目的の v2 objective** を先に固定する。

---

## 1. v1 診断からの分岐（確定）

| 診断                   | v1 結果                | 分岐                               |
| ---------------------- | ---------------------- | ---------------------------------- |
| residual 符号・join    | **PASS**               | v1 再実行不要                      |
| r_hat 分布             | **COLLAPSED_NEGATIVE** | objective 変更                     |
| sign hit (underpriced) | **0.018%**             | P4 定義は維持 · 閾値は v2 で再評価 |
| top-3 race recall      | **4.5%**               | v2 主指標に昇格                    |

**採用分岐**: **v2a** を第一 pilot · **v2b** を ablation 候補。

---

## 2. v2 objective map（固定）

| variant   | candidate_id                                 | target                          | loss                            | 役割                |
| --------- | -------------------------------------------- | ------------------------------- | ------------------------------- | ------------------- |
| **v2a**   | `t5_ft_pure_core_positive_residual_v2a`      | `positive_market_residual_win`  | weighted BCE / focal            | **primary pilot**   |
| v2a_aux   | `t5_ft_pure_core_positive_residual_top3_v2a` | `positive_market_residual_top3` | weighted BCE                    | auxiliary           |
| **v2b**   | `t5_ft_pure_core_residual_ranking_v2b`       | レース内 $r$ 順位               | LambdaRank · ListNet · pairwise | secondary pilot     |
| v2c       | —                                            | 校正レイヤ                      | temperature / isotonic          | **v2a/v2b 改善後**  |
| v1 legacy | `t5_ft_pure_core_huber_residual_v1`          | `market_residual_win`           | Huber                           | 比較専用 · 送客不可 |

特徴量は **FT-T-PURE-CORE のみ**（59 列 · layer1_pure）。**EXT-A は v2 pilot 通過後**。

---

## 3. v2a — Positive residual detection（本命）

### 3.1 Target 定義

| key                             | 式                                     | 既定閾値      |
| ------------------------------- | -------------------------------------- | ------------- |
| `positive_market_residual_win`  | $\mathbb{1}[y^{win} - p^{mkt} > \tau]$ | $\tau = 0.05$ |
| `positive_market_residual_top3` | $\mathbb{1}[y^{t3} - p^{mkt} > \tau]$  | $\tau = 0.05$ |

$p^{mkt}$ = T1 固定の **implied_prob_norm**。T2 residual 契約を継承する。

### 3.2 Loss

| 項目        | 値                                         |
| ----------- | ------------------------------------------ |
| primary     | **weighted binary cross-entropy**          |
| 正例重み    | 正例率の逆数（クリップ付き）               |
| 帯別重み    | T3 **L1** — 人気帯逆頻度正規化             |
| 正例フロア  | T3 **L2** — fold 内正例 ≥ 10%              |
| sensitivity | **focal loss** ($\gamma=2$) を ablation 可 |

**Huber 回帰は v2 primary に使わない** — 希少正残差で平均回帰しやすいため。

### 3.3 出力再構成（M1 評価用）

$$\hat{p}_i = \text{clip}\left(p^{mkt}_i + \alpha \cdot (\sigma(\hat{s}_i) - \bar{y}_{pos}),\ \epsilon,\ 1-\epsilon\right)$$

- $\hat{s}_i$ = 分類スコア（logit）
- $\bar{y}_{pos}$ = 訓練 fold の正残差基準率
- $\alpha$ 既定 **0.15**（pilot sensitivity で固定）

### 3.4 主評価指標（P4 代替）

| 指標                         | 説明                                    | pilot 下限 |
| ---------------------------- | --------------------------------------- | ---------: |
| **positive_residual_recall** | 真の正残差馬の検出率                    |  **≥ 15%** |
| **top-3 race recall**        | レース内 top-3 スコアが正残差馬を含む率 |  **≥ 20%** |
| **top-k precision@3**        | top-3 予測の正残差精度                  |  **≥ 10%** |
| **band lift**                | 人気帯別 · top-k の正残差率 − 市場基準  | 帯ごと報告 |

従来 P4（sign hit ≥ 55%）は **v1 Huber 専用**。v2 では上記 **検出系ゲート** に置き換える。

---

## 4. v2b — Residual ranking（副）

T3 secondary を v2 pilot に昇格可能とする。

| 項目     | 値                                                    |
| -------- | ----------------------------------------------------- |
| group    | `race_id`                                             |
| label    | 連続 $r = \text{clip}(y - p^{mkt},\ [-1,1])$          |
| loss     | **LambdaRank**（NDCG@3）· ListNet · pairwise logistic |
| 主指標   | top-k positive residual recall · NDCG@3               |
| 採用条件 | v2a が部分改善のみのとき **primary ablation**         |

---

## 5. v2c — Calibration（後回し）

| 項目       | 値                                                |
| ---------- | ------------------------------------------------- |
| タイミング | v2a/v2b で **検出ゲート通過後**                   |
| 対象       | ECE · Brier · 確率水準                            |
| 手法       | temperature scaling · isotonic（T5 既存校正契約） |
| 禁止       | **検出未改善のまま校正のみで GO**                 |

v1 は AUC 0.80 · ECE 0.059 と **検出失敗が本質** である。校正だけでは P4 / recall は直らない。

---

## 6. EXT-A の扱い

| 順序 | 工程                                    |
| ---: | --------------------------------------- |
|    1 | T5-v1 failure diagnostic ✅             |
|    2 | **v2 objective 設計** ✅（本 evidence） |
|    3 | **CORE + v2a 軽量 WF**                  |
|    4 | v2 検出改善 → **FT-T-PURE-EXT-A**       |
|    5 | 必要なら **v2c 校正**                   |

EXT-A を先に足すと、特徴量・target・loss・評価の切り分けが曖昧になる。**v2 pilot 通過が EXT-A の前提**。

---

## 7. 実行・送客ゲート

### 7.1 v2 pilot（T5 第2候補）

- 窓: `eval_2023_2024` · `eval_2024_2025`（T0 固定）
- `sealed_2026Q2` fit/tuning **禁止**
- leakage audit **0 件** 必須
- c8 は比較専用 · implied_norm 基準は T1 継承

### 7.2 T6-B 送客（変更なし）

v2 pilot が **検出ゲート + M1/M3** を満たした後、任意で v2c → **T-X1 再判定**。

---

## 8. 禁止事項

- EXT-A を v2 pilot 前に追加すること
- Huber residual v1 を primary として再送客すること
- 校正レイヤのみを v2 本命とすること
- validation ROI のみでの GO
- `sealed_2026Q2` での fit / tuning

---

## 9. 次アクション

1. `phase_t_t5_v2_pilot` 実装（v2a CORE 軽量 WF）
2. 評価 evidence: `phase_t_t5_v2_pilot_eval_YYYYMMDD`
3. 通過後 EXT-A 候補 TOML 起票

JSON 正本: `artifacts/monitoring/phase_t_t5_v2_objective_target_design_20260605.json`
