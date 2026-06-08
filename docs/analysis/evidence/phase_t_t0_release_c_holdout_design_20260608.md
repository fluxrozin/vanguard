# Phase T T0 — Release C Holdout Design (sealed_2026Q3)

- generated_at: **2026-06-08**
- T0 正本: [`phase_t_t0_eval_design_20260605.md`](./phase_t_t0_eval_design_20260605.md)
- R0 封印手順参考: [`phase_r_r0_new_holdout_seal_20260605.md`](./phase_r_r0_new_holdout_seal_20260605.md)

## 0. Verdict

| 項目                | 結果                             |
| ------------------- | -------------------------------- |
| **verdict**         | **holdout_design_ok_db_pending** |
| **proceed_to_seal** | **False**                        |
| **window_key**      | `sealed_2026Q3`                  |
| **期間**            | 2026-07-01 〜 2026-09-30         |

## 1. DB プローブ (2026 Q3)

- 出走行: **0**
- ユニークレース: **0**
- db_ready: **False**

## 2. 歴史 Q3 参考母数

| ラベル  | レース数 |
| ------- | -------: |
| 2023_Q3 |      864 |
| 2024_Q3 |      815 |
| 2025_Q3 |      888 |

- 中央値: **864** (min gate: 500)

## 3. 非重複確認

- Q1 重複: **0**
- Q2 重複: **0**
- Release B forward 重複: **0**
- eval 2023_2024: **0**
- eval 2024_2025: **0**
- non_overlap_ok: **True**

## 4. Release C 設計

- 目的: 正式リリース (T-G6)
- 採用ゲート: **T-G6**
- holdout 適応: **禁止**
- 最早リリース: **2026-10+**

## 5. Next

- Release C 採用判定は T-G6 のみ（新 holdout · ROI/月別/DSR/PBO/破産）。
- sealed_2026Q2 は Phase T fit/tuning 禁止（R5-final post-close audit 専用）。
- DB 到着前は設計固定のみ。母数 evidence 後に R0 同型で封印する。
- 2026 Q3 DB 未到着 — 歴史 Q3 中央値 864 レースを目安とする。

JSON 正本: `artifacts/monitoring/phase_t_t0_release_c_holdout_design_20260608.json`
