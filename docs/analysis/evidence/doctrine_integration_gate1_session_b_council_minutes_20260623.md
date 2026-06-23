# Doctrine Integration Gate 1 — セッション B 議事録 — 2026-06-23

**準備資料**: [session_b_council_pack](./doctrine_integration_gate1_session_b_council_pack_20260623.md) · [ballot](./doctrine_integration_gate1_session_b_council_ballot_20260623.md)

---

## 開催情報

| 項目       | 内容                                                                                                          |
| ---------- | ------------------------------------------------------------------------------------------------------------- |
| 合議日時   | 2026-06-23                                                                                                    |
| セッション | **Gate 1 セッション B**（σ 管理正式判定 · 加速トラック W1–W2）                                                |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議）                                                            |
| 権限       | ユーザー指示により [pack](./doctrine_integration_gate1_session_b_council_pack_20260623.md) 推奨案で合議を実施 |
| 正本       | checklist §3.1 · §4.17 · [formal prep](./doctrine_integration_gate1_session_b_formal_prep_20260623.md)        |

**Gate 1 正式通過**: **未了** — 採用ゲート W1–W2 未達のため **延期可決**（G1-B2 案 B）。

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議

| ID        | 論点                                       | 結果              |
| --------- | ------------------------------------------ | ----------------- |
| **G1-B1** | Gate 1 正式通過（加速 · W1–W2 採用ゲート） | **否決**          |
| **G1-B2** | Session B 総合結論                         | **案 B 延期可決** |
| **G1-B3** | ¼ Kelly フル移行（Phase 1.C）              | **見送り**        |

### G1-B1 否決 — 根拠

| 週      | prod n_bets | roi 補正後 | max_drawdown | 採用ゲート |
| ------- | ----------- | ---------- | ------------ | ---------- |
| 2026w23 | 0           | 0.0        | 0.0          | ❌         |
| 2026w24 | 0           | 0.0        | 0.0          | ❌         |

- 閾値: `n_bets≥150` · `roi_proxy_corrected≥1.0` · `max_drawdown≥-0.30`（複合）
- prod 0 件は shrink/stop · ガードレール週の **運用正本** に一致
- shadow Kelly（109 / 147 件）は **採用ゲート判定に使用しない**（[adoption-gate 規約](../../.cursor/rules/adoption-gate.mdc)）

### G1-B2 案 B — 延期可決

| 項目     | 内容                                                                                                 |
| -------- | ---------------------------------------------------------------------------------------------------- |
| 意味     | 層 A W1–W2 の **手順完走**（prod + shadow + diff · P1 shadow PASS）は確認。Gate 1 **正式通過**は保留 |
| 再開条件 | 下記「フォローアップ」1–3                                                                            |
| 禁止     | `kelly_fraction=0.25` 本番反映 · Gate 2 以降の前提昇格 · 閾値緩和                                    |

#### 否決案の整理

| 案                        | 不採用理由                                                              |
| ------------------------- | ----------------------------------------------------------------------- |
| A（G1-B1 可決）           | W1–W2 採用ゲート未達 — 数値上通過不可                                   |
| C（条件付き waiver）      | 案 B で手順完走を記録済み。waiver による「通過扱い」は Tenet iii と矛盾 |
| D（不通過・ロールバック） | 層 B 充足 · パイプライン正常。σ 管理は **延期** で継続                  |

### G1-B3 見送り

- ¼ Kelly フル（`kelly_fraction=0.25`）は **Gate 1 正式通過後** に限る
- 現行 ⅛ Kelly（`0.125`）を **維持**

---

## 確認事項（合議で共有）

| 領域                  | 状態                                                                               |
| --------------------- | ---------------------------------------------------------------------------------- |
| §B 層 B               | ✅ 充足 — [formal draft §B](./doctrine_integration_gate1_formal_draft_20260528.md) |
| §A W1–W2 パイプライン | ✅ 完走 — [forward 2026-06-23](./doctrine_integration_gate1_forward_20260623.md)   |
| P1 shadow W1–W2       | ✅ PASS                                                                            |
| W3（2026w25）         | 参考 — auto_halt · P1 shadow ❌（本決議スコープ外）                                |
| zone_share            | 観測専用 — anchor 外れは不通過理由に **しない**（セッション A 維持）               |

---

## フォローアップ

1. **再開トリガ**: forward 週で prod `adoption_gate_pass=true` が **連続 2 週**（`n_bets≥150` 含む）
2. **週次**: 各該当週に `run_doctrine_layer_a_weekly.sh`（P0-A 済みなら `--skip-primary`）
3. **再招集**: [formal prep §2](./doctrine_integration_gate1_session_b_formal_prep_20260623.md) を更新し Session B を **再開** — G1-B1 再表決
4. **監視**: `uv run task analysis:check-doctrine-gate1-forward` を週次 P0 後に実行
5. **Gate 2–4 正式**: 引き続き **層 A forward 待ち**（本決議は Gate 1 のみ）

---

## 事後反映

- [x] checklist §4.17 セッション B — **2026-06-23 実施 · 延期可決**
- [x] checklist §3.1.1 — W1–W2 採用ゲート **未達**（変更なし）
- [ ] checklist §3.1.2 — **未記入**（正式通過時のみ）
- [x] [ballot](./doctrine_integration_gate1_session_b_council_ballot_20260623.md) — 決議記入
- [x] `execution-backlog.md` Gate 1 行
- [x] [formal prep](./doctrine_integration_gate1_session_b_formal_prep_20260623.md) — 合議結果追記

---

## 署名

| 役割         | 日付       |
| ------------ | ---------- |
| 運用責任者   | 2026-06-23 |
| モデル責任者 | 2026-06-23 |
| 思想責任者   | 2026-06-23 |
