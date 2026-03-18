# Vanguard 運用ガイド（週次運用・障害対応・根本改善）

---

## Part 1: 週次運用手順

Vanguard 外部収集DB受入チェックリスト（5分運用版）の内容を以下に示す。

### 1. 目的

本チェックリストは、競馬データ収集機構が Vanguard 外部に存在する前提で、Vanguard 側の週次運用を安全に開始するための受入確認手順を定義するものである。  
本書は「新規設計」ではなく、既存設計（`CG-1/CG-2/CG-4`）を運用証跡で閉じるための実行手順に限定する。

### 2. 適用範囲

- 対象フェーズ: `T4.5-03` の `Conditional Go -> Go` 昇格運用
- 対象タスク: `CG-1`（件数蓄積）, `CG-2`（補正係数監視）, `CG-4`（昇格判定）
- 非対象: 外部収集基盤の実装、オッズ帯別仕様の新規設計（`CG-3` は完了済み）
- 補足: 外部収集基盤の設計詳細は `docs/architecture/data-platform-design.md` を参照すること

### 3. 事前入力（開始前に埋める）

- `WEEK_LABEL`: 例 `2026w12_week2`（`YYYYwWW` 形式を先頭に含める。例: `2026w10`）
- `RUN_CONFIG_PATH`: 例 `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`
- `RUN_META_PATH`: `meta_model_runner` 実行後に確定
- `PREDICTIONS_META_PATH`: `meta_model_runner` 実行後に確定（`predictions_meta.csv`）
- `PREDICTIONS_WEEK_PATH`: 対象週のみに絞った `predictions_meta_week.csv`
- `CONFIRMED_ODDS_SOURCE_PATH`: 例 `artifacts/correction_factor/weekly/confirmed_source_YYYYMMDD.csv`
- `CORRECTION_SUMMARY_PATH`: `correction_factor_estimator` 実行後に確定（`summary.json`）

補足:

- `WEEK_LABEL` 先頭の `YYYYwWW` から対象 ISO 週（開始日/終了日）を自動推定し、週次JSONへ記録する。
- `traceability.latest_race_date_in_target_week` が `true` の週のみ、`CG-1` 累積件数へ加算する。

### 4. 5分実行手順（毎週固定）

#### 4.0 推奨: 週次ワンコマンド実行

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<WEEK_LABEL>" \
  --run-config-path "<RUN_CONFIG_PATH>" \
  --confirmed-odds-source "<CONFIRMED_ODDS_SOURCE_PATH>" \
  --warn-bet-size-scale 0.5 \
  --count-for-cg1
```

補足:

1. 本コマンドは `meta-model-run` -> `filter-weekly-predictions` -> `estimate-correction` -> `mvp-weekly-summary` を連続実行する。
2. `confirmed_source_<WEEK_LABEL>_auto.csv` を自動生成して `estimate-correction` へ渡す。
3. 対象週抽出後の件数が 0 件の場合は失敗で停止する（擬似的な成功を防止する）。
4. 実行後に `weekly_comparison.csv/.md` を自動更新する。
5. 週次運用では `RUN_CONFIG_PATH=configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml` を正本とする。

#### 4.1 Step 1: CG-1 実行（フォワード1回）

```bash
uv run task analysis:meta-model-run -- \
  --config "<RUN_CONFIG_PATH>"
```

確認:

1. 最新の実行ディレクトリを控えること。
2. `<run_dir>/run_meta.json` のパスを `RUN_META_PATH` として記録すること。
3. `<run_dir>/predictions_meta.csv` のパスを `PREDICTIONS_META_PATH` として記録すること。

#### 4.2 Step 2: 週限定 predictions を作成

```bash
uv run task analysis:filter-weekly-predictions -- \
  --week-label "<WEEK_LABEL>" \
  --input-path "<PREDICTIONS_META_PATH>" \
  --output-path "artifacts/monitoring/mvp_weekly/<WEEK_LABEL>_predictions_meta_week.csv"
```

確認:

1. 週限定ファイルのパスを `PREDICTIONS_WEEK_PATH` として記録すること。
2. 抽出結果が 0 件でないことを確認すること。

#### 4.3 Step 3: CG-2 実行（補正係数再較正）

```bash
uv run task analysis:estimate-correction -- \
  --predictions-path "<PREDICTIONS_WEEK_PATH>" \
  --confirmed-odds-source "<CONFIRMED_ODDS_SOURCE_PATH>" \
  --threshold -0.754451197680808 \
  --trigger-mode race_top1 \
  --trigger-topk 1 \
  --max-bets-per-race 1 \
  --slippage-rate 0.03 \
  --min-odds 5.0 \
  --max-odds 43.0 \
  --run-name "correction_factor_<WEEK_LABEL>"
```

確認:

1. 最新の実行ディレクトリを控えること。
2. `<run_dir>/summary.json` のパスを `CORRECTION_SUMMARY_PATH` として記録すること。

#### 4.4 Step 4: 週次サマリ更新

```bash
uv run task analysis:mvp-weekly-summary -- \
  --week-label "<WEEK_LABEL>" \
  --run-meta-path "<RUN_META_PATH>" \
  --correction-summary-path "<CORRECTION_SUMMARY_PATH>" \
  --predictions-path "<PREDICTIONS_WEEK_PATH>" \
  --warn-bet-size-scale 0.5 \
  --count-for-cg1
```

出力確認:

1. `artifacts/monitoring/mvp_weekly/<WEEK_LABEL>.json`
2. `artifacts/monitoring/mvp_weekly/progress.json`
3. `<WEEK_LABEL>.json` の `traceability.target_week` と `traceability.data_range` が妥当であること
4. `<WEEK_LABEL>.json` の `cg1_count_eligible` が `true` であること
5. `<WEEK_LABEL>.json` の `operation_recommendation.action` を次週設定へ反映すること

#### 4.5 即時判定ルール（実行直後）

`progress.json` と当該週のサマリJSONを使い、以下を判定すること。

1. `cg1_cumulative_n_bets >= 300`
2. `roi_proxy_corrected >= 1.00`
3. `max_drawdown >= -0.20`
4. `cf_drift_status` が `ok/warn/stop` のいずれであるか

判定基準:

- `ok`: ドリフト率 `< 8%`（運用継続）
- `warn`: ドリフト率 `>= 8% and < 12%`（`Conditional Go` 継続、縮小判断対象）
- `stop`: ドリフト率 `>= 12%`（`No-Go` 再審査対象）

補足:

- 本運用チェックは `T-30` 主軸ランを対象とする。
- 採用ゲート閾値（`cg1_cumulative_n_bets >= 300` を含む）は据え置き運用とする。

#### 4.6 異常時アクション（短縮版）

#### 4.6.1 データ受入異常

- `run_meta.json` または `summary.json` が生成されない場合、当週判定を `保留` とすること。
- 原因を「入力欠損 / 実行失敗 / 設定差分」に分類して記録すること。
- 収集基盤側の再投入完了まで `CG-1` 累積加算を停止すること。

#### 4.6.2 運用停止異常

- `cf_drift_status=stop` の週は自動的に `No-Go` 再審査対象とすること。
- `warn` が連続した場合は、`roadmap.md` と `E-17` の運用ルールに従い縮小または停止を判定すること。

#### 4.7 週次記録テンプレート（コピペ用）

```md
## <WEEK_LABEL> 週次運用記録

- run_meta_path: <RUN_META_PATH>
- correction_summary_path: <CORRECTION_SUMMARY_PATH>
- cg1_cumulative_n_bets: <value>
- roi_proxy_corrected: <value>
- max_drawdown: <value>
- cf_drift_rate: <value>
- cf_drift_status: <ok/warn/stop>
- operation_recommendation.action: <continue/shrink/stop>
- operation_recommendation.recommended_bet_size_scale: <1.0/0.5/0.0 等>
- target_week: <YYYY-WWW / start-end>
- data_range: <min_race_date ~ max_race_date>
- cg1_count_eligible: <true/false>
- cg1_count_exclusion_reason: <ok/target_week_data_mismatch/...>
- 判定: <継続 / Conditional Go維持 / No-Go再審査>
- 備考: <異常・対応・次週アクション>
```

#### 4.8 週次運用記録（実績）

#### 4.8.1 2026w10 週次運用記録

- run_meta_path: `artifacts/meta_model/meta_model_t503_weekly_w10_v1/20260310-075449/run_meta.json`
- correction_summary_path: `artifacts/correction_factor/correction_factor_2026w10_week_only/20260310-080510/summary.json`
- cg1_cumulative_n_bets: `12`
- roi_proxy_corrected: `0.9942`
- max_drawdown: `0.0`
- cf_drift_rate: `0.0%`
- cf_drift_status: `ok`
- operation_recommendation.action: `continue`
- operation_recommendation.recommended_bet_size_scale: `1.0`
- target_week: `2026w10 / 2026-03-02 ~ 2026-03-08`
- data_range: `2026-03-07 ~ 2026-03-08`
- cg1_count_eligible: `true`
- cg1_count_exclusion_reason: `ok`
- 判定: `Conditional Go維持`
- 備考: `E-23 rev3 (Split Odds) によりcf_ref=1.0 / cf_drift=0.0 は正常。補正係数は不要（確定オッズ直接決済）。`

#### 4.8.2 2026w11 週次運用記録

- run_meta_path: `artifacts/meta_model/meta_model_t503_weekly_operation_emb_training_v2/20260317-192337/run_meta.json`
- correction_summary_path: `artifacts/correction_factor/correction_factor_2026w11_week_only/20260317-192452/summary.json`
- cg1_cumulative_n_bets: `22`
- roi_proxy_corrected: `2.628`
- max_drawdown: `0.0`
- cf_drift_rate: `0.0%`
- cf_drift_status: `ok`
- operation_recommendation.action: `continue`
- operation_recommendation.recommended_bet_size_scale: `1.0`
- target_week: `2026w11 / 2026-03-09 ~ 2026-03-15`
- data_range: `2026-03-14 ~ 2026-03-15`
- cg1_count_eligible: `true`
- cg1_count_exclusion_reason: `ok`
- 判定: `Conditional Go維持`
- 備考: `E-23 rev3 (Split Odds) によりcf_ref=1.0 / cf_drift=0.0 は正常。W11到達に合わせて長期OOFとメタデータセットを 2026-03-15 まで更新済み。Split Odds で ROI=1.2127（補正不要）。`

---

## Part 2: インシデント分類と対応

以下は、予測アルゴリズム運用における障害・劣化・データ不整合の一次対応手順を標準化するための正本である。Web UI 障害手順ではなく、モデル運用（学習/推論/週次監査）に限定する。

適用範囲:

- 週次運用パイプライン: `scripts/run_weekly_pipeline.py`
- 監査集計: `scripts/mvp_weekly_summary.py`, `scripts/build_weekly_comparison_report.py`
- 判定成果物: `artifacts/meta_model/*/run_meta.json`, `artifacts/monitoring/mvp_weekly/progress.json`, `artifacts/monitoring/mvp_weekly/weekly_comparison.csv`

---

## 5. 監視対象と閾値

### 5.1 採用ゲート（継続監視）

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`
- `n_bets >= 150`
- `p20_weekly_bets >= 2.0`

### 5.2 運用SLO（停止判断）

- 補正係数ドリフト:
  - `>= 0.08` で `warn`
  - `>= 0.12` で `stop`
  - `warn` 2回連続で `stop`
- 日次停止:
  - 連敗数 `>= 6` で停止
- 段階開放判定（Phase2）:
  - 8週 `roi_proxy_corrected >= 1.03`
  - 8週 `max_drawdown >= -0.05`
  - 8週 `n_bets >= 250`

## 6. インシデント分類

### I1: 件数不足

- 症状:
  - `n_bets` の急減
  - 週次で `cg1_count_eligible=false` が連続
- 典型原因:
  - 週データ抽出不整合
  - 閾値/オッズ帯設定ドリフト
  - 入力期間ずれ

### I2: 収益劣化

- 症状:
  - `roi_proxy_corrected < 1.00`
  - `max_drawdown` 悪化が継続
- 典型原因:
  - 市場構造変化
  - 係数再較正不足
  - 特徴量寄与変化

### I3: データ整合崩れ

- 症状:
  - 対象週抽出結果が 0 件
  - `predictions_meta.csv` 未生成
  - 週ラベルと `race_date` 範囲が不一致
- 典型原因:
  - 入力パス誤り
  - 週ラベル誤指定
  - 上流生成失敗

### I4: スリッページ監査不能

- 症状:
  - `slippage_band_audit_path` が欠落
  - 帯域キャリブレーションが継続スキップ
- 典型原因:
  - correction summary 不備
  - 監査ファイル出力パス不整合

## 7. 初動手順と対応

### 7.1 初動手順（共通）

1. 当該週の成果物パスを固定する
   - `run_meta.json`
   - `<week_label>_summary.json`
   - `weekly_comparison.csv`
2. `I1-I4` のどれに該当するか分類する
3. `stop` 判定時は新規実行を止める
4. 原因切り分け後、是正アクションを記録して再実行する

### 7.2 I1 件数不足

1. `weekly_comparison.csv` で直近8週の `n_bets` 推移を確認する
2. `progress.json` の `cg1_count_eligible` 理由を確認する
3. `run_weekly_pipeline.py` の `--week-label` と対象週データ範囲を照合する
4. 設定差分（`threshold`, `min_odds`, `max_odds`）を確認する
5. 是正後、同一週で再実行し差分を記録する

### 7.3 I2 収益劣化

1. `run_meta.json` から `roi_proxy_corrected`, `max_drawdown`, `n_bets` を確認する
2. `cf_drift_rate` と `cf_drift_status` を確認する
3. `warn/stop` 閾値超過なら縮小または停止ルールを適用する
4. `E-26` 判定（`domain_guard`, `burden_ratio`）に基づき A/B 条件を再評価する
5. 再実行時は比較対象を固定し、週次比較表へ追記する

### 7.4 I3 データ整合崩れ

1. `predictions_meta.csv` 存在確認
2. `scripts/filter_predictions_by_week.py` の出力件数確認
3. `week_label` 形式（`YYYYwWW`）確認
4. 週抽出後 0 件なら実行失敗として扱い、擬似成功を禁止する

### 7.5 I4 スリッページ監査不能

1. `correction_summary.json` の `slippage_band_audit_path` を確認する
2. 監査ファイル存在を確認する
3. 存在する場合は `analysis:calibrate-band-slippage` を手動実行する
4. 欠落が継続する場合は当週を `Conditional Go` とし是正期限を設定する

### 7.6 標準コマンド

週次実行:

```bash
uv run python scripts/run_weekly_pipeline.py \
  --week-label "<YYYYwWW>" \
  --run-config-path "configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml" \
  --cf-ref 1.0
```

週次比較レポート再生成:

```bash
uv run python scripts/build_weekly_comparison_report.py
```

## 8. 停止・復旧判定と記録テンプレート

### 8.1 停止条件

以下のいずれかを満たす場合、当週を停止とする。

1. `cf_drift_status = stop`
2. 日次停止条件発火（連敗数閾値超過）
3. 入力整合崩れで対象週 0 件

### 8.2 復旧条件

以下を満たした場合のみ復旧とする。

1. 原因と対策が週次サマリに記録されている
2. 同一条件の再実行で成果物が再生成される
3. `weekly_comparison.csv` に比較差分が反映される

### 8.3 インシデント記録テンプレート

週次インシデント記録は以下の最小項目を持つこと。

- `week_label`
- インシデント分類（I1-I4）
- 主要指標（ROI/DD/bets/cf_drift）
- 原因仮説
- 是正内容
- 再実行結果
- 判定（Go / Conditional Go / No-Go）

---

## Part 3: 根本改善計画

---

## 9. 目的

`Conditional Go` が長期化する構造要因を特定し、  
`Go` 判定へ到達するための根本改善タスクを定義する。

本書は運用手順の小修正ではなく、評価系・目的関数・データ契約の再設計を対象とする。

## 10. 現状認識（2026-03 時点）

- 週次運用の自動化（ワンコマンド実行、週限定評価、比較レポート）は実装済みである。
- 一方で `cf_drift_status=warn` が継続し、`bet_size_scale=0.5` の縮小運用が必要な状態である。
- 週次 `n_bets` は小さく、単週評価のみでの統計安定性は不足している。

## 11. 根本課題（3本柱）

### 11.1 補正係数依存の歪み

- 問題:
  - `confirmed_source` に fallback 補完が含まれると、`correction_factor` が実勢を反映しづらくなる。
  - 結果として `warn` 判定が構造的に張り付きやすくなる。
- 目標:
  - 補正係数監査を「真の確定オッズ」のみで実施し、ドリフト判定の意味を回復すること。

### 11.2 母集団不足（n_bets ボトルネック）

- 問題:
  - 週次の候補母集団が小さく、`n_bets` の分散影響が大きい。
  - 単一閾値・単一レーン前提では件数制約とROIの両立が難しい。
- 目標:
  - 件数制約を明示的に扱う評価設計へ移行し、`n_bets` の下振れ耐性を改善すること。

### 11.3 一律スリッページ仮定の限界

- 問題:
  - 現行の一律 `3%` はオッズ帯差を吸収できず、期待値推定を歪める。
- 目標:
  - `3.5-10 / 10-30 / 30+` の帯域別実測を評価式へ直結すること。

## 12. 改善ロードマップ（実装順）

### フェーズA: 真の確定オッズ化（最優先）

1. `confirmed_source` の正本入力を真の確定オッズへ切替する。
2. fallback 補完は監査用の代替モードとして分離し、本番判定では無効化する。
3. 週次サマリに「確定オッズ真値カバレッジ率」を追加する。

完了条件:

- 週次判定で使用する `confirmed_source` が真値由来であること。
- fallback 依存率が監査できること。

### フェーズB: `cf_ref` 再ベースライン

1. 現行運用定義（週限定評価、真値確定オッズ）で `cf_ref` を再推定する。
2. `warn/stop` 閾値（8%/12%）の妥当性を再監査する。

完了条件:

- 新 `cf_ref` と閾値根拠をドキュメント化し、設定へ反映すること。

### フェーズC: 帯域別スリッページの実装

1. 帯域別スリッページ実測ジョブを常設化する。
2. `estimate-correction` / 週次評価式に帯域別率を適用する。

完了条件:

- 一律 `3%` 依存を解消し、帯域別率での週次評価が標準化されること。

### フェーズD: 件数制約込みの再最適化

1. `n_bets` 下限をハード制約に含む再探索を実施する。
2. 週単体判定に加えて複数週ローリング判定を導入する。

完了条件:

- `roi_proxy_corrected` と `n_bets` を同時に満たす候補が、複数週で再現可能であること。

## 13. 判定更新ルール（Go 再審査）

`Go` 判定へ更新するには、以下を同時に満たすこと。

1. 真の確定オッズに基づく補正係数監査が運用化されていること。
2. `cf_drift_status` が `warn` 張り付きでないこと（連続週で改善傾向を確認）。
3. 件数制約と収益指標がローリング窓でも成立すること。
4. 一律スリッページ仮定を廃止し、帯域別実測が反映されていること。

根本改善計画の参照:

- `docs/analysis/roadmap.md`
- 本書（`docs/analysis/operations-guide.md`）
- `docs/analysis/evidence/phase45/dynamic-slippage-spec.md`

---

## 参照正本

- `docs/analysis/roadmap.md`
- `docs/architecture/data-platform-design.md`
- `docs/analysis/evidence/phase45/mvp-e2e-baseline.md`
- `docs/analysis/evidence/phase45/dynamic-slippage-spec.md`
- `docs/analysis/evidence/phase45/operation-guardrail-integration-report.md`

---

## 変更管理

以下を変更する場合は本書を更新する。

1. 監視指標・閾値
2. 週次パイプライン手順
3. 停止・復旧判定条件
4. 監査成果物パス

同時更新先:

- `docs/analysis/roadmap.md`
- `docs/analysis/operations-guide.md`（本書）
- `docs/analysis/README.md`
- `docs/architecture/system-design.md`
