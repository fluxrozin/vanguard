# Doctrine Integration — 層 A forward 週マップ前倒し — 2026-05-25

## 概要

Plan 既定 W1=2026w23 は予測 CSV 未到達のため、**データ到達済み週**で層 A 2 週評価を前倒しする。

## 変更（合議メモ・実装正本）

| Doctrine 週 | 旧      | 新          | 期間              |
| ----------- | ------- | ----------- | ----------------- |
| W1          | 2026w23 | **2026w19** | 2026-05-04〜05-10 |
| W2          | 2026w24 | **2026w20** | 2026-05-11〜05-17 |
| W3          | 2026w25 | （保留）    | —                 |
| W4          | 2026w26 | （保留）    | —                 |

**コード正本**: `src/vanguard/analysis/doctrine_layer_a_config.py` の `DOCTRINE_FORWARD_WEEKS`

## 規律

- 層 B リハーサル（w10–w13 等）とは別週であり、混在しない
- **§10 #22 可決（2026-05-28）**: 本試行は **層 B+ 観測 replay** に分類。Gate 正式 §A には使用しない — [S10-22 minutes](./doctrine_integration_s10_22_layer_b_plus_council_minutes_20260528.md)
- ⅛ Kelly Prod GO（2026-05-25）**以降**に `run_doctrine_layer_a_weekly.sh` で再実行し、週次 JSON を上書きする
- 採用ゲート `n_bets ≥ 150` は緩めない。過去週は件数不足の可能性あり → Gate 1 正式は **件数を満たす週が揃うまで**セッション B を延期しうる

## 再実行結果（2026-05-25、⅛ Kelly prod）

| 週  | n_bets | roi_proxy | 採用ゲート | P1 shadow | 備考                                   |
| --- | ------ | --------- | ---------- | --------- | -------------------------------------- |
| w19 | 5      | 1.46      | ❌         | ❌        | weekly ROI warn（halt 未発火）         |
| w20 | 5      | 1.14      | ❌         | ❌        | rolling_50 ROI halt 発火（監査は継続） |

- `gate1_forward_status.json`: prod forward **2/2**、zone_share anchor 内 **2/2**
- Gate 1 セッション B は **採用ゲート（n_bets ≥ 150）未達**のため延期
- 正式 forward は **2026w23 到達後**の再評価を推奨（予測 CSV 到達週）

## 復帰（2026-05-25・選択肢 1）

前倒しは **観測試行のみ**とし、正式週マップは Plan 正本 **W1=2026w23, W2=2026w24** に復帰した。

- 決定記録: [forward_week_revert](./doctrine_integration_forward_week_revert_20260525.md)
- 実装: `doctrine_layer_a_config.py` を w23/w24 に戻した
