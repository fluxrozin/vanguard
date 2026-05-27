# Doctrine Integration P5 / P8 / P11 — 着手判定決議票 — 2026-05-28

**準備資料**: [handover council pack](./doctrine_integration_P5_P8_P11_handover_council_pack_20260528.md)  
**正式議事録**: [handover council minutes](./doctrine_integration_P5_P8_P11_handover_council_minutes_20260528.md)

---

## 開催情報

| 項目        | 記入                                               |
| ----------- | -------------------------------------------------- |
| セッション  | **P5 / P8 / P11 着手判定合議**（G2-P3-4 フォロー） |
| 合議日時    | 2026-05-28                                         |
| 場所 / 手段 | 三者合議（pack 推奨案 A 採用）                     |
| 議事録作成  | 本ファイル + minutes                               |

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議票

| ID             | 論点                                             | 可決 / 否決 | 備考                          |
| -------------- | ------------------------------------------------ | ----------- | ----------------------------- |
| **HAND-P5-1**  | P5 本番着手判定 — 層 B Phase 5.A–5.C 完了確認    | **可決**    | threshold>0 は Phase 5.D 延期 |
| **HAND-P8-1**  | P8 着手判定 — Phase 8.A–D 完了・vi/vii waiver    | **可決**    | iii・iv 凍結遵守              |
| **HAND-P11-1** | P11 着手判定 — skeleton + connect + pre_off 学習 | **可決**    | パドック報告はスコープ外      |
| **HAND-FULL**  | Gate 3 正式通過判定                              | **延期**    | 層 A forward（w23 待ち）      |

### HAND-P5-1 条件（可決）

| 項目             | 記入                                                                                                  |
| ---------------- | ----------------------------------------------------------------------------------------------------- |
| 層 B 根拠        | [stage2 sweep](./doctrine_integration_P5_stage2_shadow_sweep_20260527.md) 16/16                       |
| FNR              | [FNR layer B](./doctrine_integration_P5_fnr_shadow_layer_b_20260527.md) thr≤0.10 PASS                 |
| 採用ゲート mid4  | **未達** — [adoption gate](./doctrine_integration_P5_stage2_adoption_gate_20260527.md)（層 A 再評価） |
| 本番 TOML        | `decision_score_threshold=0` **維持**                                                                 |
| Phase 5.D 再合議 | Gate 4 前 — Plan §5.5.4 四条件                                                                        |

### HAND-P8-1 条件（可決）

| 項目   | 記入                                                                                     |
| ------ | ---------------------------------------------------------------------------------------- |
| SHAP   | [SHAP review](./doctrine_integration_P8_shap_gate3_review_20260527.md)                   |
| vi/vii | **低寄与 waiver** — Layer1 温存・撤回不要                                                |
| 8.D    | [odds_flow_signed](./doctrine_integration_P8_odds_flow_signed_20260527.md) Decision のみ |

### HAND-P11-1 条件（可決）

| 項目 | 記入                                                                     |
| ---- | ------------------------------------------------------------------------ |
| 契約 | [skeleton](./doctrine_integration_P11_pre_off_skeleton_20260527.md)      |
| 配線 | [connect](./doctrine_integration_P11_pre_off_connect_20260527.md)        |
| 学習 | [pre_off batch](./doctrine_integration_P5_oof_pre_off_batch_20260527.md) |

---

## 署名

| 役割         | 日付       |
| ------------ | ---------- |
| 運用責任者   | 2026-05-28 |
| モデル責任者 | 2026-05-28 |
| 思想責任者   | 2026-05-28 |

---

## 事後反映

- [x] checklist §2 P5 / P8 / P11 着手判定 `[x]`
- [x] [readiness](./doctrine_integration_P8_P11_layer_b_readiness_20260527.md) 合議完了追記
- [x] gate3 formal prep §16 更新
- [x] `execution-backlog.md` 同期
- [x] Phase 5.D 合議パック起票 — [stage3 pack](./doctrine_integration_P5_stage3_council_pack_20260528.md)（G4-P5-D1 Prod GO は層 A 4 週後）
