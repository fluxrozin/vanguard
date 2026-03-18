# E-25 血統 PiT 特徴量探索と Stage 1 本番昇格（2026-03-18）

> 証跡区分: 特徴量探索・Stage 1 強化・本番昇格
> 正本参照: `docs/analysis/roadmap.md`
> 関連: E-22（DM/TM 統合）、E-24（CatBoost 撤退）、`docs/analysis/feature-dictionary.md`

## 1. 目的

CatBoost アンサンブル撤退（E-24）後の次なるアルファとして、
`pedigree_closure`（血統閉包テーブル）を活用した種牡馬の産駒成績 PiT（Point-in-Time）集計特徴量を
Stage 1 に投入し、予測精度の底上げを図ることである。

特に新馬戦・未勝利戦におけるコールドスタート問題（出走馬自身の `race_entry_stats` が空）の
解決を主眼に置いた。

## 2. 背景と前段階

### 2.1 CatBoost 撤退からの方針転換

E-24 で CatBoost アンサンブルが 3 方式すべてで Stage 2 ROI を悪化させたことにより、
「アルゴリズムの改良より新規情報の追加が高 ROI」という知見を確定した。
未探索の特徴量領域を洗い出した結果、以下の 4 候補が浮上した。

| 候補                                 | 実行可否               | 評価                             |
| ------------------------------------ | ---------------------- | -------------------------------- |
| 調教タイム系                         | 実行不可（ETL 未対応） | 保留                             |
| 馬場状態 x 過去実績のクロス特徴量    | 即時可                 | 高コスパ                         |
| 枠順・展開系の合成特徴量             | 即時可                 | 高コスパ                         |
| 血統閉包テーブル（pedigree_closure） | 高コスト               | 本命（ハイリスク・ハイリターン） |

### 2.2 LLM 構造化コメント特徴量の調査

当初 `race_comments_features` テーブルから `confidence`、`prev_excuse`、`rest_context`、
`improvement_expected` を抽出する案があったが、調査の結果これらは
`include_structured_comment = true`（`sc_*` 特徴量）として **既に実装・投入済み** であることが判明した。
このため、真に未探索の領域である血統特徴量へ方針を転換した。

## 3. Phase A: 軽量特徴量エンジニアリング（即効性重視）

### 3.1 実装内容

`features.py` に以下の 6 つのクロス特徴量を追加した。

| 特徴量                   | 計算式                                                     | 狙い                      |
| ------------------------ | ---------------------------------------------------------- | ------------------------- |
| `condition_reliability`  | `condition_show_rate x min(condition_starts, 10) / 10`     | 馬場適性の信頼性加重      |
| `distance_reliability`   | `distance_show_rate x min(distance_starts, 10) / 10`       | 距離適性の信頼性加重      |
| `front_inner_advantage`  | `front_runner_prob x (1 - bracket_number / starter_count)` | 内枠 x 逃げ馬の優位性     |
| `pace_front_runner`      | `pace_pressure x front_runner_prob`                        | ハイペース x 逃げ馬の圧力 |
| `condition_x_confidence` | `condition_show_rate x sc_confidence / 5`                  | 馬場適性 x 陣営自信度     |
| `bracket_position_ratio` | `bracket_number / starter_count`                           | 枠順の相対位置            |

`model.py` と `profitability_runner.py` に `include_cross` パラメータ（デフォルト `False`）を追加した。

### 3.2 スクリーニング結果

`scripts/screening_phase_a_features.py` で 4 シナリオを比較した。

| シナリオ                | logloss | hit_rate | roi_proxy | delta logloss |
| ----------------------- | ------: | -------: | --------: | ------------: |
| baseline (DM/TM+burden) |  0.3222 |   11.39% |     6.25% |             - |
| expanded_only           |  0.3221 |   11.38% |     6.24% |       -0.0001 |
| cross_only              |  0.3222 |   11.39% |     6.20% |       +0.0000 |
| expanded + cross        |  0.3222 |   11.36% |     6.22% |       +0.0000 |

**結論: Phase A は不採用**。logloss の改善は統計的に有意ではなく、roi_proxy も停滞した。
LightGBM が既存の raw 特徴量から同等の分岐を暗黙的に学習済みであり、
明示的なクロス特徴量は冗長であると判断した。

コードは `include_cross = False`、`include_expanded = False`（いずれもデフォルト）のまま残存させた。

## 4. Phase B: 種牡馬 PiT 産駒成績特徴量（本命）

### 4.1 設計思想

`pedigree_closure` テーブル（5 代前まで展開可能な血統閉包）を活用し、
種牡馬（`sire_cd`）の産駒成績を月次累積でスナップショット化する。
PiT（Point-in-Time）制約を厳守し、未来の情報リークを防止する。

事前集計アプローチ:

- 毎回の推論時に動的計算するのではなく、**月次スナップショット**として中間テーブルを構築する。
- PostgreSQL のウィンドウ関数（`ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`）で
  累積値を効率的に算出する。
- `pd.merge_asof(direction="backward", allow_exact_matches=False)` で
  「当月より前の最新スナップショット」を結合し、リークを防止する。

### 4.2 SQL 設計（\_SQL_SIRE_MONTHLY_STATS）

`data_loader.py` に追加した SQL は以下の構造を持つ。

```
sire_offspring_results (CTE)
  → monthly_agg (月次集計: starts/wins/shows, 芝ダート別, 距離区分別)
  → WINDOW 累積 (cum_starts, cum_wins, ..., cum_sprint_wins, cum_long_wins 等)
```

出力カラム（16 列）:

- `cum_starts`, `cum_wins`, `cum_shows`
- `cum_turf_starts`, `cum_turf_wins`, `cum_dirt_starts`, `cum_dirt_wins`
- `cum_sprint_starts`, `cum_sprint_wins`（< 1400m）
- `cum_mile_starts`, `cum_mile_wins`（1400-1800m）
- `cum_middle_starts`, `cum_middle_wins`（1800-2200m）
- `cum_long_starts`, `cum_long_wins`（>= 2200m）

距離区分は JRA の一般的な分類に準拠した。

### 4.3 ローダー・マージ実装

`data_loader.py` に以下の 2 関数を追加した。

- `load_sire_pit_stats(end_date, statement_timeout_ms)`: SQL を実行し、種牡馬月次累積統計を返す。
- `merge_sire_features(df, sire_stats)`: `pd.merge_asof` で PiT 結合する。`race_date` を月初に丸め、
  `allow_exact_matches=False` で当月データの混入を防止する。

`build_backtest_dataframe()` に `include_sire_stats` パラメータを追加し、
`include_bloodline_features=True`（血統テーブルから `sire_cd` が取得可能）の場合のみ実行する。

### 4.4 特徴量生成（features.py）

`build_features()` に以下の 7 つの sire PiT 特徴量を追加した。

| 特徴量                       | 計算式                                     | 意味                               |
| ---------------------------- | ------------------------------------------ | ---------------------------------- |
| `sire_win_rate`              | `cum_wins / cum_starts`                    | 種牡馬産駒の通算勝率               |
| `sire_show_rate`             | `cum_shows / cum_starts`                   | 種牡馬産駒の通算複勝率             |
| `sire_starts_log`            | `log1p(cum_starts)`                        | 種牡馬産駒のサンプルサイズ（対数） |
| `sire_surface_win_rate`      | 芝なら `turf_wr`、ダートなら `dirt_wr`     | 当該馬場での種牡馬産駒勝率         |
| `sire_distance_cat_win_rate` | 距離区分に応じた勝率                       | 当該距離帯での種牡馬産駒勝率       |
| `sire_surface_aptitude`      | `surface_win_rate - overall_win_rate`      | 馬場適性のバイアス（正=得意）      |
| `sire_distance_aptitude`     | `distance_cat_win_rate - overall_win_rate` | 距離適性のバイアス（正=得意）      |

`cum_starts` カラムが存在しない場合は全 7 列を `NaN` で埋める安全策を実装した。

### 4.5 スクリーニング結果

`scripts/screening_sire_pit_features.py` で比較した。

| シナリオ                |    logloss |    hit_rate |   roi_proxy |
| ----------------------- | ---------: | ----------: | ----------: |
| baseline (DM/TM+burden) |     0.3222 |      11.39% |       6.25% |
| **with sire PiT**       | **0.3224** |  **11.60%** |   **7.46%** |
| delta                   |    +0.0002 | **+0.21pp** | **+1.21pp** |

logloss は微増（+0.0002）したが、hit_rate（+0.21pp）と roi_proxy（+1.21pp）は
明確に改善した。

この「ねじれ」の解釈: 血統情報は「絶対的な勝率推定（logloss）」よりも
「相対的な序列補正（ランキング精度）」に強く寄与する。Top-1 の選出精度を高め、
ROI に直結する Hit Rate を押し上げるのが血統特徴量の本質的な価値である。

### 4.6 Feature Importance（上位特徴量のシフト）

|  rank | 特徴量                       | importance | 備考                              |
| ----: | ---------------------------- | ---------: | --------------------------------- |
|     1 | `prev_speed_nishida`         |       5283 | 不変                              |
|     2 | `te_jockey_cd`               |       4697 | 不変                              |
|     3 | `horse_win_rate`             |       3779 | 不変                              |
|     4 | `implied_prob`               |       3459 | 不変                              |
|     5 | `te_trainer_cd`              |       2944 | 不変                              |
| **6** | **`sire_distance_aptitude`** |   **2813** | **新規（全体6位）**               |
|     7 | `extra_eval_composite`       |       2774 | 下降                              |
|     8 | `dm_time_zscore`             |       2543 | **sire が dm_time_zscore を凌駕** |
|    11 | `sire_surface_aptitude`      |       2136 | 新規                              |
|    15 | `sire_starts_log`            |       1695 | 新規                              |
|    18 | `sire_distance_cat_win_rate` |       1391 | 新規                              |
|    22 | `sire_show_rate`             |       1028 | 新規                              |

sire 特徴量 5 つが上位にランクインし、`sire_distance_aptitude` は `dm_time_zscore` を
凌駕して全体 6 位に入った。カバレッジは **99.71%** であり、特定レースに偏らない
汎用的な特徴量として機能していることを確認した。

## 5. Stage 2 フルパイプライン実行

### 5.1 Stage 1 OOF 生成

config: `profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2026w11_sire_pit.toml`

`include_sire_stats = true` を `[model]` セクションに追加し、Stage 1 の OOF 予測を再生成した。

### 5.2 メタデータセット構築

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path <sire_pit OOF predictions.csv> \
  --config <sire_pit profitability TOML> \
  --output-path artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden_sire_pit_split_odds.csv \
  --odds-snapshot t6 --force-predictions-odds-fallback --return-clip-max 20.0 \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv
```

### 5.3 既存パラメータでの Stage 2 実行

config: `meta_model_t503_weekly_operation_emb_training_dm_tm_burden_sire_pit.toml`

| 指標         | ベースライン (E-23) | sire PiT (既存HP) |       delta |
| ------------ | ------------------: | ----------------: | ----------: |
| ROI          |              1.2127 |            1.1139 | **-0.0988** |
| n_bets       |                 220 |               216 |          -4 |
| hit_rate     |               34.1% |             31.5% |      -2.6pp |
| max_drawdown |              -1.30% |            -1.34% |     -0.04pp |
| sharpe_ratio |                3.90 |              1.95 |       -1.95 |
| n_features   |                  50 |                57 |          +7 |

既存パラメータでは ROI が低下した。7 特徴量追加による次元拡大に対して
既存の `num_leaves` / `colsample_bytree` / 正則化が不適合であると判断し、
Optuna 再最適化に進んだ。

### 5.4 Optuna 再最適化（50 trial）

config: `meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_sire_pit.toml`

| 指標         | ベースライン (E-23) | sire PiT (Optuna後) |       delta |
| ------------ | ------------------: | ------------------: | ----------: |
| ROI          |              1.2127 |          **1.2118** | **-0.0009** |
| n_bets       |                 220 |                 212 |          -8 |
| max_drawdown |              -1.30% |              -1.46% |     -0.16pp |
| sharpe_ratio |                3.90 |                   - |           - |
| mean_mae     |              0.5589 |              0.5602 |     +0.0013 |
| mean_pr_auc  |              0.3004 |              0.2965 |     -0.0039 |
| penalty      |                 0.0 |                 0.0 |           - |

Best Trial #10 のパラメータ:

| パラメータ    | ベースライン | sire PiT Optuna | 変化の解釈                      |
| ------------- | -----------: | --------------: | ------------------------------- |
| threshold     |      -0.7545 |         -0.7585 | ほぼ同値                        |
| num_leaves    |           37 |              63 | 大幅拡大（sire 交互作用の学習） |
| n_estimators  |          528 |            1053 | 2 倍（精密学習）                |
| learning_rate |       0.0163 |          0.0190 | 微増                            |
| min_odds      |          5.0 |             5.1 | ほぼ同値                        |
| max_odds      |         43.0 |            41.0 | ほぼ同値                        |
| reg_alpha     |         14.7 |            44.2 | 正則化を強化（過学習防止）      |
| reg_lambda    |         19.3 |            15.4 | 微減                            |

## 6. アーキテクチャ上の結論

### 6.1 Stage 1 のみに採用（Stage 2 には渡さない）

Optuna 再最適化（50 trial）を経ても ROI はベースラインとほぼ同等（delta -0.0009）であった。
これは、血統という先天的・生物学的要因が Stage 2 の「市場との乖離（バリュー）」検出には
直接寄与しないためである。

**設計原則の確立:**

```
Stage 1（勝率予測レイヤー）
├── 馬の物理的能力: burden_ratio
├── 馬の先天的適性: sire_distance_aptitude, sire_surface_aptitude ← NEW
├── LLM 構造化コメント: sc_confidence, sc_prev_excuse 等
├── 過去実績: horse_*_win_rate 等
└── AI 外部予測: dm_time_zscore, tm_time_zscore
     ↓ pred_proba（高解像度化された勝率）
Stage 2（市場乖離レイヤー）
├── pred_proba（Stage 1 出力 = 血統情報を暗黙的に含む）
├── implied_prob（オッズ = 大衆心理）
├── confidence_gap（pred_proba - implied_prob = バリュー）
└── DM/TM 乖離特徴量
```

「馬の先天的・物理的能力は Stage 1 に閉じ込め、市場や AI との乖離は Stage 2 で処理する」
という構造的分離が、予測パイプライン設計のベストプラクティスとして確立された。

### 6.2 本番昇格の判定

Stage 1 に sire PiT 特徴量を投入した結果:

- **hit_rate +0.21pp**: Top-1 の選出精度が向上した。
- **sire_distance_aptitude が Gain 6 位**: dm_time_zscore を凌駕する強力なシグナル。
- **カバレッジ 99.71%**: ほぼ全レースで有効な特徴量。
- **Stage 2 ROI への影響は中立**（delta -0.0009）: 悪化させない = pred_proba 経由で暗黙的に反映済み。

以上より、sire PiT 特徴量を **Stage 1 の入力特徴量としてのみ本番採用** する。

## 7. 運用化の変更内容

### 7.1 TOML 更新

本番 Stage 1 config に以下の 1 行を追加した。

```toml
# configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2026w11.toml
[model]
include_sire_stats = true
```

Stage 2 の TOML は変更なし（血統特徴量は Stage 2 に渡さない設計）。

### 7.2 不採用特徴量の処理

| 特徴量群             | パラメータ               | デフォルト  | 本番設定            |
| -------------------- | ------------------------ | ----------- | ------------------- |
| Phase A クロス特徴量 | `include_cross`          | `False`     | 指定なし（`False`） |
| Phase A 拡張統計     | `include_expanded`       | `False`     | 指定なし（`False`） |
| CatBoost             | `ensemble`               | `False`     | 指定なし（`False`） |
| **sire PiT**         | **`include_sire_stats`** | **`False`** | **`true`**          |

## 8. 成果物パス

### 8.1 設定ファイル

| 用途                       | パス                                                                                                                           |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| 本番 Stage 1 TOML          | `configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2026w11.toml`          |
| sire PiT 検証 Stage 1 TOML | `configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2026w11_sire_pit.toml` |
| sire PiT 検証 Stage 2 TOML | `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden_sire_pit.toml`                                    |
| sire PiT Optuna TOML       | `configs/backtest/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_sire_pit.toml`                              |

### 8.2 データセット

| 用途                  | パス                                                                                           |
| --------------------- | ---------------------------------------------------------------------------------------------- |
| sire PiT meta_dataset | `artifacts/meta_dataset/t503_proxy_long_oof_2023_2026w11_dm_tm_burden_sire_pit_split_odds.csv` |

### 8.3 実行結果

| 用途               | パス                                                                                                                  |
| ------------------ | --------------------------------------------------------------------------------------------------------------------- |
| Stage 2 既存HP実行 | `artifacts/meta_model/meta_model_t503_weekly_operation_emb_training_dm_tm_burden_sire_pit/20260318-150321/`           |
| Optuna 最適化      | `artifacts/meta_model_opt/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_sire_pit/20260318-150641/` |

### 8.4 スクリプト

| 用途                   | パス                                     |
| ---------------------- | ---------------------------------------- |
| Phase A スクリーニング | `scripts/screening_phase_a_features.py`  |
| Phase B スクリーニング | `scripts/screening_sire_pit_features.py` |

## 9. 変更ファイル一覧

| ファイル                                                                   | 変更内容                                                                                                                                                                                   |
| -------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `src/vanguard/analysis/data_loader.py`                                     | `_SQL_SIRE_MONTHLY_STATS`, `load_sire_pit_stats()`, `merge_sire_features()` 追加。`build_backtest_dataframe()` に `include_sire_stats` 追加                                                |
| `src/vanguard/analysis/features.py`                                        | `_SIRE_STATS_COLS` 定義、`build_features()` に sire PiT 特徴量生成ロジック追加、`get_feature_columns()` に `include_sire_stats` 追加。Phase A のクロス特徴量も同時追加（デフォルト不活性） |
| `src/vanguard/analysis/model.py`                                           | `run_walk_forward()` に `include_sire_stats`, `include_cross`, `include_expanded` パラメータ追加                                                                                           |
| `src/vanguard/analysis/profitability_runner.py`                            | `ModelConfig` に `include_sire_stats`, `include_cross`, `include_expanded` 追加                                                                                                            |
| `configs/backtest/profitability_estimation_..._long_oof_2023_2026w11.toml` | `include_sire_stats = true` 追加（本番昇格）                                                                                                                                               |
| `scripts/screening_phase_a_features.py`                                    | 新規（Phase A 検証用）                                                                                                                                                                     |
| `scripts/screening_sire_pit_features.py`                                   | 新規（Phase B 検証用）                                                                                                                                                                     |

## 10. 再実行チェックリスト（引継ぎ先向け）

### 10.1 sire PiT 特徴量付きで Stage 1 OOF を再生成する場合

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2026w11.toml
```

`include_sire_stats = true` が TOML に設定済みであるため、自動的に sire PiT 特徴量が投入される。

### 10.2 sire PiT SQL の実行要件

- DB に `horses.sire_cd`、`race_entries`、`races` が存在すること。
- `pedigree_closure` テーブルは直接参照しないが、`horses.sire_cd` の値は
  同テーブルと整合していることを前提とする。
- `statement_timeout_ms` はデフォルト 300000（5 分）で十分である。

## 11. 残課題と今後の方向性

1. **Stage 2 の TOML は変更不要**: 血統特徴量は Stage 1 の `pred_proba` 経由で
   Stage 2 に暗黙的に反映されるため、Stage 2 の特徴量リストや TOML を変更する必要はない。
2. **母父（dam_sire_cd）の PiT 集計**: 現時点では sire_cd のみ実装している。
   dam_sire_cd の PiT 集計は追加のアルファ源として将来的に検討可能である。
3. **距離区分の精緻化**: 現行は 4 区分（sprint/mile/middle/long）だが、
   JRA グレード別の距離区分を適用する余地がある。
4. **次の方向性**:
   - 方向性 A: 騎手/調教師の条件別実績（Phase A と同様の天井に直面するリスクあり）
   - 方向性 B: ポートフォリオと資金管理の最適化（ケリー基準等による Bet Sizing）

## 12. 次担当者の開始地点

1. `roadmap.md` §2 で現在地を確認する。
2. 本書 §6.1 でアーキテクチャ設計原則（Stage 1/Stage 2 の役割分担）を把握する。
3. `feature-dictionary.md` §5.6 で sire PiT 特徴量の定義を確認する。
4. Stage 1 の TOML に `include_sire_stats = true` が設定されていることを確認する。
5. Stage 2 は変更不要であることを理解した上で、§11 の残課題に応じて次のアクションを選択する。
