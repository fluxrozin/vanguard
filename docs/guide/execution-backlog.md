# 実行バックログ（統合版）

## 今週の優先タスク

本書は実行順と完了条件の正本とする。背景方針は `docs/guide/strategy-and-roadmap.md`、運用手順の詳細は `docs/guide/operations-guide.md` を参照すること。

- 最優先は「新週到達後の週次再実行」と「`recommended_action`/`rollback_reason` の確認」である
- 週次運用は `recommended_action != stop` の連続確認を必須とする
- 変更後は `uv run task quality` を実行すること

### P0-A 新週到達後トラック（最優先）

- [ ] `confirmed_odds` / `meta_dataset` の対象週到達を確認する
- [ ] `analysis:run-weekly-pipeline` を実行する
- [ ] `mvp_weekly/<week>.json` の `recommended_action` / `rollback_reason` を確認する
- [ ] `race_decision.csv` と券種別 no-bet 理由の分布を確認する

### P0-B 新週待機中トラック（先行着手）

- [ ] `operations-guide` と本書の整合を確認する
- [ ] `rollback_*_streak` の状態推移を記録する
- [ ] 次週実行テンプレート（`week-label`, `run-config-path`, `shadow-config-path`）を更新する
- [ ] `check-weekly-operation-status` の実行結果を保存する

## 実行コマンド

| 用途                         | コマンド                                                                                                                                                                                                                                                                                             |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 品質一括                     | `uv run task quality`                                                                                                                                                                                                                                                                                |
| 型チェック                   | `uv run task typecheck`                                                                                                                                                                                                                                                                              |
| テスト                       | `uv run task test`                                                                                                                                                                                                                                                                                   |
| 週次実行（primary + shadow） | `uv run task analysis:run-weekly-pipeline -- --week-label "<YYYYwWW>" --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" --count-for-cg1` |
| 週次判定確認                 | `uv run task analysis:check-weekly-operation-status -- --week-label "<YYYYwWW>"`                                                                                                                                                                                                                     |
| 多週 shadow 監査             | `uv run task analysis:run-weekly-shadow-batch -- ...`                                                                                                                                                                                                                                                |
| メタ再学習                   | `uv run task analysis:meta-model-run -- --config <TOML>`                                                                                                                                                                                                                                             |

### 詳細実験コマンド索引（archive 完全転記）

運用正本の可読性を保ちながら、archive 由来の再現コマンド識別子を欠落なく保持するための索引である。

```bash
# 週次・監査
uv run task analysis:check-backtest-data-readiness -- --config <TOML>
uv run task analysis:build-shadow-weekly-comparison-report -- --week-from <YYYYwWW> --week-to <YYYYwWW>
uv run task analysis:mvp-weekly-summary -- --week-label <YYYYwWW>
uv run task analysis:validate-single-race-shadow-guardrails -- --week-from <YYYYwWW> --week-to <YYYYwWW>
uv run task analysis:single-race-opt-experiments -- --config <TOML>
uv run python scripts/check_weekly_operation_status.py --week-label <YYYYwWW>
uv run python scripts/run_weekly_pipeline.py --week-label <YYYYwWW> --run-config-path <primary.toml> --shadow-config-path <shadow.toml>

# P2-4 / P3-4 探索
uv run python scripts/screening_meta_single_columns.py --config <TOML> --candidate-columns-csv <csv> --candidate-field column_name --output-dir <out_dir>
uv run python scripts/screening_meta_feature_groups.py --config <TOML> --output-dir <out_dir>
uv run python scripts/build_feature_selection_decision_table.py --input-dir <out_dir> --output-path <table.csv>

# P3-5 / P3-6 蒸留・可変重み
uv run python scripts/run_p3_5_distillation_baseline.py
uv run python scripts/evaluate_p3_5_distillation_acceptance.py
uv run python scripts/run_p3_5_predictions_redesign.py --predictions-path <predictions.csv> --seed <seed> --output-dir <out_dir>
uv run python scripts/select_p3_6_dynamic_blend_weight.py --report-json <report.json> --output-json <dynamic_weight_selection.json>
uv run python scripts/validate_single_race_shadow_guardrails.py --primary-progress-path <primary_progress.json> --shadow-progress-path <shadow_progress.json> --output-json <validation.json>
uv run python scripts/run_single_race_opt_experiments.py --config <TOML>

# 最適化・分析補助
uv run task analysis:run-m3-flow -- --jobs 4 --trials 30
uv run python scripts/run_m3_calibration_optimization.py --config <TOML>
uv run python scripts/analyze_slippage.py --predictions <predictions.csv> --output-dir <out_dir>
uv run python scripts/evaluate_runtime_profile_replay.py --config <profile.toml> --week-from <YYYYwWW> --week-to <YYYYwWW>
uv run task analysis:check-rolling -- --config <TOML> --predictions <predictions.csv> --window-weeks 8 --strict
uv run python scripts/run_seed_robustness.py --config <TOML>
```

## 完了条件

### P0（新週到達後）

1. `weekly_summary` と `progress.json` が対象週で更新されること
2. `traceability.data_range` が対象週を指し、`monitoring_status=ok` を維持すること
3. `recommended_action` が `continue` または `shrink` であること（`stop` でないこと）
4. `rollback_reason` が `*_streak` の stop 系へ再遷移していないこと

### P1（週次・監査）

1. 週次実行、shadow 比較、メタ再学習、合議確認の 4 作業を完了すること
2. `mvp_weekly/<week>.json`、`shadow_comparison/summary.md`、`run_meta.json` が更新されること
3. 監査結果で NG がある場合は理由を記録し、次週の継続条件を明記すること

#### P1 固定実行順

| ID   | 作業             | 完了判定                            |
| ---- | ---------------- | ----------------------------------- |
| P1-1 | 週次パイプライン | `mvp_weekly/<week>.json` 更新       |
| P1-2 | 多週 shadow 監査 | `shadow_comparison/summary.md` 更新 |
| P1-3 | メタ再学習       | 新しい `run_meta.json` 生成         |
| P1-4 | 閾値/合議確認    | 集約比較の判定列更新                |

## 残課題

### P2（運用強化）

- `P2-4`: CatBoost アンサンブル推論バンドル設計（進行中）
- `P2-6`: `single_race_opt` 運用仕上げ（進行中）
- `P2-7`: `single_race_opt` 専用予測モデル再最適化（進行中）
- `P2-8`: UI 分前バケット + オッズ帯補正の運用化（完了）

#### P2 再開条件（共通）

1. `rollback_*_streak` が stop 条件へ再遷移していないこと
2. `recommended_action != stop` の連続週を確認できること

### P3（研究）

- `P3-3`: 30+ オッズ帯スリッページ再調整（進行中）
- `P3-4`: 全カラム探索 第2波（進行中）
- `P3-5`: 蒸留・単一モデル化（進行中）
- `P3-6`: 可変重み + 監査強化（完了）

#### P3 重点監視

- `P3-5` は pure-student 系を No-Go とし、`teacher_aux_blend + dynamic weight` を維持する
- `P3-6` は `mean_n_bets_ratio >= 0.5` と `additional_stop_weeks <= 0` を監査基準とする

## 現在地サマリ（2026-03-30 時点）

- 第1段（Stage1）は本番反映・推論バンドル化・整合テストを完了済みである
- 第2段（メタ）は `rollback_*_streak` 2段階化後、`shrink` 運用で継続監視中である
- 券種別校正（7券種）は Phase 1〜3 と a4-compare を完了し、本番設定反映済みである
- M1 は hard gate を撤回し、soft monitor 運用へ移行済みである

## 詳細実施ログ（転記統合）

### P2-4 CatBoost アンサンブル推論バンドル設計

- StepA（ranking-only）で基準線を固定し、`best_roi=1.381`, `best_n_bets=170` を確認した
- StepB（`ensemble_mode=blend`）は `best_n_bets=90` となり件数不足で不採用とした
- StepC（`ensemble_mode=independent`）は StepA 同等で、件数低下の主因が `blend` 方式であることを切り分けた
- StepD で重み感度を評価し、`w=0.9` は PASS だが ROI 低下のため昇格保留とした
- StepE で `w=0.98` を有望候補として確認し、`2026w06`〜`2026w13` 比較で `decision=候補(維持可)` を確認した
- StepE 最終ゲートでは `recommended_action` の `stop` 再遷移が 0 週、`check-weekly-operation-status` は 8 週中 6 週 PASS を確認した

### P2-6 `single_race_opt` 運用仕上げ

- `single_race_overrides` 導入、単体モード専用最適化器、予算上限分離、UI 展開制御を実装済みである
- プリセット供給 API と係数外部化（`VANGUARD_SINGLE_RACE_PRESET_PROFILE`）を実装済みである
- 監査ログ（`selector_mode`, `objective_score`, `gate_reasons` ほか）を定型出力化済みである

### P2-7 `single_race_opt` 専用予測モデル再最適化

- 候補生成・比較・shadow ガードレール検証を完了し、Step5 段階導入のみ継続中である
- 週次 JSON へ `single_race_opt_monitoring.selector_mode` 記録を実装済みである
- 次週運用で `selector_mode=milp` の継続確認と `single_race_shadow_guardrail_validation` 継続実行を行う

### P3-5 蒸留・単一モデル化

- pure-student 系は再現性不足（`n_pass=3/5`）で No-Go とした
- `teacher_aux_blend + dynamic weight` 系は 5 seed 再現で `n_pass=5/5` を確認した
- 週単位下限監査を追加し、`min-weekly-n-bets-ratio=0.5` / `max-low-n-bets-ratio-weeks=2` を運用固定案とした

### P3-6 可変重み + 監査強化

- 可変重みセレクタと週次パイプライン接続を実装済みである
- 単週・複数週 shadow 検証で `additional_stop_weeks<=0` を確認済みである
- 運用許容下限は `mean_n_bets_ratio >= 0.5` として固定済みである

### P3-4 全カラム探索 第2波（手順・判定ログ）

1. Step1（棚卸）:
   - 全 560 列の棚卸と 219 列ショートリスト再生成を完了した
2. Step2（単列）:
   - T67 主系で単列スクリーニングを実施し、候補優先度を確定した
3. Step3（グループ）:
   - グループ単位スクリーニングで寄与群を確定した
4. Step4（合成特徴量）:
   - 合成特徴量 A/B 比較を実施し、`syn2_value_pressure` は不採用、他 4 特徴量を採用候補とした
5. Step5（shadow 複数週）:
   - 3 週比較では差分なし、13 週比較では 1 週のみ改善で再現性不足のため主系昇格を保留とした

### P3-5 蒸留・単一モデル化（手順・判定ログ詳細）

1. Step1（契約固定）:
   - 教師信号と学習データ契約を固定した
2. Step2（ベースライン）:
   - 単一モデルのベースラインを作成し受入判定へ接続した
3. Step3（受入判定）:
   - 現行レーン比較で可否判定を行い、追加再判定を実施した
4. Step4（pure-student 純化）:
   - pure-student ラウンドは `n_pass=3/5` で **No-Go** とした
5. Step5（改善実験）:
   - `teacher_aux_blend + dynamic weight` を維持し、運用固定案
     `min_n_bets_ratio=0.5` / `min_weekly_n_bets_ratio=0.5` / `max_low_n_bets_ratio_weeks=2`
     を `P3-6` 接続テンプレートへ統合した
6. 未完了:
   - 次ラウンド純化（補助分類器依存の追加削減）は研究継続とする

追加判定ログ（転記）:

- 合格条件（暫定）: `roi_proxy_corrected` の悪化を許容範囲内（相対 `-0.02` 以内）に抑え、`n_bets` と下位分位の劣化が運用許容内であること
- 要点: `roi_delta=+0.2449`, `n_bets_ratio=1.0106`, `max_drawdown_delta=+0.0023`（暫定基準を充足）
- 要点: `seed456` で `n_bets_ratio=12.8087`。pure-student の主リスクは採択過多である
- 結果: `n_pass=2/5`（`mean_roi_delta=-0.1871`）で悪化したため No-Go

### P3-6 可変重み + 監査強化（Step ログ）

1. Step0-2:
   - 可変重み方針確定、セレクタ実装、5 seed 再現確認を完了した
2. Step3:
   - 週次パイプライン接続設計を確定した
3. Step4-1:
   - 監査テンプレート（`mean_n_bets_ratio`, `weekly_n_bets_ratio`, `additional_stop_weeks`）を整備した
4. Step4-2:
   - 単週 PoC で導入可能性を確認した
5. Step4-3:
   - 複数週 PoC で `additional_stop_weeks <= 0` を確認し、最終運用閾値を固定した
6. 運用ルール:
   - `dynamic_monitoring_from_week=2026w13` 以降で `selection_coverage` と `selector_mode` の整合を継続監査する

## 証跡リンク（転記統合）

- `docs/analysis/evidence/p2-8-completion-check-20260331.md`
- `docs/analysis/evidence/p2-8-runtime-profile-replay-20260331.md`
- `docs/analysis/evidence/p2-8-runtime-profile-replay-t30-candidates-20260331.md`
- `docs/analysis/evidence/p2-8-runtime-profile-shadow-batch-20260331.md`
- `docs/analysis/evidence/p2-8-runtime-snapshot-minutes-validation-20260331.md`
- `docs/analysis/evidence/single-race-mode-integration-20260331.md`
- `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md`
- `docs/analysis/evidence/p3-5-pure-student-round-20260331.md`
- `docs/analysis/evidence/p3-5-distillation-data-contract-20260331.md`
- `docs/analysis/evidence/p3-5-distillation-baseline-20260331.md`
- `docs/analysis/evidence/p3-5-distillation-acceptance-20260331.md`
- `docs/analysis/evidence/p3-5-predictions-redesign-20260331.md`
- `docs/analysis/evidence/p3-5-predictions-repro-20260331.md`
- `docs/analysis/evidence/p3-5-fixed-weight-evaluation-20260331.md`
- `docs/analysis/evidence/p3-6-shadow-rollout-validation-20260331.md`
- `docs/analysis/evidence/p3-6-shadow-multiweek-validation-20260331.md`
- `docs/analysis/evidence/p3-6-pipeline-integration-20260331.md`
- `docs/analysis/evidence/archive/next-actions.md`
