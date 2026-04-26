# Phase A: `predictions.csv` への DB 発走前オッズ同梱 — 実装証跡（2026-04-25）

## 0. 位置づけ

- **正本（設計境界）**: [`layer1_predictions_db_columns_bundle_outline_20260424.md`](layer1_predictions_db_columns_bundle_outline_20260424.md) §3.1・§4。
- **本書の範囲**: Phase A の**コード着地点**、**列名**、**左結合**、**ユニットテスト**、および **2026-04-25 実施の実 DB スマーク**（欠損率・Decision スタブ比較）の数表。

## 1. 実装サマリ

| 項目           | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **目的**       | 研究 Run 出力 `predictions.csv` に、発走前に観測可能な DB 由来列を**学習列に入れない**形で同梱する。                                                                                                                                                                                                                                                                                                                                            |
| **エントリ**   | `vanguard.analysis.profitability_runner` — Walk-Forward 予測 DataFrame 確定**後**に列投影。`run_walk_forward` の `get_feature_columns` / `all_feature_cols` には**混入しない**。                                                                                                                                                                                                                                                                |
| **DB 取得**    | `vanguard.analysis.decision_dataset.load_pre_race_odds_snapshot_for_predictions` と同系統（`load_odds_snapshot` / `race_entries.odds_anomaly`）。                                                                                                                                                                                                                                                                                               |
| **結合**       | `merge_db_pre_race_odds_snapshot_into_predictions`（`decision_dataset`）。キー: `(race_id, horse_number)` 左結合。左に**既存** `db_pre_race_odds` / `db_minutes_before_snapshot` / `db_odds_snapshot_key` がある場合は**当該列を捨ててから**再結合（`profitability` 同梱済み CSV への**再マージ冪等**と列名衝突の防止）。結合前に **両辺 `race_id` を str に正規化**。右は `(race_id, horse_number)` 重複時は `drop_duplicates(keep="first")`。 |
| **オプトイン** | `[model] bundle_db_pre_race_odds_in_predictions`（既定 `false`）。スナップショットキー: `db_pre_race_odds_snapshot_key`（既定 `t6`、`t[0-9]+` 形式を検証）。                                                                                                                                                                                                                                                                                    |

## 2. `predictions.csv` に追加される列（Phase A 有効時）

| 列名                         | 型（目安） | 説明                                                |
| ---------------------------- | ---------- | --------------------------------------------------- |
| `db_pre_race_odds`           | float      | `odds_anomaly.snapshots.{key}` 由来。未結合は欠損。 |
| `db_minutes_before_snapshot` | int / 欠損 | `snapshot_minutes_before.{key}` 由来。              |
| `db_odds_snapshot_key`       | str        | 正規化済み（例: `t6`）。行ごと定数。                |

既存列（`pred_proba`・`odds` 等）は変更しない。Stage1 学習に使う `odds` 列と、DB 同梱の `db_pre_race_odds` を**名前で分離**する（混線防止）。

### 2.1 データ前提（`odds_anomaly` の導入時期）

**`race_entries.odds_anomaly` には 2025 年 3 月以降の行から値が入る。それ以前の `race_date` については列の実質的な有効データはなく、左結合しても `db_pre_race_odds` は欠損になる。**

- 上記は **ETL バグや結合ロジック不備ではない**（パイロット帯のスマークで高い `rate_db_pre_race_odds_null` が出た主因）。
- **2025-03-01 以降**のレース行に限れば非欠損率の意味ある集計ができる。過去帯の研究では `allow_predictions_odds_fallback` 真の**フォールバック**解釈を前提にする。

## 3. 結合テストの成否（欠損・整合）

### 3.1 ユニットテスト（本リポジトリ・DB 非依存）

| 観測              | 内容                                                                                                                                                                                                                                   |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **左結合**        | モック戻りのスナップ表で `(race_id, horse_number)` 一致行に `db_pre_race_*` が入ること。                                                                                                                                               |
| **未一致**        | キーにスナップがない行は `db_pre_race_odds` が欠損になること。                                                                                                                                                                         |
| **キー定数**      | 全行 `db_odds_snapshot_key` が正規化キー（例: 入力 `T6` → `t6`）に一致すること。                                                                                                                                                       |
| **不正キー**      | `snapshot_key` が `tN` 形式でない場合は `ValueError`（DB 到達前に失敗）。                                                                                                                                                              |
| **ModelConfig**   | `db_pre_race_odds_snapshot_key` が Pydantic 通過時に正規化検証されること。                                                                                                                                                             |
| **Decision 消費** | `build_decision_dataset_from_predictions` が `db_pre_race_odds` を `odds_pre_race` 供給元に用いる（`pre_race_odds_snapshot` 未指定時・`_bundled_` タグ）。`--join-odds-snapshot` 相当の DataFrame がある**優先**で同梱列は使われない。 |

**実行コマンド**（抜粋）:

```bash
uv run pytest \
  tests/unit/test_decision_dataset_build.py \
  tests/unit/test_profitability_model_config_layer1_pure.py \
  tests/unit/test_phase_a_decision_r_d_smoke.py \
  -q --tb=short
```

**期待**: 上記に含まれる Phase A 関連テスト**含め当該ファイルは緑**（本書作成時: **PASS**）。

### 3.2 実 DB 採数（2026-04-25）

#### A) 事後マージ＋R&D 鎖（`scripts/phase_a_decision_r_d_smoke.py`）

既存 `predictions.csv` に `merge_db_pre_race_odds_snapshot_into_predictions` を掛け、Decision v0 ×2（同梱あり / `odds` ベースライン）＋ ロジスティック スタブ比較。任意で `--include-v0-1-extras`（v0.1 列＋スタブ v0*1）・`--lgbm-shadow`（LGBM v0 学習 → pickle → 同梱行に `decision_score` 付与、`decision_scorer` 鎖）。成果物: リポジトリルート相対 `artifacts/analysis/phase_a_r_d_smoke/20260425/phase_a_r_d_smoke.json`（`decision_v0*\*.csv` 等、同ディレクトリ）。

| 指標                          | 値                                                                                                                                           |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| 元 CSV                        | H32 系 `.../20260425-074353/predictions.csv`（行 45,083、Walk-Forward 出力）                                                                 |
| ロード日付帯                  | `load_odds_snapshot` start=2024-04-14, end=2025-03-30（`race_date` 範囲）, key=t6                                                            |
| DB スナップ行数               | 12,381                                                                                                                                       |
| **`db_pre_race_odds` 非欠損** | 12,381                                                                                                                                       |
| **`db_pre_race_odds` 欠損率** | 約 **0.725**（行全体）— **主因: `odds_anomaly` は 2025-03 以降導入**（§2.1）。帯内に 2024 以前〜2025-02 が多いため。SQL 条件外の少数は別途。 |
| マージ所要（秒）              | 約 0.5                                                                                                                                       |

**Decision スタブ**（`train_decision_logistic_stub`、同一乱数・`group_race_id`、test_size=0.25）: 同梱経路の `odds_pre_race` は DB 優先＋欠損時 `predictions_odds_fallback`。ベースラインは従来どおり Stage1 列 `odds` 由来。

| 指標       | 同梱（DB＋フォールバック） | ベースライン（`odds` のみ） |
| ---------- | -------------------------- | --------------------------- |
| `roc_auc`  | 0.838                      | **0.843**                   |
| `log_loss` | 0.2053                     | **0.2024**                  |
| `accuracy` | 0.9285                     | 0.9288                      |

_解釈_: 本サンプルは探索用スタブであり、§2.1 により**先行期はほぼ全行フォールバック**、メトリクス差は有意とみなさない（R&D 手順の記録用）。

**再採**:

```bash
uv run python scripts/phase_a_decision_r_d_smoke.py \
  --predictions-path "artifacts/backtest/.../predictions.csv" \
  --output-dir "artifacts/analysis/phase_a_r_d_smoke/YYYYMMDD" \
  --min-race-date 2025-03-01 \
  --db-statement-timeout-ms 600000

# 任意: v0.1 列 + ロジスティック v0_1、または LGBM 学習 + decision_score 付き predictions
#   --include-v0-1-extras
#   --lgbm-shadow
# 同一: uv run task analysis:phase-a-decision-r-d-smoke -- [上記と同じ引数]
```

#### C) `odds_anomaly` 導入後帯（`--min-race-date 2025-03-01`）

A) と**同一** `predictions.csv` から、**`race_date >= 2025-03-01`** の行だけで再採。JSON: `artifacts/analysis/phase_a_r_d_smoke/20260425_from_2025m03/phase_a_r_d_smoke.json`。

| 指標                           | 値                                           |
| ------------------------------ | -------------------------------------------- |
| 入力行数 (全期間)              | 45,083                                       |
| フィルタ後行数                 | **4,772**                                    |
| **`db_pre_race_odds` 非欠損**  | 4,772                                        |
| **欠損率**                     | **0.0** (§2.1 と整合)                        |
| DB スナップロード帯 (merge 内) | start=2025-03-01, end=2025-03-30, rows=4,772 |

**Decision スタブ** (同一手順)

| 指標       | 同梱 (DB) | ベースライン (`odds` のみ) |
| ---------- | --------- | -------------------------- |
| `roc_auc`  | 0.860     | **0.876**                  |
| `log_loss` | 0.200     | **0.190**                  |
| `accuracy` | 0.930     | 0.933                      |

_解釈_: 欠損は解消。スタブ数値の優劣は**小サンプル・探索用**のため採否には使わない。主目的は**非欠損で同梱経路が動くこと**の実証。

#### E) 再採（2026-04-26）: フルオプション（v0.1 ＋ LGBM shadow）

C) と**同一**入力 `predictions.csv`（H32 系 `.../20260425-074353/predictions.csv`）に対し、`--min-race-date 2025-03-01`・`--include-v0-1-extras`・`--lgbm-shadow`・`--db-statement-timeout-ms 600000` で `analysis:phase-a-decision-r-d-smoke` を再実行した。

| 項目                         | 値                                                                                                                                                     |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 成果物（JSON 正本）          | `artifacts/analysis/phase_a_r_d_smoke/20260426/phase_a_r_d_smoke.json`                                                                                 |
| 付帯                         | `decision_lgbm_bundled_v0.pkl` / `decision_lgbm_bundled_v0_1.pkl` ・`predictions_with_decision_score.csv` / `predictions_with_decision_score_v0_1.csv` |
| 行数                         | **4,772**（C) と同件数）                                                                                                                               |
| `rate_db_pre_race_odds_null` | **0.0**                                                                                                                                                |

直前の **一括ユニット** `uv run task analysis:phase-a-b-research-unit-tests` は **42 passed**（2026-04-26）。

#### D) 3 月評価窓 TOML 由来の `profitability` ＋同スモーク（C と同手順）

`[period]` の **test** を 2025-03 のみに寄せた専用 TOML 実行後、`predictions.csv` には全ウォークの予測が**日付通り**縦結合される（**2023〜2025 が混在**。§2.1 解釈には **`--min-race-date` 必須**）。同梱済み CSV へ `merge_...` を**もう一度**掛けるケース向けに、結合関数は上表「結合」行の**冪等**仕様（2026-04-25）。

| 項目                           | 値                                                                                                                           |
| ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------- |
| TOML                           | [`configs/backtest/phase_a_db_bundle_march2025_window.toml`](../../configs/backtest/phase_a_db_bundle_march2025_window.toml) |
| `run_dir`                      | `artifacts/backtest/phase_a_db_bundle_march2025/20260425-091125/`                                                            |
| `predictions` 行数             | 92,655（WF 合算・日付域は `[train_start, test_end]` 全体）                                                                   |
| フィルタ後行 (2025-03-01 以降) | 4,772（C) と**同件数**）                                                                                                     |
| `db_pre_race_odds` 欠損率      | 0.0（再マージ時）                                                                                                            |
| スモーク JSON                  | `artifacts/analysis/phase_a_r_d_smoke/20260425_march_wf_dedicated/phase_a_r_d_smoke.json`                                    |
| スタブ `roc_auc` 例            | 同梱 0.859 / ベース 0.877（C とほぼ同帯。探索用）                                                                            |
| 採択                           | `decision=FAIL`（R&D 専用）                                                                                                  |

#### B) 短窓 `profitability_runner`（`bundle` 有効・同一鍵 t6）

| 項目               | 値                                                                                                                       |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------ |
| TOML               | [`configs/backtest/phase_a_db_bundle_smoke_20260425.toml`](../../configs/backtest/phase_a_db_bundle_smoke_20260425.toml) |
| `run_dir`          | `artifacts/backtest/phase_a_db_bundle_smoke/phase_a_db_bundle_smoke_20260425/20260425-081849/`                           |
| `predictions` 行数 | 34,562（WF 合算）                                                                                                        |
| 同梱直後           | `db_odds_snapshot_key=t6` 列あり・**2025-03 未満帯は §2.1 どおり必ず欠損**、以降帯の密度は別採数                         |
| 採択               | `decision=FAIL`（窓短く ROI 条件未達。Phase A 目的は列同梱の**経路実証**）                                               |

**注意**: 当該 runner は本リポ `artifacts/models/` 直下の**正規候補**を**上書きし得る**。後述 §4.1。

### 3.3 Phase A/B オフライン研究 — 再現コマンド（正本・2026-04-25）

1. **研究 Run 生成（`predictions` に同梱）**（DB 接続可能な環境）:

   ```bash
   uv run python -m vanguard.analysis.profitability_runner \
     --config configs/backtest/phase_a_db_bundle_smoke_20260425.toml \
     --output-root artifacts/backtest
   # 3 月単独窓の例: configs/backtest/phase_a_db_bundle_march2025_window.toml
   ```

2. **既存 `predictions.csv` → DB 同梱 → Decision スタブ / 任意 v0.1 / 任意 LGBM Shadow**（`merge`・`load_odds_snapshot` 経由で**実 DB**。失敗時は `phase_a_r_d_smoke.json` に `db_merge_failed`）:

   ```bash
   uv run task analysis:phase-a-decision-r-d-smoke -- \
     --predictions-path artifacts/backtest/.../predictions.csv \
     --output-dir artifacts/analysis/phase_a_r_d_smoke/YYYYMMDD \
     --db-statement-timeout-ms 600000
   # 帯制限: --min-race-date 2025-03-01
   # Phase B: --include-v0-1-extras [--lgbm-shadow]
   ```

3. **Decision 手動鎖**（`analysis:build-decision-dataset`・`analysis:train-decision-stub`・`analysis:train-decision-lgbm`・`analysis:score-decision-predictions`、[`layer1_decision_data_contract_outline_20260423.md`](layer1_decision_data_contract_outline_20260423.md) 項 1）— 上記 2. が**同型の一括**版。
4. **CI/ローカルで R&D スクリプトの**脚**のみ**検証（DB 不要。マージをモック）: `uv run pytest tests/unit/test_phase_a_decision_r_d_smoke.py -q`
5. **一括（同梱・Decision 周辺）ユニット**: `uv run task analysis:phase-a-b-research-unit-tests`（`pyproject.toml` の task 定義）。

## 4. 運用メモ

- **二重結合**: `build_decision_dataset` / `scripts/build_decision_dataset.py` の `--join-odds-snapshot` との**二重**は避ける。`predictions` に同梱済みなら CLI 側は付けない（[outline](layer1_predictions_db_columns_bundle_outline_20260424.md) §3.1 注）。
- **Decision v0 消費（実装済）**: 同梱 `db_*` は `build_decision_dataset_from_predictions` で `odds_pre_race`・`implied_prob_pre_race`・`expected_value` 等に**反映**される（`decision_stub_train` の特徴は従来どおり v0 列; `db_*` 直参照は行わない）。契約拡張（`DECISION_ROW_SCHEMA` への新列本追加）や学習スタブの**追加特徴**はオプション段階。
- **メタ鎖**の改変は `meta_market_column_boundary_20260423.md` ゲートを別途満たす。

### 4.1 `profitability_runner` 直後の `artifacts/models`（採用 3・再掲）

研究Runで作業したあと、**必ず**以下を確認する（本番用・他ジョブ用の学習物が残ると取り違えやすい）。

1. ルートで `git status -- artifacts/models/`。**変更が付いた JSON**（例: `stage1_feature_columns.json`）は追跡対象なら `git restore` で戻す。
2. `*.joblib` 等、**.gitignore のバイナリ**は Git では戻せない。上書きが不要なら、**バックアップ**があれば戻し、なければ注意メモのみ残し再生成ルートに任せる。
3. 走査用に **run ディレクトリ配下**の `.../run_dir/models/` のコピーを正とする（canonical `artifacts/models/` の汚染を避けたい場合の運用と両立可）。

## 5. 参照（コード・スクリプト）

- `src/vanguard/analysis/profitability_runner.py` — `ModelConfig`・`_profitability_build_walk_forward_predictions`
- `src/vanguard/analysis/decision_dataset.py` — `merge_db_pre_race_odds_snapshot_into_predictions` / `load_pre_race_odds_snapshot_for_predictions` / `build_decision_dataset_from_predictions`（同梱消費）
- `src/vanguard/analysis/data_loader.py` — `load_odds_snapshot`（SQL 断片）
- `scripts/phase_a_decision_r_d_smoke.py` — 事後 DB 同梱 + Decision スタブ比較、任意 v0.1 列・`--lgbm-shadow`（LGBM + `decision_score` 付与）
- 実行バックログ: [`docs/guide/execution-backlog.md`](../../guide/execution-backlog.md)（Phase A チェック・TOML 断片）
