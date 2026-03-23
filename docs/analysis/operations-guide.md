# Vanguard 運用ガイド（2026-03-18 再定義版）

## 1. 文書の目的

本書は、週次運用、障害対応、改善実行を単一手順で運用するための正本である。  
`roadmap.md` の M0〜M5 計画を実行可能手順へ落とし込む。

## 2. 適用範囲

- モデル週次運用（CLI）
- Web UI 実運用（予測導線）
- 券種拡張の受入手順
- インシデント対応と復旧判定

## Part 1: 週次標準運用

## 3. 事前入力

- `WEEK_LABEL`（例: `2026w12`）
- `RUN_CONFIG_PATH`
- `CONFIRMED_ODDS_SOURCE_PATH`（推奨。未指定時は DB 取得ルートへフォールバック）
- `SHADOW_CONFIG_PATHS`（任意）

## 4. 標準実行

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<WEEK_LABEL>" \
  --run-config-path "<RUN_CONFIG_PATH>" \
  --confirmed-odds-source "<CONFIRMED_ODDS_SOURCE_PATH>" \
  --count-for-cg1
```

`--confirmed-odds-source` を省略する場合は、`run_weekly_pipeline.py` が DB 取得ルートを自動使用する。

shadow 比較を行う場合は `--shadow-config-path` を付与する。

## 5. 実行後チェック

1. `run_meta.json` が生成されること
2. `progress.json` が更新されること
3. `weekly_comparison.csv/.md` が更新されること
4. 異常終了時に擬似成功扱いしないこと
5. `decision=NO_BET` の件数と理由が出力されること
6. `no_bet_reason_distribution_by_bet_type` が出力されること

## Part 2: 判定と停止

## 6. 共通判定ゲート

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`
- 週次母数下限を満たすこと
- 8週ローリングで崩壊しないこと
- 見送り率が異常固定化しないこと

## 7. 停止条件（具体閾値の正本）

本節は運用 SLO 閾値の一次管理先である。他文書は本節を参照すること。

1. 日次停止:
   - 日次損失率 `<= -3%`（`daily_stop_loss_rate = -0.03`）で当日停止
   - 連敗 `>= 6`（`daily_stop_consecutive_losses = 6`）で当日停止
2. 補正係数ドリフト:
   - `>= 8%`（`correction_factor_warn_drift_pct = 0.08`）で `Conditional Go`
   - `>= 12%`（`correction_factor_stop_drift_pct = 0.12`）または `8%` 超過 2 回連続で `No-Go`
3. 週次停止:
   - 母数不足の連続発生
   - DD の異常悪化
   - 見送り率しきい値超過の連続発生
4. 段階開放（Phase2）開始条件:
   - 直近 8 週 `roi_proxy_corrected >= 1.03`
   - 直近 8 週 `max_drawdown >= -0.05`
   - 直近 8 週 `n_bets >= 150`（2026-03-23: 従来 250 から緩和。**メタ最適化の `[acceptance] min_bets` と整合**させ、件数抑制型の良 trial を門外に出さないことを優先する）
   - **本番主レーン切替の前に**、原則として **`run_weekly_pipeline` の shadow 相当で複数週の挙動**（`recommended_action`、ガードレール、`metrics_by_bet_type`）を確認すること
5. 復旧:
   - 原因、是正、再実行結果を記録した場合のみ復旧可
   - 自動復旧は禁止

注記: 本番設定（`meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`）の `[operations]` セクションでは `daily_stop_loss_rate = -1.01`（事実上無効化）としている場合がある。フォワード本番運用時は上記の設計値（`-0.03`）を適用すること。

見送りしきい値（初期値）:

- `no_bet_rate >= 0.90` が 3 週連続で `warn`
- `no_bet_rate >= 0.95` が 2 週連続で `stop`
- `consecutive_no_bet_races >= 12` で当週 `warn`
- 券種別 `no_bet_rate_by_bet_type[bet_type] >= 0.90` が 3 週連続で `warn`
- 券種別 `no_bet_rate_by_bet_type[bet_type] >= 0.95` が 2 週連続で `stop`

見送り監査の必須集計:

- `no_bet_reason_distribution_by_bet_type`（基本は `win/show/wide`、M3 検証時は `quinella/exacta` を含める）
- `no_bet_rate_by_bet_type`（基本は `win/show/wide`、M3 検証時は `quinella/exacta` を含める）
- `no_bet_warn_bet_types` / `no_bet_stop_bet_types`

## 8. インシデント分類

- I1: 件数不足
- I2: 収益劣化
- I3: データ整合崩れ
- I4: 券種別評価未整備
- I5: UI 実行系障害（ジョブ失敗、タイムアウト）
- I6: 見送り異常（`NO_BET` 過多、理由偏在、連続見送り）
  - 追加判定: 券種別理由分布の偏在（特定券種のみ継続的に見送り）
  - 追加判定: 券種別見送り率の高止まり（`no_bet_warn_bet_types` / `no_bet_stop_bet_types`）

## Part 3: 改善実行計画（ロードマップ同期）

## 9. 改善フェーズ

### O1（M1 同期）: 単勝運用安定化

1. ~~特徴量 A/B の採否確定~~ — **統合最適化で確定（2026-03-21）**
2. 4週/8週ローリング制約導入
3. `n_bets` の運用監査継続
4. ~~統合最適化結果の seed 頑健性検証~~ — **完了（2026-03-22）**。**Trial 67 を優先**（`STABLE`）、Trial 82 は `UNSTABLE` のため主軸外（§3.7.7）
5. **Trial 67 ベース**で本番パイプラインへ組み込む

#### O1 進捗ログ（2026-03-21）: 統合最適化（Phase 5）

1. **実施概要**:
   - 特徴量フラグ・LGBM ハイパーパラメータ・戦略パラメータ・Walk-Forward 構造を
     22 次元の単一 Optuna study で同時最適化した
   - 目的関数: `e2e`（selection_score 最大化）、single-window（long OOF: 2023-10-01〜2026-03-15）
   - 総 trial 数: 94（50 + 44 追加。best 更新が収束したため打ち切り）
2. **実行コマンド**:

   ```bash
   # 初回 50 trials
   uv run python -m vanguard.analysis.model_reoptimizer \
     --config-2024-2025 configs/backtest/unified_opt_long_oof_2023_2026w11.toml \
     --trials 50 --objective-mode e2e --single-window \
     --storage "sqlite:///artifacts/unified_opt/study.db" \
     --study-name unified_optimization_phase5

   # 追加 trials（同一 study に追記）
   uv run python -m vanguard.analysis.model_reoptimizer \
     --config-2024-2025 configs/backtest/unified_opt_long_oof_2023_2026w11.toml \
     --trials 150 --objective-mode e2e --single-window \
     --storage "sqlite:///artifacts/unified_opt/study.db" \
     --study-name unified_optimization_phase5

   # 検証バックテスト（Trial 67）
   uv run python -m vanguard.analysis.profitability_runner \
     --config configs/backtest/unified_opt_best_t67_fsd21.toml

   # 検証バックテスト（Trial 82）
   uv run python -m vanguard.analysis.profitability_runner \
     --config configs/backtest/unified_opt_best_t82_fsd7.toml
   ```

3. **成果物**:
   - Optuna study: `artifacts/unified_opt/study.db`
   - 最適化サマリ: `artifacts/unified_opt/summary.json`
   - Trial 67 検証: `artifacts/backtest/unified_opt_best_t67_fsd21/20260321-025519/`
   - Trial 82 検証: `artifacts/backtest/unified_opt_best_t82_fsd7/20260321-114147/`
   - 検証設定: `configs/backtest/unified_opt_best_t67_fsd21.toml` / `unified_opt_best_t82_fsd7.toml`
4. **検証結果（ベースライン比較）**:

   | 指標            | ベースライン (best) |  Trial 67 |  Trial 82 |
   | --------------- | ------------------: | --------: | --------: |
   | decision        |                FAIL |  **PASS** |  **PASS** |
   | ROI (slip=3%)   |               0.907 | **1.381** | **1.522** |
   | n_bets          |                 285 |       170 |       153 |
   | max_drawdown    |               -0.3% | **-0.1%** | **-0.1%** |
   | Sharpe          |              -1.205 | **3.976** | **3.028** |
   | selection_score |                   — | **0.504** | **0.616** |
   | 実行時間        |                   — |       ~4h |      ~12h |

5. **Trial 67 と Trial 82 の差異**:

   | 項目                 | Trial 67                     | Trial 82                     |
   | -------------------- | ---------------------------- | ---------------------------- |
   | `fold_size_days`     | 21                           | 7                            |
   | `include_cross`      | true                         | false                        |
   | `include_burden`     | false                        | true                         |
   | `max_odds`           | 13.37                        | 29.59                        |
   | `ranking_aux_weight` | 0.065                        | 0.092                        |
   | 過学習リスク         | 低（fold 数少、odds 範囲狭） | 高（fold 数多、odds 範囲広） |

6. **採用判定状態（2026-03-22）**: **単勝は Trial 67 を優先する**
   - **Trial 67**: Phase A（5 seed）**完了**、`stability_verdict=STABLE`
     - サマリ: `artifacts/robustness/unified_opt_best_t67_fsd21_20260322-153147/seed_summary.json`
   - **Trial 82**: Phase A（5 seed）**完了**、`stability_verdict=UNSTABLE`（selection_score の CV が大きい）のため**主軸の採用候補としない**
     - サマリ: `artifacts/robustness/unified_opt_best_t82_fsd7_20260322-155538/seed_summary.json`
   - 方針の正本: `roadmap.md` §3.7.6 / §3.7.7

7. **seed 頑健性検証コマンド（Phase A）**:
   - **Trial 67 — 5 seed 一括**（初回）:

     ```bash
     uv run python scripts/run_seed_robustness.py \
       --config configs/backtest/unified_opt_best_t67_fsd21.toml \
       --seeds "0,7,42,123,456" \
       --output-dir artifacts/robustness
     ```

   - **Trial 67 — 途中まで完了後の再開**（例: 0,7,42 は `artifacts/backtest` に済み、123,456 のみ実行しつつ 5 seed 統一サマリを出す）:

     ```bash
     uv run python scripts/run_seed_robustness.py \
       --config configs/backtest/unified_opt_best_t67_fsd21.toml \
       --seeds "123,456" \
       --collect-from-existing-seeds "0,7,42" \
       --output-dir artifacts/robustness
     ```

   - **Trial 82 — 5 seed 一括**（`fold_size_days=7`、未完了 seed が無い場合の初回）:

     ```bash
     uv run python scripts/run_seed_robustness.py \
       --config configs/backtest/unified_opt_best_t82_fsd7.toml \
       --seeds "0,7,42,123,456" \
       --output-dir artifacts/robustness
     ```

   - **Trial 82 — 再開**: T67 と同様に `--seeds` に残りのみ、`--collect-from-existing-seeds` に済み seed を指定する
   - 成果物: `artifacts/robustness/<config_stem>_<タイムスタンプ>/seed_detail.csv` と `seed_summary.json`（`seeds_run` / `seeds_collected_from_existing` で内訳を区別する）

8. **Phase B（Trial 67 局所最適化）**:
   - `model_reoptimizer` に `--anchor-config configs/backtest/unified_opt_best_t67_fsd21.toml` と `--relative-span 0.2` を指定する（`--objective-mode e2e` + `--single-window` 必須）
   - 長時間 study は `--storage sqlite:///artifacts/phase_b_t67_local/study.db` 等で再開可能である
   - 詳細コマンドは `unified-optimization-results-20260321.md` §10 Phase B を参照すること
   - Optuna 完了後の **正規 profitability 検証用 TOML**: `configs/backtest/unified_opt_phase_b_best_t67_local.toml`（手順・比較は `artifacts/phase_b_validation/README.md`）

9. **Phase C（slippage グリッド）**:
   - 正本 TOML の `odds_slippage_rates` に **0.01, 0.02** を含む（2026-03-22 反映済み）
   - `uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/unified_opt_best_t67_fsd21.toml` で `scenario_summary.csv` を再生成する

10. **Phase D（本番接続の現状）**:
    - **バックテスト再現の正本**: `configs/backtest/unified_opt_best_t67_fsd21.toml`
    - **週次パイプライン**: `--run-config-path` には meta_runner 形式の TOML（`strategy.thresholds` / `odds_slippage_rates` が **単一要素**）が必要である
    - **T67 オッズ帯・週次検証レーン**: `meta_model_weekly_phase_d_t67_odds_alignment.toml`（初期閾値）／`meta_model_weekly_phase_d_t67_reopt_from_optimizer_v1.toml`（`meta_model_optimizer_phase_d_t67_odds_fixed` の最良試行反映）。**主レーン切替は未推奨**（`phase-d-alignment.md` の実行ログ参照）
    - **T67 オッズ帯固定の meta 最適化**: `configs/backtest/meta_model_optimizer_phase_d_t67_odds_fixed.toml` → 成果物 `artifacts/meta_model_opt/meta_model_optimizer_phase_d_t67_odds_fixed/`
    - **Stage 1 近似書き出し用 profitability**: `configs/backtest/unified_opt_best_t67_fsd21_stage1_export.toml`（ranking 補助オフ。正本予測とは一致しない）

    - **T67 を週次・推論まで載せる作業分解**: `docs/analysis/t67-operational-readiness.md`

    - **T67 整合メタ CSV**（第1段正本の `predictions` 由来）: `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv` — 検証用 runner 例: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`（本番切替は未確定）

    - **従来の本番系第2段レーン（広いオッズ帯）**: `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`

    - **推論エンジン**: `artifacts/models/stage1_*`（`VANGUARD_MODELS_DIR`）— 正本 T67 は ranking 補助ブレンドにより profitability からの自動書き出しが無効である点に注意（`phase-d-alignment.md`）

### O2（M2 同期）: 最低券種セット導入

1. `show/wide` の評価器を実装する
2. 券種別監査項目を `run_meta` と週次比較へ追加する
3. 券種別停止条件を導入する

### O3（M3 同期）: 券種拡張

1. `quinella/exacta` を追加評価する
2. 券種横断ポートフォリオ最適化を導入する
3. Web UI の券種選択を実運用へ接続する

#### O3 進捗ログ（2026-03-19）

1. 実装完了:
   - `prediction_service.py` / `portfolio_simulator.py` / `milp_selector.py` / `portfolio_optimizer.py` に
     `quinella/exacta` を実装済みである。
2. 比較実行:
   - 成果物:
     - `artifacts/portfolio_opt/m3_compare/legacy_equiv/`
     - `artifacts/portfolio_opt/m3_compare/m3_enabled/`
     - `artifacts/portfolio_opt/m3_compare/m3_opt_clean/`
     - `artifacts/portfolio_opt/m3_compare/comparison_legacy_vs_m3_opt_clean.csv`
3. 判定:
   - `legacy` 比で `m3_opt_clean` は ROI/DD ともに劣後したため、採用ゲート未達である。
   - 差分要約:
     - `2024_2025`: `roi_slippage_3pct -0.5839`, `max_drawdown -0.0746`, `total_profit -1,081,029`
     - `2023_2024`: `roi_slippage_3pct -0.3505`, `max_drawdown -0.0619`, `total_profit -716,055`
4. 暫定運用:
   - 本番運用では `w_quinella=0`, `w_exacta=0` を維持すること。
   - M3 は研究トラックとして継続し、昇格判定まで本番配分へ混入しないこと。

#### O3 進捗ログ（2026-03-20）

1. 再検証フロー実装と実行:
   - 実行コマンド:
     - `uv run task analysis:run-m3-flow -- --jobs 4 --trials 30`
   - 自動実行範囲:
     - M3 校正データセット作成
     - 馬連/馬単校正器追加
     - 制約付き再最適化（30 trial）
     - `legacy` 比較レポート自動生成
2. 再検証成果物:
   - `artifacts/portfolio_opt/m3_flow/m3_calibration_dataset.csv`
   - `artifacts/portfolio_opt/m3_flow/m3_calibration_dataset_summary.json`
   - `artifacts/portfolio_opt/m3_flow/legacy_equiv/`
   - `artifacts/portfolio_opt/m3_flow/m3_opt_30/`
   - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_comparison.csv`
   - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_comparison.md`
   - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_by_bet_type.json`
3. 判定:
   - 2 窓平均で `ROI` は `-0.1934`、`max_drawdown` は `-0.0634`、`skip_rate` は `+0.3020` であり、採用ゲート未達である。
   - 利益差分合計は `-2,073,097` であり、研究トラック継続が妥当である。
4. 運用決定:
   - `No-Go` を継続し、`w_quinella=0`, `w_exacta=0` を維持すること。
   - 次ラウンドは `no_bet_reason` と券種別寄与の自動分解を先行し、skip 率悪化の主因を除去すること。
5. 運用参照成果物の同期:
   - `artifacts/portfolio_opt/` の共通参照 CSV を `m3_flow/legacy_equiv` 基準で同期済みである。
   - `best_portfolio_config.toml` は `legacy_equiv/run_meta.json` 由来で再生成し、M3 無効化方針と一致させた。
   - 同期記録は `artifacts/portfolio_opt/sync_summary_from_m3_flow_legacy.txt` を一次参照とする。

#### O3 暫定運用ルール（固定）

1. 既定配分:
   - `best_portfolio_config.toml` の M3 重みは `0` を基準とする。
2. 検証実行:
   - 比較は必ず同一期間で `legacy_equiv` と `m3_opt_*` の 2 系統を作成する。
3. 昇格条件:
   - 2窓同時に `ROI 非劣後` かつ `DD 非悪化` を満たした場合のみ昇格審査へ進む。
4. 差戻し条件:
   - いずれか一方の窓で `ROI 劣後` または `DD 悪化` の場合は研究継続とする。
5. 監査必須:
   - `m3_flow` 比較では `delta_skip_rate` を採用判定の必須指標とする。
   - `exacta` 単券種 ROI が高くても、ポートフォリオ総合 `ROI/DD/skip_rate` を優先して判定する。

### O4（M4 同期）: 高分散券種研究

1. 三連系を研究トラックで評価する
2. 本番トラックへの混入を防止する
3. tail risk 指標で採否を判定する

### O5（M5 同期）: UI 完全運用化

1. ジョブ状態、フォールバック、監査情報を UI で表示する
2. 予測再実行と履歴参照を UI 主導で完結させる
3. 運用手順を UI/CLI 両導線で一致させる

## 10. 週次記録テンプレート

```md
## <WEEK_LABEL> 週次記録

- run_meta_path:
- progress_path:
- weekly_comparison_path:
- primary_bet_types:
- no_bet_rate:
- no_bet_rate_by_bet_type:
- no_bet_reason_top:
- no_bet_reason_distribution_by_bet_type:
- no_bet_warn_bet_types:
- no_bet_stop_bet_types:
- m3_compare_mode: (`off` | `enabled` | `optimized`)
- m3_compare_path:
- consecutive_no_bet_races:
- roi_proxy_corrected:
- max_drawdown:
- weekly_bets:
- incident_class:
- action:
- next_week_plan:
```

## 11. 完了判定（運用観点）

- O1 完了: 単勝運用がローリングで安定している
- O2 完了: `win/show/wide` が同一監査方式で運用できる
- O3 完了: `quinella/exacta` が制約付きで運用可能である
- O4 完了: 三連系の採否が証跡付きで判断される
- O5 完了: UI 主導で運用導線が閉じる

## Part 4: リアルタイム推論運用（2026-03-19 追加）

## 12. モデルアーティファクト管理

### 12.1 保存先

リアルタイム推論用のモデルアーティファクトは `artifacts/models/` に保存する。

| ファイル                      | 内容                                  |
| ----------------------------- | ------------------------------------- |
| `stage1_model.joblib`         | LGBMClassifier（最終 fold 学習済み）  |
| `stage1_calibrator.joblib`    | キャリブレータ + 手法名の dict        |
| `stage1_te_maps.joblib`       | Target Encoding マッピング + 全体平均 |
| `stage1_feature_columns.json` | モデルが期待する特徴量カラム名リスト  |

### 12.2 モデル再生成手順

モデルの再生成（再学習）は `profitability_runner` を実行することで行う。
最終 fold の学習済みモデルが自動的に `artifacts/models/` に保存される。

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/profitability_estimation.toml \
  --output-root artifacts/backtest
```

生成後の確認:

```bash
ls -la artifacts/models/
```

4 ファイルが存在することを確認すること。

### 12.3 モデル更新時の運用

1. 週次パイプラインでモデルを再学習した場合、`artifacts/models/` に新しいアーティファクトが上書き保存される
2. API コンテナが稼働中の場合、次回リクエスト時にキャッシュが自動的に無効化されない。
   コンテナを再起動するか、API 内部で `invalidate_cache()` を呼ぶ必要がある
3. Docker 環境では `docker compose restart api` でモデル更新を反映する

### 12.4 モデルが未保存の場合の動作

`artifacts/models/stage1_model.joblib` が存在しない場合:

- リアルタイム推論はスキップされる
- パイプライン CSV に該当レースがあればそちらを使用する
- いずれもない場合はオッズ近似フォールバックが動作する
- API エラーにはならない（正常に `portfolio_opt_fallback` で応答する）

## 13. リアルタイム推論のトラブルシューティング

### 13.1 推論が動作しない場合

確認順序:

1. `artifacts/models/stage1_model.joblib` が存在するか
2. Docker の `volumes` で `./artifacts:/app/artifacts:ro` がマウントされているか
3. API ログに「推論モデルが未保存のためスキップ」が出力されていないか
4. DB 接続が正常か（特徴量生成は DB アクセスを必要とする）

### 13.2 予測品質の監査

リアルタイム推論を使用した場合、`strategy_summary.strategy_name` は
`portfolio_opt_realtime` となる。週次監査時に以下を確認すること:

1. `portfolio_opt_realtime` と `portfolio_opt_pipeline` の件数分布
2. リアルタイム推論由来の `BET/NO_BET` 比率
3. パイプライン CSV 予測とリアルタイム推論の結果の大きな乖離がないか

### 13.3 Docker デプロイ手順

```bash
docker compose build api
docker compose up -d
```

`artifacts/` ディレクトリは読み取り専用（`:ro`）でマウントされるため、
コンテナ内からモデルファイルが変更されることはない。

## 14. 変更管理

以下の変更時は同時更新を必須とする。

1. 週次判定指標
2. 停止条件
3. 券種導入順
4. UI 運用導線
5. モデルアーティファクトの保存形式・保存先

同時更新先:

- `docs/analysis/roadmap.md`
- `docs/analysis/model-and-text-protocol.md`
- `docs/architecture/betting-optimization-design.md`
- `docs/architecture/system-design.md`
- `docs/architecture/api-contract.md`
- `docs/README.md`
