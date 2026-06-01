# Doctrine Integration C#25 — BetTypeSpec staging 投入 — 2026-06-02

## 概要

[案 C 採用合議](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) に従い、**staging レーン**へ案 C フラグを反映した。本番（prod）compose 単体では **既定 OFF** のままである。

## 反映内容

| 対象                                       | 内容                                                                                        |
| ------------------------------------------ | ------------------------------------------------------------------------------------------- |
| `docker-compose.yml`                       | `VANGUARD_BET_TYPE_SPEC` / `BUDGET_NEUTRAL` を `.env` から注入（**既定 0**）                |
| `docker-compose.staging-bet-type-spec.yml` | api に **1 / 1** を固定（staging 専用オーバーライド）                                       |
| `docker-compose.dev.yml`                   | WSL dev api に **1 / 1**（ローカル Docker = staging レーン）                                |
| `.env.example`                             | 案 C 手順・検証タスクを追記                                                                 |
| ローカル `.env`                            | **prod 既定のまま (0)** — ホスト pytest 汚染を避ける。staging は compose オーバーライドのみ |

## 起動（staging）

```bash
# NAS / staging（本番 compose + staging オーバーライド）
docker compose -f docker-compose.yml -f docker-compose.staging-bet-type-spec.yml up -d --build api

# WSL dev（`verify_bet_type_spec_staging.py` 反映のため api は --build 必須）
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build api

docker compose -f docker-compose.yml -f docker-compose.dev.yml exec api \
  uv run python scripts/verify_bet_type_spec_staging.py --require-enabled
```

**prod**: `docker-compose.staging-bet-type-spec.yml` を **使わない**。`.env` も **0 / 未設定** を維持する。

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

| 項目             | 内容                                                                                                                              |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 開始             | 2026-06-02（本 evidence）                                                                                                         |
| 対象             | 週次 portfolio / PRO 購入提案（`portfolio_bets` · 券種配分 · total_bet）                                                          |
| 初回レビュー目安 | **2026w23** P0-A 完走後の週次 JSON / `mvp_weekly`                                                                                 |
| 異常時           | `VANGUARD_BET_TYPE_SPEC=0` で即ロールバック（operations-guide §4.3.5）                                                            |
| prod GO          | [minutes](./doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md) **可決**（2026-06-02）— NAS `.env` **未反映** |

層 B（w10–w13）は案 C **PASS** 済み — [layer B](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)。PAT は **実運用レーン**での目視確認である。

## 参照

- [案 C 採用議事録](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md)
- [`operations-guide.md`](../../guide/operations-guide.md) §4.3.5
