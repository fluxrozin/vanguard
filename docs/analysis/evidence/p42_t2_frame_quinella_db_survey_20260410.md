# P4-2 T2-1: 枠連（第 8 券種）データ調査メモ

JRA 8 券種のうち **枠連**を API・`portfolio_simulator` に載せる前提で、`payouts` と既存ローダのギャップを整理する。

## 1. 現状（コードベース）

| 区分                         | 内容                                                                                                                                                                                                  |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| API `BetType`                | **8 種**（`frame_quinella` を含む）— `src/vanguard/models/prediction.py`。**枠連の候補・推奨は `portfolio_simulator` / API で接続済み**（T2-3 完了）。                                                |
| `data_loader.load_*_payouts` | `win` / `place` / `wide`、ペア型は `quinella`+`umaren`、`exacta`+`umatan`、3 連は `trio`+`sanrenpuku`、`trifecta`+`sanrentan`。枠連払戻は **`load_quinella_bracket_payouts`**（`quinella_bracket`）。 |
| 連系補助 CSV                 | `scripts/export_settlement_payouts_supplement.py` は `payouts` から**型名そのまま**出力する。`quinella_bracket` 行は**スキップ対象に入っていなければ** CSV に載る。                                   |

## 2. DB 実測（2026-04-10・LAN PostgreSQL）

実行環境: `uv run python` + `vanguard.db.connection.get_connection`。`statement_timeout=120s`。

### 2.1 `payout_type` 一覧（全件集計）

| payout_type        | 行数（`COUNT(*)`） | 備考                                                                        |
| ------------------ | -----------------: | --------------------------------------------------------------------------- |
| `exacta`           |              90941 | 馬単（既存ローダ `exacta` / `umatan`）                                      |
| `place`            |             272123 | 複勝                                                                        |
| `quinella`         |              90851 | 馬連（馬番ペア。サンプル `[4, 15]`）                                        |
| `quinella_bracket` |              90835 | **枠連相当**（枠番ペア。サンプル `[2, 8]`・`[1, 6]`）。馬連と**別型**で共存 |
| `trifecta`         |              75143 | 三連単                                                                      |
| `trio`             |              90880 | 三連複                                                                      |
| `wide`             |             271343 | ワイド                                                                      |
| `win`              |              90797 | 単勝                                                                        |

**合計型数**: **8**（JRA 8 券種の払戻と 1 対 1 対応しうる）。

### 2.2 枠連の DB キー（結論）

- **払戻テーブル上の正式キーは `payout_type = 'quinella_bracket'`** とする（データソースが JV-Data 系で一般的な命名）。
- `quinella`（馬連）との区別: 同一レースで両方行が存在し、**`horse_numbers` の意味が馬番 vs 枠番**で異なる（サンプルは §2.1 表のとおり）。

### 2.3 参照 SQL（再現用）

```sql
SELECT payout_type, COUNT(*) AS n
FROM payouts
GROUP BY payout_type
ORDER BY payout_type;

SELECT race_id, horse_numbers, payout_amount
FROM payouts
WHERE payout_type = 'quinella_bracket'
ORDER BY race_id
LIMIT 20;
```

部分一致 `%waku%` 等では**ヒットしない**（本 DB では英語スネークケースのみ）。

## 3. オッズ側（T2-2・データ同定・新週データ不要）

### 3.1 スキーマ正本（`docs_jvstable`）

- **`odds` テーブル**の `odds_type` に **`quinella_bracket`** が定義されている（枠連）。`horse_number_1` / `horse_number_2` には**枠番**が入る（馬連の馬番とは別。詳細は [`docs_jvstable/database/tables-odds.md`](../../../docs_jvstable/database/tables-odds.md) §1）。
- **`races.post_ticket_pools`（JSONB）**のキー **`quinella_bracket`** が枠連のプール合計に対応する（[`docs_jvstable/database/tables-races.md`](../../../docs_jvstable/database/tables-races.md) §post_ticket_pools）。
- 速報 O1（単複**枠**）に枠連が含まれる旨は [`docs_jvstable/operations/realtime.md`](../../../docs_jvstable/operations/realtime.md) §2（0B31 等）。

### 3.2 DB 実測（2026-04-10・`odds` 集計）

```sql
SELECT odds_type, COUNT(*) AS n FROM odds GROUP BY odds_type ORDER BY odds_type;
```

| odds_type              | 行数 `COUNT(*)` |
| ---------------------- | --------------: |
| `exacta`               |        15901488 |
| `place`                |         1282665 |
| `quinella`             |         8719412 |
| **`quinella_bracket`** |     **3013136** |
| `wide`                 |         8719412 |
| `win`                  |         1282673 |

**結論**: 枠連オッズは **`odds.odds_type = 'quinella_bracket'`** の行として**既に格納されている**。週次・オフライン多窓向けに **`load_quinella_bracket_odds`** 系で取得する（T2-3 完了）。`load_odds_snapshot` は引き続き単勝系スナップショット中心である。

### 3.3 `export_settlement_payouts_supplement.py`

- 既定でスキップするのは **`win` / `place` のみ**（`_filter_rows`）。**`quinella_bracket` は除外されない**ため、補助 CSV に**載る**。

## 4. 次タスク（`future-work-track.md` T2-2〜）

1. ~~**API・契約（T2-2）**~~: **`frame_quinella` 実装済み**（`BetType`・見送りコード・`bet-types.ts`・評価の `quinella_bracket`）。正本は `api-and-data-contract.md` §5.3。**T2-3**: `portfolio_simulator` 候補・`data_loader`。
2. ~~**ローダ（T2-3）**~~: **`load_quinella_bracket_odds`**・**`load_quinella_bracket_odds_for_prediction_dataframe`**（週次）・**`load_quinella_bracket_odds_for_prediction_csvs`**（オフライン `simulate_windows` 系）まで実装済み。`portfolio_simulator` 結合済み。校正バンドル（M3）への枠連専用列は任意（T2-5 残）。
3. ~~**決済（T2-5）**~~: **`load_quinella_bracket_payouts`**・単レース実験ヘルプの **`quinella_bracket` 明示**まで実装済み。**任意の残り**: M3 校正 (`build_m3_calibration_dataset`) への枠連列・週次 `train_all` 接続。

**追記（コード）**: `data_loader.load_quinella_bracket_odds`・`simulate_window(..., quinella_bracket_odds=...)` で **`odds.quinella_bracket` をポートフォリオ枠連候補に結合済み**。週次は **`load_quinella_bracket_odds_for_prediction_dataframe`**、オフライン多窓は **`load_quinella_bracket_odds_for_prediction_csvs`** → **`simulate_windows`**。

---

## 改訂履歴

| 日付       | 内容                                                                                          |
| ---------- | --------------------------------------------------------------------------------------------- |
| 2026-04-10 | 初版（コード棚卸し・SQL 固定）                                                                |
| 2026-04-10 | **DB 実測**: 8 `payout_type`、枠連を **`quinella_bracket`** と同定                            |
| 2026-04-10 | **§3 追加**: `odds.odds_type` 実測・`docs_jvstable` 参照・補助 CSV の skip 確認（新週不要）   |
| 2026-04-10 | **§4**: `load_quinella_bracket_payouts`・決済ヘルプ明示（T2-5 一部）                          |
| 2026-04-10 | **§4**: 予測 `race_date` 範囲ローダ・オフライン `simulate_windows` への枠連オッズ供給（T2-3） |
| 2026-04-11 | **§1・§3・§4**: 実装完了に合わせて「未接続／未実装」記述を除去。T2-5 決済を完了扱いに更新     |
