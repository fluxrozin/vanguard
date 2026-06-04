# 逆順馬単サテライト — チェックリスト

Status: **R0 設計凍結 · 未実行**  
全体計画: [`reverse-exacta-satellite-plan.md`](./reverse-exacta-satellite-plan.md)

---

## 0. 事前条件（Phase R 着手前）

| # | 項目 | 確認 |
| --- | --- | --- |
| 0.1 | [`reverse-exacta-satellite-plan.md`](./reverse-exacta-satellite-plan.md) 初版凍結 | ✅ 2026-06-04 |
| 0.2 | [`reverse-exacta-satellite-design.md`](./reverse-exacta-satellite-design.md) 初版凍結 | ✅ 2026-06-04 |
| 0.3 | [`reverse-exacta-satellite-backtest-plan.md`](./reverse-exacta-satellite-backtest-plan.md) 初版凍結 | ✅ 2026-06-04 |
| 0.4 | Phase E オッズ契約（t6 列）が BT ローダーで利用可能 | ☐ 実行者確認 |
| 0.5 | 馬単決済 CSV（`order_sensitive=True`）が取得可能 | ☐ 実行者確認 |

---

## 1. Phase R0 — 逆順 EV のみ BT

| # | 項目 | 確認 | evidence |
| --- | --- | --- | --- |
| R0-1 | `reverse_exacta_satellite_backtest.py` 実装 | ☐ | — |
| R0-2 | R0 実行スクリプト · artifact 出力 | ☐ | JSON path |
| R0-3 | `diagnostic_only: true` evidence 起票 | ☐ | `docs/analysis/evidence/reverse_exacta_satellite_r0_*.md` |
| R0-4 | 購入率 · ticket_roi · race_mean_profit_rate 記録 | ☐ | evidence §Summary |
| R0-5 | top-N 配当依存（参考）記録 | ☐ | evidence |

**R0 完了**: R0-1〜R0-4 が ☐ なし

---

## 2. Phase R1 — 脚質・人気ゲート BT

| # | 項目 | 確認 | evidence |
| --- | --- | --- | --- |
| R1-1 | G3/G4 ゲート実装 | ☐ | — |
| R1-2 | 脚質 JOIN 率記録（≥95% 目標） | ☐ | evidence |
| R1-3 | T1 軸人気セグメント表 | ☐ | evidence |
| R1-4 | T2 脚質セグメント表 | ☐ | evidence |
| R1-5 | H1–H3 仮説判定記録 | ☐ | evidence |

**R1 完了**: R1-1〜R1-5 が ☐ なし

---

## 3. Phase R2 — プリセット overlay BT

| # | 項目 | 確認 | evidence |
| --- | --- | --- | --- |
| R2-1 | 5 プリセット本線 BT 流用 · overlay 実装 | ☐ | — |
| R2-2 | GR-1 本線 stake 不変検証 | ☐ | evidence |
| R2-3 | preset 別 Δ race_mean_profit 表 | ☐ | evidence |
| R2-4 | GR-6 max payout 除外 ROI | ☐ | evidence |

**R2 完了**: R2-1〜R2-4 が ☐ なし

---

## 4. Gate R — 採用判定

| ID | 条件 | R0 | R1 | R2 | 判定 |
| --- | --- | --- | --- | --- | --- |
| GR-1 | 本線 stake 不変 overlay | — | — | ☐ | |
| GR-2 | ゲート通過 ticket ROI ≥ 90%（参考 100%） | 参考 | ☐ | ☐ | |
| GR-3 | overlay Δ race_mean ≥ 0 | — | — | ☐ | |
| GR-4 | 軸 1–3 人気購入 0 | — | ☐ | ☐ | |
| GR-5 | 差し/追込軸 原則 0 | — | ☐ | ☐ | |
| GR-6 | top-N 除外 ROI ≥ 60% | 参考 | 参考 | ☐ | |
| GR-7 | diagnostic_only · adoption 禁止 | ☐ | ☐ | ☐ | |

**Gate R PASS（R3 着手可）**: GR-1 + GR-4 + GR-5 + GR-7 必須。GR-2/3/6 は合議。

| 合議結果 | 日付 | 記録 |
| --- | --- | --- |
| R0 レビュー | | |
| R1 レビュー | | |
| Gate R 最終 | | `docs/analysis/evidence/reverse_exacta_satellite_gate_r_*.md` |

---

## 5. Phase R3 — 実装（Gate R 後）

| # | 項目 | 確認 |
| --- | --- | --- |
| R3-1 | `reverse_exacta_satellite.py` + service 配線 | ☐ |
| R3-2 | `_build_ticket_candidates` 逆順生成（本線フィルタ分離） | ☐ |
| R3-3 | feature flag 既定 OFF | ☐ |
| R3-4 | 単体テスト · R0 golden 回帰 | ☐ |
| R3-5 | `uv run task quality:backend` PASS | ☐ |
| R3-6 | spec 同期（optimization-design · api · webui） | ☐ |

---

## 6. Phase R4 — staging smoke

| # | 項目 | 確認 |
| --- | --- | --- |
| R4-1 | staging で `reverse_exacta_satellite_enabled=true` | ☐ |
| R4-2 | 本線 stake / 点数が flag OFF と一致 | ☐ |
| R4-3 | PAT「逆順参考」表示 | ☐ |
| R4-4 | smoke evidence 起票 | ☐ |

**本番 GO**: 別 Gate（Doctrine / checklist 既存フロー）。本 Phase では **定義のみ**。

---

## 7. 改訂履歴

| 日付 | 内容 |
| --- | --- |
| 2026-06-04 | 初版 — R0–R4 チェック項目 · Gate R 表 |
