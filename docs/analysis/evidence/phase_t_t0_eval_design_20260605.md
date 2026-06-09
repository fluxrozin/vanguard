# Phase T T0 — Evaluation Design

- generated_at: **2026-06-05**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)
- Phase R クローズ: [`phase_r_r6_closure_minutes_20260605.md`](./phase_r_r6_closure_minutes_20260605.md)
- holdout 封印（R0）: [`phase_r_r0_new_holdout_seal_20260605.md`](./phase_r_r0_new_holdout_seal_20260605.md)

## 0. Verdict

| 項目          | 結果                                          |
| ------------- | --------------------------------------------- |
| **T0 status** | **COMPLETE**                                  |
| **T-G1**      | **PASS**                                      |
| **T-X0 継承** | **PASS**（conditional_active · 本番反映禁止） |
| **T1 着手**   | **可**                                        |

**理由（T-G1 PASS）**:

1. Phase T **conditional_active** の前提が文書化済みである
2. **窓台帳**を固定した
3. **sealed_2026Q2** の Phase T fit/tuning 禁止を明記した
4. **Release B** と **Release C** の評価系を分離した
5. **新 sealed holdout**（Release C 候補）方針を定義した
6. **二階評価**（モデル指標 → 馬券指標）とゲート依存を固定した

---

## 1. Current lane state

| レーン               | 状態                                                      |
| -------------------- | --------------------------------------------------------- |
| **Phase R**          | **administrative_ng_close** · `phase_r_closed_ng`         |
| **R5-final**         | **deferred_post_close_audit**（6 月 OOF 到着後 · 非適応） |
| **Phase T**          | **conditional_active**                                    |
| **Phase S**          | 起票不要                                                  |
| **c8**               | **research baseline**（production candidate ではない）    |
| **本番 TOML / flag** | **変更禁止**（T0 時点）                                   |

正本: [`phase_r_r6_closure_minutes_20260605.md`](./phase_r_r6_closure_minutes_20260605.md) · JSON `artifacts/monitoring/phase_r_r6_closure_minutes_20260605.json`

---

## 2. Window ledger

| 役割                  | window_key                  | 暦上の期間（目安）                                 |        レース数（参考） | WF / 校正 fit            | 採用 GO/NO-GO      | Phase T 用途                    |
| --------------------- | --------------------------- | -------------------------------------------------- | ----------------------: | ------------------------ | ------------------ | ------------------------------- |
| **train**             | `wf_train_t6_native`        | I5/t6-native WF 学習プール（歴史レース）           |       （WF 定義に従う） | **可**                   | 不可単独           | T2–T4 新 L1 学習                |
| **eval / validation** | `eval_2023_2024`            | 2023-07-15 〜 2024-02-25                           |                    2160 | **可**（中間ゲートのみ） | **不可単独**       | モデル指標 · 校正 fit           |
| **eval / validation** | `eval_2024_2025`            | 2024-07-20 〜 2025-02-23                           |                    2038 | **可**（中間ゲートのみ） | **不可単独**       | モデル指標 · 校正 fit           |
| **diagnostic**        | `sealed_2026Q1`             | 2026-01-01 〜 2026-03-31                           |                     858 | **禁止**                 | **禁止**           | 失敗分解 · 市場比較（診断のみ） |
| **Phase R audit**     | `sealed_2026Q2`             | 2026-04-01 〜 2026-06-30                           |     600（4–5 月到着済） | **禁止**                 | **R5-final のみ**  | post-close audit 専用           |
| **Release B forward** | `release_b_forward_2026H2`  | **2026-06-08 〜 2026-07-31**（候補 · DB/OOF 待ち） |                     TBD | **禁止**（封印前）       | **T-X2/T-X3 のみ** | experimental 限定 BT            |
| **Release C holdout** | `sealed_2026Q3`（**候補**） | **2026-07-01 〜 2026-09-30**                       | TBD（母数 evidence 未） | **禁止**（封印前）       | **T-G6 のみ**      | 正式採用判定                    |

### 2.1 正本パス（OOF · 決済）

| window_key               | OOF / データ正本                                                                                        |
| ------------------------ | ------------------------------------------------------------------------------------------------------- |
| eval_2023_2024           | `artifacts/baseline/oof_predictions_2023_2024.csv`                                                      |
| eval_2024_2025           | `artifacts/baseline/oof_predictions_2024_2025.csv`                                                      |
| sealed_2026Q1            | `artifacts/baseline_t6_native/i5/oof_predictions_eval_2026H1.csv`（`race_date <= 2026-03-31` フィルタ） |
| sealed_2026Q2            | `artifacts/baseline_t6_native/i5/oof_predictions_sealed_2026Q2.csv`                                     |
| c8 research baseline     | `artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band/` · R4 `c8_baseline/`                    |
| release_b_forward_2026H2 | **未生成** — OOF 到着後に `phase_t_t0_forward_window_race_count_YYYYMMDD.md` で母数固定                 |
| sealed_2026Q3（候補）    | **未封印** — T0 では方針のみ · 封印は母数 evidence 後                                                   |

---

## 3. Forbidden window use

| 窓 / データ                   | Phase T での禁止                                                                         |
| ----------------------------- | ---------------------------------------------------------------------------------------- |
| **2026 Q1** (`sealed_2026Q1`) | 採用 GO/NO-GO · 新 L1 の fit/tuning · Release B/C 判定                                   |
| **sealed_2026Q2**             | **fit · 閾値探索 · 中間採用 · Release B/C 判定 · T6-B** — R5-final post-close audit のみ |
| **R5-precheck / R4 数値**     | holdout 適応（閾値 · stake · 校正 · c9–c11 復活）の根拠にしない                          |
| **eval 窓 ROI 100% 超**       | 単独での本番 GO / Release C                                                              |

**sealed_2026Q2 の現状（2026-06-05）**: OOF は **2026-04・2026-05 のみ**（600 レース）。6 月は pending。4–5 月だけで R5-final と呼ばない（post-close audit は 6 月到着後）。

---

## 4. Release B evaluation design

**名称**: `admin-only experimental release` / `limited research release`（**production release ではない**）

| 項目         | 設計                                                                                           |
| ------------ | ---------------------------------------------------------------------------------------------- |
| 対象         | **管理者1人**                                                                                  |
| 予算         | **固定上限**（研究コストとして記録）                                                           |
| 表示         | **experimental / research** 明記                                                               |
| 本番候補表示 | **禁止**                                                                                       |
| 判定窓       | **`release_b_forward_2026H2`**（sealed_2026Q2 **不使用**）                                     |
| BT 種別      | **限定 forward / validation BT**（T6-B）                                                       |
| 比較         | market baseline · **c8 research baseline**                                                     |
| ゲート       | **T-X1**（モデル viability）→ **T-X2**（experimental betting）→ **T-X3**（admin-only release） |
| 目安時期     | **2026-07 中旬**（T-X3 PASS 時）                                                               |

**Release A（shadow / research）**: 2026-06 中旬〜下旬 — UI/ログ観測中心。馬券採用判定は T-X 系に含めない。

**暫定 plumbling（OOF 未到着期）**: eval 窓のみで **T6-B dry-run** 可とするが、**T-X2/T-X3 PASS には使わない**（ゲート汚染防止）。

---

## 5. Release C evaluation design

| 項目               | 設計                                                             |
| ------------------ | ---------------------------------------------------------------- |
| 目的               | **正式リリース**（一般ユーザー本番 · T-G6）                      |
| holdout 候補       | **`sealed_2026Q3`** — 2026-07-01 〜 2026-09-30                   |
| 封印               | **未実施** — 母数 · 決済 · 非重複 evidence 後に R0 同型で封印    |
| 採用ゲート         | **T-G6 のみ**（Q6/R-G5 同型: ROI · 月別 · DSR · PBO · 資金制約） |
| holdout adaptation | **禁止**                                                         |
| 目安時期           | **2026-10 以降**（T-G6 PASS + 合議後）                           |

**T-G6 は前倒ししない**。Release B の T-X3 PASS は Release C の代替にならない。

---

## 6. Two-stage evaluation

### 6.1 第1段階 — モデル指標（T5 · T-X1）

| 指標                         | 用途                            |
| ---------------------------- | ------------------------------- |
| AUC · race-wise AUC          | ランキング品質                  |
| logloss · Brier · ECE        | 確率品質                        |
| 人気帯別 calibration gap     | 帯別崩れ検知                    |
| score decile 単調性          | スコア構造                      |
| **market baseline との差分** | **採否の中核**（T1 で定義固定） |
| market residual 捕捉         | 過小評価馬検出                  |

**窓**: eval 窓 + Release B forward（モデル比較表）— **sealed_2026Q2 は含めない**。

### 6.2 第2段階 — 馬券指標（T6-B · T-X2 / T-G6）

| 指標                    | Release B（T-X2） | Release C（T-G6）          |
| ----------------------- | ----------------- | -------------------------- |
| ROI · 月別 ROI          | 限定 BT           | **新 sealed holdout のみ** |
| ERI / オッズ帯別        | 可                | 可                         |
| 購入率 · 見送り仮想回収 | 可                | 可                         |
| 資金制約破産 · Max DD   | **固定予算内**    | Q5 同型                    |
| DSR · PBO               | 参考（T-X2）      | **必須閾値**               |

---

## 7. Gate definitions

| Gate           | 依存                   | PASS の意味                            |
| -------------- | ---------------------- | -------------------------------------- |
| **T-G1**       | T0 本 evidence         | 評価設計固定 · **T1 着手可**           |
| **T-G2〜T-G5** | T1〜T4                 | 市場 baseline · target · loss · 特徴量 |
| **T-X1**       | T5                     | モデル viability（市場・c8 比較）      |
| **T-X2**       | T6-B                   | Release B 限定 BT                      |
| **T-X3**       | T-X1 + T-X2            | admin-only experimental release        |
| **T-G6**       | T6 + **sealed_2026Q3** | **Release C** 正式採用                 |

```text
T0 (T-G1) → T1 → T2/T3/T4 → T5 (T-X1) → T6-B (T-X2) → T-X3 → Release B
                                              ↘
                                    sealed_2026Q3 封印 → T6 → T-G6 → Release C
```

---

## 8. Artifacts

### 8.1 入力

| 種別                | パス                                                                                       |
| ------------------- | ------------------------------------------------------------------------------------------ |
| Phase R クローズ    | [`phase_r_r6_closure_minutes_20260605.md`](./phase_r_r6_closure_minutes_20260605.md)       |
| R0 封印             | [`phase_r_r0_new_holdout_seal_20260605.md`](./phase_r_r0_new_holdout_seal_20260605.md)     |
| Q6 Q1 母数          | [`phase_q_q6_holdout_race_count_20260604.md`](./phase_q_q6_holdout_race_count_20260604.md) |
| 市場 baseline（R3） | [`phase_r_r3_market_baseline_20260605.md`](./phase_r_r3_market_baseline_20260605.md)       |

### 8.2 出力（T0）

| 種別            | パス                                                        |
| --------------- | ----------------------------------------------------------- |
| 本 evidence     | **本書**                                                    |
| monitoring JSON | `artifacts/monitoring/phase_t_t0_eval_design_20260605.json` |

### 8.3 次工程で追加する evidence

| 工程                   | 成果物                                                      |
| ---------------------- | ----------------------------------------------------------- |
| Release B forward 母数 | `phase_t_t0_forward_window_race_count_YYYYMMDD.md`          |
| sealed_2026Q3 封印     | `phase_t_t0_sealed_2026q3_seal_YYYYMMDD.md`（Release C 前） |

---

## 9. Final decision

| 項目            | 判定                                            |
| --------------- | ----------------------------------------------- |
| **T-G1**        | **PASS**                                        |
| **T1 着手**     | **可** — 市場 baseline の**採否軸**固定から開始 |
| **T6-B / T-G6** | 本 T0 設計に従い **窓を混在させない**           |

JSON 正本: `artifacts/monitoring/phase_t_t0_eval_design_20260605.json`
