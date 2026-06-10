# Phase T U4 — 標準失敗解剖 追加分解

## 要点

- **目的**: 期待的中 vs 実的中、悪化月の開催条件偏りを確認する。
- **結論**: status = **followup_complete**
- **焦点月**: 2025-10, 2026-01, 2026-02

## 1. 月次 期待的中 vs 実的中

| 月 | 買い目 | 期待的中 | 実的中 | gap | z | z<-2 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 2025-01 | 37 | 1.86 | 1 | -0.86 | -0.6480438951510384 |  |
| 2025-02 | 45 | 2.18 | 3 | 0.82 | 0.5747919902418793 |  |
| 2025-03 | 53 | 2.39 | 5 | 2.61 | 1.7316758999065667 |  |
| 2025-04 | 46 | 2.22 | 7 | 4.78 | 3.296981371204213 |  |
| 2025-05 | 59 | 2.95 | 4 | 1.05 | 0.6261563346714187 |  |
| 2025-06 | 54 | 2.57 | 6 | 3.43 | 2.1938835539000276 |  |
| 2025-07 | 63 | 3.07 | 10 | 6.93 | 4.071253071431334 |  |
| 2025-08 | 64 | 3.15 | 8 | 4.85 | 2.8093295161498535 |  |
| 2025-09 | 44 | 1.94 | 3 | 1.06 | 0.7789730857038294 |  |
| 2025-10 | 47 | 2.07 | 0 | -2.07 | -1.4736393476959835 |  |
| 2025-11 | 65 | 3.03 | 5 | 1.97 | 1.1628804384226286 |  |
| 2025-12 | 48 | 2.28 | 3 | 0.72 | 0.49043130650379824 |  |
| 2026-01 | 51 | 2.45 | 1 | -1.45 | -0.950082919923747 |  |
| 2026-02 | 46 | 2.32 | 1 | -1.32 | -0.8905006307870446 |  |

**判定**: z < -2 は未満だが、期待的中≧1.5で実的中0の月あり (2025-10)。的中ゼロの損失は大きい。ROIベースのサーキットブレーカーも併用する。

強アラート月 (z<-3): `[]`

## 2. 悪化月の開催条件

**悪化月サマリー（月別）**

[
  {
    "group": "2025-10",
    "n_bets": 47,
    "n_hits": 0,
    "total_bet_jpy": 60300,
    "total_profit_jpy": -60300,
    "roi": 0.0,
    "roi_pct": 0.0
  },
  {
    "group": "2026-01",
    "n_bets": 51,
    "n_hits": 1,
    "total_bet_jpy": 61100,
    "total_profit_jpy": -49600,
    "roi": 0.18821603927986907,
    "roi_pct": 18.821603927986907
  },
  {
    "group": "2026-02",
    "n_bets": 46,
    "n_hits": 1,
    "total_bet_jpy": 51500,
    "total_profit_jpy": -47100,
    "roi": 0.0854368932038835,
    "roi_pct": 8.54368932038835
  }
]

**買い目集中（悪化月内シェア上位）**

[
  {
    "dimension": "surface",
    "group": "turf",
    "n_bets_bad_months": 144,
    "share_of_bad_month_bets_pct": 100.0
  },
  {
    "dimension": "is_winter_season",
    "group": "True",
    "n_bets_bad_months": 144,
    "share_of_bad_month_bets_pct": 100.0
  },
  {
    "dimension": "is_local_venue",
    "group": "False",
    "n_bets_bad_months": 110,
    "share_of_bad_month_bets_pct": 76.38888888888889
  },
  {
    "dimension": "venue_label",
    "group": "京都",
    "n_bets_bad_months": 55,
    "share_of_bad_month_bets_pct": 38.19444444444444
  },
  {
    "dimension": "venue_label",
    "group": "東京",
    "n_bets_bad_months": 34,
    "share_of_bad_month_bets_pct": 23.61111111111111
  },
  {
    "dimension": "is_local_venue",
    "group": "True",
    "n_bets_bad_months": 34,
    "share_of_bad_month_bets_pct": 23.61111111111111
  },
  {
    "dimension": "grade_cd",
    "group": "E",
    "n_bets_bad_months": 26,
    "share_of_bad_month_bets_pct": 18.055555555555554
  },
  {
    "dimension": "venue_label",
    "group": "小倉",
    "n_bets_bad_months": 25,
    "share_of_bad_month_bets_pct": 17.36111111111111
  },
  {
    "dimension": "venue_label",
    "group": "中山",
    "n_bets_bad_months": 17,
    "share_of_bad_month_bets_pct": 11.805555555555555
  },
  {
    "dimension": "venue_label",
    "group": "新潟",
    "n_bets_bad_months": 9,
    "share_of_bad_month_bets_pct": 6.25
  },
  {
    "dimension": "grade_cd",
    "group": "L",
    "n_bets_bad_months": 8,
    "share_of_bad_month_bets_pct": 5.555555555555555
  },
  {
    "dimension": "venue_label",
    "group": "阪神",
    "n_bets_bad_months": 4,
    "share_of_bad_month_bets_pct": 2.7777777777777777
  }
]

## 3. サーキットブレーカー含意

- 悪化月の買い目集中: surface=turf(100.0%), is_winter_season=True(100.0%), is_local_venue=False(76.4%), venue_label=京都(38.2%), venue_label=東京(23.6%)。開催条件ゲートの候補を検討する。

JSON 正本: `artifacts/monitoring/phase_t_u4_standard_failure_followup_20260610.json`
