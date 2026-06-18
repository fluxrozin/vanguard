# v39 次四半期開発 — チェックリスト

Status: **closed**（2026-06-09 — U3 合議完走 · [`v39_u3_quarterly_review_council_minutes_20260609.md`](../../../analysis/evidence/v39_u3_quarterly_review_council_minutes_20260609.md)）  
計画正本: [`v39_quarterly_development_plan_2026q3.md`](./v39_quarterly_development_plan_2026q3.md)

---

## 0. 着手前（全レーン共通）

- [x] 親計画 §0–§3 を読了した
- [x] **本番運用なし** · 本番 TOML 自動反映禁止を理解した — [`development-posture.md`](../../../../guide/development-posture.md)
- [x] Phase T 能動レーン **active_lane_closed** · 正式 T-G6 **waived** を理解した
- [x] 子計画 3 本の役割分担を理解した — U1 即時 · U2 データ待ち · U3 合議

---

## U1 — COMBO-87106 深掘り（即時）

正本: [`v39_combo87106_shadow_deepening_plan.md`](./v39_combo87106_shadow_deepening_plan.md)

- [x] U1-0 初回 closure · TOML パス固定
- [x] U1-1 COMBO-87106 再現 BT
- [x] U1-2 early/late 分割
- [x] U1-3 券種別 L2a 簡易 KPI
- [x] U1-4 COMBO-8710 対照（Kelly 寄与）
- [x] U1-5 evidence `combo87106_shadow_deepening_20260609.md` 起票
- [x] docs lint / format PASS（U1 変更分）

---

## U2-A — 6月 OOF · R5-final audit（**waived · 実施不要**）

正本: [`v39_data_triggered_optional_lanes_plan.md`](./v39_data_triggered_optional_lanes_plan.md) §2 · [waived evidence](../../../analysis/evidence/v39_u2_lanes_waived_20260609.md)

- [x] ~~A1–A4~~ — **2026-06-09 方針改定で実施不要**
- [x] 本番再開時のみ再評価（[`development-posture.md`](../../../../guide/development-posture.md) §4）

---

## U2-B — sealed_2026Q3 · T-G6（**waived · 実施不要**）

正本: [`v39_data_triggered_optional_lanes_plan.md`](./v39_data_triggered_optional_lanes_plan.md) §3 · [waived evidence](../../../analysis/evidence/v39_u2_lanes_waived_20260609.md)

- [x] ~~B1–B5~~ — **2026-06-09 方針改定で実施不要**
- [x] 本番再開時のみ再評価

---

## U3 — 四半期レビュー（2026-06-09 前倒し完走）

正本: [council pack](../../../analysis/evidence/v39_u3_quarterly_review_council_pack_20260609.md) · [minutes](../../../analysis/evidence/v39_u3_quarterly_review_council_minutes_20260609.md)

- [x] U1/U2 evidence を合議パックに集約
- [x] COMBO-87106 — **継続観察**（Shadow · Gate 候補化見送り）
- [x] 本番運用再開 — **再開しない**
- [x] 2026 Q4 計画 — **v40 起票見送り**
- [x] 議事録 evidence 1 枚
- [x] guide / backlog / checklist 同期

---

## 禁止事項（チェック）

- [x] sealed holdout を fit/tuning に使っていない
- [x] 本番 `best_portfolio_config.toml` を無断変更していない
- [x] R5-final / T-G6 結果で **c8 本番候補化** していない
- [x] AUD-9 Decision threshold>0 を混入していない
