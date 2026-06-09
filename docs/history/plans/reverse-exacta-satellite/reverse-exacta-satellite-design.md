# 逆順馬単サテライト — 実装設計書

Status: **設計凍結（R0）· R0/R1/R2 BT 完走 · Gate R 不採用クローズ**  
全体計画: [`reverse-exacta-satellite-plan.md`](../reverse-exacta-satellite/reverse-exacta-satellite-plan.md)  
BT 計画: [`reverse-exacta-satellite-backtest-plan.md`](../reverse-exacta-satellite/reverse-exacta-satellite-backtest-plan.md)

---

## 1. 設計概要

本線選抜 **完了後** に、条件を満たすレースのみ **逆順馬単を最大 1 点** 追加する。本線の `total_stake` · MILP 解 · Kelly 配分は **変更しない**。

```text
┌─────────────────────────────────────────────────────────┐
│ Phase A（既存）                                          │
│  candidates → selector (MILP/greedy) → stake policy      │
│  → adopted_tickets (本線)                                │
└───────────────────────────┬─────────────────────────────┘
                            │ main_line_exacta: A→B (optional)
                            ▼
┌─────────────────────────────────────────────────────────┐
│ Phase B（新規 · ReverseExactaSatellite）                 │
│  gates(style, pop, E_rev) → reverse ticket B→A           │
│  stake = min(satellite_cap, 100) JPY                     │
│  → satellite_tickets (0 or 1)                            │
└─────────────────────────────────────────────────────────┘
```

---

## 2. 対象券種

| 券種                        | 対応               |
| --------------------------- | ------------------ |
| **馬単 (`exacta`)**         | ✅ 逆順 B→A        |
| 馬連 (`quinella`)           | ❌ 順序なし        |
| 単勝 / 複勝 / ワイド / 三連 | ❌ 本 Phase 対象外 |

---

## 3. 本線の定義

サテライトは **本線馬単が存在するレース** のみ評価する。

| モード                | 本線馬単の取り方                                                                                             |
| --------------------- | ------------------------------------------------------------------------------------------------------------ |
| **BT-R0（簡易）**     | 候補プール内 **ERI 最大** の順方向馬単 1 点                                                                  |
| **BT-R2（本番近似）** | preset 別 `select_tactic_race_tickets` / MILP 採用点のうち **`bet_type=exacta` 1 点**（複数あれば ERI 最大） |
| **本番 R3**           | `adopted_tickets` から `exacta` を抽出。無ければサテライト **評価しない**                                    |

本線馬単が無いレース（単勝のみ等）では **逆順は生成しない**。

---

## 4. 逆順候補の生成

### 4.1 入力

- 本線: `head=A`, `tail=B`（`horse_number` → `horse_number_2`）
- レース runner: ML 周辺勝率 `wp_*`、pre-race odds（`pre_race_odds_t6` 正本）

### 4.2 逆順チケット

```python
# 概念 API（R3 実装予定）
ReverseExactaCandidate(
    horse_number=B,      # 1着側
    horse_number_2=A,    # 2着側
    p_hit=estimate_exacta_pair_probability(wp_B, wp_A),
    odds_adj=estimate_reverse_exacta_odds(...),  # §4.3
    expected_return_index=p_hit * odds_adj,
)
```

### 4.3 逆順オッズ推定（本番）

**優先順位**:

1. **実オッズ API / DB**（将来: 発走前オッズテーブルに馬単順序別があれば正本）
2. **補完**: 順方向推定 `_estimate_exacta_odds(odds_B, odds_A)` + **順序補正係数**（OOF 校正。初期は 1.0 固定禁止 — R1 BT で係数推定）
3. **BT 決済**: `export-settlement-payouts-supplement` の **`umatan` / `exacta` 行**（`order_sensitive=True`）を **唯一の正** とする

現行 `_estimate_exacta_odds` は `max(odds_1, odds_2)` ベースで **順序非対称を欠く**。R3 では **逆順専用推定** を追加する（J3.3 `exacta_reverse_penalty` を参考に market joint との差分補正）。

### 4.4 候補プールへの追加（R3）

`_build_ticket_candidates` の馬単ループで、各 A→B に対し **B→A を追加生成** する。ただし:

- **本線 MILP/greedy には逆順を渡さない**（`select_tactic_race_tickets` の入力を本線用にフィルタ）
- サテライトモジュールのみ逆順候補を参照

---

## 5. ゲート（購入判定）

すべて **AND**。1 つでも FAIL なら **購入 0 点**。

### G1 — 本線存在

- 本線 `exacta` A→B が定義されている

### G2 — 期待値

\[
E*{\text{reverse}} = P(B \to A) \times \text{odds}*{\text{adj}} > 1.0 + \tau\_{\text{rev}}
\]

- 既定 \(\tau\_{\text{rev}} = 0.0\)（robust EV 利用時は q20 オッズ · 既存 `use_robust_ev` パターンに合わせる）

### G3 — 人気（軸 = 本線 1 着馬 A）

| 軸人気 | 判定                 |
| ------ | -------------------- |
| 1〜3   | **FAIL**（買わない） |
| 4〜    | PASS（G2 と併用）    |

### G4 — 脚質（軸 = A）

| `running_style_type` | 判定                                           |
| -------------------- | ---------------------------------------------- |
| `1` 逃げ · `2` 先行  | PASS（G2/G3 と併用）                           |
| `3` 差し · `4` 追込  | **FAIL**                                       |
| 欠損                 | **FAIL**（安全側。R1 evidence に欠損率を記録） |

脚質取得: `race_entries.running_style_type`（`data_loader` 既存列）。OOF BT では `race_id` + `horse_number` JOIN。

### G5 — サテライト予算

- `satellite_stake_jpy = min(satellite_budget_cap_jpy, 100)`（100 円単位）
- `satellite_budget_cap_jpy` 既定 **100**（設定可能 · portfolio params 拡張候補）
- **本線 `b_disp` から控除しない**

---

## 6. モジュール構成（R3 実装予定）

```text
src/vanguard/analysis/reverse_exacta_satellite.py   # 純粋: ゲート + 候補
src/vanguard/services/reverse_exacta_satellite_service.py  # 予測パイプライン接続
tests/unit/analysis/test_reverse_exacta_satellite.py
tests/unit/analysis/test_reverse_exacta_satellite_backtest.py  # R0 ロジック固定
```

### 6.1 主要型

```python
@dataclass(frozen=True)
class MainLineExacta:
    race_id: str
    head: int          # A
    tail: int          # B
    stake_jpy: int     # 本線（参考）

@dataclass(frozen=True)
class ReverseExactaSatelliteDecision:
    purchased: bool
    ticket: PredictionTicket | None
    gate_results: dict[str, bool]  # G1..G5
    e_reverse: float | None
    reject_reason: str | None
```

### 6.2 パイプライン接続点

`prediction_service._select_tickets_by_strategy_mode` **return 後**:

1. 本線 tickets 確定
2. `apply_reverse_exacta_satellite(main_tickets, candidates, race_context)`
3. 戻り: `(adopted_tickets, satellite_tickets, satellite_metadata)`

API レスポンス:

- `adopted_tickets`: 本線のみ（**従来互換**）
- `reference_tickets` または新フィールド `satellite_tickets`: 逆順（PAT で「参考」表示）
- `reverse_exacta_satellite`: メタ（ゲート結果 · \(E\_{\text{reverse}}\)）

---

## 7. 設定

| キー                                           | 既定    | 説明                               |
| ---------------------------------------------- | ------- | ---------------------------------- |
| `reverse_exacta_satellite_enabled`             | `false` | feature flag（R3 本番は OFF 起動） |
| `reverse_exacta_satellite_stake_jpy`           | `100`   | 1 点あたり                         |
| `reverse_exacta_satellite_tau`                 | `0.0`   | EV 余剰閾値                        |
| `reverse_exacta_satellite_max_axis_popularity` | `3`     | これ以下の人気軸は除外             |
| `reverse_exacta_satellite_allowed_styles`      | `{1,2}` | 逃げ・先行                         |

TOML / `PortfolioParams` への載せ方は R2 BT 結果を見て R3 で確定する。

---

## 8. UI / PAT（R3）

| 表示     | 方針                                                               |
| -------- | ------------------------------------------------------------------ |
| 採用券   | 本線のみ（従来）                                                   |
| 逆順馬単 | **「逆順参考（サテライト）」** セクション · 100 円固定表示         |
| Dev      | ゲート G1–G5 の PASS/FAIL を `DevRaceInspectionSection` 拡張で表示 |

[`webui-guide.md`](../../../spec/webui-guide.md) §9.10 PAT グルーピング: 逆順は **独立グループ**（本線馬単流しに混ぜない）。

---

## 9. テスト方針

| 層      | 内容                                                                  |
| ------- | --------------------------------------------------------------------- |
| 単体    | 各ゲート truth table · \(E\_{\text{reverse}}\) 計算 · 本線 stake 不変 |
| BT 固定 | R0 スナップショット CSV に対する ROI 回帰（golden）                   |
| 結合    | `prediction_service` モックレース 1 件 · satellite メタ出力           |

---

## 10. 禁止事項

- 本線 MILP 目的関数に逆順項を足す
- サテライト stake を `B_disp` 内で最適化する
- 脚質欠損時に PASS する（R1 まで）
- Gate R 未 PASS で `reverse_exacta_satellite_enabled=true` を本番投入

---

## 11. 改訂履歴

| 日付       | 内容                                                        |
| ---------- | ----------------------------------------------------------- |
| 2026-06-04 | 初版 — Phase B パイプライン · ゲート G1–G5 · モジュール構成 |
| 2026-06-04 | Gate R 不採用 — R3 実装節は **参照のみ**（実装着手禁止）    |
