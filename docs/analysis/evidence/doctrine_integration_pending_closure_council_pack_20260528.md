# Doctrine Integration — 保留事項一括合議パック — 2026-05-28

## 概要

2026-05-25〜2026-05-28 に分散実施した部分合議・延期項目のうち、**本日時点で未決の論点を 1 セッションに集約**する。Gate 正式判定（層 A forward 必須）は物理的ブロッカーがあるため **延期可決**のみ。§10 延期 4 件・P4 Hard/OPT・P17 legacy 等は **今回可決**する。

**正本**: [checklist §3–§4](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)

---

## 開催情報

| 項目     | 内容                                                                                                                                                        |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 合議日時 | 2026-05-28                                                                                                                                                  |
| 形式     | 三者合議（運用 + モデル + 思想）                                                                                                                            |
| 権限     | Plan §10 / §9.1.2 / Gate 規律。層 A 未到達項目の PASS 確定は禁止                                                                                            |
| 出力     | [minutes](./doctrine_integration_pending_closure_council_minutes_20260528.md) / [ballot](./doctrine_integration_pending_closure_council_ballot_20260528.md) |

---

## 共通ブロッカー（全 Gate 正式）

| 項目          | 状態                                                                          |
| ------------- | ----------------------------------------------------------------------------- |
| `w1_ready`    | **false** — [forward probe](./doctrine_integration_gate1_forward_20260526.md) |
| w23–w26 DB 行 | **0 行**（2026-05-26 プローブ）                                               |
| 層 A 週次     | `run_doctrine_layer_a_weekly.sh` **未実行**                                   |
| P13 層 A 1 週 | **未達**（層 B 2 週のみ充足）                                                 |

**規律**: 層 B evidence を Gate 正式 PASS に混在させない（checklist §2.2）。

---

## 論点一覧

### A. Gate 正式・層 A 依存（延期可決のみ）

| ID               | 論点                                    | 推奨     | 再開条件                                                                                                       |
| ---------------- | --------------------------------------- | -------- | -------------------------------------------------------------------------------------------------------------- |
| **G1-SESSION-B** | Gate 1 セッション B 正式                | **延期** | W1=w23 + W2=w24 連続2週 PASS                                                                                   |
| **G1-FORMAL**    | Gate 1 正式通過                         | **延期** | 同上 + P13 層 A 1 週 + P1 採用ゲート                                                                           |
| **G2-FORMAL**    | Gate 2 正式通過                         | **延期** | 層 A 連続2週 + §3.2 全条件（waiver 除く）                                                                      |
| **G3-FORMAL**    | Gate 3 正式通過                         | **延期** | 層 A 連続2週 + §3.3 全条件                                                                                     |
| **G4-FORMAL**    | Gate 4 正式通過                         | **延期** | 層 A **連続4週** + §3.4 全条件                                                                                 |
| **G4-P5-D1-R1**  | P5 `decision_score_threshold>0` Prod GO | **延期** | 層 A 4 週 PASS + Stage 3 #2–4 — [stage3 minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md) |

### B. §10 延期 4 件（今回可決）

| ID         | 論点                                             | 推奨案 | 根拠資料                                                                                                 |
| ---------- | ------------------------------------------------ | ------ | -------------------------------------------------------------------------------------------------------- |
| **S10-10** | brier_per_zone / ece / shap_direction 採用ゲート | **A**  | [deferred schedule](./doctrine_integration_s10_deferred_council_schedule_20260525.md)                    |
| **S10-11** | 機会損失の意図的受容 — 運用者教育                | **A**  | P12 `no_bet_breakdown` 週次 — [P12 batch](./doctrine_integration_P12_no_bet_breakdown_batch_20260527.md) |
| **S10-13** | 現在地トレース — 頻度・記録様式                  | **A**  | checklist §4.22 / Plan §2.5                                                                              |
| **S10-15** | DD 長さ 8 週 / 回復 3 倍                         | **A**  | [#15 brief](./doctrine_integration_s10_15_dd_threshold_brief_20260527.md)                                |

#### S10-10 案 A（推奨）

- 3 指標を **採用ゲート候補として原則承認**（追加対象とする）
- **数値閾値・正本反映**（`operations-guide.md` §4）は **Gate 2 正式通過後**（暫定 2026-08-18 週維持）
- SHAP 方向は P8 四半期フォローと統合

#### S10-11 案 A（推奨）

- 教育スコープ: Vol.IV §02-a「機会損失受容」の定義 + P12 三発火源内訳の読み方
- 成果物: 運用責任者向け **1 ページブリーフ**（2026-08-04 週配布目標）
- 合議本体は本日可決。配布は W6 常設

#### S10-13 案 A（推奨）

- 頻度: **四半期 1 回**（Q3 初回 = 2026-09-15 週）
- 記録: checklist §4.22 行追加 + `docs/analysis/evidence/quarter_<yyyymm>_present_position.md`
- 入力: `mvp_weekly` の `roi_proxy_corrected` / `max_drawdown` / `n_bets`

#### S10-15 案 A（推奨）

- **8 週 / 3 倍を維持**（Plan §9.1.2 初期値）
- 計測起点: **採用ゲート baseline** から
- zone_share anchor 外れ: **独立警報**（#15 閾値変更の根拠にしない）
- 正本反映: Gate 2 前 WF 完了後に `methodology-and-metrics.md` §5 追記（2026-08-04 週目標維持）

### C. P4 Hard / 最適化（今回可決）

| ID                   | 論点                           | 推奨     | 根拠                                                                                         |
| -------------------- | ------------------------------ | -------- | -------------------------------------------------------------------------------------------- |
| **P4-HARD-DOCTRINE** | Hard α=0.20 不通過時の思想改訂 | **案 A** | [hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md) — gate10 未達・分布不一致 |
| **P4-OPT-PRIORITY**  | P4-OPT-1〜4 優先度             | **可決** | [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)               |

#### P4-HARD-DOCTRINE 案 A

- **思想改訂は不要** — Tenet iv 発動条件未満（数値が思想に「勝った」事実ではなく **採用ゲート分布で Firm に負け**）
- 本番: **Firm bounded 維持**、Hard 本番採用 **禁止**（層 B 正本）
- Gate 4 #1: 層 A forward 後に Firm vs Hard を再評価（Hard 自動採用なし）

#### P4-OPT-PRIORITY 優先順

1. **P4-OPT-2** — OOF top-K → gate10 PASS のみ best 化（Gate 4 前目標）
2. **P4-OPT-4** — 横並び replay 監査スクリプト（OPT-2 と同バッチ）
3. **P4-OPT-1** — holdout 窓を objective に追加
4. **P4-OPT-3** — Hard 常時 doctrine_penalty（研究優先・本番前提なし）

### D. P17 / 本番反映（確認・延期）

| ID                | 論点                     | 推奨     | 根拠                                                                                                      |
| ----------------- | ------------------------ | -------- | --------------------------------------------------------------------------------------------------------- |
| **P17-LEGACY-GO** | レガシー UI コード削除   | **延期** | Stage 5 1 週統計 + legacy API 0 access — [monitor](./doctrine_integration_P17_stage5_monitor_20260527.md) |
| **P17-STAGE5**    | Stage 5 観察完了         | **延期** | w23 未到達                                                                                                |
| **P6-PROD-GO**    | P6 本番 ON               | **延期** | 2026-05-27 案 D 確定 — SKIP 週 Shadow 後                                                                  |
| **P1-PHASE-1C**   | ¼ Kelly フル移行         | **延期** | Gate 1 正式通過後                                                                                         |
| **UI-P17-P2**     | §9.8.9 P2 残（icons 等） | **延期** | 次クォーター候補 — [UI minutes](./doctrine_integration_P17_ui_council_minutes_20260528.md)                |

---

## 推奨一括採用

**案 A**: 上表の推奨を **そのまま可決**（Gate 正式・層 A 依存はすべて **延期可決**）。

---

## 参照

- [checklist](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
- [Gate1 forward](./doctrine_integration_gate1_forward_20260526.md)
- [Gate2 formal prep](./doctrine_integration_gate2_formal_prep_20260527.md)
- [Gate3 formal prep](./doctrine_integration_gate3_formal_prep_20260527.md)
- [Gate4 formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)
- [s10 deferred schedule](./doctrine_integration_s10_deferred_council_schedule_20260525.md)
