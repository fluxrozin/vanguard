# Phase T T4 — Feature Redesign and As-of Contract

- generated_at: **2026-06-05**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- T0: [`phase_t_t0_eval_design_20260605.md`](./phase_t_t0_eval_design_20260605.md)
- T1: [`phase_t_t1_market_baseline_core_20260605.md`](./phase_t_t1_market_baseline_core_20260605.md)
- T2: [`phase_t_t2_target_expansion_20260605.md`](./phase_t_t2_target_expansion_20260605.md)
- T3: [`phase_t_t3_objective_redesign_20260605.md`](./phase_t_t3_objective_redesign_20260605.md)

## 0. Verdict

| 項目          | 結果                      |
| ------------- | ------------------------- |
| **T4 status** | **COMPLETE**              |
| **T-G5**      | **PASS**                  |
| **T5**        | **モデル指標評価 着手可** |

**要点**: 強い特徴を増やすより、**どの情報をどの時点でどのレーンに入れてよいか**を固定した。市場列は捨てず、**Layer1 pure には入れない** — baseline / residual / 二段推論 / ゲートでのみ使用する。

---

## 1. Inputs

| 入力       | 参照                                                                                               |
| ---------- | -------------------------------------------------------------------------------------------------- |
| T0         | eval 窓 · `sealed_2026Q2` fit 禁止                                                                 |
| T1         | `implied_prob_norm` · M1–M5                                                                        |
| T2         | residual 教師 $r = y - p^{mkt}$                                                                    |
| T3         | Huber residual · L3 市場列 Layer1 禁止 · $\hat{p}=p^{mkt}+\hat{r}$                                 |
| 禁止 JSON  | `configs/layer1_pure/banned_feature_columns.json`                                                  |
| オッズ時点 | [`odds-time-pipeline-design.md`](../../spec/odds-time-pipeline-design.md) · `oof_odds_contract.py` |
| R4 監査    | t6_native 12 列 — **Phase T 新 L1 の pure 入力には載せない**                                       |

---

## 2. Feature lane contract（4 レーン）

| レーン                    | ID                     | 用途                                 | 市場列                   |
| ------------------------- | ---------------------- | ------------------------------------ | ------------------------ |
| **Layer1 pure**           | `lane_l1_pure`         | 新 L1 の**唯一の学習入力**           | **禁止**                 |
| **Market baseline**       | `lane_market_baseline` | T1 比較 · implied_norm · market_rank | **許可（as-of のみ）**   |
| **Residual construction** | `lane_residual_label`  | $r=y-p^{mkt}$ 教師組み立て           | **許可（ラベル側のみ）** |
| **Second-stage combine**  | `lane_second_stage`    | $\hat{p}=p^{mkt}+\hat{r}$ · T5 採否  | **許可（推論合成）**     |

```text
[DB / 過走 / 条件] ──→ lane_l1_pure ──→ Huber( r_hat )
                                              │
[p_mkt as-of] ──→ lane_market_baseline ───────┼──→ lane_second_stage → p_hat
[y, p_mkt] ──→ lane_residual_label (教師 r) ──┘
```

**禁止**: `lane_l1_pure` に `implied_prob_norm` · `market_rank` · t6_native 12 列を直接入れる（T3 L3）。

---

## 3. Allowed feature groups（Layer1 pure）

| カテゴリ                        | 例（列名は WF 生成に依存）                              | T5 set          |
| ------------------------------- | ------------------------------------------------------- | --------------- |
| **horse form**                  | 近走着順 · 上がり · タイム差 · 脚質 proxy               | CORE + EXT      |
| **course / distance / surface** | 距離 · 馬場 · コース · 適性スコア                       | CORE + EXT      |
| **pace / running style**        | ペースシナリオ（**馬単位に落とした非市場 proxy のみ**） | EXT             |
| **race composition**            | 頭数 · クラス · グレード · 季節                         | CORE            |
| **jockey / trainer**            | TE · 騎手厩舎コード                                     | CORE            |
| **weight / draw / class**       | 斤量 · 枠 · 馬齢 · 性別                                 | CORE            |
| **rest / rotation**             | `interval_days` · 休養明け                              | CORE（L1-1 鎖） |
| **historical aggregates**       | 過去 N 走集計（**当該レース以前のみ**）                 | EXT             |

**参照ベースライン（既存）**: `layer1_pure_wf_l1_1_i2` — **59 列** · 禁止 JSON **0 件**（[`layer1_pure_wf_l1_1_20260602.md`](./layer1_pure_wf_l1_1_20260602.md)）。

---

## 4. Market feature handling（Layer1 pure 外）

| 特徴 / 量                     | レーン                                  | 時点            | 備考                                             |
| ----------------------------- | --------------------------------------- | --------------- | ------------------------------------------------ |
| `implied_prob_raw`            | baseline · residual                     | **pre_race t6** | 1/odds                                           |
| `implied_prob_norm`           | baseline · residual · combine           | **pre_race t6** | T1 採否基準                                      |
| `market_rank` / `popularity`  | baseline · gate                         | **pre_race t6** | 帯分解（T1）                                     |
| `odds_movement` / `odds_flow` | **Decision / gate のみ**（T5 ablation） | pre_race 履歴   | Layer1 pure **禁止**                             |
| `log_odds_t6` 等 t6_native 12 | **禁止（L1 pure）**                     | t6              | R4 で I5 に載った市場代理 — 新 L1 は再導入しない |
| `settlement_odds`             | **禁止（入力）**                        | 確定後          | 決済参照のみ（`oof_odds_contract`）              |

t6_native 12 列（R4 正本）: `log_odds_t6` · `implied_prob_t6` · `popularity_t6` · … · `extra_eval_x_odds_rank_t6` — **lane_market_baseline の比較表には載せ可**、**lane_l1_pure 不可**。

---

## 5. As-of contract（時刻の正本）

| フィールド                       | 定義                                                                      |
| -------------------------------- | ------------------------------------------------------------------------- |
| **race_start_time**              | 発走時刻（DB `race_start`）                                               |
| **odds_snapshot_time**           | 採用オッズの観測時刻 = 発走 − `minutes_before_start`                      |
| **available_at_prediction_time** | 特徴量が観測可能な最遅時刻 ≤ **odds_snapshot_time**（原則同一 t6 バンド） |
| **feature_generated_at**         | 特徴パイプラインの計算完了時刻（監査用）                                  |
| **forbidden**                    | 発走後 · 確定後のオッズ更新 · 着順反映後の人気再計算                      |

### 5.1 オッズ列の二系統（継承）

| 列                                          | 用途                            | Phase T          |
| ------------------------------------------- | ------------------------------- | ---------------- |
| `pre_race_odds_t6`                          | 購入判断 · $p^{mkt}$ · residual | **使用可**       |
| `settlement_odds` / レガシー `odds`（決済） | ROI 決済 · 診断                 | **特徴入力禁止** |
| `post_final_position`                       | 教師 $y$                        | **ラベルのみ**   |

正本: `PRE_RACE_ODDS_T6_COLUMN` · `SETTLEMENT_ODDS_COLUMN`（`oof_odds_contract.py`）。

### 5.2 集計の時間境界

- 過走集計は **対象レースの race_date より前**の履歴のみ
- 全期間 global 統計に **未来レースを混ぜない**
- Target encoding は **fold 内 train のみ**（既存 WF 規約）

---

## 6. Leakage audit（必須チェックリスト）

| 区分                        | 検査内容                                                       | T4 判定        |
| --------------------------- | -------------------------------------------------------------- | -------------- |
| **target leakage**          | 着順・配当・確定オッズが特徴に入っていないか                   | PASS（契約）   |
| **temporal leakage**        | 未来レース・発走後更新が混ざっていないか                       | PASS（契約）   |
| **odds leakage**            | `settlement_odds`・確定人気が Layer1 に入っていないか          | PASS（契約）   |
| **aggregation leakage**     | レース後に更新される global 統計                               | PASS（契約）   |
| **race-level leakage**      | 他馬の確定結果が特徴に入る設計                                 | 要 T5 実装監査 |
| **duplicate / post-result** | `win_payout` · `place_payout` · `post_final_position` を特徴化 | **禁止**       |

**実装ゲート（T5 前）**: 学習直前に `assert_layer1_training_columns_pure()` + `banned_feature_columns.json` 突合（0 件必須）。

---

## 7. Feature registry（最小スキーマ）

| フィールド         | 型        | 説明                                         |
| ------------------ | --------- | -------------------------------------------- |
| `feature_name`     | str       | 列名                                         |
| `category`         | str       | §3 カテゴリ                                  |
| `source_table`     | str       | 例: `race_entries` · `derived_features`      |
| `as_of_time`       | str       | `pre_race_t6` · `race_entry_close` 等        |
| `allowed_lane`     | list[str] | `lane_l1_pure` 等                            |
| `null_policy`      | str       | `drop_row` · `median_train` · `zero`         |
| `transform_policy` | str       | `none` · `log1p` · `te_fold_inner`           |
| `audit_status`     | str       | `contract_ok` · `pending_impl` · `forbidden` |

JSON 正本に **代表エントリ**（市場列・禁止列・pure 代表列）を登録。T5 で候補 set 全列を `audit_status=pending_impl` から更新する。

---

## 8. T5 handoff

### 8.1 Candidate feature set IDs（固定）

| set_id                    | 内容                                                                 | 用途             |
| ------------------------- | -------------------------------------------------------------------- | ---------------- |
| **FT-T-PURE-CORE**        | L1-1 相当 59 列鎖（`layer1_pure_wf_l1_1_i2` 派生）                   | **第一候補**     |
| **FT-T-PURE-EXT-A**       | CORE + 距離/馬場適性 · 上がり · ペース proxy · 休養（v38 §3.7 方向） | 拡張 ablation    |
| **FT-T-PURE-EXT-B**       | EXT-A + 頭数/展開文脈（市場列なし）                                  | 第2 ablation     |
| **FT-T-MARKET-GATE-ONLY** | implied_norm · popularity · band — **学習入力に使わない**            | T1/T5 ゲート比較 |

### 8.2 T5 必須診断

| 診断              | 条件                                               |
| ----------------- | -------------------------------------------------- |
| **leakage pass**  | `collect_layer1_pure_violations` = 0               |
| **band metrics**  | 人気帯別 AUC（M3）                                 |
| **residual sign** | T3 P4                                              |
| **ablation**      | FT-T-PURE-CORE vs EXT-A vs EXT-B（同一 objective） |
| **market delta**  | M1–M2 on $\hat{p}$                                 |

**feature ablation**: EXT は CORE 比で M1 非劣 · 帯崩れなし — 満たさない列群は registry で `forbidden` へ降格。

---

## 9. Forbidden uses

1. **Layer1 pure** に `implied_prob_norm` · `market_rank` · t6_native 12 · `log_odds` 等を入れる
2. **発走後 / 確定後**オッズ・払戻・着順由来加工を特徴にする
3. **全期間集計**で未来レースを混ぜる
4. **sealed_2026Q2** を特徴選択 · 閾値 · TE カテゴリ調整に使う
5. **T5 結果を見て** as-of 契約を後から変える
6. **validation ROI のみ**で feature set GO

---

## 10. Final decision

| 項目       | 判定                                                                    |
| ---------- | ----------------------------------------------------------------------- |
| **T-G5**   | **PASS**                                                                |
| **T5**     | **モデル指標評価 着手可**（FT-T-PURE-CORE から · P1–P6 + leakage pass） |
| **次工程** | T5 二階評価第1関門 · 並行で EXT 特徴実装                                |

JSON 正本: `artifacts/monitoring/phase_t_t4_feature_redesign_20260605.json`
