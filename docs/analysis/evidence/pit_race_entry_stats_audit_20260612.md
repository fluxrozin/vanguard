# race_entry_stats PiT 監査結果（M-9 · 2026-06-12）

## 要点

- **目的**: 外部 ETL 由来の `race_entry_stats.horse_total_starts` が、走行日(`race_date`)の昇順で **非減少**かつ **隣接走の差が +1 以内**かをサンプル検査する。
- **結論**: 監査スクリプトは正常完走したが、**260 件の違反**を検出した。P1 の M-9（監査経路の整備）は完了。データ品質は **ETL 側フォロー**とする。
- **正本スクリプト**: `scripts/audit_pit_race_entry_stats.py`

## 実行条件

| 項目             | 値                                                                            |
| ---------------- | ----------------------------------------------------------------------------- |
| 実行日時 (UTC)   | 2026-06-12T07:47:32                                                           |
| DB               | `jvstable_db` @ LAN PostgreSQL                                                |
| `--sample-limit` | 1000 頭                                                                       |
| 出力 JSON        | `artifacts/audit/pit_race_entry_stats_20260612.json`（ローカル生成 · git 外） |

## 結果サマリ

| 指標             | 値                       |
| ---------------- | ------------------------ |
| 検査頭数         | 1000                     |
| 隣接走遷移数     | 8951                     |
| 違反件数         | **260**                  |
| 違反率（遷移比） | 約 2.9%                  |
| `passed`         | **false**（exit code 2） |

## 違反パターン（先頭 20 件の傾向）

- 典型: 前走 `prev_starts` から **+2 以上**ジャンプ（例: 37→39、7→11）。
- 少数: 非減少違反（`current < prev`）も混在。
- 解釈: **当該馬の中間走が `race_entry_stats` に欠落**している、または **ETL の累計定義が PiT 単調性と不一致**の可能性が高い。Vanguard 側 guard では検出不能な **上流データ品質**課題。

## 再現コマンド

```bash
uv run python scripts/audit_pit_race_entry_stats.py \
  --sample-limit 1000 \
  --output artifacts/audit/pit_race_entry_stats_20260612.json
echo $?   # 0=違反なし · 2=違反あり
```

## P1 / 09 への位置づけ

| 観点                       | 判定                                             |
| -------------------------- | ------------------------------------------------ |
| M-9 実装（監査スクリプト） | ✅ 完了（PR #15）                                |
| M-9 定例実行（本監査）     | ✅ 完了（本 evidence）                           |
| データ PiT 正しさ          | ⚠️ **未達** — ETL 調査・再計算は P2 以降フォロー |

**PR-P2-8 追記**: 違反分類 · 定例 task · [`pit_etl_remediation_entry_20260612.md`](pit_etl_remediation_entry_20260612.md) · 上流依頼 [`upstream_etl_pit_race_entry_stats_remediation_request_20260612.md`](upstream_etl_pit_race_entry_stats_remediation_request_20260612.md) — **上流 ETL 修正後の再監査**で完走。

## 改訂履歴

| 日付       | 内容                     |
| ---------- | ------------------------ |
| 2026-06-12 | 初回 1000 頭サンプル監査 |
