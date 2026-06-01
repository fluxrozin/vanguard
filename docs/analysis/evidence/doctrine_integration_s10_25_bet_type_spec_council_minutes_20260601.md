# Doctrine Integration C#25 — BetTypeSpec 議事録 — 2026-06-01

**正本**: Plan §5.1.6 / §10 C#25 · R#21（Vol.III §08）· [`optimization-design.md`](../../spec/optimization-design.md) §10.8

---

## 開催情報

| 項目       | 内容                                                         |
| ---------- | ------------------------------------------------------------ |
| 合議日時   | 2026-06-01                                                   |
| セッション | **C#25 — BetTypeSpec 正本化**（R#21 券種別相対1点掛け金）    |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**可決**） |
| 触媒       | Plan v2.8.1 レビュー · R#21 部分整合クローズ                 |

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議サマリ

| ID       | 結論     | 採用案                                                                     |
| -------- | -------- | -------------------------------------------------------------------------- |
| **C#25** | **可決** | **案 A** — `bet_type_spec.py` 独立正本 · 相対 `stake_unit_multiplier` のみ |

---

## C#25 決議詳細（案 A）

### 1. 制度（可決）

| 項目                | 内容                                                                                                                     |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| **配置**            | `src/vanguard/analysis/bet_type_spec.py`（純粋関数・8 券種固定表）                                                       |
| **責務**            | ② 賭け金計算層の **券種別 1 点あたり相対比**（Vol.III §08 暗黙知の機械可読化）                                           |
| **Kelly 優先**      | `compute_fractional_kelly_stake` / `fixed_bet_amount` の出力が **絶対額の正本**。multiplier は **形状**のみ付与          |
| **適用順**          | `_compute_bet_amount(bet_type=...)` → `apply_tactic_stake_policy`（既存 §C）の順を維持                                   |
| **w\_\* / MILP**    | ③ 券種予算配分（`bet_type_weights`・`w_*`）とは **別軸**。混同禁止                                                       |
| **典型点数**        | §08 の点数帯は **思想指針**（Plan §11.6）。BetTypeSpec に **定数化しない**                                               |
| **最大 N 券種制約** | **導入しない**（§6.3 / §08 補論）                                                                                        |
| **戦術プリセット**  | multiplier は **券種不変**。戦術差は既存の `TacticProfile.bet_type_weights` / `ticket_slot_jpy` が担う（C#23 / v2 維持） |
| **検証**            | **層 B** replay で ROI ±5% / max_dd 非悪化を確認後 staging ON。Gate 1（層 A）**不要**                                    |
| **本番 ON**         | `VANGUARD_BET_TYPE_SPEC=1`（staging 観察後・Prod TOML 反映は P1 系合議と同型の evidence 起票）                           |
| **Optuna**          | 本期は **v1 固定**。bounded 調整は Pattern 01 候補として **四半期合議**に委ねる（戦術プリセット探索次元には入れない）    |

### 2. v1 暫定正本 — `stake_unit_multiplier`（三連単 = 1.0 基準）

Doctrine Vol.III §01 正本順序。複勝・ワイドを厚く、三連系を薄く（§08 志向）。

| 券種 (`BetType`)     | v1 multiplier |
| -------------------- | ------------- |
| `win`（単勝）        | 2.5           |
| `show`（複勝）       | 3.0           |
| `frame_quinella`     | 2.0           |
| `quinella`（馬連）   | 2.0           |
| `wide`（ワイド）     | 3.0           |
| `exacta`（馬単）     | 2.5           |
| `trio`（三連複）     | 1.0           |
| `trifecta`（三連単） | 1.0           |

**適用式**: `unit = round_100(base_jpy * multiplier[bet_type])`、ただし `min_stake_jpy`（100）および `kelly_max_bet_per_ticket` / `tactic_stake_policy` cap を順に適用。

**改定**: v1 数値の変更は **四半期合議**または層 B 再 replay 付き合議のみ（Optuna 自動探索は本期禁止）。

### 3. 否決案

| 案    | 内容                                            | 結果                                                |
| ----- | ----------------------------------------------- | --------------------------------------------------- |
| **B** | `TacticProfile` 内包（プリセット別 multiplier） | 否決 — §08 厚/薄は券種本性、§07 差は `w_*` で表現済 |
| **C** | §08 典型点数をコード定数化                      | 否決 — Plan §11.6 違反                              |
| **D** | 現状維持（`w_*` 間接表現のみ）                  | 否決 — R#21 部分整合のまま                          |

---

## 可決後アクション

| 優先 | タスク                                                             | 状態     |
| ---- | ------------------------------------------------------------------ | -------- |
| 1    | Plan §5.1.6 · §10.2 反映                                           | **完了** |
| 2    | `bet_type_spec.py` 実装 + `_compute_bet_amount(bet_type=...)` 配線 | 未着手   |
| 3    | 層 B replay 証跡 `doctrine_integration_bet_type_spec_layer_b_*.md` | 未着手   |
| 4    | `optimization-design.md` §10.8.2–§10.8.3 spec 正本化               | **完了** |
| 5    | R#21 受容地図 · glossary · webui · operations 同期                 | **完了** |
| 6    | `system-design.md` §5.3 · execution-backlog C#25 行                | **完了** |

---

## 署名

三者合議により **C#25 案 A 可決** とする（2026-06-01）。
