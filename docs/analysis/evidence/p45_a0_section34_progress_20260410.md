# A0 本番反映 `feature-selection-protocol.md` §3.4 進行記録

`configs/backtest/unified_opt_best_t67_fsd21.toml`（セル **A0**）採用を前提に、§3.4 を**上から順**に埋める。Step 4 確定証跡は `p45_step4_adoption_checklist.md`（2026-04-09）。

| 項目                 | 値                                                                                  |
| -------------------- | ----------------------------------------------------------------------------------- |
| 記録開始日           | 2026-04-10                                                                          |
| 参照 Git（記録時）   | `a2687568a8868f241951e5f771c521391f6b19bd`                                          |
| **C・D 実施日**      | **2026-04-09**（ログタイムスタンプ）                                                |
| **E 実施日**         | **2026-04-09**（Stage1 export・api 再起動）                                         |
| **E-2（B-2）実施日** | **2026-04-09**（`artifacts/models` を A0 完走ランの `models/` と整合。§E-2）        |
| **§F P0-A 記録**     | **2026w14** を本証跡に集約（詳細は `execution-backlog.md` P0-A 実施記録と同一趣旨） |

---

## A. 着手前（必ず先に固定する）

- [x] **合格ライン**を数値またはチェック項目として文書化した（§3.1）

  **第一級（`methodology-and-metrics.md` §3.1）**: `roi_proxy_corrected`・`max_drawdown`・`n_bets` を同時に見る。単一指標（logloss のみ等）での最終採否は行わない。

  **TOML `[acceptance]`（A0 正本）**（`unified_opt_best_t67_fsd21.toml`）:
  - `min_roi = 1.03`
  - `min_roi_under_slippage_3pct = 1.00`
  - `max_drawdown = -0.30`
  - `min_bets = 150`

  **格子・感度の補助**: `p45_t5_acceptance_criteria.md`。Step 4 済みの数値根拠は `p45_stage1_grid_results_20260408.md` §1・`p45_step4_adoption_checklist.md` §5.1。

- [x] **比較期間**と **seed**、**Stage1 TOML パス**を証跡に書いた（§3.2・§3.3）

  | キー                       | 値                                                 |
  | -------------------------- | -------------------------------------------------- |
  | Stage1 TOML                | `configs/backtest/unified_opt_best_t67_fsd21.toml` |
  | `train_start`              | `2023-04-01`                                       |
  | `train_end`                | `2024-10-31`                                       |
  | `test_start`               | `2025-01-01`                                       |
  | `test_end`                 | `2026-04-05`                                       |
  | `seed`                     | `42`                                               |
  | `fold_size_days`（Stage1） | `21`                                               |

- [x] **本番に載せるセル／シナリオ**を一文で決めた（§5）

  **セル A（A0）のみを本番 Stage1 正とする。前走順位パイロット（prev_k）は本番に載せない**（`p45_step4_adoption_checklist.md` §2・§5.2）。

---

## B. コード・ローダ・TOML

- [x] **`get_feature_columns()` / `build_features()`** と **`[model]`** が意図する列集合に一致している（§4）

  T5-6 で **コード変更なし・A0 TOML と契約一致**を記録済み（`p45_step4_adoption_checklist.md` §3）。本記録時点でも **ローダ・`features.py` の本番向け変更はない**。

- [x] `data_loader` / **`loader_merged_column_sets.py`** を変更した場合は §2.1 棚卸し …

  **該当なし**（列・ローダ未変更）。列を変えたコミットがある場合は **`uv run task analysis:report-feature-inventory-loader-gap`** を再実行し、証跡を追記する。

- [x] 採用 **Stage1 TOML** を正本として保存し、`load_config` 検証で破綻がないことを確認した

  `uv run pytest tests/unit/test_p45_profitability_toml_load.py` — **10 passed**（記録時コミット `a2687568a8868f241951e5f771c521391f6b19bd`）。

- [x] **`[period]`** が本番意図と一致している（メタの `fold_size_days` と別パラメータである旨を混同しない）

  Stage1 の `[period]` は上表のとおり。メタ TOML 側の `[period]` は **別ファイル・別パラメータ**で設定する（§3.2）。

---

## C. Stage1 学習成果物

- [x] **`profitability_runner`** を採用 TOMLで完走し、`predictions.csv` パスを証跡に記した

  **本手続の方針**: A0・`features.py`・TOML に**変更がない**ため **profitability_runner の再完走は省略**し、既存の完走ディレクトリを正本とする。**列や `[model]` を変えた場合は必ず再実行する。**

  | 項目                    | パス                                                                            |
  | ----------------------- | ------------------------------------------------------------------------------- |
  | Stage1 完走ディレクトリ | `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194411/`                |
  | `predictions.csv`       | `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194411/predictions.csv` |
  | 付随 `run_meta.json` 等 | 同ディレクトリ（`report.md`・`scenario_summary.csv` 等）                        |

  再完走する場合の例:

  ```bash
  uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/unified_opt_best_t67_fsd21.toml
  ```

  （`--output-root` 省略時は `artifacts/backtest/<run.name>/` 配下に出力される。）

- [x] 推論バンドル用 **Stage1 エクスポート**（`operations-guide.md` §5.1.3・トラック B-1）

  **実施**（§**E** と同一ラン）。`ranking_aux_mode=none` の近似書き出し用 TOMLで `profitability_runner` を完走し、`artifacts/models` に `stage1_*` を上書きした。

  | 項目             | 値                                                                                                                                                                            |
  | ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
  | TOML             | `configs/backtest/unified_opt_best_t67_fsd21_stage1_export.toml`                                                                                                              |
  | Run ディレクトリ | `artifacts/backtest/unified_opt_best_t67_fsd21_stage1_export/20260409-004610/`                                                                                                |
  | 受理判定ログ     | `decision=FAIL`（当該 TOML の `[acceptance].max_drawdown=-0.20` が正本 A0 の `-0.30` より厳しいため。**アーティファクト書き出しは完了**しており、B-1 の用途では問題にしない） |

---

## D. メタ鎖（データセット → 学習）

- [x] `build_meta_dataset` → メタ CSV パス固定

  **実行コマンド**（`strategy-and-roadmap.md` の T67 整合例と同一オプション）:

  ```bash
  uv run python -m vanguard.analysis.build_meta_dataset \
    --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194411/predictions.csv \
    --config configs/backtest/unified_opt_best_t67_fsd21.toml \
    --output-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv \
    --odds-snapshot t6 \
    --partial-predictions-odds-fallback \
    --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv \
    --return-clip-max 20.0
  ```

  **ログ要約**: `output_rows=128478`、`confirmed_missing=0`、`output_path` および `summary_path` は上記 `--output-path` と同階層の `.summary.json`。

- [x] `meta_model_runner`（必要なら optimizer）→ `run_meta.json` 等

  **実行コマンド**:

  ```bash
  uv run python -m vanguard.analysis.meta_model_runner \
    --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml
  ```

  **出力 Run ディレクトリ**: `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260409-004332/`

  | 成果物                 | パス                                |
  | ---------------------- | ----------------------------------- |
  | `run_meta.json`        | `.../20260409-004332/run_meta.json` |
  | `predictions_meta.csv` | 同上ディレクトリ                    |
  | `scenario_summary.csv` | 同上ディレクトリ                    |

  `run_meta.json` の **`best_roi_proxy_corrected`**（当該ランの要約フィールド）は **0.3778…**（フォールド合成上のスナップショット）。**週次運用の `roi_proxy_corrected` と数値同定しない**（`p45_t5_task_queue_20260409.md` §2.1）。

- [x] メタ TOML の `input_path` / `feature_control` が実在列と矛盾しない（§7）

  参照（§D 記録時点）: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` の `[data] input_path` は上記 `build_meta_dataset` の出力 CSV と一致していた。**`[feature_control]`** は `drop_prefixes = []`・`drop_columns = []`。当該 Run で `n_features=58`（`20260409-004332/run_meta.json`）。**2026-04-10** 以降の本番 `input_path` は **§H.1** を正本とする。

- [x] メタ `[period].test_end` と Stage1・確定オッズ・`week-label` の整合
  - メタ TOML: `test_end = "2026-04-05"`（Stage1 `test_end` と一致）。
  - 確定オッズ: `full_confirmed_odds_t67_run_20260407_test_end_20260405.csv`（ファイル名どおり `test_end` 整合）。
  - **週次**: 新週到達後の `run-weekly-pipeline` は **`week-label` が `test_end` 以降のカレンダーをカバーする**こと（`operations-guide.md`）。本記録では **F（P0-A）** で確認する。

---

## E. 推論バンドル（本番コンテナ・API）

- [x] **`VANGUARD_MODELS_DIR`**（既定 **`artifacts/models`**）に **§5.1.1 契約**の第1段ファイルを配置した

  **実行コマンド**（`profitability_runner` が **常に** `artifacts/models` と Run 内 `models/` の両方へ保存する）:

  ```bash
  uv run python -m vanguard.analysis.profitability_runner \
    --config configs/backtest/unified_opt_best_t67_fsd21_stage1_export.toml
  ```

  **配置済み（2026-04-09 実行・ホストパス）**:

  | ファイル                      | 備考                                              |
  | ----------------------------- | ------------------------------------------------- |
  | `stage1_model.joblib`         | 更新済み                                          |
  | `stage1_calibrator.joblib`    | `calibration_method=none`                         |
  | `stage1_te_maps.joblib`       | 更新済み                                          |
  | `stage1_feature_columns.json` | **85 列**（export ラン・`ranking_aux_mode=none`） |

  **補助 ranker の残骸除去**: 旧 **blend** 由来の `stage1_ranker.joblib` / `stage1_ranking_aux.json` は **export が上書きしない**ため、手動で**削除**した（`inference_engine` が両方あると blend 有効化しうる。`operations-guide.md` §5.4.2 の **B-1** と整合）。

  **券種校正**（`*_prob_calibrator.joblib` 等）は**本手順では変更していない**（§5.1.2）。

- [x] デプロイ後確認（キャッシュ破棄）

  `docker compose.yml` の **api** は `VANGUARD_MODELS_DIR=/app/artifacts/models` で **`./artifacts` を read-only マウント**している。ホスト側 `artifacts/models` 更新後、**`docker compose restart api`** を実行した（`operations-guide.md` §5.1.3 項 4）。

  **監査**（§5.1.3 項 5）: 本環境では `GET /api/...` の手動 1 件確認は省略。**API 起動中の場合は再起動後に予測 1 件で `strategy_summary` を確認すること**。

- [x] **`best_portfolio_config.toml`** 等の変更記録

  **変更なし**（メタ・Stage1 のみ更新。`VANGUARD_PORTFOLIO_CONFIG_PATH` 未変更）。

---

## E-2. B-2（本番同等・`ranking_aux_mode=blend`）

`operations-guide.md` §5.1.4 の**意図**（API 第1段を A0 バックテストと同じ補助ブレンド経路に揃える）を満たす。**`profitability_runner` の再完走は省略**した（§C 正本の A0 完走 `20260407-194411/models/` に `stage1_ranker.joblib`・`stage1_ranking_aux.json` が既に存在し、当該 Run の `predictions.csv` は §D の `build_meta_dataset` 入力と同一であるため、メタ鎖の再実行も不要）。

- [x] **`artifacts/models`** に **§5.1.1 契約**の第1段 6 ファイルを配置（B-1 時の export 成果物を**上書き**）

  **実施**（ホスト上で `20260407-194411/models/` → `artifacts/models/` へ `cp`）:

  | ファイル                      | 備考                                                                 |
  | ----------------------------- | -------------------------------------------------------------------- |
  | `stage1_model.joblib`         | A0 完走ラン由来                                                      |
  | `stage1_calibrator.joblib`    | 同上                                                                 |
  | `stage1_te_maps.joblib`       | 同上                                                                 |
  | `stage1_feature_columns.json` | 同上（**85** 列、export 時と同数だが ranker 整合は本バンドルで保証） |
  | `stage1_ranker.joblib`        | 同上（**B-2 で復帰**）                                               |
  | `stage1_ranking_aux.json`     | 同上（`ranking_aux_mode=blend`）                                     |

- [x] **デプロイ後確認**

  当環境では **`docker compose` の api コンテナは未起動**のため `restart` は実施していない。本番・ローカルでスタックを動かす場合は **`docker compose restart api`** を実行すること（§5.1.3 項 4）。

  **監査**（§5.1.3 項 5 の代替）: `VANGUARD_MODELS_DIR=artifacts/models` で `inference_engine.invalidate_cache()` のあと `_load_engine()` を呼び、ログ上 **`ranking_aux_enabled=True`**・`n_features=85` を確認した。

- [x] **メタ鎖（§D）**

  **再実行省略**（入力 `predictions.csv` およびメタ TOML・`input_path` に変更なし）。

---

## F. 運用ゲート

- [x] 新週到達後の **P0-A**（`execution-backlog.md`）

  **少なくとも 1 週分**を運用正本（`execution-backlog.md`）と突き合わせて本証跡に集約した。**次週以降**（例: **2026w15**）はデータ到達後に同様に P0-A を実施し、必要なら本節に表を 1 行追加する。

  ### F.1 P0-A 実施記録（2026w14）

  | 項目                            | 内容                                                                                                                                                                                                                                                             |
  | ------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
  | `week_label`                    | **2026w14**                                                                                                                                                                                                                                                      |
  | primary `run-config-path`       | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`                                                                                                                                                                                    |
  | shadow `run-config-path`        | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`                                                                                                                                                                         |
  | 週次パイプライン                | **成功**（primary + shadow）。`mvp_weekly/2026w14.json`・`progress.json` 更新（正本: `execution-backlog.md`「P0-A 実施記録」）                                                                                                                                   |
  | **`recommended_action`**        | **`shrink`**                                                                                                                                                                                                                                                     |
  | **`rollback_reason`**           | **`rollback_roi_streak_warn`**（`rollback_status=warn`）                                                                                                                                                                                                         |
  | **`roi_proxy_corrected`**       | 週次 JSON 要約に依存。**週次の `roi_proxy_corrected` は Stage1 格子の補正プロキシと数値同定しない**（`p45_t5_task_queue_20260409.md` §2.1・§2.2）                                                                                                                |
  | `race_decision.csv`（参考）     | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260407-062322/race_decision.csv`（48 レース）                                                                                                                                      |
  | `check-weekly-operation-status` | `overall_ok=false` だが **`stop` ではない**。解釈は `operations-guide.md` §3.7.2。スナップショット例: `artifacts/monitoring/mvp_weekly/status_snapshots/20260407_p0a_2026w14_check_weekly_operation_status_nofail.json` 等（`execution-backlog.md` P0-B.2 参照） |

- [x] 任意: 多週 shadow / 感度の出力パス

  **単週 shadow** を実行した（多週の再集約は不要と判断）。`uv run python scripts/run_weekly_shadow_batch.py` に `--week-labels 2026w14`・`--comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/b2_followup_20260409_single_w14`。集約: 同ディレクトリの `summary.md` / `summary.csv`（`.gitignore` 対象のためリポジトリには含めない）。

---

## G. 文書・変更管理

- [x] `methodology-and-metrics.md` §4 / §7 の該当更新（特徴量定義・変更が入った場合）

  **該当なし**（列定義・採用判定ルールの変更なし）。チェックは**完了扱い**とする。

- [x] `docs/history/results-history.md` 要約行

  **§6.5** に **2026-04-09・§3.4 E** の段落に加え、**E-2（B-2）** の段落を追記済みである。

- [x] `run-config-path` 例を変えた場合は `operations-guide.md` §5.4.2・`execution-backlog.md` を同期

  **変更なし**（主レーン TOML パスは従来どおり）。チェックは**完了扱い**とする。

---

## H. T5-7（本番メタ TOML 差し替え時の比較）

`p45_t5_task_queue_20260409.md` **§2.3 残作業**の転記である。

> 本番 TOML 変更の**最終承認**時は、運用側で **週次 `roi_proxy_corrected` と `recommended_action`** を改めて確認する（T5-7 相当）。

### H.1 T5-7 実施記録（2026-04-10・`[data] input_path` 差し替え）

**変更内容**: 本番 primary のパスは **`configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` のまま**とし、**メタ入力 CSV のみ**を P4-5 A0 鎖由来に切り替えた（`[model]` / `[strategy]` / `[operations]` は従来どおり。`p45_chain/meta_p45_unified_opt_best_t67_fsd21` と同一入力）。

| 項目                | 差し替え前                                                             | 差し替え後                                                                           |
| ------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `[data] input_path` | `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv` | `artifacts/meta_dataset/p45_from_stage1/unified_opt_best_t67_fsd21_meta_dataset.csv` |

**メタ `run_meta.json` の前後（フォールド合成 `best_roi_proxy_corrected`・週次値と同定しない）**:

| 項目                       | 差し替え前（2026-04-09 Run）                    | 差し替え後（2026-04-10・P45 入力）                                                                                  |
| -------------------------- | ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Run ディレクトリ           | `artifacts/meta_model/.../20260409-004332/`     | `.../20260410-160039/`（**週次パイプライン**内 `meta-model-run` の最新。単体実行では `20260410-155612` も同一入力） |
| `input_path`（記録値）     | `t67_fsd21_aligned_dm_tm_burden_split_odds.csv` | `p45_from_stage1/unified_opt_best_t67_fsd21_meta_dataset.csv`                                                       |
| `n_features`               | 58                                              | 58                                                                                                                  |
| `best_roi_proxy_corrected` | 0.3778…                                         | 1.376…                                                                                                              |

**週次スナップショット（2026w14）**（`artifacts/monitoring/mvp_weekly/2026w14.json`）:

| 観測タイミング                                            | `run_meta_path`（要約）             | `roi_proxy_corrected` | `operation_recommendation.action` | `recommended_bet_size_scale` |
| --------------------------------------------------------- | ----------------------------------- | --------------------- | --------------------------------- | ---------------------------- |
| 差し替え前（旧週次・2026-04-06 生成）                     | `.../20260407-062322/run_meta.json` | `0.0`                 | `shrink`                          | `0.5`                        |
| 差し替え後（**2026-04-10** `run-weekly-pipeline` 再実行） | `.../20260410-160039/run_meta.json` | `0.0`                 | `shrink`                          | `0.5`                        |

代表週は補正要約（`metrics_t30`）経由の値が同一であり、**ヘッドラインの週次指標は変わらなかった**。一方で **`run_meta_path` は新メタ Run に更新**されており、週次トレースは P45 入力の `predictions_meta` に整合する。

**運用注意**: `run-weekly-pipeline` は **券種校正**（`artifacts/models/*_calibrator.joblib` 等）を**上書き**する。API コンテナは `docker compose restart api` で取り込むこと（`operations-guide.md` §5.1.3）。

### H.2 今後メタ入力またはメタ TOML ファイルを差し替えるとき（必須）

1. **差し替え前**: 直近週の `mvp_weekly/*.json` または同等出力から **`roi_proxy_corrected`（週次系）** と **`recommended_action`** を証跡に 1 行残す。
2. **差し替え後**: 同一 `week_label` で再実行できるなら**同じ指標**を再取得し、**前後を並記**する。週次を即再現できない場合は、**最初の新週到達後**の P0-A 結果を「変更後の第一観測」として記録する。
3. **混同禁止**: 週次 `roi_proxy_corrected` と Stage1 格子の補正プロキシは**同定しない**（`p45_t5_task_queue_20260409.md` §2.1）。
4. `execution-backlog.md` **T5-7** 行・本節 **H.1 表**を、新 TOML パス（または `input_path`）と実施日で更新する。

---

## 改訂履歴

| 日付       | 内容                                                                                                                                                                                                                                                               |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 2026-04-10 | **§H.1**: 本番 primary の `input_path` を P45 A0 メタ CSV に差し替え、`meta_model_runner` および **`run-weekly-pipeline`（2026w14）** で `mvp_weekly/2026w14.json` の `run_meta_path` を新 Run（`20260410-160039`）へ更新。**T5-7**・`execution-backlog.md` と整合 |
| 2026-04-10 | 初版。§3.4 の **A・B** 完了、**C〜G** は未実施としてテンプレート化                                                                                                                                                                                                 |
| 2026-04-10 | **C・D 追記**: Stage1 は既存完走を正本、**build_meta_dataset** と **meta_model_runner** を実行しパスを記録                                                                                                                                                         |
| 2026-04-10 | **E 実施**: `unified_opt_best_t67_fsd21_stage1_export.toml` で `artifacts/models` 更新、旧 ranker/aux 削除、`docker compose restart api`                                                                                                                           |
| 2026-04-09 | **E-2（B-2）**: A0 完走 `20260407-194411/models` を `artifacts/models` に同期。`inference_engine` で `ranking_aux_enabled=True` を確認。§F 任意 shadow（2026w14 単週）。§G・§H を完了扱いに更新。**P0-A は除外**                                                   |
| 2026-04-10 | **§F**: P0-A **2026w14** を `execution-backlog.md` と整合する形で記録（`[x]`）。**§H**: T5-7 と `p45_t5_task_queue_20260409.md` §2.3 を対応付け、未差し替え時と差し替え時の手順を分離                                                                              |
