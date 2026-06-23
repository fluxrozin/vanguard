# Doctrine Integration Gate 1 — セッション B 正式準備 — 2026-06-23

## 要点

- **層 B（§B）**: 2026-05-28 下書きどおり **充足済み** — [formal draft §B](./doctrine_integration_gate1_formal_draft_20260528.md)
- **層 A（§A）**: W1–W3 の **週次パイプライン完走**（2026-06-23）— prod + shadow + diff
- **採用ゲート（W1–W2）**: **未達** — prod `n_bets=0`（shrink/stop · ガードレール週）
- **合議判断**: 正式 **通過** は数値上不可。**延期** / **条件付き waiver** / **不通過** のいずれかを Session B で決める

正本 JSON: `artifacts/monitoring/doctrine_layer_a/gate1_forward_status.json`（`generated_at` 2026-06-23）

---

## 1. 開催前提（checklist §3.1 · pack §4.1 更新）

| 項目                   | 必要                                | 現状（2026-06-23）   | 判定      |
| ---------------------- | ----------------------------------- | -------------------- | --------- |
| セッション A           | G1-A1〜A5 可決                      | ✅ 2026-05-25        | OK        |
| 層 B rehearsal         | 3 ストラタ PASS                     | ✅                   | OK        |
| P13 加速               | B 2週 + A 1週                       | ✅ w19/w20 + W1      | OK        |
| 層 A W1–W2 週次        | prod + shadow + diff                | ✅ w23 · w24         | OK        |
| **W1–W2 採用ゲート**   | roi≥1.0 · dd≥-0.30 · **n_bets≥150** | ❌ 両週 **n_bets=0** | **BLOCK** |
| P1 shadow（W1–W2）     | diff 閾値内                         | ✅ w23 · w24         | OK        |
| P13 doctrine_alignment | 層 A 1週以上                        | ✅ W1–W3             | OK        |

**結論**: Session B **開催は可能**（パイプライン・P13・P1 shadow は揃った）。ただし **checklist §3.1.1 の採用ゲート通過としての「可決」は W1–W2 単体では不可**。

---

## 2. §A — forward 週次（W1–W3）

| Doctrine | ISO 週  | prod | shadow | diff | 採用ゲート | P1 shadow | P13 | prod n_bets | prod ROI 補正後 | 備考               |
| -------- | ------- | ---- | ------ | ---- | ---------- | --------- | --- | ----------- | --------------- | ------------------ |
| W1       | 2026w23 | ✅   | ✅     | ✅   | ❌         | ✅        | ✅  | **0**       | 0.0             | shrink · guardrail |
| W2       | 2026w24 | ✅   | ✅     | ✅   | ❌         | ✅        | ✅  | **0**       | 0.0             | stop · guardrail   |
| W3       | 2026w25 | ✅   | ✅     | ✅   | ❌         | ❌        | ❌  | 8           | 128.8%          | stop · auto_halt   |

詳細: [gate1 forward 2026-06-23](./doctrine_integration_gate1_forward_20260623.md)

### 2.1 採用ゲート未達の主因

prod 週次 JSON の `n_bets` は **運用推奨（shrink/stop）適用後** の集計である。W1–W2 はガードレール発動により **prod 側 0 件** となった一方、shadow Kelly 再監査では w23 **109 件** · w24 **147 件** のシミュレーションが存在する（`mvp_weekly/*_shadow_kelly_full.json`）。

**規律**: 採用ゲート判定は **prod 週次 JSON 正本**（`adoption_gate_pass`）— shadow 件数で prod を置き換えない（[adoption-gate 規約](../../.cursor/rules/adoption-gate.mdc)）。

### 2.2 zone_share（観測専用 · Gate 不通過理由にしない）

| 週  | A    | B    | C    | anchor 内 |
| --- | ---- | ---- | ---- | --------- |
| w23 | 0.14 | 0.81 | 0.05 | ❌        |
| w24 | 0.01 | 0.46 | 0.53 | ❌        |
| w25 | 0.00 | 0.00 | 0.00 | ❌        |

---

## 3. §B — 層 B（変更なし）

[formal draft §B](./doctrine_integration_gate1_formal_draft_20260528.md) を正本とする。merge_go_batch · gate1 rehearsal · P13 層 B 2週は **2026-05-26 時点で PASS 済み**。

---

## 4. 合議オプション（Session B 論点）

| 案    | 内容                                                                                                  | 推奨                            |
| ----- | ----------------------------------------------------------------------------------------------------- | ------------------------------- |
| **A** | Gate 1 **正式通過** — ¼ Kelly フル移行 PR 起票                                                        | ❌ 不可（W1–W2 採用ゲート未達） |
| **B** | **延期可決** — `n_bets≥150` を W1–W2（または代替 forward 2 週）で満たすまで再開                       | ✅ **推奨**                     |
| **C** | **条件付き waiver** — パイプライン 2週 + P1 shadow のみ充足と記録し、¼ Kelly フルは数値達成週まで禁止 | 次点                            |
| **D** | **不通過** — runbook §1.7 ロールバック検討                                                            | 最終手段                        |

**案 B 再開条件（案）**:

1. forward 週で prod `n_bets≥150` かつ roi · dd 閾値 PASS の **連続 2 週**
2. 各週 `run_doctrine_layer_a_weekly.sh` 完走
3. 本準備書 §2 表を更新して Session B 再招集

---

## 5. 可決時フォロー（案 A のみ — 現時点は非推奨）

1. `doctrine_integration_gate1_<yyyymmdd>.md` 起票（pack §5 テンプレ）
2. checklist §3.1.2 判定記入
3. ¼ Kelly フル（`kelly_fraction=0.25`）移行 PR — Plan §5.1.2 Phase 1.C

---

## 6. 関連コマンド

```bash
uv run task analysis:check-doctrine-gate1-forward
uv run task analysis:export-doctrine-gate1-forward-evidence
uv run python scripts/run_doctrine_layer_a_weekly.py --week-label 2026w24 --skip-primary
```

---

## 7. 更新履歴

| 日付       | 内容                                                                                                                                            |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-23 | **Session B 合議** — G1-B1 否決 · G1-B2 延期可決 · G1-B3 見送り — [minutes](./doctrine_integration_gate1_session_b_council_minutes_20260623.md) |
| 2026-06-23 | W1–W3 層 A 完走後の Session B 準備 — 採用ゲート BLOCK 明示                                                                                      |
