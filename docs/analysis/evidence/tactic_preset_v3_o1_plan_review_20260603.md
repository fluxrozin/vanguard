# Phase O1: 戦術プリセット v3 実装計画レビュー

- reviewed_at: `2026-06-03`
- plan: [`docs/history/plans/tactic-preset/tactic-preset-v3-o1-plan.md`](../../history/plans/tactic-preset/tactic-preset-v3-o1-plan.md)
- o0_evidence: [`tactic_preset_v3_o0_consensus_20260603.md`](./tactic_preset_v3_o0_consensus_20260603.md)
- o1_verdict: **`plan_review_pass_implementation_ready`**
- implementation: `not_started`

## 1. レビュー総合

| 項目                 | 判定              | 備考                                                  |
| -------------------- | ----------------- | ----------------------------------------------------- |
| O0 合議 8/8 との整合 | **PASS**          | 四戦術 · Standard+Delta · selector 同梱 · PLAY 非表示 |
| PR 系列・依存順      | **PASS**          | O1-a→b→c + d 同 train · preset 単独禁止を維持         |
| Gate O1（10 項目）   | **PASS**          | O2 着手条件として妥当                                 |
| コードギャップ記述   | **PASS**          | `long_horizon` 固定 · v2 3 キー selector を正確に指摘 |
| タッチポイント網羅   | **条件付き PASS** | 下記 §3 の追補を計画に反映済み                        |
| 後方互換             | **条件付き PASS** | `resolve_legacy_pro_race_tactic` を O1-b 必須化       |
| BT / dashboard       | **条件付き PASS** | `BACKTEST_PRESET_KEYS` 5 束化 · Approach A も同期     |

**結論**: 計画レビュー **PASS** — **O1 実装着手可**（設計変更なし · O0 再合議不要）。

## 2. 計画レビューチェックリスト

| #   | 確認項目                                    | 判定     | レビューコメント                          |
| --- | ------------------------------------------- | -------- | ----------------------------------------- |
| R1  | O0 §4.3 後方互換が O1 に落ちている          | **PASS** | §4 O1-b · Gate G5                         |
| R2  | selector 同梱が PR 分割で抜けない           | **PASS** | PR3+PR4 同 train · §2 原則                |
| R3  | `aggressive` breaking change の UI/API 同時 | **PASS** | PR4 · Gate G5                             |
| R4  | 新 `aggressive` ≠ v2 数値                   | **PASS** | Gate G3 · O1-b 方針値表                   |
| R5  | `max_participation` 追加                    | **PASS** | O1-b · `tactic_race_selector.py`          |
| R6  | 標準経路（null）退行なし                    | **PASS** | §7 リスク · Gate O1-a                     |
| R7  | v31 / D6 スコープ外                         | **PASS** | Gate G8                                   |
| R8  | flag 本番 ON なし                           | **PASS** | Gate G9                                   |
| R9  | R#19 docs-sync が O1 に含まれる             | **PASS** | O1-e §4.3                                 |
| R10 | O2 引き渡し物                               | **PASS** | O1-e §4.4                                 |
| R11 | レガシー snapshot 解決の実装箇所            | **追補** | §3.1 — `resolve_legacy_pro_race_tactic`   |
| R12 | 二重 preset 経路の整理                      | **追補** | §3.2 — `build_single_race_option_presets` |
| R13 | BT キー 5 束（標準+4 戦術）                 | **追補** | §3.3 — `BACKTEST_PRESET_KEYS`             |
| R14 | 研究スクリプト 3 キー hardcode              | **追補** | §3.4 — `standard_v3_*` 等                 |
| R15 | smoke 参戦順の定義                          | **追補** | 積極 = 四戦術中 BET 最大 · 勝負は対象外   |

## 3. レビュー追補（計画改訂反映）

### 3.1 レガシー snapshot 解決（O1-b 必須）

O0 §4.3: 保存 `pro_race_tactic=aggressive`（v2 時代）→ **表示は勝負 · 実行解決は `gamble`**。

| 層       | 実装                                                                                          |
| -------- | --------------------------------------------------------------------------------------------- |
| Backend  | `resolve_legacy_pro_race_tactic(raw, *, context)` — v2 snapshot / 未マイグレーション JSON     |
| Frontend | `normalizeProRaceTacticForUi` — legacy `aggressive` → UI `gamble` + ラベル「勝負（旧:積極）」 |
| 監査     | structlog に `resolved_tactic` · `legacy_aggressive_remapped=true`                            |

**再予測**: ユーザーが明示選択するまで legacy 値は **`gamble` に解決**（O0 合意どおり v3 キーに従う）。

### 3.2 二重 preset 経路（O1-d/e）

flag ON 時、実行正本は **`tactic_profile.py`（Delta）** のみとする。

| 経路                               | O1 対応                                                                                                                                        |
| ---------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| `build_single_race_option_presets` | v3 では **参考表示用** — `get_pro_race_tactic_budget_caps` に **`gamble` cap 追加** · legacy blend `aggressive` は v2 flag OFF 専用と doc 明記 |
| `get_pro_race_tactic_budget_caps`  | 4 戦術キー loop · Delta `budget_ratio` 由来                                                                                                    |

テスト: `test_get_pro_race_tactic_budget_caps_v2` を v3 4 キーに拡張。

### 3.3 BT dashboard 5 束

| ファイル                                        | 変更                                                                                 |
| ----------------------------------------------- | ------------------------------------------------------------------------------------ |
| `performance_dashboard_preset_backtest.py`      | `BACKTEST_PRESET_KEYS` に **`gamble`（勝負）** 追加 · `aggressive` ラベル = **積極** |
| `DASHBOARD_PRESET_TO_TACTIC`                    | `gamble` → `"gamble"` キー追加                                                       |
| `performance_dashboard_preset_backtest_milp.py` | 上記に追随 · 4 戦術 selector 写像                                                    |

O1 smoke artifact の `note` に `preset_keys=5`（standard + 4 戦術）を記録。

### 3.4 研究スクリプト hardcode

以下は v2 3 キー tuple を使用 — O1-c で **`gamble` 追加** または v3 実行パスへ統一:

- `standard_v3_ablation.py`
- `standard_v3_audit_collect.py`
- `preset_experiment_pipeline.py`

**Non-goal**: v31 preset 研究レーンの数値探索は触らない（キー列挙の追随のみ）。

### 3.5 smoke 参戦順（O1-e 期待値の明確化）

| 指標         | O1 期待                                                                                              |
| ------------ | ---------------------------------------------------------------------------------------------------- |
| BET レース数 | **`aggressive`（積極）= 四戦術中最大** · `conservative` 最小 · `gamble` は EV 選別のため最大保証なし |
| n_bets       | 各 preset > 0                                                                                        |
| selector     | 積極/保守/分散=greedy · 勝負=milp                                                                    |

## 4. 着手条件（更新）

- [x] O0 合議 8/8 PASS
- [x] O1 計画レビュー（本 evidence）
- [x] PR 系列確定 — **O1-PR1→PR5 単一 train · 順次マージ**
- [ ] O1-a 実装開始

## 5. 禁止（継続 · レビュー確認）

- preset 単独 staging
- O0 設計変更（必要時は O0 再合議）
- v31 E5 / D6 · 不変 4 要素 Delta 化
- O1 段階の本番 flag ON

## 6. 次アクション

1. **O1-PR1**（O1-a）: `extract_standard_surface` / `TacticDelta` / `apply_tactic_delta`
2. 品質サイクル: 各 PR マージ前に `uv run task quality:backend`（Frontend は PR4 以降）
