# Stage1 プリセット Pattern B ラインアップ再定義 — 計画 — 2026-06-25

Status: **active** — Phase 2 **closed (rejected)** · Phase 1 **Done（Tier B）**（2026-06-25）  
Related: [`stage1_preset_pattern_b_council_minutes_20260625.md`](../evidence/stage1_preset_pattern_b_council_minutes_20260625.md) · [`stage1_preset_pattern_b_council_entry_20260625.md`](../evidence/stage1_preset_pattern_b_council_entry_20260625.md) · [`stage1_preset_design_and_execution_layers_20260620.md`](stage1_preset_design_and_execution_layers_20260620.md)（closed）· [FPA005 性能監査](../../review/20260625_u4_plus_trial_presets_performance_audit_fpa005/review.md) · [4枠独立性 JSON](../../artifacts/monitoring/preset_four_independence_audit_20260625.json)

**本番 TOML 自動反映禁止** — manifest / Shadow / evidence のみ。合議・月次観測 PASS 後に UI 切替を検討する。

---

## 要点

- **この文書の目的**: 本番プリセットを **分散重視の3枠**（標準 · **機会最大** · 別券種）へ段階移行する手順と合格条件を定める。
- **読者が取る判断**: **Phase 1 から着手**する。Phase 2・3 は Phase 1 Done 後に合議で再開する。
- **いま関係あること**:
  - **標準** — 堅実 `steady_trial_v1` 採用済み · **固定正本**（本レーンで再探索しない）
  - **機会最大**（API `l4_participation`）— Phase 1 昇格候補 gate #79 · ROI **101.4%** ✅ · **PATB-1PR** 参加率引き上げ起票済み
  - **別券種** — 標準の部分集合 ❌ → Phase 2 で PG-7 系再監査
  - **利益最大** — 標準と Jaccard **54%** → Phase 3 で本番3枠から外す（API 後方互換）

---

## 0. Pattern B の定義

### 0.1 目標ラインアップ（本番3枠 · 最終形）

| UI 枠        | 役割（平易）                            | 参戦参考帯 | 独立性の役割              |
| ------------ | --------------------------------------- | ---------- | ------------------------- |
| **標準**     | 堅実な主軸 · 高 ROI · 少なめ参戦        | 6〜8%      | アンカー（固定）          |
| **機会最大** | もっとレースに入る · 他枠と被らない攻め | 10〜14%    | **独立第2軸**             |
| **別券種**   | 券種の組み合わせを変えて分散            | 10〜14%    | **独立第3軸**（再設計後） |

**API キー**: 機会最大 = `l4_participation`（変更なし）。旧 UI 表記「参戦(L4)」は **2026-06-26 廃止**。

**本番3枠から外す枠**: **利益最大** — 標準と買い方が強く被るため。`focus` API キーは Phase 3 まで後方互換で残す。

### 0.2 現状ギャップ（2026-06-25 監査）

| 枠       | 参戦率（実測） |       ROI | 独立性                       | Phase      |
| -------- | -------------: | --------: | ---------------------------- | ---------- |
| 標準     |       6.31% ✅ | 234.8% ✅ | —                            | **固定**   |
| 機会最大 |      11.27% ✅ | 101.4% ✅ | Jaccard vs 標準 **0.56%** ✅ | **1** Done |
| 別券種   |       1.61% ❌ | 304.1% ✅ | 100%⊂標準 ❌                 | **2**      |
| 利益最大 |       6.55% ❌ | 192.4% ✅ | Jaccard vs 標準 **54%** ❌   | **降格**   |

### 0.3 採用ゴール（指南書 · 製品正本）

| ゴール     | 意味                                | Pattern B での扱い                                                |
| ---------- | ----------------------------------- | ----------------------------------------------------------------- |
| **G-ROI**  | 各枠 ROI ≥ 100%                     | 全 Phase の必須 Done                                              |
| **G-BAND** | 参戦率が参考帯内                    | 参戦 · 別券種で重点確認                                           |
| **G-CORR** | 買い目重複 <40% · \|収益相関\| <0.4 | **3枠すべて**でペア合格                                           |
| **G-PR**   | 利益最大 > 標準 > 別券種（旧順位）  | **本レーンでは適用外** — 新順位は **参戦 > 標準 > 別券種** を目安 |

---

## 1. フェーズ構成

```mermaid
flowchart LR
  P0["PATB-0\n起票"] --> P1["Phase 1\n標準+参戦"]
  P1 --> P2["Phase 2\n別券種再設計"]
  P2 --> P3["Phase 3\nmanifest/UI切替"]
  P3 --> OBS["月次観測"]

  subgraph now["いま"]
    P0
    P1
  end
```

| Phase | 本番枠                   | 主作業                       | 開始条件      |
| ----- | ------------------------ | ---------------------------- | ------------- |
| **0** | （起票のみ）             | 合議 · 計画 · 独立性正本固定 | ✅ 2026-06-25 |
| **1** | 標準 ＋ 参戦（試験昇格） | 参戦 ROI ≥100% · 独立性維持  | PATB-0 可決   |
| **2** | ＋ 別券種（再設計）      | PG-7 系 · G-CORR 再達成      | Phase 1 Done  |
| **3** | Pattern B 本番3枠確定    | manifest · UI · 利益最大降格 | Phase 2 Done  |

---

## 2. ワークパッケージ

| ID           | 内容                                         | Phase | 状態                                                                                                                                                                |
| ------------ | -------------------------------------------- | ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **PATB-0**   | 合議起票 · 計画 · 独立性 JSON 固定           | 0     | ✅ **closed** — [entry](../evidence/stage1_preset_pattern_b_council_entry_20260625.md) · [minutes](../evidence/stage1_preset_pattern_b_council_minutes_20260625.md) |
| **PATB-1**   | 機会最大 ROI 改善探索                        | 1     | ✅ **closed** — [evidence](../evidence/stage1_patb1_l4_roi_improvement_20260625.md)                                                                                 |
| **PATB-2**   | 参戦 Phase 1 採用判定 · Shadow manifest 更新 | 1     | ✅ **closed** — [closure](../evidence/stage1_patb2_phase1_closure_20260625.md) · **Tier B**                                                                         |
| **PATB-1PR** | 機会最大 **参加率引き上げ**（ROI≥100% 維持） | 1+    | **実装済** — [entry](../evidence/stage1_patb1pr_l4_participation_uplift_entry_20260626.md) · WP-1/2 done · Optuna 実行待ち                                          |
| **PATB-3**   | 別券種 PG-7 再監査（堅実標準ベース固定）     | 2     | **executed** — [evidence](../evidence/stage1_patb3_defensive_pg7_reaudit_20260625.md) · Phase 2 **未達**（ROI 87%）                                                 |
| **PATB-3b**  | 堅実標準 G-CORR 差し替え + v2c プローブ      | 2     | **closed** — [evidence](../evidence/stage1_patb3b_steady_standard_pg7_20260625.md) · v3 は PATB-3 同等                                                              |
| **PATB-4**   | 別券種 Phase 2 採用判定                      | 2     | **closed** — [evidence](../evidence/stage1_patb4_phase2_adoption_20260627.md) · **rejected** (D1 ROI 87%)                                                           |
| **PATB-S2**  | 券種固定③ 設計変更 · Shadow 再探索           | 2+    | **closed (S2-R)** — [execution](../evidence/stage1_patb_s2_shadow_execution_20260628.md) · D3 再合議待ち                                                            |
| **PATB-5**   | 本番3枠 manifest / UI 切替 · 利益最大降格    | 3     | **deferred** — Phase 2 Done 未達                                                                                                                                    |
| **PATB-6**   | 月次独立性 ＋ trial 観測への統合             | 1+    | maintenance                                                                                                                                                         |

---

## 3. Phase 1 — 標準 ＋ 機会最大

### 3.1 スコープ

| 触る                                                                | 触らない                             |
| ------------------------------------------------------------------- | ------------------------------------ |
| `trial_presets.l4_participation` · gate7d hybrid · 参戦 MILP/ゲート | **標準**（`steady_trial_v1` 固定）   |
| Shadow manifest の **参戦** ブロック昇格準備                        | **別券種** · **利益最大** の本番正本 |
| 独立性再計測（4枠 → 2枠重点）                                       | 本番 TOML · `portfolio_prod_*.toml`  |

### 3.2 PATB-1 作業内容

1. **ベースライン固定** — 現行 hybrid 正本の再現（P3 観測コマンド）
2. **ROI ボトルネック分解** — 2025 / 2026 スライス · オッズ帯 · 月次
3. **改善探索** — gate7d trial · focus69 × gate7d21 hybrid の再 Optuna（**参戦スロットのみ**）
4. **独立性確認** — 標準との Jaccard **<5%** 維持

**再現コマンド（ベースライン）**

```bash
uv run task analysis:stage1-preset-p3-trial-observation -- --round 11
```

**独立性（4枠または2枠）**

- 正本: [`preset_four_independence_audit_20260625.json`](../../artifacts/monitoring/preset_four_independence_audit_20260625.json)
- 再計測: `collect_u4_plus_trial_audit_run` + `build_guide_comparison_statistics`（計画起票時 ad hoc 完走済み）

**参照正本（参戦）**

- manifest: `trial_presets.l4_participation`
- hybrid: `artifacts/monitoring/stage1_l4_focus69_gate7d21_hybrid_combo/`
- 監査: `analysis:stage1-l4-focus69-fpa015-gate38-combo-audit`

### 3.3 Phase 1 Done 条件（すべて必須）

| #   | 条件                                | 閾値                                         |
| --- | ----------------------------------- | -------------------------------------------- |
| D1  | 参戦 ROI（4961レース · 性能監査窓） | **≥ 100%**                                   |
| D2  | 参戦購入率                          | **10〜14%** 帯内                             |
| D3  | 参戦 vs 標準 買い目 Jaccard         | **< 5%**                                     |
| D4  | 参戦 vs 標準 収益相関 \|r\|         | **< 0.4**（算出可能な場合）                  |
| D5  | P3 trial 観測 1 ラウンド            | **再現 PASS**（参戦スライス）                |
| D6  | 標準メトリクス                      | **堅実起票時から ±2pp** 以内（ROI · 購入率） |

### 3.4 Phase 1 停止条件（いずれかでレーン中断 → 合議）

| #   | 条件                                           | 対応                                              |
| --- | ---------------------------------------------- | ------------------------------------------------- |
| S1  | 探索 80 trial 以上で ROI < 95% が改善しない    | ハイブリッド設計の抜本見直し                      |
| S2  | 独立性 Jaccard が **≥ 10%** に悪化             | ゲート緩和を巻き戻し · 設計レビュー               |
| S3  | 標準が Done 条件 D6 を外れる                   | **参戦側のみ**の変更か確認 · 標準ロールバック検討 |
| S4  | 2026 YTD スライスで参戦 ROI < 80% が改善しない | Phase 1 延期 · 別券種 Phase 2 を先に検討          |

### 3.5 Phase 1 出口（PATB-2）

| Tier  | 条件                  | 反映                                                                                                     |
| ----- | --------------------- | -------------------------------------------------------------------------------------------------------- |
| **—** | Done 未達             | Shadow 不変 · 参戦は trial のまま                                                                        |
| **C** | D1〜D4 のみ · D5 未達 | evidence のみ · manifest 触らない                                                                        |
| **B** | **Done 全充足**       | `trial_presets.l4_participation` を **本番候補**に昇格記載 · UI は `TRIAL_PRESET_API` 経由で試験公開継続 |
| **S** | 3枠横断 Tier S        | **本レーン範囲外**                                                                                       |

### 3.6 PATB-1PR — 機会最大 参加率引き上げ（2026-06-26 起票）

**起票正本**: [stage1_patb1pr_l4_participation_uplift_entry_20260626.md](../evidence/stage1_patb1pr_l4_participation_uplift_entry_20260626.md)

| 項目 | 内容                                                                                 |
| ---- | ------------------------------------------------------------------------------------ |
| 動機 | ゲートのみでは ROI≥100% の購入率上限 **~11.8%** — **12% 超** を stretch 目標に再探索 |
| WP-1 | PR-TUNE（11.79% / 100.2%）を Shadow **副候補**追記 — 正本 #79 維持                   |
| WP-2 | gate7d **参加率優先** Optuna（`scoring_mode=participation_first` · 80 trial）        |
| WP-3 | focus v7 MILP trial × gate **joint** スキャン                                        |
| Done | **P1** 購入率 >11.79% · **P2** ROI≥100% · **P3** Jaccard<5%（stretch: **P4** ≥12%）  |

Phase 2（別券種）と **並行可**。標準 · 本番 TOML は触らない。

---

## 4. Phase 2 — 別券種再設計

### 4.1 スコープ

| 固定                    | 探索                                       |
| ----------------------- | ------------------------------------------ |
| **標準**（堅実）        | **別券種** MILP · PG-7 decouple · 券種重み |
| Phase 1 確定の **参戦** | 購入後ゲート（G-CORR 達成後に調整）        |

### 4.2 PATB-3 作業内容

1. **堅実標準ベース**で PG-7 trial #17 相当を再監査（過去 G-CORR ✅ の再現可否）
2. **部分集合脱却** — 別券種 vs 標準 双方向 Jaccard **< 40%**
3. **参戦率** — **10〜14%** 帯へ（現状 1.6% からの引き上げ）

**参考コマンド**

```bash
uv run task analysis:stage1-deploy-pg7-defensive-roi-recovery-optuna
uv run task analysis:stage1-deploy-pg7-defensive-gate-recovery
```

### 4.3 Phase 2 Done 条件

| #   | 条件                                | 閾値                |
| --- | ----------------------------------- | ------------------- |
| D1  | 別券種 ROI                          | **≥ 100%**          |
| D2  | 別券種購入率                        | **10〜14%**         |
| D3  | 別券種 vs 標準 Jaccard              | **< 40%**（双方向） |
| D4  | 別券種 vs 参戦 Jaccard              | **< 40%**           |
| D5  | \|収益相関\|（標準 · 参戦とのペア） | **< 0.4**           |

### 4.4 Phase 2 停止条件

| #   | 条件                                                                                 |
| --- | ------------------------------------------------------------------------------------ |
| S1  | PG-7 再探索後も **100%⊂標準** が解消しない → 別券種③身分（券種固定）の設計変更を合議 |
| S2  | ROI ≥100% と G-CORR がトレードオフのみ → Tier A 限定採用を合議（文書化必須）         |

---

## 5. Phase 3 — 本番3枠切替

### 5.1 PATB-5 作業

| 項目     | 内容                                                                                                                  |
| -------- | --------------------------------------------------------------------------------------------------------------------- |
| manifest | `presets` を **standard · l4_participation · defensive** に再定義                                                     |
| 利益最大 | `presets` から削除または `tier: legacy` · API `focus` は残置                                                          |
| UI       | `PRO_RACE_TACTIC_UI_CHOICES` を **標準 / 機会最大 / 別券種** に · `PATTERN_B_PRO_RACE_TACTIC_UI_CHOICES` を本番正本に |
| spec     | `webui-guide.md` §9.4.5 同期                                                                                          |

### 5.2 Phase 3 Done 条件

| #   | 条件                                                      |
| --- | --------------------------------------------------------- |
| D1  | Phase 1・2 の Done すべて充足                             |
| D2  | 3枠ペアwise で G-CORR 合格                                |
| D3  | 合議可決 · `production_toml_auto_apply: false` 維持を確認 |
| D4  | 月次観測 1 ラウンド PASS                                  |

---

## 6. 利益最大（focus）の扱い

| 時期       | 扱い                                                                                     |
| ---------- | ---------------------------------------------------------------------------------------- |
| Phase 1〜2 | 本番 manifest に残す · **開発・監査のみ**                                                |
| Phase 3    | UI から外す · API 後方互換 · 履歴表示は `LEGACY_GAMBLE_LABEL` 等で維持                   |
| 既知課題   | remediation 経路バグ（6件問題）— Pattern B では本番必須修復としない · 必要なら別チケット |

---

## 7. 月次保守（PATB-6）

既存 Y1 バッチに **独立性再計測** を追加する（Phase 1 以降）。

| 順  | 項目              | 手順                                                                         |
| --- | ----------------- | ---------------------------------------------------------------------------- |
| 1   | preset trial 観測 | `uv run task analysis:stage1-preset-p3-trial-observation`                    |
| 2   | **独立性（3枠）** | `preset_four_independence_audit_YYYYMMDD.json` 更新                          |
| 3   | FPA 系監査        | `uv run task analysis:run-u4-plus-trial-presets-performance-audit`（必要時） |

---

## 8. 成果物一覧

| 成果物            | パス                                                                                                                                                                                                                                                                                                             |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 合議起票          | [`stage1_preset_pattern_b_council_entry_20260625.md`](../evidence/stage1_preset_pattern_b_council_entry_20260625.md)                                                                                                                                                                                             |
| 本計画            | 本ファイル                                                                                                                                                                                                                                                                                                       |
| 独立性正本        | [`preset_four_independence_audit_20260625.json`](../../artifacts/monitoring/preset_four_independence_audit_20260625.json)                                                                                                                                                                                        |
| Phase 1 evidence  | [`stage1_patb1_l4_roi_improvement_20260625.md`](../evidence/stage1_patb1_l4_roi_improvement_20260625.md) · [closure](../evidence/stage1_patb2_phase1_closure_20260625.md)                                                                                                                                        |
| Phase 2 evidence  | [`stage1_patb3_defensive_pg7_reaudit_20260625.md`](../evidence/stage1_patb3_defensive_pg7_reaudit_20260625.md) · [`stage1_patb4_phase2_adoption_20260627.md`](../evidence/stage1_patb4_phase2_adoption_20260627.md) · [`stage1_patb_s1s2_council_20260627.md`](../evidence/stage1_patb_s1s2_council_20260627.md) |
| PATB-S2 設計合議  | [`stage1_patb_s2_design_council_minutes_20260627.md`](../evidence/stage1_patb_s2_design_council_minutes_20260627.md) · manifest [`patb_s2_design_manifest.json`](../../artifacts/monitoring/stage1_patb_s2/patb_s2_design_manifest.json)                                                                         |
| FPA005 レーン完走 | [`stage1_fpa005_lane_a_closure_20260627.md`](../evidence/stage1_fpa005_lane_a_closure_20260627.md) · [`stage1_fpa005_lane_b_closure_20260627.md`](../evidence/stage1_fpa005_lane_b_closure_20260627.md) · [`stage1_fpa005_lane_c_closure_20260627.md`](../evidence/stage1_fpa005_lane_c_closure_20260627.md)     |
| 横断同期          | [`doc_cross_sync_post_fpa005_lanes_closure_20260627.md`](../evidence/doc_cross_sync_post_fpa005_lanes_closure_20260627.md)                                                                                                                                                                                       |

---

## 9. 変更履歴

| 日付       | 内容                                                                                                                                                                                                   |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 2026-06-25 | PATB-0 起票 · 標準堅実昇格後の Pattern B 計画として作成                                                                                                                                                |
| 2026-06-25 | PATB-2 完走 — Phase 1 Done Tier B — [closure](../evidence/stage1_patb2_phase1_closure_20260625.md)                                                                                                     |
| 2026-06-27 | Phase 2 **closed (rejected)** — [patb4](../evidence/stage1_patb4_phase2_adoption_20260627.md) · FPA005 lanes A/B/C 完走 · [doc sync](../evidence/doc_cross_sync_post_fpa005_lanes_closure_20260627.md) |
| 2026-06-27 | **PATB-S2** 設計合議 — S2-D1/D2 可決 — [minutes](../evidence/stage1_patb_s2_design_council_minutes_20260627.md)                                                                                        |
