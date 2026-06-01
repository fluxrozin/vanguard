# Doctrine Integration C#25 — BetTypeSpec Prod GO 合議準備パック — 2026-06-02

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                                                          |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **案 C**（v1.1 multiplier + レース予算中立化）の **keiba-lab.com（NAS prod）** への env 投入                                                                  |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                                                        |
| 正本   | Plan §5.1.6 · [`optimization-design.md`](../../spec/optimization-design.md) §10.8.2–§10.8.3 · [`operations-guide.md`](../../guide/operations-guide.md) §4.3.5 |
| 本書   | **合議前配布用**。決議は [prod GO evidence](./doctrine_integration_bet_type_spec_prod_go_20260602.md) に記録する                                              |
| 前提   | [案 C 採用合議](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md)（投入経路可決済み）                                         |

**スコープ外**

- `ev_adj` / MILP 目的関数への倍率織り込み（R&D）
- API 単券 `amount_jpy` のレース横断中立化（Phase 2）
- Optuna による multiplier 自動探索（本期禁止）
- **`SPEC=1` かつ `NEUTRAL=0`（v1.1 のみ）** — 運用経路として **禁止**

---

## 2. 背景 — なぜ Prod GO か

| 項目             | 内容                                                                                                                                                                    |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 初回 C#25        | 案 A 可決 — [minutes](./doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)                                                                          |
| v1 / v1.1 層 B   | **FAIL**（総購入膨張・DD 悪化）— [v1](./doctrine_integration_bet_type_spec_layer_b_20260602.md) · [v1.1](./doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md) |
| 案 C 設計・実装  | [design](./doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md)                                                                                      |
| 案 C 層 B        | **PASS** 4/4 週 — [layer B](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)                                                                          |
| WSL 再現         | **PASS** — `artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_wsl_pat_20260602/bet_type_spec_layer_b_summary.json`                                                   |
| WSL Docker smoke | **PASS** — [staging](./doctrine_integration_bet_type_spec_staging_20260602.md) · `bet_type_spec_staging_verify_20260602.json`                                           |
| 本番現状         | `VANGUARD_BET_TYPE_SPEC=0` / `BUDGET_NEUTRAL=0`（compose 既定）                                                                                                         |
| 実週 w23         | **DB 0 行**（2026-06-02）— forward 週次目視は **未到達**（下記 waiver 案）                                                                                              |

**合議の位置づけ**: 層 B 4 週 PASS と WSL 再現を根拠に、**NAS prod api の env のみ** ON を可決する。TOML の `kelly_fraction` 等は **変更しない**。

---

## 3. 決議事項一覧

| ID           | 論点                                                                                                       | 推奨案   | 根拠                                          |
| ------------ | ---------------------------------------------------------------------------------------------------------- | -------- | --------------------------------------------- |
| **C25-GO-1** | NAS prod で `VANGUARD_BET_TYPE_SPEC=1` + `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1` を有効化（**Prod GO**） | **可決** | 案 C 層 B PASS · WSL 再現 · ロールバック §4.4 |
| **C25-GO-2** | 実週 **2026w23** PAT 目視を **forward 監視** に委ねる                                                      | **可決** | DB 未到達；技術受け入れは層 B + WSL で充足    |
| **C25-GO-3** | `NEUTRAL=0` のみの misconfig を **運用禁止** と明文化                                                      | **可決** | v1.1 層 B FAIL · 採用合議どおり               |
| **C25-GO-4** | prod 反映後 1 週 · `mvp_weekly` / `portfolio_bets` 週次レビュー                                            | **可決** | operations §4.3.5 監視                        |

### 3.1 否決案

| 案  | 内容                                                                 | 不採用理由                                                                                   |
| --- | -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| A   | w23 到達まで Prod GO 禁止                                            | 層 B 4w + WSL 再現で技術ゲート充足；P1/P3 前倒し GO 先例                                     |
| B   | v1.1 のみ（NEUTRAL=0）で GO                                          | 層 B FAIL · 採用合議で否決済み                                                               |
| C   | `docker-compose.staging-bet-type-spec.yml` を本番 compose に常時併用 | ファイル名は staging 専用；**GO 後は `.env` 明示**を正とする（当時の compose は **削除済**） |

---

## 4. 本番反映仕様（C25-GO-1 可決時）

### 4.1 変更対象（NAS · git 管理外）

| 対象                                                 | 変更                                                                          |
| ---------------------------------------------------- | ----------------------------------------------------------------------------- |
| NAS リポジトリ直下 `.env`                            | `VANGUARD_BET_TYPE_SPEC=1` · `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1` を追加 |
| `docker-compose.yml`                                 | **変更不要**（既に `${VANGUARD_BET_TYPE_SPEC:-0}` を api に注入）             |
| `configs/portfolio/*.toml`                           | **変更しない**                                                                |
| `artifacts/portfolio_opt/best_portfolio_config.toml` | **変更しない**                                                                |

**本番の正**: NAS `.env` の `1 / 1` のみ。当時の検証用 `docker-compose.staging-bet-type-spec.yml` は **削除済**（keiba-lab 本番運用の正にしない方針は維持）。

### 4.2 可決後手順（運用責任者）

```bash
# NAS 上（keiba-lab.com）
cd /path/to/vanguard

# 1. .env に追記（既存キーが 0 なら上書き）
#    VANGUARD_BET_TYPE_SPEC=1
#    VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1

# 2. api 再デプロイ
docker compose up -d --build api --wait

# 3. コンテナ内検証
docker compose exec api \
  uv run python scripts/verify_bet_type_spec_staging.py --require-enabled

# 4. ヘルス
curl -s -o /dev/null -w '%{http_code}\n' "http://127.0.0.1:${VANGUARD_UI_PORT:-8000}/health"

# 5. prod GO 証跡の「反映完了」節を更新（合議日・実施者）
```

### 4.3 週次監視（Prod GO 後）

| 指標                     | 閾値 / アクション                                                                           |
| ------------------------ | ------------------------------------------------------------------------------------------- |
| 週次 `total_bet` vs 前週 | 案 C 以前の v1.1 ON に比べ急増（約 1.4×）したら misconfig（NEUTRAL=0）を疑う                |
| 層 B 同等                | ROI rel Δ < −5% が 2 週連続 → rollback 検討                                                 |
| max_drawdown             | 前週比悪化が 2 週連続 → rollback 検討                                                       |
| **2026w23 到達後**       | 初回 forward 週の `mvp_weekly` + bets CSV 目視 — [p0a w23 prep](./p0a_w23_prep_20260602.md) |

### 4.4 ロールバック

1. NAS `.env` から両キーを削除するか `VANGUARD_BET_TYPE_SPEC=0` に設定
2. `docker compose up -d api`（再起動）
3. 週次 portfolio が OFF 水準に戻ることを `rerun-portfolio-audit-week` で確認（任意）
4. **復帰**: 三者合議のみ（operations-guide §4.3.4）

---

## 5. 層 B 根拠（再掲）

| 指標                    | v1.1（NEUTRAL=0） | **案 C（NEUTRAL=1）**  |
| ----------------------- | ----------------- | ---------------------- |
| 4週 total_bet vs OFF    | 約 1.44×          | **1.00×**              |
| 週次 PASS               | 1/4               | **4/4**                |
| pooled DD               | FAIL              | **PASS**               |
| WSL 再現 `layer_b_pass` | —                 | **true**（2026-06-02） |

正本: `artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_neutral_20260602/bet_type_spec_layer_b_summary.json`

---

## 6. 合議後チェックリスト

- [x] C25-GO-1〜4 可決 — [minutes](./doctrine_integration_bet_type_spec_prod_go_council_minutes_20260602.md) · [ballot](./doctrine_integration_bet_type_spec_prod_go_council_ballot_20260602.md)（**2026-06-02**）
- [ ] NAS `.env` 反映 + api 再起動
- [ ] `verify_bet_type_spec_staging.py --require-enabled` PASS（NAS コンテナ）
- [x] [prod GO evidence](./doctrine_integration_bet_type_spec_prod_go_20260602.md) に合議結果・実施日を記録
- [x] checklist §4.29 prod GO 合議 → [x]
- [x] execution-backlog C#25 prod GO 合議 → 可決

---

## 7. 参照

- [案 C 採用議事録](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md)
- [案 C 層 B](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)
- [staging](./doctrine_integration_bet_type_spec_staging_20260602.md)
- [P3 prod go pack（先例）](./doctrine_integration_P3_prod_go_council_pack_20260527.md)
