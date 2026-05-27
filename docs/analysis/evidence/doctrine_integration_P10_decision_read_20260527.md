# Doctrine Integration P10 — DECISION READ 01–04 配線 — 2026-05-27

## 概要

Plan §5.10.4 / Vol.II §05 の 4 DECISION READ（展開負け巻き返し・不利明け信頼・気配負け警戒・馬場負け巻き返し）を Decision 層 boost / penalty として実装した。

## 実装

| 項目       | 内容                                                                |
| ---------- | ------------------------------------------------------------------- |
| モジュール | `src/vanguard/analysis/decision_prev_loss_read.py`                  |
| スコア配線 | `decision_scorer.score_predictions(..., apply_prev_loss_read=True)` |
| 単体テスト | `tests/unit/analysis/test_decision_prev_loss_read.py`               |

## READ 定義（Vol.II §05）

| READ                | 条件                                          | delta |
| ------------------- | --------------------------------------------- | ----- |
| 01 展開負け巻き返し | `prev_loss_pace` + 今回ハイペース期待低       | +0.05 |
| 02 不利明け信頼     | `prev_loss_trouble` + 前走 5 着以下           | +0.04 |
| 03 気配負け警戒     | `prev_loss_condition` + 馬体重 z 悪化         | −0.08 |
| 04 馬場負け巻き返し | `prev_loss_track_bias` + 馬場改善 / bias 信号 | +0.03 |

寄与合計は **0.12** で cap（Pre-Off 0.20 cap とは独立）。

## 検証

```bash
uv run pytest tests/unit/analysis/test_decision_prev_loss_read.py -v
```

## 備考

- P9 race-meta READ 01/02（`decision_race_meta_wiring.py`）とは **別番号**。
- 本番 `decision_score_threshold > 0` 反映前の Shadow 配線。Layer1 母艦は counts-only 維持。
