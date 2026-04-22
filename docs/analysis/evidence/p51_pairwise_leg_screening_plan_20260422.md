# P5-1: LGBM + 単一異種脚（ペア脚）スクリーニング計画（2026-04-22）

## 1. 位置づけと現状との整合

本書は **ワークストリーム B（研究・従）** のうち、異種 OOF スタックで **脚を増やす実験の打ち方**を具体化する計画正本である。**主軸（ワークストリーム A: 特徴・本番近似メタ）を置き換えない** — 方針の正本は [`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) と [`future-work-track.md`](../../spec/future-work-track.md) §8.5。

### 1.1 いま確定していること（本計画の前提）

| 事実 | 参照 |
| --- | --- |
| D2（LGBM + Ridge + ET + MLP）と Phase B **単系脚追加**（b3 TabNet / b2 NODE / b1 FT）は **`mean_logloss_calibrated` が小数第 4 位付近まで横ばい**、1×1 ROI はゲート **FAIL** | [`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md) §5 |
| D2 の inner OOF 脚間 **Pearson がおおむね 0.93〜0.97** と高く、「脚を足せば独立予測が増える」前提は弱い | [`diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md) §3、D2 正本 `artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/` |
| メタ正則化（`ensemble_diverse_meta_c`）・Ridge 脚強度（`ensemble_diverse_ridge_c`）・D2 からの **単脚切除（B1）** は **受入 FAIL** で打ち止め | [`p51_b2_d2_meta_c_sensitivity_20260421.md`](p51_b2_d2_meta_c_sensitivity_20260421.md)、[`p51_b3_d2_ridge_c_sensitivity_20260421.md`](p51_b3_d2_ridge_c_sensitivity_20260421.md)、[`p51_b1_d2_leg_removal_ablation_20260421.md`](p51_b1_d2_leg_removal_ablation_20260421.md) |
| **全科 b4** は計算最重。事前ゲート・起動記録あり | [`p51_b4_run_gate_and_launch_20260421.md`](p51_b4_run_gate_and_launch_20260421.md)、[`diverse_b4_ridge_et_mlp_all_phase_b.toml`](../../../configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml) |

### 1.2 なぜ「ペア脚」に寄せるか（仮説）

多脚スタックでは、線形メタが **冗長な脚の重みを圧縮**し、最終予測が **強い脚（多くの設定で LGBM）周辺に引き寄せられやすい**。脚間相関が高いと、**帰属が曖昧**になり、3 脚以上の合成では **差分が「薄まって」見える**（加重 logloss 不感・ROI ノイズ）ことがある。

そこで **Layer1 の異種成分を「LGBM + ちょうど 1 種類」に限定したラン**を先に並べ、**どの帰納バイアスが周辺 logloss・メタ係数・inner OOF 相関で異質か**だけを切り出す。全科や D2+単系脚は、その上に **兆しがある脚同士だけ** を積む用途に回す。

---

## 2. 用語（実装と揃える）

| 用語 | 意味 |
| --- | --- |
| **LGBM 脚** | 異種スタック経路では常に学習される **LightGBM**（`ensemble_diverse_stacking=true` 時）。 |
| **異種脚** | `[model].ensemble_diverse_models` に列挙される **Ridge / ExtraTrees / MLP / ft_transformer / node / tabnet** のいずれか。 |
| **ペア脚ラン** | 上記のうち **`ensemble_diverse_models` が長さ 1** の TOML で走らせた Walk-Forward（実質 **LGBM + その 1 異種** をメタが合成）。 |
| **多脚ラン** | `ensemble_diverse_models` が **2 要素以上**（例: D2、b1〜b4）。 |

**注意**: Phase B の「単系脚」表現（b1 / b2 / b3）は **D2 の 3 脚に NN 脚を 1 本足した**意味であり、本書の **ペア脚** とは別物である。

---

## 3. 計画スコープ（T6-10）

| ID | 内容 | 状態 |
| --- | --- | --- |
| **T6-10a** | 本書（手順・優先度・採否・証跡テンプレ） | **本書で固定** |
| **T6-10b** | D2 と同一 `[run]` / `[period]` / `[strategy]` / `[model]`（LGBM ハイパー・`ensemble_diverse_*` 既定）で **`ensemble_diverse_models` を 1 要素だけにした TOML** を `configs/backtest/diverse_ensemble/experiments/` に追加 | **2026-04-23 完了** — `p51_pair_d2_{ridge,extra_trees,mlp}_only.toml` |
| **T6-10c** | 優先度リスト（§4）の順に `profitability_runner` を実走し、証跡 MD 1 枚＋ `run_dir` を記録 | **順 1〜3 実走完了**（2026-04-23）— [`p51_t6_10_pair_leg_screening_runs_20260423.md`](p51_t6_10_pair_leg_screening_runs_20260423.md）。順 4〜6 は打ち切り（同証跡 §5） |

---

## 4. 推奨スクリーン順（コストと情報量）

**原則**: 安い脚から。いずれも **D2 正本**（[`20260421-075047`](../../../artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/) 等）と **同一スパイン**で `[run].name` と `ensemble_diverse_models` だけ変える。

| 順 | `ensemble_diverse_models` | 備考 |
| --- | --- | --- |
| 1 | `["ridge"]` | 最軽量・線形帰納バイアスの単独寄与 |
| 2 | `["extra_trees"]` | 既存 `diverse_d1_extra_trees_only.toml` と母型が異なる場合は D2 母型に合わせた実験用 TOMLを新設 |
| 3 | `["mlp"]` | PyTorch 脚単独 |
| 4 | `["ft_transformer"]` | **重い**。1〜3 で周辺 logloss・相関がすべて悪化傾向なら優先度を下げてよい |
| 5 | `["node"]` | FT より軽めの目安（[`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md) 冒頭の負荷目安を参照） |
| 6 | `["tabnet"]` | b3 系は単体でも実走済みの経路あり。ペア脚として D2 母型に揃えた再掲が必要なら差分のみ記録 |

**打ち切り**: 順 1〜3 で **いずれも D2 比 `mean_logloss_calibrated` が動かず**、かつ **LGBM との inner OOF 相関がいずれも極めて高い**場合、4〜6 は **仮説 1 行**（例: 「FT だけ列相互作用で乖離する」）を付けない限り **実走しない**（[`p51_p5_1_forward_plan_20260421.md`](p51_p5_1_forward_plan_20260421.md) §3 原則 1 に合わせる）。

---

## 5. 実施プロトコル（実走時）

1. **仮説を 1 行で記録**（前進計画 §5.1 と同様）。
2. **ベース**: D2 の `[run]` / `[period]` / `[strategy]` / sc_only 等の列スパインをコピー。変更は **`[run].name`** と **`ensemble_diverse_models`**（必要なら当該脚の `*_params` のみ）。
3. **実行**: 既存と同様に `profitability_runner`（コマンド索引: [`execution-backlog.md`](../../guide/execution-backlog.md)）。
4. **必須成果物の確認**: [`diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md) §2（`diverse_leg_logloss_mean.json`、`diverse_meta_coef_mean.json`、inner OOF 相関 CSV、`report.md`）。
5. **採否の第一シグナル**: **`mean_logloss_calibrated`（折平均）**。ROI のみでの採否はしない（[`future-work-track.md`](../../spec/future-work-track.md) §8.3）。
6. **証跡**: `docs/analysis/evidence/` に **1 枚サマリ**（複数ペアをまとめてよい）。表形式で **ベース D2 vs 各ペア** の logloss・主要メタ係数・`run_dir`・TOML パスを記載。

---

## 6. 「次に足す」の判断（多脚へ戻す条件）

以下の **いずれか** を満たす脚だけ、D2 や b 系のように **2 本目以降と組み合わせる**価値があるとみなす。

1. **ペア脚ラン**で D2 比 **`mean_logloss_calibrated` が再現性ある方向に改善**（単発の小数 5 桁差はノイズ扱い）。
2. 改善がなくても、**inner OOF で LGBM との相関が明確に低く**、かつ **脚別周辺 logloss が LGBM と補完的**（メタ係数の符号が折跨ぎで安定している等）— この場合は **特徴主軸と併走**し、特徴仮説が固まったあとに再掲。

それ以外は **全科 b4 や脚の量産を優先しない**（前進計画 §5.2 ゲートと同旨）。

---

## 7. 既存実験との差分（読み手向け）

| 設定 | ペア脚か |
| --- | ---: |
| D1（Ridge + ET） | いいえ（2 異種） |
| D2（Ridge + ET + MLP） | いいえ（3 異種） |
| b1（+ FT を D2 に追加） | いいえ（4 異種） |
| b4（全科） | いいえ |
| 本計画の各 TOML | **はい**（各 1 異種） |

---

## 8. 改訂履歴

| 日付 | 内容 |
| --- | --- |
| 2026-04-22 | 初版（進捗整合・T6-10 定義・優先度・プロトコル・多脚への戻し条件） |
| 2026-04-23 | T6-10b/T6-10c（順 1〜3）実走・証跡 [`p51_t6_10_pair_leg_screening_runs_20260423.md`](p51_t6_10_pair_leg_screening_runs_20260423.md) |
