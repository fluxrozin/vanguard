# DB 発走前オッズ同梱列 — 列メタデータ（Phase A, 1 枚）

**目的**: [`layer1_predictions_db_columns_bundle_outline_20260424.md`](layer1_predictions_db_columns_bundle_outline_20260424.md) **§3.1** パイロット第 1 号の「同梱列」について、**ソース・SQL 断片観測箇所・列名**を 1 枚に固定する（**§4 (A)** 正本の補助）。実装正本の代替ではない。

## 1. 列定義

| 列名                         | 型           | 内容                                                                                                                                                                                       |
| ---------------------------- | ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `db_pre_race_odds`           | `float`      | 発走前の単勝風オッズ相当（スナップショット `snapshots.{key}` の正値）。`merge` 前の中間名は `odds_snapshot`（`load_pre_race_odds_snapshot_for_predictions` / `load_odds_snapshot` の列）。 |
| `db_minutes_before_snapshot` | nullable int | 発走までの分（`snapshot_minutes_before.{key}`）。中間名 `minutes_before_snapshot`。                                                                                                        |
| `db_odds_snapshot_key`       | str          | 使用した観測タグ。パイロット第 1 号は小文字 **`t6`** 系（TOML `db_pre_race_odds_snapshot_key` で正規化。実装: `decision_dataset._validate_snapshot_key`）。                                |

**結合キー**: `(race_id, horse_number)` 左結合。`decision_dataset.merge_db_pre_race_odds_snapshot_into_predictions`。

## 2. データソース

| 項目         | 正本                                                                                                                                                                                              |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 物理テーブル | `race_entries`                                                                                                                                                                                    |
| JSONB        | `race_entries.odds_anomaly`（`snapshots` / `snapshot_minutes_before`）                                                                                                                            |
| SQL テンプレ | `vanguard.analysis.data_loader` の `_SQL_ODDS_SNAPSHOT_FROM_ANOMALY_TEMPLATE`（`load_odds_snapshot(snapshot_key=...)` で展開。キー差し込み: `{snapshot_key}`）                                    |
| 2025-03 以前 | `odds_anomaly` 実体が空に近い日付帯は同梱列**欠損**になりうる（§3.1 パイロット、[`phase_a_predictions_db_columns_bundle_20260425.md`](phase_a_predictions_db_columns_bundle_20260425.md) §2.1）。 |

**SQL 断片要旨**（`snapshot_key` を小文字等で正規化したうえで展開）:

- `(re.odds_anomaly->'snapshots'->>'{key}')::float AS odds_snapshot`
- `(re.odds_anomaly->'snapshot_minutes_before'->>'{key}')::int AS minutes_before_snapshot`
- フィルタ: `odds_anomaly` が非ヌル・`snapshots` に当該キー・オッズ正値、期間 `race_date` パラメタ（`load_odds_snapshot` 呼び出し元に依存）

## 3. 学習・下流消費（境界）

| 下流                              | 扱い                                                                                                                                                     |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Layer1 学習                       | **含めない**（`get_feature_columns` / 禁止 JSON と二重の設計。同梱は `predictions` 書き出し専用）。                                                      |
| `build_meta_dataset` 出力         | **列ホワイトリストに無い**ため、メタ CSV には**書かれない**（`build_meta_dataset.build_meta_dataset` 終端 `output_cols`）。                              |
| Decision ビルド / Shadow / Scorer | `db_pre_race_odds` を `odds_pre_race` 等に**オプトイン**で用いる経路は `vanguard.analysis.decision_dataset` / `vanguard.analysis.decision_scorer` 正本。 |

## 4. 改訂履歴

| 日付       | 内容                                                                                                                                                                   |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-25 | 初版（outline **§4 (A)** 補助: ソース・SQL・列名 1 枚）                                                                                                                |
| 2026-04-25 | **§4 (A)** 明記。メタ合議 6 項 (A)~(F) は [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) **§2**（同梱列メタ 1 枚**とは非対応**） |
