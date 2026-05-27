# Doctrine Integration Gate 2 / P3 — Prod GO 決議票 — 2026-05-27

**準備資料**: [P3 prod go council pack](./doctrine_integration_P3_prod_go_council_pack_20260527.md)  
**正式議事録**: [gate2_p3_council_minutes](./doctrine_integration_gate2_p3_council_minutes_20260527.md)

---

## 開催情報

| 項目        | 記入                                              |
| ----------- | ------------------------------------------------- |
| セッション  | **P3 Prod GO 合議**（kl_filter 本番 ON + waiver） |
| 合議日時    | 2026-05-27                                        |
| 場所 / 手段 | 三者合議（ユーザー指示・推奨案採用）              |
| 議事録作成  | 本ファイル + minutes                              |

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議票

| ID          | 論点                                              | 可決 / 否決 | 備考                     |
| ----------- | ------------------------------------------------- | ----------- | ------------------------ |
| **G2-P3-1** | 本番 `kl_filter_enabled=true` 反映（**Prod GO**） | **可決**    | theta=0.10, gamma=2.0    |
| **G2-P3-2** | Cell A- 事後検証 — **forward 監視 waiver**        | **可決**    | Gate 2 正式 #1           |
| **G2-P3-3** | Zone Brier/ECE — **forward 監視 waiver**          | **可決**    | Gate 2 正式 #4           |
| **G2-P3-4** | P5 / P8 / P11 着手判定解禁                        | **可決**    | threshold>0 は P5 別合議 |
| **G2-FULL** | Gate 2 正式通過判定                               | **延期**    | 層 A forward 待ち        |

### G2-P3-1 条件（可決）

| 項目          | 記入                                                                                                                                           |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| 反映先        | `artifacts/portfolio_opt/best_portfolio_config.toml`                                                                                           |
| 参照 overlay  | `configs/portfolio/portfolio_prod_kl_overlay.toml`                                                                                             |
| 根拠 evidence | [P3_shadow_4w](./doctrine_integration_P3_shadow_4w_20260527.md) / [supplement](./doctrine_integration_gate2_p3_layer_b_supplement_20260527.md) |
| Prod GO 証跡  | [P3 prod go](./doctrine_integration_P3_prod_go_20260527.md)                                                                                    |
| ロールバック  | runbook §3.6 — `kl_filter_enabled=false` または `kl_theta_high=0.05`                                                                           |

---

## 署名

| 役割         | 日付       |
| ------------ | ---------- |
| 運用責任者   | 2026-05-27 |
| モデル責任者 | 2026-05-27 |
| 思想責任者   | 2026-05-27 |

---

## 事後反映

- [x] `best_portfolio_config.toml` に kl 3 キー反映
- [x] [P3 prod go evidence](./doctrine_integration_P3_prod_go_20260527.md) 起票
- [x] checklist §2 P3 Prod GO `[x]`
- [x] checklist §4.17g 合議実施・結論
- [x] gate2 formal prep 部分合議節更新
- [x] P3 shadow_4w evidence「Prod GO」完了
- [ ] API / portfolio キャッシュ無効化・週次監視開始（デプロイ時）
- [ ] Gate 2 正式（層 A forward 後）
