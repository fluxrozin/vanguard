# Reverse Exacta Satellite — Gate R 合議（不採用）

Status: **adoption_rejected · Phase R クローズ**
Date: 2026-06-04
Decision: **No-Go（不採用）**
Primary objective: **回収率向上**

## 合議結論

逆順馬単サテライト（Phase R）を **本番採用しない**。R3 実装 · R4 staging · 本番 flag 投入は **着手禁止** とする。

BT モジュール（`reverse_exacta_satellite_backtest.py`）と R0-R2 evidence は **診断資産として保持** する。J3.3 の順方向馬単分析（`exacta_reverse_penalty` 等）は継続可能であるが、**逆順 P&L 購入ロジックへの配線は行わない**。

## 採用目的

| 項目       | 内容                                                                        |
| ---------- | --------------------------------------------------------------------------- |
| 目的       | 本線に対する **回収率（ROI）向上**                                          |
| 手段       | 本線馬単 A→B に対する逆順 B→A を、G1-G5 ゲート通過時に 100 円固定で overlay |
| 不採用理由 | R0-R2 OOF BT で **サテライト単体・本線合成ともに回収率改善が確認できない**  |

## Gate R 判定

| ID   | 条件                                | 結果                          | 合議                                        |
| ---- | ----------------------------------- | ----------------------------- | ------------------------------------------- |
| GR-1 | 本線 stake 不変 overlay             | R2 PASS                       | 必要条件は満たすが **採用十分条件ではない** |
| GR-2 | ゲート通過 ticket ROI ≥ 90%（参考） | R1 **76.1%** · R0 91.7%       | **FAIL** — 目的（回収率）未達               |
| GR-3 | overlay Δ race_mean ≥ 0             | R2 **gamble FAIL**（-0.0002） | **FAIL** — 合成改善なし                     |
| GR-4 | 軸 1-3 人気購入 0                   | R1/R2 PASS                    | PASS（ゲート検証のみ）                      |
| GR-5 | 差し/追込軸 原則 0                  | R1/R2 PASS                    | PASS（ゲート検証のみ）                      |
| GR-6 | top-N 除外 ROI ≥ 60%                | R2 exclude top-5 **0%**       | **FAIL** — 高配当依存                       |
| GR-7 | diagnostic_only · adoption 禁止明記 | R0-R2 PASS                    | PASS                                        |

**Gate R 総合**: **No-Go**（GR-2 / GR-3 / GR-6 が目的に直結し FAIL。GR-1/4/5/7 のみ PASS では採用しない）

## 根拠サマリ（OOF · I5 D6 窓）

| Phase | 要点                                                                                                                           |
| ----- | ------------------------------------------------------------------------------------------------------------------------------ |
| R0    | 購入率 100% · ticket_roi **91.7%** — 平均赤字 · 軸 1-3 人気 96%                                                                |
| R1    | 購入 59/2741 · ticket_roi **76.1%** · 的中 2 — G3/G4 は意図どおり                                                              |
| R2    | standard overlay Δ **+0.08%/race**（合成 ROI 実質不変）· gamble Δ **-0.02%** · conservative/分散/積極は exacta 本線 0 で対象外 |

## 今後やらないこと

- `reverse_exacta_satellite.py` / service 配線（R3）
- `reverse_exacta_satellite_enabled` 本番・staging 投入（R4）
- 本線 MILP への逆順項統合
- サテライト stake を `B_disp` 内で最適化

## 代替方針（回収率向上）

リソースは **本線側** に集中する。

- 戦術プリセット v3 / MILP 本線の改善（standard · 勝負 等）
- 順方向馬単 EV · 校正（J3.3 本流）
- D6_t6 / EV 帯の再探索は **別 Phase 規約** に従う（本 Phase では触らない）

## Evidence 参照

| Phase  | 文書                                                                                   |
| ------ | -------------------------------------------------------------------------------------- |
| R0     | [`reverse_exacta_satellite_r0_20260604.md`](./reverse_exacta_satellite_r0_20260604.md) |
| R1     | [`reverse_exacta_satellite_r1_20260604.md`](./reverse_exacta_satellite_r1_20260604.md) |
| R2     | [`reverse_exacta_satellite_r2_20260604.md`](./reverse_exacta_satellite_r2_20260604.md) |
| Gate R | 本書                                                                                   |

## Artifacts

- `artifacts/reverse_exacta_satellite/r0_20260604/`
- `artifacts/reverse_exacta_satellite/r1_20260604/`
- `artifacts/reverse_exacta_satellite/r2_20260604/`

## 改訂履歴

| 日付       | 内容                                                               |
| ---------- | ------------------------------------------------------------------ |
| 2026-06-04 | Gate R 合議 — **不採用** · Phase R クローズ（目的=回収率向上未達） |
