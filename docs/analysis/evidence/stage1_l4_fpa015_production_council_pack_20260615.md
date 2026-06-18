# Stage1 L4 FPA015 — 本番 remediation 採用合議パック — 2026-06-15

## 要点

- **論点**: FPA015 **Tier B**（L4 MILP + 系別ゲート）を本番 remediation 正本へ採用するか。
- **提案**: **可決** — PG-6 Tier C shadow を **置換** · portfolio TOML は **触らない**。
- **状態**: **`approved`** — Tier B 本番 remediation（合議可決後 export 実行）

| 項目         | 値                                                                                                                         |
| ------------ | -------------------------------------------------------------------------------------------------------------------------- |
| generated_at | 2026-06-15                                                                                                                 |
| 採用提案正本 | [`stage1_l4_fpa015_production_adoption_proposal_20260615.md`](./stage1_l4_fpa015_production_adoption_proposal_20260615.md) |
| 議事録       | [`stage1_l4_fpa015_production_council_minutes_20260615.md`](./stage1_l4_fpa015_production_council_minutes_20260615.md)     |

---

## 1. 背景（FPA015 数値）

| 系       | 全窓 ROI   | 2025 通年  | 2026 YTD | PR    | 単系 Tier |
| -------- | ---------- | ---------- | -------- | ----- | --------- |
| 標準     | **103.0%** | **106.2%** | 97.1%    | 14.1% | C         |
| 利益最大 | **100.0%** | 99.0%      | 101.8%   | 34.3% | B         |
| 別券種   | **100.1%** | 99.0%      | 101.9%   | 7.5%  | B         |

**組み合わせ Tier B** — G-ROI ✅ · G-PR ✅ · G-YEAR ❌ · G-BAND ❌ · G-CORR ❌（標準–利益最大 overlap **65.6%**）

### MILP · ゲート正本

| 枠       | MILP          | trial   | ゲート (PG-L4-4) |
| -------- | ------------- | ------- | ---------------- |
| 標準     | PG-L4-1       | **#56** | **#4**           |
| 利益最大 | PG-L4-2       | **#16** | **#38**          |
| 別券種   | PG-7 decouple | **#17** | **#49**          |

---

## 2. PG-6 shadow との比較

| 枠        | PG-6 shadow (Tier C)          | L4 FPA015 (Tier B) | 差分        |
| --------- | ----------------------------- | ------------------ | ----------- |
| 標準 ROI  | 101.9%                        | **103.0%**         | **+1.1pp**  |
| 利益最大  | 101.6%（ゲートのみ）          | **100.0%**（3 系） | −1.6pp      |
| 別券種    | 84.8%（#17 参照・ゲートなし） | **100.1%**（#49）  | **+15.3pp** |
| 組合 Tier | **C**                         | **B**              | +1 段階     |

---

## 3. 変更しないもの

| 項目                    | 理由                                  |
| ----------------------- | ------------------------------------- |
| portfolio TOML 自動更新 | 計画 §0.5 · 開発姿勢 · 本合議で再確認 |
| v3 OOF 共有校正         | 3 枠共通                              |
| WF 全 fold 再学習       | L4-WF は並行トラック · 本合議外       |

---

## 4. 投票項目

### Q-L4-PROD-1 — 本番 remediation 採用（Tier B）

**A 可決** — `deploy_remediation_config.json` を L4 FPA015 Tier B に更新する。

根拠: 3 系全窓 G-ROI ✅ · 組合 Tier **B** · FPA009 比 **+7〜9pt** · PG-6 より改善。

### Q-L4-PROD-2 — 3 枠 MILP + 系別ゲート

**A 可決** — 上表の MILP trial + PG-L4-4 ゲートを manifest 正本に固定する。

### Q-L4-PROD-3 — portfolio TOML

**B 可決** — **触らない**（自動反映禁止維持）。

### Q-L4-PROD-4 — export 正本

**A 可決** — `analysis:export-stage1-l4-production-config` · manifest `stage1_l4_production_manifest.json`。

### Q-L4-PROD-5 — continue_review

**A 可決** — G-YEAR · G-CORR 未達のため **continue_review 維持** · Tier B 例外可決。

### Q-L4-PROD-6 — PG-6 shadow 置換

**A 可決** — `stage1_deploy_shadow_pilot_manifest.json` を L4 本番 manifest で **上書き**（観測ベースライン更新）。

---

## 5. 未達ゴール（合議で明示）

| ゴール | 結果 | 備考                                       |
| ------ | ---- | ------------------------------------------ |
| G-YEAR | ❌   | 利益最大 2025 **99.0%** · 別券種 **99.0%** |
| G-BAND | ❌   | 指南書帯未達 · PG-9 参戦帯は標準のみ △     |
| G-CORR | ❌   | 標準–利益最大 overlap **65.6%**            |

---

## 6. 実装スコープ（本合議後）

| #   | タスク                                    | 状態     |
| --- | ----------------------------------------- | -------- |
| 1   | `export-stage1-l4-production-config` 実行 | 合議直後 |
| 2   | 合議議事録 · 採用提案 · evidence 同期     | 合議直後 |
| 3   | L4 plan P2-6 本番反映 ✅                  | 合議直後 |
| 4   | portfolio TOML 手動反映                   | **禁止** |

---

## 7. 参照

- FPA015 review: `docs/review/20260615_u4_production_performance_audit_fpa015_l4_phase2_milp_gates/`
- JSON: `artifacts/monitoring/stage1_l4_fpa015_audit/fpa015_l4_milp_gates_audit.json`
