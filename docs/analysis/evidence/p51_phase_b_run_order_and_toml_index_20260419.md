# P5-1 Phase B（研究レーン）: TOML 索引と推奨実走順（初版 2026-04-19・集計更新 2026-04-21）

Layer1 の **`ft_transformer`** / **`node`** / **`tabnet`** が実装済みである。**本番昇格とは別**。負荷は **tabnet ≤ node ≤ ft_transformer ≤ 全科** の目安。

## 1. 設定ファイル一覧（同一 sc_only 母型・期間・戦略）

|  順 | run name（`[run].name`）                      | Layer1（`ensemble_diverse_models`）                   | メモ・パラメータファイル内キー                      |
| --: | --------------------------------------------- | ----------------------------------------------------- | --------------------------------------------------- |
|   1 | `diverse_b3_ridge_et_mlp_tabnet`              | ridge, extra_trees, mlp, tabnet                       | `[model].tabnet_params`                             |
|   2 | `diverse_b2_ridge_et_mlp_node`                | ridge, extra_trees, mlp, node                         | `[model].node_params`                               |
|   3 | `diverse_b1_ridge_et_mlp_ft`                  | ridge, extra_trees, mlp, ft_transformer               | `[model].ft_transformer_params`                     |
|   4 | `diverse_b4_ridge_et_mlp_all_phase_b`（任意） | ridge, extra_trees, mlp, ft_transformer, node, tabnet | 上記3キーすべて。**計算最重**。既定は控えめハイパー |
|   — | `diverse_d2_ridge_et_mlp`                     | ridge, extra_trees, mlp（Phase A 対照）               | MLP のみ異種 NN                                     |

**対照**: Phase A の数値・解釈は [`p51_sequential_d2_c02_and_config_20260419.md`](p51_sequential_d2_c02_and_config_20260419.md)。

## 2. 推奨実走順（負荷と切り分け）

1. **`diverse_b3`**（TabNet-lite）→ 単系 NN の追加効果。
2. **`diverse_b2`**（NODE-lite）→ 木様 routing の追加効果。
3. **`diverse_b1`**（FT-Transformer）→ Attention 列相互作用の追加効果。
4. **`diverse_b4`** は **上記いずれかで改善兆しがある場合**または総当たり検証時のみ（fold 時間が長い）。
5. すべて **FAIL** が続く場合は [`future-work-track.md`](../../spec/future-work-track.md) §8.3 末尾どおり **メタ強さ・欠損・特徴**側へ移る。

## 3. 実行コマンド（再現）

ルートから（`artifacts/backtest` 出力例）:

```bash
uv run python -m vanguard.analysis.profitability_runner \
  --config configs/backtest/diverse_ensemble/diverse_b3_ridge_et_mlp_tabnet.toml \
  --output-root artifacts/backtest
```

`diverse_b2` / `diverse_b1` / `diverse_b4` は `--config` のみ差し替え。

## 4. ログ・成果物で見るべきもの

- **Walk-Forward** の `異種 OOF メタ学習済み` の **`meta_coef`**（`layers=['lgbm', ...]` と並ぶ）。脚ごとの寄与の目安。
- **`mean_logloss_calibrated`** とそのランの **`report.md`** にある **1×1 ROI**（研究レーンでは PASS 不要）。
- **成果物の正本一覧**（`diverse_meta_by_fold.csv`、`diverse_inner_oof_predictions.csv`、脚別 logloss・相関 CSV 等）: [`diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md)。

## 5. 実走サマリ（D2 対照・Phase B 単系脚 **b3 / b2 / b1**・2026-04-19〜21）

**位置づけ**: Phase A の **D2（ridge + extra_trees + mlp）** と同一スパイン（`sc_only`・期間・戦略格子 win / EV 0.30 / slippage 3%）。Phase B はいずれも **単系 NN 脚 1 本**を D2 に追加したレーン。**いずれも `decision=FAIL`**（研究レーン）。

### 5.1 数値対照（`fold_summary` 折平均の校正 logloss・`report.md` の 1×1 best）

| レーン | 追加脚         | 設定ファイル                                                                                                            | Artifact run（正本）                                                   | `mean_logloss_calibrated` | 1×1 `best_roi` | `best_n_bets` | `selection_score` | `decision` |
| ------ | -------------- | ----------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------- | ------------------------: | -------------: | ------------: | ----------------: | ---------- |
| **D2** | （なし・対照） | [`diverse_d2_ridge_et_mlp.toml`](../../../configs/backtest/diverse_ensemble/diverse_d2_ridge_et_mlp.toml)               | `artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/` †        |              **0.213661** |      **0.581** |            84 |             0.177 | FAIL       |
| **b3** | tabnet         | [`diverse_b3_ridge_et_mlp_tabnet.toml`](../../../configs/backtest/diverse_ensemble/diverse_b3_ridge_et_mlp_tabnet.toml) | `artifacts/backtest/diverse_b3_ridge_et_mlp_tabnet/20260419-144623/` ※ |              **0.214128** |      **0.424** |            99 |             0.182 | FAIL       |
| **b2** | node           | [`diverse_b2_ridge_et_mlp_node.toml`](../../../configs/backtest/diverse_ensemble/diverse_b2_ridge_et_mlp_node.toml)     | `artifacts/backtest/diverse_b2_ridge_et_mlp_node/20260419-154600/`     |              **0.213599** |      **0.668** |            79 |             0.175 | FAIL       |
| **b1** | ft_transformer | [`diverse_b1_ridge_et_mlp_ft.toml`](../../../configs/backtest/diverse_ensemble/diverse_b1_ridge_et_mlp_ft.toml)         | `artifacts/backtest/diverse_b1_ridge_et_mlp_ft/20260419-171316/`       |              **0.213756** |      **0.637** |            71 |             0.173 | FAIL       |

※ **b3** の **20260419-144623** は現行コードでの再実行（`diverse_*` 診断一式あり）。旧 **`20260419-084441`** は診断フィールドなし／参照のみ。

† **D2** は **2026-04-21** に現行コードで再実行し、脚別 logloss・**inner OOF 相関**・`pred_leg_*`・`diverse_leg_roi_at_best_scenario` を含む診断を揃えた（旧 **`20260419-072840`** は `pred_leg_*` 等なし／参照のみ）。

**読み（要点）**:

- **`mean_logloss_calibrated`** はレーン間で **最大でも約 0.0005** の差で、実質 **横ばい**。単系脚追加ではこのスパインでは **logloss が明確に改善しない**。
- **1×1 `best_roi`** は **b2 が最大（0.668）** だが **D2（0.581）より必ずしも優れない**（b3 は **0.424** と著しく低い）。いずれも **件数・ROI ゲート未達**。
- **b1（FT）** は Walk-Forward が重く、`started_at` 2026-04-19 17:13 → `finished_at` **2026-04-21 01:08**（約 **32 時間**・環境依存）。

#### D2 対照: inner OOF の脚間相関（Pearson）

正本 **`…/20260421-075047/diverse_inner_oof_leg_correlation_pearson.csv`**。`oof_leg_*` 同士は **ρ ≈ 0.93〜0.97** で **高相関**（診断ガイド §3 の「0.95 付近は多様性が薄い」ヒューリスティックに近い）。**「脚ごとに予測が独立で低相関」ではない**。

### 5.2 メタ係数（Layer2・折平均）と脚別 mean logloss（参考）

**D2（対照・異種脚のみ ridge / extra_trees / mlp）**: `diverse_meta_coef_mean.json` に **lgbm 2.886 / ridge 1.144 / extra_trees 2.757 / mlp 2.004**（いずれも正）。`diverse_leg_logloss_mean`: lgbm **0.206**・ridge **0.206**・extra_trees **0.215**・mlp **0.219**。

| レーン | 追加脚         | メタ係数（折平均・追加脚のみ） | `diverse_leg_logloss_mean`（当該脚） |
| ------ | -------------- | ------------------------------ | ------------------------------------ |
| **b3** | tabnet         | **−0.944**                     | tabnet **0.474**（他脚 ~0.21 前後）  |
| **b2** | node           | **−1.009**                     | node **0.214**                       |
| **b1** | ft_transformer | **+1.765**                     | ft_transformer **0.207**             |

TabNet / NODE は **メタ係数が負寄り**、FT は **正で大きめ**（メタが FT 経路を相対的に強める）。

### 5.3 メタ `C` 感度（b3 のみ・同一 `[strategy]`）

[`p51_b3_tabnet_meta_c_sensitivity_20260419.md`](p51_b3_tabnet_meta_c_sensitivity_20260419.md) に集約。**要点**: `mean_logloss_calibrated` は **1.0 / 0.5 / 0.1 でほぼ不変**。TabNet の折平均メタ係数は **`C` が小さいほど 0 に近づく**。実験 TOML は `configs/backtest/diverse_ensemble/experiments/diverse_b3_tabnet_meta_c_{0p5,0p1}.toml`。

### 5.4 次の一手

- **単系脚（b3→b2→b1）はいずれも実走済み**。兆しが乏しいため、主に [`future-work-track.md`](../../spec/future-work-track.md) §8.3 末尾どおり **メタ・欠損・特徴**側へ移ることを推奨する。
- **全科（b4）** は計算コストが最も高い。**任意**・見合いを確認のうえ [`diverse_b4_ridge_et_mlp_all_phase_b.toml`](../../../configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml)。

## 6. 改訂履歴

| 日付       | 内容                                                                                               |
| ---------- | -------------------------------------------------------------------------------------------------- |
| 2026-04-19 | 初版（順序・索引・次アクションの固定）                                                             |
| 2026-04-19 | §5 追加（D2 vs b3 実走対照・解釈・次手）                                                           |
| 2026-04-19 | §4 補足（成果物正本へのリンク）、§7 追加（診断ガイド）                                             |
| 2026-04-19 | §5: b3 の参照 artifact を `20260419-144623` に更新、§5.2 にメタ `C` 感度、§5.3 に次の一手          |
| 2026-04-21 | §5 を D2+b3+b2+b1 の総括表・メタ係数・所要時間・§5.4 次の一手に更新                                |
| 2026-04-21 | D2 を `20260421-075047` で再実行（脚別診断・inner OOF 相関）。§5.1†・§5.2 冒頭・Pearson サマリ追加 |

## 7. 診断ガイド（実装・成果物の詳細）

[`docs/guide/diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md) に、**異種スタックの合成方式・前処理・成果物ファイル一覧・inner OOF とテスト折の違い・メタ係数の見方**、および **メタ `C` 感度の整理と次の一手（§6）**を記載した。
