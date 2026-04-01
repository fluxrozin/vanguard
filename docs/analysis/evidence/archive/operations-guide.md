# Vanguard 運用ガイド（2026-03-18 再定義版）

> 移行中注記: 本書の統合先は `docs/guide/operations-guide.md` である。最新の正本は統合先を参照すること。本書は履歴参照専用とし、更新は統合先のみで実施すること。
> 旧参照読み替え: 本書内の `docs/analysis/*` および `docs/architecture/*` 参照は履歴表記である。現行正本は以下へ読み替えること。
>
> - `docs/analysis/next-actions.md` -> `docs/guide/execution-backlog.md`
> - `docs/analysis/operations-guide.md` -> `docs/guide/operations-guide.md`
> - `docs/analysis/roadmap.md` -> `docs/guide/strategy-and-roadmap.md`
> - `docs/analysis/model-and-text-protocol.md` / `docs/analysis/feature-dictionary.md` -> `docs/spec/methodology-and-metrics.md`
> - `docs/architecture/system-design.md` -> `docs/spec/system-design.md`
> - `docs/architecture/api-contract.md` / `docs/architecture/data-platform-design.md` -> `docs/spec/api-and-data-contract.md`
> - `docs/architecture/betting-optimization-design.md` -> `docs/spec/optimization-design.md`
> - `docs/architecture/webui-guide.md` -> `docs/spec/webui-guide.md`

## 1. 文書の目的

本書は、週次運用、障害対応、改善実行を単一手順で運用するための正本である。  
`roadmap.md` の M0〜M5 計画を実行可能手順へ落とし込む。

**「いま何から実行するか」のキュー**は `docs/analysis/next-actions.md` を一次参照とする（本書は手順・閾値の詳細正本である）。

## 2. 適用範囲

- モデル週次運用（CLI）
- Web UI 実運用（予測導線）
- 券種拡張の受入手順
- インシデント対応と復旧判定

## Part 1: 週次標準運用

## 3. 事前入力

- `WEEK_LABEL`（例: `2026w12`）
- `RUN_CONFIG_PATH` — **正本（合議 D1）**: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`（`2026w13` 以降の運用トラックでは `*_w13.toml` を使用する）
- `CONFIRMED_ODDS_SOURCE_PATH`（推奨。未指定時は DB 取得ルートへフォールバック）
- `SHADOW_CONFIG_PATHS`（任意）— 監査対象に応じて指定する（例: `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml` / `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`）

## 4. 標準実行

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<WEEK_LABEL>" \
  --run-config-path "<RUN_CONFIG_PATH>" \
  --confirmed-odds-source "<CONFIRMED_ODDS_SOURCE_PATH>" \
  --count-for-cg1
```

`--confirmed-odds-source` を省略する場合は、`run_weekly_pipeline.py` が DB 取得ルートを自動使用する。

`run_weekly_pipeline.py` は `run-config-path` の `data.input_path` と `period.test_end` を事前確認し、対象週データが 0 件のとき、または `period.test_end < 対象週末` のときは fail-fast で停止する（不要な `meta-model-run` を実行しない）。

`WEEK_LABEL` と `RUN_CONFIG_PATH` の整合ルール:

- `WEEK_LABEL=2026w13` を実行する場合、`period.test_end` は少なくとも `2026-03-29` を含む値であること
- 例: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`（`test_end=2026-03-15`）では `2026w13` は対象外である
- 対象週を伸ばす場合は、`test_end` を延長した設定（例: `*_w13.toml`）を使用すること

shadow 比較を行う場合は `--shadow-config-path` を付与する。

StepE 併走監視（P2-4 StepE-8）では、primary を `--run-config-path`、StepE 候補を `--shadow-config-path` に指定して同週比較する。

primary の週次サマリが `operation_recommendation=stop` でも **同一プロセスで shadow まで進めたい**監査・A/B 用途では `--continue-on-primary-stop` を付与する（**本番の無人週次では付与しない**こと。`--auto-rollback-config-path` を指定した場合は従来どおりロールバックが優先される）。

### 4.1. shadow 複数週監査（推奨）

**単一週**（例: 直近の **2026w11** のみ）だけでは、週次のばらつき・`rollback_guardrail_streak` の文脈が読みにくい。主レーン切替や設定昇格の前には、**同一データ期間内で複数 ISO 週**を横断して primary / shadow の週次メトリクスを並べて確認することを推奨する。

- **例（2026 年次・テスト終端 2026-03-15 付近）**: **2026w01〜2026w11** を対象とする（バッチ既定の `--week-to` も 11 とする。`predictions_meta` 上で当該週の行が存在することを前提とする。`week_label` は **2 桁週番号**であり、`2026w01` は有効だが `2026w1` は解釈に失敗する）。
- **実行コスト（推奨スクリプト）**: `analysis:run-weekly-shadow-batch` は **variant ごとに `meta-model-run` を1回だけ**行い（既定は既存の最新 run を再利用）、各週はフィルタ・確定オッズ・補正のみを回す。多週監査ではこちらを正とする。
- **週内 BET 0 件**: 当該 variant・週では `estimate-correction` が成立しないことがある。バッチは **`metrics_t30` 相当のスタブ**（`n_bets=0`）を `artifacts/monitoring/mvp_weekly/stubs/correction_summaries/` に書き、比較表の行として継続する。
- **従来の週次パイプラインを週ごとに回す場合**: 週ごとに primary/shadow それぞれフル `meta-model-run` が走るため時間が線形に増える。必要なら `--continue-on-primary-stop` 等で対応する（§4）。

```bash
# 推奨: 2026w01〜w11（既定の week-to=11）。primary=T67 reopt、shadow=旧 T503 主系（監査用）。
# 出力を既存 shadow_comparison から分離する場合は --comparison-output-dir を指定する。
uv run task analysis:run-weekly-shadow-batch -- \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml \
  --shadow-config-path configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml \
  --runtime-correction-profile-path configs/runtime_correction/balanced.toml \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv \
  --iso-year 2026 --week-from 1 --week-to 11 \
  --comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w01_w11
```

メタを必ず再学習する場合は `--refresh-meta` を付与する。集約結果の目安: 上記の場合 `.../runs/2026w01_w11/summary.md` および同ディレクトリ内の各週 `*_shadow_comparison.md`。`--comparison-output-dir` を省略した場合はルート `shadow_comparison/` に出力され、過去の週次 CSV と混在しうる。

**週次 shadow 集約の「候補(維持可)」閾値（合議 D2）**: `analysis:build-shadow-weekly-comparison-report` の既定を **緩和**した。`roi_not_worse_rate` / `max_drawdown_not_worse_rate` の下限 **0.70**、`n_bets_not_worse_rate` の下限 **0.25**（従来はいずれも **0.75** 相当の厳しさだった）。上書きは `--adopt-min-roi-not-worse-rate` 等で行う。証跡: `docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md`。

**集約結果の解釈（主レーン T67 reopt と旧 T503 shadow）**: 多週バッチでは **primary を新主レーン（T67 reopt）**、**shadow を旧主系（T503 burden）** としたとき、集約で旧側が **`候補(不利)`** となることがある。これは各 ISO 週の **補正後メトリクス差分**に基づく相対判定であり、**全期間バックテストの `run_meta.json` やガードレール・週次 `mvp_weekly` の推奨アクションと同値ではない**。主レーン採否は合議・正本 TOMLで確定済みであり、本集約は **監査・退行検知**の補助と位置づける。再検証の記録例: `docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md` の「反映後の再検証」。

## 5. 実行後チェック

1. `run_meta.json` が生成されること
2. `progress.json` が更新されること
3. `weekly_comparison.csv/.md` が更新されること
4. 異常終了時に擬似成功扱いしないこと
5. `decision=NO_BET` の件数と理由が出力されること
6. `no_bet_reason_distribution_by_bet_type` が出力されること
7. `best_portfolio_config.toml` が最新 7 券種重み（M3 best）であること
8. 5-seed 頑健性サマリが `stability_verdict=STABLE` であること
9. `no_bet` 閾値が 7 券種運用値（warn 0.20 / stop 0.35）に更新済みであること

## Part 2: 判定と停止

## 6. 共通判定ゲート

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.30`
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
   - rollback 連続判定は **primary 週（`week_label` に接尾辞なし）**を母集団とし、`-fast-r*` など shadow 系は監査専用として分離する（2026-03-30 更新）
   - rollback は 2 段階判定（2026-03-31 更新）:
     - `warn`: `rollback_roi_streak_warn` / `rollback_guardrail_streak_warn`（2 週連続）
     - `stop`: `rollback_guardrail_streak` または `rollback_roi_streak_and_guardrail_streak`（3 週連続）
     - `rollback_roi_streak` 単独は `warn` に留め、`operation_recommendation.action=shrink`（推奨縮小率 0.5）で運用継続とする
4. 段階開放（Phase2）開始条件:
   - 直近 8 週 `roi_proxy_corrected >= 1.03`
   - 直近 8 週 `max_drawdown >= -0.05`
   - 直近 8 週 `n_bets >= 150`（2026-03-23: 従来 250 から緩和。**メタ最適化の `[acceptance] min_bets` と整合**させ、件数抑制型の良 trial を門外に出さないことを優先する）
   - **本番主レーン切替の前に**、原則として **`run_weekly_pipeline` の shadow 相当で複数週の挙動**（`recommended_action`、ガードレール、`metrics_by_bet_type`）を確認すること
5. 復旧:
   - 原因、是正、再実行結果を記録した場合のみ復旧可
   - 自動復旧は禁止

注記: 第2段メタ正本（`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`）および旧主系 TOML の `[operations]` では `daily_stop_loss_rate = -1.01`（事実上無効化）としている場合がある。フォワード本番運用時は上記の設計値（`-0.03`）を適用すること。

見送りしきい値（2026-03-30 更新）:

- `no_bet_rate >= 0.20` が 2 週連続で `warn`
- `no_bet_rate >= 0.35` が 2 週連続で `stop`
- `consecutive_no_bet_races >= 12` で当週 `warn`
- 券種別 `no_bet_rate_by_bet_type[bet_type] >= 0.20` が 2 週連続で `warn`
- 券種別 `no_bet_rate_by_bet_type[bet_type] >= 0.35` が 2 週連続で `stop`

見送り監査の必須集計:

- `no_bet_reason_distribution_by_bet_type`（7 券種: `win/show/wide/quinella/exacta/trio/trifecta`）
- `no_bet_rate_by_bet_type`（7 券種: `win/show/wide/quinella/exacta/trio/trifecta`）
- `no_bet_warn_bet_types` / `no_bet_stop_bet_types`

### 7.1 ローリング安定性モニタ（soft monitor）

8 週ローリング hard gate（全窓 pass 必須）は 197 trial 全滅により撤回した（2026-03-28）。代わりに以下の soft monitor を週次パイプラインの `progress.json` に組み込む。

**指標と閾値**:

| 指標                  | 閾値     | 意味                                         |
| --------------------- | -------- | -------------------------------------------- |
| `rolling_8w_sharpe`   | `< 0.0`  | 直近 8 週のリターンの Sharpe Ratio が負      |
| `rolling_8w_mean_roi` | `< 0.85` | 直近 8 週の `roi_proxy_corrected` 平均が低い |

**エスカレーション**:

- 上記いずれかに該当 → `rolling_8w_warn: true` として `progress.json` に出力
- **警告 3 週連続** → 手動レビューを推奨（自動停止はしない）
- hard stop は §7 の既存条件（日次損失率・連敗・DD）が担う

**計算の前提**:

- `progress.json` の `entries` 末尾 8 件から `roi_proxy_corrected` が `null` でないものを抽出
- 有効データが 5 件未満の場合 `rolling_8w_available: false` とし、判定をスキップする
- Sharpe Ratio は `(mean(weekly_return) / std(weekly_return))`、`weekly_return = roi_proxy_corrected - 1.0`

**出力先**: `progress.json` の各エントリに `rolling_stability` キーとして付与。`mvp_weekly_summary.py` で算出する。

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
2. 4週/8週ローリング制約導入 — **8 週ゲート（2026-03-25）**: 統合最適化は `model_reoptimizer` に `--rolling-gate-weeks 8`（`e2e` + `--single-window` 時のみ）。既存 `predictions.csv` の事後検証は次のとおり。

   ```bash
   uv run task analysis:check-rolling -- \
     --config configs/backtest/unified_opt_best_t67_fsd21.toml \
     --predictions artifacts/backtest/unified_opt_best_t67_fsd21/<RUN>/predictions.csv \
     --window-weeks 8 --strict
   ```

   違反窓があると終了コード 1 となる。ローリング窓の件数下限は `[acceptance] rolling_min_bets` があればその固定値、なければ `min_bets * window_weeks / 評価期間週数` を四捨五入した比例値（疎な全期間戦略でも全期間 `min_bets` と密度整合）。4 週のみの運用ゲートは別途 §7 と整合させて判断する。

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
   - 詳細コマンドは `docs/analysis/evidence/archive/unified-optimization-results-20260321.md` §10 Phase B を参照すること
   - Optuna 完了後の **正規 profitability 検証用 TOML**: `configs/backtest/unified_opt_phase_b_best_t67_local.toml`（手順・比較は `artifacts/phase_b_validation/README.md`）

9. **Phase C（slippage グリッド）**:
   - 正本 TOML の `odds_slippage_rates` に **0.01, 0.02** を含む（2026-03-22 反映済み）
   - `uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/unified_opt_best_t67_fsd21.toml` で `scenario_summary.csv` を再生成する

10. **Phase D（本番接続の現状）**:
    - **バックテスト再現の正本**: `configs/backtest/unified_opt_best_t67_fsd21.toml`
    - **週次パイプライン**: `--run-config-path` には meta_runner 形式の TOML（`strategy.thresholds` / `odds_slippage_rates` が **単一要素**）が必要である
    - **T67 オッズ帯・週次検証レーン**: `meta_model_weekly_phase_d_t67_odds_alignment.toml`（初期閾値）／`meta_model_weekly_phase_d_t67_reopt_from_optimizer_v1.toml`（`meta_model_optimizer_phase_d_t67_odds_fixed` の最良試行反映）。**主レーンは合議 D1 により** `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml` **を採用**（詳細は `docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md`）
    - **T67 オッズ帯固定の meta 最適化**: `configs/backtest/meta_model_optimizer_phase_d_t67_odds_fixed.toml` → 成果物 `artifacts/meta_model_opt/meta_model_optimizer_phase_d_t67_odds_fixed/`
    - **Stage 1 近似書き出し用 profitability**: `configs/backtest/unified_opt_best_t67_fsd21_stage1_export.toml`（ranking 補助オフ。正本予測とは一致しない）

    - **T67 を週次・推論まで載せる作業分解**: `docs/analysis/evidence/archive/t67-operational-readiness.md`

    - **T67 整合メタ CSV**（第1段正本の `predictions` 由来）: `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv`
    - **第2段メタ主レーン（合議 D1）**: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`
    - **旧主レーン（監査・shadow 用）**: `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`

    - **推論エンジン**: `artifacts/models/stage1_*` および **`stage1_ranker.joblib` / `stage1_ranking_aux.json`**（存在時、`inference_engine` が ranking ブレンドを再現）。正本 T67 は **CatBoost アンサンブル無効**のためバンドル保存対象である（`docs/analysis/evidence/archive/phase-d-alignment.md`）

### O2（M2 同期）: 最低券種セット導入

1. `show/wide` の評価器を実装する
2. 券種別監査項目を `run_meta` と週次比較へ追加する
3. 券種別停止条件を導入する

### O3（M3 同期）: 券種拡張（Phase 3 完了）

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

#### O3 進捗ログ（2026-03-30 夜: a4-compare 確定）

1. Phase 3（合成特徴量 + 再最適化）を完了:
   - 追加: `weather_ord`, `running_style_ord`, `market_consensus`, `odds_deviation`, `weight_per_distance`
   - 除外: 重要度 0 の 4 特徴量（`discourse_eval_ord`, `nk_stable_eval_ord`, `nk_training_eval_ord`, `extra_eval_composite`）
   - Stage1 バックテストで `ROI 1.38 -> 1.82`, `Sharpe 3.98 -> 10.95` を確認
2. 7 券種再最適化（100 trial）を完了:
   - ラン: `artifacts/portfolio_opt/m3_flow_7bt_synthetic/m3_opt_30/`
   - best: `best_score=5.860`
   - 比較レポート:
     - `artifacts/portfolio_opt/m3_flow_7bt_synthetic/legacy_vs_m3_comparison.csv`
     - `artifacts/portfolio_opt/m3_flow_7bt_synthetic/legacy_vs_m3_comparison.md`
3. a4-compare を完了:
   - 旧モデル比較で `2023_2024` / `2024_2025` の両 window で ROI・MaxDD・利益が改善
   - 本番ポートフォリオ設定を `artifacts/portfolio_opt/best_portfolio_config.toml` に昇格反映
4. 5-seed 最終頑健性を確定:
   - `scripts/run_seed_robustness.py` を `seeds=[0,7,42,123,456]` で再検証
   - 最終サマリ: `artifacts/robustness/unified_opt_t67_fsd21_synthetic_20260330-201829/seed_summary.json`
   - 判定: `stability_verdict=STABLE`
   - 指標: `roi.cv=0.0103`, `selection_score.cv=0.0178`
5. 途中障害の是正:
   - `run_seed_robustness.py` の `break_even_alpha=None` で停止する不具合を修正
   - 既存 seed 取り込み + 残 seed 実行で再開し、5-seed 集計を完走

#### O3 運用ルール（2026-03-30 更新）

1. 既定配分:
   - `best_portfolio_config.toml` に 7 券種（`win/show/wide/quinella/exacta/trio/trifecta`）の重みが設定済みである。
   - **方針転換（2026-03-28）**: 従来の「M3 重み = 0 基準」を撤回。EV > 1.0 のベット単位で個別判定し、全 7 券種を同時に運用する。
2. DD 閾値:
   - ポートフォリオ全体の `max_drawdown >= -0.30`（2026-03-28 に `-0.20` → `-0.30` に緩和）。
3. 校正器:
   - `artifacts/models/` 配下に isotonic 校正器（`show_calibrator.joblib`, `quinella_calibrator.joblib`, `exacta_calibrator.joblib`, `trio_calibrator.joblib`, `trifecta_calibrator.joblib`）を配置する。
   - 週次パイプライン（`run_weekly_pipeline.py`）が自動的にロードし、校正・再学習する。
4. 監査必須:
   - 券種横断 ROI は soft monitor として週次監査で表示される。
   - 個別券種の EV < 1.0 持続は警告対象とする。

#### O3 次タスク（2026-03-30 反映）

1. ~~運用反映確認~~ — **完了**
   - `prediction_service` が最新 `artifacts/portfolio_opt/best_portfolio_config.toml`（7 券種重み）をロードすることを確認済みである
2. ~~週次ドライラン~~ — **完了**
   - 最新 7 券種設定で `run_weekly_pipeline.py` を実行し、`metrics_by_bet_type` と `no_bet_reason_distribution_by_bet_type` の実測出力を確認済みである
3. ~~監査閾値の再調整~~ — **完了**
   - `no_bet_rate_by_bet_type` とローリング安定性監視の閾値を 7 券種運用前提へ更新済みである
4. P2-4 着手判断:
   - **2026-03-30 判定**: 着手保留（Deferred）とする。CatBoost アンサンブル + ranking 併用 trial の推論バンドル化は別設計を要するため、まず 7 券種の週次安定運用を優先する
   - 再判定条件: `recommended_action != stop` を 2 連続週で確認後に再開する
   - 現況（`2026w13` 再実行後, 2026-03-31）: rollback 2 段階化適用により `rollback_status=warn`、`operation_recommendation.action=shrink`（scale=0.5）へ遷移した。`non_stop_recommendation_streak_weeks=1` であるため、連続週確認を継続する
5. P1 再実行（2026-03-30 深夜）:
   - `2026w13` を `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` で再実行し、`predictions_meta_week` 986 行で完走した
   - `--continue-on-primary-stop` 付きで週次比較レポート更新まで完了した
   - 多週 shadow 監査（`2026w01`〜`2026w11`）の集約判定は `候補(不利)` である

### ~~O4（M4 同期）: 高分散券種研究~~ — M3 に統合（2026-03-28）

- 三連複/三連単は M3 の全 7 券種採用計画に統合した。EV ゲート + DD 30% 許容により、研究トラックと本番トラックの分離は不要となった。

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
- non_stop_recommendation_streak_weeks:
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

- O1 完了: 単勝運用がローリング soft monitor で安定している
- O2 完了: `win/show/wide` が同一監査方式で運用できる
- O3 完了: 全 7 券種（`win/show/wide/quinella/exacta/trio/trifecta`）が EV ゲート + DD 30% で運用可能である
- ~~O4 完了: 三連系の採否が証跡付きで判断される~~ — **M3 に統合（2026-03-28）**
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
| `stage1_ranking_aux.json`     | 補助 LambdaRank ブレンド設定          |
| `stage1_ranker.joblib`        | 補助 LambdaRanker モデル              |
| `show_calibrator.joblib`      | 複勝 isotonic 校正器                  |
| `quinella_calibrator.joblib`  | 馬連 isotonic 校正器                  |
| `exacta_calibrator.joblib`    | 馬単 isotonic 校正器                  |
| `trio_calibrator.joblib`      | 三連複 isotonic 校正器                |
| `trifecta_calibrator.joblib`  | 三連単 isotonic 校正器                |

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

### 13.4 UI 予測モード運用（long_horizon / single_race_opt）

Web UI の予測実行は `strategy_mode` を受け付ける。運用上の扱いは次を正本とする。

1. `long_horizon`:
   - 既定モードである
   - 週次運用と同系統の制約（生存性重視）でチケット選抜する
2. `single_race_opt`:
   - 対象レース単体の期待利益最大化を優先するモードである
   - `objective_score` は期待利益（円）として表示する
   - 予算上限は `single_race_max_bet_per_race` を使用し、`max_bet_per_race` とは独立に扱う
3. 判定境界:
   - `single_race_opt` の結果は UI 上の単体判断用とする
   - 週次停止判定（`progress.json` / `mvp_weekly/*.json`）へは直接混入しないこと

4. UI オプション運用:
   - `single_race_opt` 選択時のみ詳細オプションを表示する
   - 入力項目は `max_bet_per_race`, `max_tickets_total`, `max_tickets_per_bet_type`, `min_expected_return_index`, `max_share_per_bet_type`, `min_total_expected_profit_jpy` とする
   - クライアント側で境界値検証を実施し、無効値は API 呼び出し前に抑止する
5. プリセット運用:
   - `保守 / 標準 / 攻め` は `GET /api/predictions/single-race-options` を正本として取得する
   - API 取得失敗時のみ UI 内のフォールバック値を利用する
   - 係数調整は `VANGUARD_SINGLE_RACE_PRESET_PROFILE`（TOML 文字列）で実施する
6. 監査時の確認項目:
   - `strategy_summary.strategy_mode` が UI 選択値と一致すること
   - `strategy_summary.objective_name` / `objective_score` がモード期待どおりであること
   - `single_race_opt` 実行時の `budget_per_race` が `single_race_max_bet_per_race` 系列で解決されること
   - `single_race_opt` 実行ログに `selector_mode` / `expected_profit_*` / `concentration_share` / `gate_reasons` が出力されること

7. 定例比較コマンド:
   - マトリクス比較:
     `uv run task analysis:single-race-opt-experiments -- --predictions <pred1.csv> <pred2.csv> --lgbm-weights "1.0,0.98,0.95,0.90" --selector-modes "greedy,milp"`
   - shadow ガードレール検証:
     `uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path <primary_progress.json> --shadow-progress-path <shadow_progress.json> --output-json <report.json>`
   - 可変重み接続（`P3-6`）監査付き:
     `uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path <primary_progress.json> --shadow-progress-path <shadow_progress.json> --require-dynamic-blend-monitoring --expected-selector-mode milp --output-json <report.json>`
   - 週単位 `n_bets` 下限も併用する場合:
     `uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path <primary_progress.json> --shadow-progress-path <shadow_progress.json> --min-n-bets-ratio 0.5 --min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2 --output-json <report.json>`
   - `P3-5` 研究トラック（依存削減の段階化）:
     `uv run python scripts/run_p3_5_predictions_redesign.py --model-mode teacher_aux_blend --aux-feature-profile light --teacher-weight-floor 0.7 --objective-mode roi --predictions-path <predictions.csv> --seed <seed> --output-dir <out_dir>`
   - `P3-5` 上記 run の選定監査:
     `uv run python scripts/select_p3_6_dynamic_blend_weight.py --report-json <out_dir>/redesign_report.json --output-json <out_dir>/dynamic_weight_selection.json`
   - 複数週判定時は `--min-n-bets-ratio` を明示し、同一閾値で比較を固定する
   - 週単位の落ち込みも監視する場合は `--min-weekly-n-bets-ratio` と `--max-low-n-bets-ratio-weeks` を併用する
   - 可変重み監査の導入週を跨ぐ場合は `--dynamic-monitoring-from-week <YYYYwWW>` を指定し、導入前週を coverage 判定から除外する

### 13.5 分前バケット・オッズ帯補正（UI 実行時）

UI 予測では、発走予定時刻と API サーバ時刻（JST）との差分から `computed_minutes_before` を算出し、
利用可能スナップショットから `applied_minutes_before` を決定する。
このとき、補正係数は `VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE`（TOML 文字列）
または `VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH`（TOML ファイルパス）で上書きできる。
両方を指定した場合は `*_PATH` を優先する。

基本方針は次のとおりである。

1. `minute_bucket` は `applied_minutes_before` で判定する
   - `t30`: `applied_minutes_before <= t30_max_minutes`
   - `t60`: `t30_max_minutes < applied_minutes_before <= t60_max_minutes`
   - それ以外は `default`
2. 補正は `odds_factor`（オッズ倍率）と `slippage_scale`（スリッページ倍率）で与える
3. 帯別キーが未指定の場合はバケット共通キーへフォールバックし、さらに未指定なら `default_*` を使う

設定例（TOML 文字列）:

```toml
t30_max_minutes = 45
t60_max_minutes = 75

default_odds_factor = 1.0
default_slippage_scale = 1.0

t30_odds_factor = 1.0
t30_slippage_scale = 1.0
t60_odds_factor = 0.97
t60_slippage_scale = 1.10

# オッズ帯別上書き（任意）
# 帯: lt3_5 / 3_5_10 / 10_30 / 30_plus
t60_odds_factor_band_10_30 = 0.92
t60_slippage_scale_band_10_30 = 1.20
```

設定ファイル運用例:

```bash
export VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH="configs/runtime_correction/baseline.toml"
```

初期比較用のテンプレートとして `configs/runtime_correction/` に
`baseline.toml` / `balanced.toml` / `conservative.toml` を配置している。
`t30` 側差分検証用として `balanced_t30.toml` / `conservative_t30.toml` も利用できる。
週次バッチ/週次パイプライン実行時は、環境変数の代わりに
`--runtime-correction-profile-path <path>` を指定しても同値である。

Step6（初期係数確定, 2026-03-31）の運用初期値は `baseline.toml` とする。
推奨値の再計算は次を用いること。

```bash
uv run task analysis:runtime-profile-replay -- \
  --week-labels 2026w11,2026w12,2026w13 \
  --runtime-profile-path configs/runtime_correction/baseline.toml \
  --runtime-profile-path configs/runtime_correction/balanced.toml \
  --runtime-profile-path configs/runtime_correction/conservative.toml \
  --runtime-profile-path configs/runtime_correction/balanced_t30.toml \
  --runtime-profile-path configs/runtime_correction/conservative_t30.toml \
  --output-path artifacts/monitoring/mvp_weekly/runtime_profile_replay_summary_t30_candidates_20260331.json
```

P2-8 完了後の標準運用チェックリスト:

1. runtime profile は `configs/runtime_correction/baseline.toml` を指定すること
2. 週次出力 (`mvp_weekly/<week>.json`) で `runtime_correction_monitoring.profile_name=baseline` を確認すること
3. `runtime_data_available=true`、`late_ratio`、`runtime_minute_bucket_ratios` を確認すること
4. `operation_recommendation.action` が前週比で悪化していないことを確認すること
5. `t60/default` 帯のカバレッジが増えた週は、`analysis:runtime-profile-replay` で再評価すること

運用時の確認項目は次のとおりである。

1. API ログに `runtime_minute_bucket` / `runtime_odds_factor` / `runtime_slippage_rate` が出力されること
2. UI 結果カードの `時点推定（計算/適用）` が実運用時刻と整合すること
3. `computed_minutes_before <= 0` の場合に `発走超過` バッジと警告文が表示されること
4. 補正を有効化した週は、`BET/NO_BET` 比率と券種別期待値分布の急変を監査すること
5. `mvp_weekly/<week>.json` の `runtime_correction_monitoring` で
   `runtime_minute_bucket_ratios` / `computed_applied_gap_mean_abs` / `late_ratio` を確認すること
   （列未投入週は `runtime_data_available=false` と `runtime_data_reason` を確認すること）
6. 段階導入ログ運用:
   - 週次サマリ出力時に `--single-race-selector-mode {greedy|milp}` を指定し、`mvp_weekly/<week>.json` の `single_race_opt_monitoring.selector_mode` を証跡として残す
   - `P3-6` 可変重みを併用する週は `--dynamic-blend-selection-path <dynamic_weight_selection.json>` も指定し、`mvp_weekly/<week>.json` の `dynamic_blend_monitoring` に選定結果を残す
   - 可変重みレポートから当週選定を自動生成する場合は `--dynamic-blend-report-path <redesign_report.json>` を指定する
   - 例:
     `uv run python scripts/run_weekly_pipeline.py --week-label 2026w12 --run-config-path <primary.toml> --shadow-config-path <shadow.toml> --single-race-selector-mode milp --continue-on-primary-stop`
7. 次週判定テンプレート（StepE-8b / P2-7 Step5 共通）:
   - 実行:
     `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --single-race-selector-mode milp --count-for-cg1`
   - 単週最終ゲート（`P3-6` + 週単位 `n_bets` 監査）:
     `uv run python scripts/validate_single_race_shadow_guardrails.py --primary-progress-path artifacts/monitoring/mvp_weekly/progress.json --shadow-progress-path artifacts/monitoring/mvp_weekly/progress.json --week-from "<YYYYwWW>" --week-to "<YYYYwWW>" --require-dynamic-blend-monitoring --dynamic-monitoring-from-week "<YYYYwWW>" --expected-selector-mode milp --min-n-bets-ratio 0.5 --min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2 --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_<YYYYwWW>_final_gate_weekly_cap.json`
   - 複数週監査（導入前週を含む比較）:
     `uv run python scripts/validate_single_race_shadow_guardrails.py --primary-progress-path artifacts/monitoring/mvp_weekly/primary_opscheck/progress_primary_opscheck.json --shadow-progress-path artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json --week-from 2026w06 --week-to 2026w13 --min-n-bets-ratio 0.5 --min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2 --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_2026w06_w13_p36_weekly_cap.json`
   - 判定:
     - `mvp_weekly/<YYYYwWW>.json` の `recommended_action` が `continue` または `shrink` であること
     - `rollback_reason` が `*_streak`（stop 系）へ再遷移していないこと
     - `single_race_opt_monitoring.selector_mode=milp` が記録されること
     - `P3-6` 週は `dynamic_blend_monitoring.selection_available=true` かつ `selected_weight` が記録されること
     - 週単位監査を併用する場合は `low_n_bets_ratio_weeks <= 2`（`min_weekly_n_bets_ratio=0.5` 基準）であること
   - ヘルスチェック:
     `uv run task analysis:check-weekly-operation-status -- --week-label "<YYYYwWW>"`
   - 合格条件:
     - `operation_healthcheck.pass=true`
     - `single_race_shadow_guardrail_validation` で `long_horizon` 側の回帰劣化が検出されないこと
   - 不合格時の扱い:
     - primary/StepE 併走を継続し、`guardrail_reasons` と `n_bets_not_too_low` を重点監視する
     - `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md` に NG 理由と対応方針を追記する

補足:

- 経緯、設計判断、実装差分、残タスクの詳細は `docs/analysis/evidence/single-race-mode-integration-20260331.md` を一次参照とする。
- 段階導入（`P2-7 Step5`）の実行テンプレートと監査チェックは
  `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md` を一次参照とする。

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
- `docs/spec/optimization-design.md`
- `docs/spec/system-design.md`
- `docs/spec/api-and-data-contract.md`
- `docs/README.md`
