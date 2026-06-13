# M-9 監査式合意 — 内部索引（2026-06-13）

## 要点

- **状態**: ✅ **双方クローズ**（Vanguard + ETL 了承 2026-06-13）
- **ETL 配布正本**: [`upstream_etl_pit_race_entry_stats_audit_formula_agreement_20260613.md`](upstream_etl_pit_race_entry_stats_audit_formula_agreement_20260613.md) **v1.1**（付録 A · ETL 記入済み）
- **Vanguard 状況報告**: [`upstream_etl_pit_race_entry_stats_vanguard_status_report_20260613.md`](upstream_etl_pit_race_entry_stats_vanguard_status_report_20260613.md)
- **ETL 了承返信**: [`upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md`](upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md)

## 合意サマリ

| 項目         | 内容                                                         |
| ------------ | ------------------------------------------------------------ |
| PASS 正本    | `horse_finish_jra` + `exception_cd IN ('0','4','5','6','7')` |
| 再監査       | seed 固定 · **violation_count = 0** · 双方同意               |
| ETL 再発防止 | `check-integrity` 日次（PiT · 行欠落）                       |

## 改訂履歴

| 日付       | 内容                            |
| ---------- | ------------------------------- |
| 2026-06-13 | 双方クローズ · ETL 了承返信取込 |
