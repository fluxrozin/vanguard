# Stage1 deploy PG-6 採用提案（2026-06-15）

## 要点

- **この文書の目的**: U4 3 枠（標準 · 利益最大 · 別券種）について、**どこまで本番採用候補にするか**を tier 付きで提案する。
- **読者が取る判断**: **PG-6 合議可決（2026-06-15）** — 標準 PG-9 #7 · 利益最大 joint #24 を **Tier C shadow pilot** とする。**本番 TOML 自動反映禁止**。
- **いま関係あること**:
  - FPA014（PG-9 trial **#7**）: 標準 ROI **101.9%** · PR **12.9%**（PG-9 参戦帯 10–14% ✅）· **Tier C** · G-YEAR ❌ · G-CORR ❌。
  - 利益最大購入率帯を **20–32%** に緩和（joint #24 全窓 PR **31.4%** が帯内に入る）。
  - **PG-6 合議可決** — [`stage1_deploy_pg6_council_minutes_20260615.md`](./stage1_deploy_pg6_council_minutes_20260615.md)
  - shadow 正本: `artifacts/monitoring/stage1_deploy_remediation/stage1_deploy_shadow_pilot_manifest.json`
  - PG-7 hard G-CORR **#45** 全窓: ROI **84.6%** · G-CORR ✅ · **#17（84.8%）比未改善** — 別券種正本は **#17 維持**

**正本リンク**

| 種別                    | 参照                                                                                                                                                                                        |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FPA014 監査（PG-9 #7）  | [`20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7`](../../review/20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7/review.md) |
| PG-9 全窓 hard Optuna   | `artifacts/monitoring/stage1_deploy_standard_redesign_fullwindow_hard/standard_redesign_optuna.json`                                                                                        |
| FPA013 初版             | [`20260615_u4_production_performance_audit_fpa013_deploy_combined_remediation`](../../review/20260615_u4_production_performance_audit_fpa013_deploy_combined_remediation/review.md)         |
| joint ゲート Optuna     | `artifacts/monitoring/stage1_deploy_standard_volume_v2/volume_v2_gates_joint_optuna.json`                                                                                                   |
| 利益最大ゲート帯 Optuna | `artifacts/monitoring/stage1_deploy_preset_participation_alignment/focus_gate_band_optuna.json`                                                                                             |
| PG-7 hard G-CORR Optuna | `artifacts/monitoring/stage1_deploy_defensive_decouple/pg7_defensive_roi_recovery_optuna_hard_gcorr.json`                                                                                   |
| 是正計画 v5.9           | [`stage1_deploy_remediation_next_plan_20260614.md`](../plans/stage1_deploy_remediation_next_plan_20260614.md)                                                                               |

---

## 1. Tier 提案（枠別）

| 枠（UI）       | MILP 正本                   | ゲート正本                   | Tier                    | 判定                                                                                    |
| -------------- | --------------------------- | ---------------------------- | ----------------------- | --------------------------------------------------------------------------------------- |
| **標準(堅実)** | PG-9 volume_v2 **#7**       | PG-9 trial **#7** 標準ゲート | **Pilot 候補 (Tier C)** | PG-9 ROI 帯 ✅（**101.9%**）· PG-9 参戦帯 ✅（**12.9%**）· G-YEAR ❌ · 指南書 G-BAND ❌ |
| **利益最大**   | PG-8 focus throttle（固定） | joint **#24** focus ゲート   | **Pilot 候補**          | G-BAND ✅（**31.4%** · 緩和帯 20–32%）· G-ROI ✅（**101.6%**）· G-PR ✅                 |
| **別券種**     | PG-7 **#17**                | PG-7 gate **#64**            | **Tier C**              | G-CORR △ · G-BAND ❌（**7.7%** < 10%）· G-ROI ❌（96.9%）                               |

**採用 / 保留 / pilot の意味**

- **Pilot**: shadow · 性能監査で継続観測 — **本番 TOML 自動反映禁止**。
- **Tier A pilot 維持**: PG-7 #17 は直交化（G-CORR）の正本 — ROI 未達でも **券種直交の参照系**として保持。
- **Hold**: 現行本番設定のまま — 今回の提案では該当なし（全面 hold は推奨しない）。

---

## 2. 未達ゴール（明示）

| ゴール          | 標準      | 利益最大     | 別券種   | 備考                                                                                    |
| --------------- | --------- | ------------ | -------- | --------------------------------------------------------------------------------------- |
| **G-ROI ≥100%** | ✅ 101.9% | ✅ 101.6%    | ❌ 96.9% | 標準は PG-9 #7（joint #24 は **73.1%** で見送り）                                       |
| **G-YEAR**      | ❌        | △            | ❌       | 2026 YTD 標準 **98.2%** · 守備が弱い                                                    |
| **G-PR**        | ✅        | ✅           | ✅       | 利益最大 **31.4%** > 標準 **12.9%** > 別券種 **7.7%**（利益最大·別券種は FPA013b 正本） |
| **G-BAND**      | ❌        | ✅（緩和後） | ❌       | 標準 **12.9%** は指南書 14–20% 帯外 · PG-9 参戦帯 10–14% は ✅                          |
| **G-CORR**      | ❌        | ❌           | △        | 守備 vs 利益最大 重複 **~46%**                                                          |

---

## 3. トレードオフ表

| 選択肢                                    | メリット                                          | デメリット                                | 推奨                            |
| ----------------------------------------- | ------------------------------------------------- | ----------------------------------------- | ------------------------------- |
| joint **#24** ゲート（標準+利益最大）     | 利益最大 G-BAND（緩和後）· G-ROI ≥100%            | 標準 ROI **73%** · G-CORR ❌              | **利益最大のみ pilot**          |
| **PG-9 #7**（標準専用 MILP+ゲート）       | ROI 帯 **101–105%** · PG-9 参戦帯 · 標準 G-ROI ✅ | G-YEAR ❌ · 指南書 G-BAND ❌ · G-CORR ❌  | **標準 shadow pilot（Tier C）** |
| PG-3 vol_v2 **#89** ゲート（FPA013 初版） | 3 系 ROI おおむね ≥100%                           | 標準 PR 2.6% で G-PR ❌ · G-BAND ❌       | **不採用**                      |
| PG-7 ROI **#49** MILP                     | 500窓 ROI 170%                                    | G-CORR 犠牲 · 全窓 95.5%                  | **参照のみ**                    |
| PG-7 **#17** MILP + gate **#64**          | G-CORR vs 標準 ✅ · 守備 ROI 96.9%（ゲート後）    | 守備 PR 7.7% で G-BAND ❌ · 全体 G-ROI ❌ | **守備単体は Tier B 以下**      |

---

## 4. 推奨部分採用（PG-6）

1. **標準**: PG-9 trial **#7** MILP + 標準ゲート — **shadow pilot 候補（Tier C）**（FPA014 · ROI **101.9%** · PG-9 参戦帯 ✅ · **本番 TOML 自動反映禁止**）。
2. **利益最大**: joint **#24** focus ゲート — **shadow pilot 候補**（FPA013b **Tier C** 全体 · 利益最大単体は G-BAND/G-ROI 充足）。
3. **別券種**: PG-7 **#17** MILP を **直交化参照**として維持 — gate **#64** は G-BAND 悪化のため **不採用**。

---

## 5. joint #24 と緩和帯 G-BAND

| 枠       |   全窓 PR | 旧帯 20–28% | 新帯 20–32% |
| -------- | --------: | ----------- | ----------- |
| 利益最大 | **31.4%** | ❌ 上限超   | **✅ 帯内** |
| 標準     | **14.3%** | —           | ✅ 14–20%   |
| 別券種   | **11.5%** | —           | ✅ 10–14%   |

**3 枠すべてがサブ帯内** → **利益最大のみ**緩和後 G-BAND 充足。**FPA013b 全体**の G-BAND は **別券種 7.7%**（gate #64）で **❌**。

---

## 6. 再現コマンド

```bash
# FPA014（PG-9 trial #7）
uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit -- \
  --review-id 20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7

# FPA013b（joint #24 ゲート）
uv run task analysis:fpa013-deploy-combined-remediation-audit -- \
  --gate-source joint \
  --joint-gates-trial 24 \
  --pg7-gate-trial 64 \
  --review-id 20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates

# Phase 2a 利益最大ゲート帯
uv run task analysis:stage1-deploy-focus-gate-band-optuna

# Phase 2b PG-7 hard G-CORR
uv run task analysis:stage1-deploy-pg7-defensive-roi-recovery-optuna -- --hard-gcorr-reject
```

---

## 7. 変更履歴

| 日付       | 内容                                                                              |
| ---------- | --------------------------------------------------------------------------------- |
| 2026-06-15 | PG-7 hard #45 全窓 — ROI **84.6%** · G-CORR ✅ · #17 未改善 · 別券種正本 #17 維持 |
| 2026-06-15 | PG-6 合議可決 · shadow manifest export 完走                                       |
| 2026-06-15 | 初版 — 利益最大帯 20–32% 緩和 · FPA013b · Phase 2a/2b 起票 · 部分 pilot 提案      |
