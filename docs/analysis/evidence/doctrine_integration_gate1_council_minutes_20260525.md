# Doctrine Integration Gate 1 — セッション A 議事録 — 2026-05-25

**準備資料**: [gate1_council_pack](./doctrine_integration_gate1_council_pack_20260525.md)

---

## 開催情報

| 項目         | 内容                                        |
| ------------ | ------------------------------------------- |
| セッション   | **A（前倒し運用）**                         |
| 日時         | 2026-05-25                                  |
| セッション B | **未開催**（層 A forward 0/2 週のため延期） |

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## セッション A — 決議

| ID    | 論点                                             | 結果             |
| ----- | ------------------------------------------------ | ---------------- |
| G1-A1 | 層 A 2 週短縮（Gate 1–3）の有効化                | **可決**         |
| G1-A2 | ⅛ Kelly 本番 TOML 切替（Prod GO）                | **可決**         |
| G1-A3 | P4 Soft 採用見送りを Gate 1 条件とする           | **可決**         |
| G1-A4 | P13 加速要件（層 B 2週 + 層 A 1週）              | **可決**         |
| G1-A5 | zone_share 観測期（anchor 外れは不通過にしない） | **再確認・維持** |

### G1-A1 補足

Plan §4.7.6 条件 1・2 は層 B 証跡で満たす。条件 3（層 A 連続2週）は **2026w23 到達後**に消化する。条件 4（Gate evidence の B/A 分離）は正式 Gate 起票時に遵守する。

### G1-A2 実施記録

| 項目             | 内容                                                                   |
| ---------------- | ---------------------------------------------------------------------- |
| 反映日           | 2026-05-25                                                             |
| 正本             | `configs/portfolio/budget_profile_5000_180000.toml`                    |
| 変更             | `staking_mode=fractional_kelly`, `kelly_fraction=0.125`                |
| Prod GO evidence | [P1_prod_go](./doctrine_integration_P1_prod_go_20260525.md)            |
| ロールバック     | runbook §1.7 / operations-guide §4.3.4（ROI<1.0 が2週連続で fixed へ） |

### G1-A3 補足

Gate 1 では P4 penalty **本番採用を前提としない**。実装済み・Soft Optuna 完走・α=0.0 固定は [P4_policy](./doctrine_integration_P4_policy_council_20260525.md) と整合。

---

## セッション B — 延期

| 項目     | 内容                                                                         |
| -------- | ---------------------------------------------------------------------------- |
| 理由     | 層 A forward 未開始（W1=2026w23 週次未生成）                                 |
| 再開条件 | 連続2週で採用ゲート PASS 後                                                  |
| 起票先   | `doctrine_integration_gate1_<yyyymmdd>.md`（§B + §A 分離テンプレは pack §5） |

---

## 事後反映

- [x] checklist §0 層 A 2週短縮
- [x] checklist §4.17 セッション A
- [x] checklist §5.10 Phase 1.B
- [x] checklist §3.1.1 P4（見送りで Gate 可）
- [ ] セッション B（層 A 2週後）
