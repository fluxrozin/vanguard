# Reverse Exacta Satellite — R2 Backtest

Status: **diagnostic_only · adoption 禁止**
Date: 2026-06-04
Phase: R2
Window: I5 D6 (`prepare_ev_redesign_pool` 既定)
Command: `uv run python scripts/run_reverse_exacta_satellite_r2.py --output-dir artifacts/reverse_exacta_satellite/r2_20260604 --max-races-per-window 0`

## Preconditions

| 項目              | 結果          |
| ----------------- | ------------- |
| Phase E t6 オッズ | PASS          |
| 補助払戻 CSV      | PASS          |
| 脚質 JOIN 率      | 1.0000 (PASS) |

## Preset overlay (main + satellite)

| preset       | main_roi | satellite_roi | overlay_roi | delta_race_mean | sat_purchase_rate |  GR3 |
| ------------ | -------: | ------------: | ----------: | --------------: | ----------------: | ---: |
| standard     |   0.7466 |        0.9968 |      0.7468 |          0.0008 |            0.0243 | PASS |
| conservative |   0.8664 |             — |      0.8664 |          0.0000 |                 — | PASS |
| diversified  |   0.8538 |             — |      0.8538 |          0.0000 |                 — | PASS |
| aggressive   |   0.8991 |             — |      0.8991 |          0.0000 |                 — | PASS |
| gamble       |   0.8064 |        0.8804 |      0.8065 |         -0.0002 |            0.0195 | FAIL |

## Gate R partial (R2)

- GR-1 本線 stake 不変: PASS
- GR-3 overlay Δ race_mean >= 0: FAIL
- GR-6 satellite top-N 除外 ROI: FAIL

## Satellite payout dependency (GR-6 参考)

- baseline satellite ticket_roi: 0.9244

## Decision

- R2 完走 — Gate R 合議 **不採用**（[`reverse_exacta_satellite_gate_r_20260604.md`](./reverse_exacta_satellite_gate_r_20260604.md)）

## Artifacts

- `artifacts/reverse_exacta_satellite/r2_20260604/summary.json`
- `artifacts/reverse_exacta_satellite/r2_20260604/overlay_by_preset.csv`
- `artifacts/reverse_exacta_satellite/r2_20260604/satellite_purchased_tickets.csv`
