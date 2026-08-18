# Stage1 差ゲート規則影 — 計画 — 2026-08-15

Status: **closed · 2026-08-15** — C1/C1b no_go

Lane ID: **GAP-RULE-1**  
Related:

- クロージャ [`stage1_gap_rule_scope_lane_closure_20260815.md`](../evidence/stage1_gap_rule_scope_lane_closure_20260815.md)
- 結果 [`stage1_gap_rule_scope_shadow_20260815.md`](../evidence/stage1_gap_rule_scope_shadow_20260815.md)
- 合議 [`stage1_gap_rule_scope_council_minutes_20260815.md`](../evidence/stage1_gap_rule_scope_council_minutes_20260815.md)
- 別案精査 [`stage1_gap_body_alt_levers_scrutiny_20260815.md`](../evidence/stage1_gap_body_alt_levers_scrutiny_20260815.md)
- GAP-BODY close [`stage1_gap_body_lane_closure_20260815.md`](../evidence/stage1_gap_body_lane_closure_20260815.md)
- 閾値感度（否決維持） [`confidence_gap_sensitivity_post_latch_20260814.md`](../evidence/confidence_gap_sensitivity_post_latch_20260814.md)

**本番 TOML 自動反映禁止** · **`min_confidence_gap` 数値緩和禁止**。

---

## 要点

- 予測モデルは触らない。見送りの「規則の形」だけを影で試す。
- 第1本: 差不足でも **単勝以外は買える**ようにする（数字のハードルは同じ）。
- 回収が落ちたら不合格。見送りを減らすためだけに閾値は下げない。

---

## 1. 背景

GAP-BODY-1 は差を広げる本体改修を試し、二重 KPI で不合格になった。  
見送り主因はなお `min_confidence_gap` である。閾値緩和は Q-F3-2 で否決済み。

現行実装は差不足で **レース全体** を止める。券種を問わない。

---

## 2. 本線（GR-C1）

| 項目   | 内容                                                    |
| ------ | ------------------------------------------------------- |
| 仮説   | 単勝だけ厳しくすれば、複勝・馬連等の質の良い券は残せる  |
| 設定   | 影 TOML · `confidence_gap_applies_to_bet_types=["win"]` |
| 閾値   | 本番と同じ ≈0.09964                                     |
| 窓     | 2026w30–w32                                             |
| タスク | `uv run task analysis:stage1-gap-rule-scope-shadow`     |

---

## 3. Go / No-Go

| 条件 | 内容                                                    |
| ---- | ------------------------------------------------------- |
| ROI  | 厳格（3週すべて非劣）または緩和（合算非劣かつ悪化≤1週） |
| 参加 | 影の n_bets > 本番                                      |
| 両方 | 満たせば conditional_go · 片方だけは no_go              |

---

## 4. 次候補（本線 No-Go 時）

| ID     | 内容                                   |
| ------ | -------------------------------------- |
| GR-C1b | スコープ `["win","show"]`              |
| close  | 規則影も打ち切り · AUD-26 / 券種配分へ |

---

## 5. 更新履歴

| 日付       | 内容                         |
| ---------- | ---------------------------- |
| 2026-08-15 | 初版 · C1 起票               |
| 2026-08-15 | C1/C1b no_go · レーン closed |
