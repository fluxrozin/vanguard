# Doctrine Integration C#25 — BetTypeSpec Prod GO — 2026-06-02

## 概要

**案 C**（v1.1 multiplier + レース予算中立化）の **NAS 本番（keiba-lab.com）** への投入について、三者合議により **C25-GO-1〜4 を可決**した。

| 項目            | 状態                                                                                  |
| --------------- | ------------------------------------------------------------------------------------- |
| 合議パック      | [council pack](./doctrine_integration_bet_type_spec_prod_go_council_pack_20260602.md) |
| 議事録          | [minutes](./doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md)   |
| 決議票          | [ballot](./doctrine_integration_bet_type_spec_prod_go_council_ballot_20260602.md)     |
| 技術ゲート      | **充足**（層 B · WSL 再現 · Docker smoke · 合議直前 verify PASS）                     |
| NAS `.env` 反映 | **合議可決済み · 未実施**（運用責任者が NAS で実施）                                  |
| 実週 w23 目視   | **forward 監視**（C25-GO-2 waiver · DB 未到達）                                       |

---

## 合議

| 項目     | 内容                                                                                                                    |
| -------- | ----------------------------------------------------------------------------------------------------------------------- |
| 合議日   | **2026-06-02**                                                                                                          |
| 決議 ID  | **C25-GO-1**（Prod GO）/ **C25-GO-2**（w23 forward 監視）/ **C25-GO-3**（misconfig 禁止）/ **C25-GO-4**（週次レビュー） |
| 三者     | 運用・モデル・思想 — **すべて承認**                                                                                     |
| 採用経路 | **案 C のみ** — `SPEC=1` + `BUDGET_NEUTRAL=1`                                                                           |

---

## 技術受け入れ（合議前 · 充足済み）

| 証跡                                                                                              | 結果                                                                                                                  |
| ------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| [案 C 層 B](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)                    | `layer_b_pass=true` · 4/4 週                                                                                          |
| WSL 層 B 再現                                                                                     | `artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_wsl_pat_20260602/bet_type_spec_layer_b_summary.json` · **PASS** |
| [staging](./doctrine_integration_bet_type_spec_staging_20260602.md)                               | Docker `verify_bet_type_spec_staging` · **PASS**                                                                      |
| [案 C 採用合議](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) | 投入経路可決                                                                                                          |
| 合議直前 verify                                                                                   | `app:verify-bet-type-spec-staging` · **PASS**（2026-06-02）                                                           |

### 層 B サマリ（案 C · 再掲）

| week    | ROI PASS | DD PASS | total_bet Δ |
| ------- | -------- | ------- | ----------- |
| 2026w10 | ✅       | ✅      | 0           |
| 2026w11 | ✅       | ✅      | 0           |
| 2026w12 | ✅       | ✅      | 0           |
| 2026w13 | ✅       | ✅      | 0           |

pooled: ROI +0.3% · DD 非悪化 · `gate.layer_b_pass=true`

---

## 本番反映仕様（C25-GO-1 可決）

### 環境変数（正本）

| 変数                                    | prod 値 |
| --------------------------------------- | ------- |
| `VANGUARD_BET_TYPE_SPEC`                | `1`     |
| `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL` | `1`     |

**禁止**: `BUDGET_NEUTRAL=0` または `SPEC=1` のみ（C25-GO-3 可決）。

### 変更しないもの

- `configs/portfolio/budget_profile_5000_180000.toml`
- `artifacts/portfolio_opt/best_portfolio_config.toml`
- `kelly_fraction` / MILP / `ev_adj` 定義

### 適用経路

- 週次 `portfolio_simulator` / `milp_selector` — `apply_bet_type_spec_race_stake_profile`
- API 単券 — multiplier のみ（レース横断中立は Phase 2）

---

## NAS 実施手順（可決後 · 未実施）

```bash
# NAS 上（keiba-lab.com）
cd /path/to/vanguard

# 1. .env に追記
#    VANGUARD_BET_TYPE_SPEC=1
#    VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1

# 2. api 再デプロイ
docker compose up -d --build api --wait

# 3. コンテナ内検証
docker compose exec api \
  uv run python scripts/verify_bet_type_spec_staging.py --require-enabled
```

ロールバック: `.env` で `VANGUARD_BET_TYPE_SPEC=0` またはキー削除 → `docker compose up -d api`

---

## 実施記録（NAS 反映後に更新）

| 項目                | 値       |
| ------------------- | -------- |
| NAS `.env` 反映日時 | _未実施_ |
| api 再起動          | _未実施_ |
| コンテナ verify     | _未実施_ |
| 実施者              | _—_      |

---

## forward 監視（C25-GO-2）

| 項目     | 内容                                                      |
| -------- | --------------------------------------------------------- |
| 2026w23  | DB 0 行（2026-06-02）— [prep](./p0a_w23_prep_20260602.md) |
| 初回目視 | w23 P0-A 完走後の `mvp_weekly/2026w23.json` と bets CSV   |
| 異常時   | 即 rollback（§ロールバック）                              |

---

## 参照

- [prod GO council pack](./doctrine_integration_bet_type_spec_prod_go_council_pack_20260602.md)
- [prod GO council minutes](./doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md)
- [prod GO council ballot](./doctrine_integration_bet_type_spec_prod_go_council_ballot_20260602.md)
- [`operations-guide.md`](../../guide/operations-guide.md) §4.3.5
- [`optimization-design.md`](../../spec/optimization-design.md) §10.8.2.6
