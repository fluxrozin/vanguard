# P3-5 Step4 単一モデル純化ラウンド（2026-03-31）

> 証跡区分: 研究トラック（P3-5 Step4）  
> 参照: `docs/analysis/next-actions.md`（P3-5 Step4）
> 詳細実施ログ: `docs/analysis/evidence/p3-5-step5-3b-step5-4-detailed-log-20260331.md`

## 1. 目的

`P3-5` の次ラウンドとして、teacher ブレンド依存を減らした pure-student 構成を評価し、  
推論依存物を縮小しつつ運用性能を維持できるかを確認する。

## 2. 比較対象

1. 現行候補（基準）:
   - `teacher_aux_blend`（teacher + aux classifier + 可変重み）
2. 追加候補（評価対象）:
   - `pure_student`（teacher ブレンドなし）

## 3. 判定指標

1. `roi_delta`
2. `n_bets_ratio`
3. `p10_delta`
4. `max_drawdown_delta`
5. 推論依存物数（モデル数・JSON 数）

## 4. 実行テンプレート

1. 再設計実行:
   - `uv run python scripts/run_p3_5_predictions_redesign.py --predictions-path <predictions.csv> --seed <seed> --output-dir <out_dir>`
2. 可変重み選定:
   - `uv run python scripts/select_p3_6_dynamic_blend_weight.py --report-json <out_dir>/redesign_report.json --output-json <out_dir>/dynamic_weight_selection.json`
3. seed 集約:
   - `n_pass`, `mean_roi_delta`, `min_roi_delta`, `mean_n_bets_ratio` を集計する

## 5. 実装差分（Step4-2）

1. `scripts/run_p3_5_predictions_redesign.py`
   - `--model-mode {teacher_aux_blend,pure_student}` を追加した。
   - `model_mode` ごとに特徴量を切替えるようにした。
     - `teacher_aux_blend`: `pred_proba` 系 + 市場特徴
     - `pure_student`: `odds`, `popularity`
   - `redesign_report.json` に `model_mode` を追加した。
2. テスト
   - `tests/unit/test_p3_5_predictions_redesign.py` を追加し、`_feature_columns_for_mode()` の分岐を検証した。
3. スモーク実行
   - 実行:
     - `uv run python scripts/run_p3_5_predictions_redesign.py --model-mode pure_student --seed 42 --output-dir artifacts/models/p3_5_predictions_redesign/20260331-pure-student-smoke`
   - 出力:
     - `artifacts/models/p3_5_predictions_redesign/20260331-pure-student-smoke/redesign_report.json`
   - 要点:
     - `model_mode=pure_student`
     - `roi_delta=-0.06996`
     - `n_bets_ratio=1.7035`
     - 初回スモークでは ROI が基準を下回るため、Step4-3 の seed 再現評価で追加検証が必要である。

## 6. 再現評価（Step4-3）

1. 実行対象:
   - `seed={0,7,42,123,456}` の 5 run
2. 集約成果物:
   - `artifacts/backtest/p3_5_pure_student_repro_20260331.json`
3. 集約結果:
   - `n_runs=5`
   - `n_pass=3`（`pass_rate=0.6`）
   - `mean_roi_delta=+0.0808`
   - `min_roi_delta=-0.0665`
   - `mean_n_bets_ratio=4.1259`
4. 解釈:
   - 改善 run は存在するが、`roi_delta` の下振れ（`seed42`, `seed456`）が基準を下回るため、再現性は未達である。

## 7. Go/No-Go 判定（Step4-4）

1. 判定: **No-Go（pure_student 不採用）**
2. 理由:
   - `n_pass=3/5` で、可変重み基準の再現性（5/5 pass）を満たさない。
   - 下振れ run で `roi_delta < -0.02` が発生する。
3. 方針:
   - `P3-6` は現行の `teacher_aux_blend + dynamic weight` を維持する。
   - `P3-5` は研究継続とし、pure-student は次ラウンドで特徴量/目的関数を再設計する。

## 8. 失敗 seed 診断（Step5-1）

1. 成果物:
   - `artifacts/backtest/p3_5_pure_student_failure_diagnostics_20260331.json`
2. 失敗 seed:
   - `seed42`, `seed456`
3. 観測:
   - 両 seed とも `roi_delta < -0.02` で不合格となった。
   - `seed456` は `n_bets_ratio=12.8087` で過剰採択が顕著である。
   - odds 帯別でも `pure_student` は採択数が大きく増え、利益は改善せず DD も悪化側である。
4. 示唆:
   - pure-student の主要リスクは「閾値近傍の誤検知」より「採択過多」である。
   - 次ラウンドでは `n_bets` 制約を組み込んだ選定目的（件数上限制約付き最適化）を優先する。

## 9. 改善実験（Step5-2: 件数上限制約）

1. 実装:
   - `run_p3_5_predictions_redesign.py` に以下を追加した。
     - `--max-total-bets`
     - `--max-bets-ratio-vs-teacher`
   - 評価時に `max_total_bets` を超える採択は `ev_adj` 上位順で打ち切る方式を導入した。
2. 実験設定:
   - `model_mode=pure_student`
   - `max_bets_ratio_vs_teacher=2.0`
   - 5 seed（`0,7,42,123,456`）
3. 集約成果物:
   - `artifacts/backtest/p3_5_pure_student_cap2_repro_20260331.json`
4. 結果:
   - `n_pass=3/5`（改善なし）
   - `mean_roi_delta=+0.0833`
   - `min_roi_delta=-0.0421`（`seed456` は改善したが `-0.02` 基準未達）
   - `mean_n_bets_ratio=1.8867`（過剰採択は緩和したが、再現性基準には未到達）
5. 判定:
   - **No-Go（改善不足）**
   - 件数上限制約のみでは pass 率を `3/5 -> 5/5` へ改善できなかった。

## 10. 次ラウンド実験（Step5-3a: 特徴量拡張 + EV クリップ）

1. 実装:
   - `run_p3_5_predictions_redesign.py` に `model_mode=pure_student_plus` を追加した。
   - 追加特徴量:
     - `log_odds`
     - `odds_rank_in_race`
     - `odds_pct_in_race`
     - `odds_z_in_race`
     - `popularity_z_in_race`
     - `inv_popularity`
   - `--ev-clip-max` を追加し、評価時の `ev_adj` 上限を制御できるようにした。
2. 実験設定:
   - `model_mode=pure_student_plus`
   - `max_bets_ratio_vs_teacher=2.0`
   - `ev_clip_max=0.5`
   - 5 seed（`0,7,42,123,456`）
3. 集約成果物:
   - `artifacts/backtest/p3_5_pure_plus_cap2_clip05_repro_20260331.json`
4. 結果:
   - `n_pass=2/5`（悪化）
   - `mean_roi_delta=-0.1871`
   - `min_roi_delta=-0.5864`
   - `mean_n_bets_ratio=1.8529`
5. 判定:
   - **No-Go（悪化）**
   - race内順位特徴 + EV クリップの組み合わせは、現行 pure-student より再現性が低い。

## 11. 目的関数側パイロット（Step5-3b: risk-adjusted objective）

1. 実装:
   - `run_p3_5_predictions_redesign.py` に `objective_mode` を追加した。
   - 引数:
     - `--objective-mode {roi,risk_adjusted}`
     - `--objective-overbet-lambda`
     - `--objective-overbet-target-ratio`
     - `--objective-dd-lambda`
2. 評価:
   - 下振れ seed（`42`,`456`）でパイロット実行した。
   - 条件: `model_mode=pure_student`, `max_bets_ratio_vs_teacher=2.0`, `objective_mode=risk_adjusted`
3. 結果:
   - `seed42`: `roi_delta=-0.0282`（未達）
   - `seed456`: `roi_delta=-0.0421`（未達）
4. 解釈:
   - 失敗 seed の下振れは、目的関数ペナルティ追加だけでは解消できなかった。
   - 次手は「学習対象（target）またはモデル族」を切替える必要がある。

### 11.1 学習 target 切替パイロット（ev_proxy + quantile）

1. 実装:
   - `run_p3_5_predictions_redesign.py` に以下を追加した。
     - `--student-target-mode {win_label,ev_proxy}`
     - `--student-regression-objective {regression,quantile}`
     - `--student-quantile-alpha`
     - `--train-ev-clip-max`
   - `ev_proxy` 学習時は `target = target_win * odds - 1` を回帰し、推論時は `proba=(ev+1)/odds` で確率へ逆変換する方式とした。
2. 評価:
   - 下振れ seed（`42`,`456`）でパイロット実行した。
   - 条件:
     - `model_mode=pure_student`
     - `student_target_mode=ev_proxy`
     - `student_regression_objective=quantile`
     - `student_quantile_alpha=0.7`
     - `train_ev_clip_max=0.5`
     - `max_bets_ratio_vs_teacher=2.0`
     - `objective_mode=risk_adjusted`
3. 結果:
   - `seed42`: `roi_delta=-0.1300`, `n_bets_ratio=1.1815`
   - `seed456`: `roi_delta=-0.0890`, `n_bets_ratio=2.0000`
4. 判定:
   - **No-Go（悪化）**
   - 学習 target を EV に切替えても、失敗 seed の下振れ抑制は達成できなかった。
5. 成果物:
   - `artifacts/models/p3_5_predictions_redesign/pure_student_evq_seed42_20260331/`
   - `artifacts/models/p3_5_predictions_redesign/pure_student_evq_seed456_20260331/`

### 11.2 依存削減の段階化パイロット（teacher_aux_blend 維持）

1. 実装:
   - `run_p3_5_predictions_redesign.py` に以下を追加した。
     - `--aux-feature-profile {full,light}`
     - `--teacher-weight-floor`
   - 目的は pure 化ではなく、`teacher_aux_blend` を維持しつつ補助分類器依存を段階的に下げることである。
   - `light` では補助分類器入力を `pred_proba`, `odds`, `popularity` の 3 列に限定した。
   - `teacher_weight_floor` により blend 探索の teacher 比率下限を強制した。
2. 評価:
   - 下振れ seed（`42`,`456`）でパイロット実行した。
   - 条件:
     - `model_mode=teacher_aux_blend`
     - `aux_feature_profile=light`
     - `teacher_weight_floor=0.7`
     - `objective_mode=roi`
3. 結果:
   - `seed42`:
     - `best_blend_weight=0.8`
     - `roi_delta=+0.4713`
     - `n_bets_ratio=0.5652`
   - `seed456`:
     - `best_blend_weight=1.0`
     - `roi_delta=0.0000`
     - `n_bets_ratio=1.0000`
4. 解釈:
   - pure-student 系と異なり、失敗 seed で `roi_delta<-0.02` は回避できた。
   - ただし `seed42` は `n_bets_ratio=0.5652` まで低下するため、`P3-6` 監査下限（`>=0.5`）との整合確認が必要である。
5. 成果物:
   - `artifacts/models/p3_5_predictions_redesign/teacher_light_floor07_seed42_20260331/`
   - `artifacts/models/p3_5_predictions_redesign/teacher_light_floor07_seed456_20260331/`

### 11.3 5-seed 再現評価（teacher_aux_blend + light + floor=0.7）

1. 実験設定:
   - `seed={0,7,42,123,456}`
   - `model_mode=teacher_aux_blend`
   - `aux_feature_profile=light`
   - `teacher_weight_floor=0.7`
   - `objective_mode=roi`
2. 集約成果物:
   - `artifacts/backtest/p3_5_teacher_light_floor07_repro_20260331.json`
3. 集約結果:
   - `n_runs=5`
   - `n_pass=5/5`
   - `mean_roi_delta=+0.3926`
   - `min_roi_delta=0.0000`
   - `mean_n_bets_ratio=0.7230`
4. 補足:
   - `n_bets_ratio` は `seed7=0.4554`, `seed123=0.4969` と `0.5` を下回る run がある。
   - 一方で `roi_delta` は全 run で `-0.02` を下回らず、pure-student 系の下振れは回避できた。
5. 暫定判定:
   - **Go 候補（条件付き）**
   - 条件は `n_bets` 監査閾値の扱い（平均判定か、週単位下限か）を運用側で固定することである。

### 11.4 `P3-6` 監査接続（週単位 n_bets 下限ルール）

1. 実装:
   - `validate_single_race_shadow_guardrails.py` に以下を追加した。
     - `--min-weekly-n-bets-ratio`
     - `--max-low-n-bets-ratio-weeks`
   - 目的は `mean_n_bets_ratio` だけでは見えない「局所週の過小化」を監査で検出することである。
2. 実データ検証:
   - 対象: `2026w06`〜`2026w13`
   - 入力:
     - primary: `artifacts/monitoring/mvp_weekly/primary_opscheck/progress_primary_opscheck.json`
     - shadow: `artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json`
   - 実行:
     - `uv run python scripts/validate_single_race_shadow_guardrails.py --primary-progress-path artifacts/monitoring/mvp_weekly/primary_opscheck/progress_primary_opscheck.json --shadow-progress-path artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json --week-from 2026w06 --week-to 2026w13 --min-n-bets-ratio 0.5 --min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2 --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_2026w06_w13_p36_weekly_cap.json`
3. 結果:
   - `overall_ok=true`
   - `mean_n_bets_ratio=0.6458`
   - `min_n_bets_ratio=0.0`
   - `low_n_bets_ratio_weeks=1`（許容 2 週以内）
4. 判定:
   - **Go（監査ルール接続可）**
   - `mean` と `週単位低下週数` の二軸で監査することで、段階的依存削減構成を `P3-6` 監査に接続できる。

### 11.5 運用テンプレート統合（Step5-4）

1. 単週最終ゲートを、新監査ルール込みで再実行した。
   - 実行:
     - `uv run python scripts/validate_single_race_shadow_guardrails.py --primary-progress-path artifacts/monitoring/mvp_weekly/progress.json --shadow-progress-path artifacts/monitoring/mvp_weekly/progress.json --week-from 2026w13 --week-to 2026w13 --require-dynamic-blend-monitoring --dynamic-monitoring-from-week 2026w13 --expected-selector-mode milp --min-n-bets-ratio 0.5 --min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2 --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_2026w13_p36_final_gate_weekly_cap.json`
2. 結果:
   - `overall_ok=true`
3. 確定事項:
   - 単週/複数週テンプレートともに以下閾値を共通採用とする。
     - `min_n_bets_ratio=0.5`
     - `min_weekly_n_bets_ratio=0.5`
     - `max_low_n_bets_ratio_weeks=2`
4. 同期先:
   - `docs/analysis/operations-guide.md`
   - `docs/analysis/next-actions.md`
   - `docs/analysis/roadmap.md`

## 12. Go/No-Go 基準（暫定）

1. `teacher_aux_blend` 比で `roi_delta` が運用許容内であること。
2. `n_bets_ratio` が運用許容下限を下回らないこと。
3. `additional_stop_weeks` を悪化させないこと。
4. 依存物削減の効果（運用簡素化）が明確であること。

## 13. 運用メモ

未達時は `P3-6` の現行構成（可変重み + 監査強化）を維持し、  
`P3-5` を研究トラックとして継続すること。
