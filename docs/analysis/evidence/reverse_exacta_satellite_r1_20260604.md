# Reverse Exacta Satellite — R1 Backtest

Status: **diagnostic_only · adoption 禁止**
Date: 2026-06-04
Phase: R1
Window: I5 D6 (`prepare_ev_redesign_pool` 既定)
Command: `uv run python scripts/run_reverse_exacta_satellite_r1.py --output-dir artifacts/reverse_exacta_satellite/r1_20260604 --max-races-per-window 0`

## Preconditions

| 項目              | 結果          |
| ----------------- | ------------- |
| Phase E t6 オッズ | PASS          |
| 補助払戻 CSV      | PASS          |
| 脚質 JOIN 率      | 1.0000 (PASS) |

## Summary (R1 purchased)

| metric                | value   |
| --------------------- | ------- |
| n_races_evaluated     | 2741    |
| n_races_purchased     | 59      |
| purchase_rate         | 0.0215  |
| ticket_roi            | 0.7610  |
| race_mean_profit_rate | -0.2390 |
| hit_rate              | 0.0339  |

## Gates (R1: G1–G4 + G5)

| Gate               | R1         |
| ------------------ | ---------- |
| G1 本線存在        | ON         |
| G2 E_reverse > 1   | ON         |
| G3 軸 1–3 人気除外 | ON         |
| G4 逃げ/先行のみ   | ON         |
| G5 stake           | 100 円固定 |

## T3 Gate comparison

| stage      | n_purchased | purchase_rate | ticket_roi |
| ---------- | ----------: | ------------: | ---------: |
| G1+G2 (R0) |        2741 |        1.0000 |     0.9167 |
| G1–G4 (R1) |          59 |        0.0215 |     0.7610 |

## T1 Axis popularity

| band       |   n | ticket_roi | hit_rate |
| ---------- | --: | ---------: | -------: |
| long_7plus |   8 |     2.2500 |   0.1250 |
| mid_4_6    |  51 |     0.5275 |   0.0196 |

## T2 Running style

| style |   n | ticket_roi | hit_rate |
| ----- | --: | ---------: | -------: |
| nige  |  16 |     0.0000 |   0.0000 |
| senko |  43 |     1.0442 |   0.0465 |

## T4 Hit payout distribution

- n_hits: 2
- p50: 2245.0000
- p90: 2601.0000
- max: 2690.0000

## Hypothesis judgment

- H1 (軸1–3人気購入0): PASS
- H2 (逃げ/先行 ROI): PASS
- H3 (購入率<5%): PASS

## Gate R partial (R1)

- GR-4 軸1–3購入0: PASS
- GR-5 差し/追込軸0: PASS

## Decision

- R1 完走 — R2 overlay 合議前。adoption 禁止継続。

## Artifacts

- `artifacts/reverse_exacta_satellite/r1_20260604/summary.json`
- `artifacts/reverse_exacta_satellite/r1_20260604/purchased_tickets.csv`
- `artifacts/reverse_exacta_satellite/r1_20260604/g12_pass_tickets.csv`
