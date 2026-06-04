# jvstable `race_entry_stats` 監査チェックリスト (m-D3 外部)

**日付**: 2026-06-04  
**Vanguard 側**: `data_loader._SQL_ENTRY_STATS` は `re.data_division = '7'` のみ。§11.5 `feature-selection-protocol.md` を参照。

## jvstable リポジトリで確認すること

| #   | 確認項目                                     | 期待                                                   |
| --- | -------------------------------------------- | ------------------------------------------------------ |
| 1   | CK レコードの INSERT/UPDATE タイミング       | 出走時点スナップショット。成績確定後の統計上書きがない |
| 2   | `race_entries.data_division` の monotonic 性 | 確定後に `7` が `2` に戻らない                         |
| 3   | `loaders/stats.py`（または同等 ETL）         | 未来レース日付の統計が過去行に混入しない               |
| 4   | `race_entry_stats` の UPSERT キー            | レース×馬で一意。確定後の再計算が学習結合に漏れない    |

## 完了条件

- 上記 4 項目を jvstable コードで確認し、結果を本ファイル末尾に追記する。
- Vanguard 側の追加コード変更は不要（確認のみ）である。

## ステータス

- **未実施**（別リポジトリ作業）。Vanguard 本リポジトリの残タスクからは除外する。
