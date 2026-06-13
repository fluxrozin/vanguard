# M-9 ETL follow-up 起票 — PiT 260 違反の分類と上流引き渡し（PR-P2-8 · 2026-06-12）

## 要点

- **目的**: [`pit_race_entry_stats_audit_20260612.md`](pit_race_entry_stats_audit_20260612.md) で検出した **260 件**の時点ずれを、Vanguard 側で **分類可能な形**に整え、**上流 ETL** への修正依頼を起票する。
- **結論**: Vanguard 側の監査経路は **PR-P2-8 で拡張済み**（違反種別集計 · task 化）。**データ修正本体は上流 ETL** が正本であり、Vanguard 単独では **P2-full 完走不可**。
- **次（2026-06-13 更新）**: **双方クローズ** — ETL 了承返信 · 合意書付録 A 記入済み — [`upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md`](upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md)。

## 1. 背景（平易）

競馬の「その馬が今まで何走したか」の数字は、**レース当日時点**の値でなければならない。  
未来の結果が混ざると、予測の学習が実際より良く見える（**未来混入**に近い状態）。

2026-06-12 の監査で、サンプル 1000 頭・8951 遷移のうち **260 件（約 2.9%）** が単調性ルールに反した。

## 2. 違反の分類（Vanguard 側 · 2026-06-12 起票）

| 種別       | 意味                         | 典型例      | 想定原因（上流）                                             |
| ---------- | ---------------------------- | ----------- | ------------------------------------------------------------ |
| `gap_gt_1` | 前走比で **+2 以上**ジャンプ | 37→39、7→11 | 中間走の `race_entry_stats` **欠落**、または累計定義の不一致 |
| `decrease` | 前走より **減少**            | 12→11       | 再計算・取消反映の順序ずれ、または重複行の上書き             |

初回監査の先頭 20 件は **`gap_gt_1` が多数**であった（[`pit_race_entry_stats_audit_20260612.md`](pit_race_entry_stats_audit_20260612.md) §違反パターン）。

## 3. Vanguard 側で完了した作業（PR-P2-8）

| 項目         | 内容                                                                                                           |
| ------------ | -------------------------------------------------------------------------------------------------------------- |
| 分類ロジック | `src/vanguard/analysis/pit_race_entry_stats_audit.py` — `classify_pit_transition` / `summarize_pit_violations` |
| 監査 CLI     | `scripts/audit_pit_race_entry_stats.py` — `--finish-scope jra`（既定）· `--seed` · `violation_summary`         |
| 定例コマンド | `uv run task analysis:audit-pit-race-entry-stats`（中央式 PASS · 総合式参考併記）                              |
| 単体テスト   | `tests/unit/analysis/test_pit_race_entry_stats_audit.py`                                                       |

### 再現・再監査

```bash
uv run task analysis:audit-pit-race-entry-stats
echo $?   # 0=違反なし · 2=違反あり · 1=DB/実行エラー
```

出力 JSON（git 外）: `artifacts/audit/pit_race_entry_stats_latest.json`

## 4. 上流 ETL への引き渡し（要対応 · Vanguard 外）

**単独配布用依頼書**: [`upstream_etl_pit_race_entry_stats_remediation_request_20260612.md`](upstream_etl_pit_race_entry_stats_remediation_request_20260612.md)（ETL 担当へ Markdown 1 ファイルで渡す）

| #   | 依頼内容                                                                           | 完了条件                                 |
| --- | ---------------------------------------------------------------------------------- | ---------------------------------------- |
| 1   | `race_entry_stats.horse_total_starts`（6 着以内合算）の **PiT 再計算方針**を文書化 | ETL 設計メモ or issue                    |
| 2   | 欠落走・取消走の **再取込**または **バックフィル**                                 | 対象馬の隣接走が +1 以内                 |
| 3   | 修正後、Vanguard 監査を **同一 sample_limit=1000** で再実行                        | `violation_count=0` または合議で許容阈値 |

**2026-06-13 上流回答**: 依頼 1–2 は **部分完了**（定義一致 · 2019 欠落 0）。依頼 4 · §7 条件 2 は **未達**（239 件 · seed 固定）。回答 — [`upstream_etl_pit_race_entry_stats_remediation_response_20260613.md`](upstream_etl_pit_race_entry_stats_remediation_response_20260613.md)。

**Vanguard の Layer1 guard では本件は検出不能**である（DB 上の累計値が「一貫して見える」ため）。

## 5. 定例監査（NAS scheduled · 設計）

| 項目   | 内容                                                                              |
| ------ | --------------------------------------------------------------------------------- |
| 頻度   | 月 1 回（ETL 修正完了後は週 1 回まで昇格可）                                      |
| 実行   | NAS 上 Docker · `.env` LAN DB · `uv run task analysis:audit-pit-race-entry-stats` |
| 失敗時 | 本 evidence 形式で MD 起票 · 違反サンプル 20 件を添付                             |
| 正本   | 本書 · [`p2_fix_plan_20260612.md`](../plans/p2_fix_plan_20260612.md) M-9          |

実装（cron / self-hosted runner）は **上流 ETL 修正確認後**に別 PR とする。

**2026-06-12 追記（PR-P2-9）**: NAS scheduled **実装済み** — [`.github/workflows/nas-scheduled.yml`](../../../.github/workflows/nas-scheduled.yml) · [`scripts/ci/nas_scheduled_run.sh`](../../../scripts/ci/nas_scheduled_run.sh) · `uv run task ci:nas-scheduled`。週次 cron（日曜 03:00 JST）+ `workflow_dispatch`。PiT 監査は `RUN_PIT_AUDIT=auto` で毎月第 1 週。

## 6. P2-full への位置づけ

| 観点                      | 状態                                                                |
| ------------------------- | ------------------------------------------------------------------- |
| PR-P2-8 Vanguard スコープ | ✅ 分類 · task · evidence 起票                                      |
| データ PiT 正しさ         | ✅ **双方クローズ**（ETL 了承 2026-06-13）                          |
| `p2_closure_report_*`     | ✅ [`p2_closure_report_20260613.md`](p2_closure_report_20260613.md) |

## 改訂履歴

| 日付       | 内容                                                                                                                                                               |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 2026-06-12 | PR-P2-8 起票 · 分類ロジック · 上流引き渡し表                                                                                                                       |
| 2026-06-12 | 上流依頼書（単独配布用）起票 · backlog / 09 §M リンク同期                                                                                                          |
| 2026-06-13 | ETL 了承返信 · 双方クローズ [`upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md`](upstream_etl_pit_race_entry_stats_etl_acknowledgment_20260613.md) |
