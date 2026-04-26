# Decision 層: データ契約と実装境界のたたき台（2026-04-23）

## 0. 目的

[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) **§1.1 (b)** に従い、**コード着手前**に固定する **Decision のデータ契約**と **既存コードとの置き場**の索引を置く。本書は正本仕様の代替ではなく、実装タスク分解用の evidence である。

## 1. 用語対応（仕様 §2 の転記）

| 用語             | 現リポジトリでの主な所在（目安）                                                                                                                                   | 備考                                                                                                                                                                                                 |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Layer1           | `run_walk_forward` / `profitability_runner` の Stage1、`get_feature_columns`                                                                                       | `layer1_pure` 時は市場由来列をホワイトリストから除外（`features.LAYER1_PURE_CODE_EXCLUDED_FEATURES`）し、禁止 JSON で二重検査                                                                        |
| Meta             | `build_meta_dataset`、`meta_model_runner`、週次メタ入力 CSV                                                                                                        | 市場列を足す場合は仕様 §2・§3 と整合を合議                                                                                                                                                           |
| Decision（部分） | 学習用 v0 行列: `decision_dataset.py` + `build_decision_dataset.py`（任意で `load_pre_race_odds_snapshot_for_predictions`）。本番の買い判断モジュールは **未配線** | 仕様 §3。`odds_pre_race` は `predictions.odds` または DB スナップショット結合（`--join-odds-snapshot`）。`minutes_before_snapshot` はスナップ採用行のみ値あり、それ以外は NaN（`decision_contract`） |

## 2. タイムトラベル境界（仕様 §3）

| 用途                | オッズ・配当の時刻          | 本リポジトリで照合するときのヒント                                                                                                                               |
| ------------------- | --------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Decision 入力特徴   | 発走前（例: t−30 スナップ） | 週次・推論のオッズ契約（`operations-guide`・`api-and-data-contract` の t6 / スナップ定義）と同一語彙で定義すること                                               |
| Decision 正解ラベル | レース確定後                | `confirmed_odds` / 確定着順・配当由来の集計は **入力行列から除外**（Layer1 純粋レーンの禁止リストと別軸で、Decision 学習用データセットのスキーマとして明示する） |

**絶対ルール**: 入力とラベルで **同一時刻のオッズを使わない**（仕様 §3）。

## 3. 既存パイプラインとの差分（実装ギャップ）

**運用スモーク（DB なし）**: 任意の `profitability_runner` 出力 `predictions.csv`（必須列が揃えば可）に対し §6 の `build_decision_dataset` → `train-decision-stub` を実行できる。`layer1_pure_lane_reference.toml` との厳密な組合せ確認は DB 上の R1 が必要である。

1. **現状**: EV 閾値・券種・スリッページは主に `[strategy]` と `evaluate_scenario` / ポートフォリオ最適化側で扱われる。Layer1 は勝率に近いスコアを出し、オッズは戦略評価で合成されやすい。
2. **Decision 導入後**: 「市場と対峙する」一括の **データセット契約**（行キー、特徴時刻、ラベル定義、学習対象期間）を **Layer1 学習 CSV から分離**し、ログ・`run.name` でもレーンを混ぜない（仕様 §2 末）。
3. **Layer1 純粋レーン**（本日のコード側強化）: `include_odds=false` でも `build_features` が生成する **談話×市場・合成の市場代理列**を、`layer1_pure` 時は学習ホワイトリストから外す。禁止 JSON は `run_walk_forward` の `all_feature_cols` に対する最終ガードとして維持する。

## 4. 推奨する次の実装ステップ（優先順）

1. ~~**Decision 用の行スキーマ**~~: コード正本 `src/vanguard/analysis/decision_contract.py`（馬単位キー・プレースホルダ列名）。JSON 確認: `uv run task analysis:build-decision-dataset-schema`。
2. ~~**predictions 起点の v0 ビルド**~~: `src/vanguard/analysis/decision_dataset.py` と `scripts/build_decision_dataset.py`（`--predictions-path` / `--output-path`）。`odds_pre_race` は当面 `predictions.odds`（タグは `--odds-snapshot-id`）。
3. ~~**発走前オッズの本番結合**~~: `decision_dataset.load_pre_race_odds_snapshot_for_predictions` + `build_decision_dataset_from_predictions(..., pre_race_odds_snapshot=...)`。CLI は `--join-odds-snapshot`（`build_meta_dataset` の `--odds-snapshot` と同キー空間）。
4. ~~**学習スタブ (ロジスティック)**~~: `src/vanguard/analysis/decision_stub_train.py`、`scripts/train_decision_stub.py`（`uv run task analysis:train-decision-stub -- --dataset-path … [--metrics-path …]`）。本番 Decision の代替ではない。
5. ~~**Decision v0.1 契約 (オプション拡張)**~~: コード正本に `odds_layer1_backtest`・`log_odds_layer1_over_pre_race_db`（`decision_dataset_v0_1_column_order`）。`build_decision_dataset_from_predictions(..., include_v0_1_extras=True)`・CLI `--include-v0-1-extras`。学習スタブは `--feature-set v0_1`（7+1 特徴; Meta 鎖の別枠のまま）。
6. **Meta 市場列拡張**: 着手前に [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md) のチェックリストを満たし、`feature-selection-protocol.md` のメタ鎖手順と証跡パスを更新する。
7. **Layer1 `predictions` への DB 発走前列同梱**（Decision / walk-forward 強化の前提）: 境界とフェーズ案の正本は [`layer1_predictions_db_columns_bundle_outline_20260424.md`](layer1_predictions_db_columns_bundle_outline_20260424.md)。着手条件は [`decision_layer_shadow_evaluation_20260424.md`](decision_layer_shadow_evaluation_20260424.md) **§8.6** と `meta_market_column_boundary`（メタに波及する場合）を満たすこと。

## 5. 関連ファイル

- Layer1 純粋レーン・禁止 JSON と学習列インベントリの突合（参照 TOML相当・違反 0）: [`layer1_pure_banned_inventory_alignment_20260425.md`](layer1_pure_banned_inventory_alignment_20260425.md)
- Layer1 `predictions` DB 列同梱（設計メモ）: [`layer1_predictions_db_columns_bundle_outline_20260424.md`](layer1_predictions_db_columns_bundle_outline_20260424.md)
- 仕様: [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md)（**§2.1** v0 / v0.1 行スキーマ）
- 禁止リスト: `configs/layer1_pure/banned_feature_columns.json`
- 棚卸し: `scripts/dump_layer1_feature_inventory.py`（`--layer1-pure`）
- ガード実装: `src/vanguard/analysis/layer1_pure_guard.py`、`get_feature_columns(..., layer1_pure=True)`
- Decision 行スキーマ: `src/vanguard/analysis/decision_contract.py`
- Decision v0 組み立て: `src/vanguard/analysis/decision_dataset.py`、`scripts/build_decision_dataset.py`
- Decision 学習スタブ: `src/vanguard/analysis/decision_stub_train.py`、`scripts/train_decision_stub.py`（`analysis:train-decision-stub`）
- Decision LightGBM 学習: `src/vanguard/analysis/decision_train.py`（`analysis:train-decision-lgbm`、`--feature-set v0_1`）
- Shadow 推論（`predictions` → `decision_score`）: `src/vanguard/analysis/decision_scorer.py`、`scripts/score_decision_predictions.py`（`analysis:score-decision-predictions`、学習列数で v0 / v0.1 自動、同梱 `db_pre_race_odds` を特徴に反映）
- Layer1 純粋参照 TOML: `configs/backtest/layer1_pure_lane_reference.toml`
- Meta 市場列境界: [`meta_market_column_boundary_20260423.md`](meta_market_column_boundary_20260423.md)

## 6. コマンド例

スキーマ JSON:

```bash
uv run task analysis:build-decision-dataset-schema
```

`predictions.csv` から Decision v0 CSV（`predictions.odds` のみ）:

```bash
uv run python scripts/build_decision_dataset.py \
  --predictions-path artifacts/backtest/<run>/<ts>/predictions.csv \
  --output-path artifacts/decision/decision_v0_from_predictions.csv
```

`race_entries.odds_anomaly` のスナップショットを結合（DB 要・`race_date` 列必須）:

```bash
uv run python scripts/build_decision_dataset.py \
  --predictions-path artifacts/backtest/<run>/<ts>/predictions.csv \
  --output-path artifacts/decision/decision_v0_t6.csv \
  --join-odds-snapshot t6
```

Layer1 純粋レーン参照で Stage1 一気通し（DB 要）:

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/layer1_pure_lane_reference.toml \
  --output-root artifacts/backtest
```

学習スタブ (v0 CSV からメトリクス JSON):

```bash
uv run task analysis:train-decision-stub -- \
  --dataset-path artifacts/decision/decision_v0_from_predictions.csv \
  --metrics-path artifacts/decision/stub_metrics.json
```

`build_decision_dataset` で `--include-v0-1-extras` した v0.1 CSV を扱う場合（列に `log_odds_layer1_over_pre_race_db` が要る）:

```bash
uv run task analysis:train-decision-stub -- \
  --dataset-path artifacts/decision/decision_v0_1_from_predictions.csv \
  --feature-set v0_1
```

LightGBM 学習 (`decision_train`・`analysis:train-decision-lgbm`) も同じく `--feature-set v0_1` を付ける（v0.1 CSV 必須）:

```bash
uv run task analysis:train-decision-lgbm -- \
  --dataset-path artifacts/decision/decision_v0_1_from_predictions.csv \
  --metrics-path artifacts/decision/lgbm_metrics_v0_1.json \
  --feature-set v0_1
```

`predictions.csv` に `decision_score` を足す (Shadow, `decision_scorer`):

```bash
uv run task analysis:score-decision-predictions -- \
  --predictions-path artifacts/backtest/<run>/<ts>/predictions.csv \
  --model-path artifacts/decision/decision_lgbm_v1.pkl \
  --output-path artifacts/decision/predictions_scored.csv
```

既定は `race_id` 単位のホールドアウト (`--split-mode group_race_id`)。行単位の層化に戻す場合は `--split-mode stratified_row`。

## 7. 改訂履歴

| 日付       | 内容                                                                                   |
| ---------- | -------------------------------------------------------------------------------------- |
| 2026-04-23 | 初版（契約表・ギャップ・次ステップ、Layer1 純粋のコード索引）                          |
| 2026-04-23 | §4・§5 に `decision_contract`・スキーマ CLI・参照 TOML を反映                          |
| 2026-04-23 | §4 手順更新、`decision_dataset`・§6 コマンド例追加                                     |
| 2026-04-23 | §1 Decision 行を v0 実装反映、`predictions` ビルド完了に合わせ §4 整理                 |
| 2026-04-23 | `load_odds_snapshot` 結合・CLI `--join-odds-snapshot`・§6 例を追加                     |
| 2026-04-23 | §4 項 4 を Meta チェックリスト正本へ差し替え、§5 にリンク追加                          |
| 2026-04-23 | §1 Decision 行: `minutes_before_snapshot` 監査列（スナップ結合時）を追記               |
| 2026-04-23 | §4 に学習スタブ完了項、§5 に `decision_stub_train` リンク、項番繰り下げ                |
| 2026-04-23 | §6: Decision スタブの `group_race_id` 既定分割の注記                                   |
| 2026-04-23 | §3: DB なしでの Decision 鎖 smoke の注記（純粋レーン R1 は別途）                       |
| 2026-04-25 | §5 に `layer1_pure_banned_inventory_alignment_20260425` へのリンク追加                 |
| 2026-04-25 | §4/§6: Decision v0.1 列（`--include-v0-1-extras` / `--feature-set v0_1`）の実装反映    |
| 2026-04-26 | §6: `analysis:train-decision-lgbm` の `--feature-set v0_1` 例（`decision_train` 配線） |
| 2026-04-26 | §5: `decision_scorer`（v0.1 スコア・`db_*` 整合）を追記                                |
| 2026-04-26 | §6: `analysis:score-decision-predictions`（`score_decision_predictions.py`）コマンド例 |
| 2026-04-26 | §5: 仕様リンクに `layer1-decision-layer-spec` **§2.1**（v0 / v0.1 行）を追記           |
