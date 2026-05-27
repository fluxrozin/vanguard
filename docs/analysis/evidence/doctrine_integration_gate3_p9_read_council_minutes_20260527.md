# Doctrine Integration Gate 3 / P9 READ — 部分合議 議事録 — 2026-05-27

**準備資料**: [gate3_p9_read_council_pack](./doctrine_integration_gate3_p9_read_council_pack_20260527.md)

---

## 開催情報

| 項目       | 内容                                                              |
| ---------- | ----------------------------------------------------------------- |
| 合議日時   | 2026-05-27                                                        |
| セッション | **Gate 3 部分合議**（P9 DECISION READ 01/02 閾値・Shadow 発火 0） |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**暫定可決**）  |
| 権限       | ユーザー指示により **案 A** を採用して合議を実施                  |
| 正本       | Plan §5.9.3、checklist §3.3.1 / §3.4.1、runbook §9                |

**Gate 3 正式判定**: **未実施** — 層 A forward 週到達後。P8 / P5 v0.2 / P11 等は別途判定する。

**関連**: [P9 Brier 部分合議 案 A](./doctrine_integration_gate3_p9_council_minutes_20260527.md)（2026-05-27 可決済み）

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議

| ID          | 論点                       | 結果     |
| ----------- | -------------------------- | -------- |
| **G3-P9-2** | READ 01/02 閾値 — **案 A** | **可決** |
| G3-FULL     | Gate 3 正式通過判定        | **延期** |

### G3-P9-2 可決内容（案 A）

| #   | 決定                                                                    |
| --- | ----------------------------------------------------------------------- |
| 1   | **Plan §5.9.3 閾値維持**（READ 01 HIGH > 0.50、READ 02 0.80/0.30）      |
| 2   | w10–w13 Shadow **発火 0** は **配線確認済み** — ハードゲート対象外      |
| 3   | 主因: `pace_scenario_prob_HIGH` max≈0.32 < 0.50（脚質列欠損ではない）   |
| 4   | **寄与評価は Gate 4 / P5 Stage 2 Shadow** に移管（Decision スコア全体） |
| 5   | 案 B/C/D **不採用** — 0.35 緩和は効果薄、契約改訂は ablation 後に別合議 |
| 6   | 任意 ablation（0.30 等）は次クォーター材料 — 本合議では実施しない       |

---

## フォローアップ

- [x] checklist §4.17d 更新
- [ ] P5 Stage 2 Shadow 計画に READ delta 合成を明記
- [ ] Gate 3 正式 — 層 A forward 到達後

---

## 参照

- [READ Shadow 20260527b](./doctrine_integration_P9_read_shadow_20260527b.md)
- [gate3_p9_read ballot](./doctrine_integration_gate3_p9_read_council_ballot_20260527.md)
