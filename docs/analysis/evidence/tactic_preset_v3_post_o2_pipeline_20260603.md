# 戦術プリセット v3 Post-O2 — pipeline drift 調査

- generated_at: `2026-06-03`
- artifact: `artifacts/monitoring/tactic_preset_v3_post_o2_pipeline_investigation.json`
- CLI: `uv run task analysis:build-tactic-preset-v3-post-o2-pipeline`

## 1. 調査目的（O2 §7.4 項目 2 · M5）

standard preset の `n_bets` が v2 baseline 比 **−67%**（5393→1778）である原因を、**Layer1/I5 とは独立**に preset BT パイプライン差として整理する。

## 2. 根因一覧（artifact `root_causes`）

| ID    | 重要度    | 要約                                                                             |
| ----- | --------- | -------------------------------------------------------------------------------- |
| RC-01 | primary   | standard 大幅減 — `extract_standard_surface` + 現行 MILP · v2 生成パイプライン差 |
| RC-02 | confirmed | pipeline_wide — conservative/diversified も同一キーで −18% / −34%                |
| RC-03 | secondary | artifact 生成時刻差（2026-05-29 vs 2026-06-03）                                  |
| RC-04 | secondary | v2 aggressive→v3 gamble + 新 aggressive（selector 分離）                         |

## 3. standard パラメータ面

`extract_standard_surface(base)` は `single_race_max_bet_per_race = B_0` overlay のみ変更する。標準 preset は **Delta なし**で TOML 正本をそのまま MILP に渡す。

## 4. monitoring との関係

| ID          | 内容                             | 扱い                                                         |
| ----------- | -------------------------------- | ------------------------------------------------------------ |
| M5 / S63-03 | v2 diversified 分母で 0.658 FAIL | **monitoring のみ** — §6.3 正本は S63-01（同期 v3 standard） |
| M6          | H2 historical parity             | v2 baseline を現行コードで再生成して更新推奨                 |

## 5. 推奨アクション

1. v2 `preset_backtest_milp_v2_baseline_20260530.json` を現行コードで再 BT し historical 比較を更新する
2. standard の race-level 参戦率を v2 再 BT と突合する（別 evidence）
3. Gate §6.3 は **S63-01 維持** — S63-03 はアラートのみ

## 6. 改訂履歴

| 日付       | 内容                  |
| ---------- | --------------------- |
| 2026-06-03 | 初版 — RC-01〜04 確定 |
