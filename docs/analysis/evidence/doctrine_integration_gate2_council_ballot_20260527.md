# Doctrine Integration Gate 2 — 部分合議 決議票 — 2026-05-27

**準備資料**: [gate2_p6_council_pack](./doctrine_integration_gate2_p6_council_pack_20260527.md)  
**正式議事録**: [gate2_p6_council_minutes](./doctrine_integration_gate2_p6_council_minutes_20260527.md)

---

## 開催情報

| 項目        | 記入                                       |
| ----------- | ------------------------------------------ |
| セッション  | **Gate 2 部分合議**（P6 SKIP waiver のみ） |
| 合議日時    | 2026-05-27                                 |
| 場所 / 手段 | 三者合議（ユーザー指示・推奨案採用）       |
| 議事録作成  | 本ファイル + minutes                       |

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議票

| ID      | 論点                             | 可決 / 否決 | 備考                           |
| ------- | -------------------------------- | ----------- | ------------------------------ |
| G2-P6-1 | P6 SKIP filter — **案 D waiver** | **可決**    | 数値効果は次クォーター forward |
| G2-FULL | Gate 2 正式通過判定              | **延期**    | 層 A forward 待ち              |

### G2-P6-1 条件

| 項目          | 記入                                                                            |
| ------------- | ------------------------------------------------------------------------------- |
| P6 Prod GO    | **延期**（SKIP 週 Shadow replay 後）                                            |
| 再評価トリガ  | `probe-p6-skip-races` 週次 — runbook §6                                         |
| 根拠 evidence | [P6_supplement](./doctrine_integration_P6_phase2_shadow_supplement_20260527.md) |

---

## 署名

| 役割         | 日付       |
| ------------ | ---------- |
| 運用責任者   | 2026-05-27 |
| モデル責任者 | 2026-05-27 |
| 思想責任者   | 2026-05-27 |

---

## 事後反映

- [x] checklist §3.2.1 P6 SKIP waiver
- [x] checklist §4 Gate 2 部分合議
- [x] runbook §6 再評価トリガ
- [ ] Gate 2 正式（層 A forward 後）
