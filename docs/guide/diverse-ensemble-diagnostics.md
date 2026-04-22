# 異種スタック（P5-1）診断ガイド

**対象**: `ensemble_diverse_stacking=true` と `ensemble_diverse_models` を使った Walk-Forward / `profitability_runner` の成果物の読み方と、実装の要点の整理である。**本番ゲート PASS を前提としない研究レーン**の前提で記す。

**関連**: [`future-work-track.md`](../spec/future-work-track.md) §8（トラック 6）、Phase B 実走順・索引 [`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md)。

---

## 1. 実装の要点（合成・前処理）

### 1.1 GBDT アンサンブルと異種スタックは別系統

| 設定                                                               | 合成の仕方                                                                                                                         |
| ------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| `ensemble=true`（LGBM + Cat ± XGB）、`ensemble_oof_stacking=false` | **固定加重ブレンド**（`ensemble_lgbm_weight` 等から決まる重み）。単純等重み平均ではない。                                          |
| `ensemble=true`、`ensemble_oof_stacking=true`                      | **日付ブロック inner OOF** で各 GBDT の OOF 確率を得て **`LogisticRegression` メタ**が合成。失敗時は固定ブレンドへフォールバック。 |
| `ensemble_diverse_stacking=true`（異種スタック）                   | **常に** inner OOF → **`LogisticRegression` メタ**（`ensemble_diverse_meta_c` が `C`）。`ensemble=true` と同時指定不可。           |

いずれも「素の全脚等重み平均」はメイン経路にない。

### 1.2 メタ学習器（異種）

- **`sklearn.linear_model.LogisticRegression`**（`solver=lbfgs`, `C=ensemble_diverse_meta_c`）。既定は **L2 正則化**（Lasso ではないため、係数は厳密なゼロになりにくい）。
- **校正（Isotonic / Platt）はメタ出力のあと**の Walk-Forward パイプラインで適用される。

### 1.3 特徴量まわり（LGBM と「同じ列」だが変換は脚別）

- **列セット**: Target Encoding 済みの **`all_feature_cols`** は LGBM と異種脚で共通。
- **LightGBM**: TE 済み行列をそのまま入力（欠損はツリー側の前提）。
- **Ridge（実装は L2 ロジスティック）・MLP・FT・NODE・TabNet**: 共通の **`_impute_missing_as_train_mean`**（学習窓で fit した列平均）のあと、**脚ごとに別インスタンスの `StandardScaler`** で fit/transform。
- **ExtraTrees**: 欠損補完のみ（標準化なし）。

---

## 2. 成果物一覧（異種スタックランで出力されるもの）

出力先は `artifacts/backtest/<run.name>/<タイムスタンプ>/` を正とする。

### 2.1 テスト折（外側 Walk-Forward のテスト区間）

| ファイル                               | 内容                                                                                                                                                                                                       |
| -------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `predictions.csv`                      | 最終 `pred_proba` / `pred_proba_raw` に加え、異種時 **`pred_leg_<name>`**（周辺勝率・メタ前・スタック行列と同じ列順）。                                                                                    |
| `diverse_leg_logloss_by_fold.csv`      | 外側折ごとの脚別 **logloss**（周辺二値）。                                                                                                                                                                 |
| `diverse_leg_logloss_mean.json`        | 脚別 logloss の折平均。                                                                                                                                                                                    |
| `diverse_leg_roi_at_best_scenario.csv` | 格子で選んだ **最良シナリオ**（`bet_type` / `ev_threshold` / `slippage_rate`）を固定し、各脚を `pred_proba` に見立てて再評価した ROI 等。先頭行 `__stacked_final__` は差し替えなしの最終列（整合確認用）。 |
| `report.md`                            | per-leg logloss・脚別 ROI の要約表など。                                                                                                                                                                   |

### 2.2 メタ係数（ログに加え、ファイルで確認可能）

| ファイル                      | 内容                                                                                                                                                                      |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `diverse_meta_by_fold.csv`    | 外側折 `wf_fold_id`、`meta_intercept`、`coef_lgbm`、`coef_ridge`、…                                                                                                       |
| `diverse_meta_coef_mean.json` | `meta_intercept_mean`、`meta_coef_mean_by_layer`（折平均）。                                                                                                              |
| `run_meta.json`               | `diverse_meta_coef_mean`、`diverse_meta_intercept_mean`、`diverse_leg_logloss_mean`、`diverse_leg_roi_at_best_scenario`（脚別 ROI のレコード配列、無いとき `null`）など。 |

Walk-Forward ログの **`異種 OOF メタ学習済み`**（`meta_coef` / `layers`）と同一情報を、折ごとに CSV で追える。

### 2.3 Inner OOF（メタが学習に使ったスタック特徴）

学習窓 `fit_df` の各行について、inner CV で埋めた **OOF 周辺確率**である。

| ファイル                                         | 内容                                                                                                   |
| ------------------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| `diverse_inner_oof_predictions.csv`              | `race_id`, `horse_number`, `race_date`, `target_win`, **`wf_fold_id`**（外側折）, **`oof_leg_<name>`** |
| `diverse_inner_oof_leg_correlation_pearson.csv`  | `oof_leg_*` 列間の Pearson 相関                                                                        |
| `diverse_inner_oof_leg_correlation_spearman.csv` | 同上 Spearman                                                                                          |

**注意**: inner OOF は「メタ fit 用の無リークなスタック入力」。**テスト折の `pred_leg_*`** とは行集合が異なる（学習窓 vs テスト窓）。脚別 ROI を inner OOF 上で評価する場合は、この CSV とオッズ・戦略を結合して別途計算する。

### 2.4 GBDT 脚の「別ラン間」相関（異種とは別用途）

同一特徴スパインで **別設定の `predictions.csv` を突き合わせる**分析用。

- 証跡例: [`p51_t6_1_gbdt_leg_prediction_correlation_20260419.md`](../analysis/evidence/p51_t6_1_gbdt_leg_prediction_correlation_20260419.md)
- 再現スクリプト: `scripts/compute_gbdt_leg_prediction_correlation.py`

---

## 3. 指標の読み分け

| 指標                                               | 意味                                                                                                                                                                                                                                                                                           |
| -------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **脚別 logloss（`diverse_leg_*`）**                | テスト折における**周辺二値** logloss。レース内 softmax 後の最終 `pred_proba` の logloss とは別。脚の粗い強弱の比較に使う。                                                                                                                                                                     |
| **メタ係数**                                       | その外側折で学習したロジスティックの重み。**符号・大きさ**は「その折の OOF 行列に対する寄与」の目安。`ensemble_diverse_meta_c` を変えると変わる。                                                                                                                                              |
| **inner OOF 相関**                                 | 多様性の目安。**0.95 付近**なら脚の予測がほぼ同一で、アンサンブル効果は期待しにくい、というヒューリスティックと整合しやすい。                                                                                                                                                                  |
| **脚別 ROI（`diverse_leg_roi_at_best_scenario`）** | 格子で選んだ **最良シナリオ**の閾値を固定し、各 `pred_leg_*` を `pred_proba` に見立てて再評価した ROI。**脚はメタ前の周辺確率・最終列は校正後などでスケールが異なる**ことがあるため、脚どうしの ROI は「同一閾値での相対比較」として読む（`__stacked_final__` 行は差し替えなしの整合確認用）。 |

---

## 4. 推奨する作業の優先順（研究レーン）

無駄を減らすため、**脚・メタ → ROI の見方の固定 → 特徴**の順を推奨する。各段で「同一スパイン・同一 [`profitability_runner`](../../src/vanguard/analysis/profitability_runner.py) グリッド」を揃え、差分だけを見る。

**多脚の前に（任意）**: 帰属を切り出すには **`ensemble_diverse_models` を長さ 1** にした **LGBM + 単一異種脚** のスクリーンが有効な場合がある（D2 や b1 は多脚）。手順・優先度・打ち切り条件の正本は [`p51_pairwise_leg_screening_plan_20260422.md`](../analysis/evidence/p51_pairwise_leg_screening_plan_20260422.md)。

### 第1段: 脚の選抜 × メタ正則化（いちばん手返しがよい）

1. 直近の異種ランの **`diverse_meta_by_fold.csv`**・**`diverse_meta_coef_mean.json`** で、折を跨いでも符号が安定して弱い脚がないか確認する。
2. **`diverse_inner_oof_leg_correlation_*.csv`** で脚間相関が極めて高い組み合わせがないか確認する（多様性がない脚は優先的に削る候補）。
3. **`diverse_leg_logloss_mean.json`** と **`diverse_meta_by_fold.csv`** を突き合わせ、脚別 logloss が悪くメタ係数も読みにくい脚を候補にする。
4. **TOML での打ち手**（いずれも独立に試せる）:
   - **`ensemble_diverse_meta_c` を下げる**（例: `1.0` → `0.5` → `0.1`）— L2 メタが弱い脚に残り続ける場合の最初のノブ。
   - **`ensemble_diverse_models` から脚を外す**（まず疑わしい 1 脚だけ落とした設定を増やす）。
5. **`profitability_runner` を再実行**し、`report.md`・`run_meta.json`・上記 CSV を **ベースランと並べて**比較する（脚別 ROI は `diverse_leg_roi_at_best_scenario.csv` / `run_meta.json` の `diverse_leg_roi_at_best_scenario`）。

**実験用 TOML（b3 正本・同一スパイン、`ensemble_diverse_meta_c` のみ変更）**:

| TOML                                                                                                                                     | `[run].name`                                | メタ `C`        |
| ---------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- | --------------- |
| [`diverse_b3_ridge_et_mlp_tabnet.toml`](../../configs/backtest/diverse_ensemble/diverse_b3_ridge_et_mlp_tabnet.toml)                     | `diverse_b3_ridge_et_mlp_tabnet`            | **1.0**（正本） |
| [`experiments/diverse_b3_tabnet_meta_c_0p5.toml`](../../configs/backtest/diverse_ensemble/experiments/diverse_b3_tabnet_meta_c_0p5.toml) | `diverse_b3_ridge_et_mlp_tabnet_meta_c_0p5` | **0.5**         |
| [`experiments/diverse_b3_tabnet_meta_c_0p1.toml`](../../configs/backtest/diverse_ensemble/experiments/diverse_b3_tabnet_meta_c_0p1.toml) | `diverse_b3_ridge_et_mlp_tabnet_meta_c_0p1` | **0.1**         |

### 第2段: ROI 評価の切り口（比較可能性の確保）

1. **期間・特徴スパイン・`[strategy]` のグリッド**はベースランと同一にする（`[run].name` だけ変えるのが望ましい）。
2. **1×1 の best_roi / n_bets**に加え、ゲート用の指標があれば併記し、**改善が単発ノイズか**を見る。
3. 必要なら **期待値閾値・券種**は既存グリッドの範囲内で固定し、脚変更の効果だけを切り出す。

### 第3段: 特徴・欠損・TE（工数が大きい）

第1〜2段までで **`mean_logloss_calibrated` と運用プロキシがベース（例: LGBM 単体や D2）に届かない**場合、[`future-work-track.md`](../spec/future-work-track.md) §8.3 末尾のとおり **特徴側・欠損・TE**へ移る。脚を増やすより先に、**情報が足りているか**を疑う。

---

## 5. Phase B（単系脚 b3 / b2 / b1）実走と対照の要点

索引・推奨実走順・**集計表の正本**は **[`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md) §5**。

要約（2026-04-21 時点）:

- **D2**（対照）と **b3（TabNet）/ b2（NODE）/ b1（FT）** を同一スパインで走らせた結果、**校正 logloss（折平均）はいずれもほぼ横ばい**（差は小数点第 4 位程度）。
- **1×1 ROI** は **b2 が最も高い（0.668）** が、**b3 は D2 を大きく下回る（0.424）**。いずれも採用ゲート **FAIL**。
- TabNet 脚は **メタ `C` 感度**・脚別 logloss が悪く **`ensemble_diverse_meta_c` を下げる**と係数がゼロに近づく、等の記録は §6・証跡を参照。

---

## 6. 実施記録・メタ `C` 感度・次の一手（2026-04-19）

本節は **研究レーンで実際に走らせた結果**の整理である（本番ゲート PASS 前提ではない）。

### 6.1 参照する証跡

| 内容                                                                                                              | ドキュメント                                                                                                                |
| ----------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| b3 で `meta_c ∈ {1.0, 0.5, 0.1}` を同一スパイン比較（mean logloss・メタ係数・1×1 ROI・TabNet 脚切除と D2 の差分） | [`p51_b3_tabnet_meta_c_sensitivity_20260419.md`](../analysis/evidence/p51_b3_tabnet_meta_c_sensitivity_20260419.md)         |
| Phase B の TOML 索引・b3（対 D2）の実走表                                                                         | [`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md) |
| 中長期トラックの位置づけ・次タスクの索引                                                                          | [`future-work-track.md`](../spec/future-work-track.md) §8.3                                                                 |

### 6.2 正本 b3（`meta_c = 1.0`）の成果物フォルダ

現行コードで診断一式（`diverse_meta_coef_mean.json`・inner OOF 相関 CSV・脚別 ROI 等）を含めて再実行した **参照タイムスタンプ**は次とする（旧実行で `diverse_*` が無い場合はこちらを正とする）。

`artifacts/backtest/diverse_b3_ridge_et_mlp_tabnet/20260419-144623/`

### 6.3 メタ正則化（`ensemble_diverse_meta_c`）の感度（b3・同一 `[strategy]`）

[`p51_b3_tabnet_meta_c_sensitivity_20260419.md`](../analysis/evidence/p51_b3_tabnet_meta_c_sensitivity_20260419.md) の表を正本とする。ここでは要点のみ:

- **`mean_logloss_calibrated`（折平均）**は **1.0 / 0.5 / 0.1 でほぼ不変**（メタ `C` は主にメタ係数と合成後の運用指標に効く）。
- **TabNet のメタ係数（折平均）**は **`C` を小さくするほど 0 に近づく**（例: 1.0 で約 **−0.94**、0.1 で約 **−0.05**）。
- **同一グリッド上の 1×1 `best_roi`** はこの実験では **0.1 > 0.5 > 1.0** の順だった（いずれも FAIL。単発の改善とみなさず、同一スパインでの再現や脚別 ROI と併読すること）。

### 6.4 TabNet 脚だけ外す（D2 との差分）

**ベース**: [`diverse_d2_ridge_et_mlp.toml`](../../configs/backtest/diverse_ensemble/diverse_d2_ridge_et_mlp.toml)（ridge + extra_trees + mlp のみ）。

**TabNet 追加**は [`diverse_b3_ridge_et_mlp_tabnet.toml`](../../configs/backtest/diverse_ensemble/diverse_b3_ridge_et_mlp_tabnet.toml) で `ensemble_diverse_models` に `tabnet` と `[model].tabnet_params` を足した差分がそのまま対応する。**切除**はその逆（詳細は上記証跡 §5）。

### 6.5 次の作業（推奨順）

**詳細な優先順・ワークストリーム・ゲート**は [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md) を正本とする（[`future-work-track.md`](../spec/future-work-track.md) §8.5）。

1. **Phase B 単系脚（b3→b2→b1）は実走済み**（集計: [`p51_phase_b_run_order_and_toml_index_20260419.md`](../analysis/evidence/p51_phase_b_run_order_and_toml_index_20260419.md) §5）。**logloss が横ばい・ROI もゲート未達**のため、脚を増やすだけに固執しない。
2. **主軸の次手**は [`future-work-track.md`](../spec/future-work-track.md) §8.3 末尾どおり **メタ・欠損・特徴**側（オフラインで段階的に検証）。
3. **全科（b4）**は任意。計算コストが最も高いため、上記前進計画の **b4 事前ゲート**を満たしたうえで [`diverse_b4_ridge_et_mlp_all_phase_b.toml`](../../configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml) を検討する。

---

## 7. 改訂履歴

| 日付       | 内容                                                                                                                                                |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-19 | 初版（実装要点・成果物一覧・Phase B 参照・指標の読み分け）                                                                                          |
| 2026-04-19 | §4 追加（推奨する作業の優先順）。旧 §4–§5 を §5–§6 に繰り下げ。                                                                                     |
| 2026-04-19 | §4 に `configs/backtest/diverse_ensemble/experiments/` の `meta_c` スイープ用 TOML を追記。                                                         |
| 2026-04-19 | §3 に脚別 ROI の読み方。§4 に `meta_c` 対応表。§5 整理。§6 追加（実施記録・感度・正本フォルダ・次の一手）。                                         |
| 2026-04-21 | §5・§6.5 を Phase B（b3/b2/b1）完走後の総括に同期（索引 §5 を正本とする）。                                                                         |
| 2026-04-21 | §6.5 に前進計画 [`p51_p5_1_forward_plan_20260421.md`](../analysis/evidence/p51_p5_1_forward_plan_20260421.md) を正本リンク。b4 は事前ゲートを明記。 |
