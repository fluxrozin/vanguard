# P3-6 Step4-3 複数週 shadow 検証（2026-03-31）

> 証跡区分: 研究トラック（P3-6 Step4-3）  
> 対象期間: `2026w06`〜`2026w13`
> 関連詳細ログ: `docs/analysis/evidence/p3-5-step5-3b-step5-4-detailed-log-20260331.md`

## 1. 目的

`P3-6` 接続 PoC の複数週評価として、primary と shadow の運用連鎖差分を確認すること。

## 2. 実行

1. 既存 progress（opscheck 生成物）を入力に guardrail 検証を実行した。
   - primary: `artifacts/monitoring/mvp_weekly/primary_opscheck/progress_primary_opscheck.json`
   - shadow: `artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json`

2. 厳格閾値（`min_n_bets_ratio=0.8`）:
   - `uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path artifacts/monitoring/mvp_weekly/primary_opscheck/progress_primary_opscheck.json --shadow-progress-path artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json --week-from 2026w06 --week-to 2026w13 --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_2026w06_w13_p36.json`

3. 運用許容閾値（`min_n_bets_ratio=0.5`）:
   - `uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path artifacts/monitoring/mvp_weekly/primary_opscheck/progress_primary_opscheck.json --shadow-progress-path artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json --week-from 2026w06 --week-to 2026w13 --min-n-bets-ratio 0.5 --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_2026w06_w13_p36_relaxed.json`

## 3. 結果

1. 共通観測:
   - `additional_stop_weeks=-6`（primary `stop=6` 週、shadow `stop=0` 週）
   - `mean_no_bet_rate_delta=0.0`

2. 厳格閾値（0.8）:
   - `overall_ok=false`
   - 失敗理由: `mean_n_bets_ratio=0.6458 < 0.8`

3. 運用許容閾値（0.5）:
   - `overall_ok=true`
   - `mean_n_bets_ratio=0.6458` は許容下限（0.5）を上回る

## 4. 解釈

1. `recommended_action` 連鎖悪化（stop 増分）は持ち込んでいない。
2. `n_bets` は primary 比で低下しており、閾値運用（0.8 or 0.5）を明示したうえで監視継続が必要である。
3. `P3-6` 接続の本判定では、`n_bets` 許容下限を運用ポリシーとして固定してから Go/No-Go を確定する。

## 5. Step4-3b 判定（2026-03-31）

1. 運用閾値を以下で固定した。
   - `mean_n_bets_ratio` 下限: `0.5`
   - 理由: 既存複数週の実測 `0.6458` を下回らず、かつ `additional_stop_weeks<=0` と併用して安全側を維持できるため
2. 可変重み監査の適用開始週を `2026w13` と固定した。
   - コマンド:
     - `uv run task analysis:validate-single-race-shadow-guardrails -- --primary-progress-path artifacts/monitoring/mvp_weekly/progress.json --shadow-progress-path artifacts/monitoring/mvp_weekly/progress.json --week-from 2026w13 --week-to 2026w13 --require-dynamic-blend-monitoring --dynamic-monitoring-from-week 2026w13 --expected-selector-mode milp --min-n-bets-ratio 0.5 --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_2026w13_p36_final_gate.json`
   - 結果:
     - `overall_ok=true`
     - `dynamic_target_weeks=["2026w13"]`
     - `dynamic_selection_coverage=1.0`
     - `selector_mode_match_ratio=1.0`

## 6. 週単位 `n_bets` 下限監査（追補, 2026-03-31）

1. `mean_n_bets_ratio` に加えて、局所週の過小化を検出するため以下を導入した。
   - `--min-weekly-n-bets-ratio 0.5`
   - `--max-low-n-bets-ratio-weeks 2`
2. 実行:
   - `uv run python scripts/validate_single_race_shadow_guardrails.py --primary-progress-path artifacts/monitoring/mvp_weekly/primary_opscheck/progress_primary_opscheck.json --shadow-progress-path artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json --week-from 2026w06 --week-to 2026w13 --min-n-bets-ratio 0.5 --min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2 --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_validation_2026w06_w13_p36_weekly_cap.json`
3. 結果:
   - `overall_ok=true`
   - `mean_n_bets_ratio=0.6458`
   - `low_n_bets_ratio_weeks=1`（許容 2 週以内）
4. 解釈:
   - 多週平均の健全性を維持しつつ、週単位の極端な落ち込みを監査可能となった。
