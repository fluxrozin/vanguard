# Phase T proxy NG 月 L1 診断

- generated_at: `2026-06-08T16:00:34.470291+00:00`
- candidate: **`t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c`** · policy: **`top2_per_race`**
- proxy 窓: **`proxy_gap_2024H1`** (2024-03-01 .. 2024-07-19)

## 0. 要点

proxy holdout で **doctrine BT 月別 NG** となった月について、**L1 指標だけ**を月次分解した。
preset チューニングや holdout 適応は行わない。

## 1. NG vs PASS サマリ

| 項目                 | NG 月                             | PASS 月                |
| -------------------- | --------------------------------- | ---------------------- |
| 対象月               | ['2024-04', '2024-05', '2024-06'] | ['2024-03', '2024-07'] |
| 平均 ΔAUC vs 市場    | +0.0092                           | +0.0172                |
| top2 勝ち馬捕捉率    | 54.4%                             | 56.1%                  |
| underpriced sign_hit | 0.9990108803165182                | 1.0                    |
| M ルール全 PASS 月数 | 0                                 | 0                      |

## 2. 月別 L1 と doctrine BT

| 月      | BT   | doctrine ROI |    ΔAUC |    ECE | top2 勝ち捕捉 | M全PASS |
| ------- | ---- | -----------: | ------: | -----: | ------------: | ------- |
| 2024-03 | PASS |       127.2% | +0.0071 | 0.0530 |         55.2% | False   |
| 2024-04 | NG   |         0.0% | +0.0096 | 0.0517 |         54.0% | False   |
| 2024-05 | NG   |         0.0% | +0.0075 | 0.0562 |         46.6% | False   |
| 2024-06 | NG   |        54.3% | +0.0105 | 0.0558 |         62.7% | False   |
| 2024-07 | PASS |       307.1% | +0.0274 | 0.0560 |         56.9% | False   |

## 3. 根因候補

- NG 月は市場比 ΔAUC が PASS 月より低い (L1 優位の月次ブレ)
- 2024-04: M4 (ECE) 未達 — 校正ドリフト疑い
- 2024-05: M4 (ECE) 未達 — 校正ドリフト疑い
- 2024-06: M4 (ECE) 未達 — 校正ドリフト疑い
- 2024-04/2024-05: doctrine BT ROI 0% — 実行層全滅または L1 選抜が全外れ (下振れ)

## 4. 次アクション (v2d 設計)

- **v2d_band_conditional_residual**: 人気帯別 residual ヘッド (4-6 / 7-9 / 10+) で NG 月の中穴帯 sign_hit を改善
- **v2d_show_top3_joint_target**: Core (複勝/ワイド) 整合のため show/top3 多タスクで top2 捕捉率を上げる
- **v2d_calibration_drift_guard**: proxy 月別 ECE 監視 + 月次再校正は holdout 禁止 · eval 窓 Platt 再 fit の ablation のみ

- v2d_band_conditional_residual を eval 窓 WF ablation で試験 (holdout 禁止)
- NG 月の popularity band 別 sign_hit を T5 ゲート P4 と併記
- proxy 窓 preset チューニングは行わない (過適合リスク)
- sealed_2026Q3 到着後に正式 T-G6 のみ採用判断

JSON 正本: `artifacts/monitoring/phase_t_t5_proxy_ng_month_l1_diagnostic_20260609.json`
