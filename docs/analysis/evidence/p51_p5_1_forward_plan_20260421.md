# P5-1 前進計画（主軸の再優先・2026-04-21）

## 1. 目的と位置づけ

本書は、**異種スタック（P5-1）研究レーン**と**本番近似の特徴・メタ主レーン**の間で、**リソースをどこに置くか**を固定する。**採否の正本**は引き続き [`future-work-track.md`](../../spec/future-work-track.md) §8、`docs/spec/feature-selection-protocol.md`、本番 TOML の整合規約である。

---

## 2. 経緯（なぜ主軸を移すか）

### 2.1 Phase A〜B で確定したこと

| 観点                                          | 知見                                                                                                                                                                                     | 参照                                                                                                                                                                                                                                                                |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Phase B 単系脚（b3 TabNet / b2 NODE / b1 FT） | **`mean_logloss_calibrated` は D2 対照と小数第 4 位程度まで横ばい**。1×1 ROI はいずれもゲート **FAIL**。                                                                                 | [`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md) §5                                                                                                                                                           |
| D2 対照の再実行（診断正本）                   | **`artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/`** に脚別 logloss・`pred_leg_*`・inner OOF 相関などを揃えた。                                                             | [`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md) §5.1†                                                                                                                                                        |
| Inner OOF の脚間相関（D2）                    | **`oof_leg_*` の Pearson が約 0.93〜0.97** と高く、診断ガイド §3 の「0.95 付近は多様性が薄い」ヒューリスティックと整合。**「脚を足せば統計的に独立な予測が増える」前提は成立しにくい**。 | [`diverse_inner_oof_leg_correlation_pearson.csv`](../../../artifacts/backtest/diverse_d2_ridge_et_mlp/20260421-075047/diverse_inner_oof_leg_correlation_pearson.csv)（成果物）、[`diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md) §3 |
| c02 上の異種 D1（過去実験）                   | 本番列セットでは **異種スタックが LGBM 単体より logloss・ROI の両面で不利**になり得る（研究レーンの対照）。                                                                              | [`p51_sequential_d2_c02_and_config_20260419.md`](p51_sequential_d2_c02_and_config_20260419.md) §3・§4                                                                                                                                                               |

### 2.2 結論（方針一文）

**Layer1 に NN 脚や異種脚を追加し続けることを主作業としない。** 優先して **特徴・欠損・本番スパイン上のメタ鎖・`feature-selection-protocol`** にリソースを配分する。P5-1 は **仮説が付いた小さな差分実験**または **計算コストが見合う場合に限る任意の全科（b4）** に限定する。

**補足（2026-04-22）**: 多脚ではメタが冗長を圧縮し **帰属が薄まる**ことがあるため、脚まわりの研究を続ける場合は **LGBM + 単一異種脚（ペア脚）** から切る方がコスト対効果が高い場合がある。手順の正本は **§5.4**・[`p51_pairwise_leg_screening_plan_20260422.md`](p51_pairwise_leg_screening_plan_20260422.md)。

---

## 3. 原則（全ワークストリーム共通）

1. **本番ゲート PASS を P5-1 の完了条件にしない**（[`future-work-track.md`](../../spec/future-work-track.md) §8.3・[`diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md) 冒頭）。
2. **同一スパイン・同一 `[strategy]` 格子**で差分のみを見る（[`diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md) §4）。
3. **`mean_logloss_calibrated`（折平均）を第一の品質シグナル**とし、ROI の単発改善だけで採否しない（[`future-work-track.md`](../../spec/future-work-track.md) §8.3「採否判断の基準」）。
4. **脚別 ROI** は `pred_leg_*` と最終列の校正スケールが異なる場合があるため、[`diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md) §3 の注意どおり読む。
5. **証跡は `docs/analysis/evidence/` に 1 枚サマリ**を置き、数値・Run ディレクトリ・TOML パスを残す（[`future-work-track.md`](../../spec/future-work-track.md) §9）。

---

## 4. ワークストリーム A（主軸）: 本番近似・特徴・メタ

**目的**: モデル族の組み替えより、**情報（特徴）と本番パイプライン整合**で上積みを狙う。

### 4.1 優先アクション一覧

| 順  | アクション                                                                                                              | 正本・手順                                                                                                   | 完了の目安                                                         |
| --- | ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------ |
| A1  | **本番主レーン TOML（c02・P4-5 A0）の整合を崩さない**                                                                   | `feature-selection-protocol.md`、`execution-backlog.md` の P4-5 チェックリスト、週次パイプライン             | 実験 TOML を本番入力に混ぜない運用が継続している                   |
| A2  | **新しい特徴仮説が出たとき**、`get_feature_columns` / Walk-Forward / メタ鎖のどこに入るかを先に決めてから短い格子を切る | `methodology-and-metrics.md` §4〜5、`feature-selection-protocol.md`                                          | 仮説ごとに 1 枚の証跡 MD + `run_dir`                               |
| A3  | **c02 列構成**は、2026-04-19 探索で **現行 c02 維持**が妥当とされた範囲で、無闇な列いじりをしない                       | [`future-work-track.md`](../../spec/future-work-track.md) §6.2 末尾（`feature_exploration_c02_20260419.md`） | 変更する場合は **劣化リスクと A/B の差分**を証跡に明示             |
| A4  | **P4-4 単列 ablation・メタ鎖**は、 Stage1 / 段階 2 の正本どおりオフラインで回し、本番メタ CSV 取り込みは採否後に限定    | `execution-backlog.md` §P4-4、`p44_*` 証跡索引                                                               | 週次の primary/shadow と研究用 `profitability_runner` を混同しない |

### 4.2 本ワークストリームでの「やらないこと」

- 異種スタックの結果だけを理由に **本番 `[model]` を差し替えない**（昇格は [`future-work-track.md`](../../spec/future-work-track.md) §8.3 の基準どおり）。
- **特徴が動いていないのに** Layer1 の脚だけを増やして当たりを拾いに行かない。
- **Layer1 に市場・確定収支系を足す**変更は、[`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) の禁止リスト・`layer1_pure`・§3 の非対称境界を**先に**満たさない限り行わない（主軸仕様との矛盾を増やさない）。

---

## 5. ワークストリーム B（従・研究）: P5-1 限定実験

**目的**: コスト対効果の見合いが付く範囲で、**メタ・脚構成の再探索**のみを続ける。

### 5.1 推奨する実験パターン（小さく）

いずれも **事前に仮説を 1 行で記録**してから実行する。

| ID  | 仮説の例                                      | 操作（TOML）                                                                                                                                                                                                                                                                   | 確認する成果物   |
| --- | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------- |
| B1  | 高相関脚の一本化でメタが安定し logloss が動く | **2026-04-21 完了**（D2 から Ridge または ET の単脚切除 2 本・[`p51_b1_d2_leg_removal_ablation_20260421.md`](p51_b1_d2_leg_removal_ablation_20260421.md) §6–§7）。D2 比 logloss は不改善〜微悪化、受入 FAIL。                                                                  | 同上（完了済み） |
| B2  | メタ正則化だけで運用プロキシが改善する        | **2026-04-21 完了** — **b3**: [`p51_b3_tabnet_meta_c_sensitivity_20260419.md`](p51_b3_tabnet_meta_c_sensitivity_20260419.md) 済。**D2 スパイン**: [`p51_b2_d2_meta_c_sensitivity_20260421.md`](p51_b2_d2_meta_c_sensitivity_20260421.md)（`meta_c` 0.5/0.1 実走・受入 FAIL）。 | 同上（完了済み） |
| B3  | Ridge 線形脚の強さを変えたい                  | **2026-04-21 完了** — D2 で `ensemble_diverse_ridge_c` **0.5 / 2.0**（[`p51_b3_d2_ridge_c_sensitivity_20260421.md`](p51_b3_d2_ridge_c_sensitivity_20260421.md)）。加重 logloss はベースと実質同一、受入 FAIL。                                                                 | 同上（完了済み） |

**ベースライン対照**: D2 の診断付き正本は **`20260421-075047`**（[`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md)）。

### 5.2 全科（b4）を走らせる場合のゲート（事前チェックリスト）

[`diverse_b4_ridge_et_mlp_all_phase_b.toml`](../../../configs/backtest/diverse_ensemble/diverse_b4_ridge_et_mlp_all_phase_b.toml) を使う前に、次を満たすこと。

1. **仮説**: 「残る脚のうち、相関が低い・logloss が補完的な組がメタで足し合わさる」と期待する理由（脚名を列挙）。
2. **コスト**: 見積もり時間・GPU を記録し、チームで許容とする。
3. **代替**: B1〜B3 のどれかが未実施なら、**まず軽い実験を優先**する。

### 5.3 本ワークストリームでの「やらないこと」

- **Phase B 的な単系脚の追加実装・追加実走を「主タスク」として列挙し続けない**（b3→b2→b1 は完走済み）。
- **脚別 ROI の一時的な高低だけ**で「この脚が効いた」と結論づけない。
- **b4 を「とりあえず回す」**目的だけで走らせない。

### 5.4 ペア脚スクリーニング（T6-10・計画正本）

D2・b1〜b4 はいずれも **`ensemble_diverse_models` が 2 要素以上**の多脚（または単系脚を D2 に足した）経路である。**LGBM + ちょうど 1 異種**に限定したランで周辺 logloss・inner OOF 相関・メタ係数を先に切り出す手順は、**ワークストリーム A を圧迫しない範囲**でのみ実施する。

| 項目                                         | 正本                                                                                         |
| -------------------------------------------- | -------------------------------------------------------------------------------------------- |
| 用語・優先度・実走プロトコル・多脚へ戻す条件 | [`p51_pairwise_leg_screening_plan_20260422.md`](p51_pairwise_leg_screening_plan_20260422.md) |
| トラック索引                                 | [`future-work-track.md`](../../spec/future-work-track.md) §8.3 項 13・§8.5                   |

**実装タスク**: **2026-04-23** — D2 母型のペア脚 TOML 3 本追加（`p51_pair_d2_*_only.toml`）および優先度 **順 1〜3** の `profitability_runner` 実走・集計を [`p51_t6_10_pair_leg_screening_runs_20260423.md`](p51_t6_10_pair_leg_screening_runs_20260423.md) に記録。順 4〜6 は打ち切り（同証跡 §5）。

---

## 6. ワークストリーム C（任意）: Phase C・時系列多様性

[`future-work-track.md`](../../spec/future-work-track.md) §8.3 Phase C（GRU/LSTM・TFT）は **データパイプライン改修が前提**で工数が大きい。**ワークストリーム A で特徴・系列情報の仮説が固まった後**に再検討する。着手前に設計メモを `docs/analysis/evidence/` に置く。

---

## 7. マイルストーンとレビュー

| タイミング                     | 見ること                                                                                     |
| ------------------------------ | -------------------------------------------------------------------------------------------- |
| **月次（目安）**               | ワークストリーム A の証跡が蓄積しているか、本番 TOML と矛盾する未マージ実験がないか          |
| **P5-1 実験ごと**              | 新証跡 MD 1 枚、ベース Run との差分表（logloss・主要理由・artifact path）                    |
| **主レーン昇格を検討するとき** | [`future-work-track.md`](../../spec/future-work-track.md) §8.3「採否判断の基準」の全項に照合 |

---

## 8. 索引（関連ドキュメント）

| 内容                                                                       | パス                                                                                                                                                                                                                                                       |
| -------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| トラック 6 全体                                                            | [`docs/spec/future-work-track.md`](../../spec/future-work-track.md) §8                                                                                                                                                                                     |
| 異種スタック診断の読み方・優先順 §4〜6                                     | [`docs/guide/diverse-ensemble-diagnostics.md`](../../guide/diverse-ensemble-diagnostics.md)                                                                                                                                                                |
| Phase B 実走表                                                             | [`p51_phase_b_run_order_and_toml_index_20260419.md`](p51_phase_b_run_order_and_toml_index_20260419.md) §5                                                                                                                                                  |
| ペア脚スクリーニング（T6-10）                                              | [`p51_pairwise_leg_screening_plan_20260422.md`](p51_pairwise_leg_screening_plan_20260422.md)                                                                                                                                                               |
| D2・c02 順次証跡                                                           | [`p51_sequential_d2_c02_and_config_20260419.md`](p51_sequential_d2_c02_and_config_20260419.md)                                                                                                                                                             |
| 実行コマンド索引                                                           | [`docs/guide/execution-backlog.md`](../../guide/execution-backlog.md)                                                                                                                                                                                      |
| 特徴選択正本                                                               | [`docs/spec/feature-selection-protocol.md`](../../spec/feature-selection-protocol.md)                                                                                                                                                                      |
| ワークストリーム A オペ再確認（待機中）                                    | [`p51_workstream_a_ops_rerun_20260423.md`](p51_workstream_a_ops_rerun_20260423.md)（Layer1 純粋レーン R1・§3.4.2 が修正後本番近似の参照 Run）                                                                                                              |
| A2 欠損・結合経路（`optional_joins` 切り離し）                             | [`a2_optional_joins_and_missing_cols_trace_20260424.md`](a2_optional_joins_and_missing_cols_trace_20260424.md)                                                                                                                                             |
| A2 前走スカラー ON（Layer1 純粋・R1 + メタ鎖・**採否**・研究 **H1〜H18**） | [`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md)（§7〜§7.12・§8.1 行1〜13・**§8.5 採否決定**）・[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) |
| Layer1 / Decision 主軸仕様                                                 | [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) §1.1・§4.4                                                                                                                                                                     |

---

## 9. 改訂履歴

| 日付       | 内容                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-21 | 初版（主軸再優先・ワークストリーム A/B/C・ゲート・索引）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| 2026-04-21 | §5.1 B1 行を実走完了に更新（`p51_b1_d2_leg_removal_ablation_20260421.md` §6–§7）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-04-21 | §5.1 B2 行を D2 実走完了に更新（`p51_b2_d2_meta_c_sensitivity_20260421.md`）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| 2026-04-21 | §5.1 B3 行を実走完了に更新（`p51_b3_d2_ridge_c_sensitivity_20260421.md`）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 2026-04-22 | §2.2 補足（ペア脚）、§5.4（T6-10）、§8 索引に [`p51_pairwise_leg_screening_plan_20260422.md`](p51_pairwise_leg_screening_plan_20260422.md) を追加                                                                                                                                                                                                                                                                                                                                                                                                                   |
| 2026-04-23 | §8 索引に [`p51_workstream_a_ops_rerun_20260423.md`](p51_workstream_a_ops_rerun_20260423.md) を追加（A4 dry-run・フェーズ 0 棚卸し再実行の証跡）                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-04-23 | §4.2・§8 に [`layer1-decision-layer-spec.md`](../../spec/layer1-decision-layer-spec.md) 主軸との整合行・索引を追加                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| 2026-04-24 | §8 索引に [`a2_optional_joins_and_missing_cols_trace_20260424.md`](a2_optional_joins_and_missing_cols_trace_20260424.md)（A2 データ経路）および [`a2_prev_scalars_layer1_pure_r1_20260423.md`](a2_prev_scalars_layer1_pure_r1_20260423.md)（前走 ON R1・§7.9〜§7.12・§8.1・**§8.5 採否決定**）、[`a2_prev_research_hypotheses_and_h1_verify_20260424.md`](a2_prev_research_hypotheses_and_h1_verify_20260424.md) を追加。`p51_workstream_a_ops_rerun` 行に §3.4.2 注記。`layer1-decision-layer-spec` §4.4・`future-work-track` §8.5・`execution-backlog` 注記を同期 |
| 2026-04-24 | §8 A2 行: 研究 **H1〜H11**・§8.1 **行1〜6** を明記。`execution-backlog`「P0 以外の前進キュー」棚卸し（仕様横断完了）とリンク                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| 2026-04-23 | §8 A2 行: **H12**・§8.1 **行7**（`include_burden=false`）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 2026-04-23 | §8 A2 行: **H13**・§8.1 **行8**（`tier2=false`）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-04-23 | §8 A2 行: **H14**・§8.1 **行9**（`include_cross=true`）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| 2026-04-24 | §8 A2 行: **H15**・§8.1 **行10**（`include_sire_stats=true`）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| 2026-04-24 | §8 A2 行: **H16**・§8.1 **行11**（`include_synthetic=true`）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| 2026-04-24 | §8 A2 行: **H17**・§8.1 **行12**（マイニング）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2026-04-24 | §8 A2 行: **H18**・§8.1 **行13**（`include_expanded`）                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
