# E-19 長期学習v0データセット再構築証跡（2026-03-09）

> 証跡区分: データ基盤実行証跡  
> 正本参照: `docs/analysis/roadmap.md`

## 1. 目的

2000年以降の長期学習母集団を「共通特徴最小セット v0」で再構築し、
`train_long` と `gate_recent` の2レーンを安定生成できることを確認する。

## 2. 背景

初版の `build_training_dataset.py` では `odds_t30 > 0` を厳格必須としていたため、
`T-30` が薄い長期区間が大量に脱落し、`rows_train_long=0` となった。

この状態は、`E-18` で定義した「長期データは用途分離して活用する」という方針と
整合しないため、抽出・バリデーション条件を改修した。

## 3. 実装変更

対象ファイル:

- `src/vanguard/analysis/build_training_dataset.py`

主な変更点:

1. `odds_t30` 欠損時のフォールバック:
   - `odds_t30_actual`（実測）を保持
   - 欠損時は `odds`（確定オッズ）を `odds_proxy_confirmed` として補完
   - 補完後 `odds_t30` を学習入力として採用
2. 監査列の追加:
   - `is_t30_proxy`
3. `dataset_meta.json` の追加指標:
   - `rows_with_t30`
   - `rows_with_proxy_odds`
   - `effective_odds_coverage_rate`
4. 欠損率アサーションの補正:
   - プレースホルダー列（`pred_proba` 等）を欠損率算定から除外

## 4. 実行コマンド

```bash
uv run task analysis:build-training-dataset -- --config "configs/backtest/training_dataset_v0_2000_2025.toml"
```

## 5. 実行結果（最終）

出力:

- `artifacts/training_dataset_v0_2000_2025/dataset_meta.json`

主要結果:

1. 行数:
   - `rows_raw = 1,256,717`
   - `rows_validated = 1,256,717`
   - `rows_train_long = 1,115,195`
   - `rows_gate_recent = 141,522`
2. オッズ被覆:
   - `rows_with_t30 = 47,497`
   - `rows_with_proxy_odds = 1,209,220`
   - `t30_coverage_rate_raw = 0.0378`
   - `effective_odds_coverage_rate = 1.0`
3. 欠損率:
   - `feature_missing_rate = 0.0`
4. アサーション:
   - `T-30 カバレッジ不足: 0.038 < 0.150` のみ警告
   - `assertion_mode=warn` のためジョブは完了

## 6. 判定

1. 目的であった `train_long` 空集合問題は解消した。
2. `T-30` 実測カバレッジ不足は、長期データの歴史的制約として残る。
3. よって、運用ゲートは従来どおり近年窓を正本とし、
   長期学習側は `effective_odds_coverage_rate` を監査指標として扱う方針が妥当である。

## 7. 次アクション

1. `E-18` の運用ルールに、
   「`odds_t30` 欠損時は `odds` フォールバックを許容し、実測率を別監査する」
   を明文化する。
2. `min_t30_coverage_rate` は「実測率監査」指標として保持し、
   採否の一次判定には `effective_odds_coverage_rate` と近年窓ゲートを優先する。
