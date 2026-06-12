# P1 完了報告（2026-06-12）

## 要点

- 統合レビュー 09 §F の P1 推奨順 14 項目を **すべて実装済み** とする。
- 正本計画: [`p1_fix_plan_20260612.md`](../plans/p1_fix_plan_20260612.md)

## 実施一覧

| #   | ID       | 内容                              | 主な変更                                               |
| --- | -------- | --------------------------------- | ------------------------------------------------------ |
| 1   | M-13     | MILP 柵                           | `milp_selector.py` · `test_milp_guardrails.py`         |
| 2   | M-14     | live guardrail_multiplier         | `prediction_service.py` · `guardrail_multiplier.py`    |
| 3   | M-20     | fallback circuit 既定 ON + 防衛表 | `prediction_service.py` · `operations-guide.md` §4.2.4 |
| 4   | M-24     | 推論欠損列 fail-loud              | `inference_engine.py`                                  |
| 5   | M-8      | meta strict odds_t30_source       | `meta_model_runner.py`                                 |
| 6   | M-7      | legacy include_odds opt-in        | `profitability_runner.py` · 232 TOML                   |
| 7   | M-11     | calib_for_save rank blend         | `model.py`                                             |
| 8   | M-16〜18 | run_meta 再現性                   | `run_reproducibility_meta.py`                          |
| 9   | M-23     | デプロイロールバック              | `deploy-vanguard.sh --rollback`                        |
| 10  | M-15     | greedy 100 円再丸め               | `portfolio_simulator.py`                               |
| 11  | M-10     | Meta スコア意味論                 | `docs/spec/meta-score-semantics.md`                    |
| 12  | M-21     | v2/v3 tactic mapper               | `scripts/ci/check_pro_race_tactic_mapper.mjs`          |
| 13  | M-9      | PiT 監査                          | `scripts/audit_pit_race_entry_stats.py`                |
| 14  | M-22     | pytest skip CI ベースライン       | `scripts/ci/check_pytest_skip_baseline.py` · CI        |

## 検証

```bash
uv run task quality:backend
uv run task ci:pytest-skip-baseline
node scripts/ci/check_pro_race_tactic_mapper.mjs
```

PiT 監査（要 DB）:

```bash
uv run python scripts/audit_pit_race_entry_stats.py --output artifacts/audit/pit_race_entry_stats.json
```

## 改訂履歴

| 日付       | 内容        |
| ---------- | ----------- |
| 2026-06-12 | P1 全件完了 |
