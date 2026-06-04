# Reverse Exacta Satellite — R0 Backtest

Status: **diagnostic_only · adoption 禁止**
Date: 2026-06-04
Phase: R0
Window: I5 D6 (`prepare_ev_redesign_pool` 既定)
Command: `uv run python scripts/run_reverse_exacta_satellite_r0.py --output-dir artifacts/reverse_exacta_satellite/r0_20260604 --max-races-per-window 0`

## Preconditions (checklist 0.4 / 0.5)

| 項目              | 結果  |
| ----------------- | ----- |
| Phase E t6 オッズ | PASS  |
| 補助払戻 CSV      | PASS  |
| pool 行数         | 43767 |

## Summary

| metric                | value   |
| --------------------- | ------- |
| n_races_evaluated     | 2741    |
| n_races_purchased     | 2741    |
| purchase_rate         | 1.0000  |
| ticket_roi            | 0.9167  |
| race_mean_profit_rate | -0.0833 |
| hit_rate              | 0.0591  |

## Gates (R0: G1 + G2 only)

| Gate             | R0         |
| ---------------- | ---------- |
| G1 本線存在      | ON         |
| G2 E_reverse > 1 | ON         |
| G3 人気          | OFF        |
| G4 脚質          | OFF        |
| G5 stake         | 100 円固定 |

## Payout dependency (参考 · GR-6)

- baseline ticket_roi: 0.9167
- exclude top-1 hits ticket_roi: 0.8858
- exclude top-5 hits ticket_roi: 0.7813

## Post-hoc segments (軸人気 · G3 OFF)

| band       |    n | ticket_roi | hit_rate |
| ---------- | ---: | ---------: | -------: |
| fav_1_3    | 2634 |     0.9369 |   0.0607 |
| long_7plus |   18 |     1.0000 |   0.0556 |
| mid_4_6    |   89 |     0.3022 |   0.0112 |

## Decision

- Gate R 仮判定: **R0 完了** — R1 合議で脚質/人気ゲート着手可否を判断
- adoption / 本番配線: **禁止**

## Artifacts

- `artifacts/reverse_exacta_satellite/r0_20260604/summary.json`
- `artifacts/reverse_exacta_satellite/r0_20260604/purchased_tickets.csv`
