# Phase Q Q0 — 合議議事録

- council_at: **2026-06-04**
- plan: [`v36_phase_q_execution_remediation.md`](../../history/plans/phase-remediation/v36_phase_q_execution_remediation.md)
- 前提: [`phase_q_q0_kickoff_20260604.md`](./phase_q_q0_kickoff_20260604.md) · [`pro_preset_quint_backtest_review_20260604.md`](../../review/archives/pro_preset_quint_backtest_review_20260604.md)

## 1. 合議の目的

pro_preset_quint 長期 BT（4198 レース · 全系 ROI 100% 未満）を受け、Phase Q Q0 の **4 論点** を確定し **Q1/Q2 着手** を解禁する。

## 2. 議決一覧

| ID   | 議題                   | 候補                                       | **決議**                                                                         |
| ---- | ---------------------- | ------------------------------------------ | -------------------------------------------------------------------------------- |
| Q0-1 | AUD-26 v3 staging 観察 | pause / 継続                               | **Q6 まで pause**                                                                |
| Q0-2 | 三連 · 枠連            | 案 A 候補生成実装 / 案 B 重み 0 + doc 同期 | **案 A** — `_build_ticket_candidates` に三連複 · 三連単 · 枠連を追加             |
| Q0-3 | 封印窓（holdout）      | 期間指定                                   | **2026-01-01 〜 2026-03-31**（3 ヶ月）— eval 窓（2023_2024 · 2024_2025）と非重複 |
| Q0-4 | G-Q6 窓別 ROI 閾値     | 90% 維持 / 緩和                            | **90% 維持** — 片窓 90% 未満なし（指南書準拠）                                   |

## 3. 決議の詳細

### Q0-1 — staging 観察 pause

- **AUD-26**（戦術 v3 staging 観察 1〜2 週）を **Phase Q G-Q6 確定まで停止**する。
- dev/NAS smoke 用 CLI（`app:smoke-tactic-preset-v3-staging`）は **新規実行しない**。既存 evidence は参考として残す。
- **Q7** で G-Q6 PASS 時のみ staging **再開**を再合議する。

### Q0-2 — 案 A（券種候補生成の拡張）

- Q3 工程で `prediction_service._build_ticket_candidates()` に **三連複（`trio`）· 三連単（`trifecta`）· 枠連（`frame_quinella`）** の候補生成を実装する。
- `TacticProfile.bet_type_weights` / Doctrine 採用券種マトリクスと **実装を一致**させる。
- EV 推定は既存 `portfolio_simulator` / P14 Plackett-Luce 資産を参照し、独立近似の限界は Q3 evidence に明記する。
- **Non-goal（Q0 時点）**: 本番 TOML の `w_*` 一括変更（Q6 まで禁止は継続）。

### Q0-3 — 封印窓 2026-01 〜 2026-03

| 項目                  | 内容                                                                                                                                                                                                          |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 期間                  | **2026-01-01 〜 2026-03-31**（暦 3 ヶ月）                                                                                                                                                                     |
| 役割                  | Q6 採用 GO/NO-GO の **唯一の holdout**                                                                                                                                                                        |
| eval 窓との関係       | 2023_2024 · 2024_2025 は **設計・校正・Q1–Q4 チューニング専用**。2026 Q1 は **触らない**                                                                                                                      |
| 事前確認（Q6 着手前） | 当該期間の OOF 予測 CSV · 決済サプリメントの **母数（目安 500 レース）** を evidence で確認する — ✅ [`phase_q_q6_holdout_race_count_20260604.md`](./phase_q_q6_holdout_race_count_20260604.md)（858 レース） |
| 不足時                | レース数不足なら **採用判断延期**（eval 窓への holdout 流用は禁止）                                                                                                                                           |

### Q0-4 — G-Q6 窓別 ROI 90% 維持

- Phase N D6 ゲートと同型 — **封印窓内の任意分割窓で ROI 90% 未満があれば G-Q6 NG**。
- 合算 ROI ≥ 100% だけでは PASS しない。

## 4. Q0 正式判定

| 項目          | 結果                     |
| ------------- | ------------------------ |
| **verdict**   | **`q0_consensus_fixed`** |
| Q1 着手       | **可**                   |
| Q2 着手       | **可**（Q1 と並行可）    |
| Q3 券種方針   | **案 A 確定**            |
| 封印窓        | **2026-01 〜 2026-03**   |
| G-Q6 窓別閾値 | **90%**                  |

## 5. 禁止（継続 · 変更なし）

- Q6 まで本番 TOML / v3 本番 flag 変更禁止
- G-Q2 未 PASS での EV/オッズ帯延命チューニング禁止
- eval 窓 slicing のみでの採用禁止
- E5 再開禁止

## 6. 次アクション

1. **Q1** — 見送り指標 · audit 分離
2. **Q2** — L1 校正第2ラウンド · G-Q2 中間ゲート
3. Q6 — 封印窓 BT · DSR / PBSR（母数確認は [`phase_q_q6_holdout_race_count_20260604.md`](./phase_q_q6_holdout_race_count_20260604.md) で完了）

## 7. 関連

- backlog: **AUD-27** · **AUD-26 pause**
- checklist: [`v36_phase_q_checklist.md`](../../history/plans/phase-remediation/v36_phase_q_checklist.md) §Q0
