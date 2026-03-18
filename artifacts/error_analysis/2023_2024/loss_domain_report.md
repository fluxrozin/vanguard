# 2023-2024 敗北ドメイン分析

- source_run: `artifacts/backtest/profitability_estimation_stage2_operation_neutral_hold_v55_2023_2024_v1/20260306-231951`
- n_bets: `350`
- big_dd_days: `6`

## 負けやすい条件(候補)

- `month=2`: roi=0.259, profit_per_bet=-3.70, n=37
- `month=9`: roi=0.500, profit_per_bet=-2.50, n=37
- `venue_code=10`: roi=0.525, profit_per_bet=-2.38, n=69
- `month=8`: roi=0.594, profit_per_bet=-2.03, n=32
- `venue_code=05`: roi=0.621, profit_per_bet=-1.90, n=29
- `popularity_band=pop4_6`: roi=0.678, profit_per_bet=-1.61, n=114
- `venue_code=06`: roi=0.688, profit_per_bet=-1.56, n=58
- `odds_band=5to10`: roi=0.694, profit_per_bet=-1.53, n=105
- `month=12`: roi=0.697, profit_per_bet=-1.52, n=30
- `venue_code=01`: roi=0.708, profit_per_bet=-1.46, n=24
- `ev_band=ev_high`: roi=0.806, profit_per_bet=-0.97, n=162
- `odds_band=10to20`: roi=0.813, profit_per_bet=-0.93, n=84

## 勝ちやすい条件(候補)

- `month=1`: roi=1.033, profit_per_bet=+0.16, n=110
- `venue_code=08`: roi=1.045, profit_per_bet=+0.22, n=69
- `odds_band=lt3`: roi=1.092, profit_per_bet=+0.46, n=36
- `month=7`: roi=1.527, profit_per_bet=+2.63, n=41
- `popularity_band=pop7_9`: roi=1.548, profit_per_bet=+2.74, n=21
