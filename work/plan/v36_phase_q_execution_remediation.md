# v36 Phase Q: 執行スタック再校正（Execution Stack Remediation）

Status: **Q1–Q7 完走 · Phase Q NO-GO クローズ · Phase R 起票済**  
Related: [`v35_phase_n_strategy_layer_remediation.md`](./v35_phase_n_strategy_layer_remediation.md) · [`v31_phase_i_layer1_t6_redesign.md`](./v31_phase_i_layer1_t6_redesign.md) · [`tactic-preset-v3-design-plan.md`](./tactic-preset-v3-design-plan.md) · [`pro_preset_quint_backtest_review_20260604.md`](../review/pro_preset_quint_backtest_review_20260604.md) · [`phase_q_q0_consensus_20260604.md`](../../docs/analysis/evidence/phase_q_q0_consensus_20260604.md)

**2026-06-08 後追い**: 戦術 v3 **Operator 本番試用 GO** — [`tactic_preset_v3_operator_prod_activation_20260608.md`](../../docs/analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · AUD-26 観察再開。Q7 NO-GO は **正式採用** の拒否であり、試用レーンと矛盾しない。

**2026-06-04**: Phase I（I3 キャリブ完走）· Phase N（NG クローズ）· 戦術 v3 O3（条件付き staging GO）· **pro_preset_quint 長期 BT（4198 レース）** の結果、全系 ROI 100% 未満を確定。**Phase N 次レーン**（selector / preset 再設計）を本 Phase に統合起票する。

---

## 0. 文書の目的

PRO 五束（標準 + 保守 / 分散 / 積極 / 勝負）の長期 OOF バックテストとコード横断レビューに基づき、**L1 校正 · L3–L4 執行層 · 計測基盤 · 封印検証** を一連の remediation として実施する計画である。

### 0.1 本書が答える問い

1. **なぜ Phase N / v3 staging の次に Phase Q か** — I3・N・v3 O1 完走後も pro_quint で全系不可であるため
2. **何をやり直すか** — L1 は校正中心の第2ラウンド · L3–L4 は設計再設計 · L2 は本 Phase の主対象外
3. **正本 BT は何か** — `pro_preset_quint`（4198 レース · 2 eval 窓 · 封印窓は Q6 で確保）
4. **何を触らないか** — 本番 TOML / flag · P0 週次運用 · OTP 本番配線 · UI 全面変更

### 0.2 一言結論（レビュー統合）

> **全系本番不可。順位能力（AUC 0.796）は温存しつつ、低確率帯 `pred_proba` の系統誤差と L3–L4 の馬券変換・選抜を通しで直す。閾値やプリセット数値だけの延命は禁止。**

---

## 1. 背景

### 1.1 pro_preset_quint 長期 BT（正本 · 2026-06-04）

| 項目             |                                         合算 |
| ---------------- | -------------------------------------------: |
| レース数         |                                         4198 |
| 相対 ROI 最大    |                              標準 **90.94%** |
| 標準 窓別        | 2023_2024 **111.73%** / 2024_2025 **61.77%** |
| モデル AUC (win) |                                        0.796 |
| ECE              |                                      2.38 pt |
| 封印窓           |                                   **未設定** |

正本レビュー: [`work/review/pro_preset_quint_backtest_review_20260604.md`](../review/pro_preset_quint_backtest_review_20260604.md)  
JSON: `artifacts/monitoring/pro_preset_quint_longterm_20260604.json`

### 1.2 前 Phase との関係

| Phase            | 結果                                                      | Phase Q との関係                                              |
| ---------------- | --------------------------------------------------------- | ------------------------------------------------------------- |
| **I (I0–I5)**    | D6 ROI 87.9% · I3 キャリブ完走                            | I3 は **第1ラウンド**。Q2 で pro_quint 合格基準の第2ラウンド  |
| **N (N0–N4)**    | `phase_n_closed_ng` · E5 再開不可                         | 次レーン（selector / preset）は **Q3–Q4 に吸収**              |
| **O (v3 戦術)**  | O3 完了 · AUD-12 · **Operator 本番試用 GO（2026-06-08）** | Q0–Q7 中は pause。**現行**: AUD-26 観察再開（正式 GO は未了） |
| **R (逆順馬単)** | Gate R 不採用 · クローズ                                  | Q6 以降の satellite 候補として参照のみ                        |

### 1.3 統合する既存タスク断片

| 由来                                    | Phase Q 配属                                                                                                                                    |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Phase N「新 selector 設計」             | Q4                                                                                                                                              |
| Phase N「preset 再設計」                | Q4                                                                                                                                              |
| I3/I3b キャリブ follow-up               | Q2                                                                                                                                              |
| 見送り仮想回収指標不整合                | Q1                                                                                                                                              |
| `_build_ticket_candidates` と重み不整合 | Q3                                                                                                                                              |
| AUD-7 `zone_filter`                     | Q3（Q6 まで本番 OFF 維持）                                                                                                                      |
| pro_quint `next_step`（DSR / 封印窓）   | Q6                                                                                                                                              |
| 資金制約 BT                             | Q5                                                                                                                                              |
| Doctrine P14 三連 EV（任意）            | Q3 **参照クローズ** — independent 維持（[P14 waiver](../../docs/analysis/evidence/doctrine_integration_gate4_p14_council_minutes_20260527.md)） |

### 1.4 本 Phase に含めないもの

- P0-A w23 全鎖（AUD-1〜4）— 週次運用トラック
- OTP-E 本番配線 — 研究 No-Go 継続
- マルチユーザー / 自動予測 — 別 Phase
- LightGBM アーキテクチャ全面刷新 — 非目的

---

## 2. スコープ（L1–L4）

| 層     | 扱い         | 内容                                                                             |
| ------ | ------------ | -------------------------------------------------------------------------------- |
| **L1** | 部分やり直し | Stage1 ランキングは温存。**校正第2ラウンド**（低確率帯過大評価 · EV 入力信頼性） |
| **L2** | 主対象外     | pro_quint は全系同一 OOF 単勝モデル。Decision / Meta 本番閾値は触らない          |
| **L3** | やり直し     | 券種候補 · ERI/EV · オッズ帯 · スリッページ · 券種生成と重みの一致               |
| **L4** | やり直し     | 閾値 · MILP/greedy · 購入率 · 五戦術役割分離 · 賭け金（Q5 で資金制約検証）       |

---

## 3. 工程

| ID     | 内容                                         | 状態                            | 主な成果物                                                                                                                                                     |
| ------ | -------------------------------------------- | ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Q0** | 合議 · スコープ固定 · AUD-26 pause 宣言      | ✅ **2026-06-04**               | 本計画 · [`phase_q_q0_consensus_20260604.md`](../../docs/analysis/evidence/phase_q_q0_consensus_20260604.md)                                                   |
| **Q1** | 計測基盤修正（見送り指標 · audit 分離）      | ✅ **2026-06-04**               | [`phase_q_q1_skip_metrics_20260604.md`](../../docs/analysis/evidence/phase_q_q1_skip_metrics_20260604.md) · S04/S08 分離 · `quality:backend` PASS              |
| **Q2** | L1 校正第2ラウンド                           | ✅ **2026-06-04**               | [`phase_q_q2_calibration_20260604.md`](../../docs/analysis/evidence/phase_q_q2_calibration_20260604.md) · 採用 `c8` · G-Q2 **PASS**                            |
| **Q3** | L3–L4 執行層（EV/ERI · オッズ帯 · 候補生成） | ✅ **2026-06-04**               | [`phase_q_q3_execution_layer_20260604.md`](../../docs/analysis/evidence/phase_q_q3_execution_layer_20260604.md) · 8 券種候補 · c8 OOF 中間 BT                  |
| **Q4** | プリセット · selector 再設計                 | ✅ **2026-06-05**               | [`phase_q_q4_preset_selector_20260604.md`](../../docs/analysis/evidence/phase_q_q4_preset_selector_20260604.md) · G-Q4 **PASS**                                |
| **Q5** | 資金制約 BT                                  | ✅ **2026-06-05**               | [`phase_q_q5_capital_constraint_20260604.md`](../../docs/analysis/evidence/phase_q_q5_capital_constraint_20260604.md) · G-Q6 precheck **要再評価**（4/5 破産） |
| **Q6** | 封印窓 · DSR / PBSR · 採用 GO/NO-GO          | ✅ **2026-06-05** · **G-Q6 NG** | [`phase_q_q6_holdout_gate_20260604.md`](../../docs/analysis/evidence/phase_q_q6_holdout_gate_20260604.md) · `proceed: False`                                   |
| **Q7** | 本番反映判断 · AUD-26 再開可否               | ⏳ 未着手                       | staging / prod flag · 層 C `T_preset` 解凍判断                                                                                                                 |

### 3.1 依存関係

```text
Q0 ──┬──→ Q1 ──→ Q3 ──→ Q4 ──→ Q5 ──→ Q6 ──→ Q7
     └──→ Q2 ────────────┘
```

- **Q1 と Q2 は Q0 後に並行可能**
- **Q3 は G-Q2（中間ゲート）PASS 後** — 汚染 EV への閾値延命を禁止
- **Q6 まで本番 TOML / `VANGUARD_TACTIC_PROFILE_V2` 本番 flag 変更禁止**

---

## 4. 各工程の詳細

### Q1 — 計測基盤

| 項目                 | 現状                                        | Q1 目標                                                                   |
| -------------------- | ------------------------------------------- | ------------------------------------------------------------------------- |
| 見送り仮想回収 S04   | `below_ev` + `executable_not_selected` 混在 | `below_ev` / `executable_not_selected` / `all_skipped` を分離 headline 化 |
| `_skip_metrics` note | 「EV 通過未購入のみ」と記載                 | 実装と一致                                                                |
| レポート S08         | 理由別は部分対応                            | S04 と定義を同期                                                          |

### Q2 — L1 校正第2ラウンド

**入力**: 現行 OOF CSV（`artifacts/baseline/oof_predictions_*.csv`）または I3b 系出力  
**参照**: [`layer1_t6_i3_calibration_20260603.md`](../../docs/analysis/evidence/layer1_t6_i3_calibration_20260603.md)（第1ラウンド）

| 観点            | 第1ラウンド後も残る問題                      |
| --------------- | -------------------------------------------- |
| bin 1–3         | 予測 3.9–5.1% vs 実測 0.7–3.5% — 3〜4 倍過大 |
| EV パラドックス | 標準 ERI 1.25+ 帯 ROI **84.26%**（最悪）     |

**Non-goal**: Stage1 特徴量行列の全面再設計（Phase I I2 相当の再実施）

### Q3 — L3–L4 執行層

| 項目         | 方向性（合議前のたたき台）                                                            |
| ------------ | ------------------------------------------------------------------------------------- |
| 券種候補     | **案 A 確定（Q0）** — Q3 で `_build_ticket_candidates` に三連複 · 三連単 · 枠連を実装 |
| オッズ帯     | 5–10 倍帯（標準 ROI 32.55%）· 20 倍超の損失源を **校正後 BT** で検証                  |
| EV 閾値      | `ev_threshold_* = 0.0`（= ERI ≥ 1.0）の見直しは **校正後**                            |
| zone_filter  | AUD-7 — Q3 オフラインのみ                                                             |
| スリッページ | 高オッズ帯の楽観性（3% 固定）を sensitivity 化                                        |

### Q4 — プリセット · selector

| プリセット | pro_quint 所見              | Q4 方向性                                     |
| ---------- | --------------------------- | --------------------------------------------- |
| 標準       | 相対最良 · 後半窓崩壊       | monitor-only 維持 · 校正後再評価              |
| 保守       | 購入率 74% · DD 悪化        | 購入率大幅削減 · DD ≤ 標準を絶対条件          |
| 分散       | 見送り逆転 · ROI 80.96%     | 封印 · 再設計                                 |
| 積極       | 保守と 75% 重複 · 相関 0.85 | 保守と差別化（レース · 買い目 · 参戦機会）    |
| 勝負       | 馬単 107.69% · 単勝が足引き | 馬単特化は **Q6 封印窓での sensitivity のみ** |

### Q5 — 資金制約 BT

現行 Max DD は初期資金 10 万円固定 · 残高不足停止なしのため 100% 超 DD になりうる。  
Q5 では **追加入金なし · 残高不足時購入停止 · 日次/連敗停止** を入れた BT を追加する。

**成果** ([`phase_q_q5_capital_constraint_20260604.md`](../../docs/analysis/evidence/phase_q_q5_capital_constraint_20260604.md)):

| ルール          | 内容                                                                            |
| --------------- | ------------------------------------------------------------------------------- |
| baseline        | 初期 10 万 · 追加入金禁止 · 購入額 > 残高 → レース見送り · 残高 < 100 円 → 破産 |
| optional guards | 日次 -30% / 連敗 5 — **sensitivity のみ · G-Q6 未採用**                         |

| プリセット | fixed Max DD | constrained Max DD | 破産    |
| ---------- | -----------: | -----------------: | ------- |
| 標準       |     -123.70% |            -99.91% | No      |
| 保守       |     -105.88% |            -99.93% | **Yes** |
| 分散       |     -583.01% |            -99.98% | **Yes** |
| 積極       |     -174.98% |            -99.94% | **Yes** |
| 勝負       |     -198.04% |           -100.00% | **Yes** |

再現: `uv run task analysis:run-phase-q5-capital-batch`

### Q6 — 封印 · 統計

| 項目           | 要件                                                                        |
| -------------- | --------------------------------------------------------------------------- |
| 封印窓         | **2026-01-01 〜 2026-03-31**（Q0 確定）— eval 窓と **非重複** · 母数確認 ✅ |
| DSR / PBSR     | 指南書 §6 相当 — eval 窓 **DSR=0.61 · PBO=0.20**                            |
| 正本 BT 再実行 | c8 OOF · Q4 プロファイル反映済                                              |
| holdout BT     | 専用窓 `sealed_2026Q1` · **858 レース**                                     |

**G-Q6 結果** ([`phase_q_q6_holdout_gate_20260604.md`](../../docs/analysis/evidence/phase_q_q6_holdout_gate_20260604.md)):

| チェック                | 結果                                   |
| ----------------------- | -------------------------------------- |
| holdout 全系 ROI ≥ 100% | **NG**（標準 68.0% · 最高 85.4% 分散） |
| 月別 ROI ≥ 90%          | **NG**（2026-01/03 が大幅未達）        |
| Q5 破綻なし             | **NG**（eval 窓 4/5 破産）             |
| holdout 資金制約破綻    | **PASS**                               |
| **proceed**             | **False**                              |

再現: `uv run task analysis:run-phase-q6-holdout-batch`

### Q7 — 本番判断

- Q6 PASS 時のみ AUD-26 staging 観察 **再開** を合議
- 層 C `T_preset` · TP-O5 · 本番 flag — Gate O2 系条件と整合
- AUD-7 zone_filter 本番反映は Q7 または Doctrine Gate 後

---

## 5. 合格条件（ゲート）

### G-Q2（中間 · Q2→Q3）

| metric                       | minimum                                |
| ---------------------------- | -------------------------------------- |
| 低確率帯（0–8%）平均絶対誤差 | < 0.5 pt（目標）                       |
| ECE                          | < 0.8 pt（目標 · 現状 2.38 pt）        |
| ERI 1.25+ 帯 ROI 逆転        | **解消または大幅緩和**（必須確認項目） |

### G-Q4（構造 · Q4 完了）

| metric                   | minimum                                        |
| ------------------------ | ---------------------------------------------- |
| 分散: 見送り仮想回収     | < 購入群回収（executable_not_selected ベース） |
| 保守: Max DD             | ≤ 標準（同 BT 設定）                           |
| 積極 vs 保守: 買い目重複 | < 50%（目標 · 現状 75.4%）                     |

### G-Q6（採用 · Q6）

| metric              | minimum                                       |
| ------------------- | --------------------------------------------- |
| 封印窓 全系合算 ROI | ≥ 100%                                        |
| 封印窓 窓別 ROI     | 片窓 **90% 未満なし**（Q0 確定 · 指南書準拠） |
| Q5 資金制約 BT      | 破綻シナリオなし（定義は Q5 evidence で固定） |
| `proceed`           | True（evidence 上）                           |

**Non-goal**: eval 窓（2023_2024 / 2024_2025）のみでの slicing 採用

---

## 6. 禁止（Q0–Q6）

- 本番 `best_portfolio_config.toml` / portfolio 差替
- `VANGUARD_TACTIC_PROFILE_V2=1` の本番 flag 切替（staging dev/NAS のみ Q7 判断まで）
- adoption / freeze / E5 再開（N4 `not_approved` 継続）
- G-Q2 未 PASS での EV 閾値 · オッズ帯本番反映
- eval 窓 slicing のみを根拠とした本番採用
- Phase M L2 slice 定義の変更

---

## 7. 成果物（予定）

| 種別                  | パス                                                                                                                                                                                                  |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 計画書                | `work/plan/v36_phase_q_execution_remediation.md`                                                                                                                                                      |
| チェックリスト        | `work/plan/v36_phase_q_checklist.md`                                                                                                                                                                  |
| Q0 evidence           | [`phase_q_q0_kickoff_20260604.md`](../../docs/analysis/evidence/phase_q_q0_kickoff_20260604.md) · [`phase_q_q0_consensus_20260604.md`](../../docs/analysis/evidence/phase_q_q0_consensus_20260604.md) |
| Q1 evidence           | [`phase_q_q1_skip_metrics_20260604.md`](../../docs/analysis/evidence/phase_q_q1_skip_metrics_20260604.md)                                                                                             |
| Q6 母数確認           | [`phase_q_q6_holdout_race_count_20260604.md`](../../docs/analysis/evidence/phase_q_q6_holdout_race_count_20260604.md)                                                                                 |
| 正本 BT レビュー      | `work/review/pro_preset_quint_backtest_review_20260604.md`                                                                                                                                            |
| 比較 evidence         | `docs/analysis/evidence/pro_preset_quint_longterm_comparison_20260604.md`                                                                                                                             |
| Q6 holdout gate       | [`phase_q_q6_holdout_gate_20260604.md`](../../docs/analysis/evidence/phase_q_q6_holdout_gate_20260604.md)                                                                                             |
| Q6 holdout OOF (c8)   | `artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band/oof_predictions_sealed_2026Q1.csv`                                                                                                     |
| Q6 holdout BT JSON    | `artifacts/monitoring/phase_q_q6_pro_quint_bt_c8_race_wise_popularity_band_20260604.json`                                                                                                             |
| Q2 evidence           | [`phase_q_q2_calibration_20260604.md`](../../docs/analysis/evidence/phase_q_q2_calibration_20260604.md)                                                                                               |
| Q2 JSON               | `artifacts/monitoring/phase_q_q2_calibration_20260604.json`                                                                                                                                           |
| Q2 校正 OOF (採用 c8) | `artifacts/baseline_q2_calibrated/c8_race_wise_popularity_band/oof_predictions_2023_2024.csv` · `..._2024_2025.csv`                                                                                   |
| Q2 pro_quint BT (c8)  | `artifacts/monitoring/phase_q_q2_pro_quint_bt_c8_race_wise_popularity_band_20260604.json`                                                                                                             |
| Q3 evidence           | [`phase_q_q3_execution_layer_20260604.md`](../../docs/analysis/evidence/phase_q_q3_execution_layer_20260604.md)                                                                                       |
| Q3 pro_quint BT (c8)  | `artifacts/monitoring/phase_q_q3_pro_quint_bt_c8_race_wise_popularity_band_20260604.json`                                                                                                             |
| backlog               | `docs/guide/execution-backlog.md` **AUD-27**                                                                                                                                                          |

---

## 8. 工程分岐

```text
Phase I ──→ Phase N (NG) ──→ Phase Q (Q0 起票)
Phase O (v3 · Operator 試用 2026-06-08) ──┘
                                      │
                    ┌─────────────────┴─────────────────┐
                    │                                   │
              Q6 PASS (G-Q6)                      Q6 NG ✅
                    │                                   │
         Q7 staging 再開 · 層 C 解凍判断          Phase Q NO-GO クローズ ✅
         AUD-26 再開合議                         → Phase R（L1 管線再設計）

P0 / Doctrine W1 ── **2026-06-08 完走**（AUD-1〜5）· W2=w24 待ち
Phase M shadow ── 並行継続（AUD-16）
```

---

## 9. 関連正本

- BT 指南書: [`docs/guide/backtest_reporting_guide.md`](../../docs/guide/backtest_reporting_guide.md)
- 戦術 v3: [`tactic-preset-v3-design-plan.md`](./tactic-preset-v3-design-plan.md)
- 実行 backlog: [`docs/guide/execution-backlog.md`](../../docs/guide/execution-backlog.md)
- システム設計 L1–L4: [`docs/spec/system-design.md`](../../docs/spec/system-design.md) §4 · §7
