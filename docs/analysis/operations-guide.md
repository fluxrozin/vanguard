# Vanguard 運用ガイド（2026-03-18 再定義版）

## 1. 文書の目的

本書は、週次運用、障害対応、改善実行を単一手順で運用するための正本である。  
`roadmap.md` の M0〜M5 計画を実行可能手順へ落とし込む。

## 2. 適用範囲

- モデル週次運用（CLI）
- Web UI 実運用（予測導線）
- 券種拡張の受入手順
- インシデント対応と復旧判定

## Part 1: 週次標準運用

## 3. 事前入力

- `WEEK_LABEL`（例: `2026w12`）
- `RUN_CONFIG_PATH`
- `CONFIRMED_ODDS_SOURCE_PATH`（推奨。未指定時は DB 取得ルートへフォールバック）
- `SHADOW_CONFIG_PATHS`（任意）

## 4. 標準実行

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<WEEK_LABEL>" \
  --run-config-path "<RUN_CONFIG_PATH>" \
  --confirmed-odds-source "<CONFIRMED_ODDS_SOURCE_PATH>" \
  --count-for-cg1
```

`--confirmed-odds-source` を省略する場合は、`run_weekly_pipeline.py` が DB 取得ルートを自動使用する。

shadow 比較を行う場合は `--shadow-config-path` を付与する。

## 5. 実行後チェック

1. `run_meta.json` が生成されること
2. `progress.json` が更新されること
3. `weekly_comparison.csv/.md` が更新されること
4. 異常終了時に擬似成功扱いしないこと
5. `decision=NO_BET` の件数と理由が出力されること
6. `no_bet_reason_distribution_by_bet_type` が出力されること

## Part 2: 判定と停止

## 6. 共通判定ゲート

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`
- 週次母数下限を満たすこと
- 8週ローリングで崩壊しないこと
- 見送り率が異常固定化しないこと

## 7. 停止条件（具体閾値の正本）

本節は運用 SLO 閾値の一次管理先である。他文書は本節を参照すること。

1. 日次停止:
   - 日次損失率 `<= -3%`（`daily_stop_loss_rate = -0.03`）で当日停止
   - 連敗 `>= 6`（`daily_stop_consecutive_losses = 6`）で当日停止
2. 補正係数ドリフト:
   - `>= 8%`（`correction_factor_warn_drift_pct = 0.08`）で `Conditional Go`
   - `>= 12%`（`correction_factor_stop_drift_pct = 0.12`）または `8%` 超過 2 回連続で `No-Go`
3. 週次停止:
   - 母数不足の連続発生
   - DD の異常悪化
   - 見送り率しきい値超過の連続発生
4. 段階開放（Phase2）開始条件:
   - 直近 8 週 `roi_proxy_corrected >= 1.03`
   - 直近 8 週 `max_drawdown >= -0.05`
   - 直近 8 週 `n_bets >= 250`
5. 復旧:
   - 原因、是正、再実行結果を記録した場合のみ復旧可
   - 自動復旧は禁止

注記: 本番設定（`meta_model_t503_weekly_operation_emb_training_dm_tm_burden.toml`）の `[operations]` セクションでは `daily_stop_loss_rate = -1.01`（事実上無効化）としている場合がある。フォワード本番運用時は上記の設計値（`-0.03`）を適用すること。

見送りしきい値（初期値）:

- `no_bet_rate >= 0.90` が 3 週連続で `warn`
- `no_bet_rate >= 0.95` が 2 週連続で `stop`
- `consecutive_no_bet_races >= 12` で当週 `warn`
- 券種別 `no_bet_rate_by_bet_type[bet_type] >= 0.90` が 3 週連続で `warn`
- 券種別 `no_bet_rate_by_bet_type[bet_type] >= 0.95` が 2 週連続で `stop`

見送り監査の必須集計:

- `no_bet_reason_distribution_by_bet_type`（`win/show/wide`）
- `no_bet_rate_by_bet_type`（`win/show/wide`）
- `no_bet_warn_bet_types` / `no_bet_stop_bet_types`

## 8. インシデント分類

- I1: 件数不足
- I2: 収益劣化
- I3: データ整合崩れ
- I4: 券種別評価未整備
- I5: UI 実行系障害（ジョブ失敗、タイムアウト）
- I6: 見送り異常（`NO_BET` 過多、理由偏在、連続見送り）
  - 追加判定: 券種別理由分布の偏在（特定券種のみ継続的に見送り）
  - 追加判定: 券種別見送り率の高止まり（`no_bet_warn_bet_types` / `no_bet_stop_bet_types`）

## Part 3: 改善実行計画（ロードマップ同期）

## 9. 改善フェーズ

### O1（M1 同期）: 単勝運用安定化

1. 特徴量 A/B の採否確定
2. 4週/8週ローリング制約導入
3. `n_bets` の運用監査継続

### O2（M2 同期）: 最低券種セット導入

1. `show/wide` の評価器を実装する
2. 券種別監査項目を `run_meta` と週次比較へ追加する
3. 券種別停止条件を導入する

### O3（M3 同期）: 券種拡張

1. `quinella/exacta` を追加評価する
2. 券種横断ポートフォリオ最適化を導入する
3. Web UI の券種選択を実運用へ接続する

### O4（M4 同期）: 高分散券種研究

1. 三連系を研究トラックで評価する
2. 本番トラックへの混入を防止する
3. tail risk 指標で採否を判定する

### O5（M5 同期）: UI 完全運用化

1. ジョブ状態、フォールバック、監査情報を UI で表示する
2. 予測再実行と履歴参照を UI 主導で完結させる
3. 運用手順を UI/CLI 両導線で一致させる

## 10. 週次記録テンプレート

```md
## <WEEK_LABEL> 週次記録

- run_meta_path:
- progress_path:
- weekly_comparison_path:
- primary_bet_types:
- no_bet_rate:
- no_bet_rate_by_bet_type:
- no_bet_reason_top:
- no_bet_reason_distribution_by_bet_type:
- no_bet_warn_bet_types:
- no_bet_stop_bet_types:
- consecutive_no_bet_races:
- roi_proxy_corrected:
- max_drawdown:
- weekly_bets:
- incident_class:
- action:
- next_week_plan:
```

## 11. 完了判定（運用観点）

- O1 完了: 単勝運用がローリングで安定している
- O2 完了: `win/show/wide` が同一監査方式で運用できる
- O3 完了: `quinella/exacta` が制約付きで運用可能である
- O4 完了: 三連系の採否が証跡付きで判断される
- O5 完了: UI 主導で運用導線が閉じる

## 12. 変更管理

以下の変更時は同時更新を必須とする。

1. 週次判定指標
2. 停止条件
3. 券種導入順
4. UI 運用導線

同時更新先:

- `docs/analysis/roadmap.md`
- `docs/analysis/model-and-text-protocol.md`
- `docs/architecture/betting-optimization-design.md`
- `docs/architecture/system-design.md`
- `docs/architecture/api-contract.md`
- `docs/architecture/betting-optimization-design.md`
- `docs/README.md`
