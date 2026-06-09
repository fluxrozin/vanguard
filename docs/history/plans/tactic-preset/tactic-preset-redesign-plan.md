# 戦術プリセット再設計 — 実装計画書

Status: **Implemented v2.1**（2026-05-30 — Phase 1a–2c 完了・Gate 2 条件付き GO staging · **O5 観察開始 2026-05-30** — [batch §3](../../../analysis/evidence/data_wait_batch_1_to_6_20260530.md)）

詳細設計: [`tactic-preset-redesign-design.md`](../tactic-preset/tactic-preset-redesign-design.md) **v2.1**

---

## 0. 文書の目的

PRO 戦術（保守 / 分散 / 積極）を **ゼロベース** で再実装する計画である。

**design v2 の核心**: 分散 = カバー通過 **ではない**。**`TacticProfile` + 戦術選抜エンジン + 賭け金ポリシー** の 4 段（A–D）パイプライン。§A–D 以降の本番後処理は design §2.5。

### 0.1 本書が答える問い

1. **何をいつ実装するか** — Phase・PR・Gate
2. **どのファイルを触るか** — モジュール境界・テスト
3. **どう検証するか** — AC・OOF BT・OpenAPI
4. **何を残すか** — legacy・フラグ・ロールバック

### 0.2 関連正本

| 文書                                                                                            | 関係                                        |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------- |
| [`tactic-preset-redesign-design.md`](../tactic-preset/tactic-preset-redesign-design.md)         | 詳細設計（本書の上位正本）                  |
| [`docs/spec/optimization-design.md`](../../../spec/optimization-design.md) §10.7                | MILP と戦術の分離原則（実装後改訂）         |
| [`docs/spec/webui-guide.md`](../../../spec/webui-guide.md) §9.4.5                               | PRO 戦術 UI・予算表示                       |
| [`docs/spec/api-and-data-contract.md`](../../../spec/api-and-data-contract.md)                  | `pro_race_tactic`・`SingleRaceOptionPreset` |
| [`doctrine-integration-plan.md`](./doctrine-integration-plan.md)                                | 不変 4 要素・#19 戦術プリセット             |
| [`doctrine-integration-checklist.md`](./doctrine-integration-checklist.md)                      | Gate 証跡                                   |
| [`multi-user-auto-predict-plan.md`](../multi-user-auto-predict/multi-user-auto-predict-plan.md) | per-user 執行（§6）                         |

---

## 1. 背景（要約）

現行は「プリセット数値」「TacticalPolicy」「カバー通過」「stake scaling」がバラバラに繋がり、分散で 1 点 3600 円が起きうる。`w_*` は `PortfolioParams` に書かれるが **単レース選抜は均一 `max_share_per_bet_type` のみ**（design §2.6）。詳細は design §1.1。

---

## 2. 不変条件

Vol.III §07 不変4要素 + 標準 = `long_horizon` + Optuna 自由変数化禁止。design §1.2 参照。

### 2.1 決定ログ（D1–D12）

| ID  | 決定                      | 内容                                                                                                                           |
| --- | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| D1  | 分散 ≠ カバー通過         | 分散戦術の `cover_pass_enabled=false`。多点数は §B 選抜のみ（design §4.2）                                                     |
| D2  | fill scaling 廃止         | `scale_single_race_selected_stakes` の無条件埋めを廃止。`none` / `moderate` のみ（design §2.9）                                |
| D3  | `w_*` を単レースに接続    | `type_cap[bt]=floor(B_exec×w_bt)` を MILP/貪欲のハード制約に（design §2.6）                                                    |
| D4  | 予算 3 分離               | \(B*0\) / \(B*{\mathrm{disp}}\) / \(B\_{\mathrm{exec}}\) + `ticket_slot_jpy`（design §1.3）                                    |
| D5  | 正本 1 ファイル           | `TacticProfile` / `TacticDelta` 定数が §3 数値の唯一の正本。legacy 参考プリセット API は **2026-06-08 削除**                   |
| D6  | 数値正本                  | design v2 §3.5 決定表が `tactical_policy.py` より優先（OOF 異常時のみ再議）                                                    |
| D7  | 選抜器                    | 保守・分散=`greedy_marginal`、積極=`milp`→失敗時 `greedy_marginal`                                                             |
| D8  | finalize と cover         | PRO 戦術では finalize 基準にカバー上乗せを含めない（design §2.5）                                                              |
| D9  | legacy overrides          | `single_race_overrides` は残置するが **戦術 profile が cover を上書き**（AC-11）                                               |
| D10 | env vs profile            | `VANGUARD_SINGLE_RACE_SELECTOR_MODE` は **PRO 戦術 3 種では profile 優先**（AC-12）                                            |
| D11 | OpenAPI                   | API 変更時は export + frontend 型生成（CI 同等）                                                                               |
| D12 | マルチユーザー            | 推論共有・執行 per-user は既存 `apply_execution_for_user` を維持（§6）                                                         |
| D13 | O1 合議                   | 分散 `ticket_slot_jpy=200` **維持**（AC-01/07 整合。n_bets 問題は slot ではなく selector）                                     |
| D14 | O3 合議                   | `max_share=0.35` × `w_*` min 合成は **意図的**（design §2.6。wide cap 1750）                                                   |
| D15 | 保守 profit ゲート        | OOF 不通過の主因。`min_total_expected_profit_jpy`: **100→0**（AC-08 挙動維持・閾値のみ調整）                                   |
| D16 | 分散 selector             | Kelly 単位を **選抜前に type/1点 cap でクランプ** + gate-aware 貪欲（Phase 2b）                                                |
| D17 | Phase 2c OOF チューニング | 保守: slot 500 / max_single 0.42 / min_eri +0.05。分散: show adopt 化・集中度 penalty 0.35。§6.1 3 指標は OOF 構造上未達のまま |

---

## 3. スコープ

### In scope

- `tactic_profile.py` / `tactic_race_selector.py` / `tactic_stake_policy.py` / `bet_type_budget_caps.py`
- design §2.4–2.9, §3.5–3.6, §5.4–5.5, §6.3–6.4
- 分散 **`cover_pass_enabled=false`**
- AC-01〜13、OOF BT（per-tactic selector）、spec 転記

### Out of scope

- 標準 / `long_horizon` MILP 本体変更
- Zone 戦術別 ON
- 自動予測の戦術選択（`multi-user` D6: 標準固定）
- Vol.III HTML 改訂（§8 オープン）

---

## 4. Phase 計画

```text
Phase 0（完了）→ Phase 1a（完了）→ Phase 1b（完了）→ Phase 1c（完了）→ Phase 2（完了・Gate 2 条件付き GO）
```

### Phase 0 — 仕様（**完了**）

- design v2 / v2.1 起票（2026-05-30）

### Phase 1a — `TacticProfile` と写像（**完了**）

**目的**: 正本定数と `PortfolioParams` 写像。パイプラインはまだ feature flag 下。

| 成果物                                     | ファイル                                                |
| ------------------------------------------ | ------------------------------------------------------- |
| `TacticProfile` + 3 定数                   | `src/vanguard/services/tactic_profile.py`（新規）       |
| `apply_tactic_profile_to_portfolio_params` | 同上                                                    |
| `single_race_min/max_distinct_horses`      | `portfolio_simulator.PortfolioParams`（フィールド追加） |
| `_apply_pro_race_tactic_preset` 差替       | `prediction_service.py`                                 |
| feature flag                               | `VANGUARD_TACTIC_PROFILE_V2`（config または env）       |

**インターフェース契約**

- 入力: `pro_race_tactic`, `base PortfolioParams`, \(B_0\)
- 出力: 写像後 `PortfolioParams` + `TacticProfileSnapshot`（監査用 TypedDict）

**ブロッカー**: なし

**テスト**

- `tests/unit/services/test_tactic_profile.py`（新規）— 写像表 §2.4、§3.6 数値（5000/2400/100 円）
- `tests/unit/services/test_prediction_service.py` — `_apply_pro_race_tactic_preset` が diversify で cover OFF

**Gate 1a**: 写像単体緑 + flag OFF 時は現行と同一 BT スナップショット（任意）

---

### Phase 1b — 戦術選抜エンジン（**完了**）

**目的**: §B + `w_*` cap + `min_distinct_horses` + `greedy_marginal` 拡張。

| 成果物        | ファイル                                                                                        |
| ------------- | ----------------------------------------------------------------------------------------------- |
| 券種 cap 共有 | `src/vanguard/analysis/bet_type_budget_caps.py`（新規）                                         |
| 選抜 API      | `src/vanguard/analysis/tactic_race_selector.py`（新規）`select_tactic_race_tickets`             |
| MILP 券種 cap | `single_race_optimizer._solve_single_race_milp` — per-type cap を `bet_type_budget_caps` 経由に |
| 貪欲          | `_greedy_select_marginal_or_hit` — `ticket_count_weight` 限界項（design §2.8）                  |
| 配線          | `prediction_service._select_tickets_by_strategy_mode` — flag ON 時 `tactic_race_selector`       |

**ブロッカー**: Phase 1a の `PortfolioParams` フィールド

**テスト**

- `tests/unit/analysis/test_bet_type_budget_caps.py`（新規）
- `tests/unit/analysis/test_tactic_race_selector.py`（新規）— AC-01, AC-02, AC-13
- `tests/unit/analysis/test_single_race_optimizer.py` — 既存拡張（均一 cap からの回帰）

---

### Phase 1c — 賭け金・後処理・カバー切離（**完了**）

**目的**: §C + §2.5 後処理整合 + 監査ログ。

| 成果物                      | ファイル                                                                                       |
| --------------------------- | ---------------------------------------------------------------------------------------------- |
| `apply_tactic_stake_policy` | `src/vanguard/analysis/tactic_stake_policy.py`（新規）                                         |
| cover スキップ              | `prediction_service._maybe_append_single_race_cover` — profile OFF 強制                        |
| finalize 基準               | `_finalize_selected_tickets_budget` 呼出し前の `budget_per_race` = \(B\_{\mathrm{disp}}\) のみ |
| 監査                        | structlog `tactic_profile_snapshot`（design §5.5）                                             |
| `tactical_policy`           | thin wrapper のみ残す                                                                          |

**ブロッカー**: Phase 1b

**テスト**

- `tests/unit/analysis/test_tactic_stake_policy.py`（新規）— none / moderate、AC-06, AC-07
- `tests/unit/services/test_prediction_service.py` — AC-03, AC-11, cover 0 件

**Gate 1（Phase 1 完了）**: AC-01〜13 緑、`uv run task quality:backend`、flag ON を dev default

---

### Phase 2 — 検証・正本同期（**完了** — Gate 2 条件付き GO staging）

| タスク               | コマンド / 成果物                                       |
| -------------------- | ------------------------------------------------------- |
| OOF BT（**修正版**） | 下記 §4.1                                               |
| §6.1 相対順位        | evidence MD                                             |
| spec 転記            | `optimization-design.md` §10.7, `webui-guide.md` §9.4.5 |
| OpenAPI deprecated   | `single-race-options`                                   |
| feature flag 本番 ON | Gate 2 合議後                                           |

**Gate 2**: BT 証跡 + spec 更新 + `webui-guide` から「分散 = カバー ON」削除確認

**Gate 2 判定（2026-05-30 Phase 2c 後）**: **条件付き GO（staging）** — 証跡 [`tactic_preset_redesign_oof_20260530.md`](../../../analysis/evidence/tactic_preset_redesign_oof_20260530.md)

| 必須                  | 状態                        |
| --------------------- | --------------------------- |
| AC-01〜13             | PASS                        |
| 層 O n_bets 正常化    | PASS                        |
| 分散 n_bets −30% 以内 | PASS                        |
| NO_GO 条件            | 未触                        |
| §6.1 全指標順序       | 未達 3/6（monitoring 課題） |

#### 4.1 Phase 2 BT 方法論（現行ギャップの修正）

**問題**: `performance_dashboard_preset_backtest_milp.portfolio_params_for_preset_milp` が **全 preset に `single_race_selector_mode=milp` を強制**している（L77）。保守・分散の `greedy_marginal` が評価されない。

**修正方針**

| dashboard preset | `pro_race_tactic` | BT `selector_mode`                                 |
| ---------------- | ----------------- | -------------------------------------------------- |
| conservative     | conservative      | **greedy**（`greedy_marginal`）                    |
| diversify        | diversify         | **greedy**                                         |
| aggressive       | aggressive        | **milp**（失敗時 greedy フォールバックは本番同型） |
| standard         | —                 | 対象外（週次 MILP 別レーン）                       |

**実装タスク**

1. `portfolio_params_for_preset_milp` を `TacticProfile.selector_mode` 写しに変更
2. スクリプト引数 `--force-milp` を legacy 比較用に残置（doc のみ）
3. artifact `note` に `selector_per_tactic=true` を記録

**コマンド**

```bash
uv run task analysis:build-preset-backtest-milp
# 修正後: conservative/diversify=greedy, aggressive=milp
# 出力: artifacts/monitoring/preset_backtest_milp.json
```

**ベースライン比較**: 修正前 artifact を `preset_backtest_milp_legacy_all_milp.json` として退避し、ROI/hit_rate の **順序のみ** 比較（絶対値は層 O 参考）。

---

## 5. 完了の定義

1. design v2.1 §3 の数値 = `tactic_profile.py` 定数
2. AC-01〜13 緑
3. 分散で `append_single_race_cover_pass` **呼ばれない**（AC-03, AC-11）
4. OOF §6.1 相対順位 + §6.3 GO 基準
5. `webui-guide` から「分散 = カバー ON」記述削除
6. BT が per-tactic `selector_mode` を使用（§4.1）

---

## 6. マルチユーザー経路

PRO 予測は **推論 1 回 + 執行 N 回**（`multi-user-auto-predict-design.md`）。

```text
ensure_race_inference_cache → 共有候補
        │
        ▼
apply_execution_for_user(cache, user_budget, …)
        │
        ├─ user の max_bet_per_race → B_0
        ├─ pro_race_tactic → TacticProfile（同一戦術・ユーザー別 B_0）
        └─ var/{user_id}/predictions/ へスナップショット
```

**変更点**: `apply_execution_for_user` 内の `_apply_pro_race_tactic_preset`（または v2 相当）が **ユーザーごとの \(B_0\)** で §3.6 を再計算する。戦術の数値束自体はユーザー非依存。

**テスト**: `tests/unit/services/test_prediction_race_inference.py` — 2 user・同一戦術・異なる `max_bet_per_race` で cap 差分

---

## 7. ロールバック / 機能フラグ

| 段階         | 操作                                                         |
| ------------ | ------------------------------------------------------------ |
| Phase 1 開発 | `VANGUARD_TACTIC_PROFILE_V2=0` で即時現行復帰                |
| Gate 1 後    | staging で `=1`、問題時は env のみ戻す（コード revert 不要） |
| Gate 2 後    | default ON、フラグ削除は **次四半期**（オープン §8）         |

スナップショット: v2 導入前の diversify+cover 予測 JSON は **読取専用表示**。再予測は v2 ルール。

---

## 8. オープン項目

| ID  | 項目                                                                              | 状態                                                    |
| --- | --------------------------------------------------------------------------------- | ------------------------------------------------------- |
| O1  | `ticket_slot_jpy=200`（分散）の最終レビュー — 1 点 1250 円・25 点とのトレードオフ | **確定**（D13: 200 維持）                               |
| O2  | Vol.III HTML の戦術表記更新                                                       | 後追い（Out of scope）                                  |
| O3  | `max_share` と `w_*` の min 合成が分散で 0.35 に張り付く件 — 意図的か             | **確定**（D14: 意図的）                                 |
| O4  | `GET /single-race-options` 410 時期                                               | **完了**（P17 legacy 410 連動）                         |
| O5  | `VANGUARD_TACTIC_PROFILE_V2` 削除時期                                             | ✅ **2026-06-08** — AUD-12 完了 · env / legacy 経路削除 |

---

## 9. テスト計画（AC 以外）

| ファイル                                                                 | 操作                                           |
| ------------------------------------------------------------------------ | ---------------------------------------------- |
| `tests/unit/services/test_tactic_profile.py`                             | **新規**                                       |
| `tests/unit/analysis/test_bet_type_budget_caps.py`                       | **新規**                                       |
| `tests/unit/analysis/test_tactic_race_selector.py`                       | **新規**                                       |
| `tests/unit/analysis/test_tactic_stake_policy.py`                        | **新規**                                       |
| `tests/unit/analysis/test_single_race_optimizer.py`                      | **修正** — per-type cap・marginal ticket_count |
| `tests/unit/services/test_prediction_service.py`                         | **修正** — cover・finalize・audit フィールド   |
| `tests/unit/analysis/test_performance_dashboard_preset_backtest_milp.py` | **新規 or 修正** — selector_mode 写し          |
| `tests/unit/services/test_prediction_race_inference.py`                  | **修正** — per-user B_0                        |

**結合**: `tests/integration/` に `pro_race_tactic=diversify` 1 本（DB モック）— 任意 Phase 1 Gate 後

**BT ベースライン**: 修正前 `preset_backtest_milp.json` を退避し、Phase 2 で順序比較（§4.1）

---

## 10. Frontend スコープ

| コンポーネント                                 | 変更                                                                                                                                                                           |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `ProRaceTacticField`（`webui-guide` §9.4.5.1） | 戦術ボタンに **\(B\_{\mathrm{disp}}\)** 表示は `GET pro-race-tactic-budget-caps` 継続。**`PRO_RACE_TACTIC_HINTS` ツールチップ**（分散=多点数・小額・券種 cap、カバー通過なし） |
| ツールチップ / ヘルプ                          | 「分散 = 多点数・小額・券種 cap」に更新                                                                                                                                        |
| legacy `single_race_overrides` UI              | `/legacy/race/*` のみ。cover トグルは残すが **v3 PRO では非表示**                                                                                                              |
| 型                                             | OpenAPI 再生成後 `types.generated.ts`                                                                                                                                          |

**受入**: 分散選択時、UI にカバー ON の示唆が **ない**（手動探索は legacy のみと明記）

---

## 11. リスク

| リスク                      | 緩和                                                                 |
| --------------------------- | -------------------------------------------------------------------- |
| 分散 NO_BET 増              | §6.3 許容 + `min_distinct_horses` は分散のみ。候補不足は正しい見送り |
| legacy UI がカバー通過依存  | overrides 残置、PRO 戦術は AC-11                                     |
| 保守 n_bets 減              | OOF + `min_tickets_gate=1`                                           |
| finalize が分散を縮小       | §2.5 / Phase 1c で cap 基準統一                                      |
| BT 方法論変更でトレンド断絶 | legacy artifact 退避・順序のみ比較                                   |

---

## 12. v3 後継（Phase O0 · 2026-06-03）

Vol.III §07 改訂により **積極（参戦機会最大化）** と **勝負（期待値最大化）** を分離する。**v2 実装の `aggressive` は v3 では `gamble`（勝負）へ移行**し、`aggressive` キーは新積極用に再定義する。

| 項目              | 正本                                                                                                         |
| ----------------- | ------------------------------------------------------------------------------------------------------------ |
| v3 設計計画（O0） | [`tactic-preset-v3-design-plan.md`](../tactic-preset/tactic-preset-v3-design-plan.md)                        |
| v3 詳細設計       | [`tactic-preset-v3-design.md`](../tactic-preset/tactic-preset-v3-design.md)                                  |
| Doctrine          | [`docs/doctrine/vanguard_doctrine_vol3_means.html`](../../../doctrine/vanguard_doctrine_vol3_means.html) §07 |

**本書（v2）の Gate 2 staging は v2 定義のまま維持**。v3 採用は O2 合議後の別 GO とする。v2 コードは O1 着手まで変更しない。

---

## 改訂履歴

| 日付       | 内容                                                                              |
| ---------- | --------------------------------------------------------------------------------- |
| 2026-05-30 | v1 起票                                                                           |
| 2026-05-30 | **v2: design v2 同期。カバー切離・3 PR 構成**                                     |
| 2026-06-03 | §12 — v3 Phase O0 後継計画への参照（Vol.III §07 積極/勝負分離）                   |
| 2026-05-30 | **v2.1: §0.2, D1–D12, Phase 1a–1c 詳細, §4.1 BT 修正, §5–11, AC-08–13**           |
| 2026-05-30 | **Phase 2 OOF 合議: D13–D16（O1/O3 確定、保守 profit=0、gate-aware selector）**   |
| 2026-05-30 | **Phase 2b 再 BT 完了 — Gate 2 保留（§6.1 3/6、DD 許容超）**                      |
| 2026-05-30 | **Phase 2c チューニング + Frontend ツールチップ + Gate 2 条件付き GO（staging）** |
