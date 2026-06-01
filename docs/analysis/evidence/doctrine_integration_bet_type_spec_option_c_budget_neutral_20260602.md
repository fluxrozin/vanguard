# C#25 案 C — BetTypeSpec 予算中立化（Budget Neutral）設計 — 2026-06-02

## 1. 背景と課題

### 1.1 現行（案 B / v1.1）の構造

| 段階        | 内容                                 | 倍率の関与             |
| ----------- | ------------------------------------ | ---------------------- |
| 候補生成    | `ev_adj = p_hit × odds_adj − 1`      | **なし**               |
| 選抜        | MILP / 貪欲（目的関数に `ev_adj`）   | **なし**               |
| 1 点金額    | Kelly / MILP の `y×100`              | **なし**（OFF 水準）   |
| BetTypeSpec | `bet_amount × stake_unit_multiplier` | **あり**               |
| 上限        | `max_bet_per_race` 超過時に比例縮小  | 合計が膨らんだ後に切る |

倍率は **「買うチケット集合」ではなく「円の配分形状」** だけを変える設計である（§10.8.2.1）。  
しかし **レース合計購入額が OFF より大きくなりやすい** ため、層 B（v1 / v1.1）で **max_drawdown 悪化** が顕著であった。

### 1.2 案 C が解くこと

**券種間の相対厚み（§08 思想）は multiplier で表しつつ、レース合計の賭け金は OFF（BetTypeSpec 無効）と同じにする。**

- MILP の「何を買うか」は変更しない（`ev_adj` 定義はそのまま）
- **円建ての総リスク** を OFF に揃え、DD 悪化の主因を抑える
- multiplier だけを後掛けして `max_bet_per_race` で切る方式の代替

### 1.3 案 C が解かないこと

- `ev_adj` に倍率を織り込んだ **円建て期待値最大化**（将来の案 D / MILP 改修）
- 典型点数・券種数の変更（§08 副産物のまま）
- API 単券 `amount_jpy` のレース横断中立化（本設計は **シミュレータ / 週次 replay 正本**）

---

## 2. 用語

| 用語               | 定義                                                                                  |
| ------------------ | ------------------------------------------------------------------------------------- |
| **baseline stake** | BetTypeSpec **OFF** 相当の `bet_amount`（Kelly / MILP 直後）                          |
| **shaped stake**   | `apply_stake_unit_multiplier(baseline, bet_type)` 後（100 円丸め・ticket cap 適用後） |
| **neutral stake**  | shaped を **レース内で比例配分** し、`Σ neutral = Σ baseline` とした後の `bet_amount` |
| **形状比**         | 同一レース内で `neutral_i / neutral_j ∝ shaped_i / shaped_j`（shaped>0 のチケット間） |

---

## 3. アルゴリズム（レース単位・正本）

**入力**: 同一レースの選抜済み `tickets` DataFrame（列 `bet_type`, `bet_amount` = baseline）

**前提**: `VANGUARD_BET_TYPE_SPEC=1` かつ `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`

```
1. B ← Σ baseline bet_amount
2. 各 ticket i: s_i ← apply_stake_unit_multiplier(baseline_i, bet_type_i, max_cap=ticket_cap)
3. S ← Σ s_i
4. if B = 0 or tickets empty → そのまま返す
5. if S = 0 → bet_amount = 0 除外
6. scale ← B / S
7. 各 ticket: n_i ← floor(s_i × scale) を 100 円単位に丸め
8. 丸め誤差で Σ n_i ≠ B のとき、既存 _scale_bet_amounts_to_cap(tickets, cap=B) で整合
9. bet_amount_before_bet_type_spec ← baseline（監査列・任意）
10. bet_amount ← n_i
```

**性質**:

- チケット集合・`ev_adj` 順位は **手順 1 以前で固定**
- `Σ bet_amount`（中立化後）= `Σ baseline`（レース予算中立）
- multiplier 比（show 厚め等）は **shaped の比率** が neutral に反映される
- 的中時払戻・損失は **金額比例** のため、レース ROI は OFF と **一般には一致しない**（配分形状が変わるため）。層 B ゲートは **従来どおり ROI ±5% / DD 非悪化** で評価する

---

## 4. パイプライン上の位置（§10.8.2.3 拡張）

```
① Kelly / MILP           → baseline bet_amount（OFF 相当）
② BetTypeSpec multiplier → shaped（券種別）
②-C 予算中立化（案 C）   → neutral（Σ = Σ baseline）  ← NEW
③ tactic_stake           → B_disp cap（変更なし）
④ grade_special / 日次 cap
```

| フラグ            | ②                            | ②-C                                                                              |
| ----------------- | ---------------------------- | -------------------------------------------------------------------------------- |
| SPEC=0            | スキップ                     | スキップ                                                                         |
| SPEC=1, NEUTRAL=0 | multiplier のみ（現行 v1.1） | スキップ。`Σ > max_bet_per_race` 時は race cap 縮小                              |
| SPEC=1, NEUTRAL=1 | multiplier                   | **baseline 合計へ再スケール**（race cap は baseline 時点で既に満たしている前提） |

**順序変更禁止**: 中立化は **tactic_stake より前**。grade_special は **中立化より後**（重賞は別契約）。

---

## 5. 実装境界

| コンポーネント                           | 責務                                                                                    |
| ---------------------------------------- | --------------------------------------------------------------------------------------- |
| `bet_type_spec.py`                       | `is_bet_type_spec_budget_neutral_enabled()`, `apply_bet_type_spec_race_stake_profile()` |
| `milp_selector.py`                       | MILP 解 / 貪欲フォールバックの直後に上記を 1 回呼ぶ                                     |
| `portfolio_simulator._select_tickets`    | **per-type の spec 適用を削除**し、レース単位関数に集約                                 |
| `prediction_service._compute_bet_amount` | **対象外**（単券・レース内他券種なし）。API は別 Phase                                  |

### 5.1 環境変数

| 変数                                    | 既定 | 説明                      |
| --------------------------------------- | ---- | ------------------------- |
| `VANGUARD_BET_TYPE_SPEC`                | `0`  | 既存                      |
| `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL` | `0`  | `1` で案 C。SPEC=1 が必須 |

NEUTRAL=1 かつ SPEC=0 のときは **NEUTRAL を無視** し structlog で warning。

---

## 6. 層 B 再評価（案 C 用）

| 比較軸         | OFF        | ON（中立化なし）       | ON + 案 C              |
| -------------- | ---------- | ---------------------- | ---------------------- |
| レース合計購入 | B          | S（しばしば B より大） | **B**                  |
| 券種間形状     | Kelly/MILP | multiplier 後          | multiplier 比を保持    |
| DD 期待        | 基準       | 悪化しやすい           | **基準に近づける想定** |

**replay 手順**:

1. `VANGUARD_BET_TYPE_SPEC=1` + `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`
2. 既存 `analysis:bet-type-spec-layer-b`（variant ラベル例: `bet_type_spec_on_neutral`）
3. ゲートは §10.8.3 同一（ROI ±5% · DD 非悪化 · stake 形状変化必須）

**成功判定の解釈**: PASS なら「形状だけ変えて総額は維持」が層 B で証明される。FAIL なら multiplier 表の再改定または MILP 目的関数改修（将来）へ。

**実施結果 (2026-06-02)**: **PASS** — [layer B evidence](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)。

---

## 7. リスクとフォールバック

| リスク                           | 緩和                                                              |
| -------------------------------- | ----------------------------------------------------------------- |
| 100 円丸めで Σ neutral ≠ B       | `_scale_bet_amounts_to_exact_cap` で cap=B に再配分               |
| 極小 ticket が 0 円に落ちる      | 0 円行は除外（現行と同様）                                        |
| shaped が ticket cap で均一化    | 形状情報が薄れる — 合議で cap 見直し                              |
| grade_special が中立化後に再膨張 | 仕様どおり ②-C の後に grade_special。層 B は prod TOML 既定で評価 |

**ロールバック**: `BUDGET_NEUTRAL=0` のみ OFF → 現行 v1.1 後掛けに戻る。`BET_TYPE_SPEC=0` で全体 OFF。

---

## 8. 未決（次回合議）

1. **週次 / 日次** の中立化は **レース単位のみ**（本 Phase）。日次合計の中立化は行わない。
2. **API** での案 C（同一 `race_id` の全 `amount_jpy` をまとめて中立化）— Phase 2。
3. **監査列** `bet_amount_before_bet_type_spec` を `portfolio_bets.csv` に常時出力するか。

---

## 9. 参照

- [層 B FAIL（v1.1）](./doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md)
- [改定合議パック](./doctrine_integration_s10_25_bet_type_spec_layer_b_fail_council_pack_20260602.md) §4 案 C
- [`optimization-design.md`](../../spec/optimization-design.md) §10.8.2.6
