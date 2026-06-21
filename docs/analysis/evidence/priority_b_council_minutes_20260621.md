# 優先度 B — 合議議事録 — 2026-06-21

## 要点

- **この文書の目的**: v43 優先度 B（合議・設計判断 6 件）の **一括可決** を記録する。
- **読者が取る判断**: 6 件すべて **可決** · 本番 TOML 自動反映 **禁止** · 実装は Shadow / evidence / UI 同期。
- **いま関係あること**: COMBO 月次観測の判定軸変更 · firm_bounded 研究 trial · AUD-30 Phase 2 UX · G-YEAR 受容。

Related: [COMBO overlay 調査](./combo87106_overlay_zero_bets_investigation_20260620.md) · [v43 傘計画](../../plan/active/v43_maintenance_and_research_plan_2026q3.md) · [AUD-30 plan](../plans/aud30_live_guardrail_removal_plan_20260620.md)

---

## 1. 開催

| 項目   | 内容                      |
| ------ | ------------------------- |
| 合議日 | **2026-06-21**            |
| 範囲   | 優先度 B — B1〜B6         |
| 前提   | 本番運用なし · v43 active |

---

## 2. B1 — COMBO 観測比較軸

| 票番       | 質問                                                                | 結果     |
| ---------- | ------------------------------------------------------------------- | -------- |
| **Q-B1-1** | 判定正本を **firm_bounded baseline** + **積極 preset** に切替えるか | **可決** |
| **Q-B1-2** | 標準 preset 0 件を **構造的非適合（expected）** として別記録するか  | **可決** |
| **Q-B1-3** | `DEFAULT_PARAMS_TOML` baseline は **監査参照のみ** 残すか           | **可決** |
| **Q-B1-4** | U1 **222.6%** は **歴史参照のみ** 維持するか                        | **可決** |

**正本モード**: `firm_bounded_dual_track`

**判定ルール（2026-06-21 以降）**:

1. **主判定**: COMBO 積極 preset ROI が firm_bounded 積極 preset 比 **±5pp 以内** → `CONTINUE_OBSERVATION`
2. **副記録**: COMBO 標準 preset **n_bets=0** → `structural_standard_zero=true`（**REVIEW_REQUIRED 単独理由にしない**）
3. **参照**: default baseline · U1 歴史値は artifact に残すが **overall 判定に使わない**

実装: `combo87106_observation.py` · [closure](./priority_b_combo_observation_axis_closure_20260621.md)

---

## 3. B2 — firm_bounded × 標準 remediation Shadow trial

| 票番       | 質問                                                                         | 結果     |
| ---------- | ---------------------------------------------------------------------------- | -------- |
| **Q-B2-1** | firm_bounded ベースに **deploy remediation 標準レバー** を載せた BT を行うか | **可決** |
| **Q-B2-2** | 成功条件を **標準 n_bets ≥ 1**（Shadow 研究）とするか                        | **可決** |
| **Q-B2-3** | COMBO overlay 本体 TOML は **変更しない** か                                 | **可決** |

**正本**: `combo87106_firm_standard_remediation.py` · task `analysis:run-combo87106-firm-standard-remediation-trial`

---

## 4. B3 — promoted L1 OOF 月次バックアップ

| 票番       | 質問                                                       | 結果     |
| ---------- | ---------------------------------------------------------- | -------- |
| **Q-B3-1** | COMBO 月次 BT 再実行前に **OOF バックアップ必須** とするか | **可決** |
| **Q-B3-2** | 手順正本を **operations-guide §5.11** に固定するか         | **可決** |
| **Q-B3-3** | 観察 CLI に `--backup-oof-first` オプションを追加するか    | **可決** |

---

## 5. B4 — AUD-30 Phase 2（UX 読み替え）

| 票番       | 質問                                                             | 結果     |
| ---------- | ---------------------------------------------------------------- | -------- |
| **Q-B4-1** | Frontend 購入停止ラベルを **監視のみ / 手動縮小** に読み替えるか | **可決** |
| **Q-B4-2** | spec §4.14 I3 と **整合** するか                                 | **可決** |
| **Q-B4-3** | 週次 rollback 記録は **別合議保留** とするか                     | **可決** |

実装: Frontend `no-bet-*` · `api-field-labels.ts` · [AUD-30 Phase 2 closure](./aud30_live_guardrail_removal_phase2_closure_20260621.md)

---

## 6. B5 — 標準参戦率（14–20% 帯）

| 票番       | 質問                                                 | 結果     |
| ---------- | ---------------------------------------------------- | -------- |
| **Q-B5-1** | U4 本番 3 枠の **即時 Optuna 再探索** を行わないか   | **可決** |
| **Q-B5-2** | 参戦改善は **trial スロット月次観測** を主軸とするか | **可決** |
| **Q-B5-3** | PG-8 参戦 alignment は **任意 · 合議後** とするか    | **可決** |
| **Q-B5-4** | 本番 3 枠 **不変** を継承するか                      | **可決** |

**理由**: 108 グリッド Optuna success 0 · psych 純増 0 · trial L4 は 11.7% で参考帯達成済み。

---

## 7. B6 — G-YEAR pilot_abort 後方針

| 票番       | 質問                                                 | 結果     |
| ---------- | ---------------------------------------------------- | -------- |
| **Q-B6-1** | G-YEAR 未達を **受容** し full L4 を起票しないか     | **可決** |
| **Q-B6-2** | 年次スライスは **FPA 月次 continue_review** とするか | **可決** |
| **Q-B6-3** | H-GYEAR-02（deploy 校正 joint）は **保留** とするか  | **可決** |

正本: [G-YEAR ポリシー](./stage1_gyear_post_pilot_policy_20260621.md)

---

## 8. 更新履歴

| 日付       | 内容               |
| ---------- | ------------------ |
| 2026-06-21 | 初版 — B1〜B6 可決 |
