# P0-B.1 / Doctrine W1 — データ到達待ちプローブ — 2026-05-26

## 概要

優先キュー 3・4（P0 `2026w22`・Doctrine 層 A W1 `2026w23`）の実行前 DB 到達確認である。

## プローブ結果

| 週ラベル | 期間              | DB 出走行 | 実行                         |
| -------- | ----------------- | --------- | ---------------------------- |
| 2026w22  | 2026-05-25〜05-31 | **0**     | **中止**（P0-B.1 保留）      |
| 2026w23  | 2026-06-01〜06-07 | **0**     | **中止**（Doctrine W1 保留） |

## コマンド（到達後）

```bash
# 到達確認
uv run task analysis:probe-doctrine-forward-weeks

# P0 w22
WEEK_LABEL=2026w22 TEST_END=2026-05-31 WEEK_PROBE_START=2026-05-25 WEEK_PROBE_END=2026-05-31 \
  bash scripts/ops/p0a_w21_full_chain.sh 2>&1 | tee logs/p0a_w22_$(date +%Y%m%d).log

# Doctrine W1
bash scripts/run_doctrine_layer_a_weekly.sh 2026w23
```

プローブ出力: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`

## 次トリガ

- w22: 2026w22 週の JRA 出走が DB に反映された時点（目安: 週末開催後）
- w23: 2026-06-01 以降のレースデータ到達後

## 再プローブ（2026-05-28）

| 週ラベル | DB 出走行 | 実行                    |
| -------- | --------- | ----------------------- |
| 2026w22  | **0**     | **保留**（P0-B.1）      |
| 2026w23  | **0**     | **保留**（Doctrine W1） |

一括消化: [lane1_lane2 batch](doctrine_integration_lane1_lane2_batch_20260528.md) / [pre-data-wait batch](doctrine_integration_pre_data_wait_ops_batch_20260528c.md)（**2026-05-28T07:55 UTC** 再プローブ）。プローブ JSON に `p0_week` / `p0_ready` を追加済み。

## 再プローブ（2026-06-01）

| 週ラベル | DB 出走行（2026-05-25..05-31） | 実行                                           |
| -------- | ------------------------------ | ---------------------------------------------- |
| 2026w22  | **0**                          | **保留**（P0-B.1）。OTP 運用締めバッチ後も未変 |

参照: [`otp_ops_recommended_sequence_20260601.md`](otp_ops_recommended_sequence_20260601.md)
