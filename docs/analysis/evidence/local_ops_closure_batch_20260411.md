# ローカル運用バッチ（再現・監査 JSON）2026-04-11

> 証跡区分: オフライン手順（DB 不要・既存 `artifacts/` のみ）

## 1. 目的

新週未到達時でも、リポジトリに同梱された週次成果物だけで **MVP 週次サマリの再生成**と **single_race_opt shadow guardrail の JSON スナップショット**を残す手順を固定する。

## 2. MVP 週次サマリ（`mvp_weekly_summary.py`）

`pyproject.toml` の `analysis:mvp-weekly-summary` は必須引数を渡さないため、**直近の** `artifacts/monitoring/mvp_weekly/<week>.json` からパスを拾って `scripts/mvp_weekly_summary.py` を直接呼ぶ。

例（`2026w14`・当時の `run_meta` / `correction` が残っている場合）:

```bash
uv run python scripts/mvp_weekly_summary.py \
  --week-label 2026w14 \
  --run-meta-path artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13/20260411-124300/run_meta.json \
  --correction-summary-path artifacts/correction_factor/correction_factor_2026w14_week_only/20260411-124319/summary.json \
  --count-for-cg1 \
  --metrics-by-bet-type-path artifacts/monitoring/mvp_weekly/2026w14_metrics_by_bet_type.json
```

- **2026-04-11** 実行で `2026w14.json` と `progress.json` が更新された（`cg1_cumulative_n_bets: 295`、`recommended_action: shrink`）。

## 3. single_race_opt shadow guardrails

`scripts/validate_single_race_shadow_guardrails.py` に **`--no-fail-on-check`** を追加した（`check-weekly-operation-status` と同趣旨）。`overall_ok=false` でも JSON を残して終了コード 0 にできる。

主レーン累積 `progress.json` と、オプスチェック用の stepe 累積 `stepe_opscheck/progress_stepe_opscheck.json` で **週ラベルが重なる範囲**のみ比較する例:

```bash
uv run task analysis:validate-single-race-shadow-guardrails -- \
  --primary-progress-path artifacts/monitoring/mvp_weekly/progress.json \
  --shadow-progress-path artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json \
  --week-from 2026w06 --week-to 2026w13 \
  --output-json artifacts/monitoring/mvp_weekly/single_race_shadow_guardrail_revalidation_20260411_w06_w13.json \
  --no-fail-on-check
```

- **観測（2026-04-11）**: `mean_n_bets_ratio ≈ 0.731`。旧スクリプト既定 `--min-n-bets-ratio 0.8` では `mean_n_bets_ratio_not_too_low` が FAIL となり得る。**2026-04-11** 以降、既定は **`0.5`（P3-6・Step5-4 整合）**に変更した（`execution-backlog.md` **P2-7.1 採用ライン**）。本例は平均比率の観点では合格域だが、**昇格ゲート**は同一パイプラインの primary/shadow と週次キャップ付きテンプレを正とする（本コマンドは累積の任意突合・`--no-fail-on-check` 推奨）。

## 4. `progress.json` の週範囲スライス（比較週の揃え）

同一の `--week-from` / `--week-to` で primary 累積と shadow 累積から `entries` だけ抜き出し、guardrail の比較集合を揃える。

```bash
uv run task analysis:extract-progress-entries-by-week -- \
  --input-path artifacts/monitoring/mvp_weekly/progress.json \
  --output-path artifacts/monitoring/mvp_weekly/slices/progress_primary_2026w06_w13.json \
  --week-from 2026w06 --week-to 2026w13

uv run task analysis:extract-progress-entries-by-week -- \
  --input-path artifacts/monitoring/mvp_weekly/stepe_opscheck/progress_stepe_opscheck.json \
  --output-path artifacts/monitoring/mvp_weekly/slices/progress_stepe_2026w06_w13.json \
  --week-from 2026w06 --week-to 2026w13
```

続けて `validate-single-race-shadow-guardrails` に上記 2 パスを渡す。**2026-04-11** 時点の stepe オプスチェック累積では、週を揃えても **旧既定 `0.8`** では平均比率が不合格になり得る（`single_race_shadow_guardrail_sliced_2026w06_w13_20260411.json`）。**昇格ゲート**は同一パイプライン primary/shadow と **採用ライン**（既定 `0.5`・週次キャップ）を用いること（`execution-backlog.md` **P2-7.1**）。

## 5. shadow 週次比較レポートの再集計

既存の `*_shadow_comparison.csv` からサマリのみ再生成する（DB 不要）:

```bash
uv run task analysis:build-shadow-weekly-comparison-report
```

## 6. 関連変更

- `scripts/validate_single_race_shadow_guardrails.py`: `--min-n-bets-ratio` 既定を **`0.5`** に変更（P3-6・Step5-4 整合）
- `scripts/extract_progress_entries_by_week.py` / `analysis:extract-progress-entries-by-week`
- `tests/unit/test_weekly_scripts.py`: `--no-fail-on-check` および週抽出のユニットテスト
- `.gitignore`: `artifacts/monitoring/mvp_weekly/slices/`（中間出力は手順で再生成）
- `docs/guide/execution-backlog.md`: コマンド表・詳細索引の追記
