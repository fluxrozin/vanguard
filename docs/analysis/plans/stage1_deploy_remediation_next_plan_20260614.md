# Stage1 deploy 是正レーン — 次期タスク計画

Status: **closed** — **exploration_lane_closed** · shadow pilot **継続観測** — [`stage1_deploy_remediation_lane_closure_20260615.md`](../evidence/stage1_deploy_remediation_lane_closure_20260615.md)

## 要点

- **この文書の目的**: FPA006〜011 までの結果と **U4 3 プリセット採用ゴール** を踏まえ、これから何をするか · 何をしないかを固定する。
- **読者が取る判断**: **探索レーン exploration_lane_closed** · **shadow pilot 継続観測** · **本番 TOML 自動反映禁止**。
- **いま関係あること**:
  - **理想ゴール（正本）**: 3 系 **回収率 ≥100%** · **利益最大が最高購入率** · **\|相関\| < 0.4**。
  - **すり合わせ（§0.7）**: 役割と実装を **表示名・参戦率順位** で整合。**回収率はゲート** · **相関は別券種再設計（PG-7）**。
  - FPA009: 3 系 < 100% · PR **集中 > 標準 > 守備** · 守備≈標準（相関 0.91）。
  - PG-3 v3 #65: **3 系 ≥100%** · **G-PR 充足** · 標準 **6.2%** · 利益最大 **24.5%** · 別券種 **5.7%** — **G-BAND 未達**（ゲートのみでは帯内に届かない）。
  - **volume_v2 + PG-3 volume_v2 best #89**（2026-06-15）: 標準 **21.5%→2.6%** · 利益最大 **38.3%→31.4%** · 別券種 **8.2%→2.5%** — **G-PR ✅** · **G-BAND ❌** · **3 系 ROI ≥100%** — 成果物 `stage1_deploy_postpurchase_gate_optuna_v3_gband_volume_v2.json`。
  - **PG-7 全窓 #17**（2026-06-15）: 守備 vs 標準 **相関 0.028** · **重複 2.1%** · 守備 PR **11.5%**（帯 10–14% ✅）· ROI **84.8%**（短縮窓 100% から後退）· **Tier A** · 成果物 `defensive_decouple_best_full_window.json`。
  - **PG-7 守備ゲート #64**（2026-06-15）: ゲートのみで ROI **84.8%→96.9%** · PR **11.5%→7.7%**（帯外）· **G-ROI ❌** · 成果物 `pg7_defensive_gate_recovery.json`。
  - **volume_v2+ゲート同時 #24**（2026-06-15）: 全窓 標準 PR **14.3%**（帯内 ✅）· G-PR ✅ · 標準 ROI **88.3%** · 集中 **31.4%**（帯上限超）· 守備 **84.8%** — **G-BAND ❌** · 成果物 `volume_v2_gates_joint_optuna.json`。
  - **PG-7 ROI 回復 #49**（2026-06-15）: 500窓 ROI **170%** だが G-CORR ❌ · 全窓 ROI **95.5%** · **#17** が G-CORR/G-BAND 維持の正本 — 成果物 `pg7_defensive_roi_recovery_optuna.json`。
  - **FPA013b**（2026-06-15）: joint **#24** + 守備 **#64** · 利益最大 **31.4%**（20–32% ✅）· **Tier C** · review `20260615_u4_production_performance_audit_fpa013b_deploy_joint_v24_gates`。
  - **FPA014**（2026-06-15）: PG-9 trial **#7** · 標準 ROI **101.9%** · PR **12.9%** · **Tier C** · review `20260615_u4_production_performance_audit_fpa014_deploy_pg9_standard_redesign_t7`。
  - **PG-9 全窓 hard**（2026-06-15）: 80 trial 完走 · best **#7** · ROI 帯 **5 件** · 成果物 `stage1_deploy_standard_redesign_fullwindow_hard/standard_redesign_optuna.json`。
  - **PG-6 合議可決 + shadow 配線** — [`stage1_deploy_pg6_council_minutes_20260615.md`](../evidence/stage1_deploy_pg6_council_minutes_20260615.md) · manifest `stage1_deploy_shadow_pilot_manifest.json`
  - **PG-7 hard G-CORR #45 全窓** — ROI **84.6%** · G-CORR ✅ · **#17 比改善なし** — `defensive_decouple_pg7_hard_gcorr_t45_full_window.json`
  - **探索レーン closed · pilot round 1** — [`stage1_deploy_remediation_lane_closure_20260615.md`](../evidence/stage1_deploy_remediation_lane_closure_20260615.md) · [`stage1_deploy_shadow_pilot_observation_20260615.md`](../evidence/stage1_deploy_shadow_pilot_observation_20260615.md)
  - **PG-5 封印窓 · DSR/PBSR** — verdict **PARTIAL**（封印窓 ❌ · DSR/PBSR ✅）· Tier 昇格 **不可** — [`stage1_deploy_pg5_sealed_dsr_pbsr_20260615.md`](../evidence/stage1_deploy_pg5_sealed_dsr_pbsr_20260615.md)

**正本対照表**: [`fpa006_fpa007_stage1_comparison.md`](../../review/20260614_u4_production_performance_audit_fpa007_deploy_joint/fpa006_fpa007_stage1_comparison.md) §7

**性能監査ベースライン**: FPA009 · 4961 レース · 2025-01-01〜2026-06-07

**前提日付**: 2026-06-14（FPA011 完走 · ゴール定義更新）

---

## 0. レーン状態サマリー

### 0.1 採用ゴール（正本 · 2026-06-15 更新）

| ID         | 条件                            | 測定窓                      | 閾値 · 順位                                                                         |
| ---------- | ------------------------------- | --------------------------- | ----------------------------------------------------------------------------------- |
| **G-ROI**  | 3 プリセットとも回収率 ≥100%    | 性能監査全体（4961 レース） | 標準(堅実) · 利益最大 · 別券種 各 **≥100.0%**                                       |
| **G-PR**   | 利益最大が最も購入率が高い      | 同上 · 購入率 (B03)         | **利益最大 > 標準(堅実) > 別券種**（製品デフォルト）· **PG-9 標準新設計では逆転可** |
| **G-BAND** | 各枠が指南書購入率帯内          | 同上 · BA03 / B03           | **10–30%** 内 · 枠別サブ帯（§0.7.2）· **順位維持**                                  |
| **G-CORR** | プリセット間の相関が低い        | 日次損益 · 指南書 §6.3 I02  | 全ペア **\|相関\| < 0.4** · 重複 (I01) **<40%**                                     |
| **G-YEAR** | 2025 通年 · 2026 YTD も崩れない | 期間別スライス              | 各プリセット **≥100%**（G-ROI のサブセット）                                        |
| **G-OPS**  | 本番反映                        | —                           | 理想は §0.6 **Tier S** — **部分達成は Tier A/B/C で採用検討可**                     |

**G-PR（製品デフォルト 2026-06-15）**: **利益最大** は参戦多め · **標準(堅実)** は中程度 · **別券種** は最少 — MILP 実装と FPA012（ゲート #200）の順位と整合。**PG-9 標準新設計**（2026-06-15）では **標準 > 利益最大** も許容 — 採用ゴールから G-PR hard を外す。**旧順位**（標準 > 集中 > 守備）は **G-PR-legacy** — PG-8 探索の参考のみ。

**FPA012 での G-PR（ゲート #200 · 4961 レース）**: 利益最大 **21.3%** > 標準(堅実) **6.2%** > 別券種 **5.8%** → **G-PR 充足**。

**理想 vs 採用**: §0.1 は **探索の北極星**。FPA012 後の採用可否は §0.6 の **段階表 + 合議** で決める — 部分達成を **自動却下しない**。

### 0.2 現状ギャップ（FPA009 · v3 校正 + v4 是正 · ゲートなし）

| プリセット | 回収率 |     購入率 | G-ROI      | G-PR 順位 | 相関（他プリセット）                   |
| ---------- | -----: | ---------: | ---------- | --------- | -------------------------------------- |
| 標準       | 93.77% | **13.73%** | ❌ −6.2 pt | **2 位**  | vs 集中 −0.01 ✅ · vs 守備 **0.91 ❌** |
| 集中       | 91.12% | **42.81%** | ❌ −8.9 pt | **1 位**  | vs 標準 ✅ · vs 守備 −0.02 ✅          |
| 守備       | 92.54% |      8.22% | ❌ −7.5 pt | 3 位      | vs 標準 **0.91 ❌** · vs 集中 ✅       |

**2025 通年（赤字の主因）**

| プリセット | 回収率 | 購入率 |
| ---------- | -----: | -----: |
| 標準       | 83.12% |  9.68% |
| 集中       | 86.02% | 30.20% |
| 守備       | 77.05% |  5.93% |

**相関 · 重複（FPA009 §11）**

| ペア         | 収益相関 I02 | 買い目重複 I01 | G-CORR        |
| ------------ | -----------: | -------------: | ------------- |
| 守備 vs 標準 |   **0.9067** |      **99.3%** | ❌ 実質同一系 |
| 集中 vs 標準 |      −0.0134 |           0.4% | ✅            |
| 守備 vs 集中 |      −0.0155 |           1.7% | ✅            |

**読み方**: G-ROI は **3 系とも 2025 通年がボトルネック**。G-PR は **集中の購入率が標準の 3 倍** で構造的に逆転。G-CORR は **守備≈標準の複製** が最大の壁 — **PG-7（守備切り離し）なしでは達成不可**。

### 0.3 完了済み試行（いずれも G-ROI 未達 · 本番不可）

| ID          | スコープ           |      集中 全体 | 備考                             |
| ----------- | ------------------ | -------------: | -------------------------------- |
| FPA006〜008 | 集中 joint 是正    | 86.67%〜90.76% | Optuna v3/v4: 2025 100% 超 0/120 |
| FPA009      | 3 系監査 · v3 校正 | 91.12%（集中） | **現行ベースライン**             |
| FPA010      | MILP 前 Q3 ゲート  |         91.97% | 2026 **71%** — MILP 再選別       |
| FPA011      | pre-2025 再学習    |         85.63% | FPA009 より悪化                  |

### 0.4 確定した教訓

| 論点                                 | 結論                                                        |
| ------------------------------------ | ----------------------------------------------------------- |
| MILP focus Optuna (v3/v4)            | **打ち止め** — 2025 調整窓 100% 超 0/120                    |
| MILP 前 ticket_gates                 | **禁止** — FPA010 · 年次見直し                              |
| 購入後ゲート（集中のみ · 固定 grid） | **部分有望** — 全体 101% カウンターファクト · 2026 **108%** |
| pre-2025 / WF 再学習                 | **後回し** — FPA011 不採用                                  |
| 守備 joint 未着手                    | **ゴール変更により必須化** — PG-7                           |

### 0.5 制約（変更禁止）

| 項目                                    | 内容                                           |
| --------------------------------------- | ---------------------------------------------- |
| 本番 TOML / `artifacts/models` 自動反映 | **禁止**                                       |
| MILP focus Optuna v5+                   | **禁止**                                       |
| ticket_gates MILP 前組込                | **禁止**                                       |
| 性能監査 OOF 窓                         | 4961 レース · 2025-01-01〜2026-06-07 · U4 TOML |

### 0.6 採用検討段階（部分達成可 · 2026-06-14 確定）

理想は **G-ROI · G-PR · G-CORR · G-YEAR の同時達成（Tier S）** である。未達項目があっても **下位 Tier に該当すれば採用検討の余地あり** — 自動却下しない。

| Tier  | 達成条件（概要）                                                 | 検討可能な範囲                                                    | 必須追加確認                 |
| ----- | ---------------------------------------------------------------- | ----------------------------------------------------------------- | ---------------------------- |
| **S** | G-ROI · G-PR · G-CORR · G-YEAR **すべて充足**                    | 本番反映候補 — 封印窓 · DSR/PBSR 後に合議                         | PG-5 完走                    |
| **A** | G-ROI + G-YEAR 充足 · G-PR **または** G-CORR のどちらか 1 つ未達 | **限定採用検討** — 未達軸を文書化した上で Shadow / 部分プリセット | トレードオフ表 · 2026 非劣化 |
| **B** | **2 系以上** が G-ROI 充足 · FPA009 比 **全体で非劣化**          | **部分プリセット採用検討** — 達成系のみゲート適用                 | 未達系は現行維持 · 系別合議  |
| **C** | **1 系のみ** G-ROI 充足 · 他系は FPA009 比改善                   | **単系パイロット検討** — 例: 集中のみ購入後ゲート                 | 他系への波及なし証明         |
| **—** | FPA009 比悪化 · 2026 YTD 大幅劣化                                | **採用検討不可** — `continue_review` 維持                         | —                            |

**合議ルール**

- Tier 判定は **FPA012 review + PG-6 起票** で行う — Optuna best の数値を正本とする。
- Tier A/B/C でも **本番 TOML 自動反映は禁止** — 合議可決 · 手動反映のみ。
- 部分採用時は **採用系 · 非採用系 · 未達ゴール** を対照表 §7 に 1 行ずつ記録する。
- `continue_review` 解除は **Tier S または Tier A + PG-5 PASS** を原則とするが、**Tier B/C でも合議で例外可**（理由必須）。

**Optuna 目的関数との関係**: 探索スコアは **Tier S 志向**（ボトルネック最大化）のまま維持する。Tier 判定は **探索後の監査** で行い — 部分達成 trial も **PG-4 · PG-6 に必ず残す**。

### 0.7 設計思想と性能のすり合わせ（2026-06-14 · v4 正本）

U4 採用時の **プロダクト役割** · **実装パラメータ** · **FPA009 計測** がずれている。本節で **改訂後の設計正本** を固定し、未達は **レイヤ別タスク** に割り当てる。

#### 0.7.1 三層のずれ（現状）

| 層            | 標準                                        | 集中                                     | 守備                                           |
| ------------- | ------------------------------------------- | ---------------------------------------- | ---------------------------------------------- |
| **役割**      | 主軸 · **いちばんよく買う**                 | 高 EV · **選別して厚く**                 | 低露出 · **標準が苦しいときの退避**            |
| **実装**      | `standard` MILP + doctrine + **ワイド除外** | `gamble` EV 最大化 MILP + v4 remediation | **標準と同戦術** + `min_eri` / `min_odds_wide` |
| **FPA009 PR** | **13.73%**（2 位）                          | **42.81%**（1 位）                       | **8.22%**（3 位）                              |
| **指南書帯**  | 10–30% **合格**                             | 10–30% **不合格**（帯外）                | 10–30% **不合格**                              |
| **G-PR**      | ❌ 主軸なのに 2 位                          | ❌ 選別なのに最多                        | ✅ 3 位                                        |
| **G-CORR**    | vs 守備 **0.91 / 99%** ❌                   | vs 標準 **−0.01 / 0.4%** ✅              | 標準の複製 ❌                                  |

**読み方**

- **購入率の逆転**はバグではなく **戦術定義の差** である。標準は週次 MILP 正本 + doctrine で **選別が強い**。集中は `gamble_v1`（`max_expected_profit`）で **参戦を意図的に多く** していた。v4 remediation 後も FPA009 で集中 42% のまま。
- **守備の高相関**は `def_s2` 採用理由（ホールドアウト DD 改善）と **G-CORR ゴール** が当初から一致していなかった。監査実装も `pro_race_tactic=standard` ベースで **標準の微調整** に留まる。
- **購入後ゲート**（PG-2/3）は **買い目を減らすだけ** である。PG-3 best #200 でも PR は **6.2% < 21.3% > 5.8%** — G-PR は **MILP 層なしでは達成不可**。

#### 0.7.2 改訂後の設計正本（数値目標）

**UI 表示名（2026-06-15 · 3 枠）** — 内部 API キーは `standard` / `focus` / `defensive` のまま。

| 内部キー    | UI 表示名      | 旧 UI 名 |
| ----------- | -------------- | -------- |
| `standard`  | **標準(堅実)** | 標準     |
| `focus`     | **利益最大**   | 集中     |
| `defensive` | **別券種**     | 守備     |

G-PR は **厳密順位** を維持する。併せて **指南書 B03 帯**（**10–30%** · `backtest_reporting_guide.md` BA03 は **15–30%** をバランス目安）に各枠を載せる。

| プリセット（UI） | 改訂後の役割（1 文）                       | **指南書サブ帯**（4961 窓 · 目標）    | PG-3 v3 #65  | FPA012 #200  | ギャップ     |
| ---------------- | ------------------------------------------ | ------------------------------------- | ------------ | ------------ | ------------ |
| **利益最大**     | **期待利益最大化** — 参戦レースが多い      | **20–32%**（**2026-06-15 製品緩和**） | **24.5%** ✅ | **21.3%** ✅ | 帯内         |
| **標準(堅実)**   | **堅実な主軸** — 参戦は控えめ · ワイド除外 | **14–20%**                            | **6.2%** ❌  | **6.2%** ❌  | **+8〜14pt** |
| **別券種**       | **他枠と違う券種** — 買い目の被りを抑える  | **10–14%**                            | **5.7%** ❌  | **5.8%** ❌  | **+4〜8pt**  |

**FPA009（ゲートなし · 参考）**: 利益最大 42.8%（帯外上）· 標準 13.7%（下限付近）· 別券種 8.2%（帯外下）。

**G-BAND 達成の打ち手**（順位 **利益最大 > 標準 > 別券種** を維持）:

1. ~~**購入後ゲート再探索（PG-3 v3）**~~ — ✅ **完了**（150 trial · warm-start #200 · `stage1_deploy_postpurchase_gate_optuna_v3_gband.json`）— **G-BAND 0/150** · best **#65 Tier B** — **ゲートのみでは帯内不可** と確認
2. ~~**標準 MILP 参戦緩和 + volume_v2 向けゲート再探索**~~ — ✅ **完了** — volume_v2 #15 全窓（標準 PR **21.5%**）· PG-3 volume_v2 150 trial best **#89**（**G-BAND 0/150** · 3 系 ROI ≥100%）— **ゲートのみでは帯内不可** · **MILP+ゲート同時調整** が次レバー
3. ~~**別券種 PG-7 全窓 + 帯調整**~~ — ✅ **完了**（trial **#17** · 守備 PR **11.5%** 帯内 · **G-CORR ✅** · ROI **84.8%** · **Tier A**）— **守備 ROI 回復** が残課題

| プリセット（UI） | MILP 目的 · 選別の要点                                |
| ---------------- | ----------------------------------------------------- |
| **標準(堅実)**   | 週次 MILP 正本 · doctrine · **参戦緩和**（PG-8 任意） |
| **利益最大**     | gamble MILP · **レースゲート** · v4 是正継続          |
| **別券種**       | **非 standard 戦術** · 券種直交（PG-7）               |

**製品上の購入率順位（**2026-06-15 確定**）**: **利益最大 > 標準(堅実) > 別券種** — 実装 · 実測 · UI 表示名と一致。**PG-8 の旧目的**（標準を3枠最高 PR に引上げ）は **クローズ** — 回収率・券種直交の改善のみ任意で継続可。

#### 0.7.3 ゴール別 · 修正レイヤ

| ゴール     | FPA009          | PG-3 best #200（ゲートのみ）           | 修正レイヤ · タスク                    |
| ---------- | --------------- | -------------------------------------- | -------------------------------------- |
| **G-ROI**  | 3 系 < 100%     | **3 系 ≥ 100%**（Tier B）              | ✅ **購入後ゲート** PG-2/3             |
| **G-YEAR** | 2025 通年赤字   | 2025 改善（集中 124% 等）              | ✅ 同上 · 年次 `apply_mode`            |
| **G-PR**   | 利益最大 > 標準 | **利益最大 > 標準 > 別券種**（FPA012） | ✅ **製品順位確定** · ゲート適用で充足 |
| **G-CORR** | 守備≈標準       | ゲートでは変わらない                   | **守備 MILP 再設計** **PG-7**          |

**すり合わせ結論**: **回収率** は PG-3 ゲートで前進。**G-PR** は製品順位確定で FPA012 上は充足。**G-CORR** は PG-7 全窓 **#17 で達成**（守備 ROI 84.8% は未達 · Tier A）。

#### 0.7.4 実装との対応（コード正本）

| プリセット | preset_version                | 参戦率を決める主因                                                                 |
| ---------- | ----------------------------- | ---------------------------------------------------------------------------------- |
| 標準       | `standard_u4_wide_exclude_v1` | `STANDARD_SLOT` · `apply_standard_bt_doctrine_policy` · `exclude_wide_tickets`     |
| 集中       | `gamble_v1`                   | `_GAMBLE` profile · `gamble_spec_with_focus_gates` · `apply_focus_remediation_*`   |
| 守備       | `def_s2_wide_exclude_v1`      | 標準 params + `min_odds_wide=4.0` · `min_eri=1.06`（`u4_production_lineup_audit`） |

参照: `src/vanguard/services/tactic_profile.py` · `src/vanguard/analysis/u4_production_lineup_audit.py`

## 1. 達成戦略（3 レーン）

ゴールは **1 つの Optuna では足りない**。以下 3 レーンを **順序付き** で進める。

```mermaid
flowchart LR
  subgraph L1["レーン A · 回収率"]
    A1["3 系購入 CSV 固定"]
    A2["購入後ゲート Optuna"]
    A3["G-ROI + G-YEAR"]
  end
  subgraph L2["レーン B · 購入率順位"]
    B1["集中 MILP 抑制 PG-8"]
    B2["標準 MILP 引上げ PG-8"]
    B3["G-PR"]
  end
  subgraph L3["レーン C · 相関"]
    C1["守備 preset 再設計"]
    C2["PG-7 joint 是正"]
    C3["G-CORR"]
  end
  L1 --> L2
  L2 --> L3
  L3 --> FPA012["FPA012 3 系監査"]
```

| レーン | 主タスク | 狙い                           | Optuna                                                    |
| ------ | -------- | ------------------------------ | --------------------------------------------------------- |
| **A**  | PG-2〜3  | 3 系 **G-ROI** · **G-YEAR**    | ✅ 購入後ゲート · **3 系独立パラメータ / trial**          |
| **B**  | **PG-8** | **G-PR**（標準 > 集中 > 守備） | ✅ **MILP 参戦率** · 標準引上げ + 集中抑制 · **別 study** |
| **C**  | PG-7     | **G-CORR**（守備 vs 標準）     | ✅ 守備 MILP 直交化 — ゲートでは不可                      |

**レーン C（PG-7 全窓）は完了** — **#17** · **G-CORR ✅** · 守備 **G-BAND ✅** · ROI **84.8%**（Tier A）。**残**: 守備 ROI 回復 · **MILP+ゲート** · **FPA012 再監査**。

---

## 2. 実施順序（推奨）

|  順 | ID         | 内容                                       |    機械 |  人手 | ゴール                  |
| --: | ---------- | ------------------------------------------ | ------: | ----: | ----------------------- |
|   A | **PG-0**   | 計画 · ゴール正本化                        |       — | 0.5 h | —                       |
|   B | **PG-1**   | 再採点失敗 868 件                          |  10 min |   1 h | 参考                    |
|   C | **PG-1.5** | **3 系購入 CSV キャッシュ**（FPA009 パス） | ~15 min |   1 h | A 前提                  |
|   D | **PG-2**   | **3 系購入後ゲート Optuna** 実装           |       — |   6 h | G-ROI                   |
|   E | **PG-3**   | Optuna 300 trial（v2.1）                   | ~10 min |   1 h | G-ROI · **Tier B #200** |
|   F | **PG-8**   | **3 系 MILP 参戦率すり合わせ**             |    ~1 h |   8 h | G-PR                    |
|   G | **PG-7**   | **守備 decouple**（preset / MILP 是正）    | ~30 min |   8 h | G-CORR                  |
|   H | **PG-4**   | **FPA012** 3 系監査（ゲート #200）         | ~10 min |   2 h | Tier 判定               |
|   I | **PG-5**   | 封印窓 · DSR/PBSR                          |    ~1 h |   2 h | Tier S/A 推奨           |
|   J | **PG-6**   | レーン総括 · Tier 判定 · 採用起票          |       — |   2 h | §0.6                    |

**並行可**: PG-8 ‖ PG-7。PG-4 は **PG-3 ゲートのみ** の FPA012 を先行可 — G-PR 未達は PG-8 後に再監査。

**着手しない**

| 項目                 | 理由          |
| -------------------- | ------------- |
| MILP focus Optuna v5 | v3/v4 枯渇    |
| MILP 前 ticket_gates | FPA010 教訓   |
| WF 再学習 ~45 h      | FPA011 不採用 |

---

## 3. タスク別 Done 条件

### PG-1.5 — 3 系購入 CSV キャッシュ

| 列   | 内容                                                                                                            |
| ---- | --------------------------------------------------------------------------------------------------------------- |
| 出力 | `standard_purchased_v3_cache.csv` · `focus_purchased_v3_cache.csv`（既存） · `defensive_purchased_v3_cache.csv` |
| 根拠 | FPA009 と同一 remediation · v3 OOF · MILP 再収集                                                                |
| Done | 3 CSV · 行数が FPA009 §3 購入買い目数と一致（692 / 2713 / 408）                                                 |

### PG-2 — 3 系購入後ゲート Optuna

| 列         | 内容                                                            |
| ---------- | --------------------------------------------------------------- |
| モジュール | `stage1_deploy_postpurchase_gate_optuna.py`                     |
| task       | `analysis:stage1-deploy-postpurchase-gate-optuna`               |
| 入力       | PG-1.5 の 3 系 CSV                                              |
| 出力       | JSON — best · plateau · per-preset metrics · correlation matrix |

#### 探索空間（trial あたり · 系別に独立）

| パラメータ            | 系                 | 探索                                     |
| --------------------- | ------------------ | ---------------------------------------- |
| `exclude_odds_*`      | 標準 · 集中 · 守備 | 帯 on/off                                |
| `halt_month_*`        | 同上               | 月 on/off                                |
| `stake_scale_month_*` | 同上               | {1.0, 0.5, 0.0}                          |
| `apply_mode`          | 同上               | global / year_2025_only / year_2026_only |

#### 目的関数（多目的 · Tier S 志向 · 1 スカラー化）

```text
# --- Tier S 志向（違反時は score 減点 · ゼロにはしない） ---
roi_std, roi_foc, roi_def >= 100.0        # G-ROI · 全体窓（未達は ratio^2 ペナルティ）
roi_2025_* , roi_2026_* >= 100.0          # G-YEAR

# --- G-PR（レーン B） ---
pr_std > pr_foc > pr_def                 # 未達時ペナルティ · ゼロ化しない
bonus += 0.2 * (pr_std - pr_foc)

# --- G-CORR ---
penalty if |corr| >= 0.4                 # PG-7 前も soft penalty

# --- 主スコア ---
score = min(roi_std, roi_foc, roi_def)    # ボトルネック最大化
     + ROI>=100 ボーナス
     - 2026 未達ペナルティ（FPA009 baseline 参照）
     + Tier B/C 向け: 2系以上100%超ボーナス · 1系のみ100%超小ボーナス
```

**重要**: trial ごとに MILP 再実行 **禁止**。探索後に **§0.6 Tier を付与** し — 部分達成 trial も JSON に残す。

### PG-3 — Optuna 本番

| 列         | 内容                                                                                                                               |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| trial 数   | v2: 300（#200）· **v3 G-BAND: 150**（warm-start #200）                                                                             |
| Tier S     | 3 系 G-ROI + G-YEAR + G-PR + G-CORR すべて充足                                                                                     |
| Tier A/B/C | 部分達成 trial も **必ず JSON 保存** — top-N を Tier 別にタグ付け                                                                  |
| Done       | v2 JSON · FPA012 #200 · **v3 `stage1_deploy_postpurchase_gate_optuna_v3_gband.json`** · best **#65 Tier B** · **g_band_met false** |
| 未達       | **G-BAND** — ゲートのみでは不可 · **MILP 参戦緩和** と併用が必要                                                                   |

### PG-7 — 守備 decouple（G-CORR 必須）

| 列     | 内容                                                                                                                                                        |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 問題   | 守備 vs 標準: 相関 **0.91** · 重複 **99%** — 同一 MILP 系                                                                                                   |
| 方針   | `def_s2_wide_exclude` の **券種 · EV · オッズ帯 · レースゲート** を標準と直交するよう再設計                                                                 |
| 探索   | 守備 MILP パラメータ **Optuna**（購入後ゲートと **別 study**）— 相関 < 0.4 を目的                                                                           |
| 禁止   | 標準のワイド除外ロジックを守備が丸コピーしないこと                                                                                                          |
| Done   | 守備 vs 標準: **\|I02\| < 0.4** かつ **I01 < 40%** · 守備 G-ROI **≥100%** 維持                                                                              |
| 全窓   | **#17 全窓（4961）**: \|corr\| **0.028** · overlap **2.1%** · PR **11.5%** · ROI **84.8%** · **G-CORR ✅** · **守備 G-BAND ✅** · **G-ROI ❌** · **Tier A** |
| 成果物 | `stage1_deploy_defensive_decouple` review · remediation config 守備ブロック · `defensive_decouple_best_full_window.json`                                    |

### PG-8 — 3 系 MILP 参戦率すり合わせ（G-PR 必須）

| 列     | 内容                                                                                               |
| ------ | -------------------------------------------------------------------------------------------------- |
| 問題   | §0.7.1 — 集中 42% · 標準 14% · 設計順位と逆転。購入後ゲートでは **標準を増やせない**               |
| 標準   | `standard_u4_volume_v2` 候補 — doctrine / EV 閾値 / 最大点数を **参戦引上げ** 方向に探索           |
| 集中   | remediation 強化 — `min_eri` · race_gates · `max_tickets` を **参戦抑制** 方向に grid/Optuna       |
| 守備   | PG-7 と連携 — 参戦率 **5–12%** 帯を維持しつつ直交化                                                |
| 探索   | **PG-3 購入後ゲート study とは別 study** — G-PR 順位 + **回収率制約下で購入率最大化**（v2）        |
| 禁止   | FPA006〜008 と同一の **joint ROI 最大化 focus MILP Optuna**（v5+ 打ち止めと同趣旨）                |
| Done   | FPA009 窓で **pr_std > pr_foc > pr_def** · 3 系 **FPA009 比回収率非劣化** を優先し購入率を押し上げ |
| 成果物 | `stage1_deploy_preset_participation_alignment` · remediation config 標準/集中ブロック更新          |
| 状態   | **クローズ** — PG-9 に標準新設計を移管（G-PR 逆転可 · ROI 101–105% 帯）                            |

### PG-9 — 標準新設計（ROI 101–105% · 参戦最大化 · 券種自由）

| 列       | 内容                                                                                                                                                                                                 |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 目的     | **標準のみ**再設計 — 全窓（4961）で **回収率 101〜105%** を満たし **参戦率を最大化**                                                                                                                 |
| G-PR     | **不要** — **標準 > 利益最大** も可（利益最大・別券種は **固定キャッシュ**）                                                                                                                         |
| 券種     | **自由** — U4 ワイド除外 · Core/Satellite 固定を外す · `free_bet_types` + `bet_type_profile`（`all_adopt` 等）                                                                                       |
| 目的関数 | `min_drawdown` 固定を外す — `max_expected_profit` / バランス重み / `max_hit_frequency` を探索                                                                                                        |
| ゲート   | **標準専用**購入後ゲート Optuna（利益最大ゲートと **分離**）— ROI 帯 hard · PR 最大化                                                                                                                |
| 探索     | volume_v2 拡張 + 標準ゲート · **採用判断は必ず全窓** · **scoring_mode=hard** で帯外 trial を除外                                                                                                     |
| 禁止     | 本番 TOML 自動反映 · 利益最大・別券種 MILP の同時変更                                                                                                                                                |
| コード   | `stage1_deploy_standard_redesign_goals.py` · `stage1_deploy_standard_redesign_optuna.py` · task `analysis:stage1-deploy-standard-redesign-optuna` · CLI `--scoring-mode soft\|hard`                  |
| Done     | **完了** — 全窓 best **#7**: ROI **101.9%** · PR **12.9%** · FPA014 監査 · **Tier C**（G-YEAR ❌）                                                                                                   |
| 成果物   | `artifacts/monitoring/stage1_deploy_standard_redesign/`（500 窓 soft）· `.../stage1_deploy_standard_redesign_fullwindow_hard/`（全窓 hard）· `.../stage1_deploy_fpa014_pg9_standard_redesign_audit/` |

**見込み参戦率（全窓）**: データ上 **12〜16%** が現実的 · **18%** がストレッチ — 利益最大 **31%·101%** は別プリセットの上限参考。

### PG-4 — FPA012 3 系監査

| 列        | 内容                                                                        |
| --------- | --------------------------------------------------------------------------- |
| review_id | `20260614_u4_production_performance_audit_fpa012_deploy_postpurchase_gates` |
| 固定      | FPA009 MILP · v3 OOF · ticket_gates = null                                  |
| 適用      | PG-3 から **Tier 最高 trial** + **Tier B/C 候補**（複数 run 可）            |
| 採用判定  | §0.6 **Tier 表** — 理想未達でも Tier A/B/C なら **採用検討可**              |
| Done      | 3 系 review · Tier 判定節 · 相関 §11 · 対照表 §7 更新                       |

### PG-5 / PG-6

| 列   | 内容                                                                                        |
| ---- | ------------------------------------------------------------------------------------------- |
| PG-5 | **Tier S · A 推奨** — Tier B/C は合議判断で省略可                                           |
| PG-6 | Tier 判定正本 · 採用起票 or `continue_review` · **部分採用** 時は系別反映範囲を evidence 化 |

---

## 4. Optuna 使い分け（更新）

| レイヤ                                        | Optuna | 状態           | 対象ゴール                       |
| --------------------------------------------- | -----: | -------------- | -------------------------------- |
| MILP focus (min_eri · race_gates · portfolio) |  ✅ 済 | **打ち止め**   | —                                |
| MILP 前 ticket_gates                          |     ❌ | **禁止**       | —                                |
| **購入後ゲート（3 系）**                      |  ✅ 済 | **PG-2〜3 v3** | G-ROI · G-YEAR · **G-BAND 未達** |
| **3 系 MILP 参戦率**                          |     ✅ | **PG-8**       | G-PR                             |
| **守備 MILP decouple**                        |     ✅ | **PG-7**       | G-CORR                           |
| L3 WF 再学習                                  |      △ | 後回し         | —                                |

---

## 5. リスク · フォールバック

| リスク                      | 対策                                                                                 |
| --------------------------- | ------------------------------------------------------------------------------------ |
| G-ROI と G-PR が両立しない  | **想定内** — PG-3 で ROI 先行 · PG-8 で PR 是正。Tier **A** でゲートのみ部分採用も可 |
| 守備 decouple で G-ROI 崩れ | Tier **B** — 標準 + 集中のみ採用 · 守備は現行維持                                    |
| 3 系同時 Optuna が過学習    | Tier S/A 候補のみ PG-5 · Tier B/C は系別 Shadow 期間を evidence に記録               |
| PG-3 で 1 系のみ 100% 超    | Tier **C** — 単系パイロット検討可 · PG-4 で当該系のみ FPA012                         |
| 部分採用の合議が曖昧        | PG-6 起票に **Tier · 採用系 · 非採用系 · 未達ゴール · トレードオフ** を必須項目化    |

---

## 6. 再現

```bash
# FPA009 3 系ベースライン
uv run task analysis:stage1-deploy-remediation -- \
  --skip-focus-search \
  --oof-path artifacts/baseline_phase_t/u4_deploy_stage1_audit/oof_deploy_calibrated_v3_for_audit.csv \
  --remediation-config artifacts/monitoring/stage1_deploy_remediation/deploy_remediation_config.json \
  --review-id 20260614_u4_production_performance_audit_fpa009_deploy_v3_pre2026

# --- 予定 ---
# uv run task analysis:stage1-deploy-triple-preset-purchased-cache   # PG-1.5
# uv run task analysis:stage1-deploy-postpurchase-gate-optuna -- --trials 120  # PG-2〜3
# uv run task analysis:stage1-deploy-standard-redesign-optuna -- --trials 80 --scoring-mode hard --max-races 0
# uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit
# uv run task analysis:stage1-deploy-defensive-decouple-optuna       # PG-7
# uv run task analysis:stage1-deploy-defensive-decouple-full-window-eval  # PG-7 全窓
# uv run task analysis:fpa012-deploy-postpurchase-gates-audit        # PG-4
```

---

## 7. 変更履歴

| 日付       | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-14 | 初版 — 購入後 Optuna レーン                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| 2026-06-14 | **v2** — 採用ゴール G-ROI / G-PR / G-CORR 追加 · 3 系横断 · PG-7 必須化                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| 2026-06-14 | **v3** — §0.6 採用検討段階（Tier S/A/B/C）— **部分達成でも採用検討可**                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| 2026-06-14 | **v4** — §0.7 設計·性能すり合わせ · PG-8 追加 · レーン B を MILP 層に修正 · PG-3 完了反映                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 2026-06-15 | **v5** — G-PR 製品確定（利益最大 > 標準(堅実) > 別券種）· UI 表示名同期 · PG-8 旧目的クローズ                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| 2026-06-15 | **v5.1** — G-BAND 追加 · 指南書 10–30% 枠別サブ帯 · FPA012 ギャップ表                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-06-15 | **v5.2** — PG-3 v3 G-BAND 150 trial 完了（#65 Tier B · g_band_met 0/150）· 次手を MILP 参戦に固定                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| 2026-06-15 | **v5.3** — volume_v2 #15 全窓 + PG-3 #65 評価（G-PR ✅ · G-BAND ❌ · Tier B）· `volume_v2_best_full_window_with_gates.json`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| 2026-06-15 | **v5.4** — PG-3 volume_v2 再 Optuna 150 trial 完了（best **#89** Tier B · score **128.97** · **G-BAND 0/150** · **G-PR ✅** · 3 系 ROI **104% / 102% / 123%**）· 入力 baseline=no-gate（標準 **21.5%**）· 成果物 `stage1_deploy_postpurchase_gate_optuna_v3_gband_volume_v2.json` · PG-3 #65 同キャッシュ比: 標準 **9.4%→2.6%** · 利益最大 **22.0%→31.4%**（帯上限超）                                                                                                                                                                                                                                                                                                                   |
| 2026-06-15 | **v5.5** — PG-7 全窓評価完了（trial **#17** · 4961 レース）· 守備 vs 標準: 相関 **0.963→0.028** · 重複 **97%→2.1%** · 守備 PR **9.8%→11.5%**（帯 10–14% ✅）· ROI **100%→84.8%** · **G-CORR ✅** · **守備 G-BAND ✅** · **G-ROI ❌** · **Tier A** · **pg7_holds=true** · 成果物 `defensive_decouple_best_full_window.json` · キャッシュ `defensive_decouple_purchased_cache/` · task `analysis:stage1-deploy-defensive-decouple-full-window-eval`                                                                                                                                                                                                                                        |
| 2026-06-15 | **v5.6** — PG-7 守備ゲート回復 80 trial 完了（best **#64** · ROI **84.8%→96.9%** · PR **11.5%→7.7%** · **G-ROI ❌** · **G-BAND ❌**）· FPA013 組み合わせ監査完了（volume_v2 **#15** + PG-7 **#17** + PG-3 vol_v2 **#89** + 守備ゲート **#64**）· 3 系 ROI **104% / 102% / 97%** · **Tier B** · **G-PR ❌**（標準 PR 2.6% が過小）· **G-BAND ❌** · **G-CORR ❌**（守備 vs 集中 重複 60%）· 成果物 `pg7_defensive_gate_recovery.json` · `fpa013_combined_remediation_audit.json` · review `20260615_u4_production_performance_audit_fpa013_deploy_combined_remediation` · task `analysis:stage1-deploy-pg7-defensive-gate-recovery` · `analysis:fpa013-deploy-combined-remediation-audit` |
| 2026-06-15 | **v5.7** — PG-7 守備 MILP ROI 回復 Optuna 起票（50 trial · warm-start **#17** · G-CORR 維持 · ROI ≥100% 志向）· volume_v2 + ゲート同時 Optuna 起票（50 trial · warm-start **#15** + identity gates · 標準 PR 帯 14–20% · G-PR · 3 系 ROI）· task `analysis:stage1-deploy-pg7-defensive-roi-recovery-optuna` · `analysis:stage1-deploy-volume-v2-gates-joint-optuna`                                                                                                                                                                                                                                                                                                                      |
| 2026-06-15 | **v5.8** — PG-7 ROI 回復 50 trial 完走（best **#49** score **176.3** · 500窓 ROI **170%** だが G-CORR ❌ · 全窓 ROI **95.5%** · **#17** 比 G-CORR/G-BAND 未達）· volume_v2+ゲート 50 trial 完走（best **#24** score **45.2** · 500窓 標準 PR **1.5%** · 全窓 標準 PR **14.3%**（帯内 ✅）· G-PR ✅ · G-BAND ❌ · 守備 ROI **84.8%**）· 成果物 `pg7_defensive_roi_recovery_optuna.json` · `volume_v2_gates_joint_optuna.json`                                                                                                                                                                                                                                                             |
| 2026-06-15 | **v5.15** — 探索レーン **exploration_lane_closed** · pilot 初回観測 round 1 **PASS** · 横断 doc 同期 — [`stage1_deploy_remediation_lane_closure_20260615.md`](../evidence/stage1_deploy_remediation_lane_closure_20260615.md) · [`doc_cross_sync_post_stage1_deploy_remediation_closure_20260615.md`](../evidence/doc_cross_sync_post_stage1_deploy_remediation_closure_20260615.md)                                                                                                                                                                                                                                                                                                     |
| 2026-06-15 | **v5.14** — PG-6 合議可決 · shadow pilot manifest export · PG-7 hard #45 全窓（ROI **84.6%** · G-CORR ✅ · #17 未改善）· task `analysis:export-stage1-deploy-shadow-pilot-config` · execution-backlog 同期                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 2026-06-15 | **v5.13** — PG-9 全窓 hard 80 trial 完走（best **#7** ROI **101.9%** · PR **12.9%** · 帯内 **5 件**）· FPA014 監査完了 · **Tier C** · PG-6 標準 pilot 候補更新 · **本番 TOML 自動反映禁止** 明記                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| 2026-06-15 | **v5.12** — PG-9 **hard scoring** 実装（`--scoring-mode hard` · 帯外 `-1e9` ペナルティ）· 全窓 80 trial Optuna 起動（`stage1_deploy_standard_redesign_fullwindow_hard/` · seed 42 · max-races 0）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| 2026-06-15 | **v5.11** — PG-9 Optuna 実装 (`stage1_deploy_standard_redesign_optuna.py` · task `analysis:stage1-deploy-standard-redesign-optuna`)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2026-06-15 | **v5.10** — **PG-9 標準新設計**起票 · 目標 **ROI 101–105%** · 参戦最大化 · **G-PR 逆転可** · **券種自由**（`free_bet_types` · `all_adopt` 等）· `stage1_deploy_standard_redesign_goals.py` · PG-8 をクローズ扱い                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
