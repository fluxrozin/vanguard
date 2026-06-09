# 戦術プリセット v3 — O2 OOF 検証・合議計画

Status: **O2 完了（Gate O2 NO_GO 確定 · monitoring 継続）**  
証跡: [`tactic_preset_v3_o2_oof_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o2_oof_20260603.md) §7（O2-d 合議確定）  
前提: Gate O1 **PASS** — [`tactic_preset_v3_o1_implementation_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o1_implementation_20260603.md)  
O1 計画: [`tactic-preset-v3-o1-plan.md`](../tactic-preset/tactic-preset-v3-o1-plan.md)  
詳細設計: [`tactic-preset-v3-design.md`](../tactic-preset/tactic-preset-v3-design.md)  
v2 OOF 正本: [`tactic_preset_redesign_oof_20260530.md`](../../../analysis/evidence/tactic_preset_redesign_oof_20260530.md)

---

## 0. 文書の目的

O1 で配線済みの **v3 四戦術 + StandardRuntimeProfile + TacticDelta** を、固定 OOF 上で **構造指標（§6.1）· 勝負（gamble）移行（H2）· §6.3 GO 基準** により検証し、**Gate O2** 合議可能な evidence を起票する。本 Phase の成果は **staging GO / NO_GO 判定材料**であり、**本番 flag ON · 層 C 採用 · TP-O5** は **Gate O2 GO 後**とする。

### 0.1 O2 が答える問い

1. **新積極は四戦術中参戦最大か** — H1 · O1 smoke 再確認 + §6.1 構造
2. **勝負（gamble）は v2 積極 BT プロファイルと近似か** — H2 · historical baseline 比較
3. **v2 §6.1 未達 3 指標に改善余地があるか** — H4 · 積極/勝負分離後の再計測
4. **v3 を staging に出してよいか** — Gate O2 合議

### 0.2 スコープ境界

| In scope（O2）                | Out of scope（O2 以降）                         |
| ----------------------------- | ----------------------------------------------- |
| §6.1 構造分析パイプライン     | 本番 `VANGUARD_TACTIC_PROFILE_V2` 削除（TP-O5） |
| v2 baseline vs v3 gamble 比較 | Optuna / grid による Delta 最適化               |
| AC-01〜13 v3 4 キー回帰確認   | 層 C `T_preset` 係数凍結合議                    |
| Gate O2 evidence 起票         | v31 E5 / Phase N / D6 ゲート                    |
| 条件付き staging GO 判定      | 本番 TOML 週次自動同期                          |

---

## 1. 対照臂

| 臂  | artifact                                         | 用途                                         |
| --- | ------------------------------------------------ | -------------------------------------------- |
| A   | `preset_backtest_milp_v2_baseline_20260530.json` | v2 historical 対照（aggressive = MILP 積極） |
| B   | `preset_backtest_milp.json`                      | v3 現行 BT summary                           |
| C   | `tactic_preset_v3_o2_structure.json`             | v3 §6.1 構造正本（O2 新規）                  |

---

## 2. Phase 分解

```text
O2-a  §6.1 構造分析パイプライン
        │
O2-b  H2 gamble ↔ v2 aggressive 比較 · 差分調査
        │
O2-c  §6.3 GO 基準 · AC 回帰 · 仮説 H1–H4 判定
        │
O2-d  Gate O2 evidence · design-plan 更新 · 合議引き渡し
```

### Phase O2-a — §6.1 構造分析（**完了 · 2026-06-03**）

| 成果物         | パス                                                                            |
| -------------- | ------------------------------------------------------------------------------- |
| 構造収集       | `performance_dashboard_preset_backtest_milp.collect_preset_race_structure_rows` |
| 集約・順序判定 | `tactic_preset_v3_oof_analysis.py`                                              |
| CLI            | `uv run task analysis:build-tactic-preset-v3-oof-analysis`                      |
| artifact       | `artifacts/monitoring/tactic_preset_v3_o2_structure.json`                       |

**v3 §6.1 期待順序（四戦術）**

| 指標          | 期待                                    |
| ------------- | --------------------------------------- |
| `n_bet_races` | **aggressive = 四戦術中最大**           |
| 平均点数      | diversified > aggressive ≥ conservative |
| 1 点中央値    | conservative > gamble >> diversified    |
| 券種 HHI      | diversified < conservative < aggressive |
| 異馬数        | diversified > aggressive ≥ conservative |
| 券 hit_rate   | diversified > conservative > aggressive |

### Phase O2-b — H2 勝負移行検証（**完了 · 2026-06-03**）

| 成果物        | パス                                                                               |
| ------------- | ---------------------------------------------------------------------------------- |
| drift 分解    | `tactic_preset_v3_o2_drift_analysis.py`                                            |
| CLI           | `uv run task analysis:build-tactic-preset-v3-o2-drift`                             |
| artifact      | `artifacts/monitoring/tactic_preset_v3_o2_drift.json`                              |
| params 同等性 | `test_resolve_tactic_portfolio_params_for_snapshot_v2_aggressive_equals_gamble` 等 |

**許容（historical artifact 比較 · 暫定）**

| 指標       | 許容 |
| ---------- | ---- |
| `n_bets`   | ±15% |
| `hit_rate` | ±5pt |
| `roi`      | ±5pt |

**注意**: v2 baseline は **2026-05-29 コード**で生成。v3 BT との差分は **パイプライン全体の drift** を含みうる（標準 preset `n_bets` 減等）。O2-b では **同一コード上の params 同等性**（単体テスト）と **summary 差分**を分離記録する。

### Phase O2-c — §6.3 · AC 回帰（**完了 · 2026-06-03**）

| 成果物    | パス                                                                                           |
| --------- | ---------------------------------------------------------------------------------------------- |
| AC · §6.3 | `tactic_preset_v3_o2_ac_gates.py`                                                              |
| CLI       | `uv run task analysis:build-tactic-preset-v3-o2-ac-gates`                                      |
| artifact  | `artifacts/monitoring/tactic_preset_v3_o2_ac_gates.json`                                       |
| AC-08/09  | `test_ac08_conservative_profit_gate_no_bet` · `test_ac09_gamble_milp_selects_feasible_tickets` |

| チェック                | コマンド                                                                                                       |
| ----------------------- | -------------------------------------------------------------------------------------------------------------- |
| AC-01〜13               | `uv run pytest tests/unit/services/test_tactic_profile.py tests/unit/analysis/test_tactic_race_selector.py -q` |
| 分散 n_bets ≥ 標準 −30% | artifact B summary                                                                                             |
| §6.1                    | artifact C `section_61_pass_count`                                                                             |

### Phase O2-d — Gate O2 合議（**完了 · 2026-06-03**）

| 成果物      | 内容                                                                                                |
| ----------- | --------------------------------------------------------------------------------------------------- |
| Gate 確定   | evidence §7 — **NO_GO** · monitoring M1–M6                                                          |
| design-plan | [`tactic-preset-v3-design-plan.md`](../tactic-preset/tactic-preset-v3-design-plan.md) Phase O2 完了 |
| 引き渡し    | Post-O2 推奨（Delta PR · drift 調査 · 再 Gate）                                                     |

evidence 正本: `docs/analysis/evidence/tactic_preset_v3_o2_oof_20260603.md`

---

## 3. Gate O2 判定

| #   | 項目        | 判定基準                                               |
| --- | ----------- | ------------------------------------------------------ |
| G1  | H1 参戦最大 | `aggressive` = 四戦術中 `n_bet_races` 最大             |
| G2  | H2 勝負移行 | gamble parity **または** drift 原因が O2 文書化済み    |
| G3  | §6.1        | **≥4/6 PASS** で条件付き GO 候補 · 6/6 で full GO 候補 |
| G4  | AC 回帰     | AC-01〜13 緑                                           |
| G5  | NO_GO 回避  | 新積極が参戦最大でない · AC 失敗                       |
| G6  | 品質        | `uv run task quality:backend`（O2 変更範囲）           |
| G7  | evidence    | O2 OOF evidence 起票                                   |

**Non-goal（O2）**: 層 C 係数凍結 · 本番 flag ON · §6.1 6/6 必達（v2 同様 monitoring 持ち越し可）

---

## 4. 仮説

| ID  | 仮説                       | O2 判定材料                               |
| --- | -------------------------- | ----------------------------------------- |
| H1  | 新積極 = 四戦術中 BET 最大 | artifact B/C · `n_bet_races`              |
| H2  | 勝負 ≈ v2 積極 BT          | artifact A vs B gamble · 単体 params 同等 |
| H3  | 保守/分散 v2 写像維持      | §6.1 保守/分散行 · AC 回帰                |
| H4  | §6.1 未達 3 指標に改善余地 | v2 3/6 vs v3 pass_count                   |

---

## 5. ロールバック

| 段階      | 操作                                                             |
| --------- | ---------------------------------------------------------------- |
| O2 NO_GO  | staging 反映停止 · Delta 数値チューニングは **O2 合議後**に別 PR |
| O2 問題時 | `VANGUARD_TACTIC_PROFILE_V2=0` + UI revert train（O1 §8 継承）   |

---

## 改訂履歴

| 日付       | 内容                                                                                                                                                                                 |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 2026-06-03 | 初版 — O1 引き渡し後 O2 計画起票 · O2-a パイプライン着手                                                                                                                             |
| 2026-06-03 | O2-d 完了 — Gate O2 NO_GO 確定 · design-plan 同期 · 合議引き渡し                                                                                                                     |
| 2026-06-04 | **O2 フォロー M6 完走** — v2 baseline 再 BT · H2 historical PASS — [`tactic_preset_v3_o2_followup_20260604.md`](../../../analysis/evidence/tactic_preset_v3_o2_followup_20260604.md) |
