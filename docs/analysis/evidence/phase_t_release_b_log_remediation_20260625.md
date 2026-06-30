# Release B — dry-run ログ整理 · baseline 再同期 — 2026-06-25

## 要点

- **目的**: dry-run ログ監査 NG の 4 根因を、データ待ち中に解消する。
- **結果**: `dry_run_log_review` **PASS** · `live_micro_experiment_readiness` **allowed**。
- **本番 TOML は変更していない** — 監査 baseline のみ更新。

---

## 1. 実施内容

| #   | 対応                                    | 結果                                                                     |
| --- | --------------------------------------- | ------------------------------------------------------------------------ |
| 1   | 汚染ログをアーカイブ                    | `var/release_b/experimental_events.20260625_083658.bak.jsonl`（3338 件） |
| 2   | dry-run soak でクリーンログ生成         | 55 件 · span 約 25h                                                      |
| 3   | activation JSON の TOML baseline 再同期 | `a6acc300…` → `afc09623…`（6/23 文書の未反映分を適用）                   |
| 4   | dry-run ログ再監査                      | **PASS**                                                                 |
| 5   | live micro readiness                    | **ready**                                                                |
| 6   | 6/8 手動購入ログ（アーカイブ）再監査    | **PASS**（`--log-path` でバックアップ指定）                              |

---

## 2. コマンド

```bash
# baseline は artifacts/monitoring/phase_t_release_b_dry_run_activation_20260605.json を手動更新後
uv run task analysis:run-phase-t-release-b-dry-run-soak
uv run task analysis:run-phase-t-release-b-dry-run-log-review
uv run task analysis:run-phase-t-release-b-live-micro-readiness

# 6/8 実開催分はアーカイブログで review
uv run task analysis:run-phase-t-release-b-live-micro-ops -- \
  --mode review --race-date 2026-06-08 \
  --log-path var/release_b/experimental_events.20260625_083658.bak.jsonl
```

---

## 3. 再監査サマリ（クリーンログ）

| check_id                  | pass |
| ------------------------- | ---- |
| observation_period        | ✅   |
| dry_run_forced            | ✅   |
| no_bet_recording          | ✅   |
| production_toml_unchanged | ✅   |
| rollback_behavior         | ✅   |
| その他                    | ✅   |

証跡: [`phase_t_release_b_dry_run_log_review_20260605.md`](./phase_t_release_b_dry_run_log_review_20260605.md)

---

## 4. 運用メモ

- **現行監査ログ**: `var/release_b/experimental_events.jsonl`（soak 生成 · dry-run のみ）
- **6/8 手動購入**: アーカイブに保全 · 次の実開催日は **追記** で記録（B3 継続）
- **purchase_submitted 1 件**（race `202606080511`）: アーカイブ内 · live micro ops review は **PASS**（手動購入として整合）

---

## 5. 更新履歴

| 日付       | 内容                                             |
| ---------- | ------------------------------------------------ |
| 2026-06-25 | ログローテーション · baseline 適用 · 再監査 PASS |
