# M-9 監査式合意 — 内部索引（2026-06-13）

## 要点

- **ETL 配布正本**: [`upstream_etl_pit_race_entry_stats_audit_formula_agreement_20260613.md`](upstream_etl_pit_race_entry_stats_audit_formula_agreement_20260613.md) **v1.1**
- **22 件 follow-up**: [`upstream_etl_pit_race_entry_stats_22_followup_20260613.md`](upstream_etl_pit_race_entry_stats_22_followup_20260613.md)
- **改訂後 PASS**: [`pit_race_entry_stats_reaudit_pass_20260613.md`](pit_race_entry_stats_reaudit_pass_20260613.md)
- **M-9 データ PiT**: ✅ **PASS**（2026-06-13）

## 合意サマリ

| 項目      | 内容                                                         |
| --------- | ------------------------------------------------------------ |
| PASS 正本 | `horse_finish_jra` + `exception_cd IN ('0','4','5','6','7')` |
| 22 件     | 偽陽性（中止・失格中間走）— データ修正不要                   |
| 再監査    | seed 固定 · **violation_count = 0**                          |

## 改訂履歴

| 日付       | 内容                                           |
| ---------- | ---------------------------------------------- |
| 2026-06-13 | 初版 — 内部索引                                |
| 2026-06-13 | 22 件 follow-up · exception_cd 改訂 · M-9 PASS |
