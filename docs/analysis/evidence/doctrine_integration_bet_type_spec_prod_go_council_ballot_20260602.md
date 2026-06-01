# Doctrine Integration C#25 — BetTypeSpec Prod GO 決議票 — 2026-06-02

**準備資料**: [prod GO council pack](./doctrine_integration_bet_type_spec_prod_go_council_pack_20260602.md)  
**正式議事録**: [prod GO council minutes](./doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md)

---

## 開催情報

| 項目        | 記入                                               |
| ----------- | -------------------------------------------------- |
| セッション  | **C#25 BetTypeSpec Prod GO 合議**（案 C NAS 投入） |
| 合議日時    | 2026-06-02                                         |
| 場所 / 手段 | 三者合議（ユーザー指示 · pack 推奨案採用）         |
| 議事録作成  | 本ファイル + minutes                               |

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議票

| ID           | 論点                                                                                                       | 可決 / 否決 | 備考                          |
| ------------ | ---------------------------------------------------------------------------------------------------------- | ----------- | ----------------------------- |
| **C25-GO-1** | NAS prod で `VANGUARD_BET_TYPE_SPEC=1` + `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1` を有効化（**Prod GO**） | **可決**    | 案 C のみ · TOML 変更なし     |
| **C25-GO-2** | 実週 **2026w23** PAT 目視を **forward 監視** に委ねる                                                      | **可決**    | DB 未到達 · 層 B + WSL で充足 |
| **C25-GO-3** | `NEUTRAL=0` のみの misconfig を **運用禁止** と明文化                                                      | **可決**    | v1.1 層 B FAIL                |
| **C25-GO-4** | prod 反映後 1 週 · `mvp_weekly` / `portfolio_bets` 週次レビュー                                            | **可決**    | operations §4.3.5             |

### C25-GO-1 条件（可決）

| 項目          | 記入                                                                                                                                                                        |
| ------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 反映先        | NAS リポジトリ直下 `.env`（git 管理外）                                                                                                                                     |
| 環境変数      | `VANGUARD_BET_TYPE_SPEC=1` · `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`                                                                                                      |
| 根拠 evidence | [案 C 層 B PASS](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md) · WSL 再現 · [staging verify](./doctrine_integration_bet_type_spec_staging_20260602.md) |
| Prod GO 証跡  | [prod GO evidence](./doctrine_integration_bet_type_spec_prod_go_20260602.md)                                                                                                |
| ロールバック  | `.env` で `VANGUARD_BET_TYPE_SPEC=0` またはキー削除 → `docker compose up -d api`（operations §4.3.5）                                                                       |

**使用しない**: `docker compose -f docker-compose.yml -f docker-compose.staging-bet-type-spec.yml` を keiba-lab 本番運用の正としない。

---

## 署名

| 役割         | 日付       |
| ------------ | ---------- |
| 運用責任者   | 2026-06-02 |
| モデル責任者 | 2026-06-02 |
| 思想責任者   | 2026-06-02 |

---

## 事後反映

- [ ] NAS `.env` 反映 + api 再起動
- [ ] コンテナ `verify_bet_type_spec_staging.py --require-enabled` PASS
- [x] [prod GO evidence](./doctrine_integration_bet_type_spec_prod_go_20260602.md) 合議結果更新
- [x] checklist §4.29 prod GO 合議 → [x]
- [x] execution-backlog C#25 prod GO 合議 → 可決
