# Doctrine Integration P5 — Phase 5.D（Stage 3）決議票 — 2026-05-28

**準備資料**: [stage3 council pack](./doctrine_integration_P5_stage3_council_pack_20260528.md)  
**正式議事録**: [stage3 council minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md)

---

## 開催情報

| 項目        | 記入                                      |
| ----------- | ----------------------------------------- |
| セッション  | **P5 Phase 5.D 合議**（Stage 3 本番起動） |
| 合議日時    | 2026-05-28                                |
| 場所 / 手段 | 三者合議（pack 推奨案採用）               |
| 議事録作成  | 本ファイル + minutes                      |

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議票

| ID             | 論点                                                    | 可決 / 否決 / 延期 | 備考                                       |
| -------------- | ------------------------------------------------------- | ------------------ | ------------------------------------------ |
| **G4-P5-D0**   | Phase 5.D 合議パック・overlay 準備完了                  | **可決**           | pack + overlay 起票済                      |
| **G4-P5-D1**   | 本番 `decision_score_threshold > 0` 反映（**Prod GO**） | **延期**           | §5.5.4 条件 #2–4 は層 A 4 週待ち           |
| **G4-P5-D2**   | Stage 3 候補閾値 **0.05** を合議予定値に固定            | **可決**           | 0.10 はロールバック / 再合議フォールバック |
| **G4-P5-D3**   | 本番モデル **`v0_2`** を Prod 候補に固定                | **可決**           | overlay 正本パスと一致                     |
| **G4-P5-D4**   | 条件 #1（Brier・FNR）を **層 B 充足**として記録         | **可決**           | forward で ECE 週次は任意                  |
| **G4-P5-FULL** | Gate 4 正式通過判定                                     | **延期**           | 層 A 連続4週 + P17 Stage 5                 |

### G4-P5-D1 延期条件（再開トリガ）

| 項目              | 記入                                                                         |
| ----------------- | ---------------------------------------------------------------------------- |
| 再開 ID           | **G4-P5-D1-R1**（層 A 4 週 PASS 後の Prod GO 合議）                          |
| 必須 evidence     | forward w23–w26 週次 + adoption gate PASS + disagreement ROI 再解析          |
| 反映先（可決時）  | `configs/portfolio/budget_profile_5000_180000.toml`                          |
| overlay 参照      | `configs/portfolio/portfolio_prod_decision_overlay.toml`                     |
| 本番 TOML（現状） | `decision_score_threshold` **未設定（0.0 維持）** — **本合議では変更しない** |
| ロールバック      | runbook §5.6 — FNR ≥ 5% 2 週 → 閾値段階下げ；4 週未達 → threshold=0          |

### G4-P5-D2 / D3 固定値（G4-P5-D1-R1 可決時に適用）

| キー                       | 値                                                                              |
| -------------------------- | ------------------------------------------------------------------------------- |
| `decision_score_threshold` | **0.05**                                                                        |
| `decision_model_path`      | `artifacts/decision_dataset/p5_fnr_shadow_v0_2_20260527/decision_lgbm_v0_2.pkl` |

---

## 署名

| 役割         | 日付       |
| ------------ | ---------- |
| 運用責任者   | 2026-05-28 |
| モデル責任者 | 2026-05-28 |
| 思想責任者   | 2026-05-28 |

---

## 事後反映

- [x] checklist §4.17i 合議実施・結論
- [x] [stage3 pack](./doctrine_integration_P5_stage3_council_pack_20260528.md) 決議追記
- [ ] G4-P5-D1-R1: forward 4 週 PASS 後に Prod GO 再合議
- [ ] G4-P5-D1-R1 可決時: budget*profile 反映 + `doctrine_integration_P5_stage3_prod_go*<yyyymmdd>.md`
- [ ] runbook §5.4 Phase 5.D 合議行 `[x]`（minutes リンク）
