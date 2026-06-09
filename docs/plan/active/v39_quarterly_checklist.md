# v39 次四半期開発 — チェックリスト

Status: **proposed**（2026-06-09 起票）  
計画正本: [`v39_quarterly_development_plan_2026q3.md`](./v39_quarterly_development_plan_2026q3.md)

---

## 0. 着手前（全レーン共通）

- [ ] 親計画 §0–§3 を読了した
- [ ] **本番運用なし** · 本番 TOML 自動反映禁止を理解した — [`development-posture.md`](../../../docs/guide/development-posture.md)
- [ ] Phase T 能動レーン **active_lane_closed** · 正式 T-G6 **オプション** を理解した
- [ ] 子計画 3 本の役割分担を理解した — U1 即時 · U2 データ待ち · U3 合議

---

## U1 — COMBO-87106 深掘り（即時）

正本: [`v39_combo87106_shadow_deepening_plan.md`](./v39_combo87106_shadow_deepening_plan.md)

- [ ] U1-0 初回 closure · TOML パス固定
- [ ] U1-1 COMBO-87106 再現 BT
- [ ] U1-2 early/late 分割
- [ ] U1-3 券種別 L2a 簡易 KPI
- [ ] U1-4 COMBO-8710 対照（Kelly 寄与）
- [ ] U1-5 evidence `combo87106_shadow_deepening_YYYYMMDD.md` 起票
- [ ] `uv run task quality:backend` PASS

---

## U2-A — 6月 OOF · R5-final audit（データ待ち）

正本: [`v39_data_triggered_optional_lanes_plan.md`](./v39_data_triggered_optional_lanes_plan.md) §2

- [ ] A1 `run-phase-r5-final-readiness` → `can_run_final=true`
- [ ] A2 `run-phase-r5-q-asset-reconnect -- --run-mode final`
- [ ] A3 evidence `phase_r_r5_q_asset_reconnect_final_YYYYMMDD.md`
- [ ] A4 **採用判断変更なし** を明記
- [ ] `uv run task quality:backend` PASS

---

## U2-B — sealed_2026Q3 · T-G6（データ待ち · 任意）

正本: [`v39_data_triggered_optional_lanes_plan.md`](./v39_data_triggered_optional_lanes_plan.md) §3

- [ ] B1 `run-phase-t-t0-release-c-holdout-design` → `db_ready=true`
- [ ] B2 holdout 封印 evidence
- [ ] B3 T6 正式実行
- [ ] B4 T-G6 判定表
- [ ] B5 evidence 起票
- [ ] `uv run task quality:backend` PASS

---

## U3 — 四半期レビュー（2026-09 以降）

- [ ] U1/U2 evidence を合議パックに集約
- [ ] COMBO-87106 — 継続 / 棚上げ / Gate 候補化の **推奨案**
- [ ] 本番運用再開要否 — [`development-posture.md`](../../../docs/guide/development-posture.md) §4
- [ ] 2026 Q4 計画 — `docs/plan/active/v40_*.md` 起票可否
- [ ] 議事録 evidence 1 枚
- [ ] guide / backlog / checklist §6 同期

---

## 禁止事項（チェック）

- [ ] sealed holdout を fit/tuning に使っていない
- [ ] 本番 `best_portfolio_config.toml` を無断変更していない
- [ ] R5-final / T-G6 結果で **c8 本番候補化** していない
- [ ] AUD-9 Decision threshold>0 を混入していない
