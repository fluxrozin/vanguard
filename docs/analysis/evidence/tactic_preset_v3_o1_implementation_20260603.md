# Phase O1: 戦術プリセット v3 実装証跡

- generated_at: `2026-06-03`
- commit: `5f8427d`（O1-e 作業時点 · 未コミット変更含む）
- plan: [`docs/history/plans/tactic-preset/tactic-preset-v3-o1-plan.md`](../../history/plans/tactic-preset/tactic-preset-v3-o1-plan.md)
- design: [`docs/history/plans/tactic-preset/tactic-preset-v3-design.md`](../../history/plans/tactic-preset/tactic-preset-v3-design.md)
- o0_consensus: [`tactic_preset_v3_o0_consensus_20260603.md`](./tactic_preset_v3_o0_consensus_20260603.md)
- o1_verdict: **`gate_o1_pass`** — O2 OOF 着手可 · 本番反映は不可

## 1. O1 フェーズ完了サマリ

| Phase | 内容                                                              | 判定     |
| ----- | ----------------------------------------------------------------- | -------- |
| O1-a  | `extract_standard_surface` · `TacticDelta` · `apply_tactic_delta` | **完了** |
| O1-b  | `gamble` リネーム · 新 `aggressive` · `max_participation`         | **完了** |
| O1-c  | selector 配線 · BT 4 キー · `single_race_opt` 矯正                | **完了** |
| O1-d  | UI 5 択 · OpenAPI · `tactic_profile_version`                      | **完了** |
| O1-e  | 品質 · smoke BT · docs 同期 · O2 引き渡し                         | **完了** |

## 2. Gate O1 判定

| #   | 項目          | 判定     | 根拠                                                                                                                         |
| --- | ------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------- |
| G1  | Delta 解決    | **PASS** | 4 戦術すべて `apply_tactic_delta` 経由 · 標準は Delta なし                                                                   |
| G2  | gamble 移行   | **PASS** | v2 `_AGGRESSIVE` = v3 `_GAMBLE`（単体テスト同等）                                                                            |
| G3  | 新 aggressive | **PASS** | `max_participation` · greedy · smoke `n_races` 四戦術中最大（3292）                                                          |
| G4  | selector 同梱 | **PASS** | PRO 戦術 → `single_race_opt` + `select_tactic_race_tickets` × 4                                                              |
| G5  | UI/API 同時   | **PASS** | 5 表示 · OpenAPI · types 同期 · legacy 表示互換                                                                              |
| G6  | PLAY          | **PASS** | `gamble` 非表示（`getProRaceTacticUiChoices({ sessionMode: "play" })`）                                                      |
| G7  | 品質          | **PASS** | O1 関連 pytest 44 件 · `quality:frontend` · docs lint/format。フル `quality` は HTML 整形（doctrine HTML · O1 非変更）で失敗 |
| G8  | 禁止遵守      | **PASS** | v31 E5/D6 未着手 · 不変 4 要素 Delta 未触                                                                                    |
| G9  | flag          | **PASS** | 本番 ON 操作なし · TP-O5 未実施                                                                                              |
| G10 | evidence      | **PASS** | 本書 · smoke artifact 記録                                                                                                   |

**Non-goal（O1 未達 — O2 へ）**: §6.1 6/6 PASS · 本番 staging GO · `VANGUARD_TACTIC_PROFILE_V2` 削除

## 3. O1 smoke BT（構造確認）

**実行**:

```bash
uv run task analysis:build-preset-backtest-milp
```

| 項目                | 値                                                                    |
| ------------------- | --------------------------------------------------------------------- |
| v3 artifact         | `artifacts/monitoring/preset_backtest_milp.json`                      |
| v2 baseline（退避） | `artifacts/monitoring/preset_backtest_milp_v2_baseline_20260530.json` |
| generated_at        | `2026-06-03T12:36:10+00:00`                                           |
| selector_per_tactic | `true`                                                                |

### 3.1 selector 写像

| preset       | selector | O1 期待 | 判定     |
| ------------ | -------- | ------- | -------- |
| conservative | greedy   | greedy  | **PASS** |
| diversified  | greedy   | greedy  | **PASS** |
| aggressive   | greedy   | greedy  | **PASS** |
| gamble       | milp     | milp    | **PASS** |

### 3.2 参戦数（`n_races` · 四戦術のみ）

| preset       |  n_races | n_bets |
| ------------ | -------: | -----: |
| conservative |     2938 |   2938 |
| diversified  |     2011 |   4022 |
| aggressive   | **3292** |   3543 |
| gamble       |     2452 |   2934 |

- **積極 = 四戦術中 `n_races` 最大**: **PASS**（3292）
- **各 preset `n_bets` > 0**: **PASS**
- 参考: `conservative` が四戦術中最小ではない（`diversified` 2011）— O1 構造 smoke では H1 の主判定のみ。§6.1 全順序は **O2**

### 3.3 v2 baseline との差分（参考）

v2 baseline（2026-05-29）は 3 戦術 + `aggressive=milp`。v3 は 4 キー + `aggressive=greedy` · `gamble=milp`。

## 4. docs 同期（R#19 · O1-e）

| 文書                                        | 更新内容                                              |
| ------------------------------------------- | ----------------------------------------------------- |
| `doctrine-integration-plan.md` §5.17.6.5    | 四戦術 · 積極/勝負分離 · Delta v3 · PLAY × 勝負非表示 |
| `docs/spec/webui-guide.md` §9.4.5           | O1-d 正本化（§9.4.5.2 v3 Delta 行追加）               |
| `docs/spec/api-and-data-contract.md`        | `aggressive` breaking note · `tactic_profile_version` |
| `docs/spec/optimization-design.md` §10.7    | Delta 解決 · v3 selector 契約                         |
| `tactic_preset_v3_o0_consensus_20260603.md` | R#19 docs-sync 完了マーク                             |

## 5. O2 引き渡し

### 5.1 artifact パス

| 臂  | パス                                                                  | 用途                     |
| --- | --------------------------------------------------------------------- | ------------------------ |
| A   | `artifacts/monitoring/preset_backtest_milp_v2_baseline_20260530.json` | v2 対照                  |
| B   | `artifacts/monitoring/preset_backtest_milp.json`                      | v3 smoke / O2 再 BT 正本 |
| C   | O2 tuning 後（未生成）                                                | Gate O2 判定用           |

### 5.2 §6.1 再評価チェックリスト（4 戦術版 · O2）

[`tactic-preset-redesign-design.md`](../../history/plans/tactic-preset/tactic-preset-redesign-design.md) §6.1 を v3 四戦術に読み替える。

| 指標               | v3 期待順序（design §2.1 + redesign §6.1 継承）           |
| ------------------ | --------------------------------------------------------- |
| 平均点数           | 分散 > 積極 ≥ 保守 · **勝負は EV 選別のため順位保証なし** |
| 1 点中央値         | 保守 > 勝負（gamble）>> 分散                              |
| 券種集中度         | 分散 < 保守 < 積極（勝負は MILP 集中可）                  |
| 異馬数             | 分散 > 積極 ≥ 保守                                        |
| 券 hit_rate        | 分散 > 保守 > 積極 · 勝負は低〜中                         |
| **参戦 `n_races`** | **積極 = 四戦術中最大**（O1 smoke PASS）                  |

v2 OOF 未達 3/6 指標は O2 で **gamble（旧 aggressive）** と **新 aggressive** 分離後に再計測する。

### 5.3 Gate O2 NO_GO 条件（継承 + v3 追補）

v2 [`tactic-preset-redesign-design.md`](../../history/plans/tactic-preset/tactic-preset-redesign-design.md) §6.3 NO_GO に加え:

- 新 **積極** が四戦術中 `n_races` 最大でない
- **`gamble` ≠ v2 `aggressive` BT プロファイル**（ROI/hit 差分が O2 許容を超過）
- AC-01〜13 の v3 4 キー回帰失敗

### 5.4 未達 monitoring（v2 継承）

v2 OOF §6.1 **3/6 未達**は O1 では解消しない。O2 で H4（積極分離による改善余地）を検証する。

## 6. O0 §6 チェックリスト更新

| #   | 項目                      | O1 後                                                                                                            |
| --- | ------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| 1   | O1-PR1 実装（Delta 基盤） | **完了**                                                                                                         |
| 2   | OpenAPI + frontend types  | **完了**（O1-d）                                                                                                 |
| 3   | OOF（O2）                 | **完了** — [`tactic_preset_v3_o2_oof_20260603.md`](./tactic_preset_v3_o2_oof_20260603.md) Gate O2 **NO_GO 確定** |

## 7. 実装正本（クイック参照）

| キー           | 意味                | selector | objective         |
| -------------- | ------------------- | -------- | ----------------- |
| `conservative` | 保守                | greedy   | min_drawdown      |
| `diversify`    | 分散                | greedy   | max_hit_frequency |
| `aggressive`   | 積極（v3 新）       | greedy   | max_participation |
| `gamble`       | 勝負（v2 積極改称） | milp     | max_ev            |

- 実行: `StandardRuntimeProfile` + `TacticDelta`（`VANGUARD_TACTIC_PROFILE_V2=1`）
- 新予測: `tactic_profile_version="v3"`
- legacy snapshot `aggressive`: UI「勝負（旧:積極）」· 内部 `gamble` 解決
