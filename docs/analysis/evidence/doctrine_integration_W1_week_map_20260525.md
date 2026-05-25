# Doctrine Integration W1 週ラベル対応表 — 2026-05-25

## 概要

Plan W1 起算（2026-06-01）と ISO 週ラベル（`2026wWW`）の対応を固定する。層 A forward の Gate 1 カウントは本表の週ラベルを正本とする。

## 対応表

| Doctrine 週 | カレンダー目安 | ISO 週ラベル | week_start | week_end   | Gate / Phase        |
| ----------- | -------------- | ------------ | ---------- | ---------- | ------------------- |
| W1          | 2026-06-01〜   | **2026w23**  | 2026-06-01 | 2026-06-07 | 層 A 開始・P13 初回 |
| W2          | 2026-06-08〜   | **2026w24**  | 2026-06-08 | 2026-06-14 | P4 記録のみ         |
| W3          | 2026-06-15〜   | **2026w25**  | 2026-06-15 | 2026-06-21 | P1 半移行準備       |
| W4          | 2026-06-22〜   | **2026w26**  | 2026-06-22 | 2026-06-28 | **Gate 1 合議**     |

**根拠**: `2026w20.json` の `traceability.target_week`（2026-05-11..17）から ISO 週を連続カウント。

## 層 A 実行（W1 到達後）

```bash
# preflight（W1 前でも可）
uv run task analysis:check-doctrine-w1-preflight

# 層 A 週次（例: W1 = 2026w23）
bash scripts/run_doctrine_layer_a_weekly.sh 2026w23

# Gate 1 forward 進捗
uv run task analysis:check-doctrine-gate1-forward
```

出力: `artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json`

## 現状（2026-05-25）

| 項目                      | 状態                                        |
| ------------------------- | ------------------------------------------- |
| w23–w26 prod 週次 JSON    | ⏳ 未到達（データ到達後に実行）             |
| preflight                 | ✅ `scripts/check_doctrine_w1_preflight.py` |
| 層 A オーケストレーション | ✅ `scripts/run_doctrine_layer_a_weekly.sh` |
