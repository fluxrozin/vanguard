# Doctrine Integration — 層 B+ w22 Shadow 準備 — 2026-06-02

## 概要

現行方針（W1=`2026w23`）のまま、**DB 待ち期間に実行可能な層 B+ ルーチン**（runbook §0.8.4）を一括実施した。**Gate 1 正式 forward には w22 を載せない**（2026-05-25 revert 維持）。

## 実施順と結果

| #   | タスク                                                  | 結果 | 備考                                                                                   |
| --- | ------------------------------------------------------- | ---- | -------------------------------------------------------------------------------------- |
| 1   | `analysis:probe-doctrine-forward-weeks`                 | ✅   | `p0_ready=true` · `w1_ready=false` · w23–w26 **0 行**（exit 2 想定内）                 |
| 2   | `analysis:probe-p6-skip-races`                          | ✅   | `any_skip=false`                                                                       |
| 3   | `check_doctrine_w1_preflight.py`                        | ✅   | `ready=true` · W1=`2026w23`                                                            |
| 4   | `run_doctrine_layer_a_weekly.sh 2026w23 --dry-run`      | ✅   | w23 到達後コマンド鎖を検証                                                             |
| 5   | `run_doctrine_layer_a_weekly.py 2026w22 --skip-primary` | ✅   | P1 Shadow 差分を P0 週に追加（**W1 消化ではない**）                                    |
| 6   | `export-doctrine-gate1-forward-evidence`                | ✅   | 層 A **0/4**（変更なし）                                                               |
| 7   | `analysis:summarize-doctrine-zone-share`                | ✅   | リハーサル JSON 10 週 · anchor 内 7                                                    |
| 8   | `analysis:monitor-p17-stage5`                           | ⚠️   | PLAY 単体 **4 passed** · legacy HTTP **401**（認証が 410 より先）· frontend **未起動** |

## forward プローブ（2026-06-02）

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（`generated_at` 2026-06-02）

| 週           | db_entry_rows | db_ready | prod_weekly |
| ------------ | ------------- | -------- | ----------- |
| 2026w22 (P0) | 705           | true     | true        |
| 2026w23 (W1) | **0**         | false    | false       |

## w22 Shadow Kelly 準備（層 B+ · `--skip-primary`）

ログ: `logs/layer_b_plus_w22_shadow_20260602.log`

| 成果物              | パス                                                                                       |
| ------------------- | ------------------------------------------------------------------------------------------ |
| shadow 週次 JSON    | `artifacts/monitoring/mvp_weekly/2026w22_shadow_kelly_full.json`                           |
| P1 差分             | `artifacts/portfolio_sim_shadow/P1_20260602/2026w22_staking_mode_shadow_diff.json`         |
| prod 週次への patch | `artifacts/monitoring/mvp_weekly/2026w22.json` · `staking_mode_shadow_diff.available=true` |

### P1 差分サマリ（観測のみ · Gate 非カウント）

| 指標                  | prod (fixed/⅛ Kelly 週次) | shadow (kelly_full)           |
| --------------------- | ------------------------- | ----------------------------- |
| `n_bets`              | 2                         | 47                            |
| `roi_proxy_corrected` | 0.0                       | 0.551                         |
| `n_bets_diff_pct`     | —                         | **2250%**（P1 ±10% **FAIL**） |

prod 週次は P0 完走時 **`shrink`**（`n_bets=2`）のため、Shadow Kelly との差分は **P1 PASS 判定にはならない**。パイプライン配線検証目的である。

## P17 Stage 5 監視

ログ: `logs/p17_stage5_monitor_20260602.log`

| 項目                       | 結果                                              |
| -------------------------- | ------------------------------------------------- |
| PLAY セッション分離 pytest | **4 passed**                                      |
| legacy API 410             | **未確認** — ローカル API は OAuth 前段で **401** |
| frontend `/pro` `/play`    | **未起動**（HTTP 000）                            |

NAS 本番での 410 ログ確認は **C25-GO-2 / w23 到達後**（従来どおり）。

## w23 到達後の即時トリガ（変更なし）

```bash
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:probe-doctrine-forward-weeks
# w1_ready=true 後:
# 1. 4 TOML test_end=2026-06-07
# 2. WEEK_LABEL=2026w23 TEST_END=2026-06-07 bash scripts/ops/p0a_w21_full_chain.sh
# 3. bash scripts/run_doctrine_layer_a_weekly.sh 2026w23
```

## 参照

- [p0a_w23_prep](./p0a_w23_prep_20260602.md)
- [forward revert w19/w20](./doctrine_integration_forward_week_revert_20260525.md)
- [`execution-backlog.md`](../../guide/execution-backlog.md)
