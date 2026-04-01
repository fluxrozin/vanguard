# T67 を実運用で使えるように詰める（作業分解）

> archive注記: 旧 `docs/analysis/t67-operational-readiness.md` を履歴保全のために移設した。現行判断の正本は `docs/guide/strategy-and-roadmap.md` を参照すること。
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

**実行キュー（コマンド・完了条件）の一次参照は `docs/analysis/next-actions.md`。** 本書は経路別の背景と手順分解である。

## ゴール

正本 `configs/backtest/unified_opt_best_t67_fsd21.toml`（Trial 67）を、**第1段バックテストだけでなく**、

1. **第2段メタモデル・週次パイプライン**の入力世界観と整合させる
2. **リアルタイム推論（API / Web UI）**で利用可能な成果物に近づける

まで段階的に接続する。

現状の分断は次のとおりである。

| 経路                                                | 状態                                                                                                                                                                                                                  |
| --------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| profitability（T67）                                | **正本として優良**（seed STABLE、ゲート充足）                                                                                                                                                                         |
| メタデータセット                                    | **T67 整合 CSV を 2026-03-23 に生成済み**（下記「実施済み」）                                                                                                                                                         |
| メタ runner（Phase D の狭オッズ帯のみ・旧主系 CSV） | **ROI 1.0 未達**の局面あり（`docs/analysis/evidence/archive/phase-d-alignment.md`）。**T67 整合メタ CSV + burdon 再最適化レーン**は別途採用（合議 D1）                                                                |
| `artifacts/models`（推論）                          | **非アンサンブル + ranking blend** の `profitability_runner` 完走で `stage1_*` + `stage1_ranker.joblib` を保存可能。推論は `inference_engine` がブレンド再現（`docs/analysis/evidence/archive/phase-d-alignment.md`） |

---

## 実施済み（2026-03-23）— トラック A コア

### メタデータセット再構築

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/20260322-184257/predictions.csv \
  --config configs/backtest/unified_opt_best_t67_fsd21.toml \
  --output-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback \
  --return-clip-max 20.0 \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv
```

- 出力行数 **125,797**（主系 `split_odds` と同数）
- サマリ: `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.summary.json`

### 本番執行帯（min 5 / max 43）のまま meta_runner（ burdon HP 固定）

- 設定: `configs/backtest/meta_model_t67_fsd21_aligned_split_odds_burdon_lane.toml`
- 成果物: `artifacts/meta_model/meta_model_t67_fsd21_aligned_split_odds_burdon_lane_v1/20260323-160625/`
- **`best_roi_proxy_corrected` ≈ 1.121**（旧データセットでは同帯域でも 1.0 未満になりやすかった問題が解消方向）

### 同一データで 15 trial 再最適化 → runner 反映

- 設定: `configs/backtest/meta_model_optimizer_t67_fsd21_aligned_burdon_lane.toml`
- 成果物: `artifacts/meta_model_opt/meta_model_optimizer_t67_fsd21_aligned_burdon_lane/20260323-160818/`
- 最良 trial 13: **ROI（修正後）≈ 1.226**、`n_bets` 154（`min_bets` 150 は充足。当時の `phase2_unlock_min_bets` は 250 のため `phase2_unlock_ready` は false。**2026-03-23 以降は正本を 150 に緩和**したため、同一条件を **runner を再実行**すれば閾値上は `phase2_unlock_ready` になりうる。既存 `run_meta.json` は再現用タイムスタンプのままである）
- 反映 runner: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`
- 再実行確認: `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1/20260323-161209/`（`best_roi_proxy_corrected` ≈ **1.221**）
- **phase2 閾値 150 への緩和後**の `meta-model-run` 再生成: `.../20260323-175217/`（`phase2_unlock_min_bets=150`、`phase2_unlock_ready=true`）

### 次アクション（運用判断）

1. **週次主レーン**: **2026-03-24 合議（D1）**により `--run-config-path` 正本は **`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`** とした。旧主系との差分監査は `run-weekly-shadow-batch` で **primary=T67 reopt / shadow=T503**（`operations-guide.md` §4.1）。
2. **phase2 閾値**は `operations-guide.md` §7 および `meta_model_runner` デフォルトで **`phase2_unlock_min_bets = 150`** とした（最適化 `[acceptance] min_bets` と整合）。
3. ガードレール（`daily_stop_consecutive_losses`）は **まだ発火**しうるため、週次 `mvp_weekly` と `run_meta.json` の `guardrail_*` を運用側で継続確認する。

証跡の短報: `docs/analysis/evidence/t67-meta-dataset-realign-20260323.md`

### 実施結果（2026-03-23）— 週次 shadow 検証と本番切替判断

#### 1. `run_weekly_pipeline`（shadow 同梱の試行）

実行コマンド（要点）:

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label 2026w11 \
  --run-config-path configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml \
  --shadow-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv \
  --skip-comparison-report
```

- **primary** は `meta-model-run` → 週次フィルタ（1038 行）→ 確定オッズ合成 → `estimate-correction` まで完走した。
- `mvp_weekly_summary` の結果が **`recommended_action: stop`**（`rollback_reason=rollback_guardrail_streak`）となり、`_assert_operation_not_stopped` で **パイプラインが中断**したため、**同一実行内では shadow フェーズに到達しなかった**。
- primary の当該週アーティファクト例: `artifacts/meta_model/meta_model_t503_weekly_operation_emb_training_dm_tm_burden_v1/20260323-174031/`、`artifacts/monitoring/mvp_weekly/2026w11.json`。

#### 2. shadow 相当の手動チェーン（T67 reopt、同一週）

パイプライン中断後、`_run_weekly_variant` と同じ後段を **T67 reopt 設定のみ**で実行し、週次レーンとの接続を確認した。

- `meta-model-run`: `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1/20260323-174205/`
- 週次抽出: `artifacts/monitoring/mvp_weekly/2026w11_predictions_meta_week_shadow_meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.csv`（1038 行）
- 補正係数推定: `artifacts/correction_factor/correction_factor_2026w11_week_only_shadow_meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1/20260323-174335/`（当該実行では `correction_factor` ≈ 1.031）

#### 3. ガードレール・phase2 と本番切替（結論）

| 観点                                                     | 判断                                                                                                                                                                                                                                                            |
| -------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **phase2**                                               | 最良 trial の **`n_bets` 154** は、**緩和後の正本 `phase2_unlock_min_bets = 150`** を満たす。**古い `run_meta.json`（250 設定の実行分）は `phase2_unlock_ready: false` のまま**であるため、判定を更新するには **TOML 更新後に `meta-model-run` を再実行**する。 |
| **全期間バックテスト側ガードレール**                     | reopt runner の `run_meta.json` では **`daily_stop_consecutive_losses` 等が依然発火**する記録がある（詳細は当該 `run_meta.json` を参照）。                                                                                                                      |
| **週次 primary**                                         | 上記試行週（2026w11）では **`rollback_guardrail_streak` により運用推奨が stop** となった。                                                                                                                                                                      |
| **本番 `input_path` / 主 `run-config-path` の T67 切替** | **2026-03-24 合議（D1）で採用済み**。証跡: `docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md`。運用では週次・ガードの監視を継続する。                                                                                                                 |

**補足**: primary が `stop` の週でも shadow を同じプロセスで回す場合は、`run_weekly_pipeline` に **`--continue-on-primary-stop`** を付与する（正本手順は `operations-guide.md` §4）。`--auto-rollback-config-path` 指定時はロールバックが優先される。

#### 4. E2E 完走（`--continue-on-primary-stop` 適用後）

同一コマンド（`2026w11`、当時は primary T503 burden・shadow T67 reopt、`--confirmed-odds-source` 指定、`--skip-comparison-report`）に **`--continue-on-primary-stop`** を付与したところ、primary が `recommended_action: stop` のまま **shadow まで同一実行で完走**した。

- shadow 比較: `artifacts/monitoring/mvp_weekly/shadow_comparison/2026w11_shadow_comparison.md`（週次窓の `n_bets` / `roi_proxy_corrected` は補正サマリ由来であり、全期間バックテストの最良シナリオとは別物である）

#### 5. 複数週の横断確認（推奨）

**2026w11 のみ**ではなく、**2026w01〜2026w10**（＋必要なら **w11**）を対象に shadow / primary の週次挙動を並べるべきである。単週はサンプルが小さく、`stop` の有無も週によって揺れるためである。手順の正本は **`docs/analysis/operations-guide.md` §4.1** とする。実装は **`uv run task analysis:run-weekly-shadow-batch`**（`meta-model-run` は variant ごとに1回、週内 BET 0 件はスタブで継続）。**既定は `--week-to 11`**（2026w01〜w11）。過去の CSV と混ぜないよう **`--comparison-output-dir .../shadow_comparison/runs/<id>`** を推奨する。

---

## トラック A: メタデータセットを T67 第1段に揃える（週次接続の前提）

**狙い**: `meta_model_runner` の `data.input_path` が読む行の `pred_proba` 等が、**T67 の Walk-Forward 予測**から来るようにする。

### A-1. 正本の `predictions.csv` を用意する

最新でよい場合:

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21.toml \
  --output-root artifacts/backtest
```

成果物例: `artifacts/backtest/unified_opt_best_t67_fsd21/<タイムスタンプ>/predictions.csv`

### A-2. `build_meta_dataset` でメタ用 CSV を再生成する

既存の Split Odds 系と揃える場合、**確定オッズ CSV** を渡す（リポジトリ例: `artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv`）。

```bash
uv run python -m vanguard.analysis.build_meta_dataset \
  --predictions-path artifacts/backtest/unified_opt_best_t67_fsd21/<タイムスタンプ>/predictions.csv \
  --config configs/backtest/unified_opt_best_t67_fsd21.toml \
  --output-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv \
  --odds-snapshot t6 \
  --partial-predictions-odds-fallback \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_2023_2026w11.csv \
  --return-clip-max 20.0
```

（2026-03-23 実績は **partial** とした。主系証跡が `--force-predictions-odds-fallback` の場合はそちらに合わせる。）

### A-3. メタ設定の `input_path` を差し替える

新規 TOMLを作るか、Phase D 用 TOMLの `[data] input_path` を `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv` に変更する。

### A-4. `meta_model_optimizer` → `meta_model_runner` → ゲート確認

1. 本番執行帯（5〜43）固定の例: `configs/backtest/meta_model_optimizer_t67_fsd21_aligned_burdon_lane.toml`（済: 15 trial。増やす場合は `optimize.trials` を編集）。
2. T67 オッズ帯のみ固定の例（参考）: `meta_model_optimizer_phase_d_t67_odds_fixed.toml` は **旧 `input_path`** のままなので、T67 CSV に合わせる場合は `[data] input_path` を差し替える。
3. 最良設定を runner 用 TOML に反映する（例: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`）。
4. 週次主レーンへ切り替えるかは **ガードレール・phase2・運用合議**で決める。

---

## トラック B: リアルタイム推論（第1段）

### B-1. 近似（短期）

`configs/backtest/unified_opt_best_t67_fsd21_stage1_export.toml`（ranking 補助 **オフ**）で `profitability_runner` を完走し、`artifacts/models/stage1_*` を生成する。  
コンテナ/API では `VANGUARD_MODELS_DIR` をそのディレクトリに向ける。

**注意**: 予測分布は **正本 T67（blend）と一致しない**。

### B-2. 本番同等（中期）

- **案1（推論パス拡張）**: **実装済み（2026-03-24）** — `profitability_runner` が `stage1_ranker.joblib` と `stage1_ranking_aux.json` を保存し、`inference_engine.predict_race` が **非アンサンブル + `ranking_aux_mode=blend`** のときに `run_walk_forward` と同式でブレンドする。**CatBoost アンサンブル併用**の正本では引き続きバンドル非保存である。
- **案2（蒸留・単一モデル化）**: 進行中（2026-03-31）。`P3-5` で predictions ベース再設計と可変重み方針を確定し、`P3-6 Step4` まで完了した（週次 PoC + 複数週検証 + 導入週監査ゲート）。運用判定は `mean_n_bets_ratio>=0.5`・`additional_stop_weeks<=0` を採用し、導入週以降の可変重み監査（`dynamic_monitoring_from_week`）で追跡する。

**運用上の残タスク**:

1. ~~正本 `unified_opt_best_t67_fsd21.toml` で `profitability_runner` を完走し、`artifacts/models` に `stage1_ranker.joblib` 等を生成する~~ — **実施例**: `artifacts/backtest/unified_opt_best_t67_fsd21/<タイムスタンプ>/` および **`artifacts/models/`** へ同期済み（ローカル再実行時は上書きに注意）。デプロイではコンテナの `VANGUARD_MODELS_DIR` をこの一式に合わせる。
2. `prediction_service` / Web UI で **同一レースのオフライン `predictions.csv` と数値一致**を許容差つきで検証する（回帰テスト化推奨）。
3. アンサンブル有効の trial 系を推論に載せる場合は **別設計**（案2 または二モデル推論の拡張）が必要である。

---

## トラック C: 週次パイプライン

トラック A・B が揃った **runner 用 TOML** を `--run-config-path` に指定して `run_weekly_pipeline.py` を試す。  
確定オッズは `operations-guide.md` §4 に従う。

---

## トラック D: ドキュメント・正本の同期

- 採用したメタ CSV パス・runner TOML 名を `operations-guide.md` / `docs/analysis/evidence/archive/phase-d-alignment.md` / `docs/analysis/evidence/archive/unified-optimization-results-20260321.md` に反映する。
- 証跡は `docs/analysis/evidence/` に 1 枚まとめを置くと再現性が上がる。

---

## 推奨順序（短く）

1. **A-1 → A-2 → A-3**（データの根を T67 に合わせる）— **2026-03-23 に実施済み**の例あり（冒頭「実施済み」）
2. **A-4**（メタ再学習・閾値）— **burdon 帯で 15 trial + runner 反映まで実施済み**。必要なら trial 増。
3. **B-1 または B-2**（推論）
4. **C**（週次）
5. **D**（正本更新）

---

## 関連

- `docs/analysis/evidence/archive/phase-d-alignment.md` — Phase D 実行ログ（オッズ帯のみ寄せた限界）
- `docs/analysis/operations-guide.md` — 週次・確定オッズ
- `docs/architecture/webui-guide.md` — 推論・モデルパス
