# 逆順馬単サテライト — 全体計画（Phase R）

Status: **Gate R 不採用 · Phase R クローズ**  
詳細設計: [`reverse-exacta-satellite-design.md`](../reverse-exacta-satellite/reverse-exacta-satellite-design.md)  
BT 計画: [`reverse-exacta-satellite-backtest-plan.md`](../reverse-exacta-satellite/reverse-exacta-satellite-backtest-plan.md)  
チェックリスト: [`reverse-exacta-satellite-checklist.md`](../reverse-exacta-satellite/reverse-exacta-satellite-checklist.md)  
関連: J3.3 馬単深掘り [`v31_phase_j3_bet_type_native_ev.md`](../phase-remediation/v31_phase_j3_bet_type_native_ev.md) · 戦術 v3 [`tactic-preset-v3-design.md`](../tactic-preset/tactic-preset-v3-design.md)

---

## 0. 文書の目的

PRO 全プリセット（**標準 + 四戦術**）において、本線馬券（Kelly / MILP 最適化済み）とは **予算・選抜を分離** した **逆順馬単（逆ひも）サテライト** を、期待値と展開適性に基づき条件付きで追加する機能の **全体計画** を定義する。

> **PLAY 廃止（2026-06-04）**: 本 Phase の対象は **PRO のみ**（標準 + 保守 / 分散 / 積極 / 勝負）。旧 PLAY モードは製品から削除済 — [`play_mode_removal_20260604.md`](../../../analysis/evidence/play_mode_removal_20260604.md)。

### 0.1 本書が答える問い

1. **なぜ今か** — J3.3 で馬単 A→B ≠ B→A の情報があるが、実購入ロジックには未反映
2. **何を追加するか** — 本線の上に載せる **参考〜採用の逆順馬単 0〜1 点**（サテライト予算）
3. **何を追加しないか** — 感覚の保険・本線 Kelly の再最適化・馬連（順序なし）
4. **どう検証するか** — R0→R2 オフライン BT → R3 実装 → staging smoke

### 0.2 用語

| 用語           | 定義                                                                          |
| -------------- | ----------------------------------------------------------------------------- |
| **本線**       | 既存 `single_race_opt` / `long_horizon` が出力する採用券（`adopted_tickets`） |
| **逆順馬単**   | 本線馬単 A→B に対する **B→A**（馬単 `exacta` の着順逆）                       |
| **逆ひも**     | 競馬流通上の呼称。本実装では **逆順馬単** に限定（馬連は対象外）              |
| **サテライト** | 本線 `B_disp` から **控除しない** 別枠予算（既定 100 円/レース上限）          |

---

## 1. 背景

### 1.1 ベテラン知見（採用する部分）

| 条件                        | 判断                                             |
| --------------------------- | ------------------------------------------------ |
| 軸が **逃げ・先行**         | 差し・追込に捕まるリスク → 逆順を **少額検討**   |
| 軸が **差し・追込**         | 捕まる展開は稀 → 逆順は **原則不要**             |
| 軸が **1〜3 番人気**        | 逆順オッズが低く EV 薄 → **買わない**            |
| 軸が **中穴（4 番人気〜）** | 逆順オッズが跳ねることがある → **EV 正なら検討** |

### 1.2 Vanguard 的整理

\[
E*{\text{reverse}} = P(B \to A) \times \text{odds}*{\text{reverse,adj}} > 1.0
\]

- **感覚の保険ではなく** 確率推定 × オッズで判定する
- 本線 Kelly / MILP の **最適解を変えない**（サテライト予算は別枠）

### 1.3 現行実装ギャップ

| 項目                          | 現状                                                                                  |
| ----------------------------- | ------------------------------------------------------------------------------------- |
| 候補生成                      | `_build_ticket_candidates` は **A→B のみ**（勝率降順ペア）                            |
| J3.3 `exacta_reverse_penalty` | **順方向馬単** のスコア分解。逆順 P&L ではない                                        |
| 脚質ゲート                    | DB / features に `running_style_type` はあるが **Decision 配線は未完了**（P9 shadow） |
| UI                            | 「逆ひも」ラベル・PAT 分離表示なし                                                    |

---

## 2. スコープ

### In scope

- 逆順馬単 **0〜1 点/レース** のサテライト追加（**全プリセット + 標準**）
- ゲート: 脚質 · 人気 · \(E\_{\text{reverse}}\) · 本線馬単存在
- オフライン BT（R0–R2）→ 実装（R3）→ PAT / Dev 表示
- evidence 起票 · 採用ゲート定義

### Out of scope（本 Phase）

- 馬連・三連単の「逆構図」
- 本線 MILP 目的関数への逆順項の統合
- D6_t6 gate / EV 帯閾値の再探索（Phase I/N 禁止事項と同型で **触らない**）
- 本番 adoption / freeze（**Gate R2 PASS + 合議前は禁止**）

---

## 3. Phase 構成

```text
R0  設計凍結 + 逆順候補 BT（EV ゲートのみ）        ← 本書 + design + backtest-plan
R1  脚質・人気ゲート込み BT + セグメント集計
R2  プリセット別本線 + サテライト overlay（I5 OOF 凍結）
R3  実装（候補生成 · サテライトモジュール · API · UI/PAT）
R4  staging smoke + 合議（本番 GO は別 Gate）
```

| Phase  | 成果物                                               | 完了条件                                      |
| ------ | ---------------------------------------------------- | --------------------------------------------- |
| **R0** | design · backtest-plan · checklist · **R0 evidence** | 逆順のみ BT が再現可能 · ROI/購入率が記録済み |
| **R1** | **R1 evidence**                                      | 脚質/人気セグメント表 · Go/No-Go 仮説判定     |
| **R2** | **R2 evidence**                                      | 5 プリセット overlay Δ が表形式で固定         |
| **R3** | コード · 単体テスト · OpenAPI（必要時）              | `quality:backend` PASS                        |
| **R4** | smoke evidence · checklist §Gate R                   | staging で本線 stake 不変を確認               |

---

## 4. 採用ゲート（Gate R — ドラフト）

| ID   | 条件                                                                  | R0   | R1   | R2      |
| ---- | --------------------------------------------------------------------- | ---- | ---- | ------- |
| GR-1 | 逆順 BT が **本線 stake を変えず** 再現できる                         | —    | —    | ✅ 必須 |
| GR-2 | ゲート通過レースの **ticket ROI ≥ 90%**（参考 100%）                  | 参考 | 判定 | 判定    |
| GR-3 | **race_mean_profit_rate** が本線単独より悪化しない（overlay Δ ≥ 0）   | —    | —    | 判定    |
| GR-4 | 軸 fav（1–3 人気）セグメントは **購入 0**（ゲート検証）               | —    | ✅   | ✅      |
| GR-5 | 脚質 gate: 差し/追込軸は **原則 0 件**（例外は evidence 記録）        | —    | ✅   | ✅      |
| GR-6 | 最大配当依存: top-N 除外後 ROI が **60% 未満に崩れない**（J3.3 同型） | 参考 | 参考 | 判定    |
| GR-7 | **diagnostic_only** フラグ付き evidence · adoption 禁止明記           | ✅   | ✅   | ✅      |

**Gate R PASS** = GR-1 + GR-4 + GR-5 + GR-7 必須。GR-2/3/6 は合議で重み付け。

**Gate R 合議（2026-06-04）**: **No-Go（不採用）** — 目的=回収率向上未達。R3/R4 着手禁止。正本: [`reverse_exacta_satellite_gate_r_20260604.md`](../../../analysis/evidence/reverse_exacta_satellite_gate_r_20260604.md)

---

## 5. プリセット横断方針

| プリセット | サテライトモジュール | 発火率（期待）               |
| ---------- | -------------------- | ---------------------------- |
| **標準**   | 有効（同一ゲート）   | 低〜中                       |
| **保守**   | 有効                 | **低**（本命軸多い）         |
| **分散**   | 有効                 | **低**（本線多点）           |
| **積極**   | 有効                 | 中                           |
| **勝負**   | 有効                 | 中（本命軸時は GR-4 で除外） |

モジュールは **1 実装・全プリセット共通**。差は **本線馬単の定義**（preset MILP 出力）のみ。

---

## 6. リスクと緩和

| リスク                 | 緩和                                                          |
| ---------------------- | ------------------------------------------------------------- |
| 逆順オッズ推定が粗い   | BT 決済は **DB 補助 CSV の実払戻** を正とする                 |
| 本線と二重カウント     | サテライト予算を `B_disp` 外に固定                            |
| 脚質ラベル欠損         | R0 は脚質 OFF · R1 で JOIN 率を evidence に記録               |
| 勝負プリセットとの混同 | UI ラベル「逆順参考」· `ticket_role=satellite_reverse_exacta` |

---

## 7. 関連正本（実装後に同期）

| 文書                                                                                   | 同期タイミング                        |
| -------------------------------------------------------------------------------------- | ------------------------------------- |
| [`docs/spec/optimization-design.md`](../../../spec/optimization-design.md) §6          | R3 実装時 — サテライト節追加          |
| [`docs/spec/api-and-data-contract.md`](../../../spec/api-and-data-contract.md)         | R3 — `reference_tickets` / メタデータ |
| [`docs/spec/webui-guide.md`](../../../spec/webui-guide.md) §9.10 / PAT                 | R3 — 表示分離                         |
| [`docs/guide/backtest_reporting_guide.md`](../../../guide/backtest_reporting_guide.md) | R0 evidence テンプレ参照              |

---

## 8. 改訂履歴

| 日付       | 内容                                                   |
| ---------- | ------------------------------------------------------ |
| 2026-06-04 | 初版 — Phase R 全体計画 · Gate R ドラフト · R0–R4 構成 |
| 2026-06-04 | PLAY 廃止に伴い PRO 単一 vessel にスコープ整理         |
| 2026-06-04 | Gate R 合議 **不採用** — Phase R クローズ              |
