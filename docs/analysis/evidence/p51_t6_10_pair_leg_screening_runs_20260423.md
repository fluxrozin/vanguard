# P5-1 T6-10: ペア脚（LGBM + 単一異種）スクリーニング実走（2026-04-23）

## 1. 位置づけ

計画正本: [`p51_pairwise_leg_screening_plan_20260422.md`](p51_pairwise_leg_screening_plan_20260422.md)。D2 母型（[`diverse_d2_ridge_et_mlp.toml`](../../configs/backtest/diverse_ensemble/diverse_d2_ridge_et_mlp.toml)）と同一 `[run]` / `[period]` / `[strategy]` / `[model]`（`ensemble_diverse_models` を **長さ 1** にした TOML のみ差分）。

**仮説（1 行）**: 多脚では冗長がメタで潰れるため、**ペア脚**で脚別 logloss・inner OOF 相関・折平均 `logloss_calibrated` を先に見る。

## 2. ベースライン（D2 多脚・正本 Run）

| 項目                                              | 値                                                            |
| ------------------------------------------------- | ------------------------------------------------------------- |
| `run_dir`                                         | `artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/` |
| 折平均 `logloss_calibrated`（`fold_summary.csv`） | **0.213661**                                                  |
| `ensemble_diverse_models`                         | `ridge`, `extra_trees`, `mlp`                                 |

## 3. ペア脚ラン（優先度 §4 順 1〜3）

| 順  | `ensemble_diverse_models` | `[run].name`                   | `run_dir`                                                          | 折平均 `logloss_calibrated` |       Δ vs D2 |
| --- | ------------------------- | ------------------------------ | ------------------------------------------------------------------ | --------------------------: | ------------: |
| 1   | `["ridge"]`               | `p51_pair_d2_ridge_only`       | `artifacts/backtest/p51_pair_d2_ridge_only/20260423-005051/`       |                    0.213799 |     +0.000138 |
| 2   | `["extra_trees"]`         | `p51_pair_d2_extra_trees_only` | `artifacts/backtest/p51_pair_d2_extra_trees_only/20260423-010417/` |                    0.213467 | **−0.000195** |
| 3   | `["mlp"]`                 | `p51_pair_d2_mlp_only`         | `artifacts/backtest/p51_pair_d2_mlp_only/20260423-011710/`         |                    0.214379 |     +0.000718 |

**解釈**: **D2 比で再現性ある logloss 改善はいずれも主張できない**（ET の差分は小数第 4 位のわずかなマイナスでノイズ帯）。[`future-work-track.md`](../../spec/future-work-track.md) §8.3 の打ち切り条件に近いが、Ridge は微悪化のため「3 本とも完全不動」ではない。

## 4. Inner OOF: LGBM との Pearson（各ペア Run）

| ペア            | ρ(LGBM, 異種脚) |
| --------------- | --------------: |
| LGBM–Ridge      |          0.9688 |
| LGBM–ExtraTrees |          0.9536 |
| LGBM–MLP        |          0.9540 |

D2 正本の脚間行列（[`diverse_inner_oof_leg_correlation_pearson.csv`](../../../artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/diverse_inner_oof_leg_correlation_pearson.csv)）と **同一の数値**（ペアに含まれる 2×2 部分行列）であり、**相関はいずれも高い**。

## 5. 受入と次手（計画 §4 打ち切り・§6）

- **受入（logloss 主シグナル）**: **FAIL**（D2 より明確に良いペア脚なし）。
- **順 4〜6（FT / NODE / TabNet ペア）**: 本証跡時点では **実走せず**。理由: (1) 順 1〜3 で **補完的な改善が見えない**、(2) inner OOF は **いずれも LGBM と高相関**（計画 §4 末尾の打ち切り方針と整合）。別仮説（例: 列相互作用で乖離）を 1 行で記録したうえで再開する場合は計画書 §5 に従う。

## 6. TOML パス

- [`configs/backtest/diverse_ensemble/experiments/p51_pair_d2_ridge_only.toml`](../../configs/backtest/diverse_ensemble/experiments/p51_pair_d2_ridge_only.toml)
- [`configs/backtest/diverse_ensemble/experiments/p51_pair_d2_extra_trees_only.toml`](../../configs/backtest/diverse_ensemble/experiments/p51_pair_d2_extra_trees_only.toml)
- [`configs/backtest/diverse_ensemble/experiments/p51_pair_d2_mlp_only.toml`](../../configs/backtest/diverse_ensemble/experiments/p51_pair_d2_mlp_only.toml)

## 7. 再現コマンド

```bash
uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/diverse_ensemble/experiments/p51_pair_d2_ridge_only.toml
uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/diverse_ensemble/experiments/p51_pair_d2_extra_trees_only.toml
uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/diverse_ensemble/experiments/p51_pair_d2_mlp_only.toml
```

（コミット記録の例: `git rev-parse HEAD` を当時のハッシュに差し替えること。）
