# Doctrine Integration Gate 2 / P6 — 部分合議 議事録 — 2026-05-27

**準備資料**: [gate2_p6_council_pack](./doctrine_integration_gate2_p6_council_pack_20260527.md)

---

## 開催情報

| 項目       | 内容                                                             |
| ---------- | ---------------------------------------------------------------- |
| 合議日時   | 2026-05-27                                                       |
| セッション | **Gate 2 部分合議**（P6 SKIP filter waiver のみ）                |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**暫定可決**） |
| 権限       | ユーザー指示により推奨案 D を採用して合議を実施                  |
| 正本       | checklist §3.2.1、runbook §6                                     |

**Gate 2 正式判定**: **未実施** — 層 A forward 週（W1=2026w23 以降）到達後。P3 / P4 Firm / P10 / P12 / P6 n_bets 等の全条件は別途判定する。

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議

| ID          | 論点                                         | 結果     |
| ----------- | -------------------------------------------- | -------- |
| **G2-P6-1** | P6 SKIP filter 4 週効果 — **案 D（waiver）** | **可決** |

### G2-P6-1 補足

| 項目         | 内容                                                                                                                                          |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 根拠         | 配線 Merge GO + Phase 2 Shadow 層 B PASS；DB 全期間 SKIP 0 件（[supplement](./doctrine_integration_P6_phase2_shadow_supplement_20260527.md)） |
| waiver 内容  | §3.2.1「SKIP filter 4 週効果」の **数値検証を次クォーター forward 待ち** とし、配線確認済みを条件充足とみなす                                 |
| P6 Prod GO   | **延期** — SKIP 含有週 Shadow replay + 三者再合議まで `race_type_filter_enabled=true` 本番反映不可                                            |
| 再評価トリガ | `track_cd` 30–49 が DB に出現した週を `uv run task analysis:probe-p6-skip-races` で検知 → 層 B Shadow replay                                  |

### 否決案の整理

| 案  | 不採用理由                                           |
| --- | ---------------------------------------------------- |
| A   | 配線完了済みで Gate 2 全体を不必要にブロック         |
| B   | 合成データ検証は本番 DB 未到達問題を解決しない       |
| C   | SKIP filter 恒久除外は思想（機会損失受容 #16）と矛盾 |

---

## 条件・フォローアップ

1. [ ] 週次 `probe-p6-skip-races` を runbook §6 に従い実行
2. [ ] SKIP 週到達時: Shadow replay evidence 起票 → Prod GO 再合議
3. [ ] Gate 2 正式: 層 A forward 2 週 PASS 後に [gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md) に基づき全条件判定
4. [ ] waiver は §3.2.1 P6 SKIP 行 **のみ** 充足；他行は未判定のまま

---

## 事後反映

- [x] checklist §3.2.1 P6 SKIP 行 — waiver 注記 + 議事録リンク
- [x] checklist §4 — Gate 2 部分合議節
- [x] runbook §6 — 再評価トリガ追記
- [x] [gate2_formal_prep](./doctrine_integration_gate2_formal_prep_20260527.md) — 行 #6 更新
- [ ] Gate 2 正式判定（層 A forward 待ち）
