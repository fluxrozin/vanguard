# Doctrine Integration W1 週次運用 readiness — 2026-05-25

## 概要

W1（2026-06-01 起算）層 A forward 開始前に、週次パイプライン・Shadow 並走・Gate 1 カウントの手順を確認した。

## 起算・Gate スケジュール

| 項目            | 日付                                                                                 |
| --------------- | ------------------------------------------------------------------------------------ |
| W1 開始         | 2026-06-01（月）                                                                     |
| Gate 1 合議     | W4（2026-06-22 週）                                                                  |
| 層 B リハーサル | ✅ [gate1_rehearsal_20260525.md](./doctrine_integration_gate1_rehearsal_20260525.md) |

## 層 A 週次フロー（毎週）

### 1. 本番週次パイプライン

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label YYYYwWW \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000.toml \
  --count-for-cg1
```

- 正本 TOML: `configs/portfolio/budget_profile_5000_180000.toml`（**⅛ Kelly**: `staking_mode=fractional_kelly`・`kelly_fraction=0.125` — [P1 Prod GO](./doctrine_integration_P1_prod_go_20260525.md)）
- **W1 週ラベル**: `2026w23`（[week map](./doctrine_integration_W1_week_map_20260525.md)）
- 出力: `artifacts/monitoring/mvp_weekly/YYYYwWW.json`
- **禁止**: 層 B replay で `progress.json` を上書きしない（runbook §0.8.2）

### 1b. 層 A 一括（推奨）

```bash
uv run task analysis:check-doctrine-w1-preflight
bash scripts/run_doctrine_layer_a_weekly.sh 2026w23
uv run task analysis:check-doctrine-gate1-forward
```

### 2. Shadow Kelly 並走（P1）

```bash
uv run task analysis:rerun-portfolio-audit-week -- \
  --week-label YYYYwWW \
  --run-meta-path <primary 週次 JSON の run_meta_path> \
  --portfolio-config-path configs/portfolio/budget_profile_5000_180000_shadow_kelly_full.toml \
  --variant-label shadow_kelly_full \
  --no-sync-run-meta

uv run task analysis:build-doctrine-shadow-weekly-json -- --week-label YYYYwWW
```

- Shadow TOML: `fractional_kelly` / `kelly_fraction=0.25` / `kelly_bankroll=857000`
- 出力: `artifacts/monitoring/mvp_weekly/YYYYwWW_shadow_kelly_full.json`

### 3. 差分 JSON（P1 staking_mode_shadow_diff）

```bash
bash scripts/run_shadow_kelly.sh $(date +%Y%m%d) YYYYwWW
# または
uv run python scripts/compare_shadow_kelly_week.py \
  --prod-weekly-path artifacts/monitoring/mvp_weekly/YYYYwWW.json \
  --shadow-weekly-path artifacts/monitoring/mvp_weekly/YYYYwWW_shadow_kelly_full.json \
  --output-path artifacts/portfolio_sim_shadow/P1_<date>/YYYYwWW_staking_mode_shadow_diff.json
```

### 4. auto-halt / P13 確認

| 確認項目           | パス / 条件                                                            |
| ------------------ | ---------------------------------------------------------------------- |
| auto-halt precheck | `artifacts/monitoring/mvp_weekly/YYYYwWW_auto_halt_precheck.json`      |
| doctrine_alignment | 週次 JSON 内 `doctrine_alignment` ブロック（**P13 2 週カウント**）     |
| 採用ゲート         | `roi_proxy_corrected ≥ 1.00` / `max_drawdown ≥ -0.20` / `n_bets ≥ 150` |

### 5. bankroll（月初のみ）

```bash
uv run task analysis:update-kelly-bankroll -- \
  --month-label YYYY-MM \
  --month-end-net-worth <円> \
  --dry-run
# 合議後 --write-toml
```

初回 log: `artifacts/monitoring/bankroll_log.jsonl`（2026-05 bootstrap 済み）

## W1 マイルストーン

| 週  | 作業                                      |
| --- | ----------------------------------------- |
| W1  | 層 A 開始・prod+shadow 週次・P13 初回確認 |
| W3  | P1 ⅛ Kelly 半移行（Shadow 4 週 PASS 後）  |
| W4  | Gate 1 三者合議                           |

## P4 運用方針（合議）

[doctrine_integration_P4_policy_council_20260525.md](./doctrine_integration_P4_policy_council_20260525.md) — **Baseline（α=0.0）固定**、Soft forward Shadow は記録のみ。

## readiness 判定

| 項目                      | 状態                                                                                     |
| ------------------------- | ---------------------------------------------------------------------------------------- |
| prod / shadow TOML        | ✅                                                                                       |
| run_shadow_kelly.sh       | ✅                                                                                       |
| auto_halt 配線            | ✅                                                                                       |
| bankroll CLI              | ✅                                                                                       |
| 層 B リハーサル           | ✅                                                                                       |
| 層 A 初週データ           | ⏳ **2026w23** 到達待ち（予測 CSV・`race_date` が 2026-06-01 以降）                        |
| forward 週マップ          | ✅ Plan 正本 w23/w24 — [revert](./doctrine_integration_forward_week_revert_20260525.md)   |
| w19/w20 パイロット        | ✅ 観測のみ（採用ゲート未達・正式 forward に含めない）                                    |
| PR push                   | ⏳ Git 認証要（`feat/doctrine-P1-quarter-kelly-shadow`）                                 |
| §10 延期日程              | ✅ [deferred schedule](./doctrine_integration_s10_deferred_council_schedule_20260525.md) |
| P16 Stage 0 ラベル        | ✅ Draft — [P16 Stage0](./doctrine_integration_P16_stage0_labels_20260525.md)            |
| W1 週ラベル対応           | ✅ [week map](./doctrine_integration_W1_week_map_20260525.md)（W1=**2026w23**）          |
| 層 A オーケストレーション | ✅ `run_doctrine_layer_a_weekly.sh` / `check-doctrine-gate1-forward`                     |
