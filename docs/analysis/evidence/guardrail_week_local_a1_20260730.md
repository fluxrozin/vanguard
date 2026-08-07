# A1 完了 — 週ローカル guardrail 再計算 — 2026-07-30

## 要点

- **目的**: 連続 `stop` の主因 F1（全期間 scenario 汚染）を解消する。
- **実装**: ISO 週ローカルで `guardrail_triggered` を再計算し、全期間値は `full_period` に併記する。
- **バックフィル**: w22–w30 を再計算済み。`rollback_guardrail_streak` は **解消**。
- **残課題**: w24–w30 は見送り率ルート（`no_bet_rate_stop_streak`）で **action=stop 継続**（診断 F3）。
- **本番 TOML / 閾値**: **変更なし**。

---

## 1. 変更内容

| 項目         | 内容                                                                              |
| ------------ | --------------------------------------------------------------------------------- |
| 新規         | `src/vanguard/analysis/week_local_guardrail.py`                                   |
| 改修         | `scripts/mvp_weekly_summary.py` — `_extract_guardrail_monitoring(week_label=...)` |
| テスト       | `tests/unit/analysis/test_week_local_guardrail.py`（6 passed）                    |
| バックフィル | `scripts/ops/backfill_week_local_guardrail_mvp_weekly.py`                         |
| JSON         | `artifacts/monitoring/guardrail_streak_diagnosis/a1_backfill_20260730.json`       |

運用正本:

- `guardrail_triggered` / `guardrail_reasons` / `guardrail_blocked_races` = **ISO 週ローカル**（`scope=iso_week`）
- `guardrail_monitoring.full_period` = 従来の全期間 scenario（監査）
- `guardrail_monitoring.week_local` = 当週シミュレーション詳細
- bets_detail 欠落時のみ `full_period_fallback:*`

---

## 2. バックフィル前後比較

| 週      | before action / rollback                | after action / rollback            | guardrail 連続 |
| ------- | --------------------------------------- | ---------------------------------- | -------------- |
| 2026w22 | shrink / roi_streak_warn（g_trig True） | shrink / roi_streak_warn           | 1→**0**        |
| 2026w23 | shrink / roi+guardrail_warn             | shrink / roi_streak_warn           | 2→**0**        |
| 2026w24 | stop / **guardrail_streak**             | stop / **no_bet_rate_stop_streak** | 3→**0**        |
| 2026w25 | stop / guardrail_streak                 | stop / no_bet_rate_stop_streak     | 4→**0**        |
| 2026w26 | stop / guardrail_streak                 | stop / no_bet_rate_stop_streak     | 5→**0**        |
| 2026w27 | stop / guardrail_streak                 | stop / no_bet_rate_stop_streak     | 6→**0**        |
| 2026w28 | stop / guardrail_streak                 | stop / no_bet_rate_stop_streak     | 7→**0**        |
| 2026w29 | stop / guardrail_streak                 | stop / no_bet_rate_stop_streak     | 8→**0**        |
| 2026w30 | stop / guardrail_streak                 | stop / no_bet_rate_stop_streak     | 9→**0**        |

---

## 3. 解釈

1. **F1 は解消した** — 偽の連敗連続による `rollback_guardrail_streak` は消えた。
2. **`stop` 表示は残る** — 主因は見送り率（`min_confidence_gap` 等）。次は診断案 **A4**（CAL-LIVE 連携）。
3. Gate 1 の採用ゲート（n_bets≥150）は別問題として未達のまま。

---

## 4. 再現

```bash
uv run pytest tests/unit/analysis/test_week_local_guardrail.py -q
uv run python scripts/ops/backfill_week_local_guardrail_mvp_weekly.py
```

---

## 5. 参照

- 診断: [`guardrail_streak_stop_diagnosis_20260730.md`](./guardrail_streak_stop_diagnosis_20260730.md)
- 運用閾値: [`operations-guide.md`](../../guide/operations-guide.md) §4.2.1

---

## 6. 更新履歴

| 日付       | 内容                   |
| ---------- | ---------------------- |
| 2026-07-30 | A1 実装 · バックフィル |
