# v36 Phase Q — チェックリスト

Status: **§0 確認済 · Q1–Q7 完走 · Phase Q NO-GO クローズ**  
計画正本: [`v36_phase_q_execution_remediation.md`](../phase-remediation/v36_phase_q_execution_remediation.md)  
合議: [`phase_q_q0_consensus_20260604.md`](../../../analysis/evidence/phase_q_q0_consensus_20260604.md)

**2026-06-08 後追い**: 戦術 v3 **Operator 本番試用 GO** — AUD-26 観察再開（[`tactic_preset_v3_operator_prod_activation_20260608.md`](../../../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md)）。§0–§Q7 の pause 記述は **当時の合意** として維持する。

---

## 0. 着手前（全工程共通）

- [x] 本計画 §0–§6 を読了した
- [x] 正本 BT レビューを読了した — [`pro_preset_quint_backtest_review_20260604.md`](../../../review/archives/pro_preset_quint_backtest_review_20260604.md)
- [x] Phase N NG · v3 staging pause · E5 再開不可の前提を理解した — N4 [`layer1_t6_n4_gate_decision_20260603.md`](../../../analysis/evidence/layer1_t6_n4_gate_decision_20260603.md) · AUD-26 pause
- [x] 本番 TOML / flag 変更禁止を理解した — Q0 合議 §5 · 禁止事項表
- [x] eval 窓 slicing のみでの採用判断をしないことを確認した — 封印窓 2026 Q1 · Q6 holdout 専用

**§0 完了条件**: ✅ **2026-06-05** 確認済 · Q3 以降の着手前提を満たす。

---

## Q0 — 合議 · スコープ固定

- [x] 計画書起票 — `v36_phase_q_execution_remediation.md`
- [x] チェックリスト起票 — 本書
- [x] Q0 kickoff evidence — [`phase_q_q0_kickoff_20260604.md`](../../../analysis/evidence/phase_q_q0_kickoff_20260604.md)
- [x] backlog AUD-27 登録確認
- [x] AUD-26（v3 staging 観察）**pause** を backlog に明記
- [x] Q0 合議 — [`phase_q_q0_consensus_20260604.md`](../../../analysis/evidence/phase_q_q0_consensus_20260604.md)
- [x] 三連 · 枠連: **案 A** — Q3 で候補生成実装
- [x] 封印窓: **2026-01-01 〜 2026-03-31**

**Q0 完了条件**: ✅ 合議記録済 · **Q1/Q2 着手 OK**

---

## Q1 — 計測基盤修正

- [x] `_skip_metrics` の note と `_virtual_recovery_from_skipped` の入力を一致
- [x] audit 収集で `below_ev` / `executable_not_selected` を JSON カウンタとレポート headline に分離
- [x] 指南書 §5.6 見送り品質表（S04 / S08）が定義どおり再生成される — 正本 BT 再生成済（S04=選抜未採用 84.52% · EV未達は S08 分離）
- [x] 単体テストまたは回帰 BT で指標差分を evidence 化 — [`phase_q_q1_skip_metrics_20260604.md`](../../../analysis/evidence/phase_q_q1_skip_metrics_20260604.md)
- [x] `uv run task quality:backend` PASS

**Q1 完了条件**: ✅ pro_quint レビュー再生成で S04 が `executable_not_selected` 正本を headline に載せた。

---

## Q2 — L1 校正第2ラウンド

- [x] 第1ラウンド（I3/I3b）結果を baseline として引用
- [x] 低確率帯（bin 1–3）の校正手法を 1 つ以上評価（isotonic / band / holdout 等）
- [x] ECE · bin 別 gap を before/after 表で evidence 化
- [x] **G-Q2**: ERI 1.25+ 帯逆転の改善を pro_quint 系 BT で確認 — **PASS** (`c8_race_wise_popularity_band`)
- [x] 新校正出力の OOF artifact パスを計画書 §7 に追記

**Q2 完了条件**: ✅ **G-Q2 PASS** — Q3 着手解禁。

---

## Q3 — L3–L4 執行層

- [x] 券種候補と `TacticProfile.bet_type_weights` の整合（実装 or doc 同期）— `_build_ticket_candidates` に trio/trifecta/frame_quinella 追加 (案 A)
- [x] EV/ERI · オッズ帯 · スリッページの変更を evidence 1 枚に固定 — [`phase_q_q3_execution_layer_20260604.md`](../../../analysis/evidence/phase_q_q3_execution_layer_20260604.md)
- [x] AUD-7 zone_filter — オフライン BT のみ（本番 OFF 維持）— evidence §1 明記
- [x] （任意）Doctrine P14 三連 EV — **参照完了・不採用**（2026-05-27 waiver · Q3 は independent + calibrator — [`phase_q_q3_execution_layer_20260604.md` §5](../../../analysis/evidence/phase_q_q3_execution_layer_20260604.md)）
- [x] pro_quint 再 BT（中間）— c8 OOF 固定 · Q2 vs Q3 効果分離

**Q3 完了条件**: ✅ L3–L4 変更が artifact に載り、eval 窓 BT が再現可能であること。

---

## Q4 — プリセット · selector 再設計

- [x] 保守: 購入率削減 · DD ≤ 標準の設計 — budget_ratio 0.38 · min_eri +0.20 · Max DD -1.06 ≤ 標準 -1.24
- [x] 分散: 見送り逆転解消または **封印** 方針の確定 — **封印** (`Q4_SEALED_TACTICS` · G-Q4 waiver)
- [x] 積極 vs 保守: 重複率・相関の差別化 — win/quinella vs show · 重複 **0%** (目標 <50%)
- [x] 勝負: 単勝足引き — sensitivity のみ（採用判断は Q6 まで禁止）— プロファイル変更なし
- [x] **G-Q4** 構造ゲートを pro_quint BT で確認 — **PASS** [`phase_q_q4_preset_selector_20260604.md`](../../../analysis/evidence/phase_q_q4_preset_selector_20260604.md)

**Q4 完了条件**: ✅ **G-Q4 PASS** — 五戦術が役割定義と BT 上で整合すること。

---

## Q5 — 資金制約 BT

- [x] 初期資金 · 追加入金なし · 残高不足停止のルールを evidence に固定
- [x] 日次損失上限 / 連敗停止（採用する場合）を定義 — baseline なし · optional guards は sensitivity のみ（未採用）
- [x] 現行 Max DD（10 万固定）との比較表
- [x] pro_quint 五束で資金制約 BT を実行 — [`phase_q_q5_capital_constraint_20260604.md`](../../../analysis/evidence/phase_q_q5_capital_constraint_20260604.md)

**Q5 完了条件**: ✅ 破綻シナリオの有無が表形式で読めること。**G-Q6 precheck**: 4/5 プリセットで破産（標準のみ残存）— Q6 で再評価。

---

## Q6 — 封印窓 · DSR · 採用 GO/NO-GO

- [x] 2026 Q1（2026-01 〜 2026-03）OOF · 決済データ可用性とレース母数を evidence 化 — [`phase_q_q6_holdout_race_count_20260604.md`](../../../analysis/evidence/phase_q_q6_holdout_race_count_20260604.md)（858 レース · 決済 100% · **holdout_race_count_ok**）
- [x] 封印窓 BT 専用実行（eval 窓 CSV を holdout に流用しない）— [`phase_q_q6_holdout_gate_20260604.md`](../../../analysis/evidence/phase_q_q6_holdout_gate_20260604.md)
- [x] DSR / PBSR 計算（指南書 §6）— eval 窓 DSR=0.61 · PBO=0.20
- [x] `uv run task analysis:build-pro-preset-quint-backtest-review` 再実行 — c8 OOF · Q4 プロファイル反映
- [x] **G-Q6** 判定 — `proceed: False`（封印窓 ROI 未達 · Q5 破綻 precheck NG）
- [x] `results-history` §6 追記（G-Q6 確定時）

**Q6 完了条件**: ✅ 封印窓 BT と G-Q6 判定が evidence 正本にあること。**採用**: **NO-GO** — Q7 は NO-GO 前提で合議のみ。

---

## Q7 — NO-GO クローズ合議

- [x] G-Q6 **NO-GO 正式承認** — `proceed: False`
- [x] 本番 flag / 層 C / TP-O5 **据え置き · 解凍しない**
- [x] AUD-26 staging **再開しない · pause 継続**
- [x] AUD-7 zone_filter **本番反映しない**
- [x] Phase Q **棄却実験成功** として **`phase_q_closed_no_go`** 宣言
- [x] Q 延長禁止 · 2026 Q1 採用判定除外を合議固定
- [x] Phase R 起票 — [`v37_phase_r_l1_pipeline_rebuild.md`](../phase-remediation/v37_phase_r_l1_pipeline_rebuild.md)
- [x] 合議 minutes — [`phase_q_q7_no_go_closure_20260605.md`](../../../analysis/evidence/phase_q_q7_no_go_closure_20260605.md)

**Q7 完了条件**: ✅ 合議記録済 · **Phase Q クローズ** · **Phase R R0 着手可**

---

## 禁止事項再確認（節目ごと）

| タイミング | 禁止                                                       |
| ---------- | ---------------------------------------------------------- |
| Q0–Q6      | 本番 TOML / portfolio 差替                                 |
| Q0–Q6      | v3 本番 flag ON                                            |
| Q2 未 PASS | EV 閾値 · オッズ帯の「延命」チューニングを採用根拠にしない |
| Q6 未 PASS | eval 窓 slicing の本番採用                                 |
| 常時       | E5 再開 · Phase M slice 定義変更                           |
