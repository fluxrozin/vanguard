# 異種モデルアンサンブル研究計画（P5-1）

## 0. 位置づけ

- **目的**: GBDT 族（LGBM / CatBoost / XGBoost）のアンサンブルが logloss を改善しなかった知見を踏まえ、**異なる学習パラダイム**のモデルを Layer 1 に加え、OOF スタッキングで統合するアンサンブルを研究する
- **トラック状態**: P5-1 として新設。**P4-1（GBDT アンサンブル）は棚上げ**
- **正本（設計・タスク ID）**: [`future-work-track.md`](../../spec/future-work-track.md) §8
- **前提実験**: [`ensemble_leg_isolation_plan_20260419.md`](ensemble_leg_isolation_plan_20260419.md)（脚切り分け）、[`feature_exploration_c02_20260419.md`](feature_exploration_c02_20260419.md)（特徴量探索）

## 1. 背景: なぜ GBDT 同士では効かないか

2026-04-19 の脚切り分け実験で確認された事実:

- **logloss は脚数・重み・列セットに依存しない**（全条件 0.2055〜0.2057 の狭帯域）
- LGBM / CatBoost / XGBoost はすべて「勾配ブースティング決定木」族であり、**同じ帰納バイアス**を持つ → 同じ方向に間違える → 多様性ゼロ
- 効果的なアンサンブルの鍵は **「帰納バイアスの異なるモデルを混ぜる」** ことである

## 2. 設計

### 2.1 Layer 1（多様性確保）

| モデル                         | 帰納バイアス     | ライブラリ   | 多様性（vs LGBM） | 実装コスト |
| ------------------------------ | ---------------- | ------------ | ----------------- | ---------- |
| **LightGBM**（既存・主力）     | ブースティング木 | lightgbm     | ベースライン      | なし       |
| **Ridge / LogisticRegression** | 線形             | scikit-learn | 高                | 低         |
| **ExtraTrees**                 | バギング木       | scikit-learn | 中〜高            | 低         |
| **MLP**（PyTorch）             | ニューラル       | torch        | 最高              | 中         |

**CatBoost / XGBoost は Layer 1 から外す**。LGBM との予測相関が高すぎるため。

### 2.2 Layer 2（メタ学習器）

- **LogisticRegression**（既存の `_fit_ensemble_oof_stack_logistic` を拡張）
- メタに LGBM を使うと過学習しやすいため、線形が安全

### 2.3 アーキテクチャ図

```
Walk-Forward の各 fold:
  ┌─────────────────────────────────────────────────┐
  │  inner split（OOF 用）                          │
  │  ├─ LGBM      → OOF 予測列 1                   │
  │  ├─ Ridge     → OOF 予測列 2                   │
  │  ├─ ExtraTrees→ OOF 予測列 3                   │
  │  └─ MLP       → OOF 予測列 4                   │
  │                                                 │
  │  LogisticRegression メタ:                       │
  │    X = [OOF_1, OOF_2, OOF_3, OOF_4]            │
  │    y = target_win                               │
  │    → メタモデル学習                             │
  └─────────────────────────────────────────────────┘

  テスト予測:
    各脚のフルモデルで predict_proba → メタモデルで統合
```

## 3. MLP の設計（PyTorch）

| 項目         | 値                                                                                                                            |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| 入力         | 全特徴量（StandardScaler で正規化）                                                                                           |
| 構造         | Linear(n_features, 128) → BatchNorm → ReLU → Dropout(0.3) → Linear(128, 64) → BatchNorm → ReLU → Dropout(0.3) → Linear(64, 1) |
| 損失         | BCEWithLogitsLoss                                                                                                             |
| 最適化       | Adam（lr=1e-3、weight_decay=1e-4）                                                                                            |
| エポック     | 50（早期停止: patience=5、検証は inner split の一部を流用）                                                                   |
| バッチサイズ | 1024                                                                                                                          |
| シード       | fold ごとに `random_state + fold_id * 17`（既存の OOF と揃える）                                                              |

### 3.1 スケーリングの注意

- LGBM / ExtraTrees は**スケーリング不要**（木モデル）
- Ridge / MLP は **StandardScaler 必須**
- inner split ごとに `inner_train` でフィットし `inner_val` に transform する（リーク防止）

## 4. 設定キーの仕様（`ModelConfig` 拡張）

[`profitability_runner.py`](../../src/vanguard/analysis/profitability_runner.py) の `ModelConfig` に追加するキー:

| キー                        | 型          | 既定    | 説明                                                                                                   |
| --------------------------- | ----------- | ------- | ------------------------------------------------------------------------------------------------------ |
| `ensemble_diverse_models`   | `list[str]` | `[]`    | Layer 1 に追加する異種モデル。`"ridge"` / `"extra_trees"` / `"mlp"` を指定。空なら従来どおり LGBM のみ |
| `ensemble_diverse_stacking` | `bool`      | `false` | `true` のとき `ensemble_diverse_models` の OOF 予測 + LGBM の OOF 予測を LogisticRegression で統合     |
| `mlp_params`                | `dict`      | `{}`    | MLP のハイパラ上書き（`hidden_dims`、`dropout`、`lr`、`epochs`、`batch_size` 等）                      |
| `extra_trees_params`        | `dict`      | `{}`    | ExtraTrees のハイパラ上書き（`n_estimators`、`max_depth` 等）                                          |

### 4.1 既存キーとの関係

- `ensemble_diverse_models` は **`ensemble = true` と排他**にする（GBDT アンサンブルと異種アンサンブルを同時に使わない）。両方指定した場合は `ModelConfig` のバリデーションでエラーとする
- `ranking_aux_mode` は独立して使用可能（Layer 1 の確率出力に対して補助ランクをブレンドする既存経路）

## 5. TOML 命名規約・成果物ディレクトリ

| 用途                   | TOML パス                                                        | `[run].name`              |
| ---------------------- | ---------------------------------------------------------------- | ------------------------- |
| D1（Ridge + ET）       | `configs/backtest/diverse_ensemble/diverse_d1_ridge_et.toml`     | `diverse_d1_ridge_et`     |
| D2（Ridge + ET + MLP） | `configs/backtest/diverse_ensemble/diverse_d2_ridge_et_mlp.toml` | `diverse_d2_ridge_et_mlp` |

成果物: `artifacts/backtest/diverse_d1_ridge_et/<timestamp>/`、`artifacts/backtest/diverse_d2_ridge_et_mlp/<timestamp>/`

## 6. Phase A の実施手順（T6-1〜T6-7）

1. **T6-1 相関測定**: 既存の `predictions.csv`（脚切り分け A0/A2）から OOF 予測値の相関を計算。GBDT 族の多様性不足を定量化する。**0.95 以上なら「ほぼ同じモデル」の裏付け**
2. **T6-2 実装（Ridge / ExtraTrees）**: `model.py` の `run_walk_forward` に Ridge・ExtraTrees を脚として追加。同一特徴量で `fit` → `predict_proba`
3. **T6-3 実装（MLP）**: §3 の設計に従い PyTorch MLP を脚として追加。入力は StandardScaler で正規化
4. **T6-4 実装（OOF スタッキング拡張）**: 既存の `_fit_ensemble_oof_stack_logistic` を拡張し、異種モデルの OOF 予測を Layer 2 で統合
5. **T6-5 設定キー追加**: §4 のキーを `ModelConfig` に追加し、バリデーション・テストを実装
6. **T6-6 実験**: c02 母型で B0（LGBM 単体、ベースライン取得済み: ROI 1.135 / Sharpe 1.599）vs D1 vs D2 を 1×1 で比較
7. **T6-7 証跡**: 結果を本ファイルの §8 に転記

### 6.1 主要な評価軸

1. **`mean_logloss_calibrated`**（最重要）— ここで差が出れば初めて「予測品質の改善」
2. **脚間の OOF 予測相関**（目標: 0.85 以下）
3. **1×1 の ROI / Sharpe / n_bets**

## 7. Phase B / C の候補（Phase A の結果次第）

### Phase B — NN アーキテクチャ高度化（Phase A で logloss が改善した場合）

MLP の枠を以下に差し替えて追加改善を検証する（優先順）:

| モデル             | 特徴                                                          | 実装コスト | 追加依存          |
| ------------------ | ------------------------------------------------------------- | ---------- | ----------------- |
| **FT-Transformer** | 特徴量トークン化 + Self-Attention。多変量の高次交互作用に強い | 中〜高     | なし（PyTorch）   |
| **NODE**           | Oblivious Decision Tree のニューラル化。GBDT と NN の中間     | 中〜高     | `node` パッケージ |
| **TabNet**         | アテンションベースの Feature Selection 内蔵                   | 中         | `pytorch-tabnet`  |

### Phase C — 時系列・構造的多様性（Phase A-B で不十分な場合）

| モデル         | 特徴                                                     | 実装コスト | 前提                                      |
| -------------- | -------------------------------------------------------- | ---------- | ----------------------------------------- |
| **GRU / LSTM** | 馬ごとの過去 N 走を系列入力 → 潜在状態を特徴量として供給 | **高**     | `build_backtest_dataframe` の改修が必要   |
| **TFT**        | 時系列 + 既知未来変数の分離                              | **最高**   | 同上 + データ規模に対して容量過剰のリスク |

### 採否判断の基準

- Phase A の T6-6 で **`mean_logloss_calibrated` が改善**した場合のみ Phase B に進む
- logloss が不変だが ROI が改善した場合は、脚間相関の低さに起因する安定的改善か「閾値噛み合わせ」かを判定する
- **何をやっても logloss が動かない場合**: モデルではなく**特徴量の問題**と判断し、新しい情報源（ペース予測・馬体重変化率等）の追加に焦点を移す

## 8. 実験結果（Phase A 実施後に転記）

_未実施_

## 9. 改訂履歴

| 日付       | 内容                                                                                     |
| ---------- | ---------------------------------------------------------------------------------------- |
| 2026-04-19 | 初版（異種モデルアンサンブル研究計画・Phase A 設計・MLP 仕様・設定キー・Phase B/C 候補） |
