# PATB-1PR 機会最大 参加率引き上げ — 起票 — 2026-06-26

**親計画**: [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)  
**前提**: [PATB-1](./stage1_patb1_l4_roi_improvement_20260625.md) · [PATB-2 closure](./stage1_patb2_phase1_closure_20260625.md) · PR-TUNE プローブ（本起票 §2）  
**本番 TOML 自動反映**: **禁止**（継続）

## 要点

- **目的**: **機会最大**（API `l4_participation`）の **購入率を大きく引き上げ**つつ、**全体 ROI ≥ 100%** を維持する候補を Shadow で探索する。
- **現状**: focus69 × gate #79 で ROI **101.4%** · 購入率 **11.27%**。ゲートのみ緩和の上限は **11.79% / 100.2%**（PR-TUNE）。
- **本起票**: Phase 1 正本を壊さず、**参加率優先 Optuna** と **MILP 本体再探索** を **PATB-1PR** として起票する。

---

## 1. 背景 — フロンティア（2026-06-26 プローブ）

| 設定                       |     購入率 |   全体 ROI | n_bets | 備考                 |
| -------------------------- | ---------: | ---------: | -----: | -------------------- |
| 正本 gate #79              |     11.27% |     101.4% |    575 | PATB-1 昇格候補      |
| **PR-TUNE**                | **11.79%** | **100.2%** |    601 | 10月 halt→stake 0.25 |
| 10月 halt 完全解除         |     11.79% |      99.0% |    601 | **D1 未達**          |
| オッズ 5〜10 倍除外解除    |     14.86% |      90.4% |    763 | **D1 未達**          |
| ゲートなし（standard raw） |     15.74% |      86.4% |    807 | MILP 上限            |

**解釈**

- **ゲート調整のみ**では ROI≥100% の天井は **購入率 ~11.8%** 付近。
- **12% 超 · ROI≥100%** を狙うには **MILP 購入行の質改善**（focus trial 再探索）または **スコア設計変更付き gate7d 再 Optuna** が必要。
- 非 MILP（greedy + psych v2）は **標準との独立性リスク** — 本起票の **WP-4（任意）** に隔離。

**プローブ正本**

- `artifacts/monitoring/stage1_patb_opportunity_max_pr_tune/focus69_gate7d79_pr_tuned_hybrid_combo_audit.json`
- PATB-1 gate7d: `artifacts/monitoring/stage1_patb1_l4_gate7d_optuna/stage1_l4_postpurchase_gate_v7_optuna.json`（80 trial 全件再評価済み）

---

## 2. レーン定義

| 項目                       | 値                                                            |
| -------------------------- | ------------------------------------------------------------- |
| **Lane ID**                | **PATB-1PR**                                                  |
| **Phase**                  | Phase 1 **拡張**（Phase 2 別券種と並行可）                    |
| **対象スロット**           | `trial_presets.l4_participation` のみ                         |
| **固定**                   | **標準**（`steady_trial_v1`）· 本番 TOML · 本番 UI 3 枠       |
| **MILP 固定（WP-1 まで）** | standard #56 · defensive #17 · focus 母集団 = focus v7 Optuna |

---

## 3. ワークパッケージ

| WP       | 内容                                                                | 成果物                                | 依存              |
| -------- | ------------------------------------------------------------------- | ------------------------------------- | ----------------- |
| **WP-0** | 起票 · フロンティア固定                                             | 本文書                                | PATB-1 Done       |
| **WP-1** | PR-TUNE を **Shadow 副候補**として manifest 記載（正本 #79 は維持） | manifest 追記 · combo audit JSON      | WP-0              |
| **WP-2** | gate7d **参加率優先**再 Optuna（80 trial）                          | `stage1_patb1pr_l4_gate7d_pr_optuna/` | WP-0              |
| **WP-3** | standard v7 MILP trial スキャン + 最良 gate 組合せ hybrid 監査      | `stage1_patb1pr_focus_gate_joint/`    | WP-2 結果 or 並行 |
| **WP-4** | （任意）非 MILP アーキタイプ 1 本プローブ                           | evidence のみ                         | WP-2 **未達**時   |

### WP-1 — PR-TUNE Shadow 副候補

| 項目 | 値                                                                                                           |
| ---- | ------------------------------------------------------------------------------------------------------------ |
| 変更 | `gate_configs.standard`: halt_month_10=false · stake_scale_month_10=0.25（#79 他軸同一）                     |
| 期待 | 購入率 **+0.5pp** · ROI **~100%**                                                                            |
| 反映 | manifest `trial_presets.l4_participation.notes` / `promotion_candidates[]` — **正本 trial #79 は差替えない** |

### WP-2 — gate7d 参加率優先 Optuna

**スコア設計（新規 `scoring_mode=participation_first` 想定）**

| 成分             | 内容                                                                            |
| ---------------- | ------------------------------------------------------------------------------- |
| 主目的           | `standard.purchase_rate` 最大化                                                 |
| 硬制約ペナルティ | `standard.overall_recovery_rate_pct < 100` → 大ペナルティ（Trial 無効化に近い） |
| 副次             | ROI 105% 超のボーナスは **付けない**（参加率優先）                              |
| warm-start       | #79 params · PR-TUNE params · identity gate                                     |

**実行コマンド（初回 — 実装後）**

```bash
uv run task analysis:stage1-l4-postpurchase-gate-v7-optuna -- \
  --milp-input focus69_v7 \
  --output-root artifacts/monitoring/stage1_patb1pr_l4_gate7d_pr_optuna \
  --scoring-mode participation_first \
  --trials 80 \
  --seed 44
```

**実装タスク（コード）**

- `stage1_l4_postpurchase_gate_v7_goals.py`: `ScoringMode` に `participation_first` 追加
- `scripts/run_stage1_l4_postpurchase_gate_v7_optuna.py`: `--scoring-mode` choices 拡張
- 単体テスト: ROI 99% trial が PR 高くても score 負 · ROI 100.5% + PR 12% が ROI 110% + PR 9% より高 score

**hybrid 全窓監査（trial 選定後）**

```bash
# gate7d combo audit — 選定 trial を Gate7dComboConfig に指定して実行
uv run python scripts/run_stage1_l4_gate7d_combo_audit.py  # 要: variant 引数 or 新 script
```

### WP-3 — standard MILP x gate joint 探索

| 項目      | 値                                                                                                                                       |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| 目的      | ゲート前 raw 購入率 **15.7%** から、ゲート後 **12% 超 · ROI≥100%** の組合せを探す                                                        |
| 手順      | ① standard v7 Optuna JSON から top-N trial を **#3 / #79 gate** で standard 評価 ② PR 上位 × WP-2 最良 gate で grid ③ hybrid combo audit |
| 補足      | **l4_participation は standard スロットのみ使用** — focus trial 差し替えは購入率に無影響                                                 |
| MILP 正本 | `artifacts/monitoring/stage1_l4_standard_milp_v7/stage1_l4_standard_milp_v7_optuna.json`                                                 |
| 出力      | `artifacts/monitoring/stage1_patb1pr_focus_gate_joint/`                                                                                  |

**実行コマンド**

```bash
uv run task analysis:stage1-patb1pr-milp-gate-joint-scan
# 全 80 trial: --all-trials
```

**停止**: standard trial 80 本スキャン後も ROI≥100% かつ PR>#79 が 0 件 → WP-4 合議 or 目標購入率の見直し

### WP-4 — 非 MILP（任意 · 独立性要確認）

| 項目     | 値                                                                                   |
| -------- | ------------------------------------------------------------------------------------ |
| シード   | psych v2 + `deploy_remediation_config_psy_v2_participation.json` + **greedy** + gate |
| 合格     | D1 + D3（vs 標準 Jaccard <5%）同時 — **未達なら棄却**                                |
| スコープ | evidence のみ · manifest 不変                                                        |

**実行コマンド**

```bash
uv run task analysis:stage1-patb1pr-non-milp-probe
```

**出力**: `artifacts/monitoring/stage1_patb1pr_non_milp_probe/stage1_patb1pr_non_milp_probe.json`

---

## 4. Done 条件（PATB-1PR 採用）

Phase 1 D1〜D6 を **継承**。追加で次を満たす候補を **1 件以上**。

| #      | 条件                        | 閾値                       | 優先                            |
| ------ | --------------------------- | -------------------------- | ------------------------------- |
| **P1** | 購入率（standard ゲート後） | **> 11.79%**（PR-TUNE 超） | **必須**                        |
| **P2** | 全体 ROI                    | **≥ 100%**                 | **必須**                        |
| **P3** | vs 標準 Jaccard             | **< 5%**                   | **必須**                        |
| **P4** | 購入率                      | **≥ 12.0%**                | stretch（達成時 Tier 昇格検討） |
| **P5** | P3 trial 観測再現           | **PASS**                   | manifest 昇格前                 |

**採用 Tier**

| Tier  | 条件                            | 反映                                                 |
| ----- | ------------------------------- | ---------------------------------------------------- |
| **—** | P1 未達                         | evidence のみ                                        |
| **C** | P1〜P3 達成 · P5 未             | Shadow `promotion_candidates` 追記                   |
| **B** | P1〜P5 全達成 · P4 未           | 正本 #79 → 新候補 **差替え候補**として manifest 更新 |
| **A** | P4 達成（≥12% · ROI≥100% · D3） | 合議で Pattern B 参戦帯上限再評価                    |

---

## 5. 停止条件

| #   | 条件                      | 対応                                        |
| --- | ------------------------- | ------------------------------------------- |
| S1  | WP-2 80 trial で P1 未達  | WP-3 へ。WP-3 も未達なら **目標見直し**合議 |
| S2  | 独立性 Jaccard **≥ 10%**  | 候補棄却 · ゲート/MILP 巻き戻し             |
| S3  | 標準 D6 逸脱              | 参戦側変更の影響切り分け · 標準固定確認     |
| S4  | 2026 YTD ROI < 80% が悪化 | Tier C 止め · 観測継続                      |

---

## 6. 実行順序（推奨）

```mermaid
flowchart LR
  W0[WP-0 起票] --> W1[WP-1 PR-TUNE Shadow]
  W0 --> W2[WP-2 gate PR Optuna]
  W2 --> W3[WP-3 focus joint]
  W3 --> D{P1-P3?}
  D -->|Yes| W5[P3 観測]
  D -->|No| W4[WP-4 任意]
  W5 --> MAN[manifest 候補更新]
```

1. **WP-1** — 即日可（監査 JSON 済み）
2. **WP-2** — スコア実装 → Optuna 80 trial
3. **WP-3** — focus trial スキャン（キャッシュ `_work` 再利用）
4. **P3 round** — 候補 hybrid 再現
5. evidence 更新 · manifest 候補差替え判断

---

## 7. 触らないもの

- `portfolio_prod_*.toml` · 本番 UI 3 枠（PATB-5 まで）
- `trial_presets.steady` · 標準 Shadow BT 正本
- Phase 2 別券種（PATB-3/4）の正本 — **並行のみ**

---

## 8. 関連正本

| 用途              | パス                                                                               |
| ----------------- | ---------------------------------------------------------------------------------- |
| 機会最大 manifest | `artifacts/monitoring/stage1_deploy_remediation/stage1_preset_trial_manifest.json` |
| gate #79 hybrid   | `artifacts/monitoring/stage1_patb1_l4_focus69_gate7d79_hybrid_combo/`              |
| PR-TUNE audit     | `artifacts/monitoring/stage1_patb_opportunity_max_pr_tune/`                        |
| focus v7 Optuna   | `artifacts/monitoring/stage1_l4_focus_milp_v7/stage1_l4_focus_milp_v7_optuna.json` |
| スコア正本        | `src/vanguard/analysis/stage1_l4_postpurchase_gate_v7_goals.py`                    |

---

## 9. 次アクション

| #   | 作業                                                    | 担当 | 状態                                                                                      |
| --- | ------------------------------------------------------- | ---- | ----------------------------------------------------------------------------------------- |
| 1   | 本起票を Pattern B plan §2 に **PATB-1PR** としてリンク | AI   | **done**                                                                                  |
| 2   | WP-2 `participation_first` スコア実装                   | 開発 | **done**                                                                                  |
| 3   | WP-1 manifest 副候補追記                                | 開発 | **done**                                                                                  |
| 4   | WP-2 Optuna 実行                                        | 分析 | **done** — 80 trial · best **#3** PR **11.79%** ROI **100.17%**（PR-TUNE 同等 · P1 未達） |
| 5   | WP-3 standard joint スキャン                            | 分析 | **done** — top-15 · 32 行 · **P1 候補 0 件**                                              |
| 6   | WP-4 非 MILP greedy プローブ                            | 分析 | **done** — **P1/P3 未達 · 棄却**                                                          |

**Status**: **WP-4 完了 · PATB-1PR 棄却** — 非 MILP も P1/P3 未達 · **PR-TUNE 副候補維持**

### WP-4 結果サマリー (2026-06-26)

| 項目                     | 値                                                                                      |
| ------------------------ | --------------------------------------------------------------------------------------- |
| 出力                     | `artifacts/monitoring/stage1_patb1pr_non_milp_probe/stage1_patb1pr_non_milp_probe.json` |
| 構成                     | psych **v2** + `psy_v2_participation` remediation + **greedy** + gate **#3 / #79**      |
| raw 購入率（ゲート前）   | **14.67%**                                                                              |
| gate#3 ゲート後          | PR **10.66%** · ROI **100.64%**                                                         |
| gate#79 ゲート後         | PR **10.20%** · ROI **101.78%**                                                         |
| vs 堅実 Jaccard          | **54〜57%** — **P3 大幅未達**（閾値 5%）                                                |
| vs MILP 機会最大 Jaccard | **83〜86%** — 独立性なし                                                                |
| **P1+P2+P3 同時**        | **0 件**                                                                                |

**解釈**: greedy でもゲート後は MILP 経路と同程度の PR に収束。堅実・正本 MILP との買い目重複が大きく **WP-4 棄却**（evidence のみ · manifest 不変）。

### WP-3 結果サマリー (2026-06-26)

| 項目            | 値                                                                                              |
| --------------- | ----------------------------------------------------------------------------------------------- |
| 出力            | `artifacts/monitoring/stage1_patb1pr_focus_gate_joint/stage1_patb1pr_milp_gate_joint_scan.json` |
| スキャン        | standard v7 **top-15** x gate **#3 · #79** = **32 行**                                          |
| **P1+P2 同時**  | **0 件**                                                                                        |
| ROI≥100 最高 PR | **10.66%** (milp#79 · gate#3) — **PR-TUNE 11.79% を下回る**                                     |
| 高 PR 試行      | milp#27 gate#3 **14.96% / 73.9%** — 参加率は上がるが回収率不足                                  |

**解釈**: 標準 MILP 差し替え + 現行 gate では **11.79% 超えを再現できない**。正本 cache #56 + PR-TUNE gate が実質フロンティア付近。
