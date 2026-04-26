# ゲート A オフライン初回スキャン（2026-04-25）

## 1. 目的

`docs/analysis/evidence/single_race_production_replacement_plan_20260425.md` の**ゲート A**（`mean_expected_profit_sum` > 0 かつ `mean_realized_profit_jpy` > 0）を、**既存** `predictions.csv` 複数本に対し同一条件で試す初回の証跡である。

## 2. 固定条件

| 項目                | 値                                                                                  |
| ------------------- | ----------------------------------------------------------------------------------- |
| ポートフォリオ      | `artifacts/portfolio_opt/best_portfolio_config.toml`                                |
| 選抜                | `greedy`（`--lgbm-weights 1.0`）                                                    |
| API 相当 scaling    | `--cover-pass`、`--single-race-cover-pass-enabled false`                            |
| 決済                | `--with-settlement`、候補ごとに**専用** `export-settlement-payouts-supplement` 出力 |
| 評価 `race_date` 窓 | 2025-03-01 〜 2026-04-12（t6 実データ前提の**保守窓**）                             |

## 3. 候補と結果

`mean_realized_profit_jpy` が**いずれも負**であり、**ゲート A 未達**（採択不可）。

| id                 | predictions.csv（抜粋）                                             | n_races | mean_expected_profit_sum | mean_realized_profit_jpy | 出力 JSON                                                                      |
| ------------------ | ------------------------------------------------------------------- | ------- | ------------------------ | ------------------------ | ------------------------------------------------------------------------------ |
| t67_20260407       | `unified_opt_best_t67_fsd21/20260407-194420/...`                    | 3833    | 1155.25                  | **-441.87**              | `artifacts/backtest/gate_a_scan_20260425/single_race_gate_a_t67_20260407.json` |
| p44_20260421       | `unified_opt_best_t67_fsd21_p44_stage2_c02_.../20260421-102151/...` | 3905    | 1161.02                  | **-441.40**              | `.../single_race_gate_a_p44_20260421.json`                                     |
| p24_20260421       | `unified_opt_p24_stepe_catboost_blend_w098_w13/20260421-103202/...` | 3905    | 1152.31                  | **-432.10**              | `.../single_race_gate_a_p24_20260421.json`                                     |
| 3leg_w098_20260417 | `unified_opt_best_t67_fsd21_3leg_w098_s070/20260417-013247/...`     | 3905    | 1153.42                  | **-432.54**              | `.../single_race_gate_a_3leg_w098_20260417.json`                               |

補助払戻 CSV は `artifacts/backtest/gate_a_scan_20260425/settlement_supplement_<id>.csv` に保存済みである。

## 4. 解釈

- **第1段の予測の違い**（P44 系・P24 ブレンド・3 脚重み）でも、**同じ** `best_portfolio_config.toml` 下では**実損益の符号は揃って負**である。相対的には p24 系の方が**損失の絶対値**は小さい（約 −432 円/レース前後）が、**プラス**には至らない。
- この段階では**本番 `artifacts/models` の入替**は**行わない**（計画のゲート A 未満のため）。

## 5. 追試（同じ p24 窓）: ポートフォリオ厳格化と OR 重み Optuna

**入力固定**: `unified_opt_p24_stepe_catboost_blend_w098_w13/20260421-103202/predictions.csv`、`race_date` 2025-03-01〜2026-04-12、補助払戻 `gate_a_scan_20260425/settlement_supplement_p24_20260421.csv`。

| 内容                                                                                                                      | 結果（要点）                                                                                                                          | 証跡                                                                             |
| ------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| 厳格**v1**（`single_race_gate_a_strict_v1.toml`: ERI+0.05 等）                                                            | ほぼ全レースで券 0 相当 → `settlement_skip_counts: skipped_empty_tickets` 多数。**平均実損益**の**母数不適**（例: 決済 1 レースのみ） | `single_race_p24_portfolio_single_race_gate_a_strict_v1.json`                    |
| 厳格**v2**（+0.10 等、OR=8000）                                                                                           | **全レース** `skipped_empty_tickets`。ゲート A の集計**不能**                                                                         | `..._single_race_gate_a_strict_v2.json`                                          |
| **mild**（`single_race_gate_a_mild_v1.toml`: ERI+0.02、min 期待 400 円 等）                                               | 平均期待は正のまま（**約 436 円/レース**）。`mean_realized` は**決済コホート 541**レース上で**約 −640 円**（**負**のまま）            | `single_race_p24_mild_v1.json`                                                   |
| **Optuna 8 試行** `objective_or_hit_weight` 最大化対象: `realized_profit`（TOML は**本番** `best_portfolio`、上界 15000） | **最良**でも `mean_realized` **約 −420.2 円**（`objective_or_hit_weight` 約 14260）。**重みを動かすだけでは符号反転に至らない**       | `single_race_p24_optuna8_realized_profit.json`（内 `or_hit_optuna_blocks` 参照） |

実験用 TOML は `artifacts/portfolio_opt/single_race_gate_a_*.toml` に置いた。**本番正本の `best_portfolio_config.toml` は**この追試で**上書きしていない**。

## 6. 次の作業（更新）

1. **学習層（第1段）**を主軸にする: **校正版**、損失関数、OOF/ホールドアウトで**払戻**と整合する**確率**を狙う（ポートフォリオ重みの探索だけでは**不十分**と上記追試で示された）。
2. 任意: **`profitability_runner` 新 TOML** ごと `predictions.csv` を出し、**§3 表**手順に戻しゲート A を**再**判定する。
3. **ゲート A-4 ホールドアウト**は、**1–2 を同時満足する候補**が出た**後**に**必須**。

## 7. 追補（2026-04-25）: P44 `p44_stage2_high_n_cell` c01 / c03

`gate_a_next_lanes_runbook_20260425` **優先度 3**に従い、§2 と同一条件で **c01**・**c03** を `profitability_runner` → 補助払戻 → `single_race` まで完走した（証跡の run 名・JSON は runbook **§4**）。**c02** は §3 表の既存行（`p44_20260421`）を正とする。

| id                     | predictions.csv（抜粋）                                     | `race_date` 絞り後 `n_races` | `mean_realized_profit_jpy`（円/レース） | 出力 JSON                                                                                |
| ---------------------- | ----------------------------------------------------------- | ---------------------------- | --------------------------------------- | ---------------------------------------------------------------------------------------- |
| p44_c01_lane3_20260425 | `..._c01_..._gate_a_lane3_c01_20260425/20260425-154357/...` | 3833                         | **約 −466**                             | `artifacts/backtest/gate_a_scan_20260425/single_race_gate_a_p44_c01_lane3_20260425.json` |
| p44_c03_lane3_20260425 | `..._c03_..._gate_a_lane3_c03_20260425/20260425-155437/...` | 3833                         | **約 −421**                             | `artifacts/backtest/gate_a_scan_20260425/single_race_gate_a_p44_c03_lane3_20260425.json` |

**解釈**: いずれも**負**でゲート A 未達。c03 は損の絶対値が §3 の c02（約 −441）より小さいが、**母数 3833** は c02 の **3905** と異なるため、**横並びの厳密比較**には `predictions` の日付カバレッジ差を読むこと。

## 8. 改訂

本スキャンの再実施・追補は、**日付**付きで別表または本節**追記**とする。

## 9. 追補（2026-04-25）: 同窓母数合わせ再評価（`race_date` 2025-03-01〜2026-04-05）

比較母数をそろえるため、既存 `predictions.csv` を再学習せず `single_race` のみ再実行した。対象は `ranking_aux` w0.15 / ROI Proxy `sqrt` / P44 c02 / P44 c03 の 4 本である。実行 JSON は `artifacts/backtest/gate_a_scan_20260425/` 配下の `*_aligned_lte20260405_20260425.json` を正本とする。

| 候補                | `mean_realized_profit_jpy`（円/レース） | 決済 |
| ------------------- | --------------------------------------- | ---- |
| P44 c03             | **約 −420.94**                          | 3833 |
| `ranking_aux` w0.15 | **約 −421.67**                          | 3833 |
| P44 c02             | **約 −441.35**                          | 3833 |
| ROI Proxy `sqrt`    | **約 −529.47**                          | 3832 |

母数合わせ後も実損益は全候補で負であり、ゲート A 未達である。最良は P44 c03 であるが、`w0.15` と実質同等である。

## 10. 追補（2026-04-25）: 上位 2 候補の `objective_or_hit_weight` 最適化

§9 の上位 2 候補（P44 c03 / `ranking_aux` w0.15）に限定し、`single_race` で `objective_or_hit_weight` を再探索した（Optuna 20 trial、`score=realized_profit`、範囲 0〜15000）。出力 JSON は `*_optuna20_realized_20260425.json` を正本とする。

| 候補    | 最良重み    | `mean_realized_profit_jpy`（円/レース） | 補足                     |
| ------- | ----------- | --------------------------------------- | ------------------------ |
| P44 c03 | 871.254...  | **約 −404.06**                          | §9 の約 −420.94 から改善 |
| `w0.15` | 9016.725... | **約 −416.52**                          | §9 の約 −421.67 から改善 |

`w0.15` は 3905 窓（上限 2026-04-12）へ戻した再評価でも、`objective_or_hit_weight=9016.725...` で **約 −414.44** を確認した。改善はあるが、いずれも負でゲート A 未達である。

## 11. 追補（2026-04-26）: P44 c03・`ranking_aux` ブレンド（lane6）

`gate_a_next_lanes_runbook_20260425` **§4.3**に従い、P44 c03 の第 1 段 `ranking_aux` ブレンド 0.05 / 0.10（lane6a / lane6b）の `profitability` 完走後、同窓（`race_date` 2025-03-01〜2026-04-05、決済 **3833**）で `objective_or_hit_weight≈871.25` 固定の `single_race` を実行した。JSON は次を正本とする。

- lane6a: `artifacts/backtest/gate_a_scan_20260425/single_race_lane6a_c03_rankblend_w005_aligned_lte20260405_w871_20260426.json`（`mean_realized` **約 −414.84**、§10 の P44 c03 最良（約 **−404.06**）より**悪化**）
- lane6b: `artifacts/backtest/gate_a_scan_20260425/single_race_lane6b_c03_rankblend_w010_aligned_lte20260405_w871_20260426.json`（`mean_realized` **約 −401.47**、§10 ベストラインより**僅差で改善**）

**解釈**: 0.10 側は**相対的**に §10 の P44 c03 最良重みラインをわずかに上回るが、**いずれも負**でありゲート A は未達である。詳細は runbook **§4.3**。
