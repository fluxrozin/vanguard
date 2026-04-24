# 手法・指標の履歴ログアーカイブ

本書は [`methodology-and-metrics.md`](../spec/methodology-and-metrics.md) §8「履歴・実験ログ・完全一覧（転記統合）」から分離したアーカイブである。現行の手法規約は元の正本を参照すること。

---

## 8. 履歴・実験ログ・完全一覧（転記統合）

### 8.1 手法運用履歴（要約）

- Phase4.5 の評価系は Stage A（予測品質）→ Stage B（戦略差し戻し）→ 拡張 E2E 最適化の順で確立した
- 採用判定は `roi_proxy_corrected` / `max_drawdown` / `n_bets` の同時充足を必須とし、単指標で採用しない
- M3 同期で **多券種（当時 7 `BetType`）**運用への接続条件を確定し、`recommended_action` とガードレール監査を運用判定へ接続した（**本番は 2026-04-11 以降 8 `BetType`（枠連含む）**）

### 8.2 実験ログ要点（運用判断に必要な範囲）

#### 8.2.1 P3-5 蒸留・単一モデル化

- `pure_student` 系は再現性不足で No-Go とした（5 seed で `n_pass=3/5`）
- `teacher_aux_blend` 系は可変重みを含む再現で `n_pass=5/5` を確認した
- 週単位 `n_bets` 監査を導入し、運用下限を `min_weekly_n_bets_ratio=0.5` として固定した
- **運用正本（2026-04-11）**: 週次接続・監査は **P3-6 完了**に含める。当初定義の「単一モデルで primary を全面置換」は未達とし、補助依存の追加削減は任意の研究ペンディングとする（`docs/guide/execution-backlog.md` の **P3-5**）

#### 8.2.2 P3-6 可変重み + 監査強化

- 可変重みセレクタと監査 JSON 出力を実装し、週次パイプラインへ接続した
- shadow 複数週比較で `additional_stop_weeks<=0` を満たすことを確認した
- 導入週判定は `dynamic_blend_monitoring` と `selector_mode` の一致監査を必須とする

#### 8.2.3 テキスト特徴量プロトコル

- 評価順序は「単列/グループ ablation -> 重要度監査 -> 時点監査」を固定する
- テキスト特徴量変更時は、運用指標悪化で即ロールバック可能な状態を維持する
- `kb/nk` 分離は研究トラック候補として保持し、現行正本は運用安定性を優先する

### 8.3 特徴量列の完全一覧（正本管理）

本節を特徴量列管理の一次正本とする。完全一覧は次の成果物で管理する。

- `artifacts/feature_exploration/feature_column_inventory.csv`（全列棚卸）
- `artifacts/feature_exploration/feature_column_inventory_shortlist.csv`（候補短縮）

再生成コマンド:

```bash
uv run python scripts/build_feature_column_inventory.py
```

### 8.4 特徴量グループ詳細（転記）

#### 8.4.1 ベース特徴量（`get_feature_columns()`）

- horse stats
- jockey
- trainer
- previous race
- race condition
- physical
- DM / discourse / interactions
- synthetic（2026-03-30 新設）

#### 8.4.2 オプション特徴量

- odds（`include_odds=True`）
- expanded stats（`expanded=True`）
- Tier2（`tier2=True`）
- structured comment（統合版 / 分離版）
- burden
- mining
- sire stats（`include_sire_stats=True`）

#### 8.4.3 生成契約

1. 特徴量生成は `build_features()` と `get_feature_columns()` を実装正本とする
2. 追加特徴量は ablation 結果と採否理由を必須記録とする
3. 採否は再現性（seed/期間）と運用指標（ROI/DD/n_bets）で判定する

### 8.5 変更時チェック（追加）

1. 追加・削除した特徴量が `feature_column_inventory.csv` に反映されていること
2. `P3-5/P3-6` 監査テンプレートで回帰劣化がないこと
3. 本書 `3`（評価指標）と `4`（特徴量辞書）に矛盾がないこと
4. 本番反映の完了定義は **`feature-selection-protocol.md` §3.4** を満たしていること

### 8.6 評価プロトコル詳細（Stage A/B/A'/B'）

#### Stage A（予測品質スクリーニング）

- 目的関数: `mean_logloss_calibrated`
- 窓統合スコア:
  - `score = 0.6*ll_2024_2025 + 0.4*ll_2023_2024 + 0.2*abs(ll_2024_2025-ll_2023_2024)`
- 成果物:
  - `artifacts/model_opt/model_trials.csv`
  - `artifacts/model_opt/best_model_config.toml`

#### Stage B（戦略差し戻し評価）

- Stage A 上位候補を `profitability_runner` へ反映して評価する
- 判定指標:
  - `roi_slippage_3pct`
  - `max_drawdown`
  - `n_bets`
  - `sharpe_ratio`
- 2窓同時成立しない候補は不採用とする

#### Stage A'（ROI Proxy 学習）

- 目的: logloss 単独最適化で失われる収益エッジを保持する
- 重み基本形:
  - `weight_i = y_i * (sqrt(odds_i) - 1) + (1 - y_i)`
- 安定化:
  - 高オッズ側クリップ
  - fold 内標準化
  - 期間偏在監査
- 判定:
  - Stage A の悪化を許容し得るが、Stage B の ROI 改善を必須とする

#### Stage B'（Optuna 内 2段 E2E）

- 1 trial で `OOF生成 -> 固定戦略差し戻し -> selection_score返却` を実行する
- `selection_score` は ROI/DD/bets の合成指標を用いる
- Fail-Fast では pruning 無効、本格探索で `MedianPruner` を段階導入する
- 制約:
  - 2窓で DD/bets 違反は即棄却
  - `none/platt/isotonic` を固定せず探索する

### 8.7 採用判定ルールと実装タスク（転記）

採用判定ルール:

1. Stage A 上位でも Stage B で ROI 悪化なら不採用
2. 2窓の片側成立のみは不採用
3. `max_drawdown` / `min_bets` 制約違反は即棄却
4. 多目的最適化は可視化用途とし、最終採用は単一ゲートで決定する

実装タスク（T4.5 系）:

- `T4.5-01` ROI Proxy 重み付き学習
  - 受入: 2窓で ROI が基準線以上、DD/bets 制約充足
- `T4.5-02` E2E 2段最適化
  - 受入: 2窓方向再現、最終 `roi_slippage_3pct >= 1.00`
- `T4.5-03` 執行判定メタモデル
  - 受入: 既存比 `selection_score` 改善、2窓同時成立

### 8.8 データソース契約・Target Encoding（転記）

主要データソース契約:

- 出走馬基盤: `race_entries` + `races`
- 払戻: `payouts`
- 時点統計: `race_entry_stats`
- 前走履歴: `v_horse_previous_races`
- 補助評価: `race_entries_extra`
- コメント特徴: `race_comments_features`
- 時点オッズ: `race_entries.odds_anomaly.snapshots.t6`

Target Encoding:

1. 学習 fold 内でのみ fit し、リークを禁止する
2. 未知カテゴリは全体平均へフォールバックする
3. マッピングと適用範囲を成果物に保存する

### 8.9 研究系再現コマンド（転記補完）

評価プロトコル変更時は、以下の研究系コマンドで再現確認すること。

```bash
uv run task analysis:embedding-pca-sweep -- --config <base_config> --baseline-run-meta <run_meta.json> --include-no-sc-variant
uv run task analysis:embedding-seed-validation -- --config <base_config> --baseline-run-meta <run_meta.json>
uv run python -m vanguard.analysis.build_meta_dataset --predictions-path <long_oof_predictions.csv> --output-path artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.csv --summary-path artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.summary.json --config <config.toml> --force-predictions-odds-fallback
uv run python -m vanguard.analysis.meta_model_optimizer --config <meta_model_optimizer.toml>
uv run python -m vanguard.analysis.meta_model_runner --config <meta_model_runner.toml>
```

### 8.10 T4.5-03 Trial #63 固定判断（転記）

執行判定メタモデルの固定候補は `Trial #63` とし、以下を基準値として扱う。

- `threshold=-0.7894`
- `min_odds=3.5`
- `max_odds=75.0`
- `trigger_mode=race_top1`

固定判断時の安定性実測（5 seed）:

- `stability_verdict=STABLE`
- `roi.cv=0.0103`
- `selection_score.cv=0.0178`

上記閾値・指標を変更する場合は、同一条件で再評価し本節を同時更新すること。

固定時の LGBM ハイパーパラメータ（転記）:

- `n_estimators=742`
- `learning_rate=0.03455485537351089`
- `max_depth=2`
- `num_leaves=17`
- `min_child_samples=82`
- `subsample=0.9754309624729287`
- `colsample_bytree=0.7122890644247533`
- `reg_alpha=2.07391923377825`
- `reg_lambda=1.446985533110019`

### 8.11 補足実測値ログ（転記）

運用判定時に参照した補足実測値を以下に保持する。

- `roi_proxy_corrected` が `1.0656 -> 1.1821` に改善（DM/TM + burden 統合 + HP 再最適化）
- `max_drawdown=-0.0162`
- `n_bets=1538`
- `n_bets_long=1426`（件数ゲート達成）
- `max_drawdown=-0.2555`
- `roi_proxy_corrected=0.9359`（`0.8299 * 1.1277`）
- `best_n_bets=931`
- `best_max_drawdown=-0.1513`
- `n_bets=340`
- `max_drawdown=-0.0230`
- `n_bets: 317 .. 340`
- `max_drawdown: -0.0230 .. -0.0197`
- 現状 `n_bets=152` は下限達成だが余裕が小さい
- 直近8週 `max_drawdown>=-0.05`
- `Go`: 15.1-15.4 の必須項目を満たし、正本間で矛盾がない
