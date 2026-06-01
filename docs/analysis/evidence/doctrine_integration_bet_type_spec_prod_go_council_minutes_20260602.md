# Doctrine Integration C#25 — BetTypeSpec Prod GO 議事録 — 2026-06-02

**準備資料**: [prod GO council pack](./doctrine_integration_bet_type_spec_prod_go_council_pack_20260602.md)  
**決議票**: [prod GO council ballot](./doctrine_integration_bet_type_spec_prod_go_council_ballot_20260602.md)

---

## 開催情報

| 項目       | 内容                                                                                                                                            |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| 合議日時   | 2026-06-02                                                                                                                                      |
| セッション | **C#25 BetTypeSpec Prod GO 合議**（案 C · NAS keiba-lab.com env 投入）                                                                          |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**可決**）                                                                                    |
| 権限       | ユーザー指示により pack 推奨案を採用して合議を実施                                                                                              |
| 前提       | [案 C 採用合議](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md) · 層 B PASS · WSL 再現 · Docker smoke PASS    |
| 正本       | [`optimization-design.md`](../../spec/optimization-design.md) §10.8.2–§10.8.3 · [`operations-guide.md`](../../guide/operations-guide.md) §4.3.5 |

**Gate 1（層 A）**: 不要 — 本合議は env 投入のみ。forward 監視は C25-GO-2 で委ねる。

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 技術受け入れ（合議前 · 再確認）

| 証跡                                                                           | 結果                                                                                                                  |
| ------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------- |
| [案 C 層 B](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md) | `layer_b_pass=true` · 4/4 週 · total_bet Δ=0                                                                          |
| WSL 層 B 再現                                                                  | `artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_wsl_pat_20260602/bet_type_spec_layer_b_summary.json` · **PASS** |
| [staging](./doctrine_integration_bet_type_spec_staging_20260602.md)            | Docker `verify_bet_type_spec_staging` · **PASS**                                                                      |
| 合議直前 verify（2026-06-02）                                                  | `app:verify-bet-type-spec-staging` · `staging_flags_on=true` · `race_neutral_smoke` PASS                              |

### 否決案（再掲 · pack §3.1）

| 案  | 内容                                           | 不採用理由                         |
| --- | ---------------------------------------------- | ---------------------------------- |
| A   | w23 到達まで Prod GO 禁止                      | 層 B 4w + WSL 再現で技術ゲート充足 |
| B   | v1.1 のみ（NEUTRAL=0）で GO                    | 層 B FAIL · 採用合議で否決済み     |
| C   | staging compose オーバーライドを本番の正とする | GO 後は `.env` 明示を正とする      |

---

## 決議

| ID           | 論点                                                                                                       | 結果     |
| ------------ | ---------------------------------------------------------------------------------------------------------- | -------- |
| **C25-GO-1** | NAS prod で `VANGUARD_BET_TYPE_SPEC=1` + `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1` を有効化（**Prod GO**） | **可決** |
| **C25-GO-2** | 実週 **2026w23** PAT 目視を **forward 監視** に委ねる                                                      | **可決** |
| **C25-GO-3** | `NEUTRAL=0` のみの misconfig を **運用禁止** と明文化                                                      | **可決** |
| **C25-GO-4** | prod 反映後 1 週 · `mvp_weekly` / `portfolio_bets` 週次レビュー                                            | **可決** |

### C25-GO-1 補足

| 項目         | 内容                                                                                                   |
| ------------ | ------------------------------------------------------------------------------------------------------ |
| 採用経路     | **案 C のみ** — v1.1 multiplier + レース予算中立化                                                     |
| 反映         | NAS `.env` — 両キーを `1`                                                                              |
| 変更しない   | `configs/portfolio/*.toml` · `best_portfolio_config.toml` · `kelly_fraction` / MILP / `ev_adj`         |
| Prod GO 証跡 | [prod GO evidence](./doctrine_integration_bet_type_spec_prod_go_20260602.md)                           |
| 週次監視     | total_bet 急増（≈1.4×）→ misconfig 疑い · ROI rel Δ < −5% 2 週連続 → rollback 検討 · operations §4.3.5 |

### C25-GO-2 waiver 内容

| 項目     | 内容                                                                               |
| -------- | ---------------------------------------------------------------------------------- |
| 背景     | 2026w23 DB 0 行（2026-06-02 プローブ）— [p0a w23 prep](./p0a_w23_prep_20260602.md) |
| waiver   | staging PAT 1 週目視を **2026w23 P0-A 完走後の forward 週次** に委ねる             |
| 技術充足 | 層 B 4/4 週 + WSL 再現 + Docker smoke で受け入れ済み                               |

---

## 署名

三者合議により **C#25 BetTypeSpec 案 C の NAS prod 投入（C25-GO-1〜4）** を可決する（2026-06-02）。

- **NAS 反映**: 可（C25-GO-1 · 運用責任者が `.env` 更新後 api 再起動）
- **forward 初回目視**: w23 P0-A 完走後（C25-GO-2 waiver）

---

## フォローアップ

1. NAS `.env` 反映 — _未実施（合議可決後 · 運用責任者）_
2. `docker compose up -d --build api --wait` — _未実施_
3. コンテナ `verify_bet_type_spec_staging.py --require-enabled` — _未実施_
4. 2026w23 到達後: `mvp_weekly/2026w23.json` + bets CSV 初回目視
5. prod 反映後 1 週: 週次レビュー（C25-GO-4）

---

## 関連リンク

- [prod GO evidence](./doctrine_integration_bet_type_spec_prod_go_20260602.md)
- [案 C 採用議事録](./doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md)
- [P3 prod go（先例）](./doctrine_integration_P3_prod_go_20260527.md)
