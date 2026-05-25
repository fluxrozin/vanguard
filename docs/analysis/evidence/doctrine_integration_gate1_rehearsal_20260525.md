# Doctrine Integration Gate 1 層 B リハーサル — 2026-05-25

## 概要

Plan §4.7 / runbook §0.8 に基づき、Gate 1 前の **層 B（過去週 replay）** を 3 ストラタで実行した。本証跡は Gate 正式判定（層 A）の **前提条件** であり、Gate 通過の **代替** ではない。

## 実行コマンド

```bash
bash scripts/run_doctrine_gate1_rehearsal.sh 20260525 early,mid,late
```

## 規律遵守

| 項目                   | 結果                                                        |
| ---------------------- | ----------------------------------------------------------- |
| `progress.json` 非更新 | ✅ `--no-sync-run-meta` + variant ラベル分離                |
| 本番週次 JSON 非上書き | ✅ `rehearsal_20260525_prod` / `_shadow_kelly` サフィックス |
| 層 B / 層 A 分離       | ✅ 本ファイルは `*_rehearsal_*` 命名                        |

## 集計正本

`artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/gate1_rehearsal_20260525.json`

## ストラタ別結果

### 早期（w06〜w08）— PASS

| 週  | prod n_bets | zone_share (A/B/C) | auto_halt | shadow n_bets | 判定 |
| --- | ----------- | ------------------ | --------- | ------------- | ---- |
| w06 | 36          | 0.21 / 0.55 / 0.24 | active    | 36            | PASS |
| w07 | 95          | 0.22 / 0.65 / 0.12 | active    | 95            | PASS |
| w08 | 73          | 0.20 / 0.70 / 0.10 | active    | 73            | PASS |

**確認**: P2 `zone` 列・P13 `zone_share` スキーマが JSON/CSV に出力されること。

### 中期（w10〜w13）— PASS

| 週  | prod n_bets | zone_share (A/B/C) | auto_halt | shadow n_bets | 判定 |
| --- | ----------- | ------------------ | --------- | ------------- | ---- |
| w10 | 62          | 0.20 / 0.65 / 0.14 | active    | 62            | PASS |
| w11 | 75          | 0.30 / 0.70 / 0.00 | active    | 75            | PASS |
| w12 | 91          | 0.26 / 0.62 / 0.11 | **halt**  | 91            | PASS |
| w13 | 77          | 0.23 / 0.70 / 0.07 | **halt**  | 77            | PASS |

**確認**: P7 auto-halt precheck が w12/w13 で `halt` を返すこと（履歴累積）。P1 prod/shadow の `n_bets` 一致（fixed vs ¼ Kelly は同一候補セット）。

### 後期（w18〜w20）— PASS

| 週  | prod n_bets | zone_share (A/B/C) | auto_halt | shadow n_bets | 判定 |
| --- | ----------- | ------------------ | --------- | ------------- | ---- |
| w18 | 74          | 0.19 / 0.65 / 0.17 | **halt**  | 74            | PASS |
| w19 | 159         | 0.63 / 0.36 / 0.01 | **warn**  | 159           | PASS |
| w20 | 72          | 0.20 / 0.63 / 0.17 | active    | 72            | PASS |

**確認**: 直近レジームで Zone 配分が変動すること（w19 は Zone A 偏重）。P7 `warn` / `halt` / `active` の 3 状態が観測されること。

## 全体判定

| ストラタ | 状態     |
| -------- | -------- |
| early    | PASS     |
| mid      | PASS     |
| late     | PASS     |
| **合計** | **PASS** |

## 未了（層 A / Gate 1 正式）

- [ ] forward 連続 4 週（W1 起算後）での P1 採用ゲート
- [ ] P13 `doctrine_alignment` 本番週次 2 週連続出力
- [ ] P4 Soft Optuna 完了と Baseline ±2% 確認
- [ ] Plan §10 #1 / #2 合議

## 関連成果物

| 成果物               | パス                                                                  |
| -------------------- | --------------------------------------------------------------------- |
| リハーサルスクリプト | `scripts/run_doctrine_gate1_rehearsal.py` / `.sh`                     |
| prod TOML            | `configs/portfolio/budget_profile_5000_180000.toml`                   |
| shadow TOML          | `configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml` |
