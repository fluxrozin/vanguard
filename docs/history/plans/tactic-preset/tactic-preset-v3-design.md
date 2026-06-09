# 戦術プリセット v3 — 詳細設計（Phase O0）

Status: **O0–O1 実装完了 · O2/Post-O2 検証完了（Gate O2 `go_candidate` · 本番凍結）**  
合議 evidence: [`tactic_preset_v3_o0_consensus_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o0_consensus_20260603.md)  
計画: [`tactic-preset-v3-design-plan.md`](../tactic-preset/tactic-preset-v3-design-plan.md)  
Doctrine: [`docs/doctrine/vanguard_doctrine_vol3_means.html`](../../../doctrine/vanguard_doctrine_vol3_means.html) §07  
前版実装: [`tactic-preset-redesign-design.md`](../tactic-preset/tactic-preset-redesign-design.md) v2.1

> **PLAY 廃止（2026-06-04）**: §4.4 の PLAY × 勝負非表示は **obsolete**。PLAY モード削除済 — 勝負は PRO `gamble` のみ（[`play_mode_removal_20260604.md`](../../../analysis/evidence/play_mode_removal_20260604.md)）。

---

## 1. 設計原則

### 1.1 Doctrine §07 からの不変要素（全プリセット共通）

次の 4 項目は **いずれの戦術 Delta でも変更不可**（合議のみ）。

1. EV ゲート（期待値フィルター）
2. ケリー計算（¼ Kelly — 本番 prod 反映は Doctrine 層 A 待ち）
3. ガードレール発火条件
4. Layer1 純粋契約（禁止列）

### 1.2 責任分離（v2 継承 + v3 拡張）

```text
戦略層（全プリセット共通・単一）
  EV ゲート · Kelly · 週次 MILP ガード · Layer1

戦術層（プリセットが触る表面）
  軸馬数 · 馬の性質（Zone 重み）· 主力券種 · レース予算比率 · 的中率制約 · 目的関数重み

Selector 層（O1 で標準正本 + Delta 適用）
  候補 → フィルタ → gate → 選抜（MILP / greedy）→ 賭け金ポリシー
```

**プリセットは selector の入力束である。** selector 正本（標準が使うエンジンと解釈規則）が O0 で固定され、O1 でコードと一致させる。

### 1.3 用語

| 記号 / キー              | 意味                                                    |
| ------------------------ | ------------------------------------------------------- |
| `standard`（UI）         | `pro_race_tactic=null` — システム推奨 · 戦術 Delta なし |
| `conservative`           | 保守                                                    |
| `diversify`              | 分散                                                    |
| `aggressive`             | **積極（v3 新定義）** — 参戦機会最大化                  |
| `gamble`                 | **勝負** — v2 `aggressive` から改称 · 期待値最大化      |
| `StandardRuntimeProfile` | 本番 TOML + ユーザー `B_0` から解決した標準 params 正本 |
| `TacticDelta`            | 戦術 1 件分の差分束（加算 / 倍率 / 上書きの規則付き）   |

---

## 2. 四プリセット概要（Doctrine 転記）

「標準」は戦術選択外。実質選択肢は **保守 · 分散 · 積極 · 勝負** の四つ。

| プリセット | API キー       | 目的（差別化軸）                        | 軸馬                | Zone 性質                 | 主力券種                       | 予算比率      |
| ---------- | -------------- | --------------------------------------- | ------------------- | ------------------------- | ------------------------------ | ------------- |
| 保守       | `conservative` | ドローダウン最小化                      | EV 上位 1 頭        | 本命寄り（A 中心）        | 複勝・ワイド（3.0 倍未満除外） | 標準の 50–70% |
| 分散       | `diversify`    | **中オッズ候補選択**（2026-06-10 改定） | EV 上位候補（厳選） | 2.5 倍未満ワイド除外      | ワイド中心（EV +0.10）         | 標準と同じ    |
| 積極       | `aggressive`   | **参戦機会最大化**                      | EV 上位 1–2 頭      | EV ベース（A–B 全体）     | 単勝・馬連・ワイド             | 標準と同じ    |
| 勝負       | `gamble`       | 期待値最大化                            | EV 上位 1 頭        | 高オッズ寄り（B 下位〜C） | 単勝・馬単                     | 標準と同じ    |

### 2.1 参戦レース数（定性 · doctrine トレードオフ表）

|              | 保守   | 分散   | 積極   | 勝負   |
| ------------ | ------ | ------ | ------ | ------ |
| 参戦レース数 | 中     | 中〜高 | **高** | 低〜中 |
| 的中率       | 中〜高 | 高     | 中     | 低     |
| 最大回収     | 中     | 中低   | 中〜高 | 高     |

---

## 2.2 Phase T U1/U2 v1 実装オーバーレイ（2026-06-10）

U0–U2 プリセット再設計の結果、`TacticDelta` 正本に加えて **実行時オーバーレイ** を `resolve_tactic_portfolio_params` で適用する。

| 戦術 | 関数                              | パラメータ                                                 | evidence                                                                                       |
| ---- | --------------------------------- | ---------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| 保守 | `apply_conservative_wide_odds_v1` | `min_odds_wide=3.0` · `wide_min_odds_exclude_enabled=true` | [U1 adoption](../analysis/evidence/phase_t_u1_conservative_preset_adoption_review_20260610.md) |
| 分散 | `apply_diversified_compound_v1`   | `min_odds_wide=2.5` · `wide_ev_threshold_add=+0.10`        | [U2 unseal](../analysis/evidence/phase_t_u2_diversified_preset_unseal_review_20260610.md)      |

- **Q4 封印**: `diversify` は `Q4_SEALED_TACTICS` から除去済み（監視付き封印解除）。
- **評価正本**: `full_202501_202602`（4013 レース · L1-1）。c8 4198 レース quint レビューは参考。

---

## 3. v2 → v3 移行

### 3.1 プロファイル対応表

| v2 `TacticProfile.tactic` | v3 キー                | 処理                                                    |
| ------------------------- | ---------------------- | ------------------------------------------------------- |
| `conservative`            | `conservative`         | Delta 定義を doctrine 表に再同期（数値は O1）           |
| `diversify`               | `diversify`            | 同上                                                    |
| `aggressive`              | **`gamble`**           | **プロファイル実体をリネーム** · UI ラベル「勝負」      |
| —                         | **`aggressive`（新）** | **新規 `TacticDelta`** · v2 aggressive 数値を流用しない |

### 3.2 v2 `aggressive` → v3 `gamble`（勝負）

v2 実装（`tactic_profile.py` `_AGGRESSIVE`）の性格は **doctrine「勝負」** と一致する。

- `objective_mode`: `max_expected_profit`
- 主力券種: 単勝・馬単（`w_win` / `w_exacta` 高）
- `selector_mode`: `milp`
- 軸 1 頭 · 高オッズ寄り（EV 判断）

**O1 作業**: 定数名 `_AGGRESSIVE` → `_GAMBLE`、API 列挙 `gamble` を PRO UI 第 4 戦術として公開。

### 3.3 後方互換（O0 合議確定）

| 入力                                       | O0 合議                                                                             |
| ------------------------------------------ | ----------------------------------------------------------------------------------- |
| 保存 snapshot `pro_race_tactic=aggressive` | **v2 意味 = 勝負**として表示（ラベル「勝負（旧:積極）」可）。再予測は v3 キーに従う |
| v3 以降 API/UI `aggressive`                | **新積極** — breaking change · **UI と API を同一リリース必須** · OpenAPI に注記    |
| PRO `gamble`                               | 第 4 戦術 **勝負** — v2 `_AGGRESSIVE` 実体の改称                                    |
| PLAY 内部 `gamble`（all-in）               | **変更なし** — doctrine 外 · 名前空間は PRO `gamble` と文書で分離                   |

正本: [`tactic_preset_v3_o0_consensus_20260603.md`](../../../analysis/evidence/tactic_preset_v3_o0_consensus_20260603.md) §3

---

## 4. 新 `aggressive`（積極）設計要件

### 4.1 思想（Doctrine §07）

- **EV ゲート通過レースには原則参戦** — gate 後の絞り込みを最小化
- Zone A–B 全体 · **オッズ水準の追加制約なし**（勝負との差）
- 参戦レース数は四プリセット中 **最大**
- 「高オッズ待ち」による見送りを生まない

### 4.2 戦術 Delta（O0 · 方針値 · O1 で tuning）

| 要素             | 積極（新）方針                                                       | v2 aggressive（→ gamble）との差 |
| ---------------- | -------------------------------------------------------------------- | ------------------------------- |
| `objective_mode` | **`max_participation`**（新設）または ticket_count / gate 緩和で近似 | 期待利益最大化ではない          |
| `budget_ratio`   | `1.00`                                                               | 同左                            |
| 軸馬             | `min_distinct_horses=1` · `max_distinct_horses=2` 目安               | gamble は 1–4 · 1 頭集中        |
| 券種             | 単勝 · 馬連 · ワイド（バランス）                                     | 単勝 · 馬単中心                 |
| `selector_mode`  | **`greedy_marginal` 優先**（参戦点数確保）                           | `milp`                          |
| gate             | **緩め**（`min_tickets_gate` 低 · `min_eri_add` ≤ 0 検討）           | 標準的 gate                     |
| Zone             | A–B 全体（低オッズ除外を **増やさない**）                            | B 下位〜C 許容（勝負）          |

### 4.3 目的関数（案）

`max_participation` を `TacticObjectiveMode` に追加し、重み例（O1 前の仮）:

- `objective_ticket_count_weight` ↑
- `objective_or_hit_weight` 中程度
- `objective_concentration_penalty_weight` ↓（見送り・集中度より参戦）
- `min_total_expected_profit_jpy` **0 または低**（保守的 profit gate を避ける）

### 4.4 Vol.VI 直交性

- **PLAY（遊びモード）では `gamble`（勝負）を UI 非表示** — doctrine BIND 03
- PRO 本格モード: 標準 + 四戦術すべて選択可

---

## 5. StandardRuntimeProfile + TacticDelta

### 5.1 解決フロー（O1 実装契約）

```text
base ← load PortfolioParams（本番 TOML + user budget overlay）
StandardRuntimeProfile ← extract_standard_surface(base)   # 標準が使う single_race / MILP 正本

if pro_race_tactic is null:
    params ← StandardRuntimeProfile
else:
    delta ← TACTIC_DELTAS[tactic]
    params ← apply_tactic_delta(standard=StandardRuntimeProfile, delta=delta)
```

### 5.2 継承ルール（Delta フィールド種別）

| 種別       | 例                                                                                  | ルール             |
| ---------- | ----------------------------------------------------------------------------------- | ------------------ |
| **加算**   | `ev_threshold_add` · `min_eri_add`                                                  | `standard + delta` |
| **倍率**   | `budget_ratio` · `w_*`（案: 標準 w に対する倍率または上書き — O1 で単一規則に固定） | design O1 合議     |
| **上書き** | `selector_mode` · `objective_mode` · gate 閾値 · 馬数上下限                         | delta が正         |
| **禁止**   | Kelly 分数 · Layer1 · ガードレール閾値 · EV ゲート根幹                              | delta に含めない   |

### 5.3 v2 からの変更点

v2 `apply_tactic_profile_to_portfolio_params(base, tactic)` は **base から部分継承 + 絶対上書き** のハイブリッドであった。v3 では **StandardRuntimeProfile を唯一の base** とし、戦術は **必ず Delta 経由** とする（標準更新に戦術が追随）。

---

## 6. Selector 契約（O0 固定 · O1 実装）

### 6.1 標準（`pro_race_tactic=null`）

- **正本**: 週次ポートフォリオと整合する **`long_horizon` + `select_tickets_milp_api`**（現行 PRO UI）
- O1 以前も **StandardRuntimeProfile の抽出定義** を文書化し、TOML 更新時の追随点を明示する

### 6.2 四戦術

- **正本**: v2 design §B — `select_tactic_race_tickets` + `apply_tactic_stake_policy`
- **条件**: `strategy_mode=single_race_opt` かつ v3 戦術キー — **O1 で PRO 本線をこの経路に揃える**（現行 `long_horizon` 固定とのズレ解消）
- Delta 解決後の `PortfolioParams` を selector に渡す

### 6.3 O0 で決めた禁止

- O0 段階での **Delta 数値だけの本番投入**
- **selector 配線なし** の `gamble` リネーム
- v31 D6 gate 閾値の再探索

---

## 7. O1 実装タッチポイント（計画正本: [`tactic-preset-v3-o1-plan.md`](../tactic-preset/tactic-preset-v3-o1-plan.md)）

| 領域         | ファイル（予定）                                           |
| ------------ | ---------------------------------------------------------- |
| Delta 正本   | `src/vanguard/services/tactic_profile.py`（リファクタ）    |
| 新 objective | 同上 · `tactic_race_selector.py`                           |
| PRO 予測     | `prediction_service.py` · `prediction_race_inference.py`   |
| API 列挙     | `models/prediction.py` · OpenAPI export                    |
| Frontend     | `pro-race-tactic.ts` · `ProRaceTacticField` · hints        |
| テスト       | `test_tactic_profile.py` · migration `aggressive`→`gamble` |

---

## 8. スコープ外 · 禁止

- v31 Phase I/N/E5 採用ゲートの再開
- `standard/v3/D3/D6` BT preset の変更
- Optuna / grid による Delta 自動最適化（O2 でも合議必須）
- 不変 4 要素の緩和

---

## 9. O0 合議結果（2026-06-03）

| 項目                  | 判定                                                   |
| --------------------- | ------------------------------------------------------ |
| チェックリスト 8 項目 | **すべて PASS**                                        |
| C#21                  | **(C) 中間案維持** — レース毎切替可 · UX 推奨のみ      |
| R#19 差分             | evidence §5 · plan §4.1 — **plan.md 本文は O1 で同期** |
| O0 クローズ           | **設計凍結** · O1 着手可                               |

---

## 改訂履歴

| 日付       | 内容                                                               |
| ---------- | ------------------------------------------------------------------ |
| 2026-06-03 | 初版 — Doctrine §07 同期 · aggressive/gamble 分離 · Standard+Delta |
| 2026-06-03 | §3.3 O0 後方互換確定 · §9 合議結果                                 |
