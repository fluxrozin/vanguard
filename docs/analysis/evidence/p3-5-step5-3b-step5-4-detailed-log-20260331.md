# P3-5 Step5-3b〜Step5-4 詳細実施ログ（2026-03-31）

> 証跡区分: 研究トラック（P3-5）  
> 対象: `Step5-3b`（再設計）〜`Step5-4`（運用テンプレート統合）  
> 参照: `docs/analysis/evidence/p3-5-pure-student-round-20260331.md`
> `P3-6` 側参照: `docs/analysis/evidence/p3-6-shadow-multiweek-validation-20260331.md`

## 1. 背景と課題定義

1. `pure_student` 系は `Step4`〜`Step5-3a` の検証で再現性未達であった。
2. 特に失敗 seed（`42`,`456`）で `roi_delta<-0.02` が再発し、運用採用条件を満たせなかった。
3. 直近課題は以下の二点であった。
   - 下振れ抑制のための再設計（`Step5-3b`）
   - `P3-6` 側監査テンプレートへの接続（`Step5-4`）

## 2. 実装変更（時系列）

### 2.1 目的関数の拡張（risk-adjusted）

1. 変更ファイル:
   - `scripts/run_p3_5_predictions_redesign.py`
2. 追加引数:
   - `--objective-mode {roi,risk_adjusted}`
   - `--objective-overbet-lambda`
   - `--objective-overbet-target-ratio`
   - `--objective-dd-lambda`
3. 追加ロジック:
   - `_scenario_objective_score()`
   - `_select_best_scenario()`
4. 意図:
   - ROI 単目的から、過剰採択と DD 悪化を抑制する選定目的へ拡張すること。
5. テスト:
   - `tests/unit/test_p3_5_predictions_redesign.py` に過剰採択ペナルティの挙動テストを追加。

### 2.2 学習 target 切替（win_label / ev_proxy）

1. 変更ファイル:
   - `scripts/run_p3_5_predictions_redesign.py`
2. 追加引数:
   - `--student-target-mode {win_label,ev_proxy}`
   - `--student-regression-objective {regression,quantile}`
   - `--student-quantile-alpha`
   - `--train-ev-clip-max`
3. 追加ロジック:
   - `_build_student_target()`
   - `_ev_to_proba()`
4. 意図:
   - `ev_proxy` 直接学習による下振れ抑制可能性を検証すること。
5. テスト:
   - `ev_proxy` target 生成と `ev->proba` 逆変換のテストを追加。

### 2.3 依存削減の段階化（teacher_aux_blend 維持）

1. 変更ファイル:
   - `scripts/run_p3_5_predictions_redesign.py`
2. 追加引数:
   - `--aux-feature-profile {full,light}`
   - `--teacher-weight-floor`
3. 追加ロジック:
   - `teacher_aux_blend` で `light` プロファイル（`pred_proba`,`odds`,`popularity`）を選択可能化。
   - blend 探索時に `teacher_weight_floor` 未満候補を除外。
4. 意図:
   - pure 化を強行せず、運用安定を維持したまま依存物を段階的に削減すること。
5. テスト:
   - `light` プロファイルの列選択テスト。
   - 不正プロファイル時の例外テスト。

### 2.4 週単位 `n_bets` 監査の拡張

1. 変更ファイル:
   - `scripts/validate_single_race_shadow_guardrails.py`
2. 追加引数:
   - `--min-weekly-n-bets-ratio`
   - `--max-low-n-bets-ratio-weeks`
3. 追加出力:
   - `summary.min_n_bets_ratio`
   - `summary.low_n_bets_ratio_weeks`
4. 追加チェック:
   - `low_n_bets_ratio_weeks_within_limit`（許容週数運用）
   - 互換モードとして `min_n_bets_ratio_not_too_low`（許容週数未指定時）
5. テスト:
   - `tests/unit/test_weekly_scripts.py` に PASS/FAIL ケースを追加。

## 3. 実験・検証結果（時系列）

### 3.1 risk-adjusted 目的関数（失敗 seed 固定）

1. 条件:
   - `model_mode=pure_student`
   - `max_bets_ratio_vs_teacher=2.0`
   - `objective_mode=risk_adjusted`
2. 結果:
   - `seed42`: `roi_delta=-0.0282`
   - `seed456`: `roi_delta=-0.0421`
3. 判定:
   - **No-Go**

### 3.2 `ev_proxy + quantile`（失敗 seed 固定）

1. 条件:
   - `student_target_mode=ev_proxy`
   - `student_regression_objective=quantile`
   - `student_quantile_alpha=0.7`
   - `train_ev_clip_max=0.5`
2. 結果:
   - `seed42`: `roi_delta=-0.1300`
   - `seed456`: `roi_delta=-0.0890`
3. 判定:
   - **No-Go（悪化）**

### 3.3 段階依存削減（2 seed パイロット）

1. 条件:
   - `model_mode=teacher_aux_blend`
   - `aux_feature_profile=light`
   - `teacher_weight_floor=0.7`
2. 結果:
   - `seed42`: `roi_delta=+0.4713`, `n_bets_ratio=0.5652`
   - `seed456`: `roi_delta=0.0000`, `n_bets_ratio=1.0000`
3. 判定:
   - **Go 候補**

### 3.4 段階依存削減（5 seed 再現）

1. 成果物:
   - `artifacts/backtest/p3_5_teacher_light_floor07_repro_20260331.json`
2. 結果:
   - `n_pass=5/5`
   - `mean_roi_delta=+0.3926`
   - `min_roi_delta=0.0000`
   - `mean_n_bets_ratio=0.7230`
3. 留意:
   - `n_bets_ratio<0.5` の run が 2 件（`seed7`,`seed123`）
4. 判定:
   - **条件付き Go**

### 3.5 週単位 `n_bets` 監査接続

1. 複数週検証:
   - 対象: `2026w06`〜`2026w13`
   - 結果: `mean_n_bets_ratio=0.6458`, `low_n_bets_ratio_weeks=1`, `overall_ok=true`
2. 単週最終ゲート:
   - 対象: `2026w13`
   - 結果: `overall_ok=true`
3. 固定閾値:
   - `--min-n-bets-ratio 0.5`
   - `--min-weekly-n-bets-ratio 0.5`
   - `--max-low-n-bets-ratio-weeks 2`

## 4. 変更ファイル一覧

1. 実装:
   - `scripts/run_p3_5_predictions_redesign.py`
   - `scripts/validate_single_race_shadow_guardrails.py`
2. テスト:
   - `tests/unit/test_p3_5_predictions_redesign.py`
   - `tests/unit/test_weekly_scripts.py`
3. ドキュメント:
   - `docs/analysis/evidence/p3-5-pure-student-round-20260331.md`
   - `docs/analysis/evidence/p3-6-shadow-multiweek-validation-20260331.md`
   - `docs/analysis/operations-guide.md`
   - `docs/analysis/next-actions.md`
   - `docs/analysis/roadmap.md`

## 5. 品質確認

1. Python 実装/テスト:
   - `uv run ruff check ...`
   - `uv run ruff format --check ...`
   - `uv run pytest ...`
2. ドキュメント:
   - `uv run task docs:lint`
   - `uv run task docs:format:check`
3. すべて通過済みである。

## 6. 現時点の結論

1. pure-student 単独改善路線は `Step5-3b` までで有効解を得られなかった。
2. `teacher_aux_blend` 維持の段階依存削減は、`roi_delta` 下振れ回避と再現性（5/5）を満たした。
3. `n_bets` 監査は「平均 + 週単位低下週数」の二軸へ拡張し、`P3-6` 運用テンプレートへ統合済みである。
