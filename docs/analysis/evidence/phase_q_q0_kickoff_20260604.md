# Phase Q Q0 — 執行スタック再校正キックオフ

- date: **2026-06-04**
- status: **Q0 合議確定 (2026-06-04)** — [`phase_q_q0_consensus_20260604.md`](./phase_q_q0_consensus_20260604.md)
- plan: [`v36_phase_q_execution_remediation.md`](../../history/plans/phase-remediation/v36_phase_q_execution_remediation.md)
- checklist: [`v36_phase_q_checklist.md`](../../history/plans/phase-remediation/v36_phase_q_checklist.md)

---

## 1. 背景

Phase I（I3 キャリブ完走）· Phase N（`phase_n_closed_ng`）· 戦術 v3 O3（条件付き staging GO）の後、**pro_preset_quint 長期 BT（4198 レース）** で全系 ROI 100% 未満が確定した。

Phase N 次レーン（selector / preset 再設計）およびレビュー指摘（見送り指標 · EV パラドックス · 五戦術同質化）を **Phase Q** に統合起票する。

---

## 2. 正本 BT サマリー

| 項目          |                                                                                                                   値 |
| ------------- | -------------------------------------------------------------------------------------------------------------------: |
| レビュー      | [`pro_preset_quint_backtest_review_20260604.md`](../../review/archives/pro_preset_quint_backtest_review_20260604.md) |
| JSON          |                                                       `artifacts/monitoring/pro_preset_quint_longterm_20260604.json` |
| 相対 ROI 最大 |                                                                                                          標準 90.94% |
| 標準 窓別     |                                                                                 2023_2024 111.73% / 2024_2025 61.77% |
| AUC (win)     |                                                                                                                0.796 |
| ECE           |                                                                                                              2.38 pt |
| 封印窓        |                                                                                                                 なし |
| proceed       |                                                                                                                False |

---

## 3. Phase Q スコープ（確定事項 · Q0 起票時点）

| 層    | 扱い                                                |
| ----- | --------------------------------------------------- |
| L1    | 校正第2ラウンド（ランキングモデル全面刷新は非目的） |
| L2    | 主対象外                                            |
| L3–L4 | 馬券変換 · 選抜 · プリセット再設計                  |
| 計測  | 見送り指標修正（Q1）                                |
| 検証  | 封印窓 · DSR（Q6）                                  |

---

## 4. 統合した既存タスク

| 由来                    | Phase Q             |
| ----------------------- | ------------------- |
| Phase N 次レーン        | Q3–Q4               |
| I3 follow-up            | Q2                  |
| pro_quint next_step     | Q6                  |
| AUD-7 zone_filter       | Q3（本番 OFF 維持） |
| 見送り指標 · 券種不整合 | Q1 · Q3             |

---

## 5. Q0 合議結果（2026-06-04 確定）

正本: [`phase_q_q0_consensus_20260604.md`](./phase_q_q0_consensus_20260604.md)

| #   | 項目                   | **決議**                                                             |
| --- | ---------------------- | -------------------------------------------------------------------- |
| 1   | AUD-26 v3 staging 観察 | **Q6 まで pause**                                                    |
| 2   | 三連 · 枠連            | **案 A** — `_build_ticket_candidates` に三連複 · 三連単 · 枠連を実装 |
| 3   | 封印窓                 | **2026-01-01 〜 2026-03-31**（eval 窓と非重複）                      |
| 4   | G-Q6 窓別 ROI 閾値     | **90% 維持**（片窓 90% 未満なし）                                    |

---

## 6. 禁止（Q0 宣言）

- Q6 まで本番 TOML / v3 本番 flag 変更禁止
- G-Q2 未 PASS での EV/オッズ帯延命チューニング禁止
- eval 窓 slicing のみでの採用禁止
- E5 再開禁止（N4 継続）

---

## 7. 次アクション

1. **Q1 + Q2 並行着手**（Q0 合議確定済）
2. Q1: 見送り指標 · audit 分離
3. Q2: L1 校正第2ラウンド · G-Q2 中間ゲート
4. Q3: 案 A 券種候補生成（三連 · 枠連）

---

## 8. 関連

- Phase N クローズ: [`layer1_t6_n4_gate_decision_20260603.md`](./layer1_t6_n4_gate_decision_20260603.md)
- 戦術 v3 staging: [`tactic_preset_v3_staging_observation_20260604.md`](./tactic_preset_v3_staging_observation_20260604.md)
- 比較 evidence: [`pro_preset_quint_longterm_comparison_20260604.md`](./pro_preset_quint_longterm_comparison_20260604.md)
