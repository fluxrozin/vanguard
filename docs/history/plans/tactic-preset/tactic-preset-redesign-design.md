# 戦術プリセット再設計 — 詳細設計書

Status: **Implemented v2.1**（2026-05-30 — Phase 1a–2c 完了・Gate 2 条件付き GO staging）

実装計画: [`tactic-preset-redesign-plan.md`](../tactic-preset/tactic-preset-redesign-plan.md)

---

## 1. 設計の出発点

### 1.1 現行の構造的欠陥（再設計の理由）

現行は **3 つの独立した仕組み** が「分散」を名乗るだけで接続されていない。

| 層             | 現行                                | 問題                                         |
| -------------- | ----------------------------------- | -------------------------------------------- |
| プリセット数値 | `build_single_race_option_presets`  | 分散 ≒ 標準 + カバー ON                      |
| 券種・目的     | `tactical_policy` → `w_*` 書込み    | **単レース選抜に未接続**                     |
| 第2段          | `append_single_race_cover_pass`     | 複勝優先・三連複後回し。**分散本体ではない** |
| 賭け金         | `scale_single_race_selected_stakes` | 全戦術共通の **予算埋め膨張**                |

結果として「5000 円・分散・ワイド 1 点 3600 円」が起きうる。

### 1.2 ゼロベースの設計原則

1. **1 戦術 = 1 つの `TacticProfile` 束** — 数値・券種・目的・制約・賭け金ポリシーを **1 ファイル正本** に集約する
2. **分散は第1段選抜で実現する** — カバー通過は分散プリセットの **本体にしない**（legacy 用オプションに降格）
3. **予算は3つを分離する** — 表示予算 / 執行予算 / 点数枠（`ticket_slot`）を混ぜない
4. **Kelly は「1 点の提案額」、戦術は「cap と点数」** — 提案額を **膨らませない** のが分散の基本
5. **不変4要素は触らない** — EV ゲート根幹・Kelly 分数・ガードレール・Layer1（Vol.III §07）
6. **標準経路は不変** — `pro_race_tactic=null` → 週次 `long_horizon` MILP

### 1.3 用語

| 記号                   | 意味                                                          |
| ---------------------- | ------------------------------------------------------------- |
| \(B_0\)                | ユーザー PRO 基準 `max_bet_per_race`（例: 5000 円）           |
| \(B\_{\mathrm{disp}}\) | UI 表示・`strategy_summary.budget_per_race`（**上乗せなし**） |
| \(B\_{\mathrm{exec}}\) | 第1段選抜と賭け金 cap の上限。**常に** \(B\_{\mathrm{disp}}\) |
| `ticket_slot_jpy`      | 点数上限 = `floor(B_disp / ticket_slot_jpy)` の除数           |

---

## 2. アーキテクチャ（正本）

### 2.1 パイプライン全体

```text
pro_race_tactic ∈ {conservative, diversify, aggressive}
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│ A. 候補生成（全戦術共通・不変 Layer1 + EV ゲート）         │
│    _build_ticket_candidates → executable_candidates        │
└───────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│ B. 戦術選抜エンジン 【再設計の核心】                       │
│    select_tactic_race_tickets(candidates, TacticProfile)  │
│    · 券種 cap = B_exec × w_*                               │
│    · 馬数 / 点数 / 集中度 / 目的関数                       │
│    · 出力: 採用 tickets（Kelly 提案額のまま）              │
└───────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│ C. 賭け金ポリシー                                          │
│    apply_tactic_stake_policy(tickets, profile)             │
│    · max_single_ticket_ratio / 100円丸め                   │
│    · stake_scaling_mode（分散=none）                       │
│    · 合計 ≤ B_disp                                         │
└───────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│ D. ゲート                                                  │
│    min_tickets / min_distinct_horses / concentration       │
│    → 不合格なら NO_BET（primary への silent 縮退は禁止）   │
└───────────────────────────────────────────────────────────┘
        │
        ▼
     BET / NO_BET
```

**廃止・降格**

| 現行                                                            | 再設計                                             |
| --------------------------------------------------------------- | -------------------------------------------------- |
| 分散 = カバー通過 ON                                            | 分散プリセット **`cover_pass_enabled=false`**      |
| `scale_single_race_selected_stakes`（fill）                     | **`fill` モード廃止**。`moderate` は保守・積極のみ |
| `build_single_race_option_presets` + `tactical_policy` 二重管理 | **`TacticProfile` 1 正本**                         |
| カバー上乗せを scaling 基準に含める                             | **禁止**                                           |

**カバー通過の位置づけ**: `single_race_overrides.cover_pass_enabled` による **legacy 実験用** のみ残置。PRO 戦術「分散」からは切り離す。

### 2.2 戦術選抜エンジン（§B の契約）

#### 入力

- `candidates: list[PredictionTicket]` — EV 通過済み
- `profile: TacticProfile` — §3
- `budget_exec: int` — \(B\_{\mathrm{exec}}\)

#### 制約（ハード・全戦術）

|MILP/貪欲で常に守る|

```text
sum(recommended_bet_unit) ≤ budget_exec
count(tickets) ≤ max_tickets_total
count(tickets by bet_type) ≤ max_tickets_per_bet_type
sum(stake by bet_type) ≤ budget_exec × w_bet_type
sum(stake involving horse h) ≤ budget_exec × max_share_per_horse
distinct_horses(tickets) ∈ [min_distinct_horses, max_distinct_horses]
```

`max_tickets_total` は §3.2 の式で \(B\_{\mathrm{disp}}\) から派生。

#### 目的関数（戦術で切替）

| `objective_mode`      | 最大化する量（概略）                                                |
| --------------------- | ------------------------------------------------------------------- |
| `min_drawdown`        | `w_p·Σ profit + w_p10·p10_profit − w_c·concentration`               |
| `max_hit_frequency`   | `w_p·Σ profit + w_or·OR_hit + w_n·ticket_count − w_c·concentration` |
| `max_expected_profit` | `w_p·Σ profit − w_c·concentration`（`w_or=0` → **MILP 可**）        |

重み `w_*` は §3.4。`OR_hit` は独立近似 `1 − Π(1 − p_i)`。

#### 選抜器

| 戦術       | `selector_mode`                   | 理由                                                  |
| ---------- | --------------------------------- | ----------------------------------------------------- |
| 保守・分散 | `greedy_marginal`                 | OR 的中の限界増分を目的に含め、**多点数**を選びやすい |
| 積極       | `milp` → 失敗時 `greedy_marginal` | 期待利益最大化。`w_or=0` で MILP と整合               |

**`w_*` type cap** は long_horizon MILP（`milp_selector`）と **同型** で実装し、コードパスを共通化する。

### 2.3 賭け金ポリシー（§C の契約）

Kelly / 固定額で候補生成時に決まった `recommended_bet_unit` を、**戦術ポリシーで cap するだけ**。予算に合わせて **拡大しない**（分散）。

```text
for each ticket:
  unit = recommended_bet_unit
  unit = min(unit, floor(B_disp × max_single_ticket_ratio))
  unit = min(unit, kelly_max_bet_per_ticket)
  unit = round_down_100(unit)
drop tickets where unit < 100
if sum(units) > B_disp:
  scale_down_proportionally preserving per-ticket caps  # 縮小のみ
```

| `stake_scaling_mode` | 挙動                                                          |
| -------------------- | ------------------------------------------------------------- |
| `none`               | 上記 cap のみ。**拡大なし**                                   |
| `moderate`           | 合計 < `0.85 × B_disp` かつ **1点 cap 内** のときのみ比例拡大 |

### 2.4 `TacticProfile` → `PortfolioParams` 写像表

`TacticProfile` が **唯一の正本** である。実装では `resolve_tactic_profile(pro_race_tactic)` → `apply_tactic_profile_to_portfolio_params(profile, base_params)` で 1 回にマージする（`build_single_race_option_presets` + `tactical_policy` の二重経路は廃止）。

| `TacticProfile` フィールド         | `PortfolioParams` へ書込                                                 | 用途                                                      |
| ---------------------------------- | ------------------------------------------------------------------------ | --------------------------------------------------------- |
| `budget_ratio`                     | `single_race_max_bet_per_race` ← `resolve_budget(B_0, ratio)`            | 表示・執行・scaling 基準（§3.6）                          |
| `ticket_slot_jpy`                  | （派生のみ）`single_race_max_tickets_total` ← §3.6 式                    | 点数上限の除数                                            |
| `max_tickets_ceiling`              | 同上 clamp 上限                                                          | 点数天井                                                  |
| `max_tickets_per_bet_type_ceiling` | `single_race_max_tickets_per_bet_type`                                   | 券種別点数                                                |
| `min_tickets_gate`                 | `single_race_gate_min_ticket_count`                                      | §D ゲート                                                 |
| `min_distinct_horses`              | **新規** `single_race_min_distinct_horses`（selector + gate）            | §2.7。PortfolioParams 未存在なら Phase 1a で追加          |
| `max_distinct_horses`              | **新規** `single_race_max_distinct_horses`（selector ハード）            | 過剰分散の抑制                                            |
| `max_share_per_bet_type`           | `single_race_max_share_per_bet_type`                                     | §2.6 均一天井（`w_*` と併用時は min）                     |
| `max_share_per_horse`              | `single_race_max_share_per_horse`                                        | 馬別 stake 上限                                           |
| `max_single_ticket_ratio`          | （賭け金層）`tactic_stake_policy` 内参照。PortfolioParams 直書きはしない | §C の 1 点 cap                                            |
| `min_eri_add`                      | `single_race_min_expected_return_index` ← base + add                     | ERI ゲート                                                |
| `gate_max_concentration`           | `single_race_gate_max_concentration_share`                               | §D                                                        |
| `stake_scaling_mode`               | **新規** `single_race_stake_scaling_mode` または profile 直渡し          | §2.9。現行 `scale_single_race_selected_stakes` は常時拡大 |
| `cover_pass_enabled`               | `single_race_cover_pass_enabled`                                         | PRO 戦術は **常 false**                                   |
| `selector_mode`                    | `single_race_selector_mode` ← `greedy_marginal`→`greedy`, `milp`→`milp`  | §2.8                                                      |
| `bet_type_weights`                 | `w_win` … `w_trifecta`                                                   | §2.6 type cap                                             |
| `ev_threshold_add`                 | `ev_threshold_*` ← base + add                                            | Layer1 後 EV ゲート                                       |
| `objective_weights.*`              | `single_race_objective_*_weight`                                         | 選抜・ゲート再評価                                        |
| `objective_mode`                   | **写さない**（`objective_weights` で十分）                               | 監査ログ・UI のみ                                         |
| `tactic`                           | **写さない**                                                             | 監査・レスポンス `pro_race_tactic` はリクエスト由来       |

**selector-only（`PortfolioParams` に永続化しない）**: `objective_mode`、賭け金ポリシー内部状態（moderate 拡大試行フラグ）。

**廃止予定の写像**: `SingleRaceOptionPreset.cover_pass_extra_budget_jpy` を分散戦術に載せる現行パス — v2 では常 0 / 未使用。

### 2.5 本番パイプライン（§A–D 以降）

design §2.1 の A–D は **`_build_prediction_payload_from_resolved_candidates`** 内の「候補→選抜→賭け金→ゲート」に相当する。現行コードでは A–D の**後**に以下が **順に** 実行される（`prediction_service.py` 2900 行付近）。

```text
A–D（v2: select_tactic_race_tickets + apply_tactic_stake_policy + tactic_gate）
        │
        ▼
[1] show_wide フィルタ（レース設定で無効時は win のみ候補）
        │
        ▼
[2] EV ゲート（executable_candidates）  ← Layer1 不変
        │
        ▼
[3] 戦術選抜（v2 §B） / 現行: optimize_single_race_*
        │
        ▼
[4] カバー通過 append_single_race_cover_pass  ← 下表
        │
        ▼
[5] stake scaling（現行: scale_single_race_selected_stakes 常時拡大可）
        │                              v2: apply_tactic_stake_policy（none/moderate）
        ▼
[6] grade_special 賭け金・日次枠  ← v2 PRO は実質 OFF（下表）
        │
        ▼
[7] _apply_daily_budget_limit（1 日上限）
        │
        ▼
[8] _finalize_selected_tickets_budget（合計 > budget_per_race なら比例縮小）
        │
        ▼
     BET / NO_BET
```

| 後処理                | 保守                                          | 分散                 | 積極            | 標準     | legacy overrides                                                                                 |
| --------------------- | --------------------------------------------- | -------------------- | --------------- | -------- | ------------------------------------------------------------------------------------------------ |
| **[4] カバー通過**    | **OFF**（skip）                               | **OFF**（skip）      | **OFF**（skip） | OFF      | ON 可（`cover_pass_enabled`）。**戦術 profile が overrides より優先**（分散で legacy ON も無視） |
| **[5] stake scaling** | **moderate**（§2.9）                          | **none**（拡大禁止） | **moderate**    | 現行同等 | profile 勝ち                                                                                     |
| **[6] grade_special** | OFF（`session_mode=pro` + `single_race_opt`） | OFF                  | OFF             | OFF      | `grade_special_target` フラグのみレスポンス可                                                    |
| **[7] daily budget**  | ON                                            | ON                   | ON              | ON       | 共通                                                                                             |
| **[8] finalize**      | ON                                            | ON                   | ON              | ON       | 共通                                                                                             |

**リスク（分散・[8] finalize）**: `stake_scaling_mode=none` でも [8] が `budget_per_race`（= \(B*{\mathrm{disp}}\)）超過時に **比例縮小のみ** 実行する。これは「拡大しない」と矛盾しないが、§C で既に cap 済みのはずなら [8] は no-op が望ましい。**Phase 1c** で finalize の基準を \(B*{\mathrm{disp}}\) に固定し、カバー上乗せを finalize 入力に含めない（現行 `_resolve_live_race_budget_cap` の cover 加算と整合）。

**リスク（[5] と [8] の二重縮小）**: moderate 拡大後に finalize が再度縮小しうる。監査ログに `stake_scaling_applied` / `finalize_scaled` を分離記録する（§5.5）。

### 2.6 `w_*` 券種別 cap 実装契約（CRITICAL）

#### 現状ギャップ

| 箇所                                | 現状                                                                                    | 問題                                   |
| ----------------------------------- | --------------------------------------------------------------------------------------- | -------------------------------------- |
| `tactical_policy.apply_*`           | `w_*` を `PortfolioParams` に書込                                                       | 週次 MILP 用フィールドを単レースが流用 |
| `optimize_single_race_tickets`      | `per_type_budget_cap = int(budget * single_race_max_share_per_bet_type)` **全券種同一** | `w_wide=0.39` 等が **選抜に効かない**  |
| `scale_single_race_selected_stakes` | 同上の均一 `max_share`                                                                  | 拡大時も per-type 差なし               |

#### 目標契約

```text
type_cap[bet_type] = floor(B_exec × w_bet_type)   # w_* は正規化済み（§3.3）
uniform_ceiling   = floor(B_exec × max_share_per_bet_type)   # 任意券種の均一天井
effective_cap[bt] = min(type_cap[bt], uniform_ceiling)   # 両方>0 のとき
```

- **優先順位**: **`w_*` が券種別の主 cap**。`max_share_per_bet_type` は **追加の均一天井**（どの券種もこの比率を超えない）。分散では `w_wide=0.39` > `max_share=0.35` のため **実効は 0.35×B**（均一天井が効く）。積極では `w_win=0.45` と `max_share=0.70` なら **0.45×B** が効く。
- **0 重み券種**: `type_cap=0` → その券種は選抜候補から除外（MILP では変数なしと同型）。
- **制約の掛け方**: `milp_selector` と同型 — 券種別 stake 合計 `≤ effective_cap[bt]`、MILP では `lpSum(x_i * unit_i) <= cap`、貪欲では `_can_add_single_race_ticket` の `per_type_budget_cap` を **券種ごと**に渡す。

#### 共有モジュール（提案）

| 項目       | 内容                                                                                                                                          |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| モジュール | `src/vanguard/analysis/bet_type_budget_caps.py`（新規）                                                                                       |
| 関数       | `compute_effective_bet_type_caps(budget_exec: int, weights: Mapping[BetType, float], uniform_share: float \| None) -> dict[BetType, int]`     |
| 関数       | `per_bet_type_cap_for_ticket(bet_type, caps) -> int` — 貪欲/MILP 共通                                                                         |
| 利用元     | `tactic_race_selector.py`（§B）、`single_race_optimizer._solve_single_race_milp`（リファクタ後）、週次は既存 `milp_selector` を段階的に寄せる |

`milp_selector` の `type_cap = int(budget * w)`（L244）と **同一式** であることを単体テストで固定する。

### 2.7 `min_distinct_horses` 制約

| 層                    | 挙動                                                                                                                                              |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| **選抜（ハード）**    | 採用集合の `distinct_horses(tickets)` が `[min, max]` を満たすまで追加/交換。満たせない候補プールでは **部分集合を返さず** 空に近い状態でゲートへ |
| **ゲート（§D）**      | 選抜後に再検証。`min_distinct_horses` 未満 → **NO_BET**                                                                                           |
| **NO_BET 理由コード** | 新規 `TACTIC_MIN_DISTINCT_HORSES`（`portfolio_no_bet_reason.py` 登録）。ゲート内部キー `tactic_min_distinct_horses`                               |

**エッジケース**

| ケース                                  | 期待                                                                          |
| --------------------------------------- | ----------------------------------------------------------------------------- |
| 2 点だが同一馬のみ（複勝+ワイド同一頭） | `distinct=1` < 分散 `min=3` → **NO_BET**（AC-01 の「≥2 点 or NO_BET」と併用） |
| 3 点・2 頭                              | 分散 `min=3` 未満 → **NO_BET**                                                |
| 候補が 1 頭分しか EV 通過しない         | 膨らませず **NO_BET**（silent に 1 点 3600 円へ落とさない）                   |
| `min_distinct_horses=1`（保守・積極）   | 1 頭芯戦術。ゲートは `min_tickets_gate` のみ強調                              |

### 2.8 `greedy_marginal` アルゴリズム

#### 命名対応

| 外部（`TacticProfile`） | 内部（`PortfolioParams.single_race_selector_mode`） | 実体                                                              |
| ----------------------- | --------------------------------------------------- | ----------------------------------------------------------------- |
| `greedy_marginal`       | `greedy`                                            | `optimize_single_race_tickets` → `_greedy_select_marginal_or_hit` |

`VANGUARD_SINGLE_RACE_SELECTOR_MODE` は **PRO 戦術 3 種では profile の `selector_mode` が優先**（env は dev/legacy のみ。§6.4 AC-12）。

#### 現行 `_greedy_select_marginal_or_hit`（要約）

```text
selected ← ∅
while |selected| < max_tickets_total:
  or_base ← OR_hit(selected)                    # 1 - Π(1-p_i)
  best ← argmax_{t ∈ feasible \ selected} marginal(t)
  marginal(t) = w_sum * E[profit](t) + w_or * (OR_hit(selected∪{t}) - or_base)
  if best is None: break
  selected ← selected ∪ {best}
return selected
```

参照: `single_race_optimizer.py` の `_greedy_select_marginal_or_hit`（L292–363）。

#### v2 での拡張（Phase 1b）

現行は **`ticket_count_weight` が限界目的に未参加**（`_build_result` の `objective_score` のみ）。design v2 では分散の多点数化のため次を **限界に加える**:

```text
marginal(t) += w_n * 1.0    # 1 枚追加で ticket_count が +1 する限界
```

（`w_n` = `single_race_objective_ticket_count_weight`）。タイブレークは ERI → confidence → 馬番（現行 rank タプル）を維持。

`w_or = 0`（積極 MILP 経路）のときは従来の利益ソート貪欲（`optimize_single_race_tickets` L252–287）。

### 2.9 `moderate` stake_scaling 完全手順

`stake_scaling_mode=none`（分散）: §2.3 の cap + 100 円丸め + **合計 > B_disp なら縮小のみ**。拡大ループなし。

`stake_scaling_mode=moderate`（保守・積極）:

```text
入力: tickets（Kelly 提案額）, B_disp, max_single_ticket_ratio, kelly_max_bet_per_ticket

# Step 0 — per-ticket cap（§2.3 と同じ）
for each ticket:
  unit ← min(recommended_bet_unit, floor(B_disp × max_single_ticket_ratio), kelly_max)
  unit ← round_down_100(unit)
drop unit < 100

# Step 1 — 縮小（超過時）
if sum(units) > B_disp:
  scale_down_proportionally preserving per-ticket caps
  return

# Step 2 — moderate 拡大（任意）
target ← floor(0.85 × B_disp)
if sum(units) >= target:
  return   # 既に 85% 以上なら拡大しない

s_max ← min over tickets of:
  (target - sum) / sum の上限,
  per-ticket cap 余力,
  per-bet-type effective_cap 余力（§2.6）,
  per-horse cap 余力

if s_max >= 1.0 - ε:
  return   # 拡大余地なし（cap violation）

for each ticket:
  unit ← round_down_100(unit * s_max)
return
```

**cap violation**: いずれかの制約で `s_max < 1` のとき **現状維持**（現行 `scale_single_race_selected_stakes` と同型の「拡大余地がなければ return」）。**fill モード**（無条件に `budget_cap` まで埋める）は **廃止**。

---

## 3. TacticProfile 正本（3 戦術）

### 3.1 思想次元（Doctrine §07 転写）

| 次元     | 保守          | 分散                     | 積極              |
| -------- | ------------- | ------------------------ | ----------------- |
| 目的     | DD 最小化     | **的中頻度最大化**       | EV 最大化         |
| 予算比   | 60%           | 100%                     | 100%              |
| 軸馬     | 1 頭芯 + 相手 | **3–4 頭** 面的          | 1 頭芯 + 高配当券 |
| 主力券種 | 複勝・ワイド  | **ワイド・馬連・三連複** | 単勝・馬単        |
| 1点      | 大・点数少    | **小・点数多**           | 大・点数少〜中    |

### 3.2 数値プロファイル

\(B_0=5000\) 例。

| フィールド                         |            保守 |            分散 |      積極 |
| ---------------------------------- | --------------: | --------------: | --------: |
| `budget_ratio`                     |            0.60 |            1.00 |      1.00 |
| `ticket_slot_jpy`                  |             375 |         **200** |       333 |
| `max_tickets_ceiling`              |              10 |              30 |        18 |
| `max_tickets_per_bet_type_ceiling` |               5 |              10 |         6 |
| `min_tickets_gate`                 |               1 |           **2** |         1 |
| `min_distinct_horses`              |               1 |           **3** |         1 |
| `max_distinct_horses`              |               3 |               6 |         4 |
| `max_share_per_bet_type`           |            0.45 |        **0.35** |      0.70 |
| `max_share_per_horse`              |            0.55 |        **0.40** |      0.75 |
| `max_single_ticket_ratio`          |            0.35 |        **0.25** |      0.50 |
| `min_eri_add`                      |           +0.03 |               0 |     −0.02 |
| `gate_max_concentration`           |            0.70 |        **0.50** |      0.85 |
| `stake_scaling_mode`               |        moderate |        **none** |  moderate |
| **`cover_pass_enabled`**           |       **false** |       **false** | **false** |
| `selector_mode`                    | greedy_marginal | greedy_marginal |      milp |

**派生点数**（`floor(B_disp / ticket_slot_jpy)` を clamp）:

| 戦術 | \(B\_{\mathrm{disp}}\) | 点数上限 |
| ---- | ---------------------: | -------: |
| 保守 |                   3000 |        8 |
| 分散 |                   5000 |   **25** |
| 積極 |                   5000 |       15 |

### 3.3 券種マトリクス → `w_*` + EV 加算

| 券種   | 保守 | 分散 | 積極 |
| ------ | :--: | :--: | :--: |
| 単勝   |  ✗   |  ✗   |  ◎   |
| 複勝   |  ◎   |  △   |  ✗   |
| 枠連   |  △   |  △   |  ✗   |
| 馬連   |  △   |  ○   |  △   |
| ワイド |  ○   |  ◎   |  ✗   |
| 馬単   |  ✗   |  ✗   |  ○   |
| 三連複 |  ✗   |  ○   |  △   |
| 三連単 |  ✗   |  ✗   |  △   |

正規化 `w_*`（`type_cap = B_exec × w`）:

| 券種           | 保守 |     分散 | 積極 |
| -------------- | ---: | -------: | ---: |
| win            | 0.00 |     0.00 | 0.45 |
| show           | 0.48 |     0.09 | 0.00 |
| wide           | 0.26 | **0.39** | 0.00 |
| frame_quinella | 0.09 |     0.09 | 0.00 |
| quinella       | 0.09 | **0.22** | 0.09 |
| exacta         | 0.00 |     0.00 | 0.32 |
| trio           | 0.00 | **0.22** | 0.09 |
| trifecta       | 0.00 |     0.00 | 0.05 |

EV 加算: ✗ +5.0 / △ +0.05 / ◎○ 0

### 3.4 目的関数重み

| パラメータ                     | 保守 |     分散 | 積極 |
| ------------------------------ | ---: | -------: | ---: |
| `profit_sum_weight`            | 0.85 |     0.55 | 1.00 |
| `or_hit_weight`                | 0.25 | **0.55** | 0.00 |
| `ticket_count_weight`          | 0.00 | **0.35** | 0.00 |
| `concentration_penalty_weight` | 0.50 | **0.25** | 0.08 |
| `profit_p10_weight`            | 0.20 |     0.00 | 0.10 |

### 3.5 数値決定ログ（design v2 vs `tactical_policy.py`）

2026-05-28 実装の `tactical_policy._OBJECTIVE_BY_MODE` および採用レベル EV 加算と、本設計 v2 の差分を **v2 正本** で解消する。

| 項目                                |  design v2（正本） |  現行 `tactical_policy.py` | 決定・理由                                                                    |
| ----------------------------------- | -----------------: | -------------------------: | ----------------------------------------------------------------------------- |
| 分散 `or_hit_weight`                |           **0.55** |                       0.50 | **0.55 を採用**。的中頻度目的の主軸。OOF で hit_rate 順位が崩れる場合のみ再議 |
| 分散 `concentration_penalty_weight` |           **0.25** |                       0.12 | **0.25 を採用**。券種集中度を分散 < 保守 < 積極にする §6.1 と整合             |
| 保守 `or_hit_weight`                |           **0.25** |                       0.20 | **0.25 を採用**。DD 抑制しつつ OR 項を残す                                    |
| 保守 `concentration_penalty_weight` |           **0.50** |                       0.40 | **0.50 を採用**                                                               |
| 補助券 EV 加算（△）                 |          **+0.05** |                      +0.02 | **+0.05 を採用**。§3.3 表の「△ +0.05」と一致                                  |
| 積極 点数上限                       | **15**（5000/333） | ~14（strike×gamble blend） | **ticket_slot 派生式を採用**。blend 中間値は廃止                              |
| 分散 `ticket_count_weight`          |           **0.35** |                       0.20 | **0.35 を採用**（限界目的にも反映 §2.8）                                      |
| 分散 `profit_sum_weight`            |           **0.55** |                       0.65 | **0.55 を採用**（OR+枚数とバランス）                                          |

**据え置き**: excluded 券種 `+5.0` ERI 加算、積極 `or_hit=0`（MILP 整合）、正規化 `w_*` 表（§3.3）。

### 3.6 任意 \(B_0\) の派生式（例に依存しない）

ユーザー PRO 基準 \(B_0 =\) `max_bet_per_race`（設定上限で clamp）。

```text
B_disp     = floor(B_0 × budget_ratio)
B_exec     = B_disp                                    # 上乗せ禁止

max_tickets = clamp(
  floor(B_disp / ticket_slot_jpy),
  min_tickets_gate,
  max_tickets_ceiling,
)

per_ticket_cap_jpy = floor(B_disp × max_single_ticket_ratio)

# 券種 cap（§2.6）
effective_cap[bt] = min(
  floor(B_exec × w_bt),
  floor(B_exec × max_share_per_bet_type),
)
```

| 戦術 | ratio | slot | \(B*0=5000\) 時 \(B*{\mathrm{disp}}\) |             max_tickets |
| ---- | ----: | ---: | ------------------------------------: | ----------------------: |
| 保守 |  0.60 |  375 |                                  3000 |   clamp(8, 1, 10)=**8** |
| 分散 |  1.00 |  200 |                                  5000 | clamp(25, 2, 30)=**25** |
| 積極 |  1.00 |  333 |                                  5000 | clamp(15, 1, 18)=**15** |

\(B*0=2400\) 分散例: \(B*{\mathrm{disp}}=2400\), max_tickets=12, per_ticket_cap=600（AC-07）。

---

## 4. 戦術別アルゴリズム（ユーザー向け意味）

### 4.1 保守 — 「芯1頭・少点数・DD 抑制」

1. EV 通過候補から **複勝・ワイド** に `w_*` cap を厚く配分
2. **1 頭芯**（`min_distinct_horses=1`）に複勝 + ワイド出口を **最大 8 点** まで
3. ERI を +0.03 厳しめ。集中度 penalty 強
4. 賭け金は **moderate** 拡大可（ただし 1 点 35% cap）
5. 予算 60%（3000 円）で **連敗ダメージを物理的に小さく**

### 4.2 分散 — 「3–4 頭・多点数・1 点小」

**カバー通過は使わない。** 第1段だけで完結する。

1. 候補から **ワイド・馬連・三連複** に予算 cap（`w_*`）を配分
2. 目的: **OR 的中 + 点数 − 集中度**。`ticket_count_weight=0.35`
3. **最低 3 頭・2 点** ゲート — 満たせなければ **NO_BET**（1 点に膨らませない）
4. 点数上限 **25**（5000 円 / 200 円 slot）
5. **stake_scaling=none**、1 点 **≤ 1250 円**（25%）
6. 複数券種にまたがることを `max_share_per_bet_type=0.35` で強制

### 4.3 積極 — 「芯1頭・EV 最大・集中許容」

1. **単勝・馬単** に cap 集中（`w_win + w_exacta` 主体）
2. MILP で期待利益最大化（OR 目的なし）
3. 1 点 50% まで許容。点数 **15** 上限
4. 複勝・ワイドは ✗ で排除

---

## 5. モジュール設計

### 5.1 新規・変更

| モジュール                                       | 責務                                                          |
| ------------------------------------------------ | ------------------------------------------------------------- |
| `src/vanguard/services/tactic_profile.py`        | `TacticProfile` dataclass、3 戦術定数、`resolve_budget()`     |
| `src/vanguard/analysis/tactic_race_selector.py`  | **§2.2** `select_tactic_race_tickets`                         |
| `src/vanguard/analysis/tactic_stake_policy.py`   | **§2.3** `apply_tactic_stake_policy`                          |
| `src/vanguard/services/prediction_service.py`    | `_apply_pro_race_tactic_preset` → profile 駆動に置換          |
| `src/vanguard/analysis/single_race_optimizer.py` | 共通制約関数を selector から呼出し。cover pass は legacy 分離 |
| `src/vanguard/services/tactical_policy.py`       | **deprecated** → `tactic_profile` へ移行後 thin wrapper       |

### 5.2 `TacticProfile` スキーマ（実装用）

```python
@dataclass(frozen=True)
class TacticProfile:
    tactic: ProRaceTactic
    objective_mode: Literal["min_drawdown", "max_hit_frequency", "max_expected_profit"]
    budget_ratio: float
    ticket_slot_jpy: int
    max_tickets_ceiling: int
    max_tickets_per_bet_type_ceiling: int
    min_tickets_gate: int
    min_distinct_horses: int
    max_distinct_horses: int
    max_share_per_bet_type: float
    max_share_per_horse: float
    max_single_ticket_ratio: float
    min_eri_add: float
    gate_max_concentration: float
    stake_scaling_mode: Literal["none", "moderate"]
    cover_pass_enabled: bool  # 常 false（PRO 戦術）
    selector_mode: Literal["greedy_marginal", "milp"]
    bet_type_weights: dict[BetType, float]  # 正規化 w_*
    ev_threshold_add: dict[BetType, float]
    objective_weights: ObjectiveWeights
```

### 5.3 API / UI（不変）

- `pro_race_tactic`: `conservative` | `diversify` | `aggressive`
- 4 ボタン UI、`strategy_summary.budget_per_race` = \(B\_{\mathrm{disp}}\)
- legacy `single_race_overrides.cover_pass_enabled` は **標準以外の手動上書き** のみ

### 5.4 API 変更契約

| API / 型                                                   | 変更                                                                                                                                                                                                          |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `PredictRaceRequest.pro_race_tactic`                       | 不変（`conservative` / `diversify` / `aggressive` / null=標準）                                                                                                                                               |
| `GET /api/predictions/pro-race-tactic-budget-caps`（既存） | 内部を `TacticProfile.resolve_budget` に差し替え。レスポンス形は維持                                                                                                                                          |
| `SingleRaceOptionPreset`                                   | v3 PRO では **レスポンス監査用** に縮小。`cover_pass_enabled` は戦術 3 種で常 false。`strategy_summary` / `single_race_applied_options` に **実効 cap** を載せる                                              |
| `GET /api/predictions/single-race-options`                 | **非推奨化タイムライン**: Phase 2 完了まで legacy UI のみ維持 → Phase 2 Gate 後 **Deprecated** ヘッダ + OpenAPI `deprecated: true` → P17 legacy 削除時に **410 または削除**（`webui-guide.md` §9.4.5 と同期） |
| `gamble` プリセット                                        | PLAY `all_in` 専用。`build_single_race_option_presets().gamble` は **PLAY 経路のみ** 残置                                                                                                                     |
| OpenAPI                                                    | `uv run task api:export-openapi` → `npm --prefix frontend run types:generate:api`（CI `api-schema-sync` 同等）                                                                                                |

### 5.5 監査ログ

`single_race_opt` 実行時の structlog（現行 `_select_tickets_by_strategy_mode` L1585–1619）に以下を **必ず** 含める。

| フィールド                                     | 内容                                                                                                                                              |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tactic_profile_version`                       | `v2` または feature flag OFF 時 `legacy`                                                                                                          |
| `tactic_profile_snapshot`                      | `TacticProfile` の JSON 可能フィールド（`bet_type_weights`, `selector_mode`, `stake_scaling_mode`, `min_distinct_horses`, 派生 `max_tickets` 等） |
| `bet_type_effective_caps`                      | §2.6 の `effective_cap` 辞書                                                                                                                      |
| `stake_scaling_mode` / `stake_scaling_applied` | §2.9 の実行結果                                                                                                                                   |
| `finalize_scaled`                              | `_finalize_selected_tickets_budget` が縮小したか                                                                                                  |
| `cover_pass_skipped_reason`                    | `tactic_profile` / `disabled` / `legacy_override_ignored`                                                                                         |

---

## 6. 受入基準

### 6.1 相対順位（OOF・同一 \(B_0\)）

| 指標        | 順序                |
| ----------- | ------------------- |
| 平均点数    | 分散 > 積極 ≥ 保守  |
| 1 点中央値  | 保守 > 積極 >> 分散 |
| 券種集中度  | 分散 < 保守 < 積極  |
| 異馬数      | 分散 > 積極 ≥ 保守  |
| 券 hit_rate | 分散 > 保守 > 積極  |

### 6.2 シナリオ AC

| ID    | 条件                            | 期待                                                |
| ----- | ------------------------------- | --------------------------------------------------- |
| AC-01 | 分散・5000 円・ワイドのみ EV 可 | ≤1250 円/点、≥2 点 or NO_BET                        |
| AC-02 | 分散・複数券種 EV 可            | ≥2 券種、1 券種 ≤1750 円                            |
| AC-03 | 分散・**カバー通過 OFF**        | 第2段追加 **0**（本体で多点数）                     |
| AC-04 | 保守・3000 円                   | 単勝 0、show/wide のみ                              |
| AC-05 | 積極・5000 円                   | show/wide 0                                         |
| AC-06 | 全戦術                          | scaling 基準 = \(B\_{\mathrm{disp}}\)（上乗せなし） |
| AC-07 | 分散・2400 円                   | 点数 ≤12、1 点 ≤600 円                              |

### 6.3 OOF 検証プロトコル

| 項目                | 内容                                                                                                                                                         |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **データ**          | 固定 OOF 予測 CSV（`analysis:build-preset-backtest-milp` と同系）。window は `resolve_oof_window_paths` の **train+valid 相当 2 窓** を正本とする            |
| **実行**            | 戦術ごとに **profile の `selector_mode`** を使用（§9 plan）。全 preset MILP 強制は **廃止**                                                                  |
| **指標**            | レースあたり: `ticket_count`, `max_single_stake`, `bet_type_hhi`（集中度）, `distinct_horses`, `hit_rate`（券単位）, `n_bets`, `roi`, `max_drawdown_proxy`   |
| **§6.1 合格**       | 各指標で **順序が設計表と一致**（同順位は許容）。サンプル数: 戦術×窓で **≥ 500 レース**（未満は参考扱い）                                                    |
| **GO**              | AC-01〜07 単体 **かつ** §6.1 順序 **かつ** 分散の `n_bets` が標準比 **−30% 以内**（大幅減は NO_BET 増の異常）                                                |
| **NO_GO**           | 分散 1 点中央値 > 積極、または `w_*` cap 未接続で AC-02 失敗                                                                                                 |
| **NO_BET 増加許容** | 分散: baseline（現行 diversify+cover）比 **+15% 以内** の NO_BET 率増。ROI: baseline 比 **−5pt 以内**。DD: **悪化 10% 以内**（proxy 定義は evidence に固定） |

証跡: `docs/analysis/evidence/tactic_preset_redesign_oof_<yyyymmdd>.md`

### 6.4 追加受入基準

| ID    | 条件                                                                    | 期待                                                                             |
| ----- | ----------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| AC-08 | 保守・候補は EV 可だが `min_total_expected_profit` 未達                 | **NO_BET**（`min_total_expected_profit_jpy` gate）。primary へ silent 縮退しない |
| AC-09 | 積極・MILP タイムアウト / 非最適                                        | **`greedy_marginal` フォールバック**後も BET 可。監査に `milp_fallback=true`     |
| AC-10 | \(B_0=100\) 保守                                                        | \(B\_{\mathrm{disp}}=60\), max_tickets≥1, 各 unit≥100 または NO_BET              |
| AC-11 | legacy `cover_pass_enabled=true` + `pro_race_tactic=diversify`          | **カバー通過 0 件**（profile が overrides を上書き）                             |
| AC-12 | `VANGUARD_SINGLE_RACE_SELECTOR_MODE=milp` + `pro_race_tactic=diversify` | **greedy** が実行される（profile 優先）                                          |
| AC-13 | 分散・3 頭 EV 可・2 点のみ成立                                          | **NO_BET**（`TACTIC_MIN_DISTINCT_HORSES` または `min_tickets`+馬数ゲート）       |

---

## 7. 現行からの移行

| 現行                                          | 移行                                       |
| --------------------------------------------- | ------------------------------------------ |
| `diversify.cover_pass_enabled=True`           | **`False`**。分散は §4.2 選抜のみ          |
| `scale_single_race_selected_stakes(fill)`     | 削除。`moderate`/`none` のみ               |
| `tactical_policy.w_*` 書込のみ                | **`tactic_race_selector` で type_cap**     |
| `build_single_race_option_presets(diversify)` | `TacticProfile.DIVERSIFY` 定数             |
| BT scaling 基準不一致                         | `apply_tactic_stake_policy` を本番/BT 共用 |

### 7.1 機能フラグ・スナップショット・legacy

| 項目                               | 方針                                                                     |
| ---------------------------------- | ------------------------------------------------------------------------ |
| `VANGUARD_TACTIC_PROFILE_V2`       | 任意。`1` で v2 パイプライン（**config 既定 ON**）。`0` で legacy 即復帰 |
| 予測スナップショット JSON          | 旧形式（cover ON diversify）の **表示は読取専用**。再実行時は v2 ルール  |
| `build_single_race_option_presets` | PRO 戦術 3 種からは **参照廃止**。PLAY gamble・legacy UI のみ残置        |
| `tactical_policy.py`               | thin wrapper（`get_tactic_profile` → `TacticProfile` 定数）に縮小後削除  |

---

## 8. 正本同期（実装完了後）

- [`docs/spec/optimization-design.md`](../../../spec/optimization-design.md) §10.7 — ②③ 分離・`TacticProfile` 正本へ改訂
- [`docs/spec/webui-guide.md`](../../../spec/webui-guide.md) §9.4.5 / §9.4.5.1 / §9.4.5.2a — 分散=カバー ON **削除**、4 戦術 UX
- [`doctrine-integration-plan.md`](./doctrine-integration-plan.md) §5.17.6.5 / §10 #19–#21 — 戦術 4 不変要素・切替規律
- [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md) — Gate 証跡リンク
- `docs/analysis/evidence/tactic_preset_redesign_<date>.md`

---

## 改訂履歴

| 日付       | 内容                                                                                                     |
| ---------- | -------------------------------------------------------------------------------------------------------- |
| 2026-05-30 | v1: §2 目標プロファイル表起票                                                                            |
| 2026-05-30 | **Phase 2c 完了 — Gate 2 条件付き GO（staging）。§6.1 3/6 未達は monitoring 課題**                       |
| 2026-05-30 | **v2.1: ギャップ分析反映 — §2.4–2.9, §3.5–3.6, §5.4–5.5, §6.3–6.4, §7.1, w\_\* 契約, OOF/BT プロトコル** |
