# E-21 スリッページ監査引継ぎパック（2026-03-17）

> 証跡区分: 実装・運用引継ぎ  
> 正本参照: `docs/analysis/roadmap.md`  
> 関連仕様: `docs/analysis/evidence/phase45/dynamic-slippage-spec.md`

## 1. 目的

本書は、2026-03-17 時点で実施した動的スリッページ監査の実装・検証・運用導線を、
次担当者がコード閲覧最小で再現できる粒度で引き継ぐことを目的とする。

対象は以下である。

1. 帯域別監査（`3.5-10`, `10-30`, `30+`）の母数拡張
2. 実測確定オッズ供給経路の復旧
3. 監査値キャリブレーションの安全条件（実測比率ゲート）導入
4. レビュー指摘に対する是正（`unknown` 判定、source優先）

## 2. 変更サマリ（ファイル別）

### 2.1 `src/vanguard/analysis/correction_factor_estimator.py`

1. 帯域監査に以下列を追加した。
   - `real_confirmed_bets`
   - `proxy_confirmed_bets`
   - `real_confirmed_ratio`
2. `summary.json` に以下を追加した。
   - `confirmed_odds_source_breakdown`
   - `proxy_confirmed_ratio`
3. `--confirmed-odds-source` を指定した場合、`predictions` 側に `odds_confirmed` が存在していても
   source 側の `odds` を優先上書きするように変更した。
4. `confirmed_is_proxy` 判定に `unknown` / `missing` を含めるように変更した。

### 2.2 `scripts/build_confirmed_odds_source.py`

1. 出力列を `race_id, horse_number, odds, odds_source` に拡張した。
2. `--fetch-from-db` を追加し、`race_entries(data_division='7')` から
   実測 `odds` を取得可能にした。
3. `--base-confirmed-odds-source` を任意化し、CSV未指定時も運用可能にした。
4. 補完優先順を以下で統一した。
   - `base.odds`
   - `predictions.odds_confirmed`
   - `predictions.odds_t30`
   - `predictions.odds`

### 2.3 `scripts/run_weekly_pipeline.py`

1. `--confirmed-odds-source` を任意化した。
2. 未指定時に `analysis:build-confirmed-odds-source --fetch-from-db` を実行する導線へ変更した。

### 2.4 `scripts/calibrate_band_slippage_rates.py`

1. `--run-name-regex` を追加し、監査CSVから run 名で抽出可能にした。
2. `--min-real-confirmed-ratio`（既定 `0.30`）を追加し、実測比率不足時の率更新を禁止した。
3. `per_band` 出力へ `weighted_real_confirmed_ratio` を追加した。

### 2.5 ドキュメント更新

1. `dynamic-slippage-spec.md` に
   - 過去期間シャドー検証
   - 実測確定オッズ供給復旧
     を追記した。
2. 本書（`E-21`）を追加した。

## 3. 実行ログ（時系列）

### 3.1 シャドー監査（実装前提の母数拡張）

1. 対象期間: `2024w46`〜`2026w11`
2. 条件:
   - `threshold=-0.95`
   - `trigger_mode=absolute`
   - `max_bets_per_race=3`
   - `min_odds=3.5`
   - `max_odds=75.0`
3. run 名:
   - `correction_factor_<week>_week_shadow_wide`
   - 追試: `..._shadow_wide_v2`
   - DB実測復旧後: `..._shadow_wide_db`

### 3.2 実測確定オッズ復旧の検証

1. 単週検証:
   - 入力: `artifacts/monitoring/mvp_weekly/2026w11_predictions_meta_week.csv`
   - 生成: `confirmed_source_2026w11_dbcheck.csv`
   - 結果: `odds_source=base.odds` が 100%
2. 期間検証:
   - 70週バックフィル（`2024w46`〜`2026w11`）
   - 各週 `missing_after=0`
   - 監査 root: `artifacts/correction_factor_db_hist`

## 4. 主要成果物（パス固定）

### 4.1 キャリブレーションJSON

1. proxy中心検証:
   - `artifacts/correction_factor_shadow_v2/weekly/band_slippage_calibration_shadow_wide_v2_20260317.json`
2. DB実測復旧後:
   - `artifacts/correction_factor_db_hist/weekly/band_slippage_calibration_shadow_wide_db_20260317.json`

### 4.2 週次監査CSV

1. proxy系:
   - `artifacts/correction_factor_shadow_v2/weekly/slippage_band_audit_20260317.csv`
2. DB実測系:
   - `artifacts/correction_factor_db_hist/weekly/slippage_band_audit_20260317.csv`

### 4.3 単週検証（レビュー用）

1. source優先・proxy判定是正後:
   - `artifacts/correction_factor_dbcheck/correction_factor_2026w11_week_dbcheck_afterfix/20260317-201452/summary.json`

## 5. 結果要約（運用判断に必要な数値）

### 5.1 proxy中心（復旧前）

1. `3.5-10`: `total_bets=10756`
2. `10-30`: `total_bets=1784`
3. `30+`: `total_bets=6`
4. `weighted_real_confirmed_ratio=0.0`（実測未供給）
5. 推奨率: `0.03 / 0.03 / 0.03`（据え置き）

### 5.2 DB実測復旧後

1. `3.5-10`: `weighted_real_confirmed_ratio=1.0`
2. `10-30`: `weighted_real_confirmed_ratio=1.0`
3. `30+`: `total_bets=6`（依然不足）
4. `weighted_slippage_impact_band=0.0` は継続
5. 推奨率: `0.03 / 0.03 / 0.03`（据え置き）

## 6. レビュー指摘と是正

### 6.1 指摘1: `unknown` が実測扱いになる

1. 問題:
   - `unknown` が proxy 判定から漏れ、`real_confirmed_ratio` を過大評価する。
2. 是正:
   - `proxy_sources` に `unknown` / `missing` を追加した。

### 6.2 指摘2: source 指定時に `predictions` が優先される

1. 問題:
   - `odds_confirmed` が predictions 側に存在すると source が適用されない。
2. 是正:
   - `--confirmed-odds-source` 指定時は常時マージし、source 側 `odds` を優先上書きする。

## 7. 再実行チェックリスト（引継ぎ先向け）

### 7.1 実装チェック

1. `uv run ruff check scripts/build_confirmed_odds_source.py scripts/run_weekly_pipeline.py scripts/calibrate_band_slippage_rates.py src/vanguard/analysis/correction_factor_estimator.py`
2. `uv run ruff format --check scripts/build_confirmed_odds_source.py scripts/run_weekly_pipeline.py scripts/calibrate_band_slippage_rates.py src/vanguard/analysis/correction_factor_estimator.py`

### 7.2 単週検証

1. `analysis:build-confirmed-odds-source` を `--fetch-from-db` で実行する。
2. 出力CSVの `odds_source` が `base.odds` 優勢であることを確認する。
3. `analysis:estimate-correction` 実行後、`summary.json` の
   - `confirmed_odds_source_breakdown`
   - `proxy_confirmed_ratio`
   - `slippage_band_audit[].real_confirmed_ratio`
     を確認する。

### 7.3 期間検証

1. `2024w46`〜`2026w11` を対象に週次ループ実行する。
2. `slippage_band_audit_YYYYMMDD.csv` を更新する。
3. `analysis:calibrate-band-slippage` を `--run-name-regex` 指定で実行する。

## 8. 残課題

1. `30+` 帯の母数不足（`total_bets < min_bets_per_band`）が継続している。
2. 実測復旧後も `slippage_impact_band=0.0` が継続している。
3. 次段は、母数蓄積または評価粒度（週次以外）見直しの実験設計が必要である。

## 9. 次担当者の開始地点

1. 正本判断は `roadmap.md` の `15.6.10` と `15.6.11` を読む。
2. 実装・運用詳細は本書（`E-21`）を読む。
3. 帯域仕様の定義は `E-18`（`dynamic-slippage-spec.md`）を読む。
