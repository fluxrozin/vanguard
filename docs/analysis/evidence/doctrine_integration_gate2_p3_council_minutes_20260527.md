# Doctrine Integration Gate 2 / P3 — Prod GO 議事録 — 2026-05-27

**準備資料**: [P3 prod go council pack](./doctrine_integration_P3_prod_go_council_pack_20260527.md)  
**決議票**: [gate2_p3_council_ballot](./doctrine_integration_gate2_p3_council_ballot_20260527.md)

---

## 開催情報

| 項目       | 内容                                                               |
| ---------- | ------------------------------------------------------------------ |
| 合議日時   | 2026-05-27                                                         |
| セッション | **P3 Prod GO 合議**（kl_filter 本番 ON + Gate 2 P3 残条件 waiver） |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**可決**）       |
| 権限       | ユーザー指示により pack 推奨案を採用して合議を実施                 |
| 正本       | checklist §2・§3.2.1、runbook §3                                   |

**Gate 2 正式判定**: **未実施** — 層 A forward 週（W1=2026w23 以降）到達後。P4 Firm / P12 / P6 n_bets 等の全条件は別途判定する。

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議

| ID          | 論点                                              | 結果     |
| ----------- | ------------------------------------------------- | -------- |
| **G2-P3-1** | 本番 `kl_filter_enabled=true` 反映（**Prod GO**） | **可決** |
| **G2-P3-2** | Cell A- 事後検証 — forward 監視 waiver            | **可決** |
| **G2-P3-3** | Zone Brier/ECE — forward 監視 waiver              | **可決** |
| **G2-P3-4** | P5 / P8 / P11 着手判定解禁                        | **可決** |
| **G2-FULL** | Gate 2 正式通過判定                               | **延期** |

### G2-P3-1 補足

| 項目         | 内容                                                                                                                                                                           |
| ------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 根拠         | 層 B mid w10–w13 Shadow 4/4 PASS — [shadow_4w](./doctrine_integration_P3_shadow_4w_20260527.md) / [supplement](./doctrine_integration_gate2_p3_layer_b_supplement_20260527.md) |
| 反映         | `artifacts/portfolio_opt/best_portfolio_config.toml` — `[milp_min_spend_jpy_by_bet_type]` より前に kl 3 キー                                                                   |
| パラメータ   | `kl_filter_enabled=true`, `kl_theta_high=0.10`, `kl_gamma=2.0`                                                                                                                 |
| Prod GO 証跡 | [P3 prod go](./doctrine_integration_P3_prod_go_20260527.md)                                                                                                                    |
| 週次監視     | n_bets 急減・roi_proxy 2 週連続 <1.00 → runbook §3.6                                                                                                                           |

### G2-P3-2 / G2-P3-3 waiver 内容

| ID   | waiver 内容                                                                              |
| ---- | ---------------------------------------------------------------------------------------- |
| P3-2 | §3.2.1 #1 Cell A- 事後不的中 — 層 B で A- 専用券 0 件のため **forward W1–W4 で再評価**   |
| P3-3 | §3.2.1 #4 Zone Brier/ECE — P2 WF 層 B 参考値を条件充足とみなし、**forward で週次再計測** |

### G2-P3-4 補足

P5 / P8 / P11 の **着手判定合議**を実施可能とする。P5 本番 `decision_score_threshold>0` は P5 別合議とする。

---

## フォローアップ

1. ~~TOML 反映~~ — 2026-05-27 完了
2. API 再起動 / `invalidate_portfolio_params_cache()` — デプロイ時
3. 層 A W1 到達後: Cell A- 事後・Zone Brier を Gate 2 正式で再判定
4. ~~P5 / P8 / P11: 着手判定合議を別途実施~~ — **2026-05-28 可決** — [minutes](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)

---

## 関連リンク

- [P3 prod go evidence](./doctrine_integration_P3_prod_go_20260527.md)
- [P3 merge go](./doctrine_integration_P3_merge_go_20260525.md)
- [Gate 2 formal prep](./doctrine_integration_gate2_formal_prep_20260527.md)
