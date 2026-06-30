# PATB-2 Phase 1 完了 — 参戦 gate #79 昇格候補 — 2026-06-25

**親計画**: [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)  
**PATB-1**: [stage1_patb1_l4_roi_improvement_20260625.md](./stage1_patb1_l4_roi_improvement_20260625.md)  
**本番 TOML 自動反映**: **禁止**（継続）

## 要点

- **結論**: Phase 1 **Done（Tier B）** — 参戦候補 gate **#79** を Shadow manifest に昇格候補として記載済み
- **P3 round 12**: 候補参戦 **再現 PASS**（D5）
- **本番 UI / 本番 3 枠**: **変更なし** — 試験 API 経由の公開継続

---

## 1. Shadow manifest 更新

**正本**: `artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json`

| 項目                  | 旧 (#21)          | **新（候補 #79）**                                  |
| --------------------- | ----------------- | --------------------------------------------------- |
| `status`              | `p1_validated`    | **`patb1_promotion_candidate`**                     |
| `gate7d_trial_number` | 21                | **79**                                              |
| `hybrid_json`         | focus69_gate7d21… | **patb1…/focus69_gate7d79_hybrid_combo_audit.json** |
| `gate7d_optuna_json`  | PG-L4-7d 旧 study | **patb1_l4_gate7d_optuna/…**                        |
| ROI                   | 92.3%             | **101.4%**                                          |
| 購入率                | 11.71%            | **11.27%**                                          |
| `promotion_candidate` | —                 | **true**                                            |

`supersedes` に旧 #21 正本を保持。

---

## 2. P3 round 12（D5 再現）

| 項目     | 値                                                                                                           |
| -------- | ------------------------------------------------------------------------------------------------------------ |
| コマンド | `uv run task analysis:stage1-preset-p3-trial-observation -- --round 12 --skip-l4-refresh`                    |
| 正本     | `artifacts/monitoring/stage1_preset_p3_lane/stage1_preset_trial_observation_20260625_round12.json`           |
| 記録     | [stage1_preset_trial_observation_20260625_round12.md](./stage1_preset_trial_observation_20260625_round12.md) |

| 枠     |   manifest |   round 12 | 再現 |
| ------ | ---------: | ---------: | ---- |
| 堅実   |     234.8% |     234.8% | PASS |
| 参戦   | **101.4%** | **101.4%** | PASS |
| 購入率 |     11.27% |     11.27% | PASS |

- **独立性 Jaccard**: **0.56%** — PASS
- **推奨**: CONTINUE_OBSERVATION

---

## 3. Phase 1 Done 判定（最終）

| #   | 条件             | 結果   |
| --- | ---------------- | ------ |
| D1  | 参戦 ROI ≥ 100%  | **✅** |
| D2  | 購入率 10〜14%   | **✅** |
| D3  | Jaccard < 5%     | **✅** |
| D4  | \|r\| < 0.4      | **—**  |
| D5  | P3 参戦再現 PASS | **✅** |
| D6  | 標準 ±2pp        | **✅** |

**採用 Tier**: **B** — manifest 昇格候補記載 · UI は trial 継続

---

## 4. コード変更（観測）

- `stage1_preset_trial_observation`: manifest `hybrid_json` を参戦正本として解決 · 独立性計測を hybrid JSON のゲート設定に同期

---

## 5. 次レーン

| ID         | 内容                          | 状態                                  |
| ---------- | ----------------------------- | ------------------------------------- |
| **PATB-3** | 別券種 PG-7 再監査（Phase 2） | **pending** — Phase 1 Done 後に着手可 |

**本番 3 枠 UI 切替（Phase 3）**: **未着手** — 別券種 Phase 2 Done 後

---

## 6. 記録

| 項目 | 内容                                      |
| ---- | ----------------------------------------- |
| 日付 | 2026-06-25                                |
| 実施 | manifest 更新 + P3 round 12               |
| 結果 | Phase 1 **Done（Tier B）**                |
| 次   | PATB-3 別券種再設計（合議条件どおり単独） |
