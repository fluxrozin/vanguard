# Stage1 L4 Phase 2 — MILP 再設計 · ゲート仕上げ — 計画 — 2026-06-15

Status: **active** — 合議起票 [`stage1_l4_phase2_milp_council_entry_20260615.md`](../evidence/stage1_l4_phase2_milp_council_entry_20260615.md) · 可決 [`stage1_l4_phase2_milp_council_minutes_20260615.md`](../evidence/stage1_l4_phase2_milp_council_minutes_20260615.md)  
Related: [`stage1_l4_capability_rebuild_plan_20260615.md`](stage1_l4_capability_rebuild_plan_20260615.md) · [`stage1_deploy_remediation_next_plan_20260614.md`](stage1_deploy_remediation_next_plan_20260614.md)

**本番 TOML 自動反映禁止** — shadow pilot 現行ラインアップは **維持** しつつ L4 執行層を再探索する。

---

## 要点

- **目的**: Phase 0/1 で固定した **2025 通年赤字** を、執行層（L5 MILP · L6 購入後ゲート）から再設計する。
- **Phase 1 結論**: 校正 · Decision 単独では **2025 +3pt 未達** — MILP 再監査が主レバーである。
- **是正レーンとの差**: PG-1〜9 は **固定 v3 OOF** 前提。L4 Phase 2 は **2025 通年 hard** と **Q3 耐性** を採用ゲートに昇格する。

---

## 0. Phase 1 → Phase 2 引き継ぎ

| 入力                 | 値 · 意味                                                                     |
| -------------------- | ----------------------------------------------------------------------------- |
| FPA009 2025 通年 ROI | 標準 **83.1%** · 利益最大 **86.0%** · 別券種 **77.0%**                        |
| Phase 0 主因         | 標準: 単勝 470 点 · 5.0〜10 帯 — 利益最大: Q3 **55.4%** · 10〜20 帯           |
| Phase 1 校正         | 枠別 isotonic は ECE 改善余地あり · **EV1.25+ 2025 ROI 単独では 100% 超不可** |
| Phase 1 Decision     | v0_2 ROC-AUC 参考値あり · **MILP 未配線** — Phase 2 で候補入力化              |
| shadow pilot         | **L4 FPA015 Tier B** — PG-L4-6 合議可決 · PG-6 shadow **置換**                |
| WF 再学習            | `l4_wf_shift_rescore_audit` — **MILP レーンと並行**（ブロッカーにしない）     |

---

## 1. 採用ゴール（Phase 2 出口 · §0.6 Tier 継承）

| ID         | ゴール                                     | Phase 2 扱い                                           |
| ---------- | ------------------------------------------ | ------------------------------------------------------ |
| **G-ROI**  | 全窓回収 ≥ **100%**                        | hard（4961 窓）                                        |
| **G-YEAR** | 2025 通年 ≥ **100%**                       | **hard 昇格**（是正レーンでは PG-9 Tier C の未達理由） |
| **G-BAND** | 2025 通年 **101–105%**（標準 PG-9 型のみ） | 標準 PG-L4-1 の帯制約                                  |
| **G-CORR** | 別券種 vs 標準 \|I02\| < **0.4**           | PG-L4-3 維持必須                                       |
| **G-PR**   | 利益最大 > 標準 > 別券種                   | **hard 外** — PG-9 型どおり逆転可                      |

**Tier 判定**: 是正計画 §0.6 を継承 — **G-YEAR hard 未達は Tier C 上限** · 部分達成でも evidence + 合議で pilot 継続可。

---

## 2. ワークパッケージ

```mermaid
flowchart LR
  P1[PG-L4-1 標準]
  P2[PG-L4-2 利益最大]
  P3[PG-L4-3 別券種]
  G[PG-L4-4 ゲート]
  F[FPA015+ 監査]
  P1 --> G
  P2 --> G
  P3 --> G
  G --> F
```

### PG-L4-1 — 標準(堅実) MILP 再設計（PG-9 型 · G-YEAR hard）

| 列            | 内容                                                                                         |
| ------------- | -------------------------------------------------------------------------------------------- |
| 問題          | FPA009 2025 **83.1%** · 単勝 · 5.0〜10 帯赤字 — PG-9 #7 は全窓 **101.9%** だが **G-YEAR ❌** |
| warm-start    | PG-9 fullwindow hard **trial #7** · `standard_redesign_optuna.json`                          |
| 探索          | `scoring_mode=hard` + **2025 通年 ROI 下限** ペナルティ · 券種自由維持                       |
| 目的関数      | `max_expected_profit` / バランス · **min_drawdown 固定禁止**                                 |
| 禁止          | 利益最大 · 別券種 MILP の同時変更 · 本番 TOML 自動反映                                       |
| Done          | 全窓 ROI ≥100% **かつ** 2025 通年 ≥ **FPA009 比非劣化**（理想 +3pt）· Tier 判定 JSON         |
| 成果物 prefix | `stage1_l4_standard_milp_redesign_*`                                                         |

### PG-L4-2 — 利益最大 MILP 再設計（Q3 耐性 · v5+ 同型禁止）

| 列            | 内容                                                                          |
| ------------- | ----------------------------------------------------------------------------- |
| 問題          | 2025 通年 **86.0%** · **Q3 55.4%** — gamble 参戦多めがレジーム悪化時に脆弱    |
| warm-start    | joint focus ゲート **trial #24** · FPA013b 正本                               |
| 探索          | **別 study** — 目的に **2025-Q3 ROI 下限** · 年次スライス重み                 |
| Decision      | v0_2 スコアを MILP 入力候補列として A/B（Phase 1 H8 延長）                    |
| 禁止          | FPA006〜008 同型 **joint ROI 最大化 focus Optuna v5+** · MILP 前 ticket_gates |
| Done          | 全窓 ≥100% · 2025 通年非劣化 · Q3 ≥ **80%** 下限（調整可 · evidence 記録）    |
| 成果物 prefix | `stage1_l4_focus_milp_redesign_*`                                             |

### PG-L4-3 — 別券種 MILP ROI 回復（G-CORR 維持）

| 列            | 内容                                                                     |
| ------------- | ------------------------------------------------------------------------ |
| 問題          | FPA009 2025 **77.0%** · PG-7 #17 は G-CORR ✅ · ROI **84.8%**            |
| warm-start    | PG-7 decouple **trial #17** · `defensive_decouple_best_full_window.json` |
| 探索          | 相関 **< 0.4** 維持 · ROI **≥100%** 志向 · 参戦 **5–12%** 帯             |
| 禁止          | 標準ワイド除外の丸コピー · 標準 MILP 同時変更                            |
| Done          | \|corr\| < 0.4 · overlap < 40% · 2025 通年改善 · Tier 表                 |
| 成果物 prefix | `stage1_l4_defensive_milp_redesign_*`                                    |

### PG-L4-4 — 購入後ゲート仕上げ（MILP **後** · 3 系分離）

| 列     | 内容                                                               |
| ------ | ------------------------------------------------------------------ |
| 前提   | PG-L4-1〜3 の **Tier 最高候補** を固定 MILP としてキャッシュ再生成 |
| 探索   | 系別 Optuna（PG-3 v3 派生）— **joint ゲート study 禁止**           |
| 禁止   | MILP 前 ticket_gates · 3 系同時 1 study                            |
| Done   | FPA012 型 3 系監査 · §0.6 Tier · 相関 §11                          |
| 成果物 | `stage1_l4_postpurchase_gates_*`                                   |

### PG-L4-5 — FPA015+ 再監査

| 列   | 内容                                                      |
| ---- | --------------------------------------------------------- |
| 入力 | PG-L4-4 完了後の 3 系 purchased cache                     |
| 固定 | v3 OOF（WF 完了前は現行）· 監査窓 4961                    |
| Done | review_id 起票 · shadow pilot manifest 更新案（合議別途） |

---

## 3. 並行トラック（ブロッカーにしない）

| トラック  | 内容                                              | 起票条件                   |
| --------- | ------------------------------------------------- | -------------------------- |
| **L4-WF** | `l4_wf_shift_rescore_audit` — 16 fold · 70 列整合 | Phase 1 合議済 · 工数 ~45h |
| **L4-L3** | H1–H5 単列 ablation · H9 別券種教師               | inventory 済 · WF 後が理想 |

MILP Phase 2 は **現行 v3 OOF** で先行完走可 — WF 完了後に **PG-L4-5 再実行** で差し替え。

---

## 4. 制約（継承 · 追加なし）

| 項目                       | 内容                                 |
| -------------------------- | ------------------------------------ |
| 監査窓                     | 4961 レース · 2025-01-01〜2026-06-07 |
| 本番 TOML                  | 自動反映 **禁止**                    |
| MILP focus Optuna v5+ 同型 | **禁止**                             |
| ticket_gates MILP 前       | **禁止**                             |
| exploration_lane_closed    | **上書きしない**                     |

---

## 5. Phase 2 Done 条件

| ID    | 成果物                                           | Done                                                                      |
| ----- | ------------------------------------------------ | ------------------------------------------------------------------------- |
| P2-0  | `stage1_l4_phase2_milp_council_entry_20260615`   | 合議起票                                                                  |
| P2-0b | `stage1_l4_phase2_milp_council_minutes_20260615` | **可決**                                                                  |
| P2-1  | PG-L4-1 JSON + Optuna study                      | **✅ 2026-06-15 80 trial 完走 · best #56**                                |
| P2-2  | PG-L4-2 JSON + study                             | **✅ v3 80 trial 完走 · hard 0/80** — Q3 ROI 不足 · Tier C                |
| P2-3  | PG-L4-3 JSON + study                             | **✅ v1 80 trial 完走 · hard 0/80** — G-CORR vs ROI トレードオフ · Tier C |
| P2-4  | PG-L4-4 + FPA015 監査                            | **✅ ゲート Optuna 完走**                                                 |
| P2-5  | FPA015 Tier B 確定 · **本番 remediation 反映**   | **✅ PG-L4-6 合議可決** · `deploy_remediation_config.json` 更新済み       |
| P2-6  | shadow / 観測ベースライン L4 へ切替              | **✅ manifest 上書き** · round 4 は L4 ベースラインで継続                 |

---

## 6. 再現（Phase 2 着手前ベースライン）

```bash
uv run task analysis:stage1-l4-phase0-preset-failure-dissection
uv run task analysis:stage1-l4-phase1-capability
uv run task analysis:fpa014-deploy-pg9-standard-redesign-audit
uv run task analysis:fpa013-deploy-combined-remediation-audit -- --gate-source joint --joint-gates-trial 24
```

### PG-L4-1（標準 MILP · G-YEAR hard）

```bash
uv run task analysis:stage1-l4-standard-milp-optuna
# スモーク: --trials 2 --max-races 500
# 本番: --trials 80 --max-races 0 --scoring-mode hard
```

### PG-L4-2（利益最大 MILP · Q3 耐性）

```bash
uv run task analysis:stage1-l4-focus-milp-optuna
# スモーク: --trials 2 --max-races 500
# 本番: --trials 80 --max-races 0 --scoring-mode hard
```

### PG-L4-3（別券種 MILP · G-CORR 維持）

```bash
uv run task analysis:stage1-l4-defensive-milp-optuna
# スモーク: --trials 2 --max-races 500
# 本番: --trials 80 --max-races 0 --scoring-mode hard
```

### PG-L4-4（購入後ゲート · 系別 · L4 MILP キャッシュ）

```bash
uv run task analysis:stage1-l4-milp-purchased-cache
uv run task analysis:stage1-l4-postpurchase-gate-optuna -- --trials 80 --preset all
# 単系: --preset standard|focus|defensive
# スモーク: --trials 2 --preset standard
```

### PG-L4-5（FPA015+ 3 系組み合わせ監査）

```bash
uv run task analysis:stage1-l4-fpa015-audit
# JSON のみ: --skip-audit
```

---

## 7. 変更履歴

| 日付       | 内容                        |
| ---------- | --------------------------- |
| 2026-06-15 | Phase 2 計画起票 · 合議可決 |
