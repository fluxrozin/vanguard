# Phase D: 週次パイプラインと正本 T67 の整合

> archive注記: 旧 `docs/analysis/phase-d-alignment.md` を履歴保全のために移設した。現行判断の正本は `docs/guide/strategy-and-roadmap.md` を参照すること。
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

実行タスクのキューは **`docs/analysis/next-actions.md`**（P0〜P1）。本書は整合の経緯と技術制約である。

## 目的

単勝バックテストの正本である `configs/backtest/unified_opt_best_t67_fsd21.toml`（Trial 67）と、
週次運用の第2段である `meta_model_runner` / `run_weekly_pipeline.py` の **執行パラメータ**を可能な範囲で揃え、
以降の閾値再最適化・本番昇格の出発点とする。

## 制約（なぜ TOML をそのまま渡せないか）

| 層                   | 設定                                       | 閾値の意味                            |
| -------------------- | ------------------------------------------ | ------------------------------------- |
| profitability_runner | `ev_thresholds`（複数可）                  | 期待値ベースの馬券フィルタ            |
| meta_model_runner    | `strategy.thresholds`（週次は **長さ 1**） | メタモデル予測 `pred_return` のカット |

スケールが異なるため、`ev_threshold=0.34` を `thresholds` にコピーしても等価ではない。

## 追加した設定（オッズ帯レーン）

| ファイル                                                             | 役割                                                                                                                                                                                                                                 |
| -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `configs/backtest/meta_model_weekly_phase_d_t67_odds_alignment.toml` | 旧主系 `meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml` と **同一の data / model / embedding / operations** を維持しつつ、`min_odds`・`max_odds` だけ **正本 T67**（2.9776〜13.3676）に合わせた**研究用**週次レーン |

`run.name` は `meta_model_weekly_phase_d_t67_odds_alignment_v1` である。
成果物は `artifacts/meta_model/meta_model_weekly_phase_d_t67_odds_alignment_v1/<タイムスタンプ>/` に出力される。

### 注意（閾値）

現状の `thresholds = [-0.754451197680808]` は **旧オッズ帯（min 5.0 / max 43.0）最適化時の値**を引き継いでいる。
オッズ帯を T67 に狭めたため、**ベット件数・ROI プロキシは変化する**。

## 実行ログ（2026-03-23）

### D-1: `meta_model_runner`（初期オッズ整合 TOML）

- 設定: `configs/backtest/meta_model_weekly_phase_d_t67_odds_alignment.toml`
- 成果物: `artifacts/meta_model/meta_model_weekly_phase_d_t67_odds_alignment_v1/20260323-154300/`
- 代表値（`run_meta.json` の `best_scenario`）: `roi` 約 **0.876**、`best_roi_proxy_corrected` 同値、**ガードレール発火**（`daily_stop_consecutive_losses`）、`n_bets` 741

### D-2: `meta_model_optimizer`（T67 オッズ帯 **固定**・12 trial）

- 設定: `configs/backtest/meta_model_optimizer_phase_d_t67_odds_fixed.toml`
- 成果物: `artifacts/meta_model_opt/meta_model_optimizer_phase_d_t67_odds_fixed/20260323-154556/`（`summary.json` / `meta_opt_trials.csv`）
- 最良試行（trial 10）: `trigger_mode=race_top1`、`threshold` 約 **-0.7523**、探索空間内の `best_roi_corrected` 約 **0.916**（いずれも **採用ゲート ROI>=1.0 未達**）、`phase2_unlock_ready=false`

### D-3: `meta_model_runner`（最適化結果を反映）

- 設定: `configs/backtest/meta_model_weekly_phase_d_t67_reopt_from_optimizer_v1.toml`
- 成果物: `artifacts/meta_model/meta_model_weekly_phase_d_t67_reopt_from_optimizer_v1/20260323-154834/`
- 代表値: `roi` 約 **0.915**、ガードレール発火は **継続**

### 解釈

第2段は **長期代理メタデータセット上の target_return** を学習しており、第1段 **Trial 67 の単勝 profitability** とは目的指標が一致しない。
**Phase D の狭オッズ帯レーン**（上表の TOML）だけでは、メタ runner 上の ROI プロキシが採用ゲートを満たしにくい局面があった。

**2026-03-24 合議（D1）**により、週次パイプラインの **主レーン**は **`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`**（T67 整合メタ CSV + burdon レーン再最適化）へ切り替えた。旧主系 T503 burden は **監査・週次 shadow 比較**用として維持する。本ドキュメントの Phase D TOML は **研究・オッズ帯整合の履歴レーン**として引き続き参照する。

追加の打ち手の例: trial 数増、`acceptance` ペナルティ・探索域の見直し、第1段と第2段の目的の明示的キャリブレーション。

## Stage 1 書き出し用 profitability 設定

| ファイル                                                         | 役割                                                                                                                                                                  |
| ---------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `configs/backtest/unified_opt_best_t67_fsd21_stage1_export.toml` | 正本 T67 から **ranking 補助ブレンドのみ無効化**し、`profitability_runner` 完走時に `artifacts/models/stage1_*` を保存しやすくする。**予測は正本 blend と一致しない** |

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/unified_opt_best_t67_fsd21_stage1_export.toml
```

## 週次パイプライン（検証用コマンド例）

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "2026w11" \
  --run-config-path "configs/backtest/meta_model_weekly_phase_d_t67_reopt_from_optimizer_v1.toml" \
  --count-for-cg1
```

（初期閾値のまま試す場合は `meta_model_weekly_phase_d_t67_odds_alignment.toml` を指定する。）

`--confirmed-odds-source` は運用ルールに従い指定する（`operations-guide.md` §4）。

現行本番レーン（合議 D1 後）は次を用いる。

```bash
--run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml"
```

旧主系（監査・A/B の一方側）として広いオッズ帯レーンを回す場合は次を用いる。

```bash
--run-config-path "configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml"
```

## 推論エンジン（Stage 1）との接続

`inference_engine` は `VANGUARD_MODELS_DIR`（既定 `artifacts/models`）の `stage1_model.joblib` 等を参照する。

- `profitability_runner` は **`ranking_aux_mode=blend` かつ CatBoost アンサンブル無効**のとき、最終 fold の **分類器 + LambdaRank + `ranking_aux_weight`** を `artifacts/models` に保存する（`stage1_ranker.joblib` / `stage1_ranking_aux.json` を含む）。**アンサンブル併用時**は従来どおり推論バンドルは保存しない。
- **近似用**の書き出し設定として `unified_opt_best_t67_fsd21_stage1_export.toml` を追加した（上記「Stage 1 書き出し」。ranking **オフ**のため正本とは不一致）。
- **`inference_engine.predict_race`** は上記ファイルが存在するとき、`run_walk_forward` と同式の **レース内 softmax + 重み付きブレンド**を適用する。コンテナでは `VANGUARD_MODELS_DIR` を更新後に `invalidate_cache()` が必要な場合がある。

詳細は `docs/architecture/system-design.md` の推論・パイプライン節および `webui-guide.md` を参照する。

## 関連ドキュメント

- `docs/analysis/evidence/archive/t67-operational-readiness.md` — **T67 を実運用で使えるように詰める手順（メタ再構築から推論・週次まで）**
- `docs/analysis/evidence/archive/unified-optimization-results-20260321.md` §10 Phase D
- `docs/analysis/operations-guide.md` Phase D
- `docs/architecture/system-design.md` §10.9 週次標準シーケンス
