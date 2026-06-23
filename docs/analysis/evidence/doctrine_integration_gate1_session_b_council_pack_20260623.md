# Doctrine Integration Gate 1 — セッション B 合議準備パック — 2026-06-23

## 1. 目的と位置づけ

| 項目   | 内容                                                                                                                          |
| ------ | ----------------------------------------------------------------------------------------------------------------------------- |
| 対象   | **Gate 1 セッション B** — σ 管理 **正式判定**（加速トラック · 層 A W1–W2）                                                    |
| 判定者 | 運用責任者 + モデル責任者 + 思想責任者                                                                                        |
| 正本   | checklist §3.1 · Plan §4.7 · [formal prep](./doctrine_integration_gate1_session_b_formal_prep_20260623.md)                    |
| 本書   | **合議前配布用**。決議は [ballot](./doctrine_integration_gate1_session_b_council_ballot_20260623.md) / 議事録（合議日に起票） |

**スコープ内**

- Gate 1 正式通過 / 延期 / 条件付き waiver / 不通過
- ¼ Kelly フル移行（Phase 1.C）の可否

**スコープ外**

- Gate 2–4 正式判定
- W3（2026w25）以降の採用ゲート確定（参考数値のみ添付）
- 本番 TOML の合議なし一括差替

**前提合議**: セッション A（2026-05-25）— [minutes](./doctrine_integration_gate1_council_minutes_20260525.md)

---

## 2. 背景（2026-05-28 延期からの差分）

| 日付       | イベント                                                                                                                                                        |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-05-28 | Session B **延期可決** — w23/w24 DB 0 行 — [pending closure](./doctrine_integration_pending_closure_council_minutes_20260528.md)                                |
| 2026-06-08 | W1 層 A 本実行 — [gate1 forward](./doctrine_integration_gate1_forward_20260608.md)                                                                              |
| 2026-06-23 | W2/W3 層 A 完走 — [forward](./doctrine_integration_gate1_forward_20260623.md) · [w24 prep](./p0a_w24_prep_20260623.md) · [w25 prep](./p0a_w25_prep_20260623.md) |

**いま起きていること**: 週次パイプラインは W1–W3 まで回った。一方 prod 週次は **慎重モード（shrink/stop）** が続き、W1–W2 の **賭け件数が 150 件に届いていない**。

---

## 3. 決議事項

### G1-B1 — Gate 1 正式通過（加速 · W1–W2）

| 案       | 内容                                                                  | 推奨 |
| -------- | --------------------------------------------------------------------- | ---- |
| **可決** | §B + §A W1–W2 が checklist §3.1.1 を満たす → ¼ Kelly フル移行 PR 起票 | ❌   |
| **否決** | 採用ゲート未達のため通過不可                                          | ✅   |

**否決根拠（機械可読）**

| 週      | n_bets（prod） | 閾値 | roi 補正後 | dd  | 採用ゲート |
| ------- | -------------- | ---- | ---------- | --- | ---------- |
| 2026w23 | 0              | ≥150 | 0.0        | 0.0 | ❌         |
| 2026w24 | 0              | ≥150 | 0.0        | 0.0 | ❌         |

### G1-B2 — Session B 結論（延期 / waiver / 不通過）

| 案    | 内容                                                                                            | 推奨     |
| ----- | ----------------------------------------------------------------------------------------------- | -------- |
| **B** | **延期可決** — `n_bets≥150` の連続 2 forward 週が揃うまで Gate 1 正式を保留                     | ✅       |
| **C** | **条件付き waiver** — パイプライン 2週 + P1 shadow PASS を記録のみ。¼ Kelly フルは **禁止継続** | 次点     |
| **D** | **不通過** — ⅛ Kelly 撤回 · runbook §1.7 ロールバック検討                                       | 最終手段 |

#### 案 B — 延期可決の再開条件（提案）

1. W1–W2 相当の **連続 2 週**で prod 採用ゲート PASS（`adoption_gate_pass=true`）
2. 各週 `bash scripts/run_doctrine_layer_a_weekly.sh <week>` または P0-A 後 `--skip-primary`
3. [formal prep §2](./doctrine_integration_gate1_session_b_formal_prep_20260623.md) 表を更新し Session B **再招集**

#### 案 C — 条件付き waiver の境界（提案）

- **許可**: 「層 A forward 2 週の **手順完走**」を checklist §4.17 に `[x]` 記録（**Gate 1 通過ではない**）
- **禁止**: `kelly_fraction=0.25` 本番反映 · Gate 2 以降の前提昇格
- **再評価**: 最初の `n_bets≥150` forward 週到達時に G1-B1 を再表決

### G1-B3 — P1 ¼ Kelly フル移行（Phase 1.C）

| 案     | 内容                      | 推奨        |
| ------ | ------------------------- | ----------- |
| 起票   | Gate 1 **正式通過**が前提 | ❌ 本日不可 |
| 見送り | ⅛ Kelly 維持              | ✅          |

---

## 4. §B サマリ（再掲 · 変更なし）

層 B 3 ストラタ · P13 2週 · P1 mid4 Shadow · P7 rehearsal — すべて PASS。詳細は [formal draft §B](./doctrine_integration_gate1_formal_draft_20260528.md)。

---

## 5. §A サマリ（W1–W3 · 2026-06-23）

| Doctrine | 週      | prod | shadow | P1 shadow | 採用ゲート | 運用 action      |
| -------- | ------- | ---- | ------ | --------- | ---------- | ---------------- |
| W1       | 2026w23 | ✅   | ✅     | ✅        | ❌         | shrink           |
| W2       | 2026w24 | ✅   | ✅     | ✅        | ❌         | stop             |
| W3       | 2026w25 | ✅   | ✅     | ❌        | ❌         | stop · auto_halt |

forward 正本: [gate1_forward_20260623](./doctrine_integration_gate1_forward_20260623.md)

---

## 6. 役割別事前確認

### 運用責任者

- [ ] shrink/stop 週に prod `n_bets=0` となる仕様を理解したか
- [ ] 延期時の週次監視（`mvp_weekly` · auto_halt）手順
- [ ] ロールバック PR 起票経路（案 D 時）

### モデル責任者

- [ ] W1–W2 shadow Kelly（109 / 147 件）と prod 0 件の乖離を確認したか
- [ ] w25 auto_halt 発火（`consecutive_losses_20` · `weekly_roi_below_0_7`）の妥当性
- [ ] merge_go_batch / rehearsal 数値に異論がないか

### 思想責任者

- [ ] ガードレール週を採用ゲート外とする設計が Tenet iii（σ 管理）と整合するか
- [ ] 2 週短縮ルール（セッション A）と「数値未達延期」の整合
- [ ] 案 C waiver が「質・量・時間」制約を毀損しないか

---

## 7. 配布物一覧

| #   | 資料                | パス                                                                                         |
| --- | ------------------- | -------------------------------------------------------------------------------------------- |
| 1   | 本パック            | 本ファイル                                                                                   |
| 2   | 正式準備            | [session_b_formal_prep](./doctrine_integration_gate1_session_b_formal_prep_20260623.md)      |
| 3   | 投票用紙            | [session_b_ballot](./doctrine_integration_gate1_session_b_council_ballot_20260623.md)        |
| 4   | forward 進捗        | [gate1_forward_20260623](./doctrine_integration_gate1_forward_20260623.md)                   |
| 5   | Gate 1 下書き §B    | [formal_draft](./doctrine_integration_gate1_formal_draft_20260528.md)                        |
| 6   | セッション A 議事録 | [gate1_minutes_20260525](./doctrine_integration_gate1_council_minutes_20260525.md)           |
| 7   | checklist §3.1      | [checklist §3.1](../../history/plans/doctrine-integration/doctrine-integration-checklist.md) |
| 8   | JSON 正本           | `artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json`                            |

---

## 8. 合議後タスク（チェックリスト連動）

| 決議               | 更新先                                                                |
| ------------------ | --------------------------------------------------------------------- |
| G1-B1 否決         | §3.1.2 は未記入のまま                                                 |
| G1-B2 案 B 可決    | checklist §4.17 Session B「延期可決」→ 再開条件追記 · backlog Gate 行 |
| G1-B2 案 C 可決    | checklist §4.17 `[x]`（手順完走）· Gate 1 通過は **未**               |
| G1-B2 案 D 可決    | `doctrine_integration_gate1_fail_<date>.md` · runbook §1.7            |
| G1-B1 可決（将来） | `doctrine_integration_gate1_<date>.md` · §3.1.2 · ¼ Kelly PR          |

---

## 9. 関連コマンド

```bash
uv run task analysis:check-doctrine-w1-preflight
uv run task analysis:check-doctrine-gate1-forward
uv run task analysis:export-doctrine-gate1-forward-evidence
uv run task analysis:probe-doctrine-forward-weeks
```
