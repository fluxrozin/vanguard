# Phase F: t6 履歴欠損 remediation

Status: **Branch B F-alt-1〜4 完了 (2026-06-03) · F-alt-5 部分（§10.1 PASS · D6 ROI 未達 → Phase I）**  
Related: [`v31_phase_e_pre_race_odds_remediation.md`](../phase-remediation/v31_phase_e_pre_race_odds_remediation.md) · [`v31_phase_g_t6_native_evaluation.md`](../phase-remediation/v31_phase_g_t6_native_evaluation.md) · [`phase_e_t6_db_blocker_20260603.json`](../../artifacts/monitoring/phase_e_t6_db_blocker_20260603.json)

---

## 背景

Phase E 公式 E1-short は **t6 履歴不足** で未成立した。

| 窓                    | t6 カバレッジ | 備考                             |
| --------------------- | ------------- | -------------------------------- |
| 2023_2024 OOF         | **0%**        | `odds_anomaly.snapshots.t6` なし |
| 2024_2025 OOF（全体） | **27.3%**     | 2025-01+ のみ t6 あり            |
| 2025-01+ スライス     | **100%**      | smoke test のみ（採用判断不可）  |

コード・契約検証・fail-fast は正常。ブロッカーは **DB の t6 履歴欠損** に確定。

---

## 目的

公式 E1-short を成立させるため、t6 履歴欠損を解消する。

---

## F0 — t6 backfill 可否調査（完了）

成果物: [`phase_f0_t6_backfill_feasibility_20260603.json`](../../artifacts/monitoring/phase_f0_t6_backfill_feasibility_20260603.json)

### 調査結果

| データ源                                 | OOF 期間 (2023-07〜2025-02)              | 判定                             |
| ---------------------------------------- | ---------------------------------------- | -------------------------------- |
| `race_entries.odds_anomaly.snapshots.t6` | 2025-01-05 以降のみ                      | legacy 2 窓では不足              |
| `odds_win_history` (data_kbn 1/2)        | **2025-01-05 以降のみ**（OOF 期間 0 行） | backfill 原資料なし              |
| `race_entries.odds`                      | 存在する                                 | **使用禁止**（§10.1 リーク再発） |

**結論: Branch B（t6-native OOF 窓再設計）が本線。**

`odds_win_history` も `odds_anomaly.t6` も **同一時点（2025-01-05）から** 存在する。
2023-07 以降の true t6 を復元できる raw snapshot / polling log は **DB 上に存在しない**。

---

## 分岐

### Branch A — true t6 backfill（**現 DB では不可**）

条件（すべて満たす場合のみ）:

- 当時の時刻付き pre-race オッズスナップショット、または raw odds timeline / polling log が残存
- `race_entries.odds`・確定寄りオッズからの復元は **行わない**

手順:

| Step | 内容                                                                       |
| ---- | -------------------------------------------------------------------------- |
| F1   | 2023-07〜2025-02 の OOF 対象期間へ `odds_anomaly.snapshots.t6` を backfill |
| F2   | `uv run task analysis:freeze-oof-baseline-t6`                              |
| F3   | `uv run task analysis:run-phase-e-t6-batch`                                |
| F4   | E1-short 判定                                                              |
| F5   | D6 ゲート通過 → E1b-full                                                   |

メリット: legacy 2 窓との比較連続性を維持できる。

### Branch B — t6-native OOF 窓再設計（**本線**）

条件:

- true t6 backfill 不可（**現状**）
- `odds_anomaly.snapshots.t6` 充足開始以降を評価母集団とする

#### 提案窓

| ラベル                | 期間                      | 根拠                      |
| --------------------- | ------------------------- | ------------------------- |
| `t6_native_2025_2026` | **2025-01-05 〜 DB 最新** | t6 coverage ≥ 95%（週次） |
| 分割（任意）          | 2025-H1 / 2025-H2 等      | 窓別 robustness 用        |

**2025-01〜02 の単窓のみは短すぎる。** 採用判断には使わない（smoke test 済み）。

#### 手順

| Step    | 内容                                                                           | 状態                                                                                                                                                         |
| ------- | ------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| F-alt-1 | t6-native 評価期間を確定（readiness JSON で週次 ≥ 95% を確認）                 | ✅ [`phase_f_t6_native_window_readiness_20260603.json`](../../artifacts/monitoring/phase_f_t6_native_window_readiness_20260603.json) · `t6_native_window.py` |
| F-alt-2 | t6-native OOF baseline 生成パイプライン                                        | ✅ `oof_baseline_t6_native.py` · freeze CLI 群                                                                                                               |
| F-alt-3 | standard / v3 / v3.1 D3 / v3.1 D6 を **同一 t6-native 窓** で再 BT             | ✅ G1-short + G2-full batch                                                                                                                                  |
| F-alt-4 | legacy 2 窓 BT との直接比較は **参考値** とし、採用判定は t6-native 窓内で行う | ✅ failure_analysis / g1 vs g2 証跡                                                                                                                          |
| F-alt-5 | E1-short 相当の契約検証 → D6 ゲート → E1b-full                                 | **部分** — 契約・§10.1 **PASS** · D6 ROI **未達** → [`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md)            |

**D6 だけ 2025 以降で見るのは不可。** 比較対象も同じ窓に揃える。

---

## 2025-01+ interim BT の扱い

| 項目       | 値                                   |
| ---------- | ------------------------------------ |
| 位置づけ   | smoke test / pipeline validation     |
| compliance | pass                                 |
| D6 ROI     | 123.8%                               |
| D6 購入率  | 8.7%                                 |
| 期間       | 約 2 ヶ月・528 レース・46 購入レース |

**Interpretation:**

- t6 契約下でパイプラインが動作することは確認できた
- legacy 2 窓との比較不可・期間が短いため、**採用判断・adoption 更新・freeze 判断には使用しない**

成果物:

- `artifacts/monitoring/phase_e_t6_oof_compliance_2025_plus_interim_20260603.json`
- `artifacts/monitoring/standard_v3_unified_quad_t6_2025_plus_interim_20260603.json`

---

## 禁止事項

- `race_entries.odds` からの疑似 t6 復元
- 確定オッズによる t6 代替
- 2025-01+ interim BT による採用判断
- 追加チューニング
- freeze / shadow run / 本番投入判断（E1b-full 通過まで）

---

## 成果物一覧

| ファイル                                                                     | 内容                   |
| ---------------------------------------------------------------------------- | ---------------------- |
| `artifacts/monitoring/phase_e_t6_db_blocker_20260603.json`                   | Phase E 停止原因       |
| `artifacts/monitoring/phase_f0_t6_backfill_feasibility_20260603.json`        | F0 可否判定            |
| `artifacts/monitoring/phase_f_t6_native_window_readiness_20260603.json`      | t6-native 窓 readiness |
| `docs/history/plans/phase-remediation/v31_phase_f_t6_history_remediation.md` | 本計画                 |

---

## 次アクション（Branch B）

1. ~~`phase_f_t6_native_window_readiness` を確認し、t6-native 評価期間を確定する~~ — **完了**
2. ~~t6-native OOF baseline 生成パイプラインを追加~~ — **完了**
3. ~~全戦略（standard / v3 / D3 / D6）を同一窓で再 BT~~ — **G1/G2 完走**
4. ~~E1-short 契約検証 → E1b-full~~ — **§10.1 PASS · D6 未達**
5. **Phase I I5** — 再設計 Layer1 OOF → 4 preset 再 BT（[`v31_phase_i_layer1_t6_redesign.md`](../phase-remediation/v31_phase_i_layer1_t6_redesign.md)）

---

## Phase E との関係

| Phase                    | 状態                                                                                                                                                |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| E0–E2 実装               | ✅ 完了                                                                                                                                             |
| legacy 公式 E1-short     | **未成立**（2023–2024 t6 履歴不足）                                                                                                                 |
| t6-native E1b-full (E1c) | ✅ **2026-06-03** G2-full                                                                                                                           |
| t6-native E3/E4 (§10.1)  | ✅ **PASS** — [`standard_v31_design_audit_t6_native_g2_20260603.md`](../../../analysis/evidence/standard_v31_design_audit_t6_native_g2_20260603.md) |
| E5 adoption 更新         | **部分** — D6 ROI 未達 · Phase I 継続                                                                                                               |

Phase F Branch B の freeze / batch は **t6-native 窓で再実行済み**。採用判断は Phase I5 後に E5 へ戻す。
