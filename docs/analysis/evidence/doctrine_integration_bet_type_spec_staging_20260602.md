# Doctrine Integration C#25 — BetTypeSpec staging 投入 — 2026-06-02

## 概要

[案 C 採用合議](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) に従い、**staging レーン**へ案 C フラグを反映した。**NAS prod** は C25-GO-1（2026-06-02）で `.env` に `1 / 1` を反映済みである（[prod GO evidence](./doctrine_integration_bet_type_spec_prod_go_20260602.md)）。

> **追記（Prod GO 後）**: 当時の検証用 `docker-compose.staging-bet-type-spec.yml` は削除した。正本は **NAS `.env`** と **WSL `docker-compose.dev.yml`** のみ（[`operations-guide.md`](../../guide/operations-guide.md) §4.3.5）。

## 反映内容

| 対象                     | 内容                                                                                     |
| ------------------------ | ---------------------------------------------------------------------------------------- |
| `docker-compose.yml`     | `VANGUARD_BET_TYPE_SPEC` / `BUDGET_NEUTRAL` を `.env` から注入（**既定 0**）             |
| ~~staging compose~~      | **削除済** — 当時 api に 1/1 を固定していた検証用オーバーライド（2026-06-02 投入時のみ） |
| `docker-compose.dev.yml` | WSL dev api に **1 / 1**（ローカル Docker）                                              |
| `.env.example`           | 案 C 手順・検証タスクを追記                                                              |
| ローカル `.env`          | **prod 既定のまま (0)** — ホスト pytest 汚染を避ける。WSL Docker は `dev.yml` で 1/1     |

## 起動（現行）

```bash
# NAS 本番（.env に 1/1 · Prod GO 済み）
docker compose up -d --build api
docker compose exec api uv run python scripts/verify_bet_type_spec_staging.py --require-enabled

# WSL dev（`verify_bet_type_spec_staging.py` 反映のため api は --build 必須）
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build api
docker compose -f docker-compose.yml -f docker-compose.dev.yml exec api \
  uv run python scripts/verify_bet_type_spec_staging.py --require-enabled
```

**当時（2026-06-02 投入直後）**: `docker compose -f docker-compose.yml -f docker-compose.staging-bet-type-spec.yml` で同等の検証を行った。本番運用の正には使わなかった。

## 検証（投入直後）

```bash
# ホスト（一時 env · .env には書かない）
env VANGUARD_BET_TYPE_SPEC=1 VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1 \
  uv run task app:verify-bet-type-spec-staging

# 証跡 JSON
env VANGUARD_BET_TYPE_SPEC=1 VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1 \
  uv run python scripts/verify_bet_type_spec_staging.py --require-enabled \
  --output-json artifacts/monitoring/mvp_weekly/bet_type_spec_staging_verify_20260602.json
```

**完了条件（env）**: `staging_flags_on=true` · `race_neutral_smoke` で Σ 維持 + 形状変更。

## PAT（1 週目視）— 観察中

| 項目             | 内容                                                                                                                   |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------- |
| 開始             | 2026-06-02（本 evidence）                                                                                              |
| 対象             | 週次 portfolio / PRO 購入提案（`portfolio_bets` · 券種配分 · total_bet）                                               |
| 初回レビュー目安 | **2026w23** P0-A 完走後の週次 JSON / `mvp_weekly`                                                                      |
| 異常時           | `VANGUARD_BET_TYPE_SPEC=0` で即ロールバック（operations-guide §4.3.5）                                                 |
| prod GO          | [evidence](./doctrine_integration_bet_type_spec_prod_go_20260602.md) **C25-GO-1 完了**（2026-06-02 · NAS verify PASS） |

層 B（w10–w13）は案 C **PASS** 済み — [layer B](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)。PAT は **実運用レーン**での目視確認である。

## 参照

- [案 C 採用議事録](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md)
- [`operations-guide.md`](../../guide/operations-guide.md) §4.3.5
