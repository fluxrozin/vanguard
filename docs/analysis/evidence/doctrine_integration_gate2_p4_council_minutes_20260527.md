# Doctrine Integration Gate 2 / P4 — 部分合議 議事録 — 2026-05-27

**準備資料**: [gate2_p4_council_pack](./doctrine_integration_gate2_p4_council_pack_20260527.md)

---

## 開催情報

| 項目       | 内容                                                             |
| ---------- | ---------------------------------------------------------------- |
| 合議日時   | 2026-05-27                                                       |
| セッション | **Gate 2 部分合議**（P4 Firm DOCTRINE_BOUNDS / w_exacta のみ）   |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**暫定可決**） |
| 権限       | ユーザー指示により **案 A+B 統合** を採用して合議を実施          |
| 正本       | checklist §3.2.1、runbook §4、Plan §5.4 / §10 #2                 |

**Gate 2 正式判定**: **未実施** — 層 A forward 週到達後。P3 / P10 / P12 等の全条件は別途判定する。

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議

| ID          | 論点                                            | 結果     |
| ----------- | ----------------------------------------------- | -------- |
| **G2-P4-1** | Firm best trial と DOCTRINE_BOUNDS — **案 A+B** | **可決** |
| G2-FULL     | Gate 2 正式通過判定                             | **延期** |

### G2-P4-1 可決内容（案 A+B 統合）

| #   | 決定                                                                                 |
| --- | ------------------------------------------------------------------------------------ |
| 1   | **raw best**（w_exacta=0.324）は **研究証跡のみ** — Prod 置換禁止                    |
| 2   | **案 A（必須）**: w_exacta=0.30 **clip 版 TOML** + 層 B w10–w13 replay               |
| 3   | **案 B（必須）**: `w_exacta ≤ 0.30` **探索上限付き** Optuna 50 trials + 層 B replay  |
| 4   | **Gate 2 候補正本**: bounds 内 replay の **勝者**（同点なら制約 Optuna best を優先） |
| 5   | **案 C/D 不採用** — bounds 引上げ・違反許容は行わない                                |
| 6   | **P4 Firm Prod GO** — Gate 2 正式通過 + 候補 TOML 合議後まで **禁止**                |

### 否決案の整理

| 案  | 不採用理由                                        |
| --- | ------------------------------------------------- |
| C   | DOCTRINE_BOUNDS 改訂は四半期合議 #2 の管轄        |
| D   | bounds 違反を Gate 2 候補に載せると §10 #2 と矛盾 |

---

## フォローアップ（合議直後実行）

- [ ] clip TOML 生成 — `scripts/clip_p4_firm_portfolio_config.py`
- [ ] clip 版層 B replay — evidence [P4 firm clipped](./doctrine_integration_P4_firm_clipped_20260527.md)
- [ ] 制約付き Optuna — `artifacts/portfolio_opt/firm_bounded_20260527/`
- [ ] bounded 版層 B replay — 同上 evidence に追記
- [ ] Gate 2 正式 — 層 A forward 到達後

---

## 参照

- [P4 Firm Optuna](./doctrine_integration_P4_firm_optuna_20260527.md)
- [gate2_p4 ballot](./doctrine_integration_gate2_p4_council_ballot_20260527.md)
