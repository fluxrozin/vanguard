# E-17 MVP E2E基準ラン証跡（2026-03-09）

> 証跡区分: MVP基準ラン  
> 正本参照: `docs/architecture/system-design.md`

## 1. 目的

次段MVPの固定設定が再実行可能であることを確認し、以後の比較基準となる
ベースライン指標を確定することを目的とする。

## 2. 固定条件

1. 設定ファイル:
   - `configs/backtest/meta_model_t503_mvp_e2e_20260309.toml`
2. 実行コマンド:
   - `uv run python -m vanguard.analysis.meta_model_runner --config "configs/backtest/meta_model_t503_mvp_e2e_20260309.toml" --output-root "artifacts/meta_model"`
3. 入力データ:
   - `artifacts/meta_dataset/t503_proxy_long_oof_2023_2025.csv`

## 3. 実行結果

同一コマンドを2回連続実行した。

1. Run-1:
   - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_v1/20260309-150405`
2. Run-2:
   - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_v1/20260309-150421`

## 4. 主要指標（run_meta.json）

両Runで以下が一致した。

- `rows_scoped = 66110`
- `n_features = 23`
- `mean_mae = 0.49896338278872815`
- `mean_pr_auc = 0.3262188759512654`
- `best_scenario.n_bets = 114`
- `best_scenario.roi = 1.2796491228070175`
- `best_scenario.max_drawdown = -0.006784918096345837`
- `best_roi_proxy_corrected = 1.443071257718936`

## 5. ガードレール監査

両Runで運用ガードレール状態も一致した。

1. `daily_stop_triggered = true`
2. `losing_streak_triggered = true`
3. `guardrail_triggered = true`
4. `guardrail_reasons = daily_stop_consecutive_losses|daily_stop_loss_rate`
5. `phase2_unlock_ready = false`

## 6. 判定

1. 固定設定による再現性（同一手順2回の指標一致）は確認できた。
2. 一方で `n_bets = 114` のため、採用ゲート下限 `n_bets >= 150` は未達である。
3. 本証跡をMVP基準ランとし、次段は件数改善施策の比較を行うこととする。

## 7. 追加A/B検証（単一施策: 日次停止率の緩和）

### 7.1 施策

件数不足の要因切り分けとして、`operations.daily_stop_loss_rate` のみを変更した。

- A（基準）: `daily_stop_loss_rate = -0.03`
- B（変更）: `daily_stop_loss_rate = -1.01`
- 変更設定: `configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed.toml`

その他の設定（データ、モデル、戦略、seed）は固定した。

### 7.2 実行結果

- Bの出力:
  - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_v1/20260309-150708`

主要差分は以下である。

1. 件数:
   - A: `n_bets = 114`
   - B: `n_bets = 152`（+38）
2. ROI:
   - A: `roi = 1.2796`
   - B: `roi = 1.1123`
3. 補正後ROI:
   - A: `best_roi_proxy_corrected = 1.4431`
   - B: `best_roi_proxy_corrected = 1.2544`
4. DD:
   - A: `max_drawdown = -0.0068`
   - B: `max_drawdown = -0.0107`
5. ガードレール:
   - A: `daily_stop_triggered = true`
   - B: `daily_stop_triggered = false`（連敗停止は継続）

### 7.3 ゲート観点の判定

B条件では、章 `6` の採用判定ゲート3指標を満たす。

1. `roi_proxy_corrected >= 1.00`: 達成（`1.2544`）
2. `max_drawdown >= -0.20`: 達成（`-0.0107`）
3. `n_bets >= 150`: 達成（`152`）

当該実行時点では `phase2_unlock_ready=false`（当時の `phase2_unlock_min_bets=250` 未達）であった。
**現正本**は `docs/analysis/operations-guide.md` §7 に従い **`phase2_unlock_min_bets=150`** としている（履歴との差異に注意すること）。

## 8. 追加A/B検証（単一施策: 最低オッズ引き上げ）

### 8.1 施策

7章のB条件（`daily_stop_loss_rate=-1.01`）を維持したまま、
`strategy.min_odds` のみを変更した。

- B（比較元）: `min_odds = 3.5`
- C（変更）: `min_odds = 4.0`
- 変更設定: `configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_minodds4.toml`

### 8.2 実行結果

- Cの出力:
  - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_minodds4_v1/20260309-151258`

主要差分は以下である。

1. 件数:
   - B: `n_bets = 152`
   - C: `n_bets = 87`（-65）
2. ROI:
   - B: `roi = 1.1123`
   - C: `roi = 1.2186`（改善）
3. 補正後ROI:
   - B: `best_roi_proxy_corrected = 1.2544`
   - C: `best_roi_proxy_corrected = 1.3742`（改善）
4. DD:
   - B: `max_drawdown = -0.0107`
   - C: `max_drawdown = -0.0097`（微改善）

### 8.3 判定

1. `min_odds` 引き上げは ROI 改善に有効である。
2. ただし `n_bets=87` となり、採用ゲート `n_bets>=150` を満たさない。
3. よってMVP採用候補は引き続き7章のB条件（`min_odds=3.5`）とする。

## 9. 追加A/B検証（単一施策: 連敗停止閾値の緩和）

### 9.1 施策

7章のB条件（`daily_stop_loss_rate=-1.01`, `min_odds=3.5`）を維持し、
`operations.daily_stop_consecutive_losses` のみを変更した。

- B（比較元）: `daily_stop_consecutive_losses = 6`
- D（変更）: `daily_stop_consecutive_losses = 8`
- 変更設定: `configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_streak8.toml`

### 9.2 実行結果

- Dの出力:
  - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_streak8_v1/20260309-151405`

主要差分は以下である。

1. 件数:
   - B: `n_bets = 152`
   - D: `n_bets = 170`（+18）
2. ROI:
   - B: `roi = 1.1123`
   - D: `roi = 1.0179`（低下）
3. 補正後ROI:
   - B: `best_roi_proxy_corrected = 1.2544`
   - D: `best_roi_proxy_corrected = 1.1479`（低下）
4. DD:
   - B: `max_drawdown = -0.0107`
   - D: `max_drawdown = -0.0142`（悪化）

### 9.3 判定

1. 連敗停止閾値緩和は件数増加に有効である。
2. 一方で ROI と補正後ROIを押し下げるため、収益効率は低下する。
3. 採用ゲートはD条件でも満たすが、効率優先の観点ではB条件を優先候補とする。

## 10. B条件の再現性再確認（2026-03-09）

### 10.1 実施内容

B条件を同一コマンドで連続2回再実行し、主要指標の一致を確認した。

- 設定: `configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed.toml`
- コマンド: `uv run python -m vanguard.analysis.meta_model_runner --config "configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed.toml" --output-root "artifacts/meta_model"`
- 出力:
  1. `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_v1/20260309-151744`
  2. `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_v1/20260309-151943`

### 10.2 結果

2回の `run_meta.json` は主要項目で一致した。

1. `n_bets = 152`
2. `best_scenario.roi = 1.1123026315789473`
3. `best_roi_proxy_corrected = 1.2543531886269905`
4. `best_scenario.max_drawdown = -0.010743415019098862`
5. `guardrail_reasons = daily_stop_consecutive_losses`

### 10.3 判定

1. B条件は同一手順で再実行可能であり、MVP比較基準として安定している。
2. 現時点のMVP暫定採用候補をB条件とする。

## 11. Conditional Go 是正タスク（担当・期限）

本証跡の判定は `Conditional Go` である。`Go` へ昇格するため、以下タスクを必須とする。

| ID   | 是正タスク                                  | 担当           | 期限       | 完了条件                                                                                               | 証跡出力                                                                                                               |
| ---- | ------------------------------------------- | -------------- | ---------- | ------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------- |
| CG-1 | 小ロットフォワード監査で件数蓄積            | 分析運用担当   | 2026-03-31 | 累積 `n_bets>=300` を達成し、`roi_proxy_corrected>=1.00` かつ `max_drawdown>=-0.20` を維持すること     | 週次 `run_meta.json` 集計、月次サマリMD                                                                                |
| CG-2 | 補正係数週次再較正とドリフト監視            | 分析基盤担当   | 2026-03-24 | 週次再較正ジョブを連続2週実行し、`8%/12%` 閾値で縮小/停止判定ログが出力されること                      | `correction_factor` 週次ログ、監査CSV                                                                                  |
| CG-3 | オッズ帯別スリッページ仕様の設計            | 戦略設計担当   | 2026-03-24 | `3.5-10` / `10-30` / `30+` の3帯域で、評価式・収集項目・判定閾値を定義した設計メモを正本へ反映すること | 設計メモMD、`roadmap.md` / `model-and-text-protocol.md` / `betting-optimization-design.md` / `docs/README.md` 同期差分 |
| CG-4 | Conditional Go レビュー会の実施（昇格判定） | レビュー責任者 | 2026-04-02 | `CG-1..CG-3` 完了証跡を確認し、`Go/Conditional Go/No-Go` を再判定して正本へ記録すること                | レビュー議事録、判定追記                                                                                               |

運用ルール:

1. `CG-1..CG-3` のいずれかが未完了の場合、判定は `Conditional Go` を維持する。
2. `CG-2` のドリフト停止条件が発火した週は、自動的に `No-Go` 再審査対象とする。
3. 期限延長時は、理由・新期限・暫定リスク受容者を同一証跡へ追記する。

## 12. 週次進捗ログ（2026-03-09, Week-1）

### 12.1 実施内容

1. CG-1（件数蓄積）着手:
   - B条件で週次1回目の実行を行った。
   - 出力: `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_v1/20260309-153235`
2. CG-2（補正係数再較正）着手:
   - 週次再較正を1回実行した。
   - 出力: `artifacts/correction_factor/correction_factor_mvp_b_week1_20260309/20260309-153315`
3. 補助データ:
   - `artifacts/correction_factor/weekly/confirmed_source_20260309.csv` を再較正入力に使用した。
4. CG-3（帯域別スリッページ仕様）完了:
   - 仕様メモ `E-18` を作成し、`roadmap.md` / `model-and-text-protocol.md` / `betting-optimization-design.md` / `docs/README.md` へ参照導線を追加した。

### 12.2 主要結果

1. B条件 run_meta:
   - `n_bets=152`
   - `best_roi_proxy_corrected=1.2543531886269905`
   - `max_drawdown=-0.010743415019098862`
2. 週次補正係数:
   - `correction_factor_conservative=1.0`
   - `ratio_days_used=27`
   - `roi_t30_overlap=0.9891`, `roi_confirmed_overlap=0.9891`
   - `cf_ref=1.1277085507263416` に対するドリフト率: `11.32%`（`8%` 超過, `12%` 未満）

### 12.3 監査メモ（重要）

1. 補正係数推定の `n_bets=340` は、`correction_factor_estimator.py` が日次停止ガードを
   適用しない評価系であるため、B条件 run_meta の `n_bets=152` と直接一致しない。
2. したがって CG-2 では「係数ドリフト監視」を主目的とし、件数やROIの運用判定は
   `meta_model_runner` 側の `run_meta.json` を正本として扱う。

### 12.4 CGタスク進捗

| ID   | 状態        | 進捗メモ                                                                                                      |
| ---- | ----------- | ------------------------------------------------------------------------------------------------------------- |
| CG-1 | in_progress | 週次1回目を開始した。累積件数基準（`n_bets>=300`）は未達であり、継続監査が必要である。                        |
| CG-2 | in_progress | 週次再較正1回目を実施した。ドリフト率 `11.32%` のため `Conditional Go` 継続とし、次週ログで連続性を監査する。 |
| CG-3 | completed   | `E-18` を作成し、帯域定義・監査CSVスキーマ・判定ルールを文書化した。                                          |
| CG-4 | pending     | `CG-1..CG-3` の完了証跡が揃い次第、13章テンプレートで昇格判定レビュー会を実施する。                           |

## 13. CG-4 昇格判定レビュー会テンプレート

### 13.1 会議メタ情報

- 開催日:
- 司会（レビュー責任者）:
- 参加者:
- 対象設定:
  - `configs/backtest/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed.toml`

### 13.2 必須入力（証跡）

1. CG-1:
   - 週次 `run_meta.json` 集計（累積 `n_bets`, `roi_proxy_corrected`, `max_drawdown`）
2. CG-2:
   - 補正係数週次ログ（`correction_factor_conservative`, `ratio_days_used`）
   - `8%/12%` ドリフト判定ログ
3. CG-3:
   - `E-18`（帯域別スリッページ仕様）
4. 参照正本:
   - `roadmap.md` / `model-and-text-protocol.md` / `betting-optimization-design.md` / `docs/README.md` の同期期待値と矛盾がないこと

### 13.3 判定チェックリスト（Yes/No）

1. 累積 `n_bets>=300` を満たしているか。
2. 累積期間で `roi_proxy_corrected>=1.00` を維持しているか。
3. 累積期間で `max_drawdown>=-0.20` を維持しているか。
4. 補正係数ドリフト閾値（`8%/12%`）超過時の縮小/停止ログが監査可能か。
5. 帯域別スリッページ監査仕様（`E-18`）に沿った運用計画があるか。

### 13.4 判定欄

- 最終判定: `Go / Conditional Go / No-Go`
- 判定理由:
  - KPI:
  - 再現性:
  - 係数ドリフト:
  - スリッページ監査:
- 是正項目（必要時）:
  1. 項目 / 担当 / 期限
  2. 項目 / 担当 / 期限

## 14. CG-1 累積進捗トラッカー

`CG-1` は累積 `n_bets>=300` を完了条件とする。現時点の進捗は以下である。

| 週                   | run_dir                                                                                      | n_bets |      累積n_bets | 進捗率 |
| -------------------- | -------------------------------------------------------------------------------------------- | -----: | --------------: | -----: |
| Week-1               | `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_v1/20260309-153235` |    152 |             152 | 50.67% |
| Week-2相当リハーサル | `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_v1/20260309-154418` |    152 | 152（加算なし） | 50.67% |

注記:

1. 累積 `n_bets` はフォワード監査の更新時に本表へ追記する。
2. 同一週の再実行は再現性確認用途とし、累積件数へ二重加算しない。

## 15. 週次進捗ログ（2026-03-09, Week-2相当リハーサル）

新規レースデータ投入前に、運用手順の再現性確認として同一データで
Week-2相当のリハーサル実行を行った。

### 15.1 実施内容

1. B条件 run（リハーサル）:
   - `artifacts/meta_model/meta_model_t503_mvp_e2e_20260309_guardrail_relaxed_v1/20260309-154418`
2. 補正係数再較正（リハーサル）:
   - `artifacts/correction_factor/correction_factor_mvp_b_week2_rehearsal_20260309/20260309-154426`

### 15.2 結果

1. B条件 run_meta は Week-1 と一致:
   - `n_bets=152`
   - `best_roi_proxy_corrected=1.2543531886269905`
   - `max_drawdown=-0.010743415019098862`
2. 補正係数推定も Week-1 と一致:
   - `correction_factor_conservative=1.0`
   - `ratio_days_used=27`
   - `cf_ref` に対するドリフト率 `11.32%`（`8%` 超過, `12%` 未満）

### 15.3 判定

1. 手順の再現性は確認できた。
2. ただし同一データのため、`CG-1` の累積件数には加算しない。
3. `CG-2` は「連続運用手順の成立」まで確認できたが、週次実データ2週連続の監査完了までは
   `in_progress` を維持する。

## 16. 週次監査サマリ自動化（2026-03-09）

週次更新の手作業を削減するため、集計スクリプトを追加した。

- スクリプト:
  - `scripts/mvp_weekly_summary.py`
- 役割:
  1. `run_meta.json` と `correction_factor summary.json` を読み込む
  2. `cf_ref` に対するドリフト率とステータス（`ok/warn/stop`）を算出する
  3. 週次サマリJSONと累積進捗JSONを出力する

実行結果（初回）:

1. Week-1:
   - `artifacts/monitoring/mvp_weekly/2026w11_week1.json`
2. Week-2相当リハーサル:
   - `artifacts/monitoring/mvp_weekly/2026w11_week2_rehearsal.json`
3. 累積進捗:
   - `artifacts/monitoring/mvp_weekly/progress.json`

現時点の自動集計値:

- `cg1_cumulative_n_bets = 152`
- `cf_drift_rate = 11.3246%`
- `cf_drift_status = warn`

### 16.1 次週以降の運用コマンド（固定）

Taskipy から同一手順で実行できるように、以下タスクを追加した。

- `analysis:mvp-weekly-summary`
  - 実体: `uv run python scripts/mvp_weekly_summary.py`

実行例（本番週）:

```bash
uv run task analysis:mvp-weekly-summary -- \
  --week-label "2026w12_week2" \
  --run-meta-path "artifacts/meta_model/<run_dir>/run_meta.json" \
  --correction-summary-path "artifacts/correction_factor/<run_dir>/summary.json" \
  --count-for-cg1
```

実行例（リハーサル週・件数非加算）:

```bash
uv run task analysis:mvp-weekly-summary -- \
  --week-label "2026w12_week2_rehearsal" \
  --run-meta-path "artifacts/meta_model/<run_dir>/run_meta.json" \
  --correction-summary-path "artifacts/correction_factor/<run_dir>/summary.json"
```

## 17. 長期学習v0データ再構築との同期（2026-03-09）

`Conditional Go` 是正タスクのうち、長期学習前提のデータ契約整備については
`E-19` へ切り出して実行証跡を管理する。

1. 参照:
   - `docs/analysis/evidence/phase45/long-training-dataset-v0-build.md`
2. 同期方針:
   - 本証跡（`E-17`）は運用KPI・週次監査の正本とする。
   - 長期学習データ契約（`rows_train_long` 復旧、`odds_t30` フォールバック監査）は
     `E-19` を正本参照とする。
