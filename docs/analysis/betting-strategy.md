# Vanguard 馬券購買戦略選定プロトコル（2026-03-08）

## 1. 目的

Vanguardにおいて、予測確率を実際の購買行為へ変換し、収益とリスクのバランスを最適化するための標準手順を定義する。

## 2. 対象

- 券種: `win` / `show` / `wide`
- 戦略ランナー:
  - `portfolio_simulator.py`
  - `portfolio_optimizer.py`
  - `portfolio_repro_runner.py`

## 3. 最適化の基本式

最適化スコアは以下を基本とする。

`objective = roi_slippage_3pct - λ*dd_penalty + μ*sharpe - ν*turnover_penalty - bets_penalty`

- `dd_penalty = max(0, dd_limit - max_drawdown)`
- `bets_penalty`: `n_bets < min_bets` のとき固定ペナルティ

## 4. 探索パラメータ

### 4.1 執行パラメータ

- 券種配分比（`w_win`, `w_show`, `w_wide`）
- 券種別 EV 閾値
- 券種別オッズ帯（`min_odds`, `max_odds`）
- `max_bet_per_race`, `max_bet_per_day`, `fixed_bet_amount`

### 4.2 No-Bet パラメータ

- `min_race_ev`
- `min_confidence_gap`
- `skip_if_odds_drop_gt`
- `skip_if_volatility_gt`
- `skip_if_feature_missing_rate_gt`

### 4.3 ドメインガード

- `decay_odds5to10_pop4to6` など条件別減衰
- 月・開催場・人気帯など敗北ドメイン由来の制御

## 5. 実行プロトコル

1. 予測器は固定する（寄与分離のため）。
2. 窓ごとに同一探索空間で試行する。
3. `scenario_summary.csv` から `slippage=0.03` 最良ROIを基準評価する。
4. 上位設定を `top3 x 3回` 再実行して再現確認する。

### 5.1 オッズ時点整合ルール（必須）

- `race_entries.odds`（確定オッズ）はバックテストの執行判定に使用しない。
- 使用可能オッズは `race_entries.odds_anomaly` の `snapshots.t6`（発走30分前スナップショット）とする。
- `odds_time_series_dependent` の評価では、当該オッズがないレースを除外する。
- 学習・戦略・監査で同一オッズソースを使い、混在を禁止する。
- 時系列オッズ不足で長期窓を評価する場合は、確定オッズ評価を参考値として併記する。

### 5.2 参考評価の補正運用（長期窓）

- 本判定:
  - `roi_t30`（発走30分前以前オッズ）を採用判定に使う。
- 参考評価:
  - 長期窓は `roi_confirmed` を算出し、補正後の `roi_proxy_corrected` を併記する。
- 補正式:
  - `correction_factor = roi_t30_overlap / roi_confirmed_overlap`
  - `roi_proxy_corrected = roi_confirmed_long * correction_factor`
- 出力要件:
  - `portfolio_metrics.csv` と `run_meta.json` に `roi_t30`, `roi_confirmed`, `roi_proxy_corrected` を分離保存する。

## 6. 採用ゲート

- 2窓同時で `roi_slippage_3pct` が基準以上
- 2窓同時で `max_drawdown >= dd_limit`
- `n_bets >= min_bets`
- 再実行の指標差分が許容範囲内

方針注記:

- 採用ゲート閾値（`min_bets` を含む）は据え置く。
- `T-30` 正本を維持し、主運用レーンとして扱う。

### 6.1 重み付き予測器との同期ルール（フェーズ4.5）

- 前提:
  - 予測器側で ROI Proxy 重み付け（`none/linear/sqrt`）を用いる場合、戦略側は当該設定を `run_meta.json` で監査可能にする。
- 比較単位:
  - 戦略比較は同一重み設定内で行う。`linear` と `sqrt` の横比較は「目的関数の違い」として別系列で扱う。
- 暫定運用（実測反映）:
  - `linear clip=40` E2E: `roi3_best=0.8546`（20 trial）
  - `sqrt clip=40` E2E: `roi3_best=0.9784`（30 trial, 現時点最良）
  - `sqrt` 最良 trial は `calibration=isotonic` であり、`none` 固定は行わない
- 採否:
  - 2024-2025 時点では `sqrt` が優勢であったが、2023-2024 外挿で `roi3=0.8441` となり baseline も下回った。
  - よって T4.5-02 系列は本採用しない。
  - 次段は `T4.5-03`（執行判定メタモデル）へ移行する。

### 6.2 評価指標の同期定義（重み付き比較）

- 必須記録:
  - `mean_logloss_calibrated`
  - `roi_slippage_3pct_best`
  - `delta_logloss`（重みなし基準との差）
  - `delta_roi3`（重みなし基準との差）
  - `efficiency = delta_roi3 / delta_logloss`
- 判定優先順位:
  1. 採用ゲート（ROI/DD/bets）
  2. 2窓同時での `delta_roi3 > 0`
  3. 同点時は `efficiency` 高位を優先

### 6.3 T4.5-03 執行最適化の運用更新（2026-03-09）

- 実装更新:
  - `max_bets_per_race` を固定値ではなく探索値として扱う（`1..3`）。
  - `daily_top_ratio` は相対評価モードとして運用し、絶対閾値による事前足切りを適用しない。
  - `race_topk` および `daily_top_ratio` でも race 単位の `max_bets_per_race` 制約を統一適用する。
  - テキスト特徴の扱いは `model-and-text-protocol.md` の「8. T4.5-03同期ルール」を正本とする。
- 実測結果:
  - `roi3_best` は `1.1424 -> 1.3274` まで改善した。
  - `best_n_bets` は `108`、`max_n_bets` は `110` であり、`min_bets=150` は未達である。
- 運用判断:
  - 現在のボトルネックは執行制約ではなく候補母集団不足である。
  - 次段は OOF 入力期間拡張による候補密度の増加を優先する。

### 6.4 T4.5-03 執行同期チェック（強化版）

`T4.5-03` の執行ロジック更新時は、以下を必須とする。

1. `max_bets_per_race` の適用位置（absolute / race_topk / daily_top_ratio）を統一する。
2. `daily_top_ratio` は相対評価であり、絶対閾値による事前足切りを適用しない。
3. `model-and-text-protocol.md` と `roadmap.md` の `n_bets` 判定（`>=150`）と矛盾しないこと。
4. `model-and-text-protocol.md` のテキスト特徴同期ルールと競合する変更を導入しないこと。

### 6.5 T4.5-03 再現性検証結果（2026-03-09）

- 固定戦略:
  - `trigger_mode=race_top1`
  - `threshold=-0.7894`
  - `min_odds=3.5`, `max_odds=75.0`
  - `max_bets_per_race=1`
- seed差分（`7/21/42/84/168`）:
  - `n_bets=317..340`
  - `max_drawdown=-0.0230..-0.0197`
  - `roi3_corrected=1.1154..1.1594`
- 期間ロール（四半期）:
  - `2024Q4` と `2025Q1` の双方で補正後ROIが `1.00` を上回る。
- 判断:
  - 執行ルールは過剰適合の崩壊を示さず、長期代理データ運用として Go とする。

### 6.6 開発者引継ぎ（執行運用）

- 固定運用パラメータ（現行採用候補）:
  - `trigger_mode=race_top1`
  - `threshold=-0.789406157783374`
  - `min_odds=3.5`
  - `max_odds=75.0`
  - `max_bets_per_race=1`
  - `slippage=3%`
- 参照設定:
  - 最適化: `configs/backtest/meta_model_optimizer_t503_proxy_long_2023_2025_v2.toml`
  - 再現用: `configs/backtest/meta_model_t503_proxy_long_best63_seed42.toml`（seed差分版を含む）
- 成果物パス:
  - 最適化結果: `artifacts/meta_model_opt/meta_model_optimizer_t503_proxy_long_2023_2025_v2/20260309-125652`
  - 再現集計: `artifacts/meta_model_robustness/t503_best63_robustness_20260309/`
- 運用前チェック（必須）:
  1. 発注API/ブローカ制約で `min_odds/max_odds` フィルタが同一実装であること。
  2. `race_top1` 選定と `max_bets_per_race=1` の重複制約が矛盾しないこと。
  3. 日次停止ルール（連敗数、日次損失閾値）を別途実運用設定として固定すること。
  4. `run_meta.json` に `roi3`, `max_drawdown`, `n_bets`, `trigger_mode`, `min_odds`, `max_odds` が保存されること。

### 6.7 運用前チェック連結（MVP暫定候補B）

`configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed.toml` を
「MVP暫定候補B」として固定した後、執行フェーズ移行判定は以下3論点を必須条件とする。

1. 補正係数依存リスク:
   - `t30/confirmed` 比の週次再較正を運用タスクとして実装すること。
   - 係数ドリフト閾値超過時に、ベットサイズ縮小または自動停止へ遷移すること。
2. 執行制約による集中リスク:
   - Phase1 は `race_top1 + max_bets_per_race=1` を固定運用とすること。
   - Phase2 の段階開放（例: `race_top2`）はA/Bで事前評価し、閾値達成時のみ解放すること。
3. テキスト特徴の研究トラック分離:
   - 本番トラックは `sc_only` 固定とし、研究特徴は別実験IDで管理すること。
   - 研究特徴の採用条件を `2窓同時改善`、`seed再現`、`コスト控除後プラス` とすること。

判定ルール:

- `Go`: 上記3論点の受入条件をすべて満たす。
- `Conditional Go`: KPI/再現性は満たすが、上記の一部に期限付き是正項目が残る。
- `No-Go`: 週次再較正、停止ルール、または本番/研究分離ガードのいずれかが未整備である。

### 6.8 執行SLO/停止条件（初期固定値）

執行レイヤーは `00:15.6.5` の閾値を実装値として固定し、以下の条件を `run_meta.json` に保存する。

1. 補正係数ドリフト停止:
   - `abs(cf_now - cf_ref) / cf_ref >= 0.08` で縮小運用
   - `abs(cf_now - cf_ref) / cf_ref >= 0.12` で自動停止
   - `0.08` 超過が2回連続でも自動停止
2. 日次停止:
   - 日次損失率 `<= -0.03` で当日新規発注停止
   - 連敗数 `>= 6` で当日新規発注停止
3. Phase2 開始ゲート:
   - 直近8週で `roi_proxy_corrected>=1.03`、`max_drawdown>=-0.05`、`n_bets>=250` を同時達成
4. 停止解除:
   - 自動解除を禁止し、手動解除時に停止理由と承認者を記録する

### 6.9 実装反映記録（2026-03-09）

執行SLO/停止条件は、執行判定エンジンに接続済みである。

- 接続対象:
  - `src/vanguard/analysis/meta_model_runner.py`
  - `src/vanguard/analysis/meta_model_optimizer.py`
- 実装内容:
  1. `evaluate_meta_scenario()` に日次停止条件（損失率/連敗）を追加し、停止後は当日新規ベットを自動抑止する。
  2. 停止時は `guardrail_reasons` と `guardrail_blocked_races` を結果へ記録する。
  3. `manual_resume_required` を設定から読み、`run_meta.json` に保存する。
- 制約:
  - 本リポジトリ内に実ブローカ発注APIは未実装であるため、本反映は「執行判定（ベット選択）レイヤー」で完了とする。
  - 実ブローカ接続時は `run_meta.json` の停止フラグを参照して発注ジョブ起動を抑止すること。

### 6.10 MVP暫定候補Bの運用条件（Conditional Go）

MVP暫定候補Bは `n_bets=152` でゲートを満たすが、執行観点の運用判定は
**Conditional Go** とする。`Go` 昇格には以下を追加で満たすことを必須とする。

1. フォワード件数:
   - 小ロット運用で累積 `n_bets>=300` を達成し、`ROI/DD` の下振れ耐性を確認すること。
2. 補正係数監査:
   - 週次再較正を継続し、`8%/12%` ドリフト閾値超過時の縮小/停止ログを保存すること。
3. 動的スリッページ設計:
   - 一律 `3%` に加えて、オッズ帯別（`3.5-10`, `10-30`, `30+`）の
     実測スリッページを監査CSVへ出力すること。
   - 仕様詳細は `docs/analysis/evidence/phase45/dynamic-slippage-spec.md` を正本参照とする。
4. 長期学習の前提:
   - 執行評価に使う長期学習モデルは、`E-18` の「共通特徴最小セット v0」に準拠すること。
   - v0 外の研究特徴を使う場合、比較は研究トラックに限定し本番候補と混在させないこと。
   - `E-19` の再構築結果（`rows_train_long=1,115,195`）を前提にし、
     `odds_t30` 実測率とフォールバック率を分離監査すること。

## 7. wide 実装方針（現行）

- 同時入着確率は独立仮定のみを使わない
- 共起補正を以下の軸で推定する
  - 人気順位ペア
  - 脚質ペア
  - 頭数帯 / 馬場
- 補正係数は学習窓で推定し、評価窓で固定適用する

## 8. 監査出力（必須）

- `portfolio_trials.csv`
- `portfolio_metrics.csv`
- `race_decision.csv`
- `run_meta.json`
- `repro_summary.csv`

`race_decision.csv` には `decision=BET|NO_BET` と `no_bet_reason` を必ず保存する。

## 9. 判定の優先順位

1. 制約違反排除（DD / bets）
2. 2窓同時成立
3. ROI優先
4. 同点時は Sharpe 優先、次いで DD 優先

## 10. 関連証跡

- `docs/analysis/evidence/phase1/portfolio-optimization-report.md`
- `docs/analysis/evidence/phase1/portfolio-optimization-guardrails.md`
- `docs/analysis/evidence/phase2/portfolio-optimization-domain-decay-report.md`
- `docs/analysis/evidence/phase1/portfolio-optimization-stability-run.md`
- `docs/analysis/evidence/phase45/roi-proxy-sensitivity.md`
- `docs/analysis/evidence/phase45/e2e-branch-report.md`
- `docs/analysis/evidence/phase45/t503-e2e-expansion-report.md`
- `docs/analysis/evidence/phase45/operation-guardrail-integration-report.md`
- `docs/analysis/evidence/phase45/mvp-e2e-baseline.md`
- `docs/analysis/evidence/phase45/dynamic-slippage-spec.md`
- `docs/analysis/evidence/phase45/feature-exploration-stage2-ablation-20260318.md`

## 11. 証跡概要（戦略運用）

| 証跡ID | 戦略観点の要約                                                        | 運用反映                                                 |
| ------ | --------------------------------------------------------------------- | -------------------------------------------------------- |
| E-13   | ROI Proxyでエッジ保持の方向性を確認した。                             | 評価式で ROI 系指標を主判定として維持                    |
| E-14   | 単段E2Eは外挿で不安定であり、執行判定の追加学習が必要であった。       | `T4.5-03` へ移行                                         |
| E-15   | `min_odds/max_odds` 制約を含む再設計で `ROI/DD/bets` を同時達成した。 | `race_top1 + threshold/min_odds/max_odds` を固定候補化   |
| E-16   | 日次停止条件の実装接続を完了し、停止発火と停止理由を監査可能化した。  | 執行判定レイヤーで新規ベット抑止を有効化                 |
| E-17   | B条件をMVP比較基準として固定し、週次監査を開始した。                  | `Conditional Go` 是正タスク（CG-1..CG-4）を運用化        |
| E-18   | 帯域別スリッページ仕様と監査CSVスキーマを定義した。                   | `3.5-10/10-30/30+` の帯域監査を次フェーズ実装対象化      |
| E-19   | 長期学習v0を再構築し、空集合だった `train_long` を復旧した。          | 執行評価の長期学習前提データを2レーンで監査可能化        |
| E-26   | Stage2 特徴量探索 Step1-4 を完了した。                                | 執行特徴量の維持/再検証/切り離し候補を判定テーブル化した |

引継ぎ時は `E-15` の章 `11`（再設計）と章 `12`（再現性）に加え、`E-16`（運用ガード実装接続）、`E-17`（MVP運用進捗）、`E-18`（帯域別スリッページ仕様）、`E-19`（長期学習v0再構築）、`E-26`（特徴量探索Step1-4）を必読とする。

## 12. レビュー質問テンプレート（戦略運用）

### 12.1 執行ロジックレビュー

1. `trigger_mode` と `max_bets_per_race` の組み合わせは意図どおりか。
2. `min_odds/max_odds` フィルタは実運用と同一仕様か。
3. スリッページ設定（3%）は評価・運用で一致しているか。
4. `race_top1` と日次/レース上限の制約競合はないか。

### 12.2 リスクレビュー

1. `max_drawdown` はゲート内か（`>=-0.20`）。
2. `n_bets` は統計的有意性を満たすか（`>=150`）。
3. 四半期ごとの成績に極端な偏りがないか。
4. 連敗時の停止ルールが運用設計に存在するか。

### 12.3 監査ログレビュー

1. `run_meta.json` に採用判定に必要な項目が保存されているか。
2. `race_decision.csv` に No-Bet 理由が保存されているか。
3. `portfolio_metrics.csv` と文書記載値が一致しているか。

### 12.4 運用前チェック質問（追加）

1. 補正係数の週次再較正結果と監査ログが確認可能か。
2. 係数ドリフト閾値超過時に、縮小/停止へ自動遷移する条件が明文化されているか。
3. Phase1固定条件とPhase2段階開放条件が同一文書で管理されているか。
4. 連敗長・日次損益分布・ベット密度を停止判断に利用できるか。
5. 研究トラックの特徴が本番設定へ混入しない設定検証が存在するか。
6. `Go / Conditional Go / No-Go` 判定と是正期限が記録されているか。

### 12.5 SLO閾値レビュー（追加）

1. `8%/12%` の補正係数ドリフト閾値が実装と文書で一致しているか。
2. 日次損失率 `-3%`、連敗 `6` の停止条件が実装と文書で一致しているか。
3. Phase2 開始条件（8週 `roi>=1.03`, `max_drawdown>=-0.05`, `n_bets>=250`）が実装されているか。
4. 停止解除が手動のみであることを監査ログで確認できるか。

### 12.6 実装完了レビュー（追加）

1. `run_meta.json` に `guardrail_triggered`、`guardrail_reasons`、`guardrail_blocked_races` が保存されるか。
2. 停止条件が発火した場合、同日の後続レースが新規ベット対象から除外されるか。
3. 最適化側とランナー側で同一の停止条件（損失率/連敗）を参照しているか。
