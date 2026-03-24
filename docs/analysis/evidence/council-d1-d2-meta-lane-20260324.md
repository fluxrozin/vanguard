# 合議記録: 第2段メタ主レーンおよび週次 shadow ゲート（2026-03-24）

## 決定事項

| 項目                   | 選択  | 内容                                                                                                                                                |
| ---------------------- | ----- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| **D1 主レーン**        | **B** | 週次 `run_weekly_pipeline` の **`--run-config-path` 正本**を **`configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`** とする。 |
| **D2 週次 A/B ゲート** | **B** | `build_shadow_weekly_comparison_report` の「候補(維持可)」条件を **緩和**する（下記デフォルト）。                                                   |

## D2 の数値（コード正本）

`scripts/build_shadow_weekly_comparison_report.py` の CLI デフォルトとする。

- **`roi_not_worse_rate` の下限**: **0.70**（従来 0.75）
- **`n_bets_not_worse_rate` の下限**: **0.25**（従来 0.75 と同値だったが、件数は緩く評価）
- **`max_drawdown_not_worse_rate` の下限**: **0.70**（従来 0.75）

いずれも満たすとき **`候補(維持可)`**。週数不足は従来どおり `--min-weeks-for-decision`（既定 4）。

## 監査用 shadow（旧主レーン）

主レーンを T67 reopt としたあとの **shadow 比較**では、**旧主レーン** `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml` を `--shadow-config-path` に指定する運用とする。

## 参照

- 成績比較（**ローカル再現**）: `operations-guide.md` §4.1 の `run-weekly-shadow-batch` で `--comparison-output-dir` を指定して生成する。リポジトリは `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/` を **Git 追跡対象外**とする（`.gitignore`）。
- 運用手順の正本: `docs/analysis/operations-guide.md`

## 反映後の再検証（2026-03-24）

以下を順に実施し、いずれも成功を確認した。

1. **計画正本**: `docs/analysis/roadmap.md` の §3（現在地）・§3.7.6（Phase D 項）・M1 の本番組み込み記述を **D1/D2** に同期した。
2. **`meta-model-run`**:  
   `uv run task analysis:meta-model-run -- --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`  
   を実行し、生成された `run_meta.json` で **`phase2_unlock_ready: true`**（かつ `phase2_unlock_min_bets: 150`）を確認した。
3. **`run-weekly-shadow-batch`（スモーク）**: primary=T67 reopt、shadow=旧 T503、`2026w11` のみ、`--comparison-output-dir` を  
   `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/verify_roadmap_d1_20260324_w11`  
   に指定して完走した。週数が 1 のみのため集約の `decision` は **`保留(週数不足)`** となり、D2 ロジック上の期待どおりである。
4. **`run-weekly-shadow-batch`（2026w01〜w11）**: 出力先  
   `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/verify_roadmap_d1_20260324_w01_w11/`  
   で完走。集約では旧 T503 shadow 対 primary（T67 reopt）が **`候補(不利)`**（`roi_not_worse_rate` ≈ 0.55、`max_drawdown_not_worse_rate` ≈ 0.64、いずれも D2 下限 0.70 未満）。解釈は週次窓の相対比較であり、全期間バックテストの最良シナリオとは別物である。
