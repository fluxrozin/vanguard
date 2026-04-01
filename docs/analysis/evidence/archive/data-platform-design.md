# Vanguard データ基盤設計（統合版）

> 移行中注記: 本書の統合先は `docs/spec/api-and-data-contract.md` である。最新の正本は統合先を参照すること。
> 旧参照読み替え: 本書内の `docs/analysis/*` および `docs/architecture/*` 参照は履歴表記である。現行正本は以下へ読み替えること。
>
> - `docs/analysis/next-actions.md` -> `docs/guide/execution-backlog.md`
> - `docs/analysis/operations-guide.md` -> `docs/guide/operations-guide.md`
> - `docs/analysis/roadmap.md` -> `docs/guide/strategy-and-roadmap.md`
> - `docs/analysis/model-and-text-protocol.md` / `docs/analysis/feature-dictionary.md` -> `docs/spec/methodology-and-metrics.md`
> - `docs/architecture/system-design.md` -> `docs/spec/system-design.md`
> - `docs/architecture/api-contract.md` / `docs/architecture/data-platform-design.md` -> `docs/spec/api-and-data-contract.md`
> - `docs/architecture/betting-optimization-design.md` -> `docs/spec/optimization-design.md`
> - `docs/architecture/webui-guide.md` -> `docs/spec/webui-guide.md`

## 1. 目的

本書は、Vanguard のデータ基盤に関する正本を1ファイルへ統合したものである。  
従来の DB 論理設計、ETL/運用仕様、データ契約/ラインエージを本書で一元管理する。

## 2. 設計原則

1. 分析正本は `race_entries` 中心のレース単位結合で構成する。
2. 時点整合オッズは `race_entries.odds_anomaly.snapshots.t6` を一次ソースとする。
3. 学習/評価では未来情報混入を禁止する。
4. 実装コード（`data_loader.py` 等）を一次正本、文書は運用・監査補助とする。

## 3. DB 論理設計（Vanguard 利用面）

### 3.1 主要エンティティ

| 区分         | テーブル/ビュー          | 役割                             |
| ------------ | ------------------------ | -------------------------------- |
| レース基盤   | `races`, `race_entries`  | レース・出走馬の基礎情報         |
| 払戻         | `payouts`                | 単勝/複勝の教師信号              |
| 事前統計     | `race_entry_stats`       | リーク防止済み時点統計           |
| 前走情報     | `v_horse_previous_races` | 直近走・トレンド特徴の元データ   |
| 追加評価     | `race_entries_extra`     | 談話評価、補助評価               |
| コメント特徴 | `race_comments_features` | `sc_*`, `ta_*` 系特徴            |
| コース       | `courses`                | 直線長・高低差などコース物理特徴 |
| 血統         | `horses`                 | `sire_cd`, `dam_sire_cd` 参照    |

### 3.2 結合契約（`build_backtest_dataframe()`）

1. `race_entries` + `races` を主軸取得する。
2. `payouts` を結合し `win_payout`/`place_payout` を生成する。
3. `race_entry_stats` を `race_id + horse_cd` で結合する。
4. `v_horse_previous_races` を `horse_cd + target_race_date` で結合する。
5. 任意結合として `race_entries_extra`, `race_comments_features`, `courses`, `horses` を付加する。

## 4. ETL・運用仕様（受入視点）

### 4.1 データ供給フロー

1. 外部収集基盤が JV-Data を取得して PostgreSQL へ格納する。
2. Vanguard は `src/vanguard/analysis/data_loader.py` で必要テーブルを参照する。
3. 週次運用では `docs/analysis/operations-guide.md` に従って受入判定する。

### 4.2 参照フェーズモデル

| フェーズ | 主対象                 | Vanguard への影響                |
| -------- | ---------------------- | -------------------------------- |
| masters  | 馬/騎手/調教師等マスタ | 結合キー解決、名称欠損の抑制     |
| pedigree | 血統情報               | 血統特徴の結合可否               |
| races    | レース/出馬表          | 学習母集団の基盤                 |
| stats    | 事前統計               | `race_entry_stats` の品質        |
| odds     | オッズ/払戻            | 時点整合オッズ・損益計算の正確性 |
| mining   | 補助予測               | 補助特徴の可用性                 |

### 4.3 更新・監査ルール

1. 確定値を速報値で上書きしない。
2. 過去日付再投入で確定データ破壊を発生させない。
3. `odds_anomaly` snapshots の時点整合を維持する。
4. 日次は件数/期間監査、週次は `CG-1/CG-2/CG-4` を実施する。

## 5. データ契約とラインエージ

### 5.1 入力契約（主要）

| データ       | 取得元                      | 主キー                         | 必須条件               |
| ------------ | --------------------------- | ------------------------------ | ---------------------- |
| 出走馬基盤   | `race_entries` + `races`    | `race_id`, `horse_number`      | 対象期間のレース存在   |
| 払戻         | `payouts`                   | `race_id`, `horse_numbers`     | 単勝/複勝の結合可能性  |
| 時点統計     | `race_entry_stats`          | `race_id`, `horse_cd`          | 出走時点統計であること |
| 前走履歴     | `v_horse_previous_races`    | `horse_cd`, `target_race_date` | target 日付整合        |
| 補助評価     | `race_entries_extra`        | `race_id`, `horse_number`      | 任意結合               |
| コメント特徴 | `race_comments_features`    | `race_id`, `horse_number`      | 任意結合               |
| 時点オッズ   | `race_entries.odds_anomaly` | `race_id`, `horse_number`      | `snapshots.t6` が存在  |

### 5.2 変換契約

1. `build_backtest_dataframe()` で統合データフレームを構築する。
2. `build_features()` でオッズ派生・交互作用・序数化・Tier2特徴を生成する。
3. 重複は `race_id + horse_number` で排除する。

### 5.3 出力契約

| 出力             | 生成箇所                           | 用途                         |
| ---------------- | ---------------------------------- | ---------------------------- |
| 学習特徴行列     | `analysis/model.py`                | Stage1 学習                  |
| メタデータセット | `analysis/build_meta_dataset.py`   | Stage2 学習                  |
| 実行判定結果     | `analysis/profitability_runner.py` | バックテスト・フォワード判定 |
| 週次サマリ       | `scripts/mvp_weekly_summary.py`    | CG 監査                      |

### 5.4 ラインエージ

1. DB（外部収集済み）
2. `data_loader.py`（時点整合抽出）
3. `features.py`（特徴生成）
4. `model.py`（予測）
5. `build_meta_dataset.py`（メタ教師生成）
6. `meta_model_optimizer.py` / `profitability_runner.py`（採否評価）

## 6. 品質監査

実在テーブル・件数・期間整合は以下を一次監査手段とする。

- `scripts/check_data_summary.py`
- `scripts/stage1_data_inventory.py`

## 7. 外部文書との関係

`docs_temp/database/*`、`docs_temp/etl/*`、`docs_temp/operations/*` は補助資料である。  
Vanguard のデータ基盤正本は本書と実装コードである。

## 8. 参照

- `docs/analysis/feature-dictionary.md`
- `docs/analysis/operations-guide.md`
- `src/vanguard/analysis/data_loader.py`
- `src/vanguard/analysis/features.py`
- `src/vanguard/analysis/model.py`
- `src/vanguard/analysis/build_meta_dataset.py`
- `src/vanguard/analysis/profitability_runner.py`
