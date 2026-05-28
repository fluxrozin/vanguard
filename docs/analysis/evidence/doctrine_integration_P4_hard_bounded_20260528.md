# Doctrine Integration P4 — Hard（α=0.20）層 B — 2026-05-28

## 概要

Gate 4 条件 #1（P4 Hard α=0.20）の **層 B** 証跡である。Firm bounded（α=0.10）を基準に、Hard bounded Optuna **50 trials 完走**の best を w10–w13 で portfolio-audit-only 比較した。

**本番 `best_portfolio_config.toml` への置換は禁止**（Layer B only）。Gate 4 正式判定は層 A forward 待ち。

## Optuna（50 trials 完走）

| 項目     | 値                                                                                                                                                      |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コマンド | `--doctrine-alpha-stage hard --enforce-doctrine-bounds-sampling --trials 50`（初回 `--jobs 4` で 36 完走 → FAIL trial 整理後 **`--jobs 1` で残り 14**） |
| 出力     | `artifacts/portfolio_opt/hard_20260528/best_portfolio_config.toml`                                                                                      |
| study DB | `artifacts/portfolio_opt/hard_20260528/optuna_study.db` — **COMPLETE 50**                                                                               |
| OOF best | trial **36**・objective **≈1.056**（50 件中。初回 36 件のみの best は trial **1** ≈0.389）                                                              |
| ログ     | `logs/p4_hard_optuna_20260528.log`                                                                                                                      |
| コード   | `portfolio_optimizer._to_toml_value` で `None` を TOML 安全化（`decision_model_path` は出力から除外）                                                   |

### Hard best（trial 36）の DOCTRINE_BOUNDS（抜粋）

| 制約               | 閾値 | 値       | 判定 |
| ------------------ | ---- | -------- | ---- |
| w_quinella ≥       | 0.10 | 0.229    | OK   |
| w_trio ≥           | 0.10 | 0.386    | OK   |
| w_show ≥           | 0.05 | 0.199    | OK   |
| w_exacta ≤         | 0.30 | 0.110    | OK   |
| w_trifecta ≤       | 0.30 | 0.255    | OK   |
| w_frame_quinella ≤ | 0.20 | 0.104    | OK   |
| doctrine_alpha     | —    | **0.20** | Hard |

## 層 B Shadow replay（w10–w13）— 50 trial best 正本

| 項目           | 値                                                                                            |
| -------------- | --------------------------------------------------------------------------------------------- |
| スクリプト     | `scripts/run_p4_firm_shadow_replay.py`                                                        |
| 基準（soft側） | `artifacts/portfolio_opt/firm_bounded_20260527/best_portfolio_config.toml`（α=0.10）          |
| 候補（firm側） | `artifacts/portfolio_opt/hard_20260528/best_portfolio_config.toml`（α=0.20・trial 36）        |
| JSON（正本）   | `artifacts/portfolio_sim_shadow/p4_hard_bounded_20260528/p4_firm_shadow_20260528_hard50.json` |
| replay status  | **PASS**（週次 audit 4/4）                                                                    |
| gate10_pass    | **false**（ROI・DD とも Firm bounded より悪化）                                               |

### 集計（mid4）

| 指標        | Firm bounded | Hard trial 36 (50t best) | 判定     |
| ----------- | ------------ | ------------------------ | -------- |
| mean ROI    | 1.273        | **0.487**                | ❌ 悪化  |
| worst maxDD | -10099       | **-20900**               | ❌ 悪化  |
| n_bets 合計 | 683          | 265                      | 券数減少 |

### 参考（36 trial 時点の暫定 best = trial 1）

中断復旧前に trial **1** で層 B replay した結果は `p4_firm_shadow_20260528_hard.json`（gate10_pass **true**・mean ROI **1.73**）。**50 trial 完走後の study best（trial 36）は OOF では最良だが mid4 では Firm を下回る** — 合議では OOF 採用と replay 採用の乖離を明示すること。

## 最適化手法レビュー（2026-05-28）

Optuna 50t 完走後の gate10 未達は、主に **OOF 窓（2023–2025）と層 B 窓（2026w10–w13）の分布不一致** と **`study.best` が OOF のみで gate10 非連動** によるものである。運用中断（`UpdateFinishedTrialError`）は再現性の問題であり、mid4 劣化の本質ではない。

詳細・改善バックログ（P4-OPT-1〜4）: [portfolio opt methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)

## Gate 4 #1 向け判定（層 B）

| 条件                    | 状態                                                                         |
| ----------------------- | ---------------------------------------------------------------------------- |
| Optuna 50 trials 完走   | **PASS**                                                                     |
| 層 B replay 完走        | **PASS**                                                                     |
| ROI 非悪化（mid4）      | **未達**（1.27 → 0.49）— 50t best 正本                                       |
| DD 改善                 | **未達**（-10k → -21k）                                                      |
| gate10（ROI or DD改善） | **未達**                                                                     |
| 合議方向                | **Firm bounded 維持**（Hard α=0.20 本番採用は層 B 根拠不足。思想改訂は別途） |
| Prod GO                 | **禁止**                                                                     |

## 参照

- [P4 firm bounded](./doctrine_integration_P4_firm_bounded_20260527.md)
- [portfolio opt methodology](./doctrine_integration_P4_portfolio_opt_methodology_20260528.md)
- [gate4 formal prep](./doctrine_integration_gate4_formal_prep_20260527.md)
- [short slot 20260528](./doctrine_integration_short_slot_batch_20260528.md)
