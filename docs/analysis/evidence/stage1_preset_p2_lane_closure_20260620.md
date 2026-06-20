# P2 レーン完走 — 参考帯 · trial manifest · PSY-V1-5 — 2026-06-20

## 要点

- **この文書の目的**: P1 後の P2 3 件（参考帯/UI · shadow 試験登録 · PSY-V1-5）の完走記録である。
- **読者が取る判断**: **堅実・参戦 L4 は trial_presets に登録済み** · **レベル 4 は起票保留** · 本番 3 枠は不変。
- **いま関係あること**:
  - `PRESET_PR_REFERENCE_BANDS` に **steady(6-8%)** · **l4_participation(10-14%)** 追記
  - shadow manifest に **trial_presets** 登録（開発のみ）
  - PSY-V1-5: **起票保留** — [level4 gate review](./stage1_psy_v1_5_level4_gate_review_20260620.md)

---

## 1. 参考帯 · UI 表示名

| キー                 | UI ラベル    | 参考帯（購入率） | 根拠              |
| -------------------- | ------------ | ---------------- | ----------------- |
| standard             | 標準         | 14〜20%          | 既存 Tier B 正本  |
| **steady**           | **堅実**     | **6〜8%**        | P1 6.31% in_band  |
| focus                | 利益最大     | 20〜32%          | 既存              |
| defensive            | 別券種       | 10〜14%          | 既存              |
| **l4_participation** | **参戦(L4)** | **10〜14%**      | P1 11.71% in_band |

**正本コード**: `src/vanguard/analysis/stage1_deploy_preset_participation_alignment.py` — `PRESET_PR_REFERENCE_BANDS` · `PRESET_UI_LABELS`

---

## 2. shadow manifest 試験登録

| 項目            | 値                                                                                        |
| --------------- | ----------------------------------------------------------------------------------------- |
| ベース manifest | `artifacts/monitoring/stage1_deploy_remediation/stage1_l4_production_manifest.json`       |
| 出力 manifest   | `artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json`        |
| shadow 同期     | `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json` |
| 登録スロット    | `trial_presets.steady` · `trial_presets.l4_participation`                                 |
| 本番 3 枠       | **変更なし** — `presets.standard/focus/defensive` 維持                                    |
| 本番 TOML       | **自動反映禁止**                                                                          |

### trial_presets.steady

| 項目        | 値                                           |
| ----------- | -------------------------------------------- |
| 購入率      | 6.31%                                        |
| 回収率      | 234.8%                                       |
| n_bets      | 315                                          |
| psych       | v1                                           |
| remediation | FPA016 正本 `deploy_remediation_config.json` |

### trial_presets.l4_participation

| 項目      | 値                                         |
| --------- | ------------------------------------------ |
| フレーム  | gate7d_milp_combo_audit · v3 OOF           |
| 購入率    | 11.71%                                     |
| 回収率    | 92.3%                                      |
| n_bets    | 597                                        |
| 正本 JSON | `focus69_gate7d21_hybrid_combo_audit.json` |

**独立性**: Jaccard **0.44%** — [P1 closure](./stage1_preset_p1_lane_closure_20260620.md) §3

---

## 3. PSY-V1-5 — レベル 4 起票

| 項目     | 判定                                                         |
| -------- | ------------------------------------------------------------ |
| 起票     | **保留**                                                     |
| 理由     | psych 純増 0 · 過去 tier_s 0 · 参戦は preset 試験で対応済み  |
| 代替     | trial_presets 観測継続                                       |
| 正本 doc | [PSY-V1-5](./stage1_psy_v1_5_level4_gate_review_20260620.md) |

---

## 4. Done 条件

| #   | 条件                                     | 判定 |
| --- | ---------------------------------------- | ---- |
| 1   | PRESET_PR_REFERENCE_BANDS に steady 追記 | ✅   |
| 2   | PRESET_UI_LABELS に堅実 · 参戦(L4)       | ✅   |
| 3   | shadow manifest trial_presets 登録       | ✅   |
| 4   | 本番 presets 3 枠不変                    | ✅   |
| 5   | PSY-V1-5 ギャップ表 · 起票保留           | ✅   |

**task**: `uv run task analysis:stage1-preset-p2-lane`

**JSON 正本**: `artifacts/monitoring/stage1_preset_p2_lane/stage1_preset_p2_lane_closure.json`

---

## 5. 次アクション

| 優先 | 内容                                                                                                                          |
| ---- | ----------------------------------------------------------------------------------------------------------------------------- |
| P3   | trial_presets shadow 観測 R1 — ✅ [round 1](./stage1_preset_trial_observation_20260620_round1.md)                             |
| P3   | Frontend 試験 UI Phase 1 — ✅ [UI 設計](./stage1_preset_frontend_ui_design_20260620.md)                                       |
| P3   | trial_presets shadow 観測 R2 — ✅ [round 2](./stage1_preset_trial_observation_20260620_round2.md)                             |
| P3   | Frontend 試験 UI Phase 2 — ✅ [UI 設計](./stage1_preset_frontend_ui_design_20260620.md)                                       |
| P3   | trial_presets shadow 観測 R3 — ✅ [round 3](./stage1_preset_trial_observation_20260620_round3.md)                             |
| P3   | trial_presets shadow 観測 R4 — ✅ [round 4](./stage1_preset_trial_observation_20260620_round4.md)                             |
| P3   | trial_presets shadow 観測 R5 — ✅ [round 5](./stage1_preset_trial_observation_20260620_round5.md)                             |
| P3   | trial_presets shadow 観測 R6 — ✅ [round 6](./stage1_preset_trial_observation_20260620_round6.md)                             |
| —    | **P3 初回検証レーン** — ✅ **closed** — [P3 closure](./stage1_preset_p3_lane_closure_20260620.md) · round 7 以降 **月次保守** |
| P3   | レベル 4 再開条件の定期見直し（四半期）                                                                                       |

---

## 6. 更新履歴

| 日付       | 内容                                               |
| ---------- | -------------------------------------------------- |
| 2026-06-20 | 初版 — 参考帯 · trial manifest · PSY-V1-5 起票保留 |
