# v37 Phase R — チェックリスト

Status: **§0 確認後 R0 着手可**  
計画正本: [`v37_phase_r_l1_pipeline_rebuild.md`](./v37_phase_r_l1_pipeline_rebuild.md)  
Phase Q クローズ: [`phase_q_q7_no_go_closure_20260605.md`](../../docs/analysis/evidence/phase_q_q7_no_go_closure_20260605.md)

---

## 0. 着手前（全工程共通）

- [ ] 本計画 §0–§5 を読了した
- [ ] Phase Q 全体レポート · Q7 NO-GO 合議を読了した — [`phase_q_full_report_20260605.md`](../../docs/analysis/evidence/phase_q_full_report_20260605.md) · [`phase_q_q7_no_go_closure_20260605.md`](../../docs/analysis/evidence/phase_q_q7_no_go_closure_20260605.md)
- [ ] **2026 Q1 は採用判定に使わない** ことを確認した — 診断 · 失敗分解のみ
- [ ] **validation ROI 100% 超は採用根拠にならない** ことを確認した — R-G4
- [ ] 本番 TOML / flag 変更禁止 · AUD-26 pause 継続を理解した
- [ ] Phase Q 温存資産（Q1–Q6）を本番 OFF · 検証インフラとして使うことを確認した

**§0 完了条件**: 上記すべて ✅ → **R0 着手 OK**

---

## R0 — 新 holdout 封印宣言 · 母数確認

- [ ] 候補窓 **2026-04-01 〜 2026-06-30** のレース母数を evidence 化
- [ ] 決済データ可用性 · OOF 生成可否を Q6 同型で確認
- [ ] 封印宣言 minutes — fit · 閾値探索 · 中間採用判断への使用禁止
- [ ] 計画書 §7 artifact 台帳に holdout パスを追記
- [ ] backlog AUD-28 登録確認

**R0 完了条件**: 封印 minutes 1 枚 · holdout 窓キー確定 · **R1/R2/R3 着手 OK**

---

## R1 — t6-native データ管線監査

- [ ] feature 生成パス（t6-native）の end-to-end トレース
- [ ] OOF 生成 · 窓 slicing · settlement odds 整合の監査
- [ ] legacy 混入 · リーク候補のリスト化
- [ ] blocker / waiver 一覧を evidence に固定
- [ ] **G-R1** 判定

**R1 完了条件**: **G-R1 PASS**（blocker 0 または remediation 付き waiver）→ **R4 着手前提**

---

## R2 — 2026 Q1 holdout 失敗分解

- [ ] Q6 holdout BT を入力に月別 · 券種別 · 人気帯 · ERI 帯分解
- [ ] Q1 見送り指標（S04/S08 等）との突合
- [ ] モデル誤差 vs 執行層 vs 市場効率の寄与仮説を記述
- [ ] **2026 Q1 を R4 fit に使っていない** ことを evidence に明記
- [ ] **G-R2** 判定

**R2 完了条件**: **G-R2 PASS** — 分解表が evidence 正本にあること

---

## R3 — 市場オッズ baseline

- [ ] implied prob · favorite · top-3 等の baseline 定義を固定
- [ ] eval 窓 · 2026 Q1（診断）でモデル vs baseline ROI 比較
- [ ] モデルが market を上回れない帯の特定
- [ ] **G-R3** 判定

**R3 完了条件**: **G-R3 PASS** — baseline 定義 · 差分表が evidence 正本にあること

---

## R4 — L1 再 WF · 特徴量監査 · 校正第3ラウンド

- [ ] I2/I3/Q2 c8 lineage 整理
- [ ] 特徴量重要度 · 帯別 calibration gap 再計測
- [ ] 校正第3候補を **eval 窓のみ** で評価
- [ ] 新 OOF artifact パスを計画書 §7 に追記
- [ ] **G-R4** 判定 — **eval ROI 100% 超は採用根拠にしない**

**R4 完了条件**: **G-R4 PASS** → **R5 着手 OK**

---

## R5 — Phase Q 資産の再接続 BT

- [ ] 新 L1 OOF に Q2 c8 相当の校正パイプラインを再接続
- [ ] Q4 プロファイル · Q5 資金制約を pro_quint に載せ替え
- [ ] eval 窓 BT 再現 · **新 holdout BT**（R0 封印窓のみ）
- [ ] DSR / PBO · Q5 型資金制約 precheck
- [ ] **G-R5** 判定
- [ ] 本番 flag / TOML **変更なし** を evidence に明記

**R5 完了条件**: **G-R5** evidence · `results-history` 追記

---

## R-G1 — 管線監査ゲート

- [ ] R1 evidence 正本あり
- [ ] blocker 0 件 **または** remediation 計画付き waiver

---

## R-G2 — 失敗分解ゲート

- [ ] R2 evidence に月 · 券種 · 帯別分解表
- [ ] 2026 Q1 = 診断専用の明記

---

## R-G3 — 市場 baseline ゲート

- [ ] R3 baseline 定義固定
- [ ] モデル vs market 差分表

---

## R-G4 — L1 中間ゲート

- [ ] eval 窓 ECE 改善 · ERI 逆転非悪化
- [ ] **validation ROI 100% 超を採用根拠にしない** — 合議確認済
- [ ] 分散復活は **見送り逆転解消 + G-Q4 同型構造ゲート** の両方必須

---

## R-G5 — 新 holdout 採用 GO/NO-GO

- [ ] **新 holdout（R0 封印窓）のみ** で判定 — 2026 Q1 は使用しない
- [ ] 標準 holdout ROI ≥ **100%**
- [ ] 月別 ROI ≥ **90%**（holdout 内）
- [ ] DSR ≥ **0.80** · PBO ≤ **0.50**
- [ ] 資金制約 BT · 破産プリセット **0**（標準必須）
- [ ] `proceed: True/False` を JSON 正本化

---

## 禁止事項再確認（節目ごと）

| タイミング | 禁止 |
| --- | --- |
| R0–R-G5 | 本番 TOML / portfolio 差替 |
| R0–R-G5 | v3 本番 flag ON · AUD-26 再開 |
| 常時 | **2026 Q1 を採用 GO/NO-GO に使用** |
| 常時 | eval 窓 slicing のみでの本番 GO |
| R4 未 PASS | EV · オッズ帯の延命チューニングを採用根拠に |
| Post-Q | Q7 §5 禁止事項（分散 85% 単独採用等） |
