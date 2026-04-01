# Vanguard 特徴量辞書

> 移行中注記: 本書の統合先は `docs/spec/methodology-and-metrics.md` である。最新の正本は統合先を参照すること。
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

本書は Vanguard の学習・推論で使用する特徴量を、実装根拠付きで定義する正本である。  
一次根拠は `src/vanguard/analysis/features.py` と `src/vanguard/analysis/data_loader.py` である。

## 2. 生成フロー

1. `build_backtest_dataframe()` が DB から結合済みデータを作る
2. `build_features()` が派生特徴量を生成する
3. `get_feature_columns()` が学習投入列を返す
4. `get_target_encoding_columns()` が Target Encoding 列を追加する

## 3. ベース特徴量（`get_feature_columns()`）

### 3.1 horse stats（馬の時点統計）

| 特徴量                    | 意味                     | 主な由来/算出                 |
| ------------------------- | ------------------------ | ----------------------------- |
| `horse_win_rate`          | 馬の勝率                 | `race_entry_stats` の時点統計 |
| `horse_show_rate`         | 馬の複勝率（3着内率）    | `race_entry_stats`            |
| `horse_total_starts`      | 馬の通算出走数           | `race_entry_stats`            |
| `horse_front_runner_prob` | 逃げ/先行寄りで走る確率  | `race_entry_stats`            |
| `horse_course_show_rate`  | 当該コースでの複勝率     | `race_entry_stats`            |
| `horse_course_starts`     | 当該コースでの出走数     | `race_entry_stats`            |
| `horse_race_count`        | 集計時点での累積レース数 | `race_entry_stats`            |

### 3.2 jockey（騎手統計）

| 特徴量                   | 意味                   | 主な由来/算出      |
| ------------------------ | ---------------------- | ------------------ |
| `jockey_career_win_rate` | 騎手の通算勝率         | `race_entry_stats` |
| `jockey_career_starts`   | 騎手の通算騎乗数       | `race_entry_stats` |
| `jockey_year_win_rate`   | 当年の騎手勝率         | `race_entry_stats` |
| `jockey_year_starts`     | 当年の騎手騎乗数       | `race_entry_stats` |
| `jockey_course_win_rate` | 当該コースの騎手勝率   | `race_entry_stats` |
| `jockey_course_starts`   | 当該コースの騎手騎乗数 | `race_entry_stats` |

### 3.3 trainer（調教師統計）

| 特徴量                    | 意味               | 主な由来/算出      |
| ------------------------- | ------------------ | ------------------ |
| `trainer_career_win_rate` | 調教師の通算勝率   | `race_entry_stats` |
| `trainer_career_starts`   | 調教師の通算出走数 | `race_entry_stats` |

### 3.4 previous race（前走特徴）

| 特徴量               | 意味                     | 主な由来/算出                        |
| -------------------- | ------------------------ | ------------------------------------ |
| `prev_position`      | 前走着順                 | `v_horse_previous_races`             |
| `prev_last_3f`       | 前走上がり3Fタイム       | `v_horse_previous_races`             |
| `prev_speed_nishida` | 前走の西田式スピード指数 | `v_horse_previous_races`             |
| `interval_days`      | 前走から今回までの日数   | `v_horse_previous_races` / `derived` |

### 3.5 race condition（レース条件）

| 特徴量           | 意味            | 主な由来/算出          |
| ---------------- | --------------- | ---------------------- |
| `distance`       | レース距離（m） | `race_entries`/`races` |
| `starter_count`  | 出走頭数        | `race_entries`         |
| `bracket_number` | 枠番            | `race_entries`         |
| `horse_number`   | 馬番            | `race_entries`         |
| `impost_weight`  | 斤量            | `race_entries`         |

### 3.6 physical（馬体・属性）

| 特徴量               | 意味                   | 主な由来/算出                                |
| -------------------- | ---------------------- | -------------------------------------------- |
| `body_weight`        | 馬体重                 | `race_entries`                               |
| `signed_weight_diff` | 馬体重増減（符号付き） | `weight_diff` と `weight_diff_sign` から生成 |
| `horse_age`          | 馬齢                   | `race_entries`                               |

### 3.7 DM / discourse / interactions（評価・交互作用）

| 特徴量                        | 意味                              | 主な由来/算出                                                                                                   |
| ----------------------------- | --------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `post_dm_rank`                | 事前DM予想順位                    | `race_entries`/補助テーブル                                                                                     |
| `discourse_eval_ord`          | ~~競馬ブック談話評価の序数化~~    | **モデル入力から除外（2026-03-30）**: 重要度 0。`build_features()` で算出は維持（派生元）                       |
| `nk_stable_eval_ord`          | ~~netkeiba厩舎評価の序数化~~      | **モデル入力から除外（2026-03-30）**: 重要度 0。同上                                                            |
| `nk_training_eval_ord`        | ~~netkeiba調教評価の序数化~~      | **モデル入力から除外（2026-03-30）**: 重要度 0。同上                                                            |
| `extra_eval_composite`        | ~~評価系3項目の合成スコア~~       | **モデル入力から除外（2026-03-30）**: 重要度 0。派生特徴量（`extra_eval_vs_market` 等）の中間値として算出は維持 |
| `extra_eval_vs_market`        | 評価合成と市場評価のギャップ      | `extra_eval_composite` とオッズ系から生成                                                                       |
| `extra_eval_x_odds_rank`      | 評価合成×オッズ順位の交互作用     | `build_features()` で生成                                                                                       |
| `jockey_course_edge`          | 騎手コース適性の優位度            | 騎手成績とコース文脈の交互作用                                                                                  |
| `front_runner_short_straight` | 先行脚質×短直線コースの適合度     | `horse_front_runner_prob` とコース種別の交互作用                                                                |
| `ability_vs_market`           | 能力推定と市場確率のギャップ      | 統計特徴と `implied_prob` の差分系                                                                              |
| `track_type`                  | 芝/ダート等のコース種別エンコード | `track_cd` から生成                                                                                             |
| `track_condition_ord`         | 馬場状態の序数化                  | `track_condition_cd` をマップ                                                                                   |
| `sex_encoded`                 | 性別コードの数値化                | `horse_sex_cd` をマップ                                                                                         |

### 3.8 synthetic（合成特徴量、`include_synthetic=True`）— 2026-03-30 新設

`get_feature_columns(include_synthetic=True)` で追加される合成特徴量群。DB の未使用高充填カラムから派生させたものであり、既存の DB 統計カラムへの依存がないため情報漏洩リスクが低い。

| 特徴量                | 意味                                   | 主な由来/算出                                                                       | 充填率の根拠                     |
| --------------------- | -------------------------------------- | ----------------------------------------------------------------------------------- | -------------------------------- |
| `weather_ord`         | 天候コードの序数化（晴→良→…→大雨）     | `races.weather_cd` を `_WEATHER_ORD_MAP` でマップ                                   | `weather_cd` 充填率 95%+         |
| `running_style_ord`   | 脚質コードの序数化（逃→先→差→追→自在） | `race_entries.running_style_type` を `_RUNNING_STYLE_ORD_MAP` でマップ              | `running_style_type` 充填率 92%+ |
| `market_consensus`    | レース内インプライド確率の標準偏差     | `implied_prob` の race 内 `std()`。市場の合意度（低い=混戦、高い=本命集中）を数値化 | `implied_prob` 由来（オッズ）    |
| `odds_deviation`      | 対数オッズのレース平均からの偏差       | `log_odds - mean(log_odds per race)`。レース文脈内での相対的なオッズ位置            | `log_odds` 由来（オッズ）        |
| `weight_per_distance` | 斤量÷距離（負荷密度）                  | `impost_weight / distance`。長距離での斤量影響を正規化                              | 両カラムとも充填率 99%+          |

**モデル影響（2026-03-30 バックテスト）**: 追加前後で **ROI 1.38→1.82（+32%）、Sharpe 3.98→10.95（+175%）**を達成。重要度ランキングで `running_style_ord` が 2 位、`odds_deviation` が 5 位、`market_consensus` が 6 位に浮上した。

**有効化方法**: `profitability_runner.py` の `ModelConfig` で `include_synthetic = true` を指定するか、バックテスト TOML の `[model]` セクションに `include_synthetic = true` を記述する。

## 4. オプション特徴量

### 4.1 odds（`include_odds=True`）

| 特徴量            | 意味                             | 主な由来/算出                     |
| ----------------- | -------------------------------- | --------------------------------- |
| `log_odds`        | 単勝オッズの対数変換             | `odds_t30` など時点オッズから生成 |
| `popularity`      | 人気順位                         | DBの人気列                        |
| `implied_prob`    | オッズ由来の市場インプライド確率 | `1 / odds`（必要に応じ補正）      |
| `odds_rank_ratio` | オッズ順位の相対化値             | 人気順位を頭数で正規化            |

### 4.2 expanded stats（`expanded=True`）

| 特徴量                      | 意味                                | 主な由来/算出                 |
| --------------------------- | ----------------------------------- | ----------------------------- |
| `horse_condition_show_rate` | 馬場状態マッチ時の複勝率            | `race_entry_stats` 条件別集計 |
| `horse_condition_starts`    | 馬場状態マッチ時の出走数            | `race_entry_stats`            |
| `horse_distance_show_rate`  | 距離帯マッチ時の複勝率              | `race_entry_stats`            |
| `horse_distance_starts`     | 距離帯マッチ時の出走数              | `race_entry_stats`            |
| `horse_distance_win_rate`   | 距離帯マッチ時の勝率                | `race_entry_stats`            |
| `horse_turn_show_rate`      | 右回り/左回りマッチ時の複勝率       | `race_entry_stats`            |
| `horse_turn_starts`         | 右回り/左回りマッチ時の出走数       | `race_entry_stats`            |
| `horse_total_prize_log`     | 累積賞金の対数変換                  | 賞金列を log 変換             |
| `condition_vs_overall`      | 馬場適性の相対優位（条件別 - 全体） | 条件別成績と全体成績の差      |
| `distance_vs_overall`       | 距離適性の相対優位（条件別 - 全体） | 条件別成績と全体成績の差      |
| `turn_vs_overall`           | 回り適性の相対優位（条件別 - 全体） | 条件別成績と全体成績の差      |

### 4.3 Tier2（`tier2=True`）

| 特徴量                   | 意味                             | 主な由来/算出                       |
| ------------------------ | -------------------------------- | ----------------------------------- |
| `horse_stalker_prob`     | 差し脚質で走る確率               | `race_entry_stats` 由来             |
| `horse_closer_prob`      | 追込脚質で走る確率               | `race_entry_stats` 由来             |
| `speed_trend_3r`         | 直近3走スピード指数トレンド      | 回帰傾き（`_aggregate_multi_race`） |
| `position_trend_3r`      | 直近3走着順トレンド              | 回帰傾き                            |
| `last3f_trend_3r`        | 直近3走上がり3Fトレンド          | 回帰傾き                            |
| `avg_speed_3r`           | 直近3走平均スピード指数          | 集約平均                            |
| `best_speed_5r`          | 直近5走ベストスピード指数        | 集約最大                            |
| `consistency_3r`         | 直近3走の安定性（分散/標準偏差） | 集約統計                            |
| `class_change`           | 前走比のクラス昇降               | グレード序数差分                    |
| `field_strength`         | 当該レースのメンバー強度         | レース内集約                        |
| `relative_ability`       | 馬の能力相対値（レース内位置）   | レース内正規化                      |
| `pace_pressure`          | レースの先行圧力推定             | 脚質分布から集約                    |
| `straight_distance_norm` | 直線距離の正規化値               | `courses.straight_distance` 正規化  |
| `elevation_diff_norm`    | 高低差の正規化値                 | `courses.elevation_diff` 正規化     |

## 5. 構造化コメント特徴量

### 5.1 統合版（`include_structured_comment=True`）

| 特徴量                       | 意味                                     | 主な由来/算出                                       |
| ---------------------------- | ---------------------------------------- | --------------------------------------------------- |
| `sc_confidence`              | 陣営コメントの総合自信度                 | `race_comments_features.analysis_result.confidence` |
| `sc_prev_excuse`             | 前走敗因言及の有無（0/1）                | コメント構造化結果                                  |
| `sc_prev_excuse_type_ord`    | 前走敗因タイプの序数化                   | `pace/position/...` をマップ                        |
| `sc_improvement`             | 上積み見込み言及の有無（0/1）            | コメント構造化結果                                  |
| `sc_fit_mention_ord`         | 適性言及（positive/none/negative）序数化 | 文字列カテゴリをマップ                              |
| `sc_equipment_change`        | 馬具変更言及の有無（0/1）                | コメント構造化結果                                  |
| `sc_temperament_concern`     | 気性懸念の有無（0/1）                    | コメント構造化結果                                  |
| `sc_rest_context_ord`        | 休み明け文脈の序数化                     | `fresh/second_start/...` をマップ                   |
| `sc_gate_concern`            | ゲート懸念の有無（0/1）                  | コメント構造化結果                                  |
| `sc_health_concern`          | 体調懸念の有無（0/1）                    | コメント構造化結果                                  |
| `sc_body_mention_ord`        | 馬体言及の極性序数化                     | `positive/none/negative` をマップ                   |
| `ta_overall_score`           | 調教分析の総合点                         | `kb_training_analysis` 構造化結果                   |
| `ta_fitness_trend_ord`       | 調子トレンドの序数化                     | `improving/stable/declining` をマップ               |
| `ta_intensity_ord`           | 調教強度の序数化                         | `heavy/moderate/light` をマップ                     |
| `ta_movement_score`          | 動き評価スコア                           | 調教分析構造化結果                                  |
| `ta_workmate_result_ord`     | 併せ馬結果の序数化                       | カテゴリマップ                                      |
| `ta_workmate_level_ord`      | 併せ馬相手レベルの序数化                 | カテゴリマップ                                      |
| `ta_response_ord`            | 反応評価の序数化                         | カテゴリマップ                                      |
| `ta_body_condition_ord`      | 馬体状態評価の序数化                     | カテゴリマップ                                      |
| `ta_temperament_ord`         | 気性評価の序数化                         | カテゴリマップ                                      |
| `gap_confidence_vs_training` | コメント自信度と調教総合点のギャップ     | `sc_confidence - ta_overall_score`                  |

### 5.2 分離版（`include_structured_comment_split=True`）

`kb_sc_*` と `nk_sc_*` は、意味自体は統合版 `sc_*` と同一である。  
違いはソースであり、`kb` は競馬ブック、`nk` は netkeiba 由来を保持する。

| 特徴量                       | 意味（統合版対応）                       | ソース              |
| ---------------------------- | ---------------------------------------- | ------------------- |
| `kb_sc_confidence`           | `sc_confidence` と同義（KB版）           | `kb_stable_comment` |
| `kb_sc_prev_excuse`          | `sc_prev_excuse` と同義（KB版）          | `kb_stable_comment` |
| `kb_sc_prev_excuse_type_ord` | `sc_prev_excuse_type_ord` と同義（KB版） | `kb_stable_comment` |
| `kb_sc_improvement`          | `sc_improvement` と同義（KB版）          | `kb_stable_comment` |
| `kb_sc_fit_mention_ord`      | `sc_fit_mention_ord` と同義（KB版）      | `kb_stable_comment` |
| `kb_sc_equipment_change`     | `sc_equipment_change` と同義（KB版）     | `kb_stable_comment` |
| `kb_sc_temperament_concern`  | `sc_temperament_concern` と同義（KB版）  | `kb_stable_comment` |
| `kb_sc_rest_context_ord`     | `sc_rest_context_ord` と同義（KB版）     | `kb_stable_comment` |
| `kb_sc_gate_concern`         | `sc_gate_concern` と同義（KB版）         | `kb_stable_comment` |
| `kb_sc_health_concern`       | `sc_health_concern` と同義（KB版）       | `kb_stable_comment` |
| `kb_sc_body_mention_ord`     | `sc_body_mention_ord` と同義（KB版）     | `kb_stable_comment` |
| `nk_sc_confidence`           | `sc_confidence` と同義（NK版）           | `nk_stable_comment` |
| `nk_sc_prev_excuse`          | `sc_prev_excuse` と同義（NK版）          | `nk_stable_comment` |
| `nk_sc_prev_excuse_type_ord` | `sc_prev_excuse_type_ord` と同義（NK版） | `nk_stable_comment` |
| `nk_sc_improvement`          | `sc_improvement` と同義（NK版）          | `nk_stable_comment` |
| `nk_sc_fit_mention_ord`      | `sc_fit_mention_ord` と同義（NK版）      | `nk_stable_comment` |
| `nk_sc_equipment_change`     | `sc_equipment_change` と同義（NK版）     | `nk_stable_comment` |
| `nk_sc_temperament_concern`  | `sc_temperament_concern` と同義（NK版）  | `nk_stable_comment` |
| `nk_sc_rest_context_ord`     | `sc_rest_context_ord` と同義（NK版）     | `nk_stable_comment` |
| `nk_sc_gate_concern`         | `sc_gate_concern` と同義（NK版）         | `nk_stable_comment` |
| `nk_sc_health_concern`       | `sc_health_concern` と同義（NK版）       | `nk_stable_comment` |
| `nk_sc_body_mention_ord`     | `sc_body_mention_ord` と同義（NK版）     | `nk_stable_comment` |

### 5.3 アブレーションモード（`profitability_runner.py`）

| モード        | 意味                                      |
| ------------- | ----------------------------------------- |
| `all`         | 構造化コメント列を全て使用する            |
| `sc_only`     | `sc_*` 系のみ使用する                     |
| `ta_only`     | `ta_*` 系のみ使用する                     |
| `gap_only`    | `gap_confidence_vs_training` のみ使用する |
| `kb_only`     | `kb_sc_*` 系のみ使用する                  |
| `nk_only`     | `nk_sc_*` 系のみ使用する                  |
| `kb_nk_split` | `kb_sc_*` と `nk_sc_*` を分離利用する     |
| `custom`      | 設定で指定した列のみ利用する              |

## 5.4 物理負荷比率(burden)特徴量

| 特徴量               | 意味          | 計算式                                      | 備考                            |
| -------------------- | ------------- | ------------------------------------------- | ------------------------------- |
| `burden_ratio`       | 斤量 / 馬体重 | `impost_weight / body_weight`               | 3-seed 検証済み。デフォルト採用 |
| `weight_change_rate` | 馬体重増減率  | `signed_weight_diff / (body_weight - diff)` | Feature Importance 全体 3 位    |

- `body_weight` が 0 以下または 999 以上の場合は null 処理する
- `include_burden=True`(デフォルト)で Stage 1 に採用済み
- Stage 2 メタデータセットにも `build_meta_dataset.py` 経由で結合済み（`burden_ratio` は Feature Importance 10 位）
- 証跡: E-25, E-26（`burden_ratio` は再検証枠、`weight_change_rate` は採用維持(高)）

## 5.5 DM/TM マイニング予測特徴量

| 特徴量                | 意味                            | 計算式                                   | 備考         |
| --------------------- | ------------------------------- | ---------------------------------------- | ------------ |
| `dm_time_sec`         | DM 予測走破タイム(秒)           | varchar(5) を秒に変換                    | Stage 2 向き |
| `dm_time_zscore`      | DM 予測タイムのレース内 Z-score | `(dm_time_sec - race_mean) / race_std`   | Stage 2 向き |
| `tm_score`            | TM 予測スコア(数値)             | varchar(5) / 10                          | Stage 2 向き |
| `tm_score_zscore`     | TM 予測スコアのレース内 Z-score | `(tm_score - race_mean) / race_std`      | Stage 2 向き |
| `dm_time_error_range` | DM 予測誤差幅                   | `dm_error_plus_sec + dm_error_minus_sec` | Stage 2 向き |

- `prediction_phase='7'`(直前予測)のみ使用
- Stage 1 単体では logloss 悪化のため `include_mining=False`(デフォルト)
- Stage 2(メタモデル)では `build_meta_dataset.py` 経由で投入済み
- Stage 2 再最適化により `tm_score` が Feature Importance 3 位、`tm_score_zscore` が 6 位、`dm_time_zscore` が 11 位にランクイン
- `roi_proxy_corrected` が 1.0656 → 1.1821 に改善（DM/TM + burden 統合 + HP 再最適化）
- 証跡: E-25, E-26（`tm_score` / `tm_score_zscore` は採用維持(高)）

## 5.6 種牡馬 PiT 産駒成績特徴量（`include_sire_stats=True`）

| 特徴量                       | 意味                               | 計算式                                            | 備考                                |
| ---------------------------- | ---------------------------------- | ------------------------------------------------- | ----------------------------------- |
| `sire_win_rate`              | 種牡馬産駒の通算勝率（PiT）        | `cum_wins / cum_starts`                           | 月次累積、PiT制約あり               |
| `sire_show_rate`             | 種牡馬産駒の通算複勝率（PiT）      | `cum_shows / cum_starts`                          | 月次累積、PiT制約あり               |
| `sire_starts_log`            | 種牡馬産駒のサンプルサイズ（対数） | `log1p(cum_starts)`                               | 信頼性の代理変数                    |
| `sire_surface_win_rate`      | 当該馬場での種牡馬産駒勝率         | 芝: `cum_turf_wins / cum_turf_starts`、ダート: 同 | `track_cd` で分岐                   |
| `sire_distance_cat_win_rate` | 当該距離帯での種牡馬産駒勝率       | sprint/mile/middle/long の4区分                   | `distance` で分岐                   |
| `sire_surface_aptitude`      | 馬場適性バイアス                   | `sire_surface_win_rate - sire_win_rate`           | 正=得意、Feature Importance 11位    |
| `sire_distance_aptitude`     | 距離適性バイアス                   | `sire_distance_cat_win_rate - sire_win_rate`      | 正=得意、**Feature Importance 6位** |

- データソース: `horses.sire_cd` + `race_entries` + `races`（`data_loader.py` の `_SQL_SIRE_MONTHLY_STATS`）
- PiT制約: `pd.merge_asof(direction="backward", allow_exact_matches=False)` で当月より前の最新月次スナップショットを結合
- 距離区分: sprint(< 1400m), mile(1400-1800m), middle(1800-2200m), long(>= 2200m)
- カバレッジ: 99.71%（ほぼ全レースで有効）
- Stage 1 採用済み（`include_sire_stats=True`）。Stage 2 には直接投入しない（pred_proba 経由で間接反映）
- 証跡: E-25

## 5.7 Stage 2 特徴量探索の判定メモ（E-26）

- 判定は `scripts/build_feature_selection_decision_table.py` の出力を正本とする。
- 現時点の運用分類:
  - 採用維持(高): `odds_confirmed`, `pred_proba_zscore_race`, `tm_score`, `tm_score_zscore`, `weight_change_rate` ほか
  - 再検証: `burden_ratio`
  - 切り離し候補: `domain_guard`
- 次段は `run_weekly_pipeline` で A/B 比較を実施し、`domain_guard` と `burden_ratio` の扱いを確定すること。

## 6. Target Encoding

| 特徴量           | 意味                                           | 備考                       |
| ---------------- | ---------------------------------------------- | -------------------------- |
| `te_jockey_cd`   | 騎手IDに対するリーク防止付き目的変数エンコード | `expanded=False/True` 共通 |
| `te_trainer_cd`  | 調教師IDに対する目的変数エンコード             | `expanded=False/True` 共通 |
| `te_sire_cd`     | 種牡馬IDに対する目的変数エンコード             | `expanded=True` のみ       |
| `te_dam_sire_cd` | 母父IDに対する目的変数エンコード               | `expanded=True` のみ       |

## 7. データソース契約（主要）

| 特徴群         | 主なデータソース                    | 実装箇所                                                    |
| -------------- | ----------------------------------- | ----------------------------------------------------------- |
| ベース統計     | `race_entry_stats`                  | `data_loader.py` の `load_entry_stats()`                    |
| 前走・トレンド | `v_horse_previous_races`            | `load_previous_race_features()`, `load_multi_race_trends()` |
| 談話評価       | `race_entries_extra`                | `load_discourse_evaluation()`                               |
| 構造化コメント | `race_comments_features`            | `load_structured_comment_features()`                        |
| コース物理     | `courses`                           | `load_courses()`                                            |
| 血統           | `horses`                            | `load_bloodline()`                                          |
| 血統PiT統計    | `horses` + `race_entries` + `races` | `load_sire_pit_stats()`, `merge_sire_features()`            |
| 時点オッズ     | `race_entries.odds_anomaly`         | `load_odds_snapshot()`                                      |
| DM 予測        | `dm_mining_predictions`             | `load_dm_mining_predictions()`                              |
| TM 予測        | `tm_mining_predictions`             | `load_tm_mining_predictions()`                              |

## 8. 変更ルール

1. 特徴量を追加・削除した場合は `features.py` を正本として本書を更新すること。
2. 既存カラム名の変更時は `model.py` と `profitability_runner.py` の設定互換を同時確認すること。
3. 追加特徴は `analysis/evidence` に効果検証を残し、採用可否は `docs/analysis/roadmap.md` と `docs/analysis/operations-guide.md` に反映すること。
