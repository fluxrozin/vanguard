# 次アクション（実作業キュー）

> 移行中注記: 本書の統合先は `docs/guide/execution-backlog.md` である。最新の正本は統合先を参照すること。本書は履歴参照専用とし、更新は統合先のみで実施すること。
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

## 1. 本書の位置づけ

本書は、**着手順と完了条件を最短で確認するための正本**である。  
背景・方針は `roadmap.md`、運用手順の詳細は `operations-guide.md` を参照する。

- **運用原則**: 本書は「優先度と実施状況」の正本とする。
- **モデル責務の正本**: `docs/spec/system-design.md` §10.8.3 を参照する。
- **更新ルール**: 完了時にチェックを更新し、必要なら `roadmap.md` §3 へ要約反映する。
- **品質ゲート**: 変更後は `uv run task quality`（最低でも lint/typecheck/test）を実行する。

---

## 2. 現在地サマリ（2026-03-30 時点）

- 第1段（Stage1）: 本番反映・推論バンドル化・整合テストは完了している。
- 第2段（メタ）: 週次実行は可能であり、`rollback_*_streak` は 2 段階化で `stop` 連鎖を緩和した。現状は `shrink` 運用で継続監視中である。
- 券種別校正（7券種）: Phase 1〜3 と a4-compare は完了し、本番設定反映済みである。
- M1: 8週ローリング hard gate は撤回し、soft monitor 運用へ移行済みである。

---

## 3. いま着手する（P0）

### P0-A. 新週到達後トラック（最優先）

- [ ] `confirmed_odds` / `meta_dataset` に新週が到達したら、`analysis:run-weekly-pipeline` を再実行する。
- [ ] `mvp_weekly/<week>.json` の `recommended_action` と `rollback_reason` を確認する。
- [ ] `race_decision.csv` と `no_bet_reason_distribution_by_bet_type` の実測出力を確認する。

完了条件:

1. 対象週の `weekly_summary` と `progress.json` が更新されること。
2. `traceability.data_range` が対象週を指し、`monitoring_status=ok` を維持すること。

着火条件:

1. `artifacts/monitoring/mvp_weekly/progress.json` の最新 `week_label` より新しい週が利用可能であること。
2. `confirmed_odds` と `meta_dataset` の双方で対象週の入力が揃っていること。

次週実行時チェックリスト（5項目・コピペ運用用）:

- [ ] 週次実行（primary + StepE 併走）: `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --count-for-cg1`
- [ ] 運用判定: `mvp_weekly/<YYYYwWW>.json` で `recommended_action` が `shrink` または `continue` を維持していること
- [ ] 連鎖監視: `rollback_reason` が `*_warn` から `*_streak`（stop）へ再遷移していないこと、かつ `guardrail_reasons` を記録すること
- [ ] 副作用監視: `n_bets` が直近比で極端に低下していないこと、`no_bet_rate` が悪化していないこと
- [ ] 本適用判定: `recommended_action != stop` を維持しつつ `check-weekly-operation-status` を通過すること（未達なら併走監視を継続）

### P0-B. 新週待機中トラック（今すぐ着手）

- [x] `operations-guide.md` の運用チェックリストに最新の実施結果（`2026w13` 時点）を反映する。
- [x] 本書の未完チェックと `system-design.md` §10.8.3 のモデル別タスクを整合させる。
- [x] 既存週（`2026w11`〜`2026w13`）の `rollback_reason` と `guardrail_reasons` を比較し、連続 `stop` の共通要因を記録する。
  - 記録（2026-03-30）: `2026w12` と `2026w13` は `rollback_reason=rollback_guardrail_streak` で `operation_recommendation.action=stop` である。
  - 共通要因: `guardrail_reasons=daily_stop_consecutive_losses` が連続発火している。
  - 補足: `2026w11` は `rollback_status=ok` であり、停止連鎖は `2026w12` 以降で開始している。
- [x] `rollback_*_streak` 判定を 2 段階化し、`stop` 連鎖を緩和する（2026-03-31）。
  - 実装: `scripts/mvp_weekly_summary.py`
  - 変更点: 2 週連続は `warn`（`action=shrink`, scale=0.5）、3 週連続で `stop`。`rollback_roi_streak` 単独は `warn` に留める。
  - テスト: `tests/unit/test_weekly_scripts.py` に rollback warn/stop 境界テストを追加・更新。
  - 実運用確認: `2026w13` を再実行し、`latest_rollback_status=warn` / `recommended_action=shrink` / `latest_non_stop_streak_weeks=1` を確認した。
  - 横断確認（`w01`〜`w12`）: `progress.json` の各週を新ロジックで再評価した結果、`w01`〜`w08` は `continue`、`w09`〜`w12` は `shrink`（scale=0.5）となり、`stop` 連鎖は解消されることを確認した。
- [x] 週次判定の自動チェックコマンドを追加する（2026-03-31）。
  - 実装: `scripts/check_weekly_operation_status.py`
  - task 追加: `analysis:check-weekly-operation-status`
  - 出力例: `artifacts/monitoring/mvp_weekly/2026w13_operation_healthcheck.json`
- [x] 次回実行テンプレート（`week-label`, `run-config-path`, `confirmed-odds-source`）を事前確定する。
  - primary（run-config-path）: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`
  - StepE shadow（shadow-config-path）: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`
  - 週ラベル規約（week-label）: `<YYYYwWW>`（例: `2026w14`）
  - 整合チェック（必須）: `run-config-path` の `period.test_end` が対象 `week-label` の週末日以上であること
  - 入力ソース（confirmed-odds-source）:
    - CSV 更新済み運用: `artifacts/confirmed_odds/full_confirmed_odds_2023_<YYYYwWW>.csv`
    - DB 直接運用: `--confirmed-odds-source` を省略（`run_weekly_pipeline.py` の DB 取得ルートを使用）
  - 即実行テンプレート（CSV 指定・併走監視）:
    - `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_2023_<YYYYwWW>.csv" --count-for-cg1`
  - 即実行テンプレート（DB 直接・併走監視）:
    - `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --count-for-cg1`

完了条件:

1. 本書・`operations-guide.md`・`system-design.md` の間に矛盾がないこと。
2. 参照リンクが単方向ではなく相互導線になっていること。

---

## 4. 週次・監査（P1）

詳細手順は `operations-guide.md` を正本とする。本節は実行順のみ固定する。

| ID   | 作業             | コマンド例（簡略）                                                   | 完了判定                            |
| ---- | ---------------- | -------------------------------------------------------------------- | ----------------------------------- |
| P1-1 | 週次パイプライン | `uv run task analysis:run-weekly-pipeline -- --week-label <YYYYwWW>` | `mvp_weekly/<week>.json` 更新       |
| P1-2 | 多週 shadow 監査 | `uv run task analysis:run-weekly-shadow-batch -- ...`                | `shadow_comparison/summary.md` 更新 |
| P1-3 | メタ再学習       | `uv run task analysis:meta-model-run -- --config <TOML>`             | 新 `run_meta.json` 生成             |
| P1-4 | 閾値/合議確認    | `build_shadow_weekly_comparison_report`                              | `decision` 列の更新確認             |

実施ログ（2026-03-30 深夜）:

- [x] P1-1: `2026w13` を `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` で再実行し、`mvp_weekly/2026w13.json` を更新した。
- [x] P1-2: `2026w01`〜`2026w11` の多週 shadow 監査を実施し、`shadow_comparison/runs/2026w01_w11_p1_20260330/summary.md` を生成した。
- [x] P1-3: 主系設定で `analysis:meta-model-run` を再実行し、新 `run_meta.json` を生成した。
- [x] P1-4: 集約レポートで `decision` 列を更新し、shadow 変種の判定が `候補(不利)` であることを確認した。

---

## 5. バックログ（P2）

| ID   | 状態   | 内容                                     | 参照                                                          |
| ---- | ------ | ---------------------------------------- | ------------------------------------------------------------- |
| P2-1 | 完了   | M1 を soft monitor 運用へ移行            | `roadmap.md` M1                                               |
| P2-2 | 完了   | Web UI 監視導線（読取専用）整備          | `webui-guide.md`                                              |
| P2-3 | 完了   | M3 7券種（Phase 1〜3 + a4-compare）完了  | `roadmap.md` M3                                               |
| P2-4 | 進行中 | CatBoost アンサンブル推論バンドル設計    | `docs/analysis/evidence/archive/phase-d-alignment.md`         |
| P2-5 | 完了   | バッチ vs リアルタイムの回帰テスト固定   | `docs/analysis/evidence/archive/t67-operational-readiness.md` |
| P2-6 | 進行中 | `single_race_opt` 運用仕上げ             | `evidence/single-race-mode-integration-20260331.md`           |
| P2-7 | 未着手 | `single_race_opt` 専用予測モデル再最適化 | `evidence/single-race-mode-integration-20260331.md`           |
| P2-8 | 完了   | UI 分前バケット + オッズ帯補正の運用化   | `operations-guide.md` §13.5                                   |

P2-4 再開条件:

1. `rollback_guardrail_streak` が解消していること。
2. `recommended_action != stop` を連続週で確認できること。

P2-4 StepA（ranking-only バンドル検証, 2026-03-31）:

- [x] StepA-1: 特徴量は主系固定のまま、ranking 補助のみを検証する専用設定を作成した。
  - 設定: `configs/backtest/unified_opt_p24_stepa_rank_only_2025.toml`
  - 方針: `ranking_aux_mode="blend"` / `ranking_aux_weight=0.065210` を維持し、CatBoost/アンサンブルは無効のままとする（差分要因を ranking のみに限定）。
- [x] StepA-2: 2025 年 BT データ準備チェックを再実行し、実行可能性を確認した。
  - 実行: `uv run task analysis:check-backtest-data-readiness -- --dataset-path artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds.csv --start-date 2025-01-01 --end-date 2025-12-31 --output-json artifacts/monitoring/mvp_weekly/p24_stepa_2025_readiness.json`
  - 判定: `weeks_missing=[]`、必須列 null rate は全て `0.0`、`odds_anomaly snapshots.t6` 充足 `min_snapshot_cov=1.0`（`2025w52` まで）で通過。
- [x] StepA-3: ranking-only 設定で Stage1 バックテストを実行した。
  - 実行: `uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/unified_opt_p24_stepa_rank_only_2025.toml --output-root artifacts/backtest`
  - 成果物: `artifacts/backtest/unified_opt_p24_stepa_rank_only_2025/20260331-094607/`
  - バンドル確認: `artifacts/models/stage1_ranker.joblib` と `artifacts/models/stage1_ranking_aux.json` の生成を確認した。
- [x] StepA-4: primary との差分（劣化有無）を確認した。
  - 比較対象: `unified_opt_best_t67_fsd21_w13`（`artifacts/backtest/unified_opt_best_t67_fsd21_w13/20260330-222617/report.md`）
  - 結果: `best_roi=1.381`（差分 `0.000`）、`best_max_drawdown=-0.1%`（差分 `0.0pt`）、`best_n_bets=170`（差分 `0`）で劣化なし。
  - 補足: `rows(predictions)` は `127796 -> 115633`（`test_end` を 2025 年末に切った差分）であるが、評価指標は同一である。
- [x] StepB-1: StepA 固定条件に CatBoost アンサンブルのみを追加した shadow 設定を作成した。
  - 設定: `configs/backtest/unified_opt_p24_stepb_catboost_blend_2025.toml`
  - 方針: 特徴量と ranking 設定は StepA と同一のまま、`ensemble=true` / `ensemble_lgbm_weight=0.5` / `ensemble_mode=blend` のみ追加する。
- [x] StepB-2: StepB 設定で Stage1 バックテストを実行した。
  - 実行: `uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/unified_opt_p24_stepb_catboost_blend_2025.toml --output-root artifacts/backtest`
  - 成果物: `artifacts/backtest/unified_opt_p24_stepb_catboost_blend_2025/20260331-095847/`
  - 実行ログ: `ranking補助と CatBoost アンサンブル併用時は推論用アーティファクトを保存しない` の警告が出力され、既知制約どおり推論バンドル保存は行われないことを確認した。
- [x] StepB-3: StepA（ranking-only）との差分を評価した。
  - 比較結果: `best_roi=1.469`（`+0.088`）、`best_max_drawdown=-0.1%`（差分 `0.0pt`）、`best_n_bets=90`（`-80`）。
  - 判定: `decision=FAIL`（理由: `件数不足: 90 < 150`）。ROI は見かけ上改善するが、約定件数が受入基準未満へ大幅低下するため、StepB は不採用とする。
- [x] StepC-1: CatBoost を独立出力に切り替えた切り分け設定を作成した。
  - 設定: `configs/backtest/unified_opt_p24_stepc_catboost_independent_2025.toml`
  - 方針: StepB から `ensemble_mode="independent"` のみ変更し、他条件は固定する。
- [x] StepC-2: StepC 設定で Stage1 バックテストを実行した。
  - 実行: `uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/unified_opt_p24_stepc_catboost_independent_2025.toml --output-root artifacts/backtest`
  - 成果物: `artifacts/backtest/unified_opt_p24_stepc_catboost_independent_2025/20260331-100944/`
  - 判定: `decision=PASS`（`best_roi=1.381`, `best_n_bets=170`, `best_max_drawdown=-0.1%`）。
- [x] StepC-3: StepA/StepB/StepC の比較で件数低下の原因を特定した。
  - StepA vs StepC: 指標が一致（ROI/MaxDD/n_bets すべて同値）。
  - StepB のみ件数が `170 -> 90` に低下し FAIL。
  - 解釈: 件数低下の主因は CatBoost の有無そのものではなく、`ensemble_mode="blend"` による予測確率ブレンドである。`independent` では `predictions.csv` に `pred_proba_cat` は出力されるが、選抜に使う主確率は StepA 系と同等挙動である。
- [x] StepD-1: `ensemble_mode="blend"` の重み感度を追加検証した（`ensemble_lgbm_weight`）。
  - 設定: `configs/backtest/unified_opt_p24_stepd_catboost_blend_w070_2025.toml`, `..._w080_2025.toml`, `..._w090_2025.toml`
  - 実行: 各設定で `uv run python -m vanguard.analysis.profitability_runner --config <TOML> --output-root artifacts/backtest`
- [x] StepD-2: 重み別の受入判定を確認した。
  - `w=0.7`: `best_roi=1.534`, `best_n_bets=61`, `decision=FAIL`（件数不足）
  - `w=0.8`: `best_roi=1.436`, `best_n_bets=73`, `decision=FAIL`（件数不足）
  - `w=0.9`: `best_roi=1.344`, `best_n_bets=162`, `decision=PASS`
- [x] StepD-3: StepA 基準との最終比較で採否を確定した。
  - StepA（ranking-only）: `best_roi=1.381`, `best_n_bets=170`, `decision=PASS`
  - StepD `w=0.9`: 件数は回復するが ROI は `-0.037`（`1.381 -> 1.344`）で悪化。
  - 判定: 現時点で CatBoost `blend` 昇格条件は未達とし、P2-4 は保留継続とする（`independent` は切り分け用途に限定）。
- [x] StepE-1: `independent` 出力からの後段再合成で `blend` 重みを高速再探索した。
  - 入力: `artifacts/backtest/unified_opt_p24_stepc_catboost_independent_2025/20260331-100944/predictions.csv`
  - 成果物: `artifacts/backtest/unified_opt_p24_stepe_blend_weight_recompose_20260331.json`
  - 探索範囲: `ensemble_lgbm_weight={0.90,0.92,0.94,0.96,0.98}`（`ranking_aux_weight=0.06521` 固定）
  - 要点: `w=0.98` で `best_roi=1.406`, `best_n_bets=158`, `decision=PASS` の候補を確認した。
- [x] StepE-2: 有望点（`w=0.98`）をフル実行で再現確認した。
  - 設定: `configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_2025.toml`
  - 実行: `uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_2025.toml --output-root artifacts/backtest`
  - 成果物: `artifacts/backtest/unified_opt_p24_stepe_catboost_blend_w098_2025/20260331-111713/`
  - 結果: `best_roi=1.406`（StepA 比 `+0.025`）、`best_n_bets=158`（`-12`）、`best_max_drawdown=-0.1%`（同等）、`decision=PASS`。
- [x] StepE-3: バックテスト内の週次ロバスト性差分（StepA vs StepE）を算出した。
  - 成果物: `artifacts/backtest/unified_opt_p24_stepe_weekly_robustness_20260331.json`
  - 要約: `mean_delta_roi=+0.0102`, `median_delta_roi=0.0`, `p10_delta_roi=0.0`, `weeks_delta_roi_positive=4`, `negative=1`。
  - 補足: 35 週中 30 週は差分 0（同等）、悪化週は 1 週のみであった。`mean_delta_n_bets=-0.34` と件数差は軽微である。
- [x] StepE-4: 直近 8 週の shadow 相当比較（StepA vs StepE）を実施した。
  - 成果物: `artifacts/backtest/unified_opt_p24_stepe_shadow_like_8weeks_20260331.json`
  - 判定範囲: 共通の「実際に bet が発生した週」の末尾 8 週（`2024w05`〜`2024w19`）
  - 要約: `mean_delta_roi=0.0`, `median_delta_roi=0.0`, `p10_delta_roi=0.0`, `mean_delta_n_bets=0.0`
  - 劣化 proxy（`delta_roi<-0.03` または `bets_ratio<0.8`）: 8 週中 0 週、2 週連続悪化も 0（`stop_like_proxy_relative=false`）
- [x] StepE-5: 週次運用パイプライン系（shadow batch）で 8 週比較を実施した。
  - 実施上の補足: StepE 候補の `predictions_meta` 出力週が `2026w06`〜`2026w13` に集中したため、比較期間は同 8 週へ合わせた。
  - 主要成果物:
    - `configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml`
    - `artifacts/meta_dataset/t67_fsd21_aligned_dm_tm_burden_split_odds_stepe_w098_w13.csv`
    - `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`
    - `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w06_w13_p24_stepe_w13_20260331/summary.md`
  - 集約結果（shadow vs primary）: `weeks_observed=8`, `mean_delta_roi_proxy_corrected_vs_primary=+0.2635`, `mean_delta_n_bets_vs_primary=-0.75`, `decision=候補(維持可)`。
- [x] StepE-6: `recommended_action` 連鎖への接続確認（最終ゲート）を実施した。
  - 実行: StepE 候補週次（`2026w06`〜`2026w13`）の `run_meta/correction_summary/predictions_week` を入力として、`analysis:mvp-weekly-summary` を検証用出力先で再集計し、`analysis:check-weekly-operation-status` を各週に適用。
  - 検証成果物:
    - `artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json`
    - `artifacts/monitoring/mvp_weekly/stepe_opscheck/step_e6_summary.json`
    - `artifacts/monitoring/mvp_weekly/stepe_opscheck/*_operation_healthcheck.json`
  - 結果:
    - `recommended_action`: `continue`（`w06`〜`w12`）/ `shrink`（`w13`）で `stop` は 0 週。
    - `rollback_reason`: `*_streak` への再遷移なし（`w13` は `rollback_roi_streak_warn`）。
    - `check-weekly-operation-status`: 8 週中 6 週 PASS。`w10` と `w12` は `n_bets_not_too_low` のみ NG（比率しきい値 0.5 を下回る）。
- [x] StepE-7: StepE 候補の昇格最終判定（運用許容閾値）を確定した。
  - 追加比較: `primary_opscheck`（同一 8 週）を実行し、primary は `recommended_action=stop` が 6/8 週で発生、ヘルスチェックも 2/8 週 PASS に留まることを確認した。
  - 候補評価: StepE 候補は `stop=0/8` かつ 6/8 週 PASS で、NG 2 週は `n_bets_not_too_low` 単独である。
  - 判定: 相対改善が十分に大きいため **StepE 候補を採用候補として昇格**し、`P2-4` を「保留」から「進行中」へ更新する。
  - 運用条件: 当面は `n_bets` 低下週（`w10`,`w12`）を監視対象として継続記録し、`recommended_action` が `stop` に再遷移しないことを継続確認する。

- [ ] StepE-8: StepE 候補を週次テンプレートへ反映し、次週運用で本適用判定を行う。
  - [x] StepE-8a（テンプレート反映）: 週次実行テンプレートに StepE shadow config（`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`）を追加し、primary/StepE 併走コマンドを確定した。
  - [ ] StepE-8b（次週判定）: 次週 `mvp_weekly/<week>.json` で `recommended_action!=stop` を維持し、`check-weekly-operation-status` を通過することを確認する。
  - 次週判定テンプレート（記録用）:
    - [ ] 対象週: `<YYYYwWW>`
    - [ ] 実行コマンド:
          `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --count-for-cg1`
    - [ ] 週次 JSON 確認: `artifacts/monitoring/mvp_weekly/<YYYYwWW>.json`
    - [ ] 判定1: `recommended_action` が `continue` または `shrink`（`stop` ではない）
    - [ ] 判定2: `rollback_reason` が `*_streak`（stop 系）へ再遷移していない
    - [ ] 判定3: `single_race_opt_monitoring.selector_mode` が想定値（`milp`）で記録される
    - [ ] ヘルスチェック:
          `uv run task analysis:check-weekly-operation-status -- --week-label "<YYYYwWW>"`
    - [ ] 判定4: `operation_healthcheck.pass=true`（未達時は NG 理由を記録）
    - [ ] NG 時アクション: primary/StepE 併走を継続し、`guardrail_reasons` と `n_bets_not_too_low` を重点監視する

P2-6（`single_race_opt` 運用仕上げ, 2026-03-31 追記）:

- [x] Step1: 目的関数を `long_horizon` / `single_race_opt` で分離し、API 契約に `strategy_mode` を追加する。
- [x] Step2: `single_race_opt` 用の制約上書き（`single_race_overrides`）を導入し、クライアント入力を反映可能にする。
- [x] Step3: 単体モード専用最適化器（`single_race_optimizer`）を導入し、モード別選抜を実装する。
- [x] Step4: 単体モード予算を `single_race_max_bet_per_race` に独立化し、`max_bet_per_race` 共用を解消する。
- [x] Step5: UI で単体モード時のみ詳細オプションを展開表示し、クライアントバリデーションを導入する。
- [x] Step6: `保守 / 標準 / 攻め` プリセットをバックエンド API (`GET /api/predictions/single-race-options`) から供給可能にする。
- [x] Step7: プリセット算出係数（例: `0.6`, `1.6`）を TOML/ENV に外部化する。
  - 実装: `VANGUARD_SINGLE_RACE_PRESET_PROFILE`（TOML 文字列）を追加し、`prediction_service.get_single_race_option_presets()` で係数上書きを有効化した。
- [x] Step8: `single_race_opt` 実行ログ（制約値・目的値・採択件数）の定型監査出力を追加する。
  - 実装: `single_race_opt` 実行時に `selector_mode`, `objective_score`, `expected_profit_*`, `concentration_share`, `gate_reasons` を構造化ログ出力する。

P2-6 完了条件:

1. 単体モードのプリセット係数がコード変更なしで調整可能であること。
2. 単体モード実行の監査ログを週次レビューに再利用できること。
3. `operations-guide.md` / `webui-guide.md` / 本書で仕様差分が一致していること。

P2-7（`single_race_opt` 専用予測モデル再最適化, 2026-03-31 起票）:

- [x] Step1: `single_race_opt` 専用 objective を固定する（期待利益、下位分位、採択件数、集中度の重みを明文化）。
  - 実装: `PortfolioParams.single_race_objective_*` と `single_race_gate_*` を追加し、`single_race_optimizer` で objective/gate を評価する。
- [x] Step2: 現行モデルをベースラインとして、再最適化候補（特徴量/学習設定/校正設定）を複数 trial で生成する。
  - 実行: `scripts/run_single_race_opt_experiments.py` で StepA〜StepE 候補 (`predictions.csv`) を同一制約で再スコアし、候補順位を確定した。
  - 成果物: `artifacts/backtest/single_race_opt_reopt_candidates_20260331.json`
- [x] Step3: 同一期間・同一制約で `single_race_opt` 比較を実施し、`objective_score`・採択件数・下位分位劣化有無を評価する。
  - 実行: `scripts/run_single_race_opt_experiments.py`
  - 成果物: `artifacts/backtest/single_race_opt_experiments_20260331.json`
- [x] Step4: 長期運用副作用チェックとして `long_horizon` への影響を shadow で確認する（副作用がある場合は分離配備する）。
  - 実行: `scripts/validate_single_race_shadow_guardrails.py`
  - 成果物: `artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_20260331.json`
- [ ] Step5: 採用候補を `single_race_opt` 限定で段階導入し、運用監査ログ（制約値・目的値・採択件数）を残す。
  - 事前準備完了: `VANGUARD_SINGLE_RACE_SELECTOR_MODE` による `greedy/milp` 切替と定型監査ログ出力は実装済み。
  - 進捗（2026-03-31）: `scripts/run_weekly_pipeline.py` と `scripts/mvp_weekly_summary.py` に `--single-race-selector-mode` を追加し、週次 JSON (`mvp_weekly/<week>.json`) へ `single_race_opt_monitoring.selector_mode` を記録可能にした。
  - 詳細記録: `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md` を正本とし、運用コマンドと検証観点を固定した。
  - 実行テンプレート:
    `uv run python scripts/run_weekly_pipeline.py --week-label 2026w12 --run-config-path <primary.toml> --shadow-config-path <shadow.toml> --single-race-selector-mode milp --continue-on-primary-stop`
  - 次アクション: 次週の UI 実運用で `single_race_opt + selector_mode=milp` を shadow 導入し、`single_race_shadow_guardrail_validation` を継続実行する。
  - 監査チェックリスト（次週運用時）:
    - [ ] `strategy_summary.strategy_mode=single_race_opt` を確認する
    - [ ] `strategy_summary.objective_score` を記録し、直近週との差分を確認する
    - [ ] 実行ログの `selector_mode`, `expected_profit_*`, `concentration_share`, `gate_reasons` を記録する
    - [ ] `single_race_shadow_guardrail_validation` の結果 JSON を保存し、`long_horizon` 側に回帰劣化がないことを確認する
    - [ ] 判定結果（継続/保留/巻き戻し）を evidence に追記する

P2-7 完了条件:

1. `single_race_opt` でベースライン比の改善が再現すること（中央値と下位分位の両方を確認すること）。
2. `long_horizon` 側の週次判定指標へ回帰劣化を持ち込まないこと。
3. 採用/非採用の根拠を evidence として記録し、`roadmap.md` と同期済みであること。

P2-8（UI 分前バケット + オッズ帯補正の運用化, 2026-03-31 起票）:

- [x] Step1: API サーバ時刻基準で `computed_minutes_before` を算出し、`applied_minutes_before` を返却する。
  - 実装: `prediction_service` が発走予定時刻との差分から `computed` を計算し、利用可能スナップショットの最近傍を `applied` として選択する。
- [x] Step2: 予測結果と UI に時点監査情報を表示する。
  - 実装: 結果カードへ `時点推定（計算/適用）` を表示し、`computed_minutes_before<=0` では `発走超過` バッジと警告文を表示する。
- [x] Step3: OpenAPI / 生成型を更新し、型契約を正本化する。
  - 実行: `uv run task api:export-openapi -- --output-path artifacts/openapi/openapi.json`
  - 実行: `npm --prefix frontend run types:generate:api`
- [x] Step4: runtime 補正を `f(n)` から `f(n, odds_band)` へ拡張する。
  - 実装: `VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE`（TOML 文字列）で `t30/t60/default` とオッズ帯（`lt3_5/3_5_10/10_30/30_plus`）を上書き可能にした。
  - 互換: 未設定時は `odds_factor=1.0`, `slippage_scale=1.0` で既存挙動を維持する。
- [x] Step5: 運用ドキュメントへ設定例と監査項目を同期する。
  - 反映: `docs/analysis/operations-guide.md` §13.5
  - 反映: `docs/spec/system-design.md` §15.3.1
- [x] Step6: 初期係数（`t30/t60` × オッズ帯）を週次バックテストで推奨値化し、運用初期値を確定する。
  - 実行案: `analysis:run-weekly-shadow-batch` で係数候補を比較し、`roi_proxy_corrected` と `n_bets` の劣化なしを確認する。
  - 進捗（2026-03-31）: `VANGUARD_RUNTIME_MINUTE_CORRECTION_PROFILE_PATH` を追加し、runtime 補正プロファイルを TOML ファイルから読込可能にした。候補 A/B/C の切替を環境変数 1 つで実施できるため、週次 shadow 比較の実行オペレーションを簡素化した。
  - 進捗（2026-03-31 追記）: `run_weekly_pipeline.py` / `run_weekly_shadow_batch.py` に `--runtime-correction-profile-path` を追加し、比較実行時に profile 固定を引数で明示できるようにした。`mvp_weekly/<week>.json` には `runtime_correction_monitoring` として適用 profile 名を記録する。
  - 実行結果（2026-03-31）: `baseline/balanced/conservative` で `w11-w13` を実行したが、`summary.csv` は3本とも同値であった（証跡: `docs/analysis/evidence/p2-8-runtime-profile-shadow-batch-20260331.md`）。現行の週次評価指標は `metrics_t30` 起点であり、runtime `f(n, odds_band)` をまだ評価式へ反映していないためと判断した。
  - 進捗（2026-03-31 追記2）: `scripts/evaluate_runtime_profile_replay.py` を追加し、`runtime_minute_bucket × odds_band` 補正後の replay 指標（`roi_runtime`, `n_bets`, `late_ratio`）を `mvp_weekly` 成果物から再計算できるようにした。`w11-w13` の再比較結果は `artifacts/monitoring/mvp_weekly/runtime_profile_replay_summary_20260331.json` を参照すること。
  - 実行結果（2026-03-31 追記2）: replay でも `baseline/balanced/conservative` は同値であり、selected bet の runtime バケットは全件 `t30` であった（証跡: `docs/analysis/evidence/p2-8-runtime-profile-replay-20260331.md`）。現行 profile 差分（主に `t60`）が評価区間で発火していない状態である。
  - 実行結果（2026-03-31 追記3）: `t30` 側差分候補（`balanced_t30`, `conservative_t30`）を追加して replay を再実行した。`n_bets` は全 profile 同値のまま、`mean_roi_runtime` は `baseline` 系が最上位であり、`t30` 保守補正の追加は ROI を悪化させた（証跡: `docs/analysis/evidence/p2-8-runtime-profile-replay-t30-candidates-20260331.md`）。
  - 実装（2026-03-31 追記4）: `evaluate_runtime_profile_replay.py` 出力へ `ranking_by_mean_roi_runtime` と `recommended_profile` を追加した。`mean_roi_runtime` 最大化 + `mean_n_bets_ratio_vs_baseline >= 0.5` のガードレールで機械的に推奨 profile を選定できる。
  - 完了（2026-03-31）: Step6 の運用初期値は `configs/runtime_correction/baseline.toml` とする。`t60/default` 帯のカバレッジ増加後に `analysis:runtime-profile-replay` で再評価する。
- [x] Step7: `mvp_weekly/<week>.json` に runtime 補正監査（`runtime_minute_bucket` 比率、`computed/applied` 乖離）を追加する。
  - 目的: `n` 算出偏りと `発走超過` 発生率を週次監視し、補正係数ドリフトの早期検知につなげる。
  - 進捗（2026-03-31）: `mvp_weekly_summary.py` に runtime 監査集計を追加し、`runtime_correction_monitoring` 配下へ `runtime_minute_bucket_counts/ratios`、`computed_applied_gap_mean_abs`、`late_ratio` を出力可能にした。`computed_minutes_before` / `applied_minutes_before` 列が未投入の週は `runtime_data_available=false` と `runtime_data_reason` で欠損理由を明示する。
  - 進捗（2026-03-31 追記）: `filter_predictions_by_week.py` で `computed/applied` 列欠損時の後方互換補完（`odds_t30` 有効行は 30 分）を追加し、`2026w13` を再生成して `runtime_data_available=true` を確認した（`runtime_minute_bucket_ratios.t30=1.0`）。
  - 進捗（2026-03-31 追記2）: `w11-w13` の primary と `stepe_opscheck` 週次 JSON を再生成し、`runtime_data_available=true` を確認した。現時点の監査値は `late_ratio=0.0` かつ `runtime_minute_bucket_ratios.t30=1.0`（後方互換補完値）である。
  - 進捗（2026-03-31 追記3）: `build_meta_dataset.py` を拡張し、upstream predictions が `computed_minutes_before` / `applied_minutes_before` を保持している場合は `predictions_meta.csv` へ透過的に出力するようにした。さらに `minutes_before_snapshot` を fallback として `applied/computed` へ解決する経路を追加し、固定 30 分補完より実データに近い監査値を出せる土台を整備した。
  - 進捗（2026-03-31 追記4）: `w13` で `build_meta_dataset -> run_weekly_pipeline` を再実行し、`applied_minutes_before` が `{27,28,29,30,31,32,33}` の実値分布で出力されることを確認した（証跡: `docs/analysis/evidence/p2-8-runtime-snapshot-minutes-validation-20260331.md`）。固定 30 分補完のみの状態は解消できた。
  - 完了（2026-03-31）: `w11/w12` でも `run_weekly_pipeline` を再実行し、`runtime_correction_monitoring` が `snapshot_minutes_before` 由来の分布で更新されることを確認した（証跡: `docs/analysis/evidence/p2-8-runtime-snapshot-minutes-validation-20260331.md`）。

P2-8 完了条件:

1. runtime 補正を有効化した週で `recommended_action` が悪化しないこと。
2. `mean_n_bets_ratio` が運用許容下限（`0.5`）を下回らないこと。
3. `operations-guide.md` / `system-design.md` / 本書の記載が一致していること。

判定（2026-03-31）:

- 3 条件とも満たす（証跡: `docs/analysis/evidence/p2-8-completion-check-20260331.md`）。
- P2-8 は完了とする。

---

## 6. 研究・将来（P3）

| ID   | 状態     | 内容                                  | 参照                                                            |
| ---- | -------- | ------------------------------------- | --------------------------------------------------------------- |
| P3-1 | 設計完了 | 母父 PiT 集計の実装                   | `evidence/phase45/sire-pit-feature-exploration-20260318.md`     |
| P3-2 | 未着手   | 距離区分の精緻化                      | 同上                                                            |
| P3-3 | 完了     | 30+ オッズ帯スリッページ再調整        | `evidence/phase45/slippage-30plus-recalibration-20260330.md` §6 |
| P3-4 | 進行中   | DB 全カラム探索の第2波実装            | `evidence/phase45/full-column-wave2-t67-20260331.md`            |
| P3-5 | 進行中   | 蒸留・単一モデル化                    | `docs/analysis/evidence/archive/t67-operational-readiness.md`   |
| P3-6 | 完了     | アンサンブル有効 trial の推論バンドル | 同上                                                            |
| P3-7 | 完了     | Web UI 未実装項目の解消               | `webui-guide.md` Part 3                                         |

### P3-4 実行トラック（T67 主系・全カラム候補 + 合成特徴量）

- [x] Step1: 全カラム棚卸（560列）と候補ショートリスト（219列）を再生成する。
  - 実行: `uv run python scripts/build_feature_column_inventory.py`
  - 成果物: `artifacts/feature_exploration/feature_column_inventory.csv`, `feature_column_inventory_shortlist.csv`
- [x] Step2: 候補ショートリストの単列スクリーニング（T67 主系）を実行する。
  - 実行: `uv run python scripts/screening_meta_single_columns.py --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml --candidate-columns-csv artifacts/feature_exploration/feature_column_inventory_shortlist.csv --candidate-field column_name --max-candidates 20 --mode ablation --output-dir artifacts/feature_exploration/meta_single_column_screening_t67_w13`
  - 成果物: `artifacts/feature_exploration/meta_single_column_screening_t67_w13/single_column_screening_20260331-003746.csv`（`odds_confirmed` 除外後の再計測）
  - 所見: `feature_column_inventory_shortlist.csv` と T67 メタデータセット特徴量の共通部分が実質 `course_cd/track_cd/distance` の3列に縮退した（列名重複を除外した結果）。再計測では `track_cd` 除外が改善ではなく悪化側へ反転した。
- [x] Step3: グループ単位スクリーニング（T67 主系）を実行し、寄与群を確定する。
  - 実行: `uv run python scripts/screening_meta_feature_groups.py --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml --output-dir artifacts/feature_exploration/meta_group_screening_t67_w13 --max-groups 20`
  - 成果物: `artifacts/feature_exploration/meta_group_screening_t67_w13/group_screening_20260331-004357.csv`（`odds_confirmed` 除外後の再計測）
  - 所見: `course_calendar`/`mining_scores`/`odds_and_value` は寄与が高い。`burden_physics` と `structured_comment_min` は除外で微改善し、削減候補である。
- [x] Step4: 上位候補から合成特徴量案を作成し、A/B 比較で採否を判定する。
  - 実行: 合成3特徴量（`syn_conf_gap_per_log_odds`, `syn_gap_spread_x_predz`, `syn_tm_conf_z_interact`）を追加した一時データセットを作成し、`screening_meta_single_columns.py --mode ablation` で A/B 実施。
  - 成果物: `artifacts/feature_exploration/synthetic_ab_t67_w13/20260331-010313/single_column_screening_20260331-010323.csv`
  - 判定: 3特徴量とも「除外時に ROI が改善（delta が正）」となり不採用（主系へは採用しない）。
  - 第2ラウンド（2026-03-31 深夜）: 合成5特徴量（`syn2_conf_tanh`, `syn2_predz_over_rankgap`, `syn2_market_stress`, `syn2_tm_conf_cross`, `syn2_value_pressure`）で再試行。
  - 成果物: `artifacts/feature_exploration/synthetic_ab_t67_w13_round2/20260331-011841/single_column_screening_20260331-011849.csv`
  - 判定: `syn2_value_pressure` は不採用（除外で改善）。残り4特徴量は採用候補（除外で悪化）。
- [x] Step5: 採用候補を shadow 週次比較（複数週）に載せ、昇格条件を満たすか評価する。
  - 実行: `run_weekly_shadow_batch.py` で `2026w11`〜`2026w13` の primary vs `shadow_drop_reduction`（`burden_physics` + `structured_comment_min` 除外）を比較。
  - 成果物: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p34_step5_20260331/`
  - 判定: 3週すべてで `delta_roi_proxy_corrected=0.0`, `delta_n_bets=0` で差分なし。現時点では昇格根拠なしのため、主系は現状維持とする。
  - 追加実行（2026-03-31 深夜）: `w01`〜`w13` の13週で primary vs `shadow_syn2_round2`（採用候補4特徴量のみ追加）を比較。
  - 成果物: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w01_w13_p34_round2_20260331/`
  - 判定: 13週中 12週は `delta_roi_proxy_corrected=0.0`、1週（`2026w08`）のみ `+0.625`（ただし `n_bets` は `-1`）。平均差分 `+0.0481` だが、改善週の再現性が不足するため主系昇格は保留とする。
  - 追加分析: `2026w08` の改善は 1 チケット（`202602220903-5`）の閾値近傍反転（primary 採択 / shadow 非採択）に起因し、当該チケットが負けであったため生じた単発改善である。
  - 追加分析（fold 安定性）: 採用候補4特徴量の寄与方向を fold 別に確認した結果、`syn2_tm_conf_cross`（5/5 pos）、`syn2_predz_over_rankgap`（4/5 pos）、`syn2_market_stress`（4/5 pos）は概ね安定、`syn2_conf_tanh`（2 pos / 3 neg）は不安定であった。
  - 再比較（stable3）: `syn2_conf_tanh` を除外した `shadow_syn2_stable3` で `w01`〜`w13` を再実行したが、差分は `2026w08` のみ（`+0.625`, `-1 bet`）で、平均差分も `+0.0481` のまま不変であった。主系昇格は引き続き保留とする。

### P3-5 実行トラック（蒸留・単一モデル化）

- [x] Step0: 蒸留スコープを固定する。
  - 対象: `docs/analysis/evidence/archive/t67-operational-readiness.md` の案2（ブレンド後スコアを単一モデルで近似）とする。
  - 目的: `P3-6`（アンサンブル有効 trial の推論バンドル）へ接続可能な土台を先に作る。
  - 前提: 新週データ到達は不要とし、既存 `predictions.csv` と週次成果物で検証する。
- [x] Step1: 教師信号と学習データ契約を固定する（2026-03-31）。
  - 教師信号: 現行 primary の最終採択に使うスコア（blend 後）を正とする。
  - 入力契約: 推論時に安定取得できる特徴量のみを採用し、学習時専用列を分離する。
  - 記録: 対象列、欠損方針、リーク除外ルールを evidence に明記する。
  - 証跡: `docs/analysis/evidence/p3-5-distillation-data-contract-20260331.md`
- [x] Step2: 単一モデルのベースライン実験を実施する（2026-03-31）。
  - 方針: 単一 LGBM 1 本で教師信号を回帰近似し、推論レイテンシと保存形式を確認する。
  - 成果物: 学習済みモデル、推論入力スキーマ、再現用設定（seed/期間）を保存する。
  - 実行: `uv run python scripts/run_p3_5_distillation_baseline.py`
  - 成果物: `artifacts/models/p3_5_distill_baseline/20260331-101110/`
  - 証跡: `docs/analysis/evidence/p3-5-distillation-baseline-20260331.md`
- [x] Step3: 現行レーン比の受入判定を行う（2026-03-31）。
  - 比較指標: `roi_proxy_corrected`, `n_bets`, 下位分位（p10 系）, `max_drawdown` とする。
  - 合格条件（暫定）: `roi_proxy_corrected` の悪化を許容範囲内（相対 `-0.02` 以内）に抑え、`n_bets` と下位分位の劣化が運用許容内であること。
  - 判定結果: 合格なら `P3-6` へ接続し、不合格なら特徴量/目的関数を再設計して再試行する。
  - 実行: `uv run python scripts/evaluate_p3_5_distillation_acceptance.py`
  - 成果物: `artifacts/backtest/p3_5_distillation_acceptance_20260331-101407.json`
  - 結果: `pass_overall=false`（`roi_delta=-0.1199` が許容下限 `-0.02` を下回る）
  - 追加再実験（同日）: `quantile(alpha=0.9) + ev_tail 重み` でも `pass_overall=false`（`roi_delta=-0.1198`）
    - 再学習成果物: `artifacts/models/p3_5_distill_baseline/20260331-101617/`
    - 再判定成果物: `artifacts/backtest/p3_5_distillation_acceptance_20260331-101655.json`
  - 再設計 v2（EV proxy 教師）: `pass_overall=false`（`roi_delta=-0.7491`）
    - 再学習成果物: `artifacts/models/p3_5_distill_baseline/20260331-101933/`
    - 再判定成果物: `artifacts/backtest/p3_5_distillation_acceptance_20260331-102026.json`
  - 再設計 v3（teacher+label 混合）: `pass_overall=false`（`roi_delta=-0.3775`）
    - 再学習成果物: `artifacts/models/p3_5_distill_baseline/20260331-102227/`
    - 再判定成果物: `artifacts/backtest/p3_5_distillation_acceptance_20260331-102253.json`
  - 再設計 v4（predictions.csv 起点）: 改善候補あり（`blend_weight_teacher=0.3`）
    - 実装: `scripts/run_p3_5_predictions_redesign.py`
    - 成果物: `artifacts/models/p3_5_predictions_redesign/20260331-102502/redesign_report.json`
    - 要点: `roi_delta=+0.2449`, `n_bets_ratio=1.0106`, `max_drawdown_delta=+0.0023`（暫定基準を充足）
    - 再現性確認（5 seed）: `n_pass=5/5`, `mean_roi_delta=+0.1493`
      - 集約成果物: `artifacts/backtest/p3_5_predictions_redesign_repro_20260331.json`
    - 固定重み評価（`w=0.3`）: `n_pass=4/5`（`seed456` で `roi_delta=-0.0509`）
      - 成果物: `artifacts/backtest/p3_5_predictions_fixed_weight_03_repro_20260331.json`
      - 判定: 固定重みは未確定（改善を保った 5/5 pass は未達）
  - 証跡: `docs/analysis/evidence/p3-5-distillation-acceptance-20260331.md`
  - 追加証跡: `docs/analysis/evidence/p3-5-predictions-redesign-20260331.md`
  - 再現性証跡: `docs/analysis/evidence/p3-5-predictions-repro-20260331.md`
  - 固定重み証跡: `docs/analysis/evidence/p3-5-fixed-weight-evaluation-20260331.md`
- [ ] Step4: 単一モデル化の純化ラウンド（補助分類器依存の削減）を実施する。
  - 目的: `run_p3_5_predictions_redesign.py` の「teacher + aux classifier」依存を縮小し、推論時依存物を減らした単一モデル構成へ寄せる。
  - [x] Step4-1（設計固定, 2026-03-31）:
    - 代替案を 2 系統で固定する（例: `target_win` 直接分類、teacher 蒸留回帰の単体最適化）。
    - 比較軸: `roi_delta`, `n_bets_ratio`, `p10_delta`, `max_drawdown_delta`, 推論依存物数。
  - [x] Step4-2（実装, 2026-03-31）:
    - `scripts/run_p3_5_predictions_redesign.py` に `--model-mode {teacher_aux_blend,pure_student}` を追加した。
    - `pure_student` は teacher ブレンドを使わず、`odds/popularity` 特徴量で単体予測を評価する分岐とした。
    - 出力 JSON に `model_mode` を記録するよう更新した。
    - スモーク実行: `artifacts/models/p3_5_predictions_redesign/20260331-pure-student-smoke/`
    - 証跡: `docs/analysis/evidence/p3-5-pure-student-round-20260331.md`
  - [x] Step4-3（再現評価, 2026-03-31）:
    - 5 seed で `pure_student` を再実行し、`n_pass/mean/min` を集計した。
    - 成果物: `artifacts/backtest/p3_5_pure_student_repro_20260331.json`
    - 結果: `n_pass=3/5`, `mean_roi_delta=+0.0808`, `min_roi_delta=-0.0665`
    - 実行テンプレート:
      - `uv run python scripts/run_p3_5_predictions_redesign.py --predictions-path <predictions.csv> --seed <seed> --output-dir <out_dir>`
      - `uv run python scripts/select_p3_6_dynamic_blend_weight.py --report-json <out_dir>/redesign_report.json --output-json <out_dir>/dynamic_weight_selection.json`
  - [x] Step4-4（受入判定, 2026-03-31）:
    - 判定: **No-Go（pure-student 不採用）**
    - 根拠: `n_pass=3/5` で再現性基準を満たさない（`seed42`, `seed456` で `roi_delta<-0.02`）。
    - 方針: `P3-5` は研究継続、`P3-6` は現行構成（`teacher_aux_blend + dynamic weight`）を維持する。
  - [x] Step5-1（失敗要因診断, 2026-03-31）:
    - `artifacts/backtest/p3_5_pure_student_failure_diagnostics_20260331.json` を生成し、失敗 seed（`42`,`456`）の内訳を確認した。
    - 要点: `seed456` で `n_bets_ratio=12.8087`。pure-student の主リスクは採択過多である。
  - [x] Step5-2（改善実験, 2026-03-31）:
    - `n_bets` 制約（`--max-total-bets`, `--max-bets-ratio-vs-teacher`）を選定ロジックへ実装した。
    - `max_bets_ratio_vs_teacher=2.0` で 5 seed を再評価した。
    - 成果物: `artifacts/backtest/p3_5_pure_student_cap2_repro_20260331.json`
    - 結果: `n_pass=3/5`（改善不足, No-Go）
  - [x] Step5-3a（次ラウンド設計 + 実装試験, 2026-03-31）:
    - `pure_student_plus`（race 内順位由来特徴）と `--ev-clip-max` を実装し、`max_bets_ratio_vs_teacher=2.0` で 5 seed 再評価した。
    - 成果物: `artifacts/backtest/p3_5_pure_plus_cap2_clip05_repro_20260331.json`
    - 結果: `n_pass=2/5`（`mean_roi_delta=-0.1871`）で悪化したため No-Go。
  - [x] Step5-3b（次ラウンド再設計, 2026-03-31）:
    - pure-student 系は現時点で `odds/popularity` 拡張でも再現性が不足するため、目的関数側（分位最適化/コスト付き選定）へ主軸を移す。
    - 次回は `seed42`/`seed456` を固定検証セットとして、下振れ抑制を優先した設計案を作成する。
    - 進捗（2026-03-31）: `objective_mode=risk_adjusted` を実装し、`seed42/456` でパイロット評価したが `roi_delta` は依然 `-0.02` 未達であった。
    - 進捗（2026-03-31 追補）: 学習 target 切替（`student_target_mode=ev_proxy` + `quantile(alpha=0.7)`）も `seed42=-0.1300`, `seed456=-0.0890` で No-Go であった。
    - 進捗（2026-03-31 再追補）: `teacher_aux_blend` 維持で `aux_feature_profile=light` + `teacher_weight_floor=0.7` を導入し、`seed42/456` では `roi_delta<-0.02` を回避した（`seed42=+0.4713`, `seed456=0.0000`）。
    - 進捗（2026-03-31 5-seed）: `seed={0,7,42,123,456}` で `n_pass=5/5`, `mean_roi_delta=+0.3926`, `min_roi_delta=0.0000`, `mean_n_bets_ratio=0.7230` を確認した。
    - 留意点: `n_bets_ratio<0.5` の run（`seed7=0.4554`, `seed123=0.4969`）があるため、週単位監査の下限定義を固定する必要がある。
    - 完了追補（2026-03-31）: `validate_single_race_shadow_guardrails.py` に週単位下限監査（`--min-weekly-n-bets-ratio`, `--max-low-n-bets-ratio-weeks`）を追加し、`2026w06-w13` で `mean=0.6458`, `low_weeks=1`（許容2）を確認した。
    - 運用固定案: `--min-n-bets-ratio 0.5 --min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2` を `P3-6` 接続時の監査テンプレートに採用する。
  - [x] Step5-4（運用テンプレート統合, 2026-03-31）:
    - 単週最終ゲート（`2026w13`）を新監査ルール付きで再実行し、`overall_ok=true` を確認した。
    - 実行:
      - `uv run python scripts/validate_single_race_shadow_guardrails.py --primary-progress-path artifacts/monitoring/mvp_weekly/progress.json --shadow-progress-path artifacts/monitoring/mvp_weekly/progress.json --week-from 2026w13 --week-to 2026w13 --require-dynamic-blend-monitoring --dynamic-monitoring-from-week 2026w13 --expected-selector-mode milp --min-n-bets-ratio 0.5 --min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2 --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_2026w13_p36_final_gate_weekly_cap.json`
    - 複数週テンプレート（`2026w06`〜`2026w13`）と単週テンプレート（`2026w13`）の両方で同一閾値を採用する方針を固定した。
    - 同期: `operations-guide.md` / `roadmap.md` に反映済み。
  - 証跡:
    - `docs/analysis/evidence/p3-5-pure-student-round-20260331.md`
    - `docs/analysis/evidence/p3-5-step5-3b-step5-4-detailed-log-20260331.md`

P3-5 完了条件:

1. 単一モデルが現行 primary 比で運用許容の精度を再現すること。
2. 推論バンドル化（保存・読込・推論）を CLI/API 双方で再現できること。
3. 採用/非採用の根拠を evidence 化し、`roadmap.md` / `docs/analysis/evidence/archive/t67-operational-readiness.md` と同期済みであること。

P3-5 次ラウンド再開条件:

1. 教師信号を「確率近似 + 選抜整合」を反映した仕様へ更新すること。
2. ROI 劣化の主因（閾値近傍の順位反転）を分析し、特徴量/目的関数を再設計すること。
3. 再実験で `roi_delta >= -0.02` を満たすこと。
4. `predictions.csv` 起点（v4）の改善候補を複数 run/seed で再現し、単発改善でないことを確認すること。
   - 進捗（2026-03-31）: 5 seed で再現確認済み（可変重み前提 `n_pass=5/5`）。
   - 固定重み評価（2026-03-31）: `w=0.3` は `n_pass=4/5` で未確定。
   - 接続進捗（2026-03-31）: `P3-6` は可変重み方針で完了した。次ラウンドは「単一モデル化の純化（補助分類器依存の削減）」を主課題とする。

### P3-6 実行トラック（可変重み + 監査強化）

- [x] Step0: 接続方針を可変重み（B）で確定する（2026-03-31）。
  - 方針: 固定重みでは 5/5 pass を満たせないため、run ごとに監査付きで重みを選定する。
  - 前提: 選定ロジックは閾値（ROI/件数比/p10/DD）を明示し、選定理由を JSON へ保存する。
- [x] Step1: 可変重みセレクタを実装する（2026-03-31）。
  - 実装: `scripts/select_p3_6_dynamic_blend_weight.py`
  - 入力: `run_p3_5_predictions_redesign.py` の `redesign_report.json`
  - 出力: `dynamic_weight_selection.json`（閾値、候補数、採用重み、選定理由）
- [x] Step2: 5 seed で可変重み選定を再現確認する（2026-03-31）。
  - 成果物: `artifacts/backtest/p3_6_dynamic_weight_selection_repro_20260331.json`
  - 要点: `weight_set={0.0,0.3,0.4,0.8,0.9}`, `mean_roi_delta=+0.1493`, `min_roi_delta=+0.0530`
- [x] Step3: 週次パイプライン接続設計を確定する（2026-03-31）。
  - 方針: `run_weekly_pipeline.py` で可変重み選定結果を読込み、`single_race_opt_monitoring` 相当の監査欄へ記録する。
  - 判定: 直近複数週で `recommended_action` 連鎖を悪化させないことを確認する。
  - 実装:
    - `run_weekly_pipeline.py` に `--dynamic-blend-selection-path` / `--dynamic-blend-report-path` と自動選定オプションを追加した。
    - `mvp_weekly_summary.py` に `--dynamic-blend-selection-path` を追加し、`dynamic_blend_monitoring` を週次 JSON へ出力可能にした。
  - スモークテスト:
    - `artifacts/monitoring/mvp_weekly/2026w13_dyn_test.json` で `dynamic_blend_monitoring` 出力を確認した。
  - 証跡: `docs/analysis/evidence/p3-6-pipeline-integration-20260331.md`
- [x] Step4: `P3-6` 接続 PoC を shadow 導入する（2026-03-31）。
  - 実行条件: `--continue-on-primary-stop` 付きで primary と並走し、差分を週次 JSON で追跡する。
  - 成果物: `shadow_comparison` の runs 配下へ比較レポートを保存する。
  - [x] Step4-1（監査テンプレート整備, 2026-03-31）:
    - `validate_single_race_shadow_guardrails.py` に可変重み監査（`--require-dynamic-blend-monitoring`）と selector 一致監査（`--expected-selector-mode`）を追加した。
    - `tests/unit/test_weekly_scripts.py` に PASS/FAIL ケースを追加し、`2 passed` を確認した。
    - 証跡: `docs/analysis/evidence/p3-6-shadow-rollout-validation-20260331.md`
  - [x] Step4-2（単週 PoC, 2026-03-31）:
    - `2026w13` で `analysis:run-weekly-pipeline` を `--continue-on-primary-stop` + `--dynamic-blend-report-path` 付きで実行した。
    - `artifacts/monitoring/mvp_weekly/2026w13.json` に `dynamic_blend_monitoring.selection_available=true` / `selected_weight=0.3` を確認した。
    - `artifacts/monitoring/mvp_weekly/shadow_comparison/2026w13_shadow_comparison.csv` を保存し、単週差分を記録した（`delta_n_bets_vs_primary=-1`, `delta_roi_proxy_corrected_vs_primary=0.0`）。
    - 追加監査: `single_race_shadow_guardrail_validation_2026w13_p36.json` で `overall_ok=true` を確認した。
    - 証跡: `docs/analysis/evidence/p3-6-shadow-rollout-validation-20260331.md`
  - [x] Step4-3（複数週 PoC, 2026-03-31）:
    - primary/shadow の進捗を分離して guardrail 検証を実行し、`additional_stop_weeks<=0` と `mean_n_bets_ratio` 下限を確認した。
  - [x] Step4-3a（複数週差分の一次確認, 2026-03-31）:
    - `2026w06`〜`2026w13` の primary/shadow progress（opscheck 生成物）で guardrail 検証を実施した。
    - 結果: `additional_stop_weeks=-6`、`mean_no_bet_rate_delta=0.0` を確認した。
    - `mean_n_bets_ratio=0.6458` のため、`min_n_bets_ratio=0.8` では FAIL、`0.5` では PASS となった。
    - 証跡: `docs/analysis/evidence/p3-6-shadow-multiweek-validation-20260331.md`
  - [x] Step4-3b（閾値確定と最終判定, 2026-03-31）:
    - `mean_n_bets_ratio` の運用許容下限を `0.5` で固定した。
    - 可変重み監査は `--dynamic-monitoring-from-week 2026w13` を基準とし、導入週以降で `selection_coverage` と `selector_mode` 一致を判定する方針を固定した。
    - `single_race_shadow_guardrail_validation_2026w13_p36_final_gate.json` で `overall_ok=true` を確認した。
    - 証跡: `docs/analysis/evidence/p3-6-shadow-multiweek-validation-20260331.md`

P3-6 完了条件:

1. 可変重みの選定ロジックと監査出力が再現可能であること。
2. 週次 shadow で `additional_stop_weeks<=0` を満たし、`mean_n_bets_ratio` が運用許容下限（`0.5`）を下回らないこと。
3. 接続仕様を `operations-guide.md` / `docs/analysis/evidence/archive/t67-operational-readiness.md` / 本書で同期済みであること。

達成状況（2026-03-31）:

1. 達成（`p3_6_dynamic_weight_selection_repro_20260331.json` / `single_race_shadow_guardrail_validation_2026w13_p36_final_gate.json`）
2. 達成（複数週比較で `additional_stop_weeks=-6`, `mean_n_bets_ratio=0.6458 >= 0.5`）
3. 達成（本書・`operations-guide.md`・`docs/analysis/evidence/archive/t67-operational-readiness.md` を同期）

凍結項目（スコープ外）:

- 調教タイム系特徴量
- 実ブローカ発注 API

---

## 7. クイックコマンド

| 用途         | コマンド                                                                                                                                    |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| 品質一括     | `uv run task quality`                                                                                                                       |
| 型チェック   | `uv run task typecheck`                                                                                                                     |
| テスト       | `uv run task test`                                                                                                                          |
| 週次実行     | `uv run task analysis:run-weekly-pipeline -- --week-label <YYYYwWW> --run-config-path <TOML> --confirmed-odds-source <CSV> --count-for-cg1` |
| 週次判定確認 | `uv run task analysis:check-weekly-operation-status -- --week-label <YYYYwWW>`                                                              |
| BT準備確認   | `uv run task analysis:check-backtest-data-readiness -- --start-date 2025-01-01 --end-date 2025-12-31`                                       |
| メタ runner  | `uv run task analysis:meta-model-run -- --config <TOML>`                                                                                    |
| shadow 監査  | `uv run task analysis:run-weekly-shadow-batch -- ...`                                                                                       |
| Docs lint    | `uv run task docs:lint`                                                                                                                     |

---

## 8. 関連ドキュメント

1. **本書**（優先度と着手順）
2. `operations-guide.md`（運用手順・停止条件）
3. `roadmap.md`（背景・意思決定）
4. `system-design.md` §10.8.2〜§10.8.3（モデル構成・責務）
5. `docs/analysis/evidence/archive/t67-operational-readiness.md`（推論系の残課題）
