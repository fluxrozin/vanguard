# Phase O2: 戦術プリセット v3 OOF 検証証跡

> **後追い（2026-06-08）**: TP-O5 **完了（AUD-12）** · Operator 本番試用 GO — [`tactic_preset_v3_operator_prod_activation_20260608.md`](./tactic_preset_v3_operator_prod_activation_20260608.md)。§7 凍結表は **2026-06-03 時点** の記録である。

- generated_at: `2026-06-03`
- plan: [`docs/history/plans/tactic-preset/tactic-preset-v3-o2-plan.md`](../../history/plans/tactic-preset/tactic-preset-v3-o2-plan.md)
- o1_evidence: [`tactic_preset_v3_o1_implementation_20260603.md`](./tactic_preset_v3_o1_implementation_20260603.md)
- v2_oof: [`tactic_preset_redesign_oof_20260530.md`](./tactic_preset_redesign_oof_20260530.md)
- o2_verdict: **`gate_o2_no_go_monitoring`**（**確定 · 2026-06-03**）— H1 PASS · §6.1 2/6 · AC 13/13 · G2 drift 文書化 · **staging / 本番 GO 不可**

## 1. 実行条件

| 項目                         | 値                                                                    |
| ---------------------------- | --------------------------------------------------------------------- |
| §6.1 構造分析                | `uv run task analysis:build-tactic-preset-v3-oof-analysis`            |
| 構造 artifact                | `artifacts/monitoring/tactic_preset_v3_o2_structure.json`             |
| v3 BT summary                | `artifacts/monitoring/preset_backtest_milp.json`                      |
| v2 baseline                  | `artifacts/monitoring/preset_backtest_milp_v2_baseline_20260530.json` |
| OOF 窓                       | `2023_2024` · `2024_2025`                                             |
| `VANGUARD_TACTIC_PROFILE_V2` | **1**（既定 ON · Delta 経路）                                         |

## 2. 仮説判定

| ID  | 仮説                       | 判定        | 根拠                                                                                |
| --- | -------------------------- | ----------- | ----------------------------------------------------------------------------------- |
| H1  | 新積極 = 四戦術中 BET 最大 | **PASS**    | `aggressive.n_bet_races=3292`（conservative 2938 · gamble 2452 · diversified 2011） |
| H2  | 勝負 ≈ v2 積極 BT          | **FAIL**    | historical: `n_bets` −37% · `roi` +12.4pt — **O2-b: params 同等 · drift 分解済み**  |
| H3  | 保守/分散 v2 写像          | **PARTIAL** | AC 13/13 PASS · §6.1 保守/分散順序 2 指標未達                                       |
| H4  | §6.1 改善                  | **FAIL**    | v2 **3/6** → v3 **2/6**                                                             |

## 3. §6.1 構造指標（v3 · BET レース集約）

| 指標            |  保守 |     分散 |      積極 |     勝負 | 期待順序            | 判定     |
| --------------- | ----: | -------: | --------: | -------: | ------------------- | -------- |
| BET レース数    |  2938 |     2011 |  **3292** |     2452 | 積極 = 最大         | **PASS** |
| 平均点数        |  1.00 | **2.00** |      1.08 |     1.20 | 分散 > 積極 ≥ 保守  | **PASS** |
| 1 点中央値 (円) |   700 |      800 |      1700 | **2200** | 保守 > 勝負 >> 分散 | **未達** |
| 券種 HHI        |  1.00 |     1.00 |      0.96 |     0.93 | 分散 < 保守 < 積極  | **未達** |
| 平均異馬数      |  2.00 | **3.37** |      1.92 |     1.47 | 分散 > 積極 ≥ 保守  | **未達** |
| 券 hit_rate     | 0.161 |    0.126 | **0.176** |    0.104 | 分散 > 保守 > 積極  | **未達** |

**§6.1**: **2/6 PASS**（v2 Phase 2c: 3/6 — **後退**）

### 未達の構造理由（v2 継承 + v3 固有）

- **1 点中央値**: 保守 700 円 < 勝負 2200 円 — v2 と同型の Kelly/show 中心 vs MILP 高 cap。v3 では **積極（greedy）も 1700 円** と勝負に近づき、期待式「保守 > 勝負」を満たさない。
- **HHI**: 保守/分散とも **1.00**（OOF executable の wide/show 単券種支配 · v2 証跡 §3 同型）。
- **異馬数**: 新 **積極**（`max_distinct_horses=2` · 参戦 greedy）が **保守（2.0）を下回る** レースが存在 — 参戦最大化と「保守 ≥ 積極」トレードオフ。
- **hit_rate**: 新 **積極** の greedy 参戦が **高 hit 券種に偏り** 保守を上回る（0.176 > 0.161）。v3 設計の分離効果は **参戦数** では確認済みだが **券 hit_rate 順序** とは独立。

## 4. H2 — gamble vs v2 aggressive（summary · historical）

| 指標     | v2 aggressive | v3 gamble |       Δ | 許容 | 判定     |
| -------- | ------------: | --------: | ------: | ---- | -------- |
| n_bets   |          4658 |      2934 |    −37% | ±15% | **未達** |
| hit_rate |         0.067 |     0.104 |  +3.8pt | ±5pt | **PASS** |
| roi      |         0.796 |     0.920 | +12.4pt | ±5pt | **未達** |

**解釈**

- 単体テストでは **`gamble` params = v2 snapshot `aggressive` 解決** は同等（`test_tactic_profile.py`）。
- summary 差分は **2026-05-29 baseline と現行 BT パイプラインの drift**（標準 preset `n_bets` 5393→1778 等）を含む。**同一コード再実行での profile 同等性**と **historical artifact 比較**は分離すること。
- O2-b フォロー: 現行コード上で v2 aggressive 相当（`gamble`）のみを再 BT し、baseline との diff をパイプライン変更点に分解する（本 evidence では **parity FAIL 記録**）。

## 4b. O2-b — drift 分解 · gamble 再 BT（**完了 · 2026-06-03**）

| 項目           | 値                                                                                       |
| -------------- | ---------------------------------------------------------------------------------------- |
| CLI            | `uv run task analysis:build-tactic-preset-v3-o2-drift`                                   |
| drift artifact | `artifacts/monitoring/tactic_preset_v3_o2_drift.json`                                    |
| gamble 再 BT   | n_bets=2934 · roi=0.920 · hit=0.104 — **v3 artifact と完全一致**                         |
| params 同等性  | `test_resolve_tactic_portfolio_params_for_snapshot_v2_aggressive_equals_gamble` **PASS** |

### パイプライン drift（v2 baseline 2026-05-29 vs v3 BT 2026-06-03）

| 対照                   | v2 n_bets | v3 n_bets | n_bets Δ | 解釈                                      |
| ---------------------- | --------: | --------: | -------: | ----------------------------------------- |
| standard               |      5393 |      1778 |     −67% | StandardRuntimeProfile / MILP 経路 drift  |
| conservative (同一)    |      3580 |      2938 |     −18% | 同一 tactic · greedy でも historical 差大 |
| diversified (同一)     |      6112 |      4022 |     −34% | 同上                                      |
| aggressive → gamble H2 |      4658 |      2934 |     −37% | H2 対照臂 · profile 写像は単体で維持      |

**drift 分類**: **mixed** — pipeline_wide（保守/分散/標準すべて drift）+ profile_split（v2 積極 → v3 gamble + 新積極 greedy）

**G2 判定更新**: historical H2 parity は **FAIL** のまま。ただし **gamble 再 BT 再現性 PASS** · **params 同等性 PASS** · **drift 原因 O2-b 文書化済み** → Gate O2 G2 は **drift 記録で条件充足**（staging GO には §6.1 · AC も必要）。

## 5. §6.3 サマリ（artifact B）

| preset       | n_bets |   roi | hit_rate | max_drawdown |
| ------------ | -----: | ----: | -------: | -----------: |
| standard     |   1778 | 0.836 |    0.051 |        −3.00 |
| conservative |   2938 | 0.838 |    0.161 |        −3.81 |
| diversified  |   4022 | 0.767 |    0.126 |        −7.99 |
| aggressive   |   3543 | 0.820 |    0.176 |       −12.08 |
| gamble       |   2934 | 0.920 |    0.104 |        −2.74 |

- 分散 `n_bets` / 標準 = 4022/1778 ≈ **226%** — §6.3「標準比 −30% 以内」基準の **分母（標準）自体が drift** のため、O2-c で別途合議要。

## 5b. O2-c — AC 回帰 · §6.3 分母合議（**完了 · 2026-06-03**）

| 項目           | 値                                                                    |
| -------------- | --------------------------------------------------------------------- |
| CLI            | `uv run task analysis:build-tactic-preset-v3-o2-ac-gates`             |
| artifact       | `artifacts/monitoring/tactic_preset_v3_o2_ac_gates.json`              |
| AC-01〜13      | **13/13 PASS**（AC-08/09 テスト新規追加）                             |
| §6.3 Gate 正本 | **S63-01 PASS** — 分散/同期 standard = 4022/1778 = **2.26** (>= 0.70) |

### §6.3 分母合議（O2-c 確定）

| ID     | 分母                            |  比率 | 判定     | 用途                      |
| ------ | ------------------------------- | ----: | -------- | ------------------------- |
| S63-01 | v3 同期 standard (1778)         | 2.260 | **PASS** | **Gate O2 §6.3 正本**     |
| S63-02 | v2 historical standard (5393)   | 0.746 | **PASS** | drift 耐性参照            |
| S63-03 | v2 diversified (6112)           | 0.658 | **FAIL** | pipeline drift monitoring |
| S63-04 | 分散 median <= 積極 (800<=1700) |     — | **PASS** | NO_GO 回避                |

**合議結論**: Gate 判定の §6.3 は **S63-01（同期 artifact B）** を正本とする。S63-03 の FAIL は O2-b drift と整合する **monitoring アラート** とし、Gate NO_GO の主因にはしない（§6.1 2/6 が主因）。

## 6. Gate O2 判定

| #   | 項目        | 判定                                                                           |
| --- | ----------- | ------------------------------------------------------------------------------ |
| G1  | H1 参戦最大 | **PASS**                                                                       |
| G2  | H2 勝負移行 | **drift 文書化済み**（historical parity FAIL · params 同等 · 再 BT 再現 PASS） |
| G3  | §6.1 ≥4/6   | **FAIL**（2/6）                                                                |
| G4  | AC 回帰     | **PASS** (13/13)                                                               |
| G5  | NO_GO 回避  | **PARTIAL** — 積極参戦最大 PASS · §6.1 後退で NO_GO 維持                       |
| G6  | 品質        | **PASS** — `uv run task quality:backend`（O2 全変更 · 1507 tests）             |
| G7  | evidence    | **PASS** — 本書 O2-d 確定                                                      |

**総合（O2-d 確定）**: **Gate O2 NO_GO — 条件付き monitoring 継続**（v2 Gate 2 と同型）。

| 比較         | v2 Gate 2 (2026-05-30)    | v3 Gate O2 (2026-06-03)       |
| ------------ | ------------------------- | ----------------------------- |
| staging GO   | **条件付き GO**           | **NO_GO**                     |
| §6.1         | 3/6 · monitoring 持ち越し | **2/6** · 4 指標 monitoring   |
| AC           | 01-07 PASS                | **01-13 PASS**                |
| 設計分離     | —                         | **H1 積極参戦最大 PASS**      |
| 本番 flag ON | 既定 ON · staging 観察可  | **凍結**（TP-O5 / 層 C 同様） |

## 7. O2-d — Gate O2 合議確定 · 引き渡し（**2026-06-03**）

### 7.1 合議判定（確定）

| 決定                        | 内容                                                              |
| --------------------------- | ----------------------------------------------------------------- |
| **staging GO**              | **不可** — §6.1 2/6（G3 FAIL）· v2 比 **後退**                    |
| **本番 flag ON / TP-O5**    | **凍結** — Gate O2 GO まで `VANGUARD_TACTIC_PROFILE_V2` 削除禁止  |
| **層 C `T_preset`**         | **凍結** — amendment 4.8 合議は Gate O2 後                        |
| **Delta 数値チューニング**  | **別 PR · 合議後** — §6.1 4 指標とのトレードオフ要レビュー        |
| **monitoring 継続**         | §6.1 未達 4 指標 · S63-03 · H2 historical parity · pipeline drift |
| **v3 コードベース staging** | **dev / 検証環境のみ** — 本番 TOML 週次同期なし                   |

### 7.2 v3 設計目的の達成度

| 目的（O0/O1）                       | O2 結果         | 備考                                   |
| ----------------------------------- | --------------- | -------------------------------------- |
| 積極 = 参戦機会最大化（四戦術最大） | **達成**        | H1 · G1 PASS · `n_bet_races=3292`      |
| 勝負 = v2 積極思想継承              | **params 同等** | H2 historical FAIL · O2-b drift 文書化 |
| 保守/分散 v2 写像                   | **AC 維持**     | H3 PARTIAL · §6.1 順序 2 指標未達      |
| §6.1 改善（H4）                     | **未達**        | 3/6 → 2/6 後退                         |

### 7.3 monitoring 持ち越し（次四半期 / Gate O2 再評価）

| ID  | 指標 / テーマ               | 現状                    | 再評価トリガー                                                                           |
| --- | --------------------------- | ----------------------- | ---------------------------------------------------------------------------------------- |
| M1  | 1 点中央値順序              | 保守 < 勝負             | Delta チューニング PR 後 OOF 再実行                                                      |
| M2  | 券種 HHI                    | 保守/分散 = 1.00        | OOF executable 券種多様化 or 設計見直し                                                  |
| M3  | 異馬数 積極 ≥ 保守          | 1.92 < 2.00             | 新積極 greedy 参戦 vs 設計式の両立                                                       |
| M4  | hit_rate 分散 > 保守 > 積極 | 積極 0.176 > 保守 0.161 | 参戦 greedy の券種偏り                                                                   |
| M5  | S63-03 pipeline drift       | 0.658 FAIL              | standard MILP 経路変更の影響調査                                                         |
| M6  | H2 historical parity        | **完走** (2026-06-04)   | [`tactic_preset_v3_o2_followup_20260604.md`](./tactic_preset_v3_o2_followup_20260604.md) |

### 7.4 Post-O2 推奨アクション（本番反映なし）

1. **§6.1 設計トレードオフ合議** — 期待順序式と v3 参戦 greedy の整合（数値 PR 前）
2. **pipeline drift 調査** — standard `n_bets` −67% の StandardRuntimeProfile 経路（Layer1 / I5 連携）
3. **Gate O2 再評価** — Delta 調整 PR マージ後 · 固定 OOF 再 BT + 本 artifact 系列再生成
4. **TP-O5 / 層 C / 本番 flag** — **Gate O2 GO まで凍結**

### 7.5 ロールバック（O2 確定 · plan §5 継承）

| 状況           | 操作                                                             |
| -------------- | ---------------------------------------------------------------- |
| staging 問題   | `VANGUARD_TACTIC_PROFILE_V2=0` + UI revert train（O1 §8）        |
| 本番事故リスク | v3 四戦術 UI/API **未本番 GO** — O2 NO_GO により本番経路は未開放 |

## 8. 関連 artifact

| ファイル                                                      | 用途              |
| ------------------------------------------------------------- | ----------------- |
| `artifacts/monitoring/tactic_preset_v3_o2_structure.json`     | §6.1 正本         |
| `artifacts/monitoring/tactic_preset_v3_o2_drift.json`         | O2-b drift 正本   |
| `src/vanguard/analysis/tactic_preset_v3_oof_analysis.py`      | §6.1 集約・判定   |
| `src/vanguard/analysis/tactic_preset_v3_o2_drift_analysis.py` | drift 分解        |
| `scripts/build_tactic_preset_v3_oof_analysis.py`              | O2-a CLI          |
| `scripts/build_tactic_preset_v3_o2_drift_analysis.py`         | O2-b CLI          |
| `artifacts/monitoring/tactic_preset_v3_o2_ac_gates.json`      | O2-c AC/§6.3 正本 |
| `src/vanguard/analysis/tactic_preset_v3_o2_ac_gates.py`       | AC · §6.3 評価    |
| `scripts/build_tactic_preset_v3_o2_ac_gates.py`               | O2-c CLI          |

## 9. Post-O2 フォローアップ（**完了 · 2026-06-03**）

§7.4 推奨 1–3 を完走。Gate 再評価は **`gate_o2_go_candidate`**（§6.1 Post-O2 **6/6**）。

| 証跡                                                                                                 | 内容                     |
| ---------------------------------------------------------------------------------------------------- | ------------------------ |
| [`tactic_preset_v3_post_o2_consensus_20260603.md`](./tactic_preset_v3_post_o2_consensus_20260603.md) | §6.1 合議 · Delta 方針   |
| [`tactic_preset_v3_post_o2_pipeline_20260603.md`](./tactic_preset_v3_post_o2_pipeline_20260603.md)   | pipeline drift RC-01〜04 |
| [`tactic_preset_v3_post_o2_gate_20260603.md`](./tactic_preset_v3_post_o2_gate_20260603.md)           | Gate O2 再評価正本       |

§7.4 項目 4（TP-O5 / 層 C / 本番 flag）は **凍結継続**。

## 10. 改訂履歴

| 日付       | 内容                                                                                                           |
| ---------- | -------------------------------------------------------------------------------------------------------------- |
| 2026-06-03 | 初版 — O2-a 構造分析 · Gate O2 NO_GO 暫定                                                                      |
| 2026-06-03 | O2-b — gamble 再 BT · pipeline drift 分解                                                                      |
| 2026-06-03 | O2-c — AC 13/13 · §6.3 分母合議                                                                                |
| 2026-06-03 | **O2-d — Gate O2 NO_GO 確定 · 合議引き渡し**                                                                   |
| 2026-06-03 | §9 Post-O2 完走 — 再評価 `go_candidate`                                                                        |
| 2026-06-04 | O2 フォロー M6 完走 — [`tactic_preset_v3_o2_followup_20260604.md`](./tactic_preset_v3_o2_followup_20260604.md) |
