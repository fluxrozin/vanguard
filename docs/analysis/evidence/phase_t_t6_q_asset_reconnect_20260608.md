# Phase T T6 — 正式 Q 資産再接続 BT (Release C)

- generated_at: `2026-06-08T14:07:23.715976+00:00`
- run_mode: **`full`**
- bt_status: **`HOLDOUT_OOF_PENDING`**
- plan: [`v38_phase_t_strong_l1_rebuild.md`](../../history/plans/phase-remediation/v38_phase_t_strong_l1_rebuild.md)

## 0. Verdict

| 項目                    | 結果                                                         |
| ----------------------- | ------------------------------------------------------------ |
| **T-G6**                | **PENDING**                                                  |
| **proceed (Release C)** | **False**                                                    |
| **candidate**           | `t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c` |

**要点**: T-G6 は **sealed_2026Q3 holdout のみ** 有効。eval 窓 ROI は採用根拠にしない。

## 1. T6-B → T6 引き継ぎ

| 項目         | 値                                                               |
| ------------ | ---------------------------------------------------------------- |
| T6-B verdict | **t6_b_handoff_closed**                                          |
| promoted     | **`t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c`** |

## 2. sealed holdout カバレッジ

| 項目                | 値                  |
| ------------------- | ------------------- |
| window              | **`sealed_2026Q3`** |
| レース数            | **0**               |
| 期間                | None 〜 None        |
| holdout OOF pending | **True**            |

## 3. T-G6

- verdict: **PENDING**
- proceed: **False**
- 標準 holdout ROI: **None%**
- DSR: **None** · PBO: **None**

| チェック                | 結果 |
| ----------------------- | ---- |
| 標準 holdout ROI ≥ 100% | None |
| 月別 ROI ≥ 90%          | None |
| 標準破産なし            | None |
| DSR ≥ 0.80              | None |
| PBO ≤ 0.50              | None |

### 月別 (標準 preset · holdout)

| 月  | ROI | 判定 |
| --- | --: | ---- |
| —   |   — | —    |

## 4. eval 参考 · G-Q4 構造

- eval BT: `artifacts/monitoring/phase_t_t6_pro_quint_bt_eval_promoted_20260608.json` · ROI **121.3%** (参考のみ)
- G-Q4 (eval): **PASS**
- DSR (eval 窓): **1.0**

## 5. holdout BT

- `— (pending)`

## 6. 注意

- L1=t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c · calibrated_score を pro_quint pred_proba に使用。
- Q3/Q4/Q5 + pro_quint 5 preset を再接続 (本番 TOML/flag 変更なし)。
- holdout=sealed_2026Q3 のみ T-G6 判定対象。eval 窓は採用根拠にしない。
- sealed_2026Q2 は Phase T fit/tuning 禁止。
- 2026 Q3 holdout OOF 未到着 (races=0) — T-G6 判定保留。DB 到着後に sealed 封印 → holdout BT を再実行。
- eval 参考 (標準 preset 合算 ROI): 121.3% — T-G6 には使用しない。

JSON 正本: `artifacts/monitoring/phase_t_t6_q_asset_reconnect_20260608.json`
