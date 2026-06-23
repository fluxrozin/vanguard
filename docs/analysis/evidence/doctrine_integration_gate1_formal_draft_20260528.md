# Doctrine Integration Gate 1 正式判定 — 下書き — 2026-05-28

## 概要

checklist §3.1 の Gate 1 通過条件について、**§B（層 B 完了）** と **§A（層 A forward）** を分離して整理する。本書は **正式判定の下書き** であり、セッション B 合議前の準備テンプレートである。正式判定時は `doctrine_integration_gate1_<判定日>.md` にコピーし判定結果を記入する。

> **2026-06-23 更新**: §A の現在地は [session_b_formal_prep](./doctrine_integration_gate1_session_b_formal_prep_20260623.md) · [session_b_council_pack](./doctrine_integration_gate1_session_b_council_pack_20260623.md) を正本とする。W1–W2 採用ゲート **未達**（prod n_bets=0）。

**加速トラック**: 層 B 中期 4 週 + 層 A **連続 2 週** PASS が Gate 1 通過条件。

---

## §B — 層 B（過去週 replay）— 事前計算済み

### §3.1.1 通過条件チェックリスト（層 B 部分）

| #   | 条件                                              | 状態      | 根拠                                                                                                                                                               |
| --- | ------------------------------------------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1   | P1 ⅛ Kelly 本番反映（層 B 中期 4 週 Shadow PASS） | ✅        | [P1 mid4](./doctrine_integration_P1_mid4_shadow_merge_go_20260525.md) / [merge_go_batch](../../artifacts/monitoring/doctrine_layer_a/merge_go_batch_20260525.json) |
| 2   | P7 auto-halt 4 トリガ Shadow 検証                 | ✅        | [rehearsal](./doctrine_integration_P7_auto_halt_rehearsal_20260525.md)                                                                                             |
| 3   | P7 復帰手順正本化                                 | ✅        | `operations-guide.md` §4.3.4                                                                                                                                       |
| 4   | P7 短窓トリガ（§10 #16）                          | ✅ 見送り | [trigger council](./doctrine_integration_s10_16_trigger_council_20260525.md)                                                                                       |
| 5   | P2 Layer1 OOF Brier 不変                          | ✅        | [P2 brier](./doctrine_integration_P2_layer1_brier_20260525.md)                                                                                                     |
| 6   | P4 Soft penalty 見送り（α=0.0）                   | ✅        | [P4 soft](./doctrine_integration_P4_soft_20260525.md)                                                                                                              |
| 7   | P13 doctrine_alignment 層 B 2 週連続              | ✅        | [layer b streak](./doctrine_integration_P13_layer_b_streak_20260526.md)（w19, w20）                                                                                |
| 8   | Gate 1 前 3 ストラタ rehearsal                    | ✅        | [rehearsal](./doctrine_integration_gate1_rehearsal_20260525.md)（early / mid / late **PASS**）                                                                     |

### 層 B サマリ

| ストラタ | 週      | 判定 |
| -------- | ------- | ---- |
| early    | w06–w08 | PASS |
| mid      | w10–w13 | PASS |
| late     | w18–w20 | PASS |

**層 B+ 補強（Gate 本編外）**: P3 Prod GO 後 w10–w13 再 replay — [B+-4](./doctrine_integration_layer_b_plus_prod_post_p3_go_20260528.md)（差分記録のみ・§A 代用不可）

---

## §A — 層 A（forward 正式判定）— DB 到達待ち

### forward 週マップ

| Doctrine | ISO 週  | 期間              |
| -------- | ------- | ----------------- |
| W1       | 2026w23 | 2026-06-01〜06-07 |
| W2       | 2026w24 | 2026-06-08〜06-14 |
| W3       | 2026w25 | 2026-06-15〜06-21 |
| W4       | 2026w26 | 2026-06-22〜06-28 |

### 2026-05-28 プローブ状況

```json
{
  "p0_ready": false,
  "w1_ready": false,
  "db_ready_count": 0,
  "p0_week_label": "2026w22",
  "p0_week.db_entry_rows": 0
}
```

正本: `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`（**2026-05-28T07:55 UTC** — [batch](./doctrine_integration_pre_data_wait_ops_batch_20260528c.md)）

### §3.1.1 通過条件チェックリスト（層 A 部分）

| #   | 条件                                      | 状態 | 備考                      |
| --- | ----------------------------------------- | ---- | ------------------------- |
| 1   | P1 採用ゲート PASS（加速: 層 A **2 週**） | ⏳   | W1=w23 / W2=w24 DB 未到達 |
| 2   | `roi_proxy_corrected ≥ 1.00`              | ⏳   | forward 週次              |
| 3   | `max_drawdown ≥ -0.20`                    | ⏳   | forward 週次              |
| 4   | `n_bets ≥ 150`                            | ⏳   | forward 週次              |
| 5   | P13 doctrine_alignment 層 A 1 週以上      | ⏳   | W1=2026w23 到達待ち       |

### 週次ステータス（§A）

| Doctrine | 週      | prod | shadow | 採用ゲート | P13 | 判定                  |
| -------- | ------- | ---- | ------ | ---------- | --- | --------------------- |
| W1       | 2026w23 | ❌   | ❌     | ❌         | ❌  | **未実行**（DB 0 行） |
| W2       | 2026w24 | ❌   | ❌     | ❌         | ❌  | **未実行**            |
| W3       | 2026w25 | ❌   | ❌     | —          | —   | 加速 Gate 1 では不要  |
| W4       | 2026w26 | ❌   | ❌     | —          | —   | 加速 Gate 1 では不要  |

詳細: [forward 進捗](./doctrine_integration_gate1_forward_20260526.md)

---

## §3.1.2 通過判定結果（未記入）

| 項目         | 値                                                                                                                                  |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------- |
| 判定日時     | **未定**（層 A W1–W2 PASS 後・セッション B）                                                                                        |
| 判定者署名   | —                                                                                                                                   |
| 判定結果     | **保留（延期可決 2026-06-23）** — [session B minutes](../evidence/doctrine_integration_gate1_session_b_council_minutes_20260623.md) |
| セッション B | **2026-06-23 実施** — G1-B1 否決 · G1-B2 案 B 延期可決 · 再開: 採用ゲート連続 2 週 PASS                                             |

---

## Gate 1 合議前タスク

1. [x] 層 B: 3 ストラタ rehearsal PASS
2. [x] 層 B: P13 alignment 2 週連続
3. [x] 層 B+: B+-4 prod TOML 後 w10–w13 再 replay — [B+-4](./doctrine_integration_layer_b_plus_prod_post_p3_go_20260528.md)
4. [x] 日次: forward プローブ — w22/w23 **0 行**（2026-05-28）
5. [x] 日次: P17 Stage 5 監視 — legacy 410 / PRO・PLAY 200
6. [x] 日次: layer A dry-run w23 — **PASS**
7. [ ] `p0_ready` → P0 w22 全鎖実行
8. [ ] `w1_ready` → 層 A W1 本実行 + evidence エクスポート
9. [ ] 層 A W1–W2 PASS → セッション B 合議
10. [ ] 本下書きを `doctrine_integration_gate1_<判定日>.md` にコピーし判定結果を記入

---

## 参照

- [checklist §3.1](../../history/plans/doctrine-integration/doctrine-integration-checklist.md)
- [Gate 1 セッション A 議事録](./doctrine_integration_gate1_council_minutes_20260525.md)
- [P0 w22 data wait](./doctrine_integration_p0_w22_data_wait_20260526.md)
- [runbook §0.8.4](../../history/plans/doctrine-integration/doctrine-integration-runbook.md)
