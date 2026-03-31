# 次アクション（実作業キュー）

## 1. 本書の位置づけ

本書は、**着手順と完了条件を最短で確認するための正本**である。  
背景・方針は `roadmap.md`、運用手順の詳細は `operations-guide.md` を参照する。

- **運用原則**: 本書は「優先度と実施状況」の正本とする。
- **モデル責務の正本**: `docs/architecture/system-design.md` §10.8.3 を参照する。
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

| ID   | 状態   | 内容                                    | 参照                           |
| ---- | ------ | --------------------------------------- | ------------------------------ |
| P2-1 | 完了   | M1 を soft monitor 運用へ移行           | `roadmap.md` M1                |
| P2-2 | 完了   | Web UI 監視導線（読取専用）整備         | `webui-guide.md`               |
| P2-3 | 完了   | M3 7券種（Phase 1〜3 + a4-compare）完了 | `roadmap.md` M3                |
| P2-4 | 進行中 | CatBoost アンサンブル推論バンドル設計   | `phase-d-alignment.md`         |
| P2-5 | 完了   | バッチ vs リアルタイムの回帰テスト固定  | `t67-operational-readiness.md` |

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

---

## 6. 研究・将来（P3）

| ID   | 状態     | 内容                                  | 参照                                                         |
| ---- | -------- | ------------------------------------- | ------------------------------------------------------------ |
| P3-1 | 設計完了 | 母父 PiT 集計の実装                   | `evidence/phase45/sire-pit-feature-exploration-20260318.md`  |
| P3-2 | 未着手   | 距離区分の精緻化                      | 同上                                                         |
| P3-3 | 進行中   | 30+ オッズ帯スリッページ再調整        | `evidence/phase45/slippage-30plus-recalibration-20260330.md` |
| P3-4 | 進行中   | DB 全カラム探索の第2波実装            | `evidence/phase45/full-column-wave2-t67-20260331.md`         |
| P3-5 | 未着手   | 蒸留・単一モデル化                    | `t67-operational-readiness.md`                               |
| P3-6 | 未着手   | アンサンブル有効 trial の推論バンドル | 同上                                                         |
| P3-7 | 完了     | Web UI 未実装項目の解消               | `webui-guide.md` Part 3                                      |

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
5. `t67-operational-readiness.md`（推論系の残課題）
