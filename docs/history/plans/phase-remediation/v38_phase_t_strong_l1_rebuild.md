# v38 Phase T: Strong L1 Model Rebuild（強い L1 再設計フェーズ）

Status: **active_lane_closed**（能動レーン 2026-06-09 完走 · 正式 T-G6 はオプション）  
Related: [`v37_phase_r_l1_pipeline_rebuild.md`](../phase-remediation/v37_phase_r_l1_pipeline_rebuild.md) · [`phase_r_r6_closure_minutes_20260605.md`](../../../analysis/evidence/phase_r_r6_closure_minutes_20260605.md) · [`v37_phase_r_checklist.md`](../phase-remediation/v37_phase_r_checklist.md) · [`phase_r_r5_final_readiness_20260605.md`](../../../analysis/evidence/phase_r_r5_final_readiness_20260605.md) · [`phase_q_q7_no_go_closure_20260605.md`](../../../analysis/evidence/phase_q_q7_no_go_closure_20260605.md) · [`phase_q_full_report_20260605.md`](../../../analysis/evidence/phase_q_full_report_20260605.md) · [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md) · [`layer1-decision-layer-spec.md`](../../../spec/layer1-decision-layer-spec.md)

**2026-06-05**: Phase R は **administrative_ng_close**（R5-precheck · R4 NG 根拠）· **R5-final は deferred**（6 月 OOF 到着後 post-close audit）。本 Phase は **conditional_active** として **T0 即時着手可**。正式本番（Release C）は新 sealed holdout 通過後まで不可。**最短リリース = Release B（admin-only experimental）**。

**2026-06-08 開発姿勢**: **本番運用なし** — Release B の **実開催・手動購入ログ運用は保留**。

**2026-06-09 能動レーン完走**: 開発主軸は **計画キュー完走** — 次テーマは合議で起票（[`development-posture.md`](../../../guide/development-posture.md) §5.1）。

**2026-06-09 計画改定**: **今回の一連（P0 · show/top3 v2c · T6-proxy）に限り**、**sealed_2026Q3 封印 · 正式 T-G6 · Release C** を **能動レーンの完了条件に含めない**。代理検証（T-G6-proxy）と P0 確定をもって **能動レーン完走**とする。正式 T-G6 は **オプションバックログ**（DB 到着時 · 一般本番採用再検討時のみ）。証跡: [`phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md`](../../../analysis/evidence/phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md)。

---

## 0. 文書の目的

Phase Q/R で確定した **「執行層・校正だけでは封印窓を突破できない」「モデル指標が良くても馬券指標が崩れる」** という教訓を受け、**L1（予測 · 特徴量 · 目的関数 · 評価設計）** を本格再設計する計画である。

### 0.1 本書が答える問い

1. **なぜ Phase R の次に Phase T か** — R4 校正第3（c9/c10/c11）は c8 非劣化未達 · R5-precheck でも holdout 未達 · **勝てそうな閾値探しではなく予測基盤の再構築が必要**
2. **何を作るか** — 市場 baseline を採否軸にした新 L1 · market residual 系ターゲット · race-wise/ranking 目的関数 · as-of 特徴量 · 二階評価
3. **何を触らないか** — 緊急本番載せ替え · holdout 適応チューニング · validation ROI のみの GO · c8 を「本番候補」として扱うこと
4. **現行 c8 の位置づけ** — **research baseline**（管理者限定実験運用の比較対象）

### 0.2 一言結論

> **市場オッズより情報優位を持つ L1 を作る。採用判断は新 holdout のみ。モデル指標と馬券指標を分離して評価する。**

### 0.3 レーン状態（2026-06-08 更新）

| レーン                 | 状態                                                                            |
| ---------------------- | ------------------------------------------------------------------------------- |
| **Phase R**            | **closed / NG** · R5-final **deferred**                                         |
| **c8 baseline**        | **research baseline**（本番候補ではない）                                       |
| **Phase S**            | **起票不要**                                                                    |
| **Phase T**            | **active_lane_closed**（能動レーン完走 · 2026-06-09）· 正式 T-G6 **オプション** |
| **Phase M / Doctrine** | 並行可 · W1=2026w23 完走（2026-06-08）· L1 緊急載せ替えレーンにしない           |

### 0.4 リリース種別（最短化の正本）

| 種別          | 目標                                                 | 目安               |
| ------------- | ---------------------------------------------------- | ------------------ |
| **Release A** | 管理者限定 shadow / **research release**             | 2026-06 中旬〜下旬 |
| **Release B** | 管理者1人 · 小額 · 固定上限 **experimental release** | 2026-07 中旬前後   |
| **Release C** | 新 holdout 通過後の**正式リリース**                  | 2026-10 以降       |

> **最短リリースの狙いは Release B**。一般ユーザー向け本番を 6–7 月に狙うのは検証設計上不可。

**使用する名称**: `admin-only experimental release` / `limited research release`  
**避ける名称**: production release · 正式本番 · 採用モデル · 勝てるモデル · 自信ありモデル

### 0.6 能動レーン完了条件（2026-06-09 改定）

**スコープ**: P0 能動 ablation · show/top3 v2c 研究 L1 確定 · T6-proxy 再確認 · T6-B/T-X 完走まで。

| 区分     | 能動レーン完了に **含める**                          | **含めない**（オプション）                         |
| -------- | ---------------------------------------------------- | -------------------------------------------------- |
| 検証     | T-G6-**proxy** pipeline PASS · eval 窓 ablation 完走 | sealed_2026Q3 封印 · **正式 T-G6**                 |
| リリース | Release B 実験準備（T-X2/T-X3 PASS · 実運用は保留）  | **Release C** 正式採用                             |
| Phase R  | —                                                    | R5-final post-close（任意記録 · 採用判断変更禁止） |

**能動レーン完走後**も **本番 TOML 自動反映 · c8 本番候補化 · holdout 適応** は禁止（§4.3 · §5 · §6 継続）。

正本: [`phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md`](../../../analysis/evidence/phase_t_plan_amendment_proxy_closure_no_sealed_tg6_20260609.md)

---

## 1. 背景

### 1.1 Phase R サマリ（precheck 時点）

| 工程        | 結果                                                                      | Phase T への示唆                              |
| ----------- | ------------------------------------------------------------------------- | --------------------------------------------- |
| R3          | 市場 baseline 定義済                                                      | **採否の中核**へ昇格（T1）                    |
| R4 G-R4     | **NG**（c9/c10/c11 いずれも c8 温存）                                     | 校正微修正だけでは不十分                      |
| R5-precheck | ROI 96.3% · 4月 87.3% · DSR 0.61 · 標準破産 · `proceed_provisional=False` | **c8 + Q 資産再接続は有望な本番候補ではない** |

正本: [`phase_r_r5_q_asset_reconnect_precheck_20260605.md`](../../../analysis/evidence/phase_r_r5_q_asset_reconnect_precheck_20260605.md) · [`phase_r_r4_l1_rebuild_20260605.md`](../../../analysis/evidence/phase_r_r4_l1_rebuild_20260605.md)

### 1.2 Phase Q/R の最大教訓

| 教訓                                       | 意味                                                       |
| ------------------------------------------ | ---------------------------------------------------------- |
| モデル指標 ≠ 馬券指標                      | AUC · ECE が改善しても ROI · 破産 · DSR が崩れることがある |
| 市場に勝てない帯は馬券でも負ける           | 人気順 · implied prob だけで説明できる部分を超えられない   |
| validation ROI 100% 超は採用根拠にならない | eval 窓だけの成功は封印窓で崩れる                          |
| holdout 適応は封印汚染                     | 結果を見て閾値 · stake · 校正を直すと検証が無効化される    |

### 1.3 現行運用（管理者1人テスト環境）

| 項目                    | 扱い                                    |
| ----------------------- | --------------------------------------- |
| 管理者1人の実験運用     | **継続可**（研究ログ · 固定予算上限内） |
| 一般ユーザー向け本番化  | **不可**                                |
| 予算拡大 · 自信あり表示 | **不可**                                |
| c8 系の本番候補扱い     | **不可**                                |
| 次期 L1 の比較対象      | **可**（research baseline として明示）  |

---

## 2. スコープ

### 2.1 In scope

| 領域      | 内容                                                              |
| --------- | ----------------------------------------------------------------- |
| **T0**    | 評価窓 · sealed holdout · 二階評価設計の固定                      |
| **T1**    | 市場 baseline の**中核化**（比較表ではなく採否軸）                |
| **T2**    | ターゲット拡張（win · top-k · market residual 等）                |
| **T3**    | race-wise / ranking / residual 系目的関数                         |
| **T4**    | 特徴量監査と再設計（as-of · オッズ時点）                          |
| **T5**    | モデル指標 vs 馬券指標の分離評価                                  |
| **T6**    | Q 資産再接続 — **T-G6 正式採用**（新 holdout）                    |
| **T6-B**  | **Release B** 用限定 BT（短期 forward · 資金制約 · experimental） |
| **Gates** | T-G0 〜 T-G6 · **T-X0 〜 T-X3**（Release B · §4.2）               |

### 2.2 Out of scope（本 Phase）

- **緊急本番載せ替え**（Phase S 相当）
- **Release C** 相当の一般ユーザー本番（T-G6 + 新 sealed holdout まで）
- 本番 TOML / portfolio 差替 · **Phase Q 正式 GO** · 層 C 解凍（Operator 試用は AUD-26 · [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md)）
- holdout 結果を見た**適応チューニング**
- eval 窓 ROI のみでの採用 GO
- **Phase R2** 名の再利用（逆順馬単サテライトと混同）

### 2.3 温存資産

| 資産                                                          | Phase T での扱い                           |
| ------------------------------------------------------------- | ------------------------------------------ |
| Q1 見送り指標 · Q4 プロファイル · Q5 資金制約 · Q6 ゲート設計 | T6 で**新 L1** に載せ替えて検証            |
| Q2 **c8**                                                     | **research baseline** · 候補の主役ではない |
| Phase R R1–R3 evidence                                        | T0/T1 の入力として参照                     |

---

## 3. 工程（T0–T6）

| ID       | 名称                 | 目的                                   | 主な成果物                                       |
| -------- | -------------------- | -------------------------------------- | ------------------------------------------------ |
| **T0**   | 評価設計固定         | 窓台帳 · 次 holdout 確保 · 二階評価    | `phase_t_t0_eval_design_YYYYMMDD.md`             |
| **T1**   | 市場 baseline 中核化 | 採否軸としての市場比較                 | `phase_t_t1_market_baseline_core_YYYYMMDD.md`    |
| **T2**   | ターゲット拡張       | win 以外 · **market residual**         | `phase_t_t2_target_expansion_YYYYMMDD.md`        |
| **T3**   | 目的関数再設計       | race-wise · ranking · residual loss    | `phase_t_t3_objective_redesign_YYYYMMDD.md`      |
| **T4**   | 特徴量再設計         | as-of · オッズ時点 · 市場乖離          | `phase_t_t4_feature_redesign_YYYYMMDD.md`        |
| **T5**   | 二階評価             | モデル指標 PASS 後に馬券指標           | `phase_t_t5_dual_metric_eval_YYYYMMDD.md`        |
| **T6**   | 正式 Q 再接続 BT     | pro_quint · **新 holdout** · G-T6      | `phase_t_t6_q_asset_reconnect_YYYYMMDD.md`       |
| **T6-B** | Release B 限定 BT    | forward/validation · experimental gate | `phase_t_t6b_release_b_experimental_YYYYMMDD.md` |

### 3.1 着手順（最短リリーストラック）

```text
[Phase R administrative NG close] ──→ Phase T conditional_active
                              │
                              ▼
         T0（評価設計） ──→ T1（市場 baseline）
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
            T2              T3              T4
         (target)      (objective)      (features)
              │               │               │
              └───────────────┴───────────────┘
                              │
                              ▼
                         T5（二階評価）
                              │
                              ▼
                         T6-B（Release B 限定 BT） ──→ T-X2/T-X3
                              │
                              ▼
                    Release B（2026-07 中旬想定）
                              │
         （並行）R5-final post-close audit（6 月 OOF 後）
                              │
                              ▼
                         T6 + T-G6 → Release C（2026-10+）
```

### 3.1.1 カレンダー目安（最短）

| 期間              | 工程                                              |
| ----------------- | ------------------------------------------------- |
| 2026-06-05〜07    | Phase R administrative close · Phase T **T0–T4**  |
| 2026-06-17〜25    | 新 L1 候補 · WF/OOF · T5 モデル指標               |
| 2026-06-26〜07-10 | **T6-B** Release B 限定 BT                        |
| 2026-07 中旬      | **Release B**（T-X3 PASS 時）                     |
| 6 月 OOF 後       | R5-final post-close audit（採用判断は変更しない） |
| 2026-10+          | **Release C**（T-G6 · 新 sealed holdout）         |

### 3.2 conditional_active の境界

| タイミング                 | 可                                       | 不可                                                         |
| -------------------------- | ---------------------------------------- | ------------------------------------------------------------ |
| **conditional_active 中**  | T0–T5 本格実施 · T6-B · Release A/B 準備 | sealed_2026Q2 を Phase T fit/調整に使用 · 本番 TOML 正式採用 |
| **R5-final post-close 後** | T6 正式 · T-G6 評価                      | post-close 結果での載せ替え・閾値適応                        |
| **常時**                   | c8 比較 · 研究ログ                       | 一般公開 · 予算拡大 · 「本番候補」表示                       |

### 3.3 T0 — 評価設計の固定

- **既使用窓**: 2026 Q1 = 診断専用 · **sealed_2026Q2** = R5-final 専用（fit/閾値/中間採用禁止）
- **次の未使用 holdout** を将来用に確保（候補: 2026 Q3 等 · 母数 evidence は T0 で固定）
- **eval / validation / holdout** の役割を再定義
- **二階評価**: モデル品質ゲート（T-G3〜T-G5）→ 馬券ゲート（T-G6）

### 3.4 T1 — 市場 baseline を中核に

必ず比較する baseline（採否の前提）:

- 単勝人気順 · implied probability · normalized implied prob
- favorite-only · top-3 market baseline
- market probability + 簡易校正
- 現行 L1 raw · 現行 L1 + **c8（research baseline）**
- **新 L1 候補**（T2–T4 以降）

> 新 L1 が市場 baseline に**構造的に勝てない帯**があるなら、馬券変換しても採用しない。

### 3.5 T2 — ターゲット拡張

候補ターゲット:

- win · top2 · top3 · 複勝圏 · 連対 · 3着内 · レース内順位
- **market residual**（市場が織り込んでいないズレ）

重点: **実勝率だけでなく、市場が過小評価している馬を検出する**発想。

### 3.6 T3 — 目的関数

候補:

- binary logloss · race-wise softmax · pairwise ranking
- LambdaRank / ListNet 系 · market residual regression
- top-k classification · calibration-aware loss

重点: **レース内で市場より過小評価されている馬**を学習する race-wise / residual 系。

### 3.7 T4 — 特徴量再設計

方向（R4 の t6_native 12 列から拡張）:

- 近走時系列 · 距離/馬場/コース適性 · クラス変化 · 騎手厩舎 · 休養明け
- 上がり · ペース · 展開 · 斤量 · 枠順 · 脚質 · 頭数
- **オッズ変動 · 人気変動 · 市場乖離**（as-of 固定 · リーク禁止）

正本参照: [`odds-time-pipeline-design.md`](../../../spec/odds-time-pipeline-design.md) · Phase R R1 管線監査

### 3.8 T5 — 二階評価

**モデル指標**（採用の第一関門）:

- AUC · race-wise AUC · logloss · Brier · ECE
- 人気帯別 calibration gap · score decile 単調性
- **market baseline との差分**

**馬券指標**（T6 · 新 holdout のみ）:

- ROI · 月別 ROI · ERI/オッズ帯別 ROI · 購入率 · 見送り仮想回収
- 資金制約破産 · Max DD · DSR · PBO

### 3.9 T6 — 正式 Q 資産再接続（Release C 向け）

- **新 sealed holdout のみ**で G-T6
- pro_quint · Q4/Q5 · 新 L1 OOF
- **T-G6 PASS = Release C 前提**（2026-10 以降想定）

### 3.10 T6-B — Release B 限定 BT

| 項目 | 条件                                                      |
| ---- | --------------------------------------------------------- |
| 目的 | **admin-only experimental release** 判定（T-G6 ではない） |
| 窓   | 短期 forward / validation（**sealed_2026Q2 不使用**）     |
| 比較 | market baseline · c8 research baseline                    |
| 本番 | TOML / flag **変更しない**                                |
| 表示 | experimental / research 明記                              |

---

## 4. 構造ゲート（T-G0 〜 T-G6 · T-X0 〜 T-X3）

| Gate     | 名称               | PASS 条件（概要）                                                      |
| -------- | ------------------ | ---------------------------------------------------------------------- |
| **T-G0** | Phase R クローズ   | **administrative_ng_close** · minutes FINAL · R5-final deferred 明記   |
| **T-X0** | conditional active | T-G0 相当 · AUD-29 conditional_active · 本番反映禁止                   |
| **T-G1** | 評価設計           | T0 evidence に窓台帳 · 次 holdout 封印 · 二階評価定義                  |
| **T-G2** | 市場 baseline      | T1 で baseline 定義 · 全候補の市場差分表                               |
| **T-G3** | ターゲット         | T2 でターゲット候補と market residual 方針が固定                       |
| **T-G4** | 目的関数           | T3 で採用 loss と race-wise 設計が evidence 化                         |
| **T-G5** | 特徴量             | T4 で as-of 契約 · リーク監査 · 特徴量台帳                             |
| **T-G6** | 馬券採用           | **新 holdout のみ** · Q6/R-G5 同型（ROI · 月別 · DSR · PBO · Q5 破産） |

### 4.1 T-G6 採用条件（Q6/R-G5 継承 · 新 holdout 適用）

| 条件                   | 閾値                                       |
| ---------------------- | ------------------------------------------ |
| 標準 holdout ROI       | ≥ **100%**                                 |
| 月別 ROI（holdout 内） | 各月 ≥ **90%**                             |
| DSR                    | ≥ **0.80**                                 |
| PBO (CSCV)             | ≤ **0.50**                                 |
| 資金制約               | Q5 同型 · 破産プリセット **0**（標準必須） |

**validation ROI 100% 超のみでは PASS しない。**

### 4.2 Release B ゲート（T-X0 〜 T-X3）

| Gate     | 名称                 | PASS 条件（概要）                                                    |
| -------- | -------------------- | -------------------------------------------------------------------- |
| **T-X0** | conditional active   | Phase R administrative close · R5-final deferred · 禁止事項確認      |
| **T-X1** | model viability      | market baseline 差分 · c8 以上 · calibration/decile/residual 構造 OK |
| **T-X2** | experimental betting | 限定 BT · 固定予算内破産なし · 過剰購入なし · DD 許容                |
| **T-X3** | admin-only release   | 管理者1人 · 予算固定 · 自動拡大禁止 · ログ完全 · experimental 表示   |

### 4.3 絶対にやらないこと（最短化でも不可）

- sealed_2026Q2 を 4–5 月だけに短縮して R5-final と呼ぶ
- R5-precheck 結果で閾値/stake 調整
- sealed_2026Q2 を Phase T チューニングに使う
- c8/c9/c10/c11 の復活採用
- validation ROI のみでリリース
- 本番 TOML/flag を正式採用扱いで変更
- 一般ユーザーに「本番モデル」として提供

---

## 5. 不変制約（Phase T 全体）

| 制約 ID                           | 内容                                       |
| --------------------------------- | ------------------------------------------ |
| **no emergency replacement**      | 緊急載せ替えを目的にしない                 |
| **no holdout adaptation**         | holdout 結果を見た後の適応チューニング禁止 |
| **no validation-only GO**         | validation ROI のみで採用判断しない        |
| **market baseline first**         | 市場 baseline を採否軸の中核に置く         |
| **model metric ≠ betting metric** | モデル指標と馬券 ROI を分離評価する        |
| **c8 is research baseline**       | c8 は研究 baseline · 候補主役ではない      |
| **T6 reconnects Q assets**        | Q 資産は再利用するが新 L1 候補の検証レーン |

---

## 6. 禁止事項

| タイミング            | 禁止                                                                                           |
| --------------------- | ---------------------------------------------------------------------------------------------- |
| conditional_active 前 | T0 以外の本格実験                                                                              |
| T0–T-G6               | 本番 TOML / portfolio 差替 · Phase Q 正式 GO · 層 C 解凍（Operator 試用は AUD-26 別 evidence） |
| 常時                  | **2026 Q1 · sealed_2026Q2** を fit/閾値/中間採用に使用                                         |
| 常時                  | eval 窓 slicing のみでの本番 GO                                                                |
| 常時                  | holdout 結果に合わせた閾値 · stake · 校正 · R4 新候補復活                                      |
| Post-Q/R              | Phase Q §Q7 禁止事項 · Phase R §5 禁止事項の継承                                               |

---

## 7. 工程分岐

```text
Phase R administrative NG close ──→ Phase T conditional_active
                                                    │
                    ┌───────────────────────────────┴───────────────────────────────┐
                    ▼                                                               ▼
           T-X1〜T-X3 → Release B (07)                              T6 + T-G6 → Release C (10+)
                    │                                                               │
           R5-final post-close audit (06 OOF 後)                                    │
                    └───────────────────────────────┬───────────────────────────────┘
                                                    ▼
                                          （採用判断は変更しない）
                                                    │
                              ┌─────────────────────┴─────────────────────┐
                              │                                           │
                        T-G6 PASS                                   T-G6 NG
                              │                                           │
                   T7 合議 · staging 再検討（別計画）              Phase T NG クローズ
                                                                  次レーン起票検討

並行: P0/Doctrine w23 · Phase M shadow（L1 緊急載せ替えにしない）
```

---

## 8. Artifact 台帳（起票時点）

| 種別                                     | パス                                                                                                                                                                                                |
| ---------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| c8 research baseline OOF                 | `artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band/`                                                                                                                                    |
| R4 c8_baseline（R5 正本）                | `artifacts/baseline_r4_calibrated/c8_baseline/`                                                                                                                                                     |
| Phase R R3 baseline evidence             | [`phase_r_r3_market_baseline_20260605.md`](../../../analysis/evidence/phase_r_r3_market_baseline_20260605.md)                                                                                       |
| R5-final readiness                       | [`phase_r_r5_final_readiness_20260605.md`](../../../analysis/evidence/phase_r_r5_final_readiness_20260605.md)                                                                                       |
| R5-final evidence（未）                  | `phase_r_r5_q_asset_reconnect_final_YYYYMMDD.md`                                                                                                                                                    |
| Phase T T0 eval design                   | [`phase_t_t0_eval_design_20260605.md`](../../../analysis/evidence/phase_t_t0_eval_design_20260605.md) · JSON `artifacts/monitoring/phase_t_t0_eval_design_20260605.json`                            |
| Phase T T1 market baseline core          | [`phase_t_t1_market_baseline_core_20260605.md`](../../../analysis/evidence/phase_t_t1_market_baseline_core_20260605.md) · JSON `artifacts/monitoring/phase_t_t1_market_baseline_core_20260605.json` |
| Phase T T2 target expansion              | [`phase_t_t2_target_expansion_20260605.md`](../../../analysis/evidence/phase_t_t2_target_expansion_20260605.md) · JSON `artifacts/monitoring/phase_t_t2_target_expansion_20260605.json`             |
| Phase T T3 objective redesign            | [`phase_t_t3_objective_redesign_20260605.md`](../../../analysis/evidence/phase_t_t3_objective_redesign_20260605.md) · JSON `artifacts/monitoring/phase_t_t3_objective_redesign_20260605.json`       |
| Phase T T4 feature redesign              | [`phase_t_t4_feature_redesign_20260605.md`](../../../analysis/evidence/phase_t_t4_feature_redesign_20260605.md) · JSON `artifacts/monitoring/phase_t_t4_feature_redesign_20260605.json`             |
| Phase T T5 dual metric eval              | [`phase_t_t5_dual_metric_eval_20260605.md`](../../../analysis/evidence/phase_t_t5_dual_metric_eval_20260605.md) · 第一候補 v1 **T-X1 NG**                                                           |
| Phase T T5-v1 failure diagnostic         | [`phase_t_t5_v1_failure_diagnostic_20260605.md`](../../../analysis/evidence/phase_t_t5_v1_failure_diagnostic_20260605.md)                                                                           |
| Phase T T5-v2 objective/target design    | [`phase_t_t5_v2_objective_target_design_20260605.md`](../../../analysis/evidence/phase_t_t5_v2_objective_target_design_20260605.md)                                                                 |
| Phase T T5-v2a positive residual pilot   | [`phase_t_t5_v2a_positive_residual_pilot_20260605.md`](../../../analysis/evidence/phase_t_t5_v2a_positive_residual_pilot_20260605.md) · **v2a_continue**                                            |
| Phase T T5-v2a threshold/top-k policy    | [`phase_t_t5_v2a_threshold_topk_policy_20260605.md`](../../../analysis/evidence/phase_t_t5_v2a_threshold_topk_policy_20260605.md) · 推奨 **top2_per_race**                                          |
| Phase T T5-v2b residual ranking ablation | [`phase_t_t5_v2b_residual_ranking_ablation_20260605.md`](../../../analysis/evidence/phase_t_t5_v2b_residual_ranking_ablation_20260605.md) · v2a 維持                                                |
| Phase T T5-v2c calibration               | [`phase_t_t5_v2c_calibration_20260605.md`](../../../analysis/evidence/phase_t_t5_v2c_calibration_20260605.md)                                                                                       |
| Phase T T6–T6-B evidence（未）           | `phase_t_t6_*` 以降                                                                                                                                                                                 |
| チェックリスト                           | [`phase_t_strong_l1_rebuild_checklist.md`](../../../analysis/checklists/phase_t_strong_l1_rebuild_checklist.md)                                                                                     |

---

## 9. backlog

| ID     | 内容                                | 状態                                                                                                                                                                  |
| ------ | ----------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| AUD-28 | Phase R L1 · t6-native 管線再設計   | **closed / NG · R5-final deferred**                                                                                                                                   |
| AUD-29 | **Phase T** strong L1 model rebuild | **active_lane_closed**（能動レーン 2026-06-09 · 正式 T-G6 オプション）                                                                                                |
| AUD-26 | v3 Operator 本番観察                | **進行中**（2026-06-08）— [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) |

---

## 10. 関連正本

- Phase R 計画: [`v37_phase_r_l1_pipeline_rebuild.md`](../phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)
- Phase R チェックリスト: [`v37_phase_r_checklist.md`](../phase-remediation/v37_phase_r_checklist.md)
- Phase T チェックリスト: [`phase_t_strong_l1_rebuild_checklist.md`](../../../analysis/checklists/phase_t_strong_l1_rebuild_checklist.md)
- Layer1 契約: [`layer1-decision-layer-spec.md`](../../../spec/layer1-decision-layer-spec.md)
- 実行 backlog: [`execution-backlog.md`](../../../guide/execution-backlog.md)
- 戦略 roadmap: [`strategy-and-roadmap.md`](../../../guide/strategy-and-roadmap.md)
