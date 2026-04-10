# P4-1 T1-3: 多モデル合成の第一候補（ブレンド vs スタッキング）

`future-work-track.md` §3.2 の **T1-3** に対応する。**実装の正本**は `src/vanguard/analysis/model.py` の `run_walk_forward` とする。

## 1. 決定事項（第一候補）

1. **Walk-Forward 内の第1段合成**は、当面 **単純加重ブレンド**（各 fold で LGBM・CatBoost・（任意で）XGBoost の生 `predict_proba` を重み付け和し、和を 1 に正規化）を第一候補とする。
2. **スタッキング（fold 内 OOF でメタ学習）**は第二候補とする。採用する場合は **メタの学習入力が必ず OOF 予測のみ**であること（テスト fold のラベルがメタ素子にリークしないこと）を設計レビューの必須項目とする。**実装（2026-04-07）**: `run_walk_forward(..., ensemble_oof_stacking=True)` が fold 内学習データを日付ブロックに分割し、各ブロックで TE を inner_train のみから再計算したうえで基礎モデルを学習し OOF 予測を充填し、**`sklearn.linear_model.LogisticRegression`** でメタを学習する。テスト・本番 fold への適用は学習済み全データの基礎モデル＋同一メタ。推論バンドル (T1-6) は**出力しない**。
3. **キャリブレーション**は現行どおり、ブレンド後のベクトル（または `independent` 時は各脚ごと）に **Isotonic / Platt** を適用する。

## 2. 重みパラメータ（3 モデル時）

- `ensemble_lgbm_weight` を **LightGBM の重み** `w_lgb` とする（0〜1）。
- **副系の質量**を `1 - w_lgb` とし、そのうち CatBoost が占める割合を `ensemble_catboost_share_of_secondary`（0〜1）とする。
- XGBoost を有効にする場合（`ensemble_include_xgboost=true`）:
  - `w_cat = (1 - w_lgb) * ensemble_catboost_share_of_secondary`
  - `w_xgb = (1 - w_lgb) * (1 - ensemble_catboost_share_of_secondary)`
- XGBoost を無効にする場合（2 モデル従来）: `w_cat = 1 - w_lgb`, `w_xgb = 0`。

## 3. 推論バンドルとの関係（T1-6）

- **`ranking_aux` オフ**の blend 学習では、`stage1_tree_ensemble.json` と副系 `joblib` を出力し、本番 `inference_engine` が**同一重みのツリー加重**を行うため、オフライン blend と整合しうる。
- **`ranking_aux` オン**、または **ranking とアンサンブル併用**の経路では、従来どおり推論用 `ModelArtifacts` を生成しないため、**オフライン 3 モデル blend と本番出力の差**は残りうる。

## 4. 改訂履歴

| 日付       | 内容                            |
| ---------- | ------------------------------- |
| 2026-04-11 | 初版（T1-3 第一候補を確定記録） |
