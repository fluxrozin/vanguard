# P4-4 単列 ablation — 本番近似（メタ鎖）

## 目的

段階 1 の `profitability_runner` は **win 単券・Stage1 受理ゲート**に限定される。本番に近づけるには、同一 `predictions.csv` を入力に **第2段メタ**まで揃えた比較が有効である。

本手順は **`build_meta_dataset`（ablation TOML で特徴整合）→ `meta_model_runner`（主レーン meta TOML を複製し `input_path` のみ差し替え）** を manifest 列挙分だけ繰り返す。

## 含まないもの（境界）

- **メタ鎖スクリプト単体**では、**8 券種ポートフォリオ**（`portfolio_simulator` / `best_portfolio_config` 相当）および **`run-weekly-pipeline`** 相当の週次補正・`mvp_weekly` 系列は含まない。
- **予測 CSV を入力とする 8 券種プロキシ**は別タスク `analysis:p44-portfolio-from-predictions` と、段階 2 との横断証跡 [`p44_stage2_baseline_portfolio_20260411.md`](p44_stage2_baseline_portfolio_20260411.md) を参照する。

## 相関注意（T4-5）

> **相関注意**: テキスト由来列の間に強い相関がある場合、単列 ablation は**相互作用を過小評価**しうる。段階 2 の結果を優先し、単列結果のみで本番採否しないこと。

## 前提

1. `configs/backtest/generated_p44_sc_ablation/manifest.csv` が存在する（`uv run task analysis:generate-p44-structured-comment-ablation-configs`）。
2. 各 `run_name` について `artifacts/backtest/<run_name>/<timestamp>/predictions.csv` が存在する（`profitability_runner` 済み）。
3. 確定オッズ CSV が存在する（既定: `artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv`）。

## コマンド

```bash
# ドライラン（11 本分の uv コマンド列をログに出すのみ）
uv run task analysis:p44-ablation-meta-chain -- --dry-run

# 本実行（DB 要・長時間）
uv run task analysis:p44-ablation-meta-chain -- --fair-compare
```

`--fair-compare` は `meta_model_runner` に渡し、週次推奨をオフにした横比較向けである（`p45_run_step3_meta_chain.py` と同趣旨）。

## 出力先（既定）

| 種別          | パス                                                    |
| ------------- | ------------------------------------------------------- |
| メタ CSV      | `artifacts/meta_dataset/p44_ablation_from_stage1/*.csv` |
| 生成メタ TOML | `artifacts/p44_ablation_meta_generated/meta_p44_*.toml` |
| メタ Run 成果 | `artifacts/meta_model/p44_sc_ablation_chain/`           |

## 実施記録

| 項目         | 値                                                                                                                                                                                                                                                                                 |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 記録日       | **2026-04-10**（ホストログ。メタ Run タイムスタンプ `20260410-192143` 〜 `20260410-205027`）                                                                                                                                                                                       |
| コマンド     | `uv run task analysis:p44-ablation-meta-chain -- --fair-compare`（所要おおよそ **98 分**）                                                                                                                                                                                         |
| 確定オッズ   | `artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv`                                                                                                                                                                                              |
| 比較上の注意 | **`--fair-compare` 実行**のため、`artifacts/meta_model/p45_chain/meta_p45_unified_opt_best_t67_fsd21/`（`fair_compare=false`）の `best_roi_proxy_corrected` 等とは**直接比較しない**。単列間の相対比較用である。A0 との絶対対照が必要なら、同一条件下で baseline を 1 本追加する。 |

## 集約（`run_meta.json`・`fair_compare=true`）

`best_scenario` はメタ\_runner 内部の探索結果。**`n_bets` が低位**でも、`fair_compare` モードでは横比較優先である。

| 落とした列 (`dropped_column`) | `best_roi_proxy_corrected` | `mean_mae` | `n_features` | `best_scenario.n_bets` | メタ Run ディレクトリ（相対）                                                                                           |
| ----------------------------- | -------------------------: | ---------: | -----------: | ---------------------: | ----------------------------------------------------------------------------------------------------------------------- |
| `sc_confidence`               |                      0.523 |     0.5623 |           60 |                     13 | `artifacts/meta_model/p44_sc_ablation_chain/meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_confidence/20260410-192143` |
| `sc_prev_excuse`              |                      0.600 |     0.5623 |           60 |                     17 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_prev_excuse/20260410-193024`                                       |
| `sc_prev_excuse_type_ord`     |                      0.400 |     0.5623 |           60 |                     17 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_prev_excuse_type_ord/20260410-193846`                              |
| `sc_improvement`              |                      0.453 |     0.5626 |           60 |                     15 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_improvement/20260410-194704`                                       |
| `sc_fit_mention_ord`          |                      0.567 |     0.5621 |           60 |                     12 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_fit_mention_ord/20260410-195522`                                   |
| `sc_equipment_change`         |                      0.693 |     0.5625 |           60 |                     15 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_equipment_change/20260410-200326`                                  |
| `sc_temperament_concern`      |                      0.523 |     0.5622 |           60 |                     13 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_temperament_concern/20260410-201145`                               |
| `sc_rest_context_ord`         |                      0.650 |     0.5625 |           60 |                     16 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_rest_context_ord/20260410-202003`                                  |
| `sc_gate_concern`             |                      0.523 |     0.5624 |           60 |                     13 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_gate_concern/20260410-202825`                                      |
| `sc_health_concern`           |                      0.523 |     0.5626 |           60 |                     13 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_health_concern/20260410-203947`                                    |
| `sc_body_mention_ord`         |                      0.567 |     0.5624 |           60 |                     12 | `.../meta_p44_unified_opt_best_t67_fsd21_p44_drop_sc_body_mention_ord/20260410-205027`                                  |

- **相対所見（参考）**: `best_roi_proxy_corrected` が高いのは **`sc_equipment_change` 落とし (0.693)**、次点 **`sc_rest_context_ord` (0.650)** 等。**本番採否は段階 2・運用ゲートを経ること**（上記 T4-5）。

## 改訂履歴

| 日付       | 内容                                                                                 |
| ---------- | ------------------------------------------------------------------------------------ |
| 2026-04-11 | 初版（`analysis:p44-ablation-meta-chain`・境界・出力先）                             |
| 2026-04-11 | 実施記録・集約表・`fair_compare` と p45 A0 メタとの比較注意を追記（11 本メタ鎖完走） |
