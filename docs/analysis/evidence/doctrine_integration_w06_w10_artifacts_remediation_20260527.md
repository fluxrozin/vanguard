# Doctrine Integration — 2026w06–w10 週次成果物欠落 — 調査・修復方針 — 2026-05-27

## 概要

[P13 backfill batch](./doctrine_integration_P13_backfill_batch_20260527.md) および [P12 no_bet batch](./doctrine_integration_P12_no_bet_breakdown_batch_20260527.md) が skip した **2026w06–w10** について、`artifacts/monitoring/mvp_weekly/` の実在確認・根因・修復オプションを整理する。本書は **調査・手順提案** であり、DB 長時間ジョブは未実行である。

## 1. ファイル在庫（w06–w10）

| week    | `{week}.json` | `{week}_portfolio_bets.csv` | 非 canonical `*portfolio_bets.csv` 件数      | `run_meta.json`（JSON 参照先）                        | `race_decision.csv`    | `doctrine_alignment` | `no_bet_breakdown`     |
| ------- | ------------- | --------------------------- | -------------------------------------------- | ----------------------------------------------------- | ---------------------- | -------------------- | ---------------------- |
| 2026w06 | **欠**        | **欠**                      | 5（gate2 / rehearsal prod 等）               | **欠**（fast-r3 参照: t503 burden `20260319-153649`） | **欠**                 | —                    | —                      |
| 2026w07 | **欠**        | **欠**                      | 5                                            | **欠**（fast-r3 参照: t503 burden `20260319-153527`） | **欠**                 | —                    | —                      |
| 2026w08 | **有**        | **欠**                      | 5                                            | **欠**（JSON 参照: t503 w10 `20260310-075449`）       | **有**（同上 run dir） | 未追記               | **有**（P12 パッチ済） |
| 2026w09 | **有**        | **欠**                      | 5                                            | **欠**                                                | **有**                 | 未追記               | **有**                 |
| 2026w10 | **有**        | **欠**                      | 13（gate2 + rehearsal + P4 firm 各 variant） | **欠**                                                | **有**                 | 未追記               | **有**                 |

**補足（存在するが表外の主要成果物）**

- 全週: `{week}_predictions_meta_week.csv`、`{week}-fast-r3.json`（w10 は `-fast-r2` も）
- w06–w07: `artifacts/legacy_single_race/20260527/primary_opscheck/2026w06.json` 等（**canonical 未配置**の opscheck コピー）
- w06–w10: `{week}_gate2_20260527_*` / `{week}_rehearsal_20260525_*` の suffix 付き portfolio / metrics / auto_halt
- `mvp_weekly/` 配下に `*run_meta*` パスは **0 件**

**P13 / `mvp_weekly_summary` が要求する canonical 名**

- 週次 JSON: `artifacts/monitoring/mvp_weekly/{week}.json`
- prod portfolio: `artifacts/monitoring/mvp_weekly/{week}_portfolio_bets.csv`（`variant_label=primary`・suffix なし）

## 2. 根因判定

| 区分                                     | 該当週   | 判定                                                                                                                                                                                                                                          |
| ---------------------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **未実行（canonical 週次パイプライン）** | w06–w07  | `--run-weekly-summary` 相当で `{week}.json` + `{week}_portfolio_bets.csv` を **一度も** `mvp_weekly/` に書いていない。軽量 shadow（§3.6.1・gate2 rehearsal）と opscheck のみ。                                                                |
| **部分実行 + 命名不一致**                | w08–w10  | 2026-03 の t503 週次 JSON は残るが、prod canonical `{week}_portfolio_bets.csv` は未生成。portfolio audit は **suffix 付き**（`gate2_20260527` / `rehearsal_20260525` / `p4_firm_*`）のみ。P13 backfill は canonical 名のみ参照するため skip。 |
| **削除（run_meta のみ）**                | w06–w10  | JSON / fast-r3 が指す `run_meta.json` は **全週ディスク上に不存在**。同一 run dir の `race_decision.csv` は w08–w10 のみ残存（P12 パッチ可能だった理由）。週次 JSON 自体の削除ではない。                                                      |
| **削除（週次 JSON）**                    | 該当なし | w08–w10 canonical JSON は現存。w06–w07 は legacy opscheck に 2026-05-27 生成コピーあり → **未昇格**が主因。                                                                                                                                   |

**参照した正本**

- runbook §0.9.2: Merge GO バッチは `--run-weekly-summary` **なし**（`progress.json` 非更新）
- runbook §0.8.2: 層 B は `rerun-portfolio-audit-week` または shadow batch。**本番 progress を上書きしない**
- `operations-guide.md` §3.6.1: 軽量 shadow batch は comparison のみで **canonical 週次 JSON / portfolio を更新しない**
- `scripts/backfill_doctrine_alignment_weekly.py`: `{week}.json` + `{week}_portfolio_bets.csv` が両方必要

## 3. 修復オプション（優先順）

### Option A — w06–w14 フル shadow batch + `--run-weekly-summary`

| 観点       | 評価                                                                                                                                                               |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| メリット   | canonical JSON / portfolio / approval / healthcheck を一括再生成できる                                                                                             |
| デメリット | **層 B 規律に反する**（`progress.json`・`operation_approval` 更新）。§3.6.3 は「必要時のみ」。9 週 × DB 負荷・長時間。w11–w14 は **既に canonical 完備**のため冗長 |
| 適合       | 本番 ops ゲート込み再監査が明示的に必要なときのみ                                                                                                                  |

### Option B — 欠落週ごと `rerun-portfolio-audit-week`（**推奨**）

| 観点       | 評価                                                                                                                                                                                                                                                                                                 |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| メリット   | **層 B 準拠**（`progress.json` 非更新）。gate2 rehearsal と同型。w08–w10 は portfolio + P13 backfill のみで完結。run_meta 欠落は [gate2 rehearsal フォールバック](../doctrine_integration_gate2_rehearsal_20260527.md) と同じ `artifacts/portfolio_opt/soft_20260525/run_meta.json` で回避済実績あり |
| デメリット | w06–w07 は JSON 昇格 + P12 再パッチが追加 2 ステップ                                                                                                                                                                                                                                                 |
| 適合       | **本タスクの主経路**                                                                                                                                                                                                                                                                                 |

### Option C — w06–w07 を Gate 2 層 B でスキップ容認

| 観点       | 評価                                                                                                                                                      |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| メリット   | 追加 DB 作業ゼロ。Gate 1 mid4（w10–w13）・Gate 2 rehearsal early（w06–w08 **suffix 付き replay PASS**）は既存 evidence で部分充足                         |
| デメリット | checklist の P12 / P13 **早期ストラタ**が永久に穴のまま。P13 Gate 1 条件は w19–w20 連続で **層 B 部分充足済**だが、早期 w06–w08 のスキーマ smoke は未完了 |
| 適合       | 時間制約が厳しく mid4 のみで Gate 会議を進める場合の **明示的 waiver**                                                                                    |

## 4. 推奨経路

**Option B を主経路とする。** w08–w10 は canonical `{week}_portfolio_bets.csv` 生成 → P13 backfill の 2 段で P13 早期ギャップを解消できる。w06–w07 は legacy opscheck JSON を canonical に昇格したうえで同手順を適用する。Option A は progress 汚染と工数過多のため非推奨。Option C は Gate 2 mid4 だけを見る場合のフォールバックとし、P12 w06–w07 と P13 早期ストラタは checklist 上 **未完了のまま**残る。

## 5. 主経路コマンド（Option B）

前提: 層 B のため **`--no-sync-run-meta`** を付与。run_meta フォールバックは gate2 rehearsal 実績と同一。

```bash
cd /home/aoki/projects/vanguard

RUN_META_FALLBACK="artifacts/portfolio_opt/soft_20260525/run_meta.json"
PROD_TOML="configs/portfolio/budget_profile_5000_180000.toml"
MVP="artifacts/monitoring/mvp_weekly"

# --- Phase 1: w08–w10 canonical prod portfolio 再生成 ---
for WEEK in 2026w08 2026w09 2026w10; do
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
    uv run task analysis:rerun-portfolio-audit-week -- \
      --week-label "${WEEK}" \
      --run-meta-path "${RUN_META_FALLBACK}" \
      --predictions-week-path "${MVP}/${WEEK}_predictions_meta_week.csv" \
      --portfolio-config-path "${PROD_TOML}" \
      --no-sync-run-meta
done

# --- Phase 2: P13 doctrine_alignment backfill（w08–w10）---
for WEEK in 2026w08 2026w09 2026w10; do
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
    uv run task analysis:backfill-doctrine-alignment-weekly -- --week-label "${WEEK}"
done

# --- Phase 3: w06–w07 JSON 昇格（ops check コピー → canonical）---
for WEEK in 2026w06 2026w07; do
  cp "artifacts/legacy_single_race/20260527/primary_opscheck/${WEEK}.json" \
     "${MVP}/${WEEK}.json"
done

# --- Phase 4: w06–w07 portfolio 再生成 ---
for WEEK in 2026w06 2026w07; do
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
    uv run task analysis:rerun-portfolio-audit-week -- \
      --week-label "${WEEK}" \
      --run-meta-path "${RUN_META_FALLBACK}" \
      --predictions-week-path "${MVP}/${WEEK}_predictions_meta_week.csv" \
      --portfolio-config-path "${PROD_TOML}" \
      --no-sync-run-meta
done

# --- Phase 5: w06–w07 P13 backfill ---
for WEEK in 2026w06 2026w07; do
  env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
    uv run task analysis:backfill-doctrine-alignment-weekly -- --week-label "${WEEK}"
done
```

**Phase 3 後（w06–w07）の P12 追記**: P12 batch と同型に、`artifacts/portfolio_opt/soft_20260525/race_decision.csv`（Phase 4 で上書き生成）から `no_bet_breakdown` / `triage_breakdown` をパッチする。手動確認:

```bash
jq '.no_bet_breakdown, .doctrine_alignment.available' artifacts/monitoring/mvp_weekly/2026w10.json
jq '.no_bet_breakdown, .doctrine_alignment.available' artifacts/monitoring/mvp_weekly/2026w06.json
```

**完了条件（w06–w10）**

1. `${MVP}/{week}_portfolio_bets.csv` が 5 週すべて存在
2. `${MVP}/{week}.json` が w06–w10 すべて存在
3. `doctrine_alignment.available == true`（P13 backfill 成功）
4. w06–w07 の `no_bet_breakdown.total_races > 0`（P12 パッチ後）

## 6. checklist 上、w06–w10 が必要な残項目

| checklist 行                                  | 状態                      | w06–w10 で足りないもの                                                                                   |
| --------------------------------------------- | ------------------------- | -------------------------------------------------------------------------------------------------------- |
| §2.2 早期ストラタ（w06–w08）P2 / P13 スキーマ | 部分                      | w06–w07 JSON 欠落。w08–w10 は P13 `doctrine_alignment` 未追記                                            |
| §3.1.1 P13 層 B 2 週連続                      | **充足**（w19–w20）       | w06–w10 は Gate 1 **必須ではない**（加速トラック注記）                                                   |
| §3.2.1 P12 NO_BET 透明化                      | **部分充足**              | w06–w07 が未パッチ。w08–w14 は OK                                                                        |
| §3.0 Gate 1–3 層 B mid4                       | **充足**（w10–w13）       | w06–w09 は mid4 **対象外**                                                                               |
| Gate 2 rehearsal early（w06–w08）             | **PASS**（suffix replay） | canonical 名ではないが [gate2 rehearsal](./doctrine_integration_gate2_rehearsal_20260527.md) 上は装置 OK |

**Option C を選んだ場合に残る穴**: §2.2 早期ストラタ完全化、§3.2.1 P12 の w06–w07、P13 早期 w06–w08 の `doctrine_alignment` スキーマ確認。

## 7. Option A を選ぶ場合の参考コマンド（非推奨）

層 B 規律を破るため、**合議付きで progress 更新を許容するときのみ**使用する（`operations-guide.md` §3.6.3）。

```bash
cd /home/aoki/projects/vanguard

uv run task analysis:run-weekly-shadow-batch -- \
  --iso-year 2026 --week-from 6 --week-to 14 \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --shadow-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/doctrine_w06_w14_full_20260527" \
  --run-weekly-summary \
  --require-operation-approval \
  --approval-actions "shrink,stop" \
  --approval-token "${VANGUARD_WEEKLY_APPROVAL_TOKEN}" \
  --run-operation-healthcheck
```

## 8. 実施結果（Option B — 2026-05-27）

**実施経路**: Option B（層 B `rerun-portfolio-audit-week` + P13 backfill + w06–w07 JSON 昇格 + P12 パッチ）。`--no-sync-run-meta` を全 rerun に付与。run_meta フォールバックは `artifacts/portfolio_opt/soft_20260525/run_meta.json`。

### 週別ステータス

| week    | `{week}.json` | `{week}_portfolio_bets.csv` | `doctrine_alignment.available` | `no_bet_breakdown.total_races` | 結果   |
| ------- | ------------- | --------------------------- | ------------------------------ | ------------------------------ | ------ |
| 2026w06 | ok            | ok                          | true                           | 42                             | **ok** |
| 2026w07 | ok            | ok                          | true                           | 96                             | **ok** |
| 2026w08 | ok            | ok                          | true                           | 48                             | **ok** |
| 2026w09 | ok            | ok                          | true                           | 48                             | **ok** |
| 2026w10 | ok            | ok                          | true                           | 48                             | **ok** |

### 実施フェーズ

1. **Phase 1–2（w08–w10）**: canonical prod portfolio 再生成 → P13 backfill — 全週 `available=true`・`hit_rate_verdict=normal`
2. **Phase 3（w06–w07）**: `artifacts/legacy_single_race/20260527/primary_opscheck/{week}.json` → `mvp_weekly/{week}.json` 昇格 — 両週ソース存在・コピー成功
3. **Phase 4–5（w06–w07）**: `{week}_predictions_meta_week.csv` 存在確認済み → portfolio 再生成 → P13 backfill — 全週 `available=true`
4. **Phase 6（w06–w07 P12）**: Phase 4 出力 `artifacts/portfolio_opt/soft_20260525/race_decision.csv` から `build_no_bet_breakdown` / `build_triage_breakdown` を週次 JSON に追記。共有 run dir の上書きを避けるため w06 パッチ後に w07 を再 audit してから w07 をパッチ

### 検証（代表 jq）

```text
2026w06: available=true, total_races=42, total_no_bet=15, no_bet_rate=0.357
2026w07: available=true, total_races=96, total_no_bet=28, no_bet_rate=0.292
2026w08: available=true, total_races=48, total_no_bet=8,  no_bet_rate=0.167
2026w09: available=true, total_races=48, total_no_bet=8,  no_bet_rate=0.167
2026w10: available=true, total_races=48, total_no_bet=8,  no_bet_rate=0.167
```

### 残ブロッカー

| 項目                          | 状態                                                                                                                       |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| w08–w10 `no_bet_breakdown`    | **解消** — 2026-05-27 canonical redo（[P12 batch §再実施](./doctrine_integration_P12_no_bet_breakdown_batch_20260527.md)） |
| w08–w10 `run_meta.json` 欠落  | 層 B 規律のため未復旧（gate2 rehearsal フォールバックで回避）                                                              |
| P13 早期 w06–w08 層 A forward | Gate 1 必須条件外（加速トラック注記）。層 B スキーマ smoke は本件で充足                                                    |

**完了条件（§5）**: 5 週すべて canonical JSON + portfolio + `doctrine_alignment.available=true` + w06–w07 `no_bet_breakdown.total_races > 0` — **充足**。

## 参照

- [P13 backfill batch](./doctrine_integration_P13_backfill_batch_20260527.md)
- [P12 no_bet batch](./doctrine_integration_P12_no_bet_breakdown_batch_20260527.md)
- [Gate 2 rehearsal](./doctrine_integration_gate2_rehearsal_20260527.md)
- [doctrine-integration-checklist.md](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) §2.2 / §3.2.1
- [doctrine-integration-runbook.md](../../history/plans/doctrine-integration/doctrine-integration-runbook.md) §0.8.2 / §0.9.2
- [operations-guide.md](../../guide/operations-guide.md) §3.6
