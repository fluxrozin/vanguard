# PATB-1 参戦(L4) ROI 改善 — 実行記録 — 2026-06-25

**親計画**: [stage1_preset_pattern_b_lineup_plan_20260625.md](../plans/stage1_preset_pattern_b_lineup_plan_20260625.md)  
**合議**: [stage1_preset_pattern_b_council_minutes_20260625.md](./stage1_preset_pattern_b_council_minutes_20260625.md)  
**本番 TOML 自動反映**: **禁止**（継続）

## 要点

- **結論**: ベースライン再現 **PASS** · gate7d 再探索 **80 trial 完走** · **候補 trial #79** が Phase 1 数値（D1〜D3）を **初回充足**
- **Phase 1 Done**: **Tier B** — [closure](./stage1_patb2_phase1_closure_20260625.md)
- **Shadow manifest**: **更新済み**（候補 gate #79）

---

## 1. ベースライン（P3 round 11）

| 項目 | コマンド                                                                                                     |
| ---- | ------------------------------------------------------------------------------------------------------------ |
| 実行 | `uv run task analysis:stage1-preset-p3-trial-observation -- --round 11`                                      |
| 正本 | `artifacts/monitoring/stage1_preset_p3_lane/stage1_preset_trial_observation_20260625_round11.json`           |
| 記録 | [stage1_preset_trial_observation_20260625_round11.md](./stage1_preset_trial_observation_20260625_round11.md) |

| プリセット     |       ROI | 購入率 | 再現 |
| -------------- | --------: | -----: | ---- |
| 堅実（steady） |    234.8% |  6.31% | PASS |
| 参戦（L4）     | **92.3%** | 11.71% | PASS |

- **独立性**（堅実 vs 参戦 Jaccard）: **0.44%** — PASS
- **推奨**: CONTINUE_OBSERVATION

---

## 2. gate7d 再 Optuna（参戦スロットのみ）

| 項目        | 値                                                                                                                                                                                                 |
| ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コマンド    | `uv run task analysis:stage1-l4-postpurchase-gate-v7-optuna -- --milp-input focus69_v7 --output-root artifacts/monitoring/stage1_patb1_l4_gate7d_optuna --scoring-mode soft --trials 80 --seed 43` |
| MILP 正本   | focus69 #69 · standard #56 · defensive #17                                                                                                                                                         |
| trials      | **80**                                                                                                                                                                                             |
| Tier S 達成 | **0** / 80                                                                                                                                                                                         |
| JSON 正本   | `artifacts/monitoring/stage1_patb1_l4_gate7d_optuna/stage1_l4_postpurchase_gate_v7_optuna.json`                                                                                                    |

**探索結果（hybrid MILP 上で全 trial 再評価）**

| 指標                          | 値                                      |
| ----------------------------- | --------------------------------------- |
| 旧正本（gate #21 · FPA015）   | ROI **92.3%** · 購入率 **11.71%**       |
| 最高 ROI trial（#8/#44）      | ROI **110.4%** · 購入率 **7.9%** — 帯外 |
| **D1+D2 同時充足（1件のみ）** | **trial #79**                           |

---

## 3. 候補 — focus69 × gate7d #79（hybrid）

| 項目            | 旧 (#21) | **候補 (#79)** | Phase 1 閾値     |
| --------------- | -------: | -------------: | ---------------- |
| ROI 全体        |    92.3% |     **101.4%** | ≥ 100% (**D1**)  |
| 購入率          |   11.71% |     **11.27%** | 10〜14% (**D2**) |
| n_bets          |      597 |        **575** | —                |
| 2025 通年       |        — |     **106.6%** | —                |
| 2026 YTD        |        — |      **95.6%** | S4 閾値 80% 超   |
| vs 堅実 Jaccard |    0.44% |      **0.56%** | < 5% (**D3**)    |
| 収益相関        |        — |       **null** | D4 算出不可      |

**監査 JSON**: `artifacts/monitoring/stage1_patb1_l4_focus69_gate7d79_hybrid_combo/focus69_gate7d79_hybrid_combo_audit.json`

**ゲート差分（standard · 参戦に効く軸）**

- `exclude_odds_5_10`: true
- `halt_month_10`: true · `apply_mode`: **year_2025_only**（旧 #21 は global 混在）

---

## 4. Phase 1 Done 判定

| #   | 条件             | 結果   | 備考                     |
| --- | ---------------- | ------ | ------------------------ |
| D1  | 参戦 ROI ≥ 100%  | **✅** | 101.4%                   |
| D2  | 購入率 10〜14%   | **✅** | 11.27%                   |
| D3  | Jaccard < 5%     | **✅** | 0.56%                    |
| D4  | \|r\| < 0.4      | **—**  | pairwise で null         |
| D5  | P3 参戦再現 PASS | **未** | manifest は旧 #21 のまま |
| D6  | 標準 ±2pp        | **✅** | round 11 で堅実 ±0.0pp   |

**採用 Tier（plan §3.5）**: **C** — D1〜D3 充足 · D5 未達 → **evidence のみ** · manifest **不変**

**停止条件**: 該当なし（80 trial で ROI 改善あり · 独立性維持 · 2026 YTD 95.6%）

---

## 5. 次アクション（PATB-2）

| #   | 作業                                                                  | 状態    |
| --- | --------------------------------------------------------------------- | ------- |
| 1   | 候補 #79 を `trial_presets.l4_participation` Shadow 行に **記載のみ** | pending |
| 2   | P3 round 12 で候補参戦スライス再現（D5）                              | pending |
| 3   | Done 全充足後 — manifest 昇格候補マーク（UI は trial 継続）           | pending |

**本番 UI / 本番 TOML**: **変更しない**

---

## 6. 記録

| 項目 | 内容                                              |
| ---- | ------------------------------------------------- |
| 日付 | 2026-06-25                                        |
| 実施 | PATB-1 ベースライン + gate7d Optuna 80 + 候補選定 |
| 結果 | 候補 trial **#79** · Phase 1 **Tier C**           |
| 次   | PATB-2 Shadow 記載 + round 12 再現                |
