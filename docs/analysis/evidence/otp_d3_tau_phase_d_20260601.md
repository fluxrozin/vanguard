# OTP-D3: τ 特徴入り Meta 再学習・本番主系化（2026-06-01）

**正本**: [`odds-time-pipeline-design.md`](../../spec/odds-time-pipeline-design.md) §7 段階 3・§7.1。

## ゲート判定（段階 2 → 3）

`runtime-profile-replay`（baseline・w19–w21）および分単位集計（`runtime_profile_replay_tau_by_minute_20260531.json`）の結果、**段階 3 へ進行可**とする。

| 観点                            | 結果                                                                                  |
| ------------------------------- | ------------------------------------------------------------------------------------- |
| 全体 ROI（replay・3 週 pooled） | 0.788（172 ベット・週次 correction 閾値選定と整合）                                   |
| τ 粗ストラタ                    | `16_30` / `31_45` で ROI・emr に差はあるが、サンプル小（週 22–32 件）で致命的乖離なし |
| runtime_bucket                  | 全件 **t30**（本番 τ が 27–33 分に集中するため **t60 帯は未観測**）                   |
| オフライン学習 τ                | メタ CSV は t6・`minutes_before_snapshot` 27–34・`runtime_minutes_is_t30_band=1`      |

## 実施内容（R2–R3・R5 開発ホスト）

| 段  | 成果物                                                                                                                                                |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| R2  | `artifacts/meta_dataset/p44_c02_adoption/..._meta_dataset.csv`（τ 列 5 本・135570 行・正本のみ。再生成は `build_meta_dataset`）                       |
| R3  | `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260601-015515/`（`n_features=65`・前 Run `20260525-233600` は 60 前後） |
| R5  | `artifacts/models/meta_model.joblib`・`meta_feature_columns.json`（65 列・τ 7 列名を含む）・`meta_feature_fill_values.json`                           |

**コマンド（再現）**:

```bash
# R2（正本 CSV を τ 列付きで再生成済）
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:meta-model-run -- \
  --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml
# R5（run 内 persist がスキップされた場合は meta_deployment を手動実行 — 本証跡では実施済）
```

**別ホスト本番**: `operations-guide.md` §5.1.3 に従い `artifacts/models` の `meta_*` 同期と `docker compose restart api` を運用側で実施すること。

## §7.1 既知の残差（週次メモ用）

並走期間中、次を **既知の残差** として記録する（ダッシュボード・週次メモ・本証跡）。

| ID    | 残差                                                                                | 影響                                                               | モニタ                                                   |
| ----- | ----------------------------------------------------------------------------------- | ------------------------------------------------------------------ | -------------------------------------------------------- |
| R-τ-1 | **週次・学習**は t6 / `odds_t30`、**本番 UI**は実行 τ（`applied_minutes_before`）   | 同一レース・同一 run で週次 walk-forward 行と本番 BET を再現しない | `analysis:audit-prediction-source-divergence`            |
| R-τ-2 | 週次 `predictions_meta_week` の τ は **27–33 分**のみ（t60・`gt_45` ストラタ空）    | `runtime-profile-replay` の t60 補正は未検証                       | 分単位 replay JSON・本番で t60 観測が増えた週に再 replay |
| R-τ-3 | オフライン Meta の τ 派生列は **ほぼ定数**（t30 帯フラグ=1）                        | walk-forward 重要度で τ 列は 0 付近（live で τ が動く前提）        | `meta_live_features`・本番 `applied_minutes_before` 分布 |
| R-τ-4 | replay **emr** は τ ストラタで符号が分かれる（例: w19 `31_45` emr -41、`16_30` +6） | 期待対実現の系統誤差の τ 依存は小サンプル                          | `mean_expected_minus_realized_profit_jpy` 分単位集計     |
| R-τ-5 | **P0 週次**は引き続き t6 前提（§7.1 週次系統）                                      | D 本番化後もメタ CSV 再生成は `--odds-snapshot t6` を維持          | 次週 P0 手順・`execution-backlog`                        |

**週次メモ追記例（2026w21 以降）**:

> OTP-D3（2026-06-01）: Meta live は τ 列入力（65 特徴）。既知の残差 R-τ-1〜5 は本証跡を参照。replay: `runtime_profile_replay_tau_otp_d2_20260531.json`・`runtime_profile_replay_tau_w19_w21_post_d3_20260601.json`・`runtime_profile_replay_tau_by_minute_20260531.json`。P0 w22 は `forward_week_probe_latest.json` で `p0_ready=false` のため保留。

## 参照アーティファクト

| ファイル                                                                                   | 用途                                     |
| ------------------------------------------------------------------------------------------ | ---------------------------------------- |
| `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_otp_d2_20260531.json`          | 粗ストラタ replay（D2 ゲート）           |
| `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_w19_w21_post_d3_20260601.json` | Post-D3 再掲（w19–w21）                  |
| `artifacts/monitoring/mvp_weekly/runtime_profile_replay_tau_by_minute_20260531.json`       | 分単位 replay                            |
| `artifacts/meta_model/.../20260601-015515/run_meta.json`                                   | R3 指標                                  |
| [`otp_ops_recommended_sequence_20260601.md`](otp_ops_recommended_sequence_20260601.md)     | 運用締め・P0 w22 保留                    |
| `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`                     | P0 / Doctrine DB 到達（`p0_ready` 正本） |
