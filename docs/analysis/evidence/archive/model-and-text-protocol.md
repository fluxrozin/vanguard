# Vanguard モデル選定・テキスト特徴量プロトコル（2026-03-08）

> 移行中注記: 本書の統合先は `docs/spec/methodology-and-metrics.md` である。最新の正本は統合先を参照すること。
> 旧参照読み替え: 本書内の `docs/analysis/*` および `docs/architecture/*` 参照は履歴表記である。現行正本は以下へ読み替えること。
>
> - `docs/analysis/next-actions.md` -> `docs/guide/execution-backlog.md`
> - `docs/analysis/operations-guide.md` -> `docs/guide/operations-guide.md`
> - `docs/analysis/roadmap.md` -> `docs/guide/strategy-and-roadmap.md`
> - `docs/analysis/model-and-text-protocol.md` / `docs/analysis/feature-dictionary.md` -> `docs/spec/methodology-and-metrics.md`
> - `docs/architecture/system-design.md` -> `docs/spec/system-design.md`
> - `docs/architecture/api-contract.md` / `docs/architecture/data-platform-design.md` -> `docs/spec/api-and-data-contract.md`
> - `docs/architecture/betting-optimization-design.md` -> `docs/spec/optimization-design.md`
> - `docs/architecture/webui-guide.md` -> `docs/spec/webui-guide.md`

## 1. 目的

本プロトコルは、Vanguardにおける予測器の選定を属人的判断から切り離し、再現可能な手順で実施するための標準手順書である。
テキスト特徴量（`race_comments_features` 由来）の評価・運用規約も本書で一元管理する。

## 2. 入力と前提

- データソース: PostgreSQL（事前入手可能データのみ）
- 特徴量生成: `build_features()` の出力を正本とする
- 学習方式: Walk-Forward（時系列順）
- 評価窓: `2024-2025` と `2023-2024`
- オッズ時点整合:
  - `race_entries.odds` は確定オッズであり、因果整合な評価では使用禁止とする。
  - 学習・評価・執行で使うオッズは、`race_entries.odds_anomaly` の `snapshots.t6`（発走30分前スナップショット）を正本として使用する。
  - 当該時点のオッズが欠損するレースは、`odds_time_series_dependent` 評価から除外する。
  - ただし時系列オッズが過去1年分のみの場合、長期窓は確定オッズを参考評価として許容する。
  - 参考評価値は補正係数を適用した `roi_proxy_corrected` を併記し、生値のみで採否を決めない。

### 2.1 長期評価の補正方針（確定オッズ利用時）

- 目的:
  - 時系列オッズ不足下でも、長期窓の傾向確認を継続する。
- 手順:
  1. 重複期間で `roi_t30`（因果整合）と `roi_confirmed`（確定オッズ）を同時算出する。
  2. `correction_factor = roi_t30 / roi_confirmed` を推定する。
  3. 長期窓の参考ROIに `roi_proxy_corrected = roi_confirmed_long * correction_factor` を適用する。
- ガード:
  - 補正係数はローリング更新し、急変時は下限側へクリップする。
  - 研究段階の採択判定は `roi_t30` 系を正本とする。
  - 運用段階の Go/No-Go 判定は `roi_proxy_corrected`、`max_drawdown`、`n_bets` の運用ゲートを正本とする（`docs/analysis/operations-guide.md` 参照）。

方針注記:

- 本プロトコルは `T-30` 正本を維持する。
- 採用ゲート閾値（`n_bets>=150` を含む）は据え置く。

## 3. 候補モデル集合

最低限、以下を比較対象とする。

1. `LightGBM binary`（`run_walk_forward`）
2. `LightGBM ranking`（必要時）
3. `CatBoost`（必要時）

比較時は、特徴量セット・戦略設定・評価窓を固定すること。

## 4. キャリブレーション選定

- 候補: `isotonic` / `platt` / `none`
- 実装位置: fold内で学習後に確率補正を適用する
- 判定観点:
  - `mean_logloss_calibrated`
  - calibration curve の歪み
  - 下流戦略への差し戻しROI

## 5. 最適化探索空間

`LightGBM` の探索範囲は以下を標準とする。

- `num_leaves`: 15-63
- `max_depth`: 4-8
- `min_child_samples`: 30-150
- `learning_rate`: 0.01-0.1（log）
- `subsample`: 0.6-1.0
- `colsample_bytree`: 0.3-1.0
- `reg_alpha`: 0.01-10.0（log）
- `reg_lambda`: 0.1-50.0（log）
- `n_estimators`: 300-900

## 6. 評価プロトコル（2段）

### 6.1 Stage A: 予測品質スクリーニング

- 目的関数: `mean_logloss_calibrated`
- 窓統合スコア:
  - `score = 0.6*ll_2024_2025 + 0.4*ll_2023_2024 + 0.2*abs(ll_2024_2025-ll_2023_2024)`
- 成果物:
  - `artifacts/model_opt/model_trials.csv`
  - `artifacts/model_opt/best_model_config.toml`

### 6.2 Stage B: 戦略差し戻し評価（必須）

- Stage A 上位候補を `profitability_runner` に反映する
- 判定指標:
  - `roi_slippage_3pct`
  - `max_drawdown`
  - `n_bets`
  - `sharpe_ratio`
- 2窓同時成立しない候補は棄却する

### 6.3 Stage A' : ROI Proxy 学習（フェーズ4.5）

- 目的:
  - `logloss` 単独最適化で失われる収益エッジを、学習段階で保持する。
- 方式（段階導入）:
  1. `sample_weight` 版（先行実装）
  2. custom objective 版（必要時）
- 重みの基本形（推奨）:
  - `weight_i = y_i * (sqrt(odds_i) - 1) + (1 - y_i)`
  - 代替として `log1p(odds_i)` 版を比較し、安定性が高い方を採用する
- 安定化ルール:
  - 高オッズ側の極端値をクリップする（例: `odds_cap` を設定）
  - fold 内で重み分布を標準化し、試行間のスケール差を抑える
  - 期間・窓で重み分布を監査し、特定月への過集中を禁止する
- 判定:
  - Stage A の `mean_logloss_calibrated` 悪化を許容し得るが、Stage B の ROI 指標改善を必須とする

### 6.4 Stage B' : Optuna 内 2段E2E 最適化（フェーズ4.5）

- 1 trial で以下を直列実行する。
  1. Walk-Forward OOF 生成
  2. 固定戦略で差し戻しシミュレーション
  3. `selection_score` 返却
- 返却スコア:
  - `betting-optimization-design.md` の基本式を使用する
- 計算量対策:
  - Fail-Fast（初期検証）では pruning を無効化し、ROI 改善 trial の誤剪定を回避する
  - 本格探索段階で `trial.report()` + `MedianPruner` を段階導入する
  - 早期試行は `n_startup_trials` を設け、過剰 pruning を回避する
- 制約:
  - 戦略パラメータは固定し、予測器側のみ探索する（寄与分離のため）
  - 2窓で制約違反（DD / bets）がある trial は即棄却する
  - `calibration_method` は固定しない。`none/platt/isotonic` を探索して最適値を選ぶ

### 6.5 Stage C : 執行判定メタモデル（任意拡張）

- 目的変数:
  - `is_profitable_bet`（当該オッズで期待値正か）
- 入力候補:
  - `pred_proba`, `implied_prob`, `odds`, `sc_only` 関連特徴
- 不均衡対策:
  - `is_unbalance=True` または `class_weight` を必須検討とする
  - 閾値最適化は PR 曲線（または期待値曲線）で実施する
  - 必要時に Focal Loss を追加比較する
- 運用:
  - 既存の No-Bet / ドメインガードをベースラインに置く
  - メタモデルは A/B 比較で優位な場合のみ採用する

### 6.6 フェーズ4.5 実測サマリ（2026-03-08）

- 実装:
  - `sample_weight` 版 ROI Proxy（`none/linear/sqrt`）を `run_walk_forward()` に導入済み。
  - train-only 重み適用、`max_odds_clip`、fold内平均1.0正規化を実装済み。
- 2024-2025 感度（基準: `none`）:
  - `linear clip=20/30/40` は `clip` 増加に伴い ROI 改善幅が単調増加。
  - `linear clip=40`: ROI 絶対値が最大（`roi3_best=0.7206`）。
  - `sqrt clip=40`: ROI は `linear clip=40` に劣るが、`delta_roi / delta_logloss` 効率は最大（`15.538`）。
- 2023-2024 Fail-Fast:
  - `linear clip=40` で ROI 改善方向（`delta_roi3=+0.1287`）を確認。
- 結論:
  - 仮説（Logloss と ROI の乖離）は2窓で再現した。
  - ただし採用ゲート（`roi_slippage_3pct >= 1.00`）未達のため、次段 `T4.5-02` へ進む。
- 参照:
  - `docs/analysis/evidence/phase45/roi-proxy-sensitivity.md`

### 6.7 T4.5-02 実測サマリ（2026-03-09, 2024-2025 Fail-Fast）

- 実装済み:
  - `model_reoptimizer.py` に `objective_mode=e2e` と `single_window` を追加した。
  - `min_child_weight` を探索空間へ追加した。
  - trial 内で `Walk-Forward -> 固定戦略差し戻し` を実行し `selection_score` を最適化した。
- 結果比較:

| setting              | trials | best objective | roi3_best | selection_score | best calibration |
| -------------------- | -----: | -------------: | --------: | --------------: | ---------------- |
| linear clip=40 (E2E) |     20 |      -572.5047 |    0.8546 |          0.1932 | none             |
| sqrt clip=40 (E2E)   |     30 |      -510.5898 |    0.9784 |          0.1945 | isotonic         |

- 判断:
  - `sqrt clip=40` は `linear clip=40` より明確に改善し、重みなし baseline（約0.93）を超過した。
  - 一方で採用ゲート `roi_slippage_3pct >= 1.00` は未達である。
  - ROI Proxy 下で `calibration=none` を固定する規約は採用しない。`none/platt/isotonic` を都度探索する。
- 次工程:
  - `sqrt clip=40 + isotonic` の最良設定を `2023-2024` 窓へ外挿し、方向再現を確認する。
- 参照:
  - `docs/analysis/evidence/phase45/e2e-branch-report.md`

### 6.8 T4.5-02 外挿結果（2026-03-09, 2023-2024）

- 設定:
  - `sqrt clip=40 + isotonic`（2024-2025 E2E 最良を固定）
- 実測:
  - `roi_slippage_3pct_best=0.8441`
  - `selection_score=0.1878`
  - `max_drawdown=-0.0162`
  - `n_bets=1538`
  - `decision=FAIL`
- 判断:
  - baseline（約0.8518）を下回り、2窓同時成立が崩壊した。
  - T4.5-02 は探索段階として完了し、Vanguard の次アクションは `T4.5-03` へ移行する。
- 参照:
  - `docs/analysis/evidence/phase45/e2e-branch-report.md`

### 6.9 T4.5-03 E2E拡張結果（2026-03-09, 2024-2025）

- 変更:
  - `meta_model_optimizer.py` を「メタモデル本体 + 執行トリガー同時探索」に拡張した。
  - `build_meta_dataset.py` へレース文脈特徴を追加した（`race_confidence_gap_max`, `race_implied_prob_std`, `race_odds_cv` など）。
  - テキスト特徴の連携規約は本書 §13「T4.5-03同期ルール」に従う。
  - `trigger_topk_max=5`, `daily_top_ratio_max=0.40` を探索可能化した。
  - `daily_top_ratio` では絶対閾値を固定（`threshold=-0.99`）し、相対評価を独立させた。
  - `max_bets_per_race` を trial 探索対象（`1..3`）へ追加した。
- 実測:

| run   | 主要変更                            | roi3_best | best_n_bets | max_n_bets | 判定              |
| ----- | ----------------------------------- | --------: | ----------: | ---------: | ----------------- |
| Run-A | 文脈特徴 + 網拡張                   |    1.1424 |         108 |        110 | ROI改善、件数未達 |
| Run-B | 閾値分離 + `max_bets_per_race` 探索 |    1.3274 |         108 |        108 | ROI改善、件数未達 |

- 判断:
  - `roi_slippage_3pct` は採用ゲートを超える trial を多数確認できる。
  - 一方で `n_bets>=150` は 50 trial 中 0 件であり、執行パラメータ緩和のみでは未達である。
  - 次工程は OOF 入力期間を拡張し、メタデータセットの実効日数不足を解消した上で再探索する。
- 参照:
  - `docs/analysis/evidence/phase45/t503-e2e-expansion-report.md`

### 6.10 T4.5-03 再探索前チェック（強化版）

再探索を開始する前に、以下を満たさない設定は実行対象から除外する。

1. `betting-optimization-design.md` の券種選抜ロジックと同一の執行ルールであること。
2. テキスト特徴の扱いが本書 §13「T4.5-03同期ルール」と一致すること。
3. `E-15` を参照し、`n_bets>=150` 未達の原因を「候補母集団不足」として扱うこと。
4. 実行後に `roadmap.md` と `README.md` の証跡表（`E-15`）を更新し、結論文を一致させること。

### 6.11 T4.5-03 長期窓ゲート判定（補正係数適用, 2026-03-09）

- 実施:
  - 補正係数推定は `ratio_days_used=10` へ拡張し、保守係数を `correction_factor_conservative=1.1277` とした。
  - 長期窓は `build_meta_dataset.py --force-predictions-odds-fallback` で `predictions.odds` を `odds_t30` 代理として評価した。
  - 評価設定は `threshold=-0.8`, `trigger_mode=absolute`, `max_bets_per_race=3`, `slippage=3%` に固定した。
- 実測:
  - `n_bets_long=1426`（件数ゲート達成）
  - `roi_confirmed_long=0.8299`
  - `max_drawdown=-0.2555`
  - `roi_proxy_corrected=0.9359`（`0.8299 * 1.1277`）
- 判断:
  - `n_bets_long>=150` は達成したが、`roi_proxy_corrected>=1.00` は未達である。
  - `max_drawdown` も許容上限（`-0.20`）を下回るため、現時点の Vanguard 採用ゲートは No-Go とする。
- 参照:
  - `docs/analysis/evidence/phase45/t503-e2e-expansion-report.md`

### 6.12 T4.5-03 長期窓E2E再最適化（補正後ROI目的, 2026-03-09）

- 変更:
  - `meta_model_optimizer.py` に `roi_correction_factor` と `use_corrected_roi_for_objective` を追加した。
  - ペナルティ係数（`n_bets`, `max_drawdown`, `roi3` 不足）を設定化し、長期窓で重罰化した。
  - 長期代理データ専用設定 `meta_model_optimizer_t503_proxy_long_2023_2025.toml` を新設した。
- 実測（60 trial）:
  - best: `trigger_mode=race_top1`, `threshold=-0.8926`, `max_bets_per_race=1`
  - `best_n_bets=931`
  - `best_max_drawdown=-0.1513`
  - `best_roi3=0.8598`
  - `best_roi3_corrected=0.9696`
  - `roi3_corrected>=1.00` 達成 trial は `0/60`
- 判断:
  - 件数・DDは満たせるが、補正後ROIの最終ゲート `>=1.00` に届かない。
  - 現行探索空間では Vanguard 採用は No-Go とする。
- 参照:
  - `docs/analysis/evidence/phase45/t503-e2e-expansion-report.md`

### 6.13 T4.5-03 探索空間再設計結果（オッズ制約導入, 2026-03-09）

- 変更:
  - `meta_model_optimizer.py` に `min_odds/max_odds` の探索軸を追加した。
  - `threshold` 探索を `[-0.98, -0.75]` に再設計した。
  - 長期代理データ向け v2 設定（80 trial）を追加した。
- 実測（best trial #63）:
  - `trigger_mode=race_top1`
  - `threshold=-0.7894`
  - `min_odds=3.5`, `max_odds=75.0`
  - `n_bets=340`
  - `max_drawdown=-0.0230`
  - `roi3_corrected=1.1154`
- 集計:
  - `roi3_corrected>=1.00`: `32/80`
  - `max_drawdown>=-0.20`: `74/80`
  - `n_bets>=150`: `74/80`
- 判断:
  - 長期代理データ固定の最適化において、採用ゲート同時成立解を確認した。
  - 次段は再現性確認（seed差分/期間差分）である。
- 参照:
  - `docs/analysis/evidence/phase45/t503-e2e-expansion-report.md`

### 6.14 T4.5-03 再現性検証結果（seed差分 + 期間ロール差分, 2026-03-09）

- 固定条件:
  - Trial #63 を固定（`threshold=-0.7894`, `min_odds=3.5`, `max_odds=75.0`, `trigger_mode=race_top1`）。
  - 補正係数 `1.1277085507263416` を適用する。
- Seed差分（5 seed）:
  - `roi3_corrected`: `1.1154 .. 1.1594`
  - `n_bets`: `317 .. 340`
  - `max_drawdown`: `-0.0230 .. -0.0197`
  - 全seedで `roi3_corrected>=1.00` / `n_bets>=150` / `max_drawdown>=-0.20` を同時達成した。
- 期間ロール差分（四半期）:
  - `2024Q4`: 平均 `roi_corrected=1.1118`（最小 `1.0849`）
  - `2025Q1`: 平均 `roi_corrected=1.1609`（最小 `1.1371`）
- 判断:
  - 乱数差分と期間差分の双方で採用ゲートを維持し、過剰適合リスクは限定的である。
  - Vanguard の `T4.5-03` は長期代理データ運用として Go とする。
- 参照:
  - `docs/analysis/evidence/phase45/t503-e2e-expansion-report.md`

### 6.15 T4.5-03 開発者引継ぎメモ（実行手順付き）

本節は、次担当者が同一結果を再現し、運用前チェックへ進むための手順を固定化したものである。

- 最終採用候補（固定値）:
  - `trigger_mode=race_top1`
  - `threshold=-0.789406157783374`
  - `min_odds=3.5`, `max_odds=75.0`
  - `max_bets_per_race=1`
  - `roi_correction_factor=1.1277085507263416`
  - LGBM: `n_estimators=742`, `learning_rate=0.03455485537351089`, `max_depth=2`, `num_leaves=17`, `min_child_samples=82`, `subsample=0.9754309624729287`, `colsample_bytree=0.7122890644247533`, `reg_alpha=2.07391923377825`, `reg_lambda=1.446985533110019`
- 再現実行順:
  1. 長期代理データ作成（必要時）
     - `uv run python -m vanguard.analysis.build_meta_dataset --predictions-path "<long_oof_predictions.csv>" --output-path "artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.csv" --summary-path "artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.summary.json" --config "configs/backtest/profitability_estimation_stage2_operation_neutral_hold_v57_text_sc_only_long_oof_2023_2025.toml" --force-predictions-odds-fallback`
  2. 最適化再実行
     - `uv run python -m vanguard.analysis.meta_model_optimizer --config "configs/backtest/meta_model_optimizer_t503_proxy_long_2023_2025_v2.toml"`
  3. fixed候補の seed差分検証
     - `uv run python -m vanguard.analysis.meta_model_runner --config "configs/backtest/meta_model_t503_proxy_long_best63_seed42.toml"`（seedを `7/21/84/168` へ切替）
  4. 四半期集計
     - `artifacts/meta_model_robustness/t503_best63_robustness_20260309/` の `quarter_summary_aggregate.csv` を確認する。
- 主要成果物:
  - 最適化: `artifacts/meta_model_opt/meta_model_optimizer_t503_proxy_long_2023_2025_v2/20260309-125652`
  - seed集計: `artifacts/meta_model_robustness/t503_best63_robustness_20260309/seed_summary.csv`
  - 四半期集計: `artifacts/meta_model_robustness/t503_best63_robustness_20260309/quarter_summary_aggregate.csv`
- 判定ルール（再実行時）:
  - 全seedで `roi3_corrected>=1.00`、`n_bets>=150`、`max_drawdown>=-0.20` を満たすこと。
  - 四半期の `roi_corrected` が単一期間依存にならないこと（少なくとも全四半期で `1.00` 近傍以上）。

## 7. 採用判定ルール

1. Stage Aで上位でも、Stage BのROIが悪化する候補は不採用とする。
2. 2窓のうち片側のみ成立する候補は不採用とする。
3. `max_drawdown` / `min_bets` 制約違反は即棄却とする。
4. 多目的最適化は探索可視化にのみ利用し、最終採用は単一ゲートで決定する。

## 8. 監査と説明責任

- 重要度監査は Gain のみでなく、Permutation / SHAP を必須とする。
- 監査対象特徴量は Gain 上位を母集合として抽出する。
- ドキュメントには以下を明記する。
  - どの特徴が一貫して効いたか
  - どの窓で寄与が不安定か
  - 不採用判断の理由

## 9. 実装対応ファイル

- 学習本体: `src/vanguard/analysis/model.py`
- 実行ランナー: `src/vanguard/analysis/profitability_runner.py`
- 再最適化CLI: `src/vanguard/analysis/model_reoptimizer.py`
- テキスト特徴ローダー: `src/vanguard/analysis/data_loader.py`
- テキスト特徴生成: `src/vanguard/analysis/features.py`
- テキスト監査CLI: `src/vanguard/analysis/text_leak_auditor.py`
- Embedding研究トラック: `src/vanguard/analysis/meta_model_runner.py`
- 設計書: `docs/analysis/evidence/phase4/model-reoptimization-design.md`
- 実行結果: `docs/analysis/evidence/phase4/model-reoptimization-report.md`

## 10. 実装タスク分解（優先順）

### T4.5-01: ROI Proxy 重み付き学習（最優先）

- 変更対象:
  - `src/vanguard/analysis/model.py`
  - `src/vanguard/analysis/model_reoptimizer.py`
- 実装:
  - `sqrt` / `log1p` の重み方式を切替可能にする
  - `odds_cap`, `weight_scale`（標準化）を設定化する
- 受入条件:
  - 2窓で `roi_slippage_3pct` がベースライン以上
  - `max_drawdown` / `min_bets` 制約を満たす

### T4.5-02: E2E 2段最適化 + Pruner

- 変更対象:
  - `src/vanguard/analysis/model_reoptimizer.py`
- 実装:
  - Trial 内 `OOF -> fixed strategy rollback` を実行
  - Fail-Fastは pruning 無効で実行し、本格探索で `MedianPruner` と `trial.report()` を実装
- 受入条件:
  - `2024-2025` と `2023-2024` で `roi_slippage_3pct` の方向再現を確認
  - 採用候補の ROI 指標が baseline（約0.93）以上
  - 最終採用は `roi_slippage_3pct >= 1.00` 達成を必須とする

### T4.5-03: 執行判定メタモデル（限定導入）

- 変更対象:
  - `src/vanguard/analysis/profitability_runner.py`
  - 新規 `src/vanguard/analysis/bet_meta_model.py`（必要時）
- 実装:
  - `is_profitable_bet` 学習データ生成
  - 不均衡対策 + 閾値最適化を実装
- 受入条件:
  - 既存ルールベースに対する A/B で `selection_score` 改善
  - 改善が片窓のみの場合は不採用
  - `roi_slippage_3pct >= 1.00` を2窓同時に満たすこと
- 現在地:
  - 長期代理データ固定の探索再設計で `roi_proxy_corrected>=1.00`・`n_bets>=150`・`max_drawdown>=-0.20` の同時成立を確認した。
  - 次ステップは本番運用前チェック（発注制約、日次停止ルール、運用コスト）である。

## 11. テキスト特徴量プロトコル

### 11.1 対象特徴

- `sc_*`（stable_comment）
- `ta_*`（training_analysis）
- `gap_confidence_vs_training`
- 分離列: `kb_sc_*` / `nk_sc_*`

### 11.2 評価プロトコル

#### アブレーション順序

1. `all`
2. `sc_only` / `ta_only` / `gap_only`
3. `sc_only + 部分追加`
4. `kb_only` / `nk_only` / `kb_nk_split`
5. 長期外挿（例: 2020-2025）

#### 判定

- 2窓（2023-2024 / 2024-2025）同時に baseline 超過しない場合は不採用
- 長期外挿の単独優位は採用根拠にしない

### 11.3 重要度監査

- Gain / Permutation / SHAP の3軸を必須とする
- 監査結果は `feature_importance*.csv` 系に保存する
- 判断原則:
  - SHAPで局所寄与が高い特徴は、Gain低位でも即除外しない
  - Permutation単独での負値は「相互作用あり」を疑う

### 11.4 時点監査ポリシー

本データは事後収集であるため、`updated_at` を時点リーク判定キーとして使う監査は **不適用** とする。

- `updated_at` 監査は参考値扱いとする
- 公開時点監査を有効化する条件:
  - コメント取得時刻（または発走前スナップショット時刻）を別カラムで保持
  - その時刻を基準に再監査を実施

### 11.5 運用判定

- 現時点の採用設定は `sc_only` を維持する
- `kb/nk` 分離は再評価候補として保持する
- 再最適化後の差し戻しで悪化した設定は採用しない

## 12. コメントEmbedding（PCA）研究トラック

コメント情報のベクトル化は完了済みであり、研究トラックでの評価結果を基に本番候補へ昇格済みである。
引き続き、追加改良は研究トラックで実施し、運用設定は固定して差分監査すること。

- 実装方針:
  - `race_comments_embeddings` をキー結合し、`embedding_vector` を取得する。
  - 各Walk-Forward Foldで「訓練データのみ」を用いてPCAをfitする（リーク防止）。
  - 変換後の `emb_pca_*` を第2段メタモデルへ追加し、Delta ROI/Delta Loglossを観測する。
- 実行設定:
  - `configs/backtest/meta_model_t503_weekly_operation_emb_pca_research.toml`
  - `[text_embedding]` を `enabled = true` で使用し、`n_components` と `target_column` を明示する。
  - Fail-Fastスイープは `uv run task analysis:embedding-pca-sweep -- --config <base_config> --baseline-run-meta <run_meta.json> --include-no-sc-variant` を使用する。
  - seed頑健性検証は `uv run task analysis:embedding-seed-validation -- --config <base_config> --baseline-run-meta <run_meta.json>` を使用する。
- 判定条件:
  - 本番反映は `2窓同時改善`、`seed再現`、`コスト控除後プラス` を満たす場合のみ許可する。

### 12.1 採用結果（2026-03-18 更新）

`kb_training_brief` の Embedding-PCA16 は、`T4.5-03` の最終最適化で採用ゲートを満たしたため、
本番トラック（週次運用設定）へ昇格した。
その後 E-22（DM/TM+burden Stage 2 統合）を経て、現行の本番設定は以下に移行済みである。

- 現行本番設定（第2段・2026-03-24 合議 D1〜）:
  - `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`（`meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1`）
  - 第1段予測は T67 整合メタ CSV（`t67_fsd21_aligned_dm_tm_burden_split_odds.csv`）由来。閾値・帯域は当該 TOML を正とする。
  - 変更経緯: T67 整合データセット再構築と burdon レーン再最適化のうえ、運用合議で主レーンを T67 reopt に採用した。証跡: `docs/analysis/evidence/council-d1-d2-meta-lane-20260324.md`。
- 旧本番設定（監査・週次 shadow 用・2026-03-18〜2026-03-23）:
  - `configs/backtest/meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`（`meta_model_t503_weekly_operation_emb_training_dm_tm_burden_v1`）
  - `threshold = -0.754451197680808`
  - `min_odds = 5.0`, `max_odds = 43.0`
  - `correction_factor_reference = 1.0`
  - 変更経緯: E-22 で DM/TM マイニング予測と物理負荷比率を Stage 2 に統合し、全ゲート Pass で本番昇格した。E-23 で Split Odds Architecture 導入により `correction_factor_reference = 1.0` に再ベースライン化した。
- 旧設定（参考）:
  - `configs/backtest/meta_model_t503_weekly_operation_emb_training.toml`（`meta_model_t503_weekly_operation_emb_training_v2`）
  - `threshold = -0.8564203281122159`、`min_odds = 5.1`、`max_odds = 37.0`
- 採用根拠:
  - 全期間 `roi_proxy_corrected >= 1.00`、`n_bets >= 150`、`max_drawdown >= -0.20` を同時達成した。
  - `p20_weekly_bets` 制約を導入し、実運用妥当性を `weekly_bets_quantile_floor = 2.0` で固定した。
- 運用ガード連携:
  - 週次 `operation_recommendation`（`continue/shrink/stop`）を実行側で自動反映し、
    `recommended_bet_size_scale` を `fixed_bet_amount` へ乗算する。

## 13. T4.5-03同期ルール（メタモデル連携）

`T4.5-03` では、テキスト特徴を単体で再拡張するのではなく、`sc_only` を「直交アルファ」としてメタモデルへ連携する運用を正本とする。

- 連携方針:
  - 第1段の `sc_only` 出力を保持し、`build_meta_dataset.py` でメタデータセットへ結合する。
  - 第2段ではテキスト単独最適化を行わず、`pred_proba`・オッズ系特徴・レース文脈特徴との相互作用で評価する。
- 文脈特徴との同時運用:
  - `race_confidence_gap_max`
  - `race_implied_prob_std`
  - `race_odds_cv`
  - `base_pred_proba_rank`
- 目的:
  - テキスト特徴を「馬単体の補助情報」から「レース文脈の中で有効化されるシグナル」へ再定義する。
  - `n_bets` 不足に対して、過度な閾値緩和ではなく順位分解能の改善で対応する。
- 判定:
  - `sc_only` の寄与判定は、`T4.5-03` の E2E 結果（ROI/DD/bets）を優先する。
  - テキスト特徴だけの局所改善は採用根拠にしない。

### 13.1 引継ぎ追記（T4.5-03 採用候補確定後）

- 現行採用候補（Trial #63固定）では、`sc_only` を追加拡張せず維持する。
- 理由:
  1. `min_odds/max_odds` と閾値再設計で採用ゲートを満たしており、テキスト側の追加変更は寄与分離を壊すためである。
  2. seed差分・四半期差分でも `roi_corrected` が安定し、テキスト再調整の優先度は低い。
- 開発者への注意:
  - テキスト特徴を変更する場合は、必ず §6.15 と `betting-optimization-design.md` に同時反映し、固定戦略比較（A/B）を実施する。
  - 固定戦略比較なしで `sc_*` 列を追加・削除しないこと。

### 13.2 文書同期チェック（強化版）

`T4.5-03` でテキスト特徴関連を更新する際は、以下を必須とする。

1. 本書の §12.2/§12.3 と入力特徴の説明が一致すること。
2. `betting-optimization-design.md` のガードレール定義と執行判断の説明が矛盾しないこと。
3. `roadmap.md` と同じ採用ゲートおよび運用前チェック語彙（Go/Conditional Go/No-Go）で記述すること。
4. 更新結果を `E-15` へ追記し、`README.md` の証跡表とID一致を保つこと。

結論として、テキスト特徴は「拡張対象」ではなく「固定した直交アルファ」として運用する。
`E-26` で `structured_comment_min` の寄与が再確認されたため、当面は削減ではなく維持を基本とする。

## 14. 証跡概要（統合）

### 14.1 モデル選定

| 証跡ID | テーマ                 | モデル選定への影響                                                                                    |
| ------ | ---------------------- | ----------------------------------------------------------------------------------------------------- |
| E-13   | ROI Proxy 感度検証     | `sample_weight` での目的関数再設計を採用し、`logloss` 単独最適化を補助指標化した。                    |
| E-14   | E2E分岐検証            | `sqrt clip=40` は有望だが外挿不安定であり、単段モデルの限界を確認した。                               |
| E-15   | T4.5-03拡張            | メタモデル + 執行最適化で最終ゲート同時成立を再現し、採用候補を確定した。                             |
| E-16   | 運用ガード実装接続     | SLO閾値を設定/実装へ接続し、停止判定を `run_meta.json` で監査可能な状態にした。                       |
| E-17   | MVP基準ラン            | B条件を固定し、同一コマンド2回再実行で主要指標一致を確認した。                                        |
| E-18   | 帯域別スリッページ仕様 | 一律3%を維持しつつ、`3.5-10/10-30/30+` の帯域別監査仕様とCSVスキーマを定義した。                      |
| E-19   | 長期学習v0再構築       | `odds_t30` 欠損時の確定オッズフォールバックを実装し、`rows_train_long=1,115,195` を確認した。         |
| E-26   | 特徴量探索Step1-4完了  | 単列/グループ ablation により Stage2 特徴量の寄与を定量化し、採用維持/再検証/切り離し候補を固定した。 |

### 14.2 テキスト特徴の位置づけ

| 証跡ID | 要約                                                  | テキスト特徴への示唆                     |
| ------ | ----------------------------------------------------- | ---------------------------------------- |
| E-06   | `sc_only` は単体では限定改善、2窓同時成立は未達。     | 単体最適化でなく補助シグナルとして扱う   |
| E-14   | 単段モデル外挿失速で執行判定の学習化が必要。          | `sc_only` を第2段入力へ連携              |
| E-15   | 再設計後に最終ゲート同時成立、再現性も確認。          | `sc_only` は固定維持、追加改変はA/B必須  |
| E-16   | 停止条件が実装へ接続され監査可能となった。            | テキスト変更時は停止発火率悪化を監査する |
| E-26   | 特徴量探索Step1-4で `structured_comment_min` を検証。 | `sc_*` 最小群は執行寄与が再確認された    |

証跡本文を読む優先順は `E-26 -> E-19 -> E-18 -> E-17 -> E-16 -> E-15` とする。

### 14.3 関連証跡一覧

- `docs/analysis/evidence/phase3/text-feature-evaluation.md`
- `docs/analysis/evidence/phase4/model-reoptimization-report.md`
- `docs/analysis/evidence/phase45/roi-proxy-sensitivity.md`
- `docs/analysis/evidence/phase45/e2e-branch-report.md`
- `docs/analysis/evidence/phase45/t503-e2e-expansion-report.md`
- `docs/analysis/evidence/phase45/operation-guardrail-integration-report.md`
- `docs/analysis/evidence/phase45/mvp-e2e-baseline.md`
- `docs/analysis/evidence/phase45/dynamic-slippage-spec.md`
- `docs/analysis/evidence/phase45/feature-exploration-stage2-ablation-20260318.md`

## 15. レビュー質問テンプレート（統合）

### 15.1 モデル選定レビュー

レビュー時は、以下の問いに Yes/No で回答し、No がある場合は理由と是正案を必ず記録する。

1. 目的関数は採用ゲート（ROI/DD/bets）と整合しているか。
2. 比較対象は同一条件（特徴量・戦略・評価窓）で統制されているか。
3. `best_trial` のパラメータが文書と設定ファイルで一致しているか。
4. `roi3_corrected` がゲートを満たすだけでなく、seed差分でも維持されるか。
5. 単一期間依存（特定四半期のみの利益）になっていないか。
6. 証跡ID（E-xx）と結論文が正本と一致しているか。

#### 15.1.1 レビュー結果の記録フォーマット

- 判定対象: `T4.5-03 Trial #63 固定戦略`
- 判定: `Go / Conditional Go / No-Go`
- 根拠:
  - `roi3_corrected`
  - `max_drawdown`
  - `n_bets`
  - seed差分最悪値
  - 四半期最悪値
- 是正項目（必要時）:
  - 項目 / 担当 / 期限

### 15.2 テキスト特徴変更レビュー

#### 変更前チェック

1. 変更目的は `ROI/DD/bets` の改善に直結しているか。
2. `sc_only` 固定方針を崩す合理的根拠があるか。
3. 変更により固定戦略比較条件が崩れないか。

#### 変更後チェック

1. A/B 比較で固定戦略より改善しているか。
2. 改善は単窓でなく、複数窓で再現しているか。
3. SHAP/Permutation/Gain の3軸で矛盾がないか。
4. `E-15` へ追記し、`README.md` のID対応を更新したか。

### 15.3 運用前チェック連結（MVP暫定候補B）

`configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed.toml` を
「MVP暫定候補B」として固定した後、レビューは運用前チェックへ以下の条件で接続する。

1. 補正係数の週次再較正ルール（乖離閾値・停止条件付き）が定義済みであること。
2. 執行制約の段階開放計画（Phase1固定、Phase2拡張条件）が定義済みであること。
3. テキスト特徴の研究トラックが本番トラックと分離管理されていること。

上記が未整備の場合、モデル指標が採用ゲートを満たしていても判定は `Conditional Go` 以下とする。

#### 15.3.1 MVP暫定候補Bの追加ガード（2026-03-09）

MVP暫定候補Bは採用ゲート値を満たすが、実運用移行判定は **Conditional Go** とする。
理由は、件数余裕・補正係数依存・一律スリッページの3点に追加監査が必要なためである。

1. 件数安定性:
   - 現状 `n_bets=152` は下限達成だが余裕が小さい。
   - 小ロットフォワード監査で累積 `n_bets>=300` を満たすまでは `Go` へ昇格しない。
2. 補正係数依存:
   - 週次再較正を継続し、`8%/12%` ドリフト閾値で降格/停止を運用する。
   - ドリフト時は「モデル劣化」と「市場構造変化」を分離評価する監査メモを必須化する。
3. スリッページ仕様:
   - 一律 `3%` は初期安全値として維持しつつ、次フェーズでオッズ帯別評価を導入する。
   - 仕様詳細は `docs/analysis/evidence/phase45/dynamic-slippage-spec.md` を参照する。
4. 長期学習特徴:
   - 2000年以降の長期データ活用時は、`E-18` の「共通特徴最小セット v0」を使用する。
   - v0 外の特徴は研究トラックでのみ評価し、採用判定の一次根拠に使わない。

### 15.4 運用前チェック質問（統合）

以下は必須質問である。No がある場合は `Go` 判定を禁止する。

1. 補正係数の再推定を週次で実施し、監査ログを残す運用手順があるか。
2. 係数ドリフト閾値超過時にベットサイズ縮小または停止へ遷移する条件が明文化されているか。
3. `race_top1` / `max_bets_per_race=1` のPhase1固定条件と、Phase2開放条件が分離記述されているか。
4. 連敗長・日次損益分布・ベット密度を監視し、停止判断に使うルールがあるか。
5. `sc_only` 以外の研究特徴が本番設定へ混入しない設定検証が実装されているか。
6. 新特徴の採用基準（2窓同時改善、seed再現、コスト控除後プラス）が文書化されているか。
7. 本番トラックは `sc_only` 固定であり、研究特徴が混入しない設定検証が存在するか。
8. Phase1固定運用とPhase2段階開放の切替条件に、テキスト変更が影響する場合の再評価手順があるか。

### 15.5 運用SLO閾値の同期（初期固定値）

レビューでは、運用SLO閾値は `docs/analysis/operations-guide.md` を正本参照とする。
`roadmap.md` §7 は原則記述として扱い、数値の一次管理先にはしない。

- 補正係数ドリフト:
  - `>=8%` で `Conditional Go`
  - `>=12%` または `8%` 超過2回連続で `No-Go`
- 日次停止:
  - 日次損失率 `<=-3%` または連敗 `>=6` で当日停止
- 段階開放（Phase2）開始条件:
  - 直近8週 `roi_proxy_corrected>=1.03`
  - 直近8週 `max_drawdown>=-0.05`
  - 直近8週 `n_bets>=150`（`operations-guide.md` §7 に同じ）

上記閾値と異なる値を使う場合、`operations-guide.md` / 本書 / `betting-optimization-design.md` / `README.md` の同時改訂が完了するまで `Go` 判定を禁止する。
また、券種最適化・UI表示契約に影響する変更は、`docs/spec/optimization-design.md` / `docs/spec/api-and-data-contract.md` / `docs/spec/webui-guide.md` も同時改訂すること。

### 15.6 実装反映ステータス（2026-03-09）

運用SLOは、以下の通り実装へ接続済みである。

1. `meta_model_optimizer.py`:
   - `AcceptanceConfig` で SLO 閾値を読込可能とした。
   - `phase2_unlock_ready` を trial 属性へ保存し、`summary.json` に閾値設定を保存する。
2. `meta_model_runner.py`:
   - `OperationsConfig` を追加し、`[operations]` 設定を読込可能とした。
   - 日次損失率/連敗のサーキットブレーカーをシナリオ評価に適用した。
3. 監査出力:
   - `run_meta.json` に `operation_checks` を保存し、停止発火・停止理由・停止後ブロック件数を監査可能とした。

本節の更新後、判定は「文書整備済み」ではなく「設定反映済み + 実装接続済み + 監査出力済み」を満たすことを必須条件とする。

### 15.7 判定ルール

- `Go`: 15.1-15.4 の必須項目を満たし、正本間で矛盾がない。
- `Conditional Go`: 主要KPIは維持するが、設定検証または同期文書更新に期限付き是正項目が残る。
- `No-Go`: 本番/研究分離ガード未整備、または同期文書と判定理由の不一致がある。

### 15.8 研究トラック継続課題（Phase2以降）

1. 月次で語彙・表現ドリフトを監視し、`sc_only` の寄与低下を検知すること。
2. 研究トラックの再学習は本番トラックと完全分離し、実験IDと成果物を分けること。
3. 本番反映は停止条件と矛盾しないことを確認したうえで実施すること。

### 15.9 MVP暫定候補B期間の凍結ルール（2026-03-09）

MVP暫定候補Bとして運用する期間は、テキスト特徴の本番反映を凍結する。

1. 許可する変更:
   - 研究トラック側の追加検証（本番設定と成果物を分離したもの）
2. 禁止する変更:
   - 本番トラックの `sc_only` 固定を崩す設定変更
   - 動的スリッページ実測前にテキスト特徴で件数補完を狙う変更

### 15.10 実装同期記録（2026-03-09）

研究トラック分離方針は、運用ガード実装と以下の整合を満たした状態で同期済みである。

1. 本番判定ロジック（`meta_model_runner.py`）で停止フラグが出力されるため、研究成果の本番反映時は停止条件との両立確認を必須とする。
2. `run_meta.json` の `operation_checks` を一次参照とし、テキスト変更による停止発火率の悪化がないことを確認する。
3. 研究トラックの評価レポートには、`guardrail_triggered` と `guardrail_reasons` を比較指標として含める。

## 16. M3 同期記録（履歴 + 現在地）

本節は、券種拡張 M3（`quinella/exacta`）に関する「実装完了」と「採用未達」を、
本プロトコルの判定語彙（Go/Conditional Go/No-Go）へ同期するための固定記録である。

### 16.1 実装同期の確定事項

1. 実装同期は完了済みである。
   - `prediction_service.py` / `portfolio_simulator.py` / `milp_selector.py` / `portfolio_optimizer.py`
     の 5 券種対応を反映済みである。
2. API・システム設計との契約同期は完了済みである。
   - `docs/spec/api-and-data-contract.md`
   - `docs/spec/system-design.md`
   - `docs/spec/optimization-design.md`
3. 運用ガイドへの同期は完了済みである。
   - `docs/analysis/operations-guide.md` の O3 進捗ログと暫定運用ルールへ反映済みである。

### 16.2 比較検証の結果（同一データ）

比較成果物は以下を一次参照とする。

- `artifacts/portfolio_opt/m3_compare/comparison_summary.csv`
- `artifacts/portfolio_opt/m3_compare/comparison_legacy_vs_m3_opt_clean.csv`
- `artifacts/portfolio_opt/m3_compare/comparison_by_bet_type_legacy_vs_m3_opt_clean.csv`

主要結果（`legacy` 比）:

1. `m3_opt_clean`（M3 探索 8 trial）は 2 窓とも ROI が劣後した。
2. `max_drawdown` も 2 窓とも悪化した。
3. よって M3 は採用ゲート未達であり、現時点の判定は `No-Go` である。

### 16.3 本プロトコル上の運用判定（2026-03-19 時点）

本書の判定ルール（ROI/DD/bets 同時成立、複数窓再現）に基づき、M3 の**当時判定**を以下に固定する。

1. 判定: `No-Go`（本番昇格不可、2026-03-19 時点）
2. 本番運用:
   - `w_quinella=0`, `w_exacta=0` を維持すること。
3. 研究運用:
   - M3 は研究トラックで継続し、本番配分へ混入しないこと。

### 16.4 再審査条件（昇格条件）

M3 の再審査は、以下の全条件を満たした場合のみ実施する。

1. 2 窓同時に `ROI 非劣後` かつ `max_drawdown 非悪化` を満たすこと。
2. `n_bets` 増加のみを根拠に採用しないこと。
3. 比較結果を `roadmap.md` / `operations-guide.md` / `betting-optimization-design.md` と同時同期すること。

### 16.5 次アクション（研究トラック）

1. `quinella/exacta` の確率・オッズ近似の校正を追加し、近似誤差を縮小すること。
2. M3 探索空間（重み、閾値、オッズ帯）の再設計を行うこと。
3. `legacy` 対比の自動比較レポートを週次運用へ接続し、劣後時に自動差戻しできる状態を作ること。

### 16.6 再検証実施結果（2026-03-20）

16.5 の次アクションに対し、以下を実施済みである。

1. 実施内容:
   - M3 校正データセット作成
   - 馬連/馬単校正器追加（確率・オッズ）
   - 制約付き再最適化（30 trial）
   - `legacy` 比較レポート自動生成
2. 実行コマンド:
   - `uv run task analysis:run-m3-flow -- --jobs 4 --trials 30`
3. 成果物:
   - `artifacts/portfolio_opt/m3_flow/m3_calibration_dataset.csv`
   - `artifacts/portfolio_opt/m3_flow/m3_calibration_dataset_summary.json`
   - `artifacts/portfolio_opt/m3_flow/legacy_equiv/`
   - `artifacts/portfolio_opt/m3_flow/m3_opt_30/`
   - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_comparison.csv`
   - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_comparison.md`
   - `artifacts/portfolio_opt/m3_flow/legacy_vs_m3_by_bet_type.json`
4. 判定要約（`legacy` 比）:
   - `2023_2024`: ROI `+0.0280` だが DD `-0.0150`、利益 `-813,343`、skip `+0.2875`
   - `2024_2025`: ROI `-0.4149`、DD `-0.1117`、利益 `-1,259,754`、skip `+0.3165`
   - 2 窓平均では ROI/DD/skip のすべてで非劣後条件を満たさない。
5. 本プロトコル上の結論（2026-03-20 時点）:
   - 判定は継続して `No-Go` である。
   - 本番は `w_quinella=0`, `w_exacta=0` を維持すること。
   - 次ラウンドは、`no_bet_reason` と券種別寄与の自動分解を先行し、skip 率悪化要因の除去を最優先とする。

### 16.7 Phase 3 完了 + a4-compare 確定（2026-03-30）

E-29 / E-30 により、M3 の判定を以下へ更新する。

1. 実施内容:
   - 合成特徴量 5 個追加（`weather_ord`, `running_style_ord`, `market_consensus`, `odds_deviation`, `weight_per_distance`）
   - 重要度 0 特徴量 4 個除外（`discourse_eval_ord`, `nk_stable_eval_ord`, `nk_training_eval_ord`, `extra_eval_composite`）
   - 7 券種再最適化（100 trial）完了
   - 旧モデル比較（2 窓）完了
   - 5-seed 最終頑健性検証（`0,7,42,123,456`）完了
2. 主要成果物:
   - `artifacts/portfolio_opt/m3_flow_7bt_synthetic/m3_opt_30/`
   - `artifacts/portfolio_opt/m3_flow_7bt_synthetic/legacy_vs_m3_comparison.csv`
   - `artifacts/portfolio_opt/m3_flow_7bt_synthetic/legacy_vs_m3_comparison.md`
   - `artifacts/robustness/unified_opt_t67_fsd21_synthetic_20260330-201829/seed_summary.json`
3. 判定要約:
   - 再最適化 best: `best_score=5.860`
   - 旧モデル比で `2023_2024` / `2024_2025` の両窓で ROI・MaxDD・利益が改善
   - 5-seed 指標: `stability_verdict=STABLE`, `roi.cv=0.0103`, `selection_score.cv=0.0178`
4. 本プロトコル上の現在地:
   - 判定: `Go 判定候補`（最終 Go は週次ドライランと運用監査確認を条件とする）
   - 本番設定: `artifacts/portfolio_opt/best_portfolio_config.toml` を M3 best へ昇格反映済み
5. 同期参照先:
   - `docs/analysis/roadmap.md` §3.1 / §3.3 / §3.8
   - `docs/analysis/operations-guide.md` O3（2026-03-30 夜）
   - `docs/analysis/next-actions.md` §4
   - `docs/README.md` E-29 / E-30
