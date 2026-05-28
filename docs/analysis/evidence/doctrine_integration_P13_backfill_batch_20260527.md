# Doctrine Integration P13 — doctrine_alignment 週次 backfill バッチ — 2026-05-27

## 概要

層 B 向けに、既存 prod 週次 JSON + `*_portfolio_bets.csv` がある週へ `doctrine_alignment` / `zone_share` を idempotent 再追記した。

## 実行

```bash
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  uv run task analysis:backfill-doctrine-alignment-weekly -- --week-label <2026wNN>
```

## 結果

| week_label | json | portfolio_bets | 結果   | hit_rate_verdict |
| ---------- | ---- | -------------- | ------ | ---------------- |
| 2026w06    | Y    | Y              | **ok** | normal           |
| 2026w07    | Y    | Y              | **ok** | normal           |
| 2026w08    | Y    | Y              | **ok** | normal           |
| 2026w09    | Y    | Y              | **ok** | normal           |
| 2026w10    | Y    | Y              | **ok** | normal           |
| 2026w11    | Y    | Y              | **ok** | below_low        |
| 2026w12    | Y    | Y              | **ok** | below_low        |
| 2026w13    | Y    | Y              | **ok** | below_low        |
| 2026w14    | Y    | Y              | **ok** | below_low        |
| 2026w18    | Y    | Y              | **ok** | below_low        |
| 2026w19    | Y    | Y              | **ok** | normal           |
| 2026w20    | Y    | Y              | **ok** | above_high       |
| 2026w21    | Y    | Y              | **ok** | below_low        |

**所見**: w06–w14 / w18–w21 は 13 週すべて `available=true` で再追記完了。w06–w10 は [Option B 修復](./doctrine_integration_w06_w10_artifacts_remediation_20260527.md)（2026-05-27）で canonical portfolio 生成後に backfill 済み。

## 参照

- [P13 merge_go](./doctrine_integration_P13_20260525.md)
- `scripts/backfill_doctrine_alignment_weekly.py`

## 追補（2026-05-28）

backfill した `doctrine_alignment` は **`V2DoctrineAlignmentPanel`** で `/pro` / Dev `/dev/pro` から参照する（専用 `/pro/doctrine` は廃止）— [dashboard integration](./doctrine_integration_P13_dashboard_integration_20260528.md)
