# 戦術プリセット v3 — O2 フォロー完走 (M6)

- generated_at: `2026-06-04`
- 対象: O2 monitoring **M6** (v2 baseline 再 BT) · O3 任意項目 3
- 正本 artifact:
  - v2 rerun: `artifacts/monitoring/preset_backtest_milp_v2_baseline_rerun_20260604.json`
  - v2 historical: `artifacts/monitoring/preset_backtest_milp_v2_baseline_20260530.json`
  - v3 BT: `artifacts/monitoring/preset_backtest_milp.json` (本フォローで再生成)
  - drift: `artifacts/monitoring/tactic_preset_v3_o2_drift.json`

## 1. 目的

Post-O2 / O3 合議後に残っていた **H2 historical parity (M6)** を、**同一パイプライン・同期 artifact** で解消する。2026-05-29 の historical baseline と 2026-06-03 Post-O2 時点の v3 artifact の比較は **パイプライン drift** が混在していた。

## 2. 実施内容

| 手順               | CLI                                                                                              | 結果                                       |
| ------------------ | ------------------------------------------------------------------------------------------------ | ------------------------------------------ |
| v2 baseline 再 BT  | `uv run task analysis:build-tactic-preset-v2-baseline`                                           | 4 preset 出力 (`aggressive` = gamble 実体) |
| v3 全 preset 再 BT | `uv run task analysis:build-preset-backtest-milp`                                                | 5 preset 同期更新                          |
| drift 再評価       | `uv run task analysis:build-tactic-preset-v3-o2-followup -- --skip-v2-rerun --skip-gamble-rerun` | **H2 PASS**                                |

一括実行用: `uv run task analysis:build-tactic-preset-v3-o2-followup -- --refresh-v3-backtest`

## 3. v2 baseline 再 BT サマリ (rerun)

| preset                | n_bets |   roi | hit_rate | selector |
| --------------------- | -----: | ----: | -------: | -------- |
| standard              |   1778 | 0.815 |    0.051 | milp     |
| conservative          |   6237 | 0.879 |    0.149 | greedy   |
| diversified           |   9999 | 0.806 |    0.097 | greedy   |
| aggressive (= gamble) |   4261 | 0.887 |    0.102 | milp     |

historical (20260530) との差は **pipeline_wide** が主因であることは O2-b / Post-O2 pipeline 調査どおり。本フォロー以降の H2 対照は **rerun baseline** を正本とする。

## 4. drift 再評価 (同期 artifact)

### 4.1 cross_preset (v2 rerun vs v3 同期)

| 対照                | n_bets Δ | roi Δ | 判定     |
| ------------------- | -------: | ----: | -------- |
| standard            |       0% |     0 | **一致** |
| conservative        |       0% |     0 | **一致** |
| diversified         |       0% |     0 | **一致** |
| aggressive → gamble |       0% |     0 | **一致** |

### 4.2 H2

| チェック                                                | 判定                        |
| ------------------------------------------------------- | --------------------------- |
| h2_historical_parity (v2 rerun aggressive vs v3 gamble) | **PASS**                    |
| h2_rerun_vs_v2_parity                                   | **PASS**                    |
| gamble_rerun_reproducible                               | **PASS**                    |
| gate_o2_g2_note                                         | `H2 historical parity PASS` |

## 5. monitoring クローズ

| ID  | 項目                                      | 状態                                       |
| --- | ----------------------------------------- | ------------------------------------------ |
| M6  | H2 historical parity · v2 baseline 再生成 | **完走**                                   |
| M5  | S63-03 pipeline drift                     | **monitoring 継続** (historical 分母のみ)  |
| M2  | 券種 HHI                                  | Post-O2 **waiver 採用済** · コード変更なし |

## 6. 凍結 (変更なし → 2026-06-08 部分更新)

- ~~本番 flag ON / TP-O5~~ → **TP-O5 完了（AUD-12 · 2026-06-08）**
- 層 C / prod TOML 差替 — **凍結継続**
- ~~staging 観察 1〜2 週~~ → **Operator 本番試用 GO** — [`tactic_preset_v3_operator_prod_activation_20260608.md`](./tactic_preset_v3_operator_prod_activation_20260608.md) · 初回 staging: [`tactic_preset_v3_staging_observation_20260604.md`](./tactic_preset_v3_staging_observation_20260604.md)

## 7. 注意 (Post-O2 artifact との差)

2026-06-03 Post-O2 時点の `preset_backtest_milp.json` (例: gamble n_bets=2934) は **本フォロー前の古い BT 結果**であった。現行 HEAD で再 BT すると gamble **4261** となり、v2 rerun aggressive と一致する。**Post-O2 Gate evidence の数値は歴史記録として維持**し、以降の drift / H2 は rerun 正本を使う。

## 8. 改訂履歴

| 日付       | 内容                                                                                                                  |
| ---------- | --------------------------------------------------------------------------------------------------------------------- |
| 2026-06-04 | 初版 — M6 完走 · H2 historical PASS · CLI/task 追加                                                                   |
| 2026-06-04 | ドキュメント全同期 — `results-history` §6.34 · `execution-backlog` AUD-25 · checklist TP-O2F · `strategy-and-roadmap` |
