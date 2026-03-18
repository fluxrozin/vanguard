# E-24 CatBoost アンサンブル検証と撤退判定（2026-03-18）

> 証跡区分: モデルアーキテクチャ検証・撤退判定
> 正本参照: `docs/analysis/roadmap.md`
> 関連: E-22（DM/TM + burden 統合）、E-23（Split Odds Architecture）

## 1. 目的

LightGBM 単体の Stage 1 予測器に CatBoost を追加し、アンサンブルによって
Stage 1 の確率精度（logloss）を向上させ、Stage 2 の ROI を押し上げることである。

## 2. 固定条件

| 項目                 | 値                                                                 |
| -------------------- | ------------------------------------------------------------------ |
| 評価期間             | 2023-10-01 ~ 2026-03-15                                            |
| fold_size_days       | 30                                                                 |
| Stage 1 ベースライン | `include_burden=True`, `include_structured_comment=True (sc_only)` |
| Stage 2 ベースライン | ROI = 1.2127（E-23 Split Odds 基準）、n_bets = 220                 |
| 撤退基準             | 生 ROI > 1.0482（旧ベスト）を明確に上回ること                      |

## 3. 実行ログ（時系列）

### 3.1 Phase 1: Stage 1 アンサンブルスクリーニング

`scripts/screening_ensemble.py` を新規作成し、LightGBM + CatBoost の重み付きブレンドを
5 パターン（w = 0.3, 0.4, 0.5, 0.6, 0.7; w = LightGBM の重み）で Walk-Forward 評価した。

Stage 1 結果:

|      重み (w) |    logloss | logloss_cal | hit_rate | roi_proxy |
| ------------: | ---------: | ----------: | -------: | --------: |
| 1.0 (LGB単体) |     0.3222 |      0.3208 |   11.39% |     6.25% |
|           0.7 |     0.3216 |      0.3196 |   12.04% |     6.24% |
|           0.5 |     0.3214 |      0.3195 |   12.73% |     6.10% |
|           0.4 |     0.3213 |      0.3195 |   12.46% |     6.13% |
|           0.3 | **0.3213** |  **0.3195** |   12.24% |     6.12% |

**Stage 1 の logloss は全パターンで改善**（最大 -0.0009）、hit_rate も最大 +1.34pp 向上した。
確率精度の観点では CatBoost 統合は成功であった。

### 3.2 Phase 2: ブレンド方式での Stage 2 フルパイプライン（w = 0.5）

安全策として w = 0.5 で `profitability_runner.py` を実行し、OOF 予測を生成した後、
`build_meta_dataset.py` → `meta_model_runner.py` のフルパイプラインを通した。

初回結果: **n_bets = 0**

診断: アンサンブルにより `pred_proba` の分散が縮小（平滑化）され、
Stage 2 の閾値（`threshold = -0.7751`）を超える高 EV 候補が消失した。
`trigger_mode = "race_top1"` + `min_odds = 5.0` の組み合わせが追い打ちをかけた。

対処として Optuna 再最適化（50 trial）を実行したが、最良 ROI は **0.9412** であり、
ベースラインの 1.2127 を大幅に下回った。

| 指標   | ベースライン (E-23) | ブレンド w=0.5 (Optuna後) |
| ------ | ------------------: | ------------------------: |
| ROI    |              1.2127 |                **0.9412** |
| n_bets |                 220 |                       147 |

**診断**: CatBoost の安定志向な予測が LightGBM の「鋭いエッジ（大穴激走の微かなシグナル）」を
打ち消し、馬券的な旨味が消失した。

### 3.3 Phase 3: 独立特徴量方式への転換

ブレンドを中止し、`pred_proba_lgb` と `pred_proba_cat` を2つの独立したカラムとして
Stage 2 メタモデルに渡す方式に転換した。

変更ファイル:

- `src/vanguard/analysis/model.py`: `ensemble_mode = "independent"` を追加。LightGBM と CatBoost の予測を個別に出力する。
- `src/vanguard/analysis/build_meta_dataset.py`: `pred_proba_cat` を検出した場合に `cat_lgb_gap`（両モデルの確率差分）、`cat_lgb_ratio`、`pred_proba_cat_zscore_race` 等の派生特徴量を自動生成する。

Optuna 再最適化（50 trial）の結果: **ROI = 0.9882**

ブレンド方式よりは改善したが、依然としてベースラインを下回った。

### 3.4 Phase 4: CatBoost キャリブレーション検証（最終妥協案）

問題仮説: LightGBM の `pred_proba` は Isotonic/Platt で較正済みだが、CatBoost の
`pred_proba_cat` は未較正であり、分布の非対称性が差分特徴量をノイズ化している。

実装:

- `model.py`: `CalibratedClassifierCV(method='sigmoid')` で CatBoost 出力をラップし、
  `pred_proba_cat_calibrated` として出力する。
- `build_meta_dataset.py`: 較正済み CatBoost 確率で `cat_lgb_gap` を再計算する。

Optuna 再最適化（50 trial）の結果: **ROI = 0.9495**

撤退基準（ROI > 1.0482）を明確に下回ったため、**即時撤退を決定**した。

## 4. 撤退後の全結果比較

| 方式                         |        ROI | n_bets | vs ベースライン |
| ---------------------------- | ---------: | -----: | --------------- |
| ベースライン (LGB単体, E-23) | **1.2127** |    220 | -               |
| ブレンド w=0.5               |     0.9412 |    147 | **-22.4%**      |
| 独立特徴量（未較正）         |     0.9882 |    164 | **-18.5%**      |
| 独立特徴量（較正済）         |     0.9495 |    182 | **-21.7%**      |

## 5. 撤退後のロールバック

CatBoost 関連のコードは `ensemble = False`（デフォルト）の場合に一切実行されないため、
コードは死んだパスとして残存させ、将来の再利用に備えた。

ロールバック確認項目:

| 項目                                     | 状態                                              |
| ---------------------------------------- | ------------------------------------------------- |
| `model.ModelConfig.ensemble`             | デフォルト `False`                                |
| 本番 TOML に `ensemble` 指定             | なし（デフォルト `False` で CatBoost 不使用）     |
| `build_meta_dataset.py` の CatBoost 分岐 | `"pred_proba_cat" in merged.columns` ガードで安全 |
| `catboost` パッケージ                    | `pyproject.toml` に残存（将来の再利用に備え）     |

## 6. 得られた知見（アーキテクチャ設計原則）

1. **Stage 1 での確率ブレンドは Stage 2 のバリュー検出を阻害する**: アンサンブルにより
   分散が縮小し、「鋭いエッジ」が消失する。Stage 2 が必要とするのは「尖った予測」である。
2. **較正の非対称性は派生特徴量を汚染する**: 異なる較正ステータスのモデル出力を
   直接演算すると、差分特徴量がノイズになる。
3. **アルゴリズムの改良より新規情報の追加が高 ROI**: 同一データでアルゴリズムを
   こねくり回すよりも、モデルが見たことのない新しい情報を投入する方がアップサイドが大きい。

## 7. 成果物パス

| 用途                     | パス                                                                                                            |
| ------------------------ | --------------------------------------------------------------------------------------------------------------- |
| スクリーニングスクリプト | `scripts/screening_ensemble.py`                                                                                 |
| ブレンド Optuna          | `artifacts/meta_model_opt/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_ensemble_w05/`       |
| 独立(未較正) Optuna      | `artifacts/meta_model_opt/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_ensemble_indep/`     |
| 独立(較正済) Optuna      | `artifacts/meta_model_opt/meta_model_optimizer_t503_weekly_emb_training_pca16_dm_tm_burden_ensemble_indep_cal/` |

## 8. 変更ファイル一覧

| ファイル                                        | 変更内容                              | 残存状態                       |
| ----------------------------------------------- | ------------------------------------- | ------------------------------ |
| `src/vanguard/analysis/model.py`                | CatBoost 学習・予測・較正ロジック追加 | `ensemble=False` で不活性      |
| `src/vanguard/analysis/profitability_runner.py` | `ModelConfig` に `ensemble` 等追加    | デフォルト `False` で不活性    |
| `src/vanguard/analysis/build_meta_dataset.py`   | CatBoost 派生特徴量の自動生成         | カラム不在時はスキップ         |
| `scripts/screening_ensemble.py`                 | アンサンブルスクリーニング            | 検証用スクリプト（本番不使用） |

## 9. 次担当者への引継ぎ

CatBoost アンサンブルは **3 方式すべてで Stage 2 ROI を悪化させた**ため、撤退が確定している。
将来的に CatBoost を再検討する場合は、以下の条件を満たすことを前提とする。

1. Stage 1 の特徴量空間が大幅に拡張された場合（現行と異なるデータで再検証）
2. Stage 2 の目的関数やアーキテクチャが変更された場合
3. CatBoost の予測を Stage 1 の「独立特徴量」ではなく Stage 2 の「入力特徴量」として
   直接投入する方式を試す場合

コードは `model.py` に温存されているため、`ensemble = True` を TOML に設定するだけで再活性化できる。
