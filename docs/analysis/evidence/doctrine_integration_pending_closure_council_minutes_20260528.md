# Doctrine Integration — 保留事項一括合議議事録 — 2026-05-28

**準備資料**: [pending closure pack](./doctrine_integration_pending_closure_council_pack_20260528.md)  
**決議票**: [pending closure ballot](./doctrine_integration_pending_closure_council_ballot_20260528.md)

---

## 開催情報

| 項目       | 内容                                                         |
| ---------- | ------------------------------------------------------------ |
| 合議日時   | 2026-05-28                                                   |
| セッション | **保留事項一括合議** — Gate 延期確定 + §10 4 件 + P4 + P17   |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**可決**） |
| 権限       | pack 推奨案 A 一括採用                                       |
| 正本       | checklist §3 / §4 / §10                                      |

**前提**: 層 A forward 未到達（`w1_ready=false`、w23–w26 **0 行**）— [forward probe](./doctrine_integration_gate1_forward_20260526.md)

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議サマリ

| 区分                      | 件数 | 結果                           |
| ------------------------- | ---- | ------------------------------ |
| Gate 正式・層 A 依存      | 6    | **延期可決**（物理ブロッカー） |
| §10 #10 / #11 / #13 / #15 | 4    | **可決**（案 A）               |
| P4 Hard / OPT             | 2    | **可決**                       |
| P17 / 本番反映            | 5    | **延期可決**（条件未達）       |

---

## A. Gate 正式 — 延期可決

| ID               | 結論         | 再開条件                                                                                                                                            |
| ---------------- | ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| **G1-SESSION-B** | **延期可決** | W1=2026w23 + W2=2026w24 連続 PASS 後、`run_doctrine_layer_a_weekly.sh` 実行                                                                         |
| **G1-FORMAL**    | **延期可決** | 層 A 2 週 + P1 採用ゲート + P13 層 A 1 週                                                                                                           |
| **G2-FORMAL**    | **延期可決** | 層 A 2 週 + §3.2（G2-P3-2/3 forward 再評価含む）                                                                                                    |
| **G3-FORMAL**    | **延期可決** | 層 A 2 週 + §3.3                                                                                                                                    |
| **G4-FORMAL**    | **延期可決** | 層 A **連続4週** + §3.4 + P17 Stage 5 統計 1 週                                                                                                     |
| **G4-P5-D1-R1**  | **延期可決** | 層 A 4 週 PASS + Stage 3 #2–4 — thr **0.05** 維持、本番 **0** 維持 — [stage3 minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md) |

**規律確認**: 層 B rehearsal / 部分合議の可決は **有効**（2026-05-27〜28 分）。Gate 正式 PASS の **代替にはならない**。

---

## B. §10 — 可決

### S10-10（#10 採用ゲート 3 指標）

| 項目     | 内容                                                                                            |
| -------- | ----------------------------------------------------------------------------------------------- |
| 結論     | **案 A 可決**                                                                                   |
| 原則     | `brier_per_zone` / `ece_per_zone` / `shap_direction_consistency` を採用ゲート**候補**として承認 |
| 閾値正本 | **Gate 2 正式通過後**に `operations-guide.md` §4 追記（暫定 **2026-08-18 週**）                 |
| SHAP     | P8 四半期フォローと統合監視                                                                     |

### S10-11（#11 機会損失 — 運用者教育）

| 項目     | 内容                                                                                                                           |
| -------- | ------------------------------------------------------------------------------------------------------------------------------ |
| 結論     | **案 A 可決**                                                                                                                  |
| スコープ | Vol.IV §02-a 定義 + P12 `no_bet_breakdown` 三発火源の読み方                                                                    |
| 成果物   | 運用責任者向け **1 ページブリーフ**                                                                                            |
| 配布目標 | **2026-08-04 週**（W6 四半期中間・[deferred schedule](./doctrine_integration_s10_deferred_council_schedule_20260525.md) 維持） |

### S10-13（#13 現在地トレース）

| 項目 | 内容                                                            |
| ---- | --------------------------------------------------------------- |
| 結論 | **案 A 可決**                                                   |
| 頻度 | **四半期 1 回**                                                 |
| 記録 | checklist §4.22 行追加 + `quarter_<yyyymm>_present_position.md` |
| 初回 | **2026-09-15 週**（Q3）                                         |

### S10-15（#15 DD 閾値）

| 項目       | 内容                                                                                                 |
| ---------- | ---------------------------------------------------------------------------------------------------- |
| 結論       | **案 A 可決** — [#15 brief](./doctrine_integration_s10_15_dd_threshold_brief_20260527.md) 推奨と一致 |
| 長さ       | DD 期間 **連続 8 週** **維持**                                                                       |
| 回復速度   | DD 発生から **3 倍** 週数超過 **維持**                                                               |
| 計測起点   | **採用ゲート baseline**                                                                              |
| zone_share | anchor 外れは **独立警報**（#15 閾値変更根拠にしない）                                               |
| 正本反映   | `methodology-and-metrics.md` §5 — **2026-08-04 週**目標維持                                          |

---

## C. P4 — 可決

### P4-HARD-DOCTRINE

| 項目     | 内容                                                                                                                                                                                                 |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 結論     | **案 A 可決** — **思想改訂不要**                                                                                                                                                                     |
| 根拠     | Hard 50t gate10 **未達**は OOF/mid4 分布不一致 — [hard bounded](./doctrine_integration_P4_hard_bounded_20260528.md) / [methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md) |
| Tenet iv | **未発動**（数値が思想に勝った事実ではない）                                                                                                                                                         |
| 本番     | **Firm bounded 維持**、Hard α=0.20 本番採用 **禁止**                                                                                                                                                 |

### P4-OPT-PRIORITY

| 優先 | ID       | 内容                               |
| ---- | -------- | ---------------------------------- |
| 1    | P4-OPT-2 | top-K → gate10 PASS のみ best 化   |
| 2    | P4-OPT-4 | 横並び replay 監査スクリプト       |
| 3    | P4-OPT-1 | holdout 窓を objective に追加      |
| 4    | P4-OPT-3 | Hard 常時 doctrine_penalty（研究） |

**Gate 4 前目標**: OPT-2 + OPT-4。いずれも **本番 TOML 置換の前提にしない**。

---

## D. P17 / 本番 — 延期可決

| ID                | 結論         | 条件                                                                                           |
| ----------------- | ------------ | ---------------------------------------------------------------------------------------------- |
| **P17-LEGACY-GO** | **延期可決** | Stage 5 統計 1 週 + legacy API アクセス 0 確認後 **別 PR**                                     |
| **P17-STAGE5**    | **延期可決** | w23 DB 到達 → 統計 1 週蓄積 — [kickoff](./doctrine_integration_P17_stage5_kickoff_20260527.md) |
| **P6-PROD-GO**    | **延期可決** | 2026-05-27 案 D 維持 — SKIP 週 Shadow replay 後                                                |
| **P1-PHASE-1C**   | **延期可決** | Gate 1 正式通過 → ¼ Kelly フル移行                                                             |
| **UI-P17-P2**     | **延期可決** | §9.8.9 P2 残 — **次クォーター候補**                                                            |

---

## フォローアップ

1. checklist §4.25 — 本合議 `[x]`
2. checklist §4.10–§4.15 — §10 4 件 `[x]` + 結論追記
3. checklist §3.4 — P4 Hard / OPT 優先度反映
4. checklist §0 — 本合議一行サマリ追記
5. `uv run task analysis:probe-doctrine-forward-weeks` — w23 到達監視（日次）
6. S10-11 ブリーフ起票 — 2026-08-04 週まで
7. P4-OPT-2 / OPT-4 — Gate 4 前 Layer B タスクとして backlog 登録

---

## 関連リンク

- [checklist §3–§4](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
- [Gate1 session A minutes](./doctrine_integration_gate1_council_minutes_20260525.md)
- [P5 stage3 minutes](./doctrine_integration_P5_stage3_council_minutes_20260528.md)
- [P17 UI minutes](./doctrine_integration_P17_ui_council_minutes_20260528.md)
- [s10 deferred schedule](./doctrine_integration_s10_deferred_council_schedule_20260525.md)
