# Doctrine Integration Gate 2 層 B リハーサル — 2026-05-27

## 概要

Plan §4.7 / runbook §0.8.2 に基づき、Gate 2 前の **層 B（過去週 replay）** を P3 / P6 関連ストラタ（w06–w14 標準レンジ）で実行した。本証跡は Gate 正式判定（層 A）の **前提条件** であり、Gate 通過の **代替** ではない。

## 実行コマンド

```bash
bash scripts/run_doctrine_gate2_rehearsal.sh 20260527 early,gap,mid
```

## 規律遵守

| 項目                   | 結果                                                        |
| ---------------------- | ----------------------------------------------------------- |
| `progress.json` 非更新 | ✅ `--no-sync-run-meta` + variant ラベル `gate2_20260527_*` |
| 本番週次 JSON 非上書き | ✅ variant サフィックス分離                                 |
| 層 B / 層 A 分離       | ✅ 本ファイルは `*_rehearsal_*` 命名                        |

## 集計正本

`artifacts/portfolio_sim_shadow/gate2_rehearsal_20260527/gate2_rehearsal_20260527.json`

## Shadow TOML

| Phase | ファイル                                                                    |
| ----- | --------------------------------------------------------------------------- |
| P3    | `configs/portfolio/budget_profile_5000_180000_shadow_kl.toml`               |
| P6    | `configs/portfolio/budget_profile_5000_180000_shadow_race_type_filter.toml` |
| prod  | `configs/portfolio/budget_profile_5000_180000.toml`（⅛ Kelly）              |

## ストラタ別結果

### 早期（w06〜w08）— PASS

| 週  | prod n_bets | P3 n_bets (Δ) | P6 n_bets | P3 Cell C- 削減 | P6 skip races | 判定 |
| --- | ----------- | ------------- | --------- | --------------- | ------------- | ---- |
| w06 | 36          | 32 (−4)       | 36        | 6→0             | 0             | PASS |
| w07 | 95          | 88 (−7)       | 95        | 8→0             | 0             | PASS |
| w08 | 73          | 69 (−4)       | 73        | 6→0             | 0             | PASS |

**確認**: P3 `kl_filter_enabled=true` で Cell C-（SPURIOUS）相当の n_bets 減が観測されること。

### 中期（w10〜w13）— PASS（P3 Shadow 4 週 / P6 Phase 2 Shadow 4 週）

| 週  | prod n_bets | P3 n_bets (Δ) | P6 n_bets | P3 Cell C- 削減 | P6 skip races | 判定 |
| --- | ----------- | ------------- | --------- | --------------- | ------------- | ---- |
| w10 | 62          | 57 (−5)       | 62        | 6→0             | 0             | PASS |
| w11 | 75          | 75 (0)        | 75        | 0               | 0             | PASS |
| w12 | 91          | 84 (−7)       | 91        | 7→0             | 0             | PASS |
| w13 | 77          | 75 (−2)       | 77        | 3→0             | 0             | PASS |

**P3 中期4週合計**: prod 305 → P3 291（−14 件）。`p3_mid4_shadow.pass: true`

**P6 中期4週合計**: prod 305 → P6 305（Δ0）。`p6_mid4_shadow.pass: true`（4週合計 n_bets ≥ 150 を満たす）

**P6 所見**: w06–w14 の予測 CSV に障害・地方（`race_type=SKIP`）レースが含まれず、`race_type_skip` NO_BET は 0 件。filter 配線は動作するが **本レンジでは効果未観測**（Gate 2 正式条件 §3.2.1 の SKIP filter 効果確認は forward または SKIP 含有週で再評価）。

### gap（w09 / w14）— PASS

| 週  | prod n_bets | P3 n_bets (Δ) | P6 n_bets | 判定 |
| --- | ----------- | ------------- | --------- | ---- |
| w09 | 74          | 65 (−9)       | 74        | PASS |
| w14 | 53          | 51 (−2)       | 53        | PASS |

## 全体判定

| ストラタ | 状態     |
| -------- | -------- |
| early    | PASS     |
| gap      | PASS     |
| mid      | PASS     |
| P3 mid4  | PASS     |
| P6 mid4  | PASS     |
| **合計** | **PASS** |

## 未了（層 A / Gate 2 正式）

- [x] P3: 計算時間制約（層 B）— w10 audit 比 1.02× — [supplement](./doctrine_integration_gate2_p3_layer_b_supplement_20260527.md)
- [x] P3: Cell B+ ROI 層 B 集計（参考）— 同上
- [ ] P3: Cell A- 事後不的中検証・Zone 別 Brier/ECE（層 A / OOF）
- [ ] P6: SKIP 含有週での filter 効果確認
- [ ] forward 連続週での Gate 2 合議判定（§3.2）

## 関連成果物

| 成果物               | パス                                                                    |
| -------------------- | ----------------------------------------------------------------------- |
| リハーサルスクリプト | `scripts/run_doctrine_gate2_rehearsal.py` / `.sh`                       |
| P3 Shadow evidence   | [P3_shadow_4w](./doctrine_integration_P3_shadow_4w_20260527.md)         |
| P6 Shadow evidence   | [P6_phase2_shadow](./doctrine_integration_P6_phase2_shadow_20260527.md) |
