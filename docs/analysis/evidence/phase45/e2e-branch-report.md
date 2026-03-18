# E-14 フェーズ4.5 E2E分岐検証（2026-03-09）

> 証跡区分: 実験結果サマリ  
> 正本参照: `docs/analysis/roadmap.md`

## 1. 目的

Vanguardにおける `T4.5-02` の分岐戦略として、ROI Proxy重み付き学習の E2E 最適化を `linear clip=40` と `sqrt clip=40` で比較し、採用ゲート到達可能性を評価することを目的とする。

## 2. 実行条件

- 対象窓: `2024-2025`（Fail-Fast単窓）
- 最適化方式: `model_reoptimizer.py --objective-mode e2e --single-window`
- trial内処理:
  1. Walk-Forward で OOF 生成
  2. 固定戦略へ差し戻し
  3. `selection_score` を objective として返却
- 探索空間:
  - `num_leaves`, `max_depth`, `min_child_samples`, `min_child_weight`
  - `learning_rate`, `subsample`, `colsample_bytree`
  - `reg_alpha`, `reg_lambda`, `n_estimators`
  - `calibration_method`（`none` / `platt` / `isotonic`）
- 乱数: `seed=42`
- 並列制御: `OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`

## 3. 実行コマンド

### 3.1 linear clip=40（比較基準）

- trial数: 20
- 出力: `artifacts/model_reoptimization/phase45_e2e_linear40_failfast_2024_2025/`

### 3.2 sqrt clip=40（分岐B）

- trial数: 30
- 出力: `artifacts/model_reoptimization/phase45_e2e_sqrt40_failfast_2024_2025/`

## 4. 結果サマリ

| setting              | trials | best objective | roi3_best | selection_score | best calibration | best logloss_cal |
| -------------------- | -----: | -------------: | --------: | --------------: | ---------------- | ---------------: |
| linear clip=40 (E2E) |     20 |      -572.5047 |    0.8546 |          0.1932 | none             |         0.257666 |
| sqrt clip=40 (E2E)   |     30 |      -510.5898 |    0.9784 |          0.1945 | isotonic         |         0.224212 |

補足:

- `sqrt` 最良trial（trial=18）:
  - `roi3_best=0.9784313725`
  - `selection_score=0.1944958638`
  - `max_drawdown=-0.0073388482`
  - `n_bets=1357`
- `linear` 最良trial（trial=10）:
  - `roi3_best=0.8546042003`
  - `selection_score=0.1932093272`
  - `max_drawdown=-0.0090542304`
  - `n_bets=1208`

## 5. 解釈

1. `sqrt clip=40` は `linear clip=40` に対して objective と ROI3 をともに改善した。
2. `sqrt` は重みなし baseline（約0.93）を超過したが、採用ゲート `roi_slippage_3pct >= 1.00` は未達である。
3. ROI Proxy 学習であっても `calibration=none` が常に最良とは限らない。今回の最良は `isotonic` であり、calibration固定規約は不適切である。

## 6. 判断

- Go（継続）:
  - `sqrt clip=40` を `T4.5-02` の主系列として継続する。
- No-Go（本採用）:
  - `roi3 < 1.00` のため、現時点の本採用は不可とする。

## 7. 外挿検証（2023-2024）

`sqrt clip=40 + isotonic` 最良設定を逆風窓へそのまま適用し、過剰適合耐性を確認した。

| window    | setting                        | roi_slippage_3pct_best | selection_score | max_drawdown | n_bets | 判定                       |
| --------- | ------------------------------ | ---------------------: | --------------: | -----------: | -----: | -------------------------- |
| 2023-2024 | sqrt clip=40 + isotonic (外挿) |                 0.8441 |          0.1878 |      -0.0162 |   1538 | FAIL（baseline比でも劣後） |
| 2023-2024 | baseline（重みなし, 正本参照） |                 0.8518 |               - |            - |      - | 参照                       |

補足:

- run結果: `decision=FAIL`
- fail理由:
  - `ROI不足: 0.844 < 1.030`
  - `3%劣化時ROI不足: 0.844 < 1.000`

## 8. 判断更新

1. `sqrt` E2E は 2024-2025 では有効であったが、2023-2024 外挿で再現しなかった。
2. 2窓同時成立（`roi_slippage_3pct >= 1.00`）は未達であり、T4.5-02 の本採用は不可である。
3. Vanguard の次フェーズは `T4.5-03`（`is_profitable_bet` メタモデル）へ移行する。

## 9. 次アクション

1. `T4.5-03` の学習データ設計（執行判定ラベル生成）を開始する。
2. `pred_proba`, `implied_prob`, `odds`, `sc_only` を主入力に A/B 比較を設計する。
3. 既存ドメインガードはベースラインとして保持し、メタモデルが上回る場合のみ置換する。
