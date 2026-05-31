# OTP-E Sprint 2: w19-w21 IC バッチ + オークスサンプル (2026-06-01)

**正本**: [`otp_e_trajectory_sprint1_20260601.md`](otp_e_trajectory_sprint1_20260601.md) · 機械可読 JSON: `artifacts/monitoring/otp_e/trajectory_sprint2_ic_w19_w21.json`

## 設定

| 項目             | 値                                                                          |
| ---------------- | --------------------------------------------------------------------------- |
| サンプル週       | **2026w19**, **2026w20**, **2026w21**                                       |
| 予測正本         | `artifacts/monitoring/mvp_weekly/2026w{19,20,21}_predictions_meta_week.csv` |
| サンプル race_id | **202605240511**（2026-05-24 オークス・G1）                                 |
| τ                | 行ごと `applied_minutes_before`（オークスは全馬 **29**）                    |
| 結合             | `odds_win_history` 時系列一括取得 → LEFT JOIN                               |

## 再現コマンド

```bash
uv run task analysis:otp-e-trajectory-ic-w19-w21
uv run task analysis:otp-e-trajectory-probe -- 202605240511 --tau-minutes 29
```

中間 CSV（任意）: `artifacts/monitoring/otp_e/_sprint2_holdout_predictions.csv`

## プール結果 (3043 行・216 レース)

| 特徴               | 非 NaN 率 | Spearman IC vs `target_win` |
| ------------------ | --------- | --------------------------- |
| `odds_at_tau_now`  | 100%      | **-0.292**                  |
| `drift_60_30`      | 100%      | -0.108                      |
| `late_drift`       | 100%      | +0.075                      |
| `popularity_shift` | 0%        | —                           |

**解釈（研究メモ）**

- `odds_at_tau_now` の負 IC は「低オッズほど勝ち」方向と整合（市場効率の素朴相関）。
- `drift_60_30` / `late_drift` の符号は弱〜中程度。**採用ゲート未達**（Sprint 3 で ablation 継続）。
- `popularity_shift` は Sprint 2 特徴計算に**未配線**（Sprint 3 で `odds_win_history.popularity` **列あり**を確認・オークス 8046 行）。

## 週次 IC（安定性の目安）

| 週  | n_rows | `odds_at_tau_now` IC | `drift_60_30` IC | `late_drift` IC |
| --- | ------ | -------------------- | ---------------- | --------------- |
| w19 | 995    | -0.270               | -0.039           | +0.082          |
| w20 | 977    | -0.293               | -0.110           | +0.068          |
| w21 | 1071   | -0.309               | -0.170           | +0.073          |

3 週とも `odds_at_tau_now` は負で一貫。ドリフト系は週により振幅あり。

## サンプルレース: 202605240511（オークス）

| 項目                   | 値                                                    |
| ---------------------- | ----------------------------------------------------- |
| 着勝ち                 | **16 番**（`target_win=1`）                           |
| 予測 1 位 `pred_proba` | 10 番（0.246）・18 番（0.240）— 勝ち馬 16 番は 0.088  |
| τ                      | 29 分前（全馬）                                       |
| 軌道カバレッジ         | `odds_at_tau_now` / `drift_60_30` / `late_drift` 100% |

勝ち馬 16 番: `odds_at_tau_now=8.6`, `drift_60_30≈+0.037`, `late_drift≈-0.023`（発走近傍 2 点代用含む）。

## 既知の残差 R-τ-E1

**`late_drift`**: DB に発走 30 分以内 (`minutes_before<=30`) の告知が無い馬が多い。Sprint 2 では τ 截止後の**発走に最も近い 2 観測**で代用した（`odds_trajectory_features.py` フォールバック）。本番採用前に定義を ADR で固定すること。

## Sprint 3（完了）

→ [`otp_e_trajectory_sprint3_w19_w21_20260601.md`](otp_e_trajectory_sprint3_w19_w21_20260601.md) · `analysis:otp-e-trajectory-sprint3`

## 判定

**段階 4 本番配線: No-Go（継続 R&D）** — IC 単独では Stage1 への載せ判断に至らない。週次 w22 到達後も研究レーンで並行可能。
