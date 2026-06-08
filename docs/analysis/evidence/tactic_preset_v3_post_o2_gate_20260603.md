# 戦術プリセット v3 Post-O2 — Gate O2 再評価

> **後追い（2026-06-08）**: Operator 本番試用 GO — [`tactic_preset_v3_operator_prod_activation_20260608.md`](./tactic_preset_v3_operator_prod_activation_20260608.md)。本書の「本番 flag 凍結」は **Phase Q 正式 GO** の文脈である。

- generated_at: `2026-06-03`
- artifact: `artifacts/monitoring/tactic_preset_v3_post_o2_gate.json`
- CLI: `uv run task analysis:build-tactic-preset-v3-post-o2-gate`（構造再集計）/ `analysis:build-tactic-preset-v3-post-o2-gate-full`（BT 再実行込み）
- 前提: [`tactic_preset_v3_post_o2_consensus_20260603.md`](./tactic_preset_v3_post_o2_consensus_20260603.md)

## 1. 実行条件

| 項目        | 値                                                                   |
| ----------- | -------------------------------------------------------------------- |
| OOF 窓      | `2023_2024` · `2024_2025`                                            |
| params      | `artifacts/portfolio_opt/best_portfolio_config.toml`                 |
| v3 BT       | `artifacts/monitoring/preset_backtest_milp.json`（Post-O2 再 BT 済） |
| v2 baseline | `preset_backtest_milp_v2_baseline_20260530.json`（historical 参照）  |

## 2. §6.1 再評価

| 式               | pass    | 備考                                    |
| ---------------- | ------- | --------------------------------------- |
| O2（v2 継承）    | **3/6** | O2 時 2/6 から改善 · 主判定には使わない |
| **Post-O2 合議** | **6/6** | Gate 再評価の正本                       |

### Post-O2 構造（BET レース集約）

| 指標            |  保守 |  分散 |     積極 |  勝負 | 判定           |
| --------------- | ----: | ----: | -------: | ----: | -------------- |
| n_bet_races     |  2938 |  2011 | **3103** |  2452 | PASS           |
| mean_tickets    |  1.00 |  2.00 |     1.49 |  1.20 | PASS           |
| median_stake    |   700 |   800 |     1500 |  2200 | PASS           |
| HHI             |  1.00 |  1.00 |     0.76 |  0.93 | PASS（waiver） |
| distinct_horses |  2.00 |  3.37 |     2.08 |  1.47 | PASS           |
| hit_rate        | 0.161 | 0.126 |    0.150 | 0.104 | PASS           |

## 3. Gate O2 再判定

| #       | 項目              | 判定                   |
| ------- | ----------------- | ---------------------- |
| G1      | H1 参戦最大       | **PASS**               |
| G3-o2   | §6.1 v2 式 ≥4/6   | **FAIL**（3/6 · 参考） |
| G3-post | §6.1 Post-O2 ≥4/6 | **PASS**（6/6）        |
| G4      | AC 01–13          | **PASS**               |
| G6      | Post-O2 6/6 full  | **PASS**               |

**総合**: **`gate_o2_go_candidate`** — staging GO **候補**（本番 flag / TP-O5 / 層 C は **凍結継続**）

O2 時 `gate_o2_no_go_monitoring` からの変更点:

- Post-O2 §6.1 合議式 + 積極 Delta チューニングで構造 6/6
- H2 historical parity は **未解消**（monitoring · M6）

## 4. §6.3 サマリ（再 BT 後 · 積極）

| preset       | n_bets |   roi | hit_rate |
| ------------ | -----: | ----: | -------: |
| standard     |   1778 | 0.836 |    0.051 |
| conservative |   2938 | 0.838 |    0.161 |
| diversified  |   4022 | 0.767 |    0.126 |
| aggressive   |   4619 | 0.824 |    0.150 |
| gamble       |   2934 | 0.920 |    0.104 |

## 5. 凍結（変更なし）

- `VANGUARD_TACTIC_PROFILE_V2` 削除（TP-O5）
- 本番 flag ON
- 層 C `T_preset`（amendment 4.8）

**O3 合議（2026-06-03）**: **条件付き staging GO** 確定 — [`tactic_preset_v3_o3_council_minutes_20260603.md`](./tactic_preset_v3_o3_council_minutes_20260603.md) · `tactic-preset-v3-design-plan.md` 同期済。

## 6. monitoring 継続

- §6.1 O2 式 3/6（参考）
- H2 historical parity · v2 baseline 再生成（M6）
- S63-03 pipeline drift（M5）

## 7. 関連 artifact

| ファイル                                               | 用途                           |
| ------------------------------------------------------ | ------------------------------ |
| `tactic_preset_v3_post_o2_gate.json`                   | Gate 正本                      |
| `tactic_preset_v3_o2_structure.json`                   | §6.1 構造（O2+Post-O2 再集計） |
| `tactic_preset_v3_post_o2_pipeline_investigation.json` | drift 調査                     |
| `tactic_preset_v3_o2_drift.json`                       | H2 drift                       |
| `tactic_preset_v3_o2_ac_gates.json`                    | AC · §6.3                      |

## 8. 改訂履歴

| 日付       | 内容                                       |
| ---------- | ------------------------------------------ |
| 2026-06-03 | 初版 — Post-O2 完走 · Gate O2 go_candidate |
