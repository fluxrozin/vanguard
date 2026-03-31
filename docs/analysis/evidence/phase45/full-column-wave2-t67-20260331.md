# E-23 全カラム探索 第2波（T67 主系）開始記録（2026-03-31）

> 証跡区分: 研究トラック着手（P3-4）  
> 関連: `docs/analysis/next-actions.md` P3-4

## 1. 目的

第2段メタモデルの現行主系（T67）に対して、全カラムを候補母集団とした段階選抜を再開すること。

## 2. 方針

1. 全カラムを候補母集団に入れる。
2. ただし、リークリスク・欠損過多・取得不安定列は一次スクリーニングで除外する。
3. 単列/グループ評価を経て、合成特徴量を含む候補セットを shadow で比較する。
4. 複数週で再現性が確認できたもののみ主系に昇格する。

## 3. 実施内容（Step1）

実行コマンド:

```bash
uv run python scripts/build_feature_column_inventory.py
```

実行結果:

- 対象テーブル: 8
- 対象カラム: 560
- 候補ショートリスト: 219

出力成果物:

- `artifacts/feature_exploration/feature_column_inventory.csv`
- `artifacts/feature_exploration/feature_column_inventory_shortlist.csv`

## 4. 実施内容（Step2: 単列スクリーニング）

実行コマンド:

```bash
uv run python scripts/screening_meta_single_columns.py \
  --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --candidate-columns-csv artifacts/feature_exploration/feature_column_inventory_shortlist.csv \
  --candidate-field column_name \
  --max-candidates 20 \
  --mode ablation \
  --output-dir artifacts/feature_exploration/meta_single_column_screening_t67_w13
```

実行結果（`single_column_screening_20260331-001433.csv`）:

- ベースライン: `roi_proxy_corrected=1.2116402116402116`, `n_bets=189`
- 評価候補数: 3（`course_cd`, `track_cd`, `distance`）
- 除外で ROI 改善: `track_cd`（`delta_roi_proxy_corrected=+0.0833597883597883`）
- 除外で ROI 悪化: `course_cd`（`-0.056944079043526497`）, `distance`（`-0.07577064642282028`）

補足:

- `feature_column_inventory_shortlist.csv`（219列）と実際の T67 特徴量空間（41列）の交差が小さく、重複除外後の有効候補が3列に縮退した。
- したがって Step2 は「探索枠の健全性確認」としては完了だが、カバレッジ拡張のため次段で候補生成ルートの再設計が必要である。

## 5. 実施内容（Step3: グループスクリーニング）

実行コマンド:

```bash
uv run python scripts/screening_meta_feature_groups.py \
  --config configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --output-dir artifacts/feature_exploration/meta_group_screening_t67_w13 \
  --max-groups 20
```

実行結果（`group_screening_20260331-002032.csv`）:

- ベースライン: `roi_proxy_corrected=1.2116402116402116`, `n_bets=189`
- 寄与が強い群（除外で悪化）:
  - `course_calendar`: `delta_roi_proxy_corrected=-0.13677390147978374`
  - `odds_and_value`: `delta_roi_proxy_corrected=-0.09014488453740799`
  - `ranking_context`: `delta_roi_proxy_corrected=-0.05457214881298644`
- 中程度寄与:
  - `burden_physics`: `-0.030293061381144293`
  - `mining_scores`: `-0.023158536247541495`
- 削減候補（除外で微改善）:
  - `structured_comment_min`: `+0.020792220792220872`
- 影響なし:
  - `domain_guard`: `0.0`

## 6. 再計測（`odds_confirmed` 特徴量除外後）

背景:

- `odds_confirmed` は事後情報であり、`meta_model_runner` 側で特徴量から恒久除外した。
- これに合わせて Step2/Step3 を再計測した。

Step2 再計測:

- 成果物: `artifacts/feature_exploration/meta_single_column_screening_t67_w13/single_column_screening_20260331-003746.csv`
- ベースライン: `roi_proxy_corrected=1.2211538461538463`, `n_bets=104`
- 所見:
  - `course_cd`: `delta_roi_proxy_corrected=-0.054487179487179516`
  - `distance`: `delta_roi_proxy_corrected=-0.054487179487179516`
  - `track_cd`: `delta_roi_proxy_corrected=-0.1895748987854251`
  - 旧測定で改善側だった `track_cd` は、再計測では悪化側へ反転した。

Step3 再計測:

- 成果物: `artifacts/feature_exploration/meta_group_screening_t67_w13/group_screening_20260331-004357.csv`
- ベースライン: `roi_proxy_corrected=1.2211538461538463`, `n_bets=104`
- 所見:
  - 寄与高: `course_calendar`（`-0.16507907979870606`）, `mining_scores`（`-0.16290141896938026`）, `odds_and_value`（`-0.09965851905104262`）
  - 削減候補: `burden_physics`（`+0.02646520146520137`）, `structured_comment_min`（`+0.008846153846153726`）
  - 影響なし: `domain_guard`（`0.0`）

## 7. 実施内容（Step4: 合成特徴量 A/B）

実施方針:

1. 寄与群の組み合わせから合成特徴量を3本作成する。
2. 一時データセットに追加し、`ablation` で除外差分を評価する。
3. 「除外で改善（delta>0）」なら不採用と判定する。

追加した合成特徴量:

- `syn_conf_gap_per_log_odds = confidence_gap / (abs(odds_t30_log) + 1e-6)`
- `syn_gap_spread_x_predz = race_confidence_gap_top2_spread * pred_proba_zscore_race`
- `syn_tm_conf_z_interact = tm_score_zscore * confidence_gap_zscore_race`

実行成果物:

- 設定: `artifacts/feature_exploration/synthetic_ab_t67_w13/20260331-010313/meta_model_t67_w13_syn3.toml`
- 結果CSV: `artifacts/feature_exploration/synthetic_ab_t67_w13/20260331-010313/single_column_screening_20260331-010323.csv`
- サマリJSON: `artifacts/feature_exploration/synthetic_ab_t67_w13/20260331-010313/single_column_screening_20260331-010323.json`

結果:

- ベースライン（3特徴量を含む）: `roi_proxy_corrected=1.0392156862745099`, `n_bets=102`
- `syn_conf_gap_per_log_odds` 除外: `delta_roi_proxy_corrected=+0.10229374768775434`（改善）
- `syn_gap_spread_x_predz` 除外: `delta_roi_proxy_corrected=+0.02941176470588225`（改善）
- `syn_tm_conf_z_interact` 除外: `delta_roi_proxy_corrected=+0.07896613190730828`（改善）

判定:

- 3特徴量とも不採用（除外時に ROI が改善するため）。

## 8. 実施内容（Step5: 複数週 shadow 比較）

目的:

- Step3 で削減候補となった `burden_physics` + `structured_comment_min` を同時除外した構成を、複数週で primary と比較する。

shadow 設定:

- `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13_shadow_drop_reduction.toml`
- 除外列: `burden_ratio`, `weight_change_rate`, `sc_body_mention_ord`, `sc_confidence`, `sc_equipment_change`

実行コマンド:

```bash
uv run python scripts/run_weekly_shadow_batch.py \
  --run-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml \
  --shadow-config-path configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13_shadow_drop_reduction.toml \
  --week-labels 2026w11,2026w12,2026w13 \
  --refresh-meta \
  --comparison-output-dir artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p34_step5_20260331 \
  --skip-aggregate-report
```

成果物:

- `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p34_step5_20260331/2026w11_shadow_comparison.csv`
- `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p34_step5_20260331/2026w12_shadow_comparison.csv`
- `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w11_w13_p34_step5_20260331/2026w13_shadow_comparison.csv`

結果:

- `2026w11`: `delta_roi_proxy_corrected=0.0`, `delta_n_bets=0`
- `2026w12`: `delta_roi_proxy_corrected=0.0`, `delta_n_bets=0`
- `2026w13`: `delta_roi_proxy_corrected=0.0`, `delta_n_bets=0`

判定:

- 差分は3週とも 0 であり、昇格根拠は得られなかった。現時点の主系は現状維持とする。

## 9. 実施内容（Step4 第2ラウンド）

目的:

- 第1ラウンドで不採用だったため、別系統の合成特徴量を再設計して再評価する。

追加した合成特徴量:

- `syn2_conf_tanh = tanh(confidence_gap_zscore_race)`
- `syn2_predz_over_rankgap = pred_proba_zscore_race / (abs(rank_gap) + 1.0)`
- `syn2_market_stress = race_implied_prob_std * race_odds_cv`
- `syn2_tm_conf_cross = tm_score_zscore * confidence_gap`
- `syn2_value_pressure = confidence_gap / (abs(odds_t30_log) + 1.0 + 1e-6)`

成果物:

- 設定: `artifacts/feature_exploration/synthetic_ab_t67_w13_round2/20260331-011841/meta_model_t67_w13_syn2.toml`
- 結果: `artifacts/feature_exploration/synthetic_ab_t67_w13_round2/20260331-011841/single_column_screening_20260331-011849.csv`

結果:

- `syn2_conf_tanh`: `delta_roi_proxy_corrected=-0.0567784765897974`（採用候補）
- `syn2_predz_over_rankgap`: `-0.037735849056603765`（採用候補）
- `syn2_market_stress`: `-0.027942497753818518`（採用候補）
- `syn2_tm_conf_cross`: `-0.017960812772133572`（採用候補）
- `syn2_value_pressure`: `+0.13207547169811318`（不採用）

判定:

- 5特徴量中 4特徴量を shadow 比較対象として採用する。

## 10. 実施内容（Step5 追加: `w01`〜`w13` 比較）

目的:

- 3週比較だけでは頑健性が不足するため、`2026w01`〜`2026w13` の13週で比較する。

shadow 設定:

- `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13_shadow_syn2_round2.toml`
- 採用候補4特徴量を有効化し、`syn2_value_pressure` のみ `drop_columns` で除外。

成果物:

- `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w01_w13_p34_round2_20260331/`

集計結果:

- 13週中 12週: `delta_roi_proxy_corrected=0.0`
- 1週（`2026w08`）のみ: `delta_roi_proxy_corrected=+0.625`（`n_bets` は `-1`）
- 平均 `delta_roi_proxy_corrected`: `+0.04807692307692308`
- `delta_n_bets` 合計: `0`

判定:

- 単発改善は確認したが、改善週の再現性が不足しているため主系昇格は保留とする。

## 11. 次ステップ

1. [x] `2026w08` だけが改善した原因（対象レース構成・オッズ帯・特徴量分布）を分解し、再現可能条件を抽出する。
2. [x] `syn2_conf_tanh` など採用候補4特徴量に対して、係数安定性（fold ごとの寄与方向）を追加検証する。
3. [x] 再現条件が確認できた候補のみ、再度 `w01`〜`w13` shadow 比較を実施する。

## 12. `2026w08` 改善要因の分解

比較結果:

- `2026w08` は primary 4 BET（ROI 1.875）に対して shadow 3 BET（ROI 2.5）で、`delta_roi_proxy_corrected=+0.625`。
- 差分チケットは 1 件のみである。

差分チケット:

- race/horse: `202602220903` / `5`
- primary: 採択（`pred_return=-0.6912910702145323`）
- shadow: 非採択（`pred_return=-0.702219...`）
- 閾値: `-0.6913088396024815`
- 判定: primary は閾値をわずかに上回るが、shadow はわずかに下回るため除外された。
- 収支影響: 当該チケットは負け（`profit_confirmed=-100`）であり、除外により週次 ROI が改善した。

補足:

- `w01`〜`w13` のうち差分チケットが発生した週は `w03` と `w08` のみである。
- `w03` は shadow 側で 1 BET 増えたが、週次 `roi_proxy_corrected` は両系とも 0.0 で差分が顕在化しなかった。

解釈:

- 今回の改善は、しきい値近傍（境界）チケットの採否反転に起因する単発効果である。
- 構造的改善（複数週で一貫して同方向に改善）とは判定できない。

## 13. fold ごとの寄与方向安定性（採用候補4特徴量）

実施内容:

- shadow/primary の `pred_return` 差分（`delta_pred_return`）を目的変数とし、各 fold で 4 特徴量を標準化した線形回帰係数を算出した。
- 成果物:
  - `artifacts/feature_exploration/synthetic_ab_t67_w13_round2/fold_stability_20260331/fold_direction_stability.csv`
  - `artifacts/feature_exploration/synthetic_ab_t67_w13_round2/fold_stability_20260331/fold_direction_aggregate.csv`

集計結果:

- `syn2_tm_conf_cross`: `pos 5 / neg 0`（安定度 `1.0`）
- `syn2_predz_over_rankgap`: `pos 4 / neg 1`（安定度 `0.8`）
- `syn2_market_stress`: `pos 4 / neg 1`（安定度 `0.8`）
- `syn2_conf_tanh`: `pos 2 / neg 3`（安定度 `0.6`、符号不安定）

判定:

- `syn2_conf_tanh` は寄与方向が不安定であり、再比較時は除外対象とする。
- 残り 3 特徴量（`syn2_tm_conf_cross` / `syn2_predz_over_rankgap` / `syn2_market_stress`）を stable 候補とする。

## 14. stable3 特徴量での再 shadow 比較（`w01`〜`w13`）

実施内容:

- 追加設定: `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13_shadow_syn2_stable3.toml`
  - `drop_columns = ["syn2_conf_tanh", "syn2_value_pressure"]`
- 比較実行:
  - 出力先: `artifacts/monitoring/mvp_weekly/shadow_comparison/runs/2026w01_w13_p34_round2_stable3_20260331/`

集計結果:

- 非ゼロ差分週: `2026w08` のみ（`delta_roi_proxy_corrected=+0.625`, `delta_n_bets=-1`）
- 13週平均 `delta_roi_proxy_corrected`: `+0.04807692307692308`
- `delta_n_bets` 合計: `0`
- Round2（4特徴量）時の 13 週比較と同一の結論である。

最終判定:

- stable3 へ絞っても改善は `2026w08` 単発に留まるため、主系昇格は引き続き保留とする。
