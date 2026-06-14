# Stage1 deploy PG-6 合議パック — U4 shadow pilot（Tier C）

## 要点

- **論点**: FPA013b · FPA014 監査後、U4 3 枠の **部分採用（shadow pilot）** を合議可決するか。
- **提案**: **標準 PG-9 #7** · **利益最大 joint #24 ゲート** を shadow pilot とする。**別券種は PG-7 #17 参照維持**。
- **禁止**: **本番 TOML / `artifacts/models` 自動反映** — 監査 · 開発 Shadow のみ。

| 項目         | 値                                                                                                            |
| ------------ | ------------------------------------------------------------------------------------------------------------- |
| generated_at | 2026-06-15                                                                                                    |
| status       | **`approved`** — Tier C shadow pilot                                                                          |
| 採用提案正本 | [`stage1_deploy_pg6_adoption_proposal_20260615.md`](./stage1_deploy_pg6_adoption_proposal_20260615.md)        |
| 議事録       | [`stage1_deploy_pg6_council_minutes_20260615.md`](./stage1_deploy_pg6_council_minutes_20260615.md)            |
| 是正計画     | [`stage1_deploy_remediation_next_plan_20260614.md`](../plans/stage1_deploy_remediation_next_plan_20260614.md) |

---

## 1. 背景

| 監査    | 正本 trial    | 標準 ROI        | 利益最大 ROI              | Tier  |
| ------- | ------------- | --------------- | ------------------------- | ----- |
| FPA014  | PG-9 **#7**   | **101.9%**      | 91.5%（固定キャッシュ）   | **C** |
| FPA013b | joint **#24** | 73.1%（見送り） | **101.6%** · PR **31.4%** | **C** |

探索レーン（PG-3 / PG-7 / PG-9）は完走。**G-YEAR · 3 系同時 G-ROI · G-CORR** は未達。Tier S 自動却下せず §0.6 に従い **部分 pilot** を提案する。

---

## 2. 変更しないもの

| 項目                         | 理由                                     |
| ---------------------------- | ---------------------------------------- |
| 本番 portfolio TOML 自動更新 | 計画 §0.5 · 開発姿勢 · ユーザー合意      |
| v3 OOF 共有校正              | 3 枠共通 · 枠別 isotonic はスコープ外    |
| 別券種 gate #64              | G-BAND 7.7% 悪化 · PG-6 提案どおり不採用 |
| WF 全 fold 再学習            | FPA011 悪化 · 計画後回し                 |

---

## 3. 投票項目

### Q-PG6-1 — 標準 shadow pilot（PG-9 #7）

**A 可決** — PG-9 trial **#7** MILP + 標準ゲートを **Tier C shadow pilot** とする。

根拠: ROI **101.9%** · PG-9 参戦帯 **12.9%**（10–14% ✅）· FPA014 監査済。

### Q-PG6-2 — 利益最大 shadow pilot（joint #24 focus ゲート）

**A 可決** — joint **#24** の **focus ゲートのみ** pilot。標準は PG-9 #7 を正本（joint 標準 ROI 73% は見送り）。

根拠: 利益最大 G-ROI ✅ · G-BAND ✅（緩和帯 20–32%）· FPA013b 監査済。

### Q-PG6-3 — 別券種

**B 可決** — PG-7 **#17** MILP を **直交化参照**として維持。gate #64 は不採用。

### Q-PG6-4 — shadow 配線

**A 可決** — `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json` を正本とする。再現: `uv run task analysis:export-stage1-deploy-shadow-pilot-config`。

### Q-PG6-5 — continue_review

**A 可決** — 全体 verdict は **continue_review 維持**。Tier C pilot は合議例外として許容。

---

## 4. 未達ゴール（合議で明示）

| ゴール        | 標準 | 利益最大     | 別券種 |
| ------------- | ---- | ------------ | ------ |
| G-YEAR        | ❌   | △            | ❌     |
| G-BAND 指南書 | ❌   | ✅（緩和後） | ❌     |
| G-CORR        | ❌   | ❌           | △      |
| G-ROI 3 系    | △    | ✅（単体）   | ❌     |

---

## 5. 実装スコープ（本合議後）

| #   | タスク                                               | 状態     |
| --- | ---------------------------------------------------- | -------- |
| 1   | shadow pilot manifest + remediation export           | 本合議後 |
| 2   | PG-7 hard G-CORR #45 全窓評価（別券種 ROI 回復候補） | 本合議後 |
| 3   | execution-backlog · 是正計画 横断同期                | 本合議後 |
| 4   | 本番 TOML 手動反映                                   | **禁止** |

---

## 6. 参照

- FPA014: `docs/review/20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7/`
- FPA013b: `docs/review/20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates/`
