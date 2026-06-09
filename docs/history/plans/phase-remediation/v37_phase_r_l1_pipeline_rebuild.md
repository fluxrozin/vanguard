# v37 Phase R: L1 · t6-native データ管線再設計

Status: **closed / NG · administrative_ng_close（2026-06-05）** · R5-final **deferred** · 次レーン **Phase T conditional_active**  
Related: [`v36_phase_q_execution_remediation.md`](../phase-remediation/v36_phase_q_execution_remediation.md) · [`phase_q_q7_no_go_closure_20260605.md`](../../../analysis/evidence/phase_q_q7_no_go_closure_20260605.md) · [`phase_q_full_report_20260605.md`](../../../analysis/evidence/phase_q_full_report_20260605.md) · [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md) · [`pro_preset_quint_backtest_review_20260604.md`](../../../review/archives/pro_preset_quint_backtest_review_20260604.md)

**2026-06-05**: Phase Q **G-Q6 NO-GO** · Q7 合議で **`phase_q_closed_no_go`**。Q2/Q4 は eval 窓 PASS だが **封印窓突破不可** を確認した **棄却実験** として Phase Q をクローズする。本 Phase は **モデル改善より前に診断固定** から入り、L1 · t6-native データ管線の再設計を行う。

---

## 0. 文書の目的

Phase Q で確定した **「執行層・戦術層だけでは封印窓を突破できない」** という結論を受け、**L1（予測 · 校正）と t6-native データ管線** を根から見直す計画である。

### 0.1 本書が答える問い

1. **なぜ Phase Q の次に Phase R か** — Q6 で L1 校正第2ラウンド（c8）+ Q4 構造 PASS 後も holdout ROI 68〜85% であるため
2. **何をやり直すか** — t6-native 管線監査 · L1 再 WF · 特徴量監査 · 校正第3ラウンド · 新 holdout 封印
3. **何を触らないか** — 本番 TOML / flag · Q 延長チューニング · 2026 Q1 を採用判定に使うこと
4. **Phase Q 資産はどうするか** — Q1–Q6 の計測 · 校正 · ゲート設計は **検証インフラとして温存**（本番 OFF）

### 0.2 一言結論

> **L1 とデータ管線の診断を先に固定し、新 holdout のみで採用 GO/NO-GO を行う。validation ROI 100% 超は採用根拠にしない。**

---

## 1. 背景

### 1.1 Phase Q クローズサマリ

| 工程    | 結果                                     | Phase R への示唆            |
| ------- | ---------------------------------------- | --------------------------- |
| Q2 G-Q2 | **PASS**（c8 · ERI 逆転改善）            | 校正だけでは不十分          |
| Q4 G-Q4 | **PASS**（保守 · 積極差別化 · 分散封印） | 戦術構造は eval 上整合      |
| Q5      | eval **4/5 破産**                        | 資金制約下でも holdout 未達 |
| Q6 G-Q6 | **NG** · 標準 **68%** · 最高 **85%**     | **L1 / 管線再設計が必要**   |

正本: [`phase_q_full_report_20260605.md`](../../../analysis/evidence/phase_q_full_report_20260605.md)

### 1.2 holdout の二段階扱い

| 窓                     | 期間                     | 役割                               | 採用 GO/NO-GO        |
| ---------------------- | ------------------------ | ---------------------------------- | -------------------- |
| **2026 Q1**            | 2026-01-01 〜 2026-03-31 | **診断済み holdout**（Q6 使用済）  | **不可**             |
| **新 holdout（候補）** | 2026-04-01 〜 2026-06-30 | **未使用 · R0 で母数確認後に封印** | **唯一の採用判定窓** |

**2026 Q1** は失敗分解 · 原因分析 · 市場 baseline 比較にのみ使用する。

### 1.3 eval 窓（validation）の位置づけ

| 窓                    | 用途                                       |
| --------------------- | ------------------------------------------ |
| 2023_2024 · 2024_2025 | WF 学習 · 校正 fit · 中間ゲート（G-R2 等） |
| eval 窓 ROI 100% 超   | **採用根拠にならない**（R-G4 で明文化）    |

---

## 2. スコープ

### 2.1 In scope

| 領域      | 内容                                                                               |
| --------- | ---------------------------------------------------------------------------------- |
| **R0**    | 新 holdout 封印宣言 · レース母数 evidence                                          |
| **R1**    | t6-native データ管線監査（feature · OOF · settlement 整合）                        |
| **R2**    | 2026 Q1 holdout **失敗分解**（月別 · 券種 · 人気帯 · 見送り理由）                  |
| **R3**    | **市場オッズ baseline**（implied prob · favorite-only 等）                         |
| **R4**    | L1 再 WF · 特徴量監査 · **校正第3ラウンド**                                        |
| **R5**    | Phase Q 資産（c8 · Q4 プロファイル · Q5 資金制約）の **再接続 BT**（本番載せない） |
| **Gates** | R-G1 〜 R-G5（§5）                                                                 |

### 2.2 Out of scope（本 Phase）

- 本番 TOML / portfolio 差替
- v3 本番 flag ON · AUD-26 staging 再開
- Q4 プリセット数値の延命チューニング
- E5 t6-native adoption 再開
- UI 全面変更

### 2.3 Phase Q 温存資産（再接続対象 · 本番 OFF）

- Q1 見送り指標 · Q2 c8 · Q3 券種 · Q4 プロファイル · Q5 資金制約 · Q6 ゲート設計

---

## 3. 工程（R0–R5）

| ID     | 名称               | 目的                                                    | 主な成果物                                             |
| ------ | ------------------ | ------------------------------------------------------- | ------------------------------------------------------ |
| **R0** | 新 holdout 封印    | 2026 Q2 候補窓の母数確認 · **封印宣言**（fit 禁止）     | `phase_r_r0_new_holdout_seal_YYYYMMDD.md`              |
| **R1** | t6-native 管線監査 | feature 生成 · OOF パイプライン · settlement 整合の監査 | `phase_r_r1_pipeline_audit_YYYYMMDD.md`                |
| **R2** | 2026 Q1 失敗分解   | Q6 NO-GO の原因を券種 · 月 · 帯別に分解                 | `phase_r_r2_holdout_failure_decomposition_YYYYMMDD.md` |
| **R3** | 市場 baseline      | implied prob / 単純ルール vs モデルの差分               | `phase_r_r3_market_baseline_YYYYMMDD.md`               |
| **R4** | L1 再 WF · 校正第3 | 特徴量監査 · 新 WF OOF · c9+ 校正候補                   | `phase_r_r4_l1_rebuild_YYYYMMDD.md`                    |
| **R5** | Q 資産再接続 BT    | c8/Q4/Q5 を新 L1 OOF に載せ替えた pro_quint BT          | `phase_r_r5_q_asset_reconnect_YYYYMMDD.md`             |

### 3.1 着手順（推奨）

```text
R0（封印） ──→ R1（管線） ──→ R2 + R3（診断 · 並行可）
                                    │
                                    ▼
                              R4（L1 改善）
                                    │
                                    ▼
                              R5（再接続 BT）
                                    │
                                    ▼
                         新 holdout で R-G5
```

**初動**: R0 完了後、**R2（失敗分解）と R3（市場 baseline）** から着手する（L1 改善前の安全な診断）。

### 3.2 R0 — 新 holdout 封印

- 候補: **2026-04-01 〜 2026-06-30**
- レース母数 · 決済可用性を Q6 と同型で evidence 化
- 封印後は **fit · 閾値探索 · 採用判断のいずれにも使用しない**（R-G5 のみ）

### 3.3 R1 — t6-native 管線監査

Phase I（I1–I5）以降の管線変更を横断監査する。

- OOF 生成パス · feature 列 · t6 vs settlement odds の整合
- legacy 混入 · リーク候補 · 窓 slicing の再現性
- 監査結果は **R4 着手前の go/no-go** とする

### 3.4 R2 — 2026 Q1 失敗分解

Q6 holdout BT を入力に、次を分解する。

- 月別 · 券種別 · 人気帯 · ERI 帯 · skip 理由（Q1 指標）
- 「モデル誤差 vs 執行層 vs 市場効率」の寄与仮説
- **2026 Q1 は診断専用** — この分解結果を R4 の fit に使わない

### 3.5 R3 — 市場オッズ baseline

- implied probability（1/odds 正規化）· favorite · top-3 等の単純 baseline
- pro_quint 同一窓 · 同一予算で ROI 比較
- モデルが market を上回れない帯の特定

### 3.6 R4 — L1 再 WF · 校正第3

- I2 特徴量 · I3/I3b · Q2 c8 の lineage を整理
- 特徴量重要度 · 帯別 calibration gap の再計測
- 校正第3ラウンド候補（isotonic / band / race-wise 等）を **eval 窓のみ** で評価
- 新 OOF artifact パスを本書 §7 に追記

### 3.7 R5 — Phase Q 資産再接続

- Q2 c8 · Q4 プロファイル · Q5 資金制約を **新 L1 OOF** に載せ替え
- pro_quint 再 BT（eval 窓 + **新 holdout のみ** で G-R5）
- **本番 flag / TOML は変更しない**

---

## 4. 構造ゲート（G-R1 〜 G-R5）

| Gate     | 名称            | PASS 条件（概要）                                                                     |
| -------- | --------------- | ------------------------------------------------------------------------------------- |
| **G-R1** | 管線監査        | R1 で **blocker 0 件** または remediation 計画付き waiver                             |
| **G-R2** | 失敗分解完了    | R2 evidence が月 · 券種 · 帯別の分解表を含む                                          |
| **G-R3** | 市場 baseline   | R3 で baseline 定義 · モデル差分表が固定                                              |
| **G-R4** | L1 中間合格     | eval 窓で ECE 改善 · ERI 逆転非悪化 · **ROI 100% 超は採用根拠にしない**               |
| **G-R5** | 新 holdout 採用 | **新 holdout のみ** · 標準 ROI ≥ 100% · 月別 ≥ 90% · DSR/PBO 警告閾値 · Q5 型資金制約 |

### 4.1 G-R4 明文化（validation 限界）

> **validation（eval 窓）で ROI 100% 超を満たしても、それは採用根拠ではない。採用判断は新 holdout のみで行う。**

### 4.2 分散プリセット復活条件

Phase Q Q4 で **封印** した分散プリセットを復活させる場合、次 **両方** を満たすこと。

1. **見送り逆転の解消**（Q4 当時の waiver 条件）
2. **G-Q4 同型の構造ゲート再通過**（保守 DD ≤ 標準 · 積極 vs 保守重複 < 50% 等）

eval 窓だけの改善では復活しない。

### 4.3 G-R5 採用条件（Q6 継承 · 新 holdout 適用）

| 条件                   | 閾値                                       |
| ---------------------- | ------------------------------------------ |
| 標準 holdout ROI       | ≥ **100%**                                 |
| 月別 ROI（holdout 内） | 各月 ≥ **90%**                             |
| DSR                    | ≥ **0.80**（警告閾値）                     |
| PBO (CSCV)             | ≤ **0.50**                                 |
| 資金制約               | Q5 同型 · 破産プリセット **0**（標準必須） |

---

## 5. 禁止事項

| タイミング | 禁止                                                                                                                                     |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| R0–R-G5    | 本番 TOML / portfolio 差替                                                                                                               |
| R0–R-G5    | v3 本番 flag ON · AUD-26 再開                                                                                                            |
| 常時       | **2026 Q1 を採用 GO/NO-GO に使用**                                                                                                       |
| 常時       | eval 窓 slicing のみでの本番 GO                                                                                                          |
| R4 未 PASS | EV 閾値 · オッズ帯の延命チューニングを採用根拠に                                                                                         |
| Post-Q     | Phase Q §Q7 禁止事項一覧（[`phase_q_q7_no_go_closure_20260605.md`](../../../analysis/evidence/phase_q_q7_no_go_closure_20260605.md) §5） |

---

## 6. 工程分岐

```text
Phase Q (NO-GO クローズ) ──→ Phase R (R0 起票)
                                      │
                    ┌─────────────────┴─────────────────┐
                    │                                   │
              R-G5 PASS                           R-G5 NG
                    │                                   │
         R6 合議 · staging 再検討              Phase R NG クローズ
         （別計画で起票）                      → **Phase T** active（[`v38_phase_t_strong_l1_rebuild.md`](../phase-remediation/v38_phase_t_strong_l1_rebuild.md)）
                                              minutes: [`phase_r_r6_closure_minutes_20260605.md`](../../../analysis/evidence/phase_r_r6_closure_minutes_20260605.md)（DRAFT → R5-final 後 FINAL）

P0 / Doctrine W1 ── 並行（AUD-1〜4）
Phase M shadow ── 並行継続（AUD-16）
AUD-26 staging ── **Operator 本番観察**（2026-06-08 · [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md)）
```

---

## 7. Artifact 台帳（着手時点）

| 種別                     | パス                                                                                                                                      |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Phase Q c8 OOF           | `artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band/`                                                                          |
| Q6 holdout OOF           | `.../oof_predictions_sealed_2026Q1.csv`                                                                                                   |
| pro_quint 正本 BT        | `artifacts/monitoring/pro_preset_quint_longterm_20260604.json`                                                                            |
| Q7 クローズ JSON         | `artifacts/monitoring/phase_q_q7_no_go_closure_20260605.json`                                                                             |
| R0 holdout OOF slice     | `artifacts/baseline_t6_native/i5/oof_predictions_sealed_2026Q2.csv`                                                                       |
| R0 settlement supplement | `artifacts/monitoring/preset_backtest_milp_settlement/settlement_supplement_sealed_2026Q2.csv`                                            |
| R0 evidence              | [`phase_r_r0_new_holdout_seal_20260605.md`](../../../analysis/evidence/phase_r_r0_new_holdout_seal_20260605.md)                           |
| R1 pipeline audit JSON   | `artifacts/monitoring/phase_r_r1_pipeline_audit_20260605.json`                                                                            |
| R1 evidence              | [`phase_r_r1_pipeline_audit_20260605.md`](../../../analysis/evidence/phase_r_r1_pipeline_audit_20260605.md)                               |
| R2 evidence              | [`phase_r_r2_holdout_failure_decomposition_20260605.md`](../../../analysis/evidence/phase_r_r2_holdout_failure_decomposition_20260605.md) |
| R3 evidence              | [`phase_r_r3_market_baseline_20260605.md`](../../../analysis/evidence/phase_r_r3_market_baseline_20260605.md)                             |
| R4 calibrated OOF        | `artifacts/baseline_r4_calibrated/{c8_baseline,c9_favorite1_band_scale,c10_c8_isotonic_stack,c11_low_proba_then_c8}/`                     |
| R4 evidence              | [`phase_r_r4_l1_rebuild_20260605.md`](../../../analysis/evidence/phase_r_r4_l1_rebuild_20260605.md)                                       |
| R5 holdout c8 OOF        | `artifacts/baseline_r4_calibrated/c8_baseline/oof_predictions_sealed_2026Q2.csv`                                                          |
| R5 precheck evidence     | [`phase_r_r5_q_asset_reconnect_precheck_20260605.md`](../../../analysis/evidence/phase_r_r5_q_asset_reconnect_precheck_20260605.md)       |
| R5-final readiness       | [`phase_r_r5_final_readiness_20260605.md`](../../../analysis/evidence/phase_r_r5_final_readiness_20260605.md)                             |
| R5-final evidence (未)   | `phase_r_r5_q_asset_reconnect_final_20260605.md`                                                                                          |

---

## 8. backlog

| ID     | 内容                                  | 状態                                                                                                                                                                  |
| ------ | ------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| AUD-27 | Phase Q 執行スタック再校正            | **クローズ**（Q7 NO-GO）                                                                                                                                              |
| AUD-28 | **Phase R** L1 · t6-native 管線再設計 | **closed / NG · R5-final deferred**                                                                                                                                   |
| AUD-29 | **Phase T** strong L1 model rebuild   | **conditional_active**                                                                                                                                                |
| AUD-26 | v3 Operator 本番観察                  | **進行中**（2026-06-08）— [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) |

---

## 9. 関連正本

- Phase Q 計画: [`v36_phase_q_execution_remediation.md`](../phase-remediation/v36_phase_q_execution_remediation.md)
- Phase Q チェックリスト: [`v36_phase_q_checklist.md`](../phase-remediation/v36_phase_q_checklist.md)
- Phase I L1 再設計: [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md)
- BT 指南書: [`docs/guide/backtest_reporting_guide.md`](../../../guide/backtest_reporting_guide.md)
- 実行 backlog: [`docs/guide/execution-backlog.md`](../../../guide/execution-backlog.md)
