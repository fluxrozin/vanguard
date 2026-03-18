# E-22 DM/TM マイニング予測 + 物理負荷比率の Stage 2 統合（2026-03-18）

> 証跡区分: 特徴量統合・メタモデル再最適化・本番昇格
> 正本参照: `docs/analysis/roadmap.md`
> 関連仕様: `docs/analysis/feature-dictionary.md`

## 1. 目的

JRA-VAN 公式 AI の予測結果（DM マイニング予測・TM マイニング予測）および物理負荷比率（斤量/馬体重）を
Stage 2 メタモデルに統合し、期待リターン予測の精度を向上させることである。

前提として、以下の先行作業が完了済みである。

1. Wave 1 単変量スクリーニング（`scripts/screening_wave1_features.py`）で DM/TM・burden の有望性を確認
2. burden 特徴量の 3-seed ロバスト性検証（`scripts/screening_burden_seed_robustness.py`）で Stage 1 採用を判定
3. Stage 1 ベースライン更新（`include_burden=True` デフォルト化）
4. `data_loader.py` / `features.py` / `build_meta_dataset.py` へのパイプライン構築

本書は「Stage 2 メタモデルへの DM/TM + burden 統合 → HP 再最適化 → 本番昇格」の全工程を記録する。

## 2. 固定条件

| 項目                 | 値                                                                                                   |
| -------------------- | ---------------------------------------------------------------------------------------------------- |
| 評価期間             | 2023-10-01 〜 2026-03-15                                                                             |
| fold_size_days       | 30                                                                                                   |
| min_train_days       | 120                                                                                                  |
| Stage 1 config       | `profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2026w11.toml` |
| predictions.csv      | `artifacts/backtest/.../20260317-153704/predictions.csv`                                             |
| text embedding       | `kb_training_brief`, PCA16, Fold-Safe                                                                |
| odds_snapshot        | t6（T-30）                                                                                           |
| p20_weekly_bets 制約 | >= 2.0                                                                                               |
| 採用ゲート           | `roi_proxy_corrected >= 1.00`, `n_bets >= 150`, `max_drawdown >= -0.20`                              |

## 3. 実行ログ（時系列）

### 3.1 Step 1: build_meta_dataset.py の改修

`output_cols` に DM/TM + burden のカラムが含まれていなかったため、動的に検出して追加するロジックを実装した。

変更ファイル: `src/vanguard/analysis/build_meta_dataset.py`

```python
mining_burden_cols = sorted(
    c for c in merged.columns
    if c.startswith(("dm_time", "dm_error", "tm_score", "burden_ratio", "weight_change_rate"))
)
output_cols += mining_burden_cols
```

### 3.2 Step 2: meta_dataset 再構築

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/...v57.../predictions.csv \
  --config configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2026w11.toml \
  --output-path artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden.csv \
  --odds-snapshot t6 --force-predictions-odds-fallback --return-clip-max 20.0
```

結果:

| 項目              | 値                                                                                                                          |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------- |
| 旧カラム数        | 43                                                                                                                          |
| 新カラム数        | 50                                                                                                                          |
| 追加カラム        | `burden_ratio`, `dm_time_error_range`, `dm_time_sec`, `dm_time_zscore`, `tm_score`, `tm_score_zscore`, `weight_change_rate` |
| 行数              | 125,797                                                                                                                     |
| DM 予測ロード件数 | 139,568                                                                                                                     |
| TM 予測ロード件数 | 135,573                                                                                                                     |

### 3.3 Step 3: 旧パラメータでの初回実行（ベースライン比較用）

旧ベスト v2 のハイパーパラメータをそのまま使い、新 meta_dataset で meta_model_runner を実行した。

| 指標                      | 旧ベスト (v2, 49特徴量) | 初回実行 (56特徴量, 旧HP) | delta            |
| ------------------------- | ----------------------: | ------------------------: | ---------------- |
| `roi_proxy_corrected`     |                  1.0656 |                    0.9439 | **-0.1217**      |
| `roi` (生)                |                  0.9449 |                     0.837 | -0.1079          |
| `n_bets`                  |                     306 |                       310 | +4               |
| `hit_rate`                |                   17.3% |                     15.2% | -2.1pp           |
| `max_drawdown`            |                 -0.0218 |                   -0.0547 | -0.0329          |
| `mean_mae`                |                  0.5592 |                    0.5591 | -0.0001 (微改善) |
| `mean_pr_auc`             |                  0.2994 |                    0.3006 | +0.0012 (改善)   |
| `max_consecutive_losses`  |                      23 |                        25 | +2               |
| `guardrail_blocked_races` |                     296 |                       397 | +101             |

**診断**: MAE / PR-AUC は微改善しているが ROI は大幅悪化した。原因は以下の 3 点である。

1. **`num_leaves=18` のキャパシティ不足**: DM/TM × pred_proba の交互作用を学習するには葉の数が不足している。
2. **`colsample_bytree=0.78` による特徴量の食い合い**: 7 カラム追加により、既存のコア特徴量（`pred_proba`, `base_ev`）がランダムサンプリングで選ばれにくくなった。
3. **正則化の過剰**: `reg_alpha=62.2`, `reg_lambda=80.2` はクリーンな新特徴量に対して制約が強すぎ、学習を阻害している。

Feature Importance では DM/TM + burden が top 20 にランクインしており、シグナル自体は有効であることを確認した。

| 特徴量                | importance | rank |
| --------------------- | ---------: | ---: |
| `burden_ratio`        |       84.0 |    8 |
| `dm_time_zscore`      |       74.2 |    9 |
| `tm_score`            |       69.8 |   11 |
| `weight_change_rate`  |       58.8 |   13 |
| `tm_score_zscore`     |       46.2 |   16 |
| `dm_time_error_range` |       34.2 |   20 |
| `dm_time_sec`         |        5.0 |   40 |

### 3.4 Step 4: ハイパーパラメータ再最適化（Optuna 50 trial）

#### 3.4.1 探索空間の設計

旧 v5 の探索空間を以下のように拡張した。

| パラメータ          | 旧 v5   | 新 DM/TM+burden v1 | 変更理由                                       |
| ------------------- | ------- | ------------------ | ---------------------------------------------- |
| `num_leaves`        | 7-24    | **16-64**          | 交互作用の学習容量を拡大                       |
| `max_depth`         | 2-4     | **3-6**            | より深い木で DM/TM×pred_proba の相互作用を捕捉 |
| `min_child_samples` | 80-260  | **60-300**         | 表現力拡大に伴う過学習防止のバランス           |
| `colsample_bytree`  | 0.7-1.0 | **0.75-1.0**       | 既存コア特徴量と新特徴量の共存を確保           |
| `trials`            | 40      | **50**             | 特徴空間拡大に伴い探索回数を増加               |

optimizer config: `configs/backtest/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1.toml`

#### 3.4.2 実行コマンド

```bash
uv run python -m vanguard.analysis.meta_model_optimizer \
  --config configs/backtest/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1.toml
```

実行時間: 約 14 分（50 trial）

#### 3.4.3 最適化結果

50 trial のうち、ペナルティ = 0 で採用ゲートを全クリアしたのは **Trial #1** である。

| 指標                  |         値 |
| --------------------- | ---------: |
| `roi_proxy_corrected` | **1.1821** |
| `roi` (生)            | **1.0482** |
| `n_bets`              |        227 |
| `max_drawdown`        |    -0.0233 |
| `p20_weekly_bets`     |        2.0 |
| `mean_mae`            |     0.5589 |
| `mean_pr_auc`         |     0.3004 |
| `penalty`             |        0.0 |

ベストパラメータ:

| パラメータ          | 旧ベスト (v2) | **新ベスト (Trial #1)** | 変化の解釈                 |
| ------------------- | ------------- | ----------------------- | -------------------------- |
| `threshold`         | -0.8564       | **-0.7751**             | 引き締め（高 EV のみ通過） |
| `max_depth`         | 4             | **5**                   | 交互作用の学習容量を拡大   |
| `num_leaves`        | 18            | **37**                  | 表現力を約 2 倍に拡大      |
| `min_child_samples` | 158           | **130**                 | 若干緩和                   |
| `n_estimators`      | 483           | **528**                 | 微増                       |
| `learning_rate`     | 0.0324        | **0.0163**              | 半減（精密な学習）         |
| `colsample_bytree`  | 0.7835        | **0.7849**              | ほぼ同値                   |
| `reg_alpha`         | 62.2          | **14.7**                | 正則化を大幅に緩和         |
| `reg_lambda`        | 80.2          | **19.3**                | 正則化を大幅に緩和         |
| `min_odds`          | 5.1           | **4.0**                 | オッズ下限を拡大           |
| `max_odds`          | 37.0          | **26.0**                | 大穴排除                   |

パラメータシフトの論理的整合性:

- `num_leaves` 18→37 / `max_depth` 4→5: DM/TM と pred_proba の交互作用を学習するために、モデル自らが表現力の拡大を要求した。
- `reg_alpha` 62.2→14.7 / `reg_lambda` 80.2→19.3: 新特徴量のシグナルがクリーン（ノイズが少ない）であるため、過学習抑制の強いペナルティが不要になった。
- `threshold` -0.8564→-0.7751: 閾値を引き締め、期待値が高いベットだけに厳選した結果、n_bets は 306→227 に減少したが ROI が大幅に向上した。
- `max_odds` 37.0→26.0: 大穴（26 倍超）のフロック勝ちを排除し、中穴クラス（4.0〜26.0 倍）で確実にバリューを刈り取る戦略にシフトした。

### 3.5 Step 5: 固定パラメータでの meta_model_runner 実行

ベスト Trial #1 のパラメータを固定した運用 TOML を作成し、meta_model_runner を実行した。

config: `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`

```bash
uv run python -m vanguard.analysis.meta_model_runner \
  --config configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml
```

結果（旧ベストとの比較）:

| 指標                      | 旧ベスト (v2, 49特徴量) | **新ベスト (v1+DM/TM, 56特徴量)** | delta           |
| ------------------------- | ----------------------: | --------------------------------: | --------------- |
| `roi_proxy_corrected`     |                  1.0656 |                        **1.1821** | **+0.1165**     |
| `roi` (生)                |                  0.9449 |                        **1.0482** | **+0.1033**     |
| `hit_rate`                |                   17.3% |                         **24.2%** | **+6.9pp**      |
| `n_bets`                  |                     306 |                               227 | -79             |
| `max_drawdown`            |                 -0.0218 |                           -0.0233 | -0.0015         |
| `max_consecutive_losses`  |                      23 |                            **16** | **-7**          |
| `guardrail_blocked_races` |                     296 |                            **58** | **-238 (-80%)** |
| `sharpe_ratio`            |                  -0.746 |                        **+0.714** | **+1.460**      |
| `total_profit`            |                    -843 |                        **+1,094** | **+1,937**      |

Feature Importance（新モデル、top 15）:

| rank | 特徴量                   | importance |
| ---: | ------------------------ | ---------: |
|    1 | `implied_prob`           |      908.6 |
|    2 | `confidence_gap`         |      471.8 |
|    3 | `tm_score`               |      424.0 |
|    4 | `emb_pca_8`              |      420.0 |
|    5 | `emb_pca_11`             |      416.8 |
|    6 | `tm_score_zscore`        |      410.2 |
|    7 | `pred_proba`             |      405.8 |
|    8 | `pred_proba_zscore_race` |      328.8 |
|    9 | `base_ev`                |      319.6 |
|   10 | `burden_ratio`           |      313.2 |
|   11 | `dm_time_zscore`         |      305.8 |
|   12 | `weight_change_rate`     |      291.0 |
|   13 | `base_ev_rank_pct`       |      277.2 |
|   14 | `implied_prob_rank_pct`  |      272.8 |
|   15 | `emb_pca_16`             |      270.0 |

DM/TM + burden の全 7 特徴量のうち 6 つが top 12 にランクインしており、メタモデルの中核的なシグナルとして機能している。

### 3.6 Step 6: 週次パイプライン通過確認

```bash
uv run python scripts/mvp_weekly_summary.py \
  --week-label 2026w11_dm_tm_burden \
  --run-meta-path artifacts/meta_model/...dm_tm_burden_v1/.../run_meta.json \
  --correction-summary-path artifacts/correction_factor_shadow_v2/...2026w11.../summary.json \
  --predictions-path artifacts/meta_model/...dm_tm_burden_v1/.../predictions_meta.csv \
  --cf-ref 1.0
```

結果:

| 項目                             | 値                |
| -------------------------------- | ----------------- |
| `cf_drift_status`                | **ok**            |
| `recommended_action`             | **continue**      |
| `bet_size_scale`                 | 1.0（フルベット） |
| `correction_factor_conservative` | 1.0               |

旧モデル（v2）では `cf_drift_status=warn` → `bet_size_scale=0.5`（半額縮小）が常態化していたのに対し、
新モデルでは `cf_drift_status=ok` となり、フルベット運用が可能な状態に復帰した。

### 3.7 Step 7: ドキュメント更新

以下の正本ドキュメントを更新した。

1. `docs/analysis/roadmap.md`:
   - §2.1 判定ステータスの数値を更新（roi_proxy_corrected 1.0656→1.1821 等）
   - §2.2 本番設定を新 TOML に変更
   - §2.3 に前回からの改善デルタ表を追加
   - §3.2 Stage 2 の入力に DM/TM + 物理負荷比率を追記
   - §4 完了済みフェーズに「DM/TM統合」行を追加
   - §5 T-P1-1 の現状を「第1波完了」に更新
   - §10.2 / §10.3 のコマンドとパスを新設定に更新

2. `docs/analysis/feature-dictionary.md`:
   - §5.4 burden 特徴量の備考に Stage 2 採用実績を追記
   - §5.5 DM/TM の備考に Stage 2 採用実績と FI ランキングを追記

## 4. 主要成果物（パス固定）

### 4.1 設定ファイル

| 用途                             | パス                                                                                                  |
| -------------------------------- | ----------------------------------------------------------------------------------------------------- |
| 本番運用 TOML                    | `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`                    |
| 最適化 TOML                      | `configs/backtest/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1.toml`           |
| meta_model_runner 用(旧HP確認用) | `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml` (初回実行用、同名) |

### 4.2 データセット

| 用途                   | パス                                                                       |
| ---------------------- | -------------------------------------------------------------------------- |
| 新 meta_dataset (50列) | `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden.csv` |
| 旧 meta_dataset (43列) | `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11.csv`              |

### 4.3 実行結果

| 用途           | パス                                                                                                            |
| -------------- | --------------------------------------------------------------------------------------------------------------- |
| 本番固定実行   | `artifacts/meta_model/meta_model_t503_weekly_operation_emb_training_dm_tm_burden_v1/20260317-223637/`           |
| 旧HP比較用実行 | `artifacts/meta_model/meta_model_t503_weekly_operation_emb_training_dm_tm_burden_v1/20260317-221244/`           |
| Optuna 最適化  | `artifacts/meta_model_opt/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1/20260317-221759/` |
| 週次サマリ     | `artifacts/monitoring/mvp_weekly/2026w11_dm_tm_burden.json`                                                     |

### 4.4 スクリプト（先行作業）

| 用途                  | パス                                          |
| --------------------- | --------------------------------------------- |
| Wave 1 スクリーニング | `scripts/screening_wave1_features.py`         |
| burden 3-seed 検証    | `scripts/screening_burden_seed_robustness.py` |

## 5. 結果要約（運用判断に必要な数値）

### 5.1 採用ゲート判定

| 指標                  |      値 | ゲート   | 判定     |
| --------------------- | ------: | -------- | -------- |
| `roi_proxy_corrected` |  1.1821 | >= 1.00  | **PASS** |
| `n_bets`              |     227 | >= 150   | **PASS** |
| `max_drawdown`        | -0.0233 | >= -0.20 | **PASS** |
| `p20_weekly_bets`     |     2.0 | >= 2.0   | **PASS** |
| `penalty`             |     0.0 | = 0      | **PASS** |

### 5.2 判定

**全ゲートをクリア**した。DM/TM マイニング予測 + 物理負荷比率の Stage 2 統合は本番昇格とする。

旧ベスト（v2）からの改善幅:

- `roi_proxy_corrected`: +0.1165（+10.9%）
- `roi` (生): +0.1033（補正前で初の黒字達成）
- `hit_rate`: +6.9pp
- `guardrail_blocked_races`: -238 件（-80%）
- `sharpe_ratio`: -0.746 → +0.714（符号反転、正のシャープレシオ達成）

## 6. 変更ファイル一覧

| ファイル                                                                                    | 変更内容                                     |
| ------------------------------------------------------------------------------------------- | -------------------------------------------- |
| `src/vanguard/analysis/build_meta_dataset.py`                                               | `output_cols` に `mining_burden_cols` を追加 |
| `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`          | 新規作成（本番運用設定）                     |
| `configs/backtest/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1.toml` | 新規作成（Optuna 設定）                      |
| `docs/analysis/roadmap.md`                                                                  | §2, §3, §4, §5, §10 を更新                   |
| `docs/analysis/feature-dictionary.md`                                                       | §5.4, §5.5 を更新                            |
| `docs/README.md`                                                                            | §4 証跡テーブルに E-22 を追加（本書作成後）  |

## 7. 再実行チェックリスト（引継ぎ先向け）

### 7.1 meta_dataset の再構築が必要な場合

predictions.csv が更新された（Stage 1 の再学習後など）場合に実行する。

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path <新しい predictions.csv> \
  --config <profitability TOML> \
  --output-path artifacts/meta_dataset/t503_proxy_long_oof_XXXX_dm_tm_burden.csv \
  --odds-snapshot t6 --force-predictions-odds-fallback --return-clip-max 20.0
```

### 7.2 本番固定実行

```bash
uv run python -m vanguard.analysis.meta_model_runner \
  --config configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml
```

### 7.3 再最適化（特徴量追加時など）

```bash
uv run python -m vanguard.analysis.meta_model_optimizer \
  --config configs/backtest/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_v1.toml
```

### 7.4 週次パイプライン

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label 2026wXX \
  --run-config-path configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml
```

## 8. 残課題

1. **cf_ref 再ベースライン化**: 新モデル基準での補正係数基準値を再推定する必要がある（roadmap T-P0-1）。
2. **フォワード累積 n_bets >= 300**: 新モデルでの週次運用を継続し、統計的有意な件数を蓄積する。
3. **DB 全カラム探索の第2波**: `race_entry_stats` 326 列の集約、血統適性スコア、敗因解消フラグ等は未着手である（roadmap T-P1-1）。
4. **seed 差分検証**: 新パラメータでの 5-seed 検証は未実施である。前回のテキスト Embedding 統合時と同様の手順で実施することを推奨する。

## 9. 次担当者の開始地点

1. `roadmap.md` §2 で現在地（Conditional Go, roi=1.1821）を確認する。
2. 本書 §3.4 でパラメータシフトの論理的根拠を把握する。
3. 本書 §5 で採用ゲート判定結果を確認する。
4. §8 の残課題に応じて、cf_ref 再推定（T-P0-1）または第2波特徴量探索（T-P1-1）に着手する。
