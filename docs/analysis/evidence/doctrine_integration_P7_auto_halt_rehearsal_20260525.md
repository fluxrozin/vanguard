# Doctrine Integration P7 — auto-halt 4 トリガ Shadow 確認 — 2026-05-25

## 概要

Gate 1 通過条件「P7: auto-halt の 4 トリガが Shadow で正しく発火・非発火を判定できること」の層 B 証跡である。層 B リハーサル（12 週 prod/shadow）とユニットテストの両方で確認した。

## データソース

| 項目            | パス                                                                                       |
| --------------- | ------------------------------------------------------------------------------------------ |
| リハーサル JSON | `artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/gate1_rehearsal_20260525.json`    |
| 集計 JSON       | `artifacts/portfolio_sim_shadow/gate1_rehearsal_20260525/auto_halt_rehearsal_summary.json` |
| 再生成          | `uv run task analysis:summarize-doctrine-auto-halt-rehearsal`                              |
| ユニットテスト  | `tests/unit/analysis/test_auto_halt.py`                                                    |

## 4 トリガ定義（正本: `auto_halt.py`）

| トリガ                       | 条件                  | ステータス |
| ---------------------------- | --------------------- | ---------- |
| `consecutive_losses_20`      | 連敗 ≥ 20             | halt       |
| `rolling_50_roi_below_0_85`  | 直近 50 点 ROI < 0.85 | halt       |
| `rolling_100_drawdown_25pct` | 直近 100 点 DD < -25% | halt       |
| `weekly_roi_below_0_7`       | 当週 ROI < 0.7        | warn       |

## 層 B リハーサル集計

- チェック数: 24（12 週 × prod/shadow）
- halt: 8 レーン、warn: 2 レーン
- **4 halt トリガすべてリハーサル履歴で発火を確認**（`all_halt_triggers_observed: true`）
- warn トリガも w13 / w19 / w14 で確認（`warn_trigger_observed: true`）

### 代表週

| 週      | lane        | status | triggered                                            |
| ------- | ----------- | ------ | ---------------------------------------------------- |
| w12     | prod/shadow | halt   | `rolling_100_drawdown_25pct`                         |
| w18     | prod/shadow | halt   | `consecutive_losses_20`, `rolling_50_roi_below_0_85` |
| w19     | prod/shadow | warn   | `weekly_roi_below_0_7`                               |
| w14     | prod/shadow | halt   | 4 トリガすべて（合成履歴の重複発火例）               |
| w06–w11 | prod/shadow | active | （非発火確認）                                       |

## ユニットテスト

`tests/unit/analysis/test_auto_halt.py` で各トリガの閾値前後（19 vs 20 連敗、ROI 0.86 vs 0.84 等）を個別検証済み。合成履歴検証（`verify_synthetic_histories`）も PASS。

## 判定

**Gate 1 prep として P7 4 トリガの Shadow 判定能力を確認した。** 本番 forward（層 A）での発火は W1 以降の週次運用で継続監視する。

## 復帰手順

正本: `docs/guide/operations-guide.md` §4.3.4
