# E-18 オッズ帯別スリッページ仕様メモ（2026-03-09）

> 証跡区分: 設計仕様  
> 正本参照: `docs/analysis/roadmap.md`

## 1. 目的

一律 `3%` スリッページ仮定を初期安全値として維持しつつ、実運用における
オッズ帯域ごとの約定影響差を監査可能にするため、帯域別評価仕様を定義する。

## 2. 適用範囲

本仕様は `T4.5-03` の MVP暫定候補B
（`meta_model_t503_mvp_e2e_20260309_guardrail_relaxed.toml`）に適用する。

- 対象レイヤー: 執行判定評価（`meta_model_runner` 系）
- 対象指標: `roi_proxy_corrected`, `max_drawdown`, `n_bets`
- 目的: スリッページ仮定の保守性確認とドリフト検知

## 3. オッズ帯域定義（初期固定）

1. `B1`: `3.5 <= odds_t30 < 10.0`
2. `B2`: `10.0 <= odds_t30 < 30.0`
3. `B3`: `30.0 <= odds_t30 <= 75.0`

境界値は右開区間を基本とし、最上位帯のみ右閉区間とする。

## 4. スリッページ評価仕様

### 4.1 初期評価値（固定）

- 既存判定は一律 `slippage_rate = 0.03` を維持する。
- `Go/Conditional Go/No-Go` の一次判定も当面は一律 `3%` 系で継続する。

### 4.2 監査用帯域別実測

各週次バッチで、BET行を帯域へ割り付けて以下を記録する。

1. `band`
2. `n_bets`
3. `hit_rate`
4. `roi_t30_band`
5. `roi_confirmed_band`
6. `slippage_impact_band = roi_t30_band - roi_confirmed_band`

補足:

- `roi_t30_band`: `odds_t30` ベースの約定仮定で算出
- `roi_confirmed_band`: `odds_confirmed` ベースの約定仮定で算出

## 5. 監査CSVの最小スキーマ

`artifacts/correction_factor/weekly/slippage_band_audit_YYYYMMDD.csv` を出力する。

必須列:

1. `run_date`
2. `run_name`
3. `band`
4. `n_bets`
5. `roi_t30_band`
6. `roi_confirmed_band`
7. `slippage_impact_band`
8. `correction_factor_conservative`
9. `real_confirmed_bets`
10. `proxy_confirmed_bets`
11. `real_confirmed_ratio`

## 6. 判定ルール（運用）

1. `n_bets < 30` の帯域は参考値扱いとし、単独で判定を行わない。
2. 2週連続で `slippage_impact_band` が悪化し、かつ全体 `roi_proxy_corrected` が
   `1.00` 未満になった場合、`Conditional Go` 維持とする。
3. 補正係数ドリフト閾値（`8%/12%`）は従来ルールを優先し、本仕様で上書きしない。

## 7. 次フェーズ実装タスク

1. `meta_model_runner` 出力に帯域列（`slippage_band`）を追加する。
2. `correction_factor_estimator` に帯域集計CSV出力オプションを追加する。
3. `E-17` の週次進捗ログへ帯域別監査結果を併記する。

## 8. 受入条件（CG-3完了条件）

1. 本仕様が `roadmap.md` / `model-and-text-protocol.md` / `betting-optimization-design.md` / `docs/README.md` から参照可能であること。
2. 監査CSVのスキーマが文書化され、次担当者が再現可能であること。
3. 本仕様に反する運用（帯域未集計でのGo昇格）を禁止すること。

## 9. 共通特徴最小セット v0（長期学習用）

非定常性とスキーマ時代差を分離するため、2000年以降の長期データ学習では
以下の「共通特徴最小セット v0」を採用する。

### 9.1 目的

1. 長期データは学習母集団として活用する。
2. 採用判定ゲートは近年窓（`T-30` 因果整合評価）を正本とする。
3. 時代差の大きい特徴を本番判定へ混入させない。

### 9.2 v0 の採用カテゴリ

1. レース条件:
   - `distance`, `track_cd`, `course_cd`, `starter_count`, `month`
2. 基礎市場特徴:
   - `odds_t30`, `implied_prob`, `odds_rank_t30`
3. モデル由来の相対特徴:
   - `pred_proba`, `pred_rank`, `base_pred_proba_rank`, `confidence_gap`, `base_ev`
4. レース文脈集約:
   - `race_confidence_gap_max`, `race_implied_prob_std`, `race_odds_cv`

### 9.3 v0 から除外するカテゴリ

1. テキスト系特徴（`sc_*` など）
2. 時代差の大きい拡張派生特徴
3. 由来が曖昧な欠損補完列

### 9.4 運用ルール

1. v0 を変更する場合は `roadmap.md` / `model-and-text-protocol.md` / `betting-optimization-design.md` / `docs/README.md` を同時改訂する。
2. 長期学習で改善しても、採用判定は近年窓ゲートを優先する。
3. v0 外の研究特徴は研究トラックでのみ評価し、本番トラックへ直結しない。

### 9.5 実装反映状況（2026-03-09）

`build_training_dataset.py` で v0 契約の再構築を完了した。
詳細な実行証跡は `E-19` を一次参照とする。

要点:

1. `odds_t30` 欠損時に `odds`（確定オッズ）フォールバックを許容した。
2. 監査指標として `rows_with_t30`、`rows_with_proxy_odds`、
   `effective_odds_coverage_rate` を `dataset_meta.json` へ保存した。
3. 長期レーンは `rows_train_long=1,115,195` まで復旧した。

## 10. 実装反映状況（2026-03-17）

本仕様の `4.2` / `5` / `7` は以下のとおり実装反映済みである。

1. `correction_factor_estimator.py` で `slippage_band_audit` を生成し、
   `summary.json` へ帯域別メトリクスを保存する。
2. 監査CSVを
   `artifacts/correction_factor/weekly/slippage_band_audit_YYYYMMDD.csv`
   へ出力する。
3. `mvp_weekly_summary.py` で `slippage_band_monitoring` を週次JSONへ連携する。
4. `build_weekly_comparison_report.py` で最悪帯域を横断比較できるようにする。
5. `meta_model_runner.py` / `meta_model_optimizer.py` で
   `strategy.band_slippage_rates` を読込可能とし、目的関数評価に帯域別スリッページ率を反映できるようにする。
6. `scripts/calibrate_band_slippage_rates.py` で監査CSVから暫定推奨率を算出し、
   `configs/backtest/*.toml` の `strategy.band_slippage_rates` 更新判断に利用できるようにする。

## 11. 過去期間シャドー検証（2026-03-17）

高オッズ帯の監査母数不足を解消するため、過去期間（`2024w46`〜`2026w11`）で
広帯域シャドー設定（`threshold=-0.95`, `trigger_mode=absolute`,
`max_bets_per_race=3`, `min_odds=3.5`, `max_odds=75.0`）を適用し、
`estimate-correction` を再実行した。

実施内容:

1. `run_name=correction_factor_<week>_week_shadow_wide` を用いて週次監査を追加蓄積した。
2. `calibrate_band_slippage_rates.py` に `--run-name-regex` を追加し、
   シャドー系 run のみを抽出して再キャリブレーション可能にした。
3. 出力先:
   `artifacts/correction_factor/weekly/band_slippage_calibration_shadow_wide_20260317.json`

結果要約:

1. `3.5-10`: `total_bets=10756`（十分な母数）
2. `10-30`: `total_bets=1784`（十分な母数）
3. `30+`: `total_bets=6`（母数不足）
4. すべての帯域で `weighted_slippage_impact_band=0.0` となり、
   暫定推奨率は `0.03/0.03/0.03` を維持した。
5. 今後の率更新判定は `min_real_confirmed_ratio`（既定 `0.30`）を満たす帯域に限定する。
6. `confirmed_odds_source_breakdown` 集計では `predictions.odds_t30` のみ（`12546`件）であり、
   実測確定オッズ未取得のため `weighted_real_confirmed_ratio=0.0` であった。

解釈:

1. `10-30` 帯までの「母数不足」課題は解消した。
2. 現行の監査定義では、率更新の根拠となる差分シグナルは未検出である。
3. `30+` は引き続き実運用データの蓄積が必要である。

## 12. 実測確定オッズ供給の復旧（2026-03-17）

`build_confirmed_odds_source.py` を拡張し、`--fetch-from-db` 指定時に
`race_entries(data_division='7')` から `odds` を取得できるようにした。
`run_weekly_pipeline.py` も `--confirmed-odds-source` 未指定時に
DB取得ルートを自動使用する。

検証結果（`shadow_wide_db`）:

1. 70週バックフィルで `missing_after=0` を維持した。
2. `confirmed_odds_source_breakdown` は `base.odds` のみとなり、
   `weighted_real_confirmed_ratio` は `3.5-10` / `10-30` で `1.0` を確認した。
3. それでも `weighted_slippage_impact_band=0.0` であり、
   現時点の推奨率は `0.03/0.03/0.03` を維持する。

解釈:

1. これまでの「proxyのみ」問題は解消した。
2. 差分が出ない主因は供給不備ではなく、現行評価条件下で
   `odds_t30` と `confirmed_odds` の実測差が小さい点にある。

## 13. 引継ぎ参照（2026-03-17）

本仕様の実装差分、実行手順、成果物パス、レビュー是正、再実行チェックリストは
以下の引継ぎ証跡を一次参照とする。

- `docs/analysis/evidence/phase45/slippage-audit-handover-20260317.md`（E-21）
