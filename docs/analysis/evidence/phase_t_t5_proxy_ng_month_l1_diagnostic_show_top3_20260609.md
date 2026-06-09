# Phase T proxy NG 月 L1 診断

- generated_at: `2026-06-08T23:42:49.814413+00:00`
- candidate: **`t5_ft_pure_ext_a_positive_residual_v2d_show_top3_top2_calibrated_v2c`** · policy: **`top2_per_race`**
- proxy 窓: **`proxy_gap_2024H1`** (2024-03-01 .. 2024-07-19)

## 0. 要点

proxy holdout で **doctrine BT 月別 NG** となった月について、**L1 指標だけ**を月次分解した。
preset チューニングや holdout 適応は行わない。

## 1. NG vs PASS サマリ

| 項目                 | NG 月       | PASS 月                                      |
| -------------------- | ----------- | -------------------------------------------- |
| 対象月               | ['2024-05'] | ['2024-03', '2024-04', '2024-06', '2024-07'] |
| 平均 ΔAUC vs 市場    | +0.0082     | +0.0136                                      |
| top2 勝ち馬捕捉率    | 46.6%       | 57.0%                                        |
| underpriced sign_hit | 1.0         | 1.0                                          |
| M ルール全 PASS 月数 | 0           | 0                                            |

## 2. 月別 L1 と doctrine BT

| 月      | BT   | doctrine ROI |    ΔAUC |    ECE | top2 勝ち捕捉 | M全PASS |
| ------- | ---- | -----------: | ------: | -----: | ------------: | ------- |
| 2024-03 | PASS |       132.9% | +0.0072 | 0.0544 |         54.9% | False   |
| 2024-04 | PASS |        96.9% | +0.0101 | 0.0530 |         53.7% | False   |
| 2024-05 | NG   |        46.8% | +0.0082 | 0.0568 |         46.6% | False   |
| 2024-06 | PASS |       156.0% | +0.0105 | 0.0568 |         62.4% | False   |
| 2024-07 | PASS |       257.3% | +0.0264 | 0.0573 |         56.9% | False   |

## 3. 根因候補

- NG 月は市場比 ΔAUC が PASS 月より低い (L1 優位の月次ブレ)
- NG 月は top2_per_race の勝ち馬捕捉率が PASS 月より低い
- 2024-05: M4 (ECE) 未達 — 校正ドリフト疑い

## 4. 次アクション (v2d 設計)

- **v2d_band_conditional_residual**: 人気帯別 residual ヘッド (4-6 / 7-9 / 10+) で NG 月の中穴帯 sign_hit を改善
- **v2d_show_top3_joint_target**: Core (複勝/ワイド) 整合のため show/top3 多タスクで top2 捕捉率を上げる
- **v2d_calibration_drift_guard**: proxy 月別 ECE 監視 + 月次再校正は holdout 禁止 · eval 窓 Platt 再 fit の ablation のみ

- v2d 能動 ablation は完了 — 新仮説が立つまで eval 窓 WF は保留
- proxy NG 月 (例: 2024-05) は sealed_2026Q3 正式 T-G6 まで採用根拠にしない
- sealed_2026Q3 DB 到着後に R0 同型で封印 → holdout pro_quint BT → T-G6
- 6 月 OOF 到着後に R5-final post-close audit（採用判断は変更しない）

JSON 正本: `artifacts/monitoring/phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.json`
