# P3-5 Step1 蒸留データ契約（2026-03-31）

> 証跡区分: 研究トラック（P3-5 Step1）  
> 参照: `docs/analysis/evidence/archive/t67-operational-readiness.md`（案2: 蒸留・単一モデル化）

## 1. 目的

`P3-5` の Step1 として、蒸留（単一モデル化）の教師信号と入力契約を固定すること。
本契約は `P3-6`（アンサンブル有効 trial の推論バンドル）へ接続する前提仕様とする。

## 2. 教師信号（固定）

1. 教師信号は `predictions.csv` の `pred_proba` とする。
2. `pred_proba` は `run_walk_forward` の最終出力（ranking 補助 blend 後 + 校正後）である。
3. 蒸留モデルの目的は、当該 `pred_proba` を単一モデルで近似する回帰問題とする。

補足:

- `pred_proba_raw` は比較用に保持するが、教師信号には用いない。
- ranking 補助の寄与分析用に `pred_proba_model_raw` / `pred_proba_rank_aux` を副次説明変数として保存してよいが、初回ベースラインでは入力に混入しないこと。

## 3. 入力契約（推論時に安定取得できる列）

1. 学習入力の正本は `stage1_feature_columns.json` に保存される特徴量集合とする。
2. 推論時は `inference_engine` が同集合を読み込み、欠損列は `NaN` 補完で推論継続する前提とする。
3. 蒸留モデルでも同一の特徴量集合を第一候補とし、学習時のみ存在する列は除外する。

必須メタ列:

- `race_id`
- `horse_number`

予測連携に必要な列（API/戦略側）:

- `pred_proba`（蒸留モデル出力）
- `odds_t30`（既存戦略ロジック側の必須列）

## 4. リーク除外ルール

以下は蒸留入力へ使用しないこと。

1. レース結果を直接含む列  
   例: `post_final_position`, `target_win`, `target_show`, `win_payout`, `place_payout`
2. 目的変数そのもの、または同義変換列  
   例: `pred_proba`, `pred_proba_raw`, `pred_proba_model_raw`, `pred_proba_rank_aux`
3. 未来時点の監査・集計列  
   例: 週次サマリ由来の集約指標、将来情報を含む派生列

## 5. 欠損方針

1. 数値列は `NaN` 許容を基本とし、モデル側の欠損処理に委譲する。
2. 学習・推論で列集合の不一致が生じる場合は、推論側契約（`stage1_feature_columns.json`）を優先する。
3. 欠損率の高い列は Step2 前に一覧化し、除外候補として別表管理する。

## 6. Step2 への受け渡し

Step2（単一モデルベースライン実験）では以下を成果物として残すこと。

1. 学習入力列リスト（固定版）
2. 学習済みモデル（単一モデル）
3. 推論入力スキーマ（列名・型・欠損方針）
4. 現行 primary との差分評価レポート（`roi_proxy_corrected`, `n_bets`, 下位分位, `max_drawdown`）
