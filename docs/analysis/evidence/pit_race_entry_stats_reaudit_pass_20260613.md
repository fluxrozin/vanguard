# M-9 再監査 — 監査式改訂後 PASS（2026-06-13）

## 要点

- **上流 follow-up**: 22 件は **ETL 欠陥ではなく** `exception_cd = '0'` フィルタが狭すぎた **偽陽性**（中止 21 · 失格 1）。
- **改訂**: 監査対象を `exception_cd IN ('0','4','5','6','7')` に拡張 — 上流 DB VIEW と同趣旨。
- **Vanguard 再監査**: seed=0.20260613 · 中央式 **violation_count = 0** ✅（ETL 報告と一致）。
- **M-9 データ PiT**: **PASS**（行欠落解消 · 監査式合意 · 条件 B 達成）。

## 1. 参照

| 文書            | 内容                                                                                                                                             |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| 22 件 follow-up | [`upstream_etl_pit_race_entry_stats_22_followup_20260613.md`](upstream_etl_pit_race_entry_stats_22_followup_20260613.md)                         |
| 監査式合意      | [`upstream_etl_pit_race_entry_stats_audit_formula_agreement_20260613.md`](upstream_etl_pit_race_entry_stats_audit_formula_agreement_20260613.md) |
| 初回再監査      | [`pit_race_entry_stats_reaudit_20260613.md`](pit_race_entry_stats_reaudit_20260613.md)                                                           |

## 2. 改訂内容

| 項目         | 改訂前      | 改訂後                                                |
| ------------ | ----------- | ----------------------------------------------------- |
| exception_cd | `'0'` のみ  | **`IN ('0','4','5','6','7')`**                        |
| 根拠         | 依頼書 §3.2 | ETL follow-up §4 · `PIT_AUDIT_EXCEPTION_CODES`        |
| 実装         | —           | `src/vanguard/analysis/pit_race_entry_stats_audit.py` |

**ML 学習母集団**（`data_loader` の `exception_cd = '0'`）は **変更しない**。PiT 監査のみ CK 累計系列と整合させる。

## 3. 再監査結果（改訂後 · seed=0.20260613）

| 監査式        | 遷移数   | violation_count | exit     |
| ------------- | -------- | --------------- | -------- |
| 中央式 (jra)  | **9765** | **0**           | **0** ✅ |
| 参考 · 総合式 | 9765     | 236             | —        |

- コマンド: `uv run task analysis:audit-pit-race-entry-stats:etl-crosscheck`
- JSON: `artifacts/audit/pit_race_entry_stats_etl_crosscheck.json`

## 4. M-9 / P2-full

| 観点                  | 状態                                                                |
| --------------------- | ------------------------------------------------------------------- |
| stats 行欠落          | ✅                                                                  |
| 監査式合意            | ✅（改訂 v1.1 反映）                                                |
| 中央式 violation 0    | ✅ **2026-06-13 達成**                                              |
| PR-P2-8               | ✅ **データ PiT PASS**                                              |
| `p2_closure_report_*` | ✅ [`p2_closure_report_20260613.md`](p2_closure_report_20260613.md) |

## 改訂履歴

| 日付       | 内容                                   |
| ---------- | -------------------------------------- |
| 2026-06-13 | 監査式 exception_cd 改訂 · 再監査 PASS |
