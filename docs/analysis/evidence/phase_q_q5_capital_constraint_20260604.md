# Phase Q Q5 — 資金制約 BT

- generated_at: `2026-06-04T16:44:35.666251+00:00`
- OOF: c8 LOO 校正 (c8_race_wise_popularity_band)

## 1. ルール (baseline · G-Q6 前提)

| 項目         | 値                                         |
| ------------ | ------------------------------------------ |
| 初期資金     | 100000 円                                  |
| 追加入金     | 禁止                                       |
| 残高不足     | レース購入額 > 残高 → **そのレース見送り** |
| 破産定義     | 残高 < 100 円 → 以降停止                   |
| 日次損失上限 | なし                                       |
| 連敗停止     | なし                                       |

## 2. optional guards (sensitivity · 未採用)

- sensitivity のみ · 日次損失率 -30% または連敗 5 レースで当日停止
- adopted_for_g_q6: **False**

## 3. 五束比較 (fixed 10万 DD vs 資金制約)

| プリセット | fixed Max DD | constrained Max DD | 最小残高 | 期末残高 | 破産 | 不足見送りレース |
| ---------- | -----------: | -----------------: | -------: | -------: | ---- | ---------------: |
| 標準       |     -123.70% |            -99.91% |      180 |      180 | No   |              298 |
| 保守       |     -105.88% |            -99.93% |       70 |       70 | Yes  |                0 |
| 分散       |     -583.01% |            -99.98% |       20 |       20 | Yes  |              230 |
| 積極       |     -174.98% |            -99.94% |       70 |       70 | Yes  |                0 |
| 勝負       |     -198.04% |           -100.00% |        0 |        0 | Yes  |               24 |

## 4. 破綻サマリ

- any_bankrupt: **True**
- bankrupt_presets: `['conservative', 'diversified', 'aggressive', 'gamble']`
- G-Q6 precheck (no_bankruptcy): **False**

## 5. 再現

```bash
uv run task analysis:run-phase-q5-capital-batch
```

- L1=c8 固定 · L4=Q4 プロファイル · eval 窓のみ
- fixed_reference_max_drawdown は 10 万円起点・無制約累積 (現行 BT 方式)
- eval 窓 ROI は採用根拠にしない (Q6 holdout 待ち)
