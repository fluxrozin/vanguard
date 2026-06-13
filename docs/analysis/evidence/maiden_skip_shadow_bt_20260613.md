# 新馬戦明示除外 Shadow BT

- generated_at: 2026-06-13T10:04:16.827031+00:00
- policy: skip_maiden_races_enabled=true → RACE_TYPE_SKIP (eligibility_cd=701)

## 比較 (combined eval 窓)

| 区分                | n_bets |    ROI | 新馬レース数 | 新馬 BET | race_type_skip(新馬) |
| ------------------- | -----: | -----: | -----------: | -------: | -------------------: |
| baseline (除外 OFF) |   1819 | 1.2679 |          505 |      183 |                    0 |
| variant (除外 ON)   |   1546 | 1.2552 |          505 |        0 |                  505 |

## 差分

- n_bets Δ: -273
- ROI Δ (pp): -1.28
- 新馬 BET 削減: 183
- 新馬 race_type_skip 増: 505
