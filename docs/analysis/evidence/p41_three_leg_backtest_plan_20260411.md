# P4-1 フォロー: LightGBM + XGBoost + CatBoost 3 脚オフライン大規模バックテスト計画

## 0. 位置づけ

- **目的**: P4-1 で実装・手順正本化まで完了した **3 モデル加重ブレンド**について、**実数値での Stage A / Stage B 評価**を揃え、本番候補（重み・副系ハイパラ・`ranking_aux` 併用方針）を選ぶ。
- **トラック状態**: P4-1 は **完了のまま**とする（`future-work-track.md` §3.3）。本書は **任意研究バッチ**の実行計画であり、トラック再オープンではない。
- **正本（重み定義・評価）**: [`p41_t1_3_ensemble_design_20260411.md`](p41_t1_3_ensemble_design_20260411.md)、[`p41_t1_4_ratio_optimization_20260411.md`](p41_t1_4_ratio_optimization_20260411.md)、[`methodology-and-metrics.md`](../../spec/methodology-and-metrics.md) §2.3・§3.1。

## 1. 前提と制約

### 1.1 TOML キー（3 脚時）

- `ensemble = true`
- `ensemble_include_xgboost = true`
- `ensemble_lgbm_weight` → LGBM のブレンド重み `w_lgb`
- `ensemble_catboost_share_of_secondary` → 副系質量 `(1 - w_lgb)` のうち Cat が占める割合 `s`
- 実効重み: `w_cat = (1 - w_lgb) * s`, `w_xgb = (1 - w_lgb) * (1 - s)`（`_ensemble_tree_weights` と同義）
- `xgboost_params` / `catboost_params`: 未指定なら `model.py` の `_build_xgb_classifier` / Cat 既定に従う。副系の深度は **LGBM の `lgbm_params` と揃えるかどうか**をフェーズ 0 で固定する（下記 §3.1）。

### 1.2 T1-5（`ModelConfig`）

- 副系が正の重みを持つとき `w_lgb >= w_cat` かつ `w_lgb >= w_xgb`（同値可）。
- 格子を機械生成する場合は、上式を満たさない組み合わせを除外すること。

等価条件（`s` を 0〜1 とすると）: `w_lgb >= (1 - w_lgb) * max(s, 1 - s)`。

### 1.3 `ranking_aux` と推論バンドル

- **`ranking_aux` オン**のままでは、既知制約どおり **推論用ツリーアンサンブル成果物を保存しない**経路が残る（`future-work-track.md` §3.0a）。
- **推論バンドル（T1-6）の実ファイル検証**を同一バッチに含めるなら、**サブラン**で `ranking_aux_mode = "none"`（または weight 0 相当の無効化が契約上可能ならそれ）を切った設定を **別セル**として計画に含める。
- **本番近似の主評価**（`selection_score`・運用フラグ）は、合議のうえ **現行本番どおり `ranking_aux` オン**を正とし、バンドル検証だけオフに分離してよい。

### 1.4 コスト

- 1 Run あたり学習は **2 脚比でおおむね 1.5〜3 倍**になりうる（[`p41_t1_xgboost_adoption_memo_20260410.md`](p41_t1_xgboost_adoption_memo_20260410.md) §3）。
- `profitability_runner` は **DB 負荷・ディスク（`artifacts/backtest`）**が大きい。格子サイズは段階的に広げる。

## 2. ベースライン設定（固定するもの）

次は **セル間で変えない**ことを推奨する（公平比較）。

| 項目               | 推奨正本                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 特徴量・期間・fold | 本番 Stage1 に近い TOML を 1 本選びコピーする。例: [`configs/backtest/unified_opt_best_t67_fsd21.toml`](../../../configs/backtest/unified_opt_best_t67_fsd21.toml) の `[run]` / `[period]` / `[model]` のオプション列（`structured_comment_ablation` 等は本番合議どおり）。c02 レーンで比較するなら [`p44_c02_adoption_section34_20260411.md`](p44_c02_adoption_section34_20260411.md) の high_n_cell TOMLを母型とする。 |
| 戦略グリッド       | 初回は **1×1**（例: EV 0.30・スリッページ 3% のみ）で「件数・ROI の足場」を確認してから、本番相当の多セルに拡張する。                                                                                                                                                                                                                                                                                                    |
| seed               | `[run].seed` 固定（例: 42）。                                                                                                                                                                                                                                                                                                                                                                                            |
| キャリブ           | 本番 TOML に合わせる（例: `calibration_method = "none"` のままならそのまま）。                                                                                                                                                                                                                                                                                                                                           |

**対照系（必須）**

1. **2 脚**: 同一 TOML で `ensemble_include_xgboost = false`（既存 P2-4 系と同型）。`ensemble_lgbm_weight` は本番に近い値（例: 0.98）を 1 本以上。
2. **LGBM のみ**: `ensemble = false` を 1 本（任意だが退化確認に有効）。

## 3. フェーズ設計

### フェーズ 0 — スモーク（1〜3 Run）

- **目的**: 3 脚が `profitability_runner` で完走し、`run_meta.json`・`predictions.csv` が期待どおり得られること。
- **コミット済みスモーク TOML（戦略 1×1・`load_config` は CI で検証）**: [`configs/backtest/ensemble_three_leg/unified_opt_best_t67_fsd21_three_leg_phase0_w090_s050.toml`](../../../configs/backtest/ensemble_three_leg/unified_opt_best_t67_fsd21_three_leg_phase0_w090_s050.toml)
- **実行例**:

  ```bash
  uv run python -m vanguard.analysis.profitability_runner \
    --config configs/backtest/ensemble_three_leg/unified_opt_best_t67_fsd21_three_leg_phase0_w090_s050.toml \
    --output-root artifacts/backtest
  ```

- **格子 TOML 生成（出力 `*.toml` は `.gitignore`）**: `uv run task analysis:generate-ensemble-three-leg-configs`（`--strategy-1x1` で試行縮小、`--two-leg-only` で 2 脚のみ）。`manifest.csv` は生成先に残る。
- **重み例**: `ensemble_lgbm_weight = 0.9`、`ensemble_catboost_share_of_secondary = 0.5` → **0.9 / 0.05 / 0.05**。
- **確認**: structlog に副系学習時間、`ModelConfig` 検証エラーなし、ディスク容量。

### 順次オーケストレーション（推奨）

- **`scripts/run_ensemble_three_leg_pipeline.py`**（task: `analysis:ensemble-three-leg-pipeline`）で **phase0 → screening → generate → phase2** を順に実行できる。
- **既定 `--steps`**: `screening,generate`（重い `phase0` / `phase2` は明示指定）。
- **`--dry-run`**: 各ステップのコマンドを structlog に出すのみ（`phase2` は manifest 未生成時は警告してスキップ）。
- **phase2**: `--phase2-limit N`（先頭 N 行）または `-1` で manifest 全行。既定 `0` は実実行をスキップ（`--dry-run` 時は全行分のコマンドを表示）。

### フェーズ 1 — Stage A 粗絞り（試行数多めでも比較的軽い経路）

- **指標**: `run_walk_forward` 集約の **`mean_logloss_calibrated`**（および必要なら生 logloss）。`methodology-and-metrics.md` §2.3。
- **手段（いずれかまたは併用）**:
  - **A1（実装済み）**: `scripts/screening_ensemble.py` に **`--include-xgboost`**（3 脚）と **`--catboost-share-grid`**（省略時 0.3 / 0.5 / 0.7）を追加済み。T1-5 を満たさない `(w_lgb, s)` は自動スキップ。例:

    ```bash
    uv run task analysis:screening-ensemble -- \
      --include-xgboost \
      --lgbm-weights 0.7 0.8 0.9 0.92 0.94 0.96 0.98 \
      --catboost-share-grid 0.3 0.5 0.7 \
      --output-dir artifacts/feature_exploration/ensemble_screening_3leg
    ```

  - **A2**: 狭い期間・大きめ `fold_size_days` の `profitability_runner` 専用ミニ TOML を数本だけ回し、ログから fold 平均 logloss を手集計する（スクリプト経路を使わない場合）。

- **推奨一次格子（T1-4 の例に沿う）**:
  - `ensemble_lgbm_weight`: **0.70, 0.80, 0.85, 0.90, 0.92, 0.94, 0.96, 0.98**（2 脚実績の高 LGBM 帯を優先）。
  - `ensemble_catboost_share_of_secondary`: **0.3, 0.5, 0.7**（副系内で Cat 寄り / 均等 / XGB 寄り）。
  - §1.2 の制約で落ちる組はスキップ。セル数は最大 **8×3 = 24**、実際は制約でやや減る。

### フェーズ 2 — Stage B 本評価（`profitability_runner` 本番相当）

- **指標**: `selection_score`、§3.1 のゲート（`min_bets`、ROI、DD 等）。`p41_t1_4_ratio_optimization_20260411.md` の Stage B。
- **手順**:
  1. フェーズ 1 で **上位 K セル**（例: K = 5〜8）を選ぶ。タイブレークは `mean_logloss_calibrated` 昇順＋運用側の副系解釈。
  2. 各セルで **本番相当の `[strategy]` グリッド**（または段階的に 1×1 → フル）を実行。
  3. 各 Run の `run_meta.json` パス・`decision`・主要シナリオを証跡表に記録する（本書 §5 テンプレ）。

### フェーズ 3 — 任意の深掘り

- **OOF スタッキング**（`ensemble_oof_stacking`）: 単純ブレンドと同セルで **別 Run** とし、コストとゲートを比較。
- **副系ハイパラ**: `catboost_params` / `xgboost_params` を LGBM に揃えた 1 点から、iterations / depth だけ小さな格子を追加（試行数爆発に注意）。
- **メタ鎖**: Stage1 の `predictions.csv` を差し替えた **メタ再学習**が必要なら、P4-5 の `p45_run_step3_meta_chain.py` パターンに倣い、**入力 CSV の正本**を証跡に固定する。

## 4. 成果物と運用上の注意

- **出力ルート**: `artifacts/backtest/<run_name>/<timestamp>/` をセルごとに分ける。`[run].name` に `t67_3leg_w090_s050` のように **重みを識別子に含める**。
- **`artifacts/models`**: 完走のたびに **canonical が上書き**されうる。本番整合が必要な Run では、採用確定後にモデルを退避する（`execution-backlog.md`・`operations-guide.md` §5.1 の注意と同旨）。
- **品質**: スクリプトや生成 TOML をリポジトリに載せる場合は `uv run task quality` を通す。

## 5. 証跡（2026-04-16 Stage A + Stage B 1×1、2026-04-17 本番相当グリッド完走）

### 5.1 Stage B 本番相当グリッド（PASS 6 セルのみ・完走）

- **目的**: §3 フェーズ 2 手順 2（1×1 の次に **本番 `[strategy]`**（`ev_thresholds` 6 段 × `odds_slippage_rates` 5 段・単勝）で再評価する）。
- **生成**: `generate_ensemble_three_leg_profitability_configs.py` の **`--only-run-names`** で 6 `run_name` のみを `configs/backtest/generated_ensemble_three_leg_pass_full_strategy/` に出力（TOML は `.gitignore`）。
- **実行**: **2026-04-17** `run_ensemble_three_leg_pipeline.py --steps phase2 --manifest .../manifest.csv` を完走（ログ **`artifacts/logs/ensemble_three_leg_pass_full_strategy_20260417.log`**、`EXIT_CODE:0`）。各 Run の `run_meta.json` を下表に同期した。

| run_name                                    | decision | reasons（`run_meta.json`） | run_dir（本 Run）                                                              |
| ------------------------------------------- | -------- | -------------------------- | ------------------------------------------------------------------------------ |
| `unified_opt_best_t67_fsd21_3leg_w090_s030` | PASS     | （なし）                   | `artifacts/backtest/unified_opt_best_t67_fsd21_3leg_w090_s030/20260417-155440` |
| `unified_opt_best_t67_fsd21_3leg_w092_s050` | FAIL     | 件数不足: 101 < 150        | `artifacts/backtest/unified_opt_best_t67_fsd21_3leg_w092_s050/20260417-160725` |
| `unified_opt_best_t67_fsd21_3leg_w094_s030` | FAIL     | 件数不足: 106 < 150        | `artifacts/backtest/unified_opt_best_t67_fsd21_3leg_w094_s030/20260417-161901` |
| `unified_opt_best_t67_fsd21_3leg_w094_s050` | FAIL     | 件数不足: 101 < 150        | `artifacts/backtest/unified_opt_best_t67_fsd21_3leg_w094_s050/20260417-163103` |
| `unified_opt_best_t67_fsd21_3leg_w094_s070` | FAIL     | 件数不足: 101 < 150        | `artifacts/backtest/unified_opt_best_t67_fsd21_3leg_w094_s070/20260417-164316` |
| `unified_opt_best_t67_fsd21_3leg_w096_s050` | FAIL     | 件数不足: 104 < 150        | `artifacts/backtest/unified_opt_best_t67_fsd21_3leg_w096_s050/20260417-165502` |

**解釈メモ（フルグリッド）**: グリッド全体のなかで **selection_score 最大のシナリオ**が選ばれると、1×1 時より **`n_bets` が `min_bets=150` を下回る**ケースが多く、FAIL 理由が **件数不足**に集中した。`w090_s030` のみゲートを満たした。

### 5.2 Stage A（`ensemble_screening_summary.csv`）と Stage B 1×1（全 21 セル）

Stage A は `2023-06-01`〜`2026-03-09`・3 脚シナリオはいずれも LGBM のみより `logloss_cal` が低い（改善）。Stage B 1×1 は `ev_thresholds=[0.30]`・`odds_slippage_rates=[0.03]`・単勝のみ。採用ゲートは母 TOML `[acceptance]`（`min_roi=1.03` 等）。

| cell_id                                   | w_lgb | s   | w_cat | w_xgb | ranking_aux | Stage A logloss_cal | Stage B 1×1 | run_dir (1×1 代表)                       |
| ----------------------------------------- | ----- | --- | ----- | ----- | ----------- | ------------------- | ----------- | ---------------------------------------- |
| unified_opt_best_t67_fsd21_3leg_w094_s070 | 0.94  | 0.7 | 0.042 | 0.018 | blend       | 0.211833            | PASS        | `artifacts/backtest/.../20260417-000022` |
| unified_opt_best_t67_fsd21_3leg_w092_s050 | 0.92  | 0.5 | 0.04  | 0.04  | blend       | 0.211904            | PASS        | `artifacts/backtest/.../20260416-230849` |
| unified_opt_best_t67_fsd21_3leg_w094_s050 | 0.94  | 0.5 | 0.03  | 0.03  | blend       | 0.211983            | PASS        | `artifacts/backtest/.../20260416-234443` |
| unified_opt_best_t67_fsd21_3leg_w090_s030 | 0.9   | 0.3 | 0.03  | 0.07  | blend       | 0.211988            | PASS        | `artifacts/backtest/.../20260416-221657` |
| unified_opt_best_t67_fsd21_3leg_w096_s050 | 0.96  | 0.5 | 0.02  | 0.02  | blend       | 0.212165            | PASS        | `artifacts/backtest/.../20260417-002434` |
| unified_opt_best_t67_fsd21_3leg_w094_s030 | 0.94  | 0.3 | 0.018 | 0.042 | blend       | 0.212233            | PASS        | `artifacts/backtest/.../20260416-233256` |

_残り 15 セル_: いずれも Stage B 1×1 は FAIL。詳細は `artifacts/logs/ensemble_three_leg_full_pipeline_20260416.log` の `利益見積もりラン完了` を参照する。

**解釈メモ**: LGBM 重みが低いセル（0.70〜0.85 帯）は Stage A で logloss が良くても、1×1 の ROI ゲートで FAIL になりやすい。PASS は **0.90〜0.96 帯**に集中する。

## 6. バックログ索引

- 週次キューでの位置づけ: **`docs/guide/execution-backlog.md`** の **M6 フォロー**（P0 安定時・DB 窓の空いた週に着手）。
- 本計画の改訂時は、格子や採否結果を本ファイルに集約し、要約のみ `results-history.md` へ反映するかどうかは運用合議とする。

## 7. 改訂履歴

| 日付       | 内容                                                                                                                                                                                                                                                                                    |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-11 | 初版（3 脚オフライン大規模バックテスト計画）                                                                                                                                                                                                                                            |
| 2026-04-11 | フェーズ 1 **A1**: `screening_ensemble.py` の 3 脚 CLI・T1-5 スキップ・証跡 JSON/CSV 拡張                                                                                                                                                                                               |
| 2026-04-11 | フェーズ 0: `ensemble_three_leg/` スモーク TOML・`generate_ensemble_three_leg_profitability_configs.py`・task `analysis:generate-ensemble-three-leg-configs`                                                                                                                            |
| 2026-04-11 | `run_ensemble_three_leg_pipeline.py`・task `analysis:ensemble-three-leg-pipeline`（順次実行・`--dry-run` / `--steps` / `--phase2-limit`）                                                                                                                                               |
| 2026-04-17 | **§5**: Stage A+B 1×1 完走（`ensemble_three_leg_full_pipeline_20260416.log`）。**§5.1**: PASS 6 セル・本番相当 `[strategy]` phase2 完走（`ensemble_three_leg_pass_full_strategy_20260417.log`）・`run_meta.json` 同期表。`future-work-track.md` §3.4・`results-history.md` §6.11 と整合 |
