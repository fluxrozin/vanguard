# Doctrine Integration C#25 — 案 C（予算中立化）採用合議 議事録 — 2026-06-02

## 開催情報

| 項目       | 内容                                                                                                           |
| ---------- | -------------------------------------------------------------------------------------------------------------- |
| 合議日時   | 2026-06-02                                                                                                     |
| セッション | **C#25 フォローアップ** — 層 B FAIL（v1.1）後の **BetTypeSpec 投入経路**                                       |
| 判定者     | 運用責任者 + モデル責任者 + 思想責任者（三者合議・**可決**）                                                   |
| 前提       | v1.1 multiplier 可決済み · [案 C 層 B PASS](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md) |

---

## 出席（三者合議）

| 役割         | 判定 |
| ------------ | ---- |
| 運用責任者   | 承認 |
| モデル責任者 | 承認 |
| 思想責任者   | 承認 |

---

## 決議サマリ

| ID                   | 結論     | 採用経路                                                                    |
| -------------------- | -------- | --------------------------------------------------------------------------- |
| **C#25 投入経路**    | **可決** | **案 C** — v1.1 multiplier + **レース合計予算中立化**（`BUDGET_NEUTRAL=1`） |
| **v1.1 のみ ON**     | **否決** | `NEUTRAL=0` のみ — 層 B **FAIL** のため staging / prod に載せない           |
| **v1 本番 OFF 固定** | 否決     | 案 C が層 B を満たしたため、§08 形状は案 C で表現する                       |

---

## 可決内容（案 C 正本）

### 1. 制度

| 項目                     | 決議                                                                                                                                                                  |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **multiplier 表**        | **v1.1 維持**（[案 B 議事録](./doctrine_integration_s10_25_bet_type_spec_v1_1_council_minutes_20260602.md)）— `STAKE_UNIT_MULTIPLIER_V1`                              |
| **予算中立化**           | **必須** — `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`（`SPEC=1` とセット）                                                                                             |
| **API**                  | `apply_bet_type_spec_race_stake_profile` — シミュレータ / 週次 replay 正本。API 単券横断中立化は **Phase 2**                                                          |
| **`ev_adj` / MILP 選抜** | **変更しない**（円配分のみ後段）                                                                                                                                      |
| **適用順**               | baseline → shaped (multiplier) → neutral (Σ=Σ baseline) → tactic_stake → guardrail（§10.8.2.6）                                                                       |
| **層 B**                 | [option C layer B](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md) **`layer_b_pass=true`**（4/4 週 · pooled ROI/DD）                               |
| **設計正本**             | [option C design](./doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md) · [`optimization-design.md`](../../spec/optimization-design.md) §10.8.2.6 |

### 2. 環境変数（採用セット）

| 変数                                    | staging / prod 採用値 | 備考                             |
| --------------------------------------- | --------------------- | -------------------------------- |
| `VANGUARD_BET_TYPE_SPEC`                | `1`                   | 案 C 経路の前提                  |
| `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL` | `1`                   | **案 C 必須**。`SPEC=0` 時は無効 |

**禁止**: `SPEC=1` かつ `BUDGET_NEUTRAL=0`（v1.1 のみ）— 本合議で **運用経路として否決**。

### 3. 層 B 根拠（要約）

| 指標                 | v1.1（NEUTRAL=0） | **案 C（NEUTRAL=1）** |
| -------------------- | ----------------- | --------------------- |
| 4週 total_bet vs OFF | 約 1.44×          | **1.00×**             |
| 週次 PASS            | 1/4               | **4/4**               |
| pooled DD            | FAIL              | **PASS**              |
| `layer_b_pass`       | false             | **true**              |

正本: `artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_neutral_20260602/bet_type_spec_layer_b_summary.json`

### 4. 否決・保留

| 案                  | 内容                     | 結果                                               |
| ------------------- | ------------------------ | -------------------------------------------------- |
| v1.1 のみ ON        | 緩和表のみ・総額膨張許容 | **否決**（層 B 未達）                              |
| 案 A 回帰           | 本番永久 OFF             | **否決**（§08 形状を層 B で検証済みの案 C を採用） |
| MILP へ倍率織り込み | `ev_adj` 円建て最大化    | **保留**（R&D · 本期不要）                         |
| Optuna multiplier   | 自動探索                 | **禁止継続**（初回 C#25 どおり）                   |

---

## 可決後アクション

| 優先 | アクション                                                 | 状態                                                                                                                      |
| ---- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| 1    | 案 C 設計・実装・層 B                                      | **完了**                                                                                                                  |
| 2    | spec / operations §4.3.5 同期（§10.8.2.6）                 | **完了**                                                                                                                  |
| 3    | **staging**: `SPEC=1` + `BUDGET_NEUTRAL=1` · 1 週 PAT 目視 | env **完了** — [staging](./doctrine_integration_bet_type_spec_staging_20260602.md) · PAT **観察中**                       |
| 4    | **prod ON**                                                | [GO パック](./doctrine_integration_bet_type_spec_prod_go_council_pack_20260602.md) 起票済 — **三者合議可決後** NAS `.env` |
| 5    | 本番（prod）フラグ                                         | **現状 OFF 維持**（合議 GO まで）                                                                                         |

**ロールバック**: `VANGUARD_BET_TYPE_SPEC=0` または env 削除 → Kelly のみ。`NEUTRAL` 単独 OFF は v1.1 経路に戻るため **本合議で禁止**（意図的 misconfig として運用手順に記載）。

---

## 署名

三者合議により **C#25 の本番投入経路として案 C（v1.1 multiplier + 予算中立化）** を可決する（2026-06-02）。

- **staging 着手**: 可（両フラグ ON · §4.3.5）
- **prod ON**: 不可（GO 合議・PAT 前）

---

## 参照

- [案 C 層 B PASS](./doctrine_integration_bet_type_spec_layer_b_option_c_20260602.md)
- [案 C 設計](./doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md)
- [v1.1 層 B FAIL](./doctrine_integration_bet_type_spec_layer_b_v1_1_20260602.md)
- [FAIL 後パック](./doctrine_integration_s10_25_bet_type_spec_layer_b_fail_council_pack_20260602.md)
- [初回 C#25 議事録](./doctrine_integration_s10_25_bet_type_spec_council_minutes_20260601.md)
- [`operations-guide.md`](../../guide/operations-guide.md) §4.3.5
