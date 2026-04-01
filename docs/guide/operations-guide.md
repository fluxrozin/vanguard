# 週次運用ガイド（統合版）

## 1. 文書の目的

本書は週次運用、停止判定、復旧手順の正本である。実行優先順位は `docs/guide/execution-backlog.md`、戦略方針は `docs/guide/strategy-and-roadmap.md` を参照すること。

## 2. 適用範囲

- 週次パイプライン実行（primary / shadow）
- 週次判定（`recommended_action` / `rollback_reason`）
- 停止時の復旧、再開判定、監査ログ管理
- リアルタイム推論の運用監査

## 3. 週次標準運用

### 3.1 事前入力

1. 対象週の `confirmed_odds` と `meta_dataset` が利用可能であること
2. `run-config-path` と `week-label` の整合が取れていること
3. primary / shadow の設定ファイルを確定していること

### 3.2 標準実行

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<YYYYwWW>" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --count-for-cg1
```

### 3.3 shadow 複数週監査（推奨）

```bash
uv run task analysis:run-weekly-shadow-batch -- ...
```

- `shadow_comparison/runs/<run_id>/summary.md` を正本監査結果として保存すること
- 単週差分ではなく複数週差分で判定すること
- 必要時は `--run-weekly-summary --require-operation-approval --run-operation-healthcheck` を付与し、batch 実行でも承認・ヘルスチェックを強制すること

### 3.4 実行後チェック

1. `mvp_weekly/<week>.json` が更新されること
2. `recommended_action` が `continue` または `shrink` を維持していること
3. `rollback_reason` が stop 系 (`*_streak`) へ再遷移していないこと
4. `no_bet_rate` と `n_bets` の急変を確認すること

### 3.5 WSL2 週次自動実行（正本）

本環境は WSL2 + ローカル/LAN データ依存であるため、週次自動実行の正本は開発機 cron とする。

初回セットアップ:

1. `cp .env.weekly.example .env.weekly` を実行し、`VANGUARD_WEEKLY_APPROVAL_TOKEN` と各種パスを設定すること
2. `bash scripts/weekly/install_weekly_cron_wsl.sh` を実行すること（既定スケジュール: 毎週火曜 06:00）
3. `crontab -l` で `vanguard-weekly-ops` ブロックが登録済みであることを確認すること

手動実行:

```bash
bash scripts/weekly/run_weekly_ops_wsl.sh
```

出力監査:

1. `artifacts/monitoring/mvp_weekly/<week>.json`
2. `artifacts/monitoring/mvp_weekly/progress.json`
3. `artifacts/monitoring/mvp_weekly/operation_approval/<week>.json`
4. `artifacts/monitoring/mvp_weekly/<week>_operation_healthcheck.json`
5. `logs/cron/weekly_ops.log`

`operation_approval` は承認判定の監査正本である。`requires_approval=true` かつ `approved=false` の実行は失敗扱いとする。`operation_healthcheck` は週次判定ゲートの監査正本である。`overall_ok=false` は失敗扱いとする。

### 3.6 WSL2 shadow 複数週監査（推奨）

複数週 shadow 監査は開発機で定期実行または手動実行すること。標準コマンドは以下とする。

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --week-labels "<YYYYwWW>,<YYYYwWW>,<YYYYwWW>" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --run-weekly-summary \
  --assert-operation-not-stopped \
  --require-operation-approval \
  --approval-actions "shrink,stop" \
  --approval-token "${VANGUARD_WEEKLY_APPROVAL_TOKEN}" \
  --run-operation-healthcheck
```

## 4. 判定と停止

### 4.1 共通判定ゲート

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（7券種）
- `n_bets >= 150`

### 4.2 停止条件

1. 日次停止（損失率、連敗）
2. 補正係数ドリフト（warn/stop 二段階）
3. 週次停止（連続母数不足、DD 悪化、見送り率連続超過）

#### 4.2.1 具体閾値（運用 SLO 正本）

1. 日次停止:
   - 日次損失率 `<= -3%`（`daily_stop_loss_rate = -0.03`）で当日停止する
   - 連敗 `>= 6`（`daily_stop_consecutive_losses = 6`）で当日停止する
2. 補正係数ドリフト:
   - `>= 8%`（`correction_factor_warn_drift_pct = 0.08`）で `warn` とする
   - `>= 12%`（`correction_factor_stop_drift_pct = 0.12`）または 8% 超過 2 回連続で `stop` とする
3. rollback 2 段階判定:
   - `warn`: `rollback_roi_streak_warn` / `rollback_guardrail_streak_warn`（2 週連続）
   - `stop`: `rollback_guardrail_streak` または `rollback_roi_streak_and_guardrail_streak`（3 週連続）
   - `rollback_roi_streak` 単独は `warn` に留め、`operation_recommendation.action=shrink` で継続運用する
4. 見送り率:
   - `no_bet_rate >= 0.20` が 2 週連続で `warn`
   - `no_bet_rate >= 0.35` が 2 週連続で `stop`
   - `consecutive_no_bet_races >= 12` で当週 `warn`
   - 券種別 `no_bet_rate_by_bet_type[bet_type]` も同閾値で `warn/stop` 判定する
5. 運用母集団:
   - rollback 連続判定は `week_label` 接尾辞なしの primary 週のみを対象とする
   - `-fast-r*` 等の shadow 系は監査専用として分離する
6. Phase2 開始条件（転記）:
   - 直近 8 週 `max_drawdown >= -0.05` を満たすこと

### 4.3 復旧条件

- 自動解除は行わないこと
- 原因、是正、再実行結果を記録したうえで再開判定すること
- 再開時は `check-weekly-operation-status` の結果を保存すること

### 4.4 ローリング安定性モニタ（soft monitor）

8 週ローリング hard gate（全窓 pass 必須）は撤回し、soft monitor を `progress.json` へ出力する。

| 指標                  | 閾値     | 意味                                         |
| --------------------- | -------- | -------------------------------------------- |
| `rolling_8w_sharpe`   | `< 0.0`  | 直近 8 週の Sharpe Ratio が負                |
| `rolling_8w_mean_roi` | `< 0.85` | 直近 8 週の `roi_proxy_corrected` 平均が低下 |

エスカレーション:

1. いずれか該当時に `rolling_8w_warn: true` を出力する
2. 警告 3 週連続で手動レビューを必須化する（自動停止はしない）
3. hard stop は `4.2.1` の停止条件で判定する

計算前提:

1. `progress.json.entries` の末尾 8 件から `roi_proxy_corrected` 非 null を抽出する
2. 有効件数が 5 未満なら `rolling_8w_available=false` として判定をスキップする
3. `weekly_return = roi_proxy_corrected - 1.0` とし、Sharpe は `mean / std` で算出する

## 5. リアルタイム推論運用

### 5.1 モデルアーティファクト管理

- `VANGUARD_MODELS_DIR` を正しく設定すること
- モデル更新時は UI/API の同時監査を実施すること

### 5.2 予測品質の監査

1. `long_horizon` と `single_race_opt` の監査値を分離記録すること
2. `single_race_opt_monitoring.selector_mode` を週次 JSON で確認すること
3. `dynamic_blend_monitoring` の選定可否と重みを監査すること

### 5.3 分前バケット・オッズ帯補正

- runtime 補正プロファイルの適用有無を記録すること
- `runtime_minute_bucket` の偏り、`late_ratio`、`computed/applied` 乖離を確認すること

## 6. 変更管理

以下を変更した場合は、関連正本を同時更新すること。

1. 判定指標、停止条件、復旧条件
2. 実行コマンド、設定ファイル、監査成果物
3. 予測モード別監査項目

同時更新先:

- `docs/guide/execution-backlog.md`
- `docs/guide/strategy-and-roadmap.md`
- `docs/spec/system-design.md`
- `docs/spec/api-and-data-contract.md`
- `docs/README.md`

## 7. 運用履歴・テンプレート・障害対応（転記統合）

### 7.1 O1〜O5 運用履歴（要約）

- **O1（M1 単勝運用安定化）**
  - 8週ローリング制約運用を導入し、soft monitor 前提で継続監査する
  - Trial 67 を主系として採用し、5 seed で `STABLE` を確認済みである
  - 主要成果物: `artifacts/unified_opt/summary.json`, `artifacts/robustness/unified_opt_best_t67_fsd21_*/seed_summary.json`
- **O2（M2 最低券種セット導入）**
  - `win/show/wide` の同一監査方式を確立し、券種別監査を週次比較へ組み込んだ
- **O3（M3 券種拡張）**
  - 全7券種（`win/show/wide/quinella/exacta/trio/trifecta`）運用へ移行した
  - `best_portfolio_config.toml` を本番反映し、DD 許容を `-0.30` 基準で運用する
  - `recommended_action != stop` 連続週を条件に P2-4 再開可否を判定する
- **O4（M4 高分散券種研究）**
  - M3 に統合済みであり、独立トラックとしては運用しない
- **O5（M5 UI 完全運用化）**
  - ジョブ状態、フォールバック、監査情報の UI 表示と再実行導線を運用対象とする

### 7.2 週次記録テンプレート

以下テンプレートを毎週の運用記録に使用すること。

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
- non_stop_recommendation_streak_weeks:
- m3_compare_mode: (`off` | `enabled` | `optimized`)
- m3_compare_path:
- consecutive_no_bet_races:
- roi_proxy_corrected:
- max_drawdown:
- weekly_bets:
- incident_class:
- action:
- next_week_plan:
```

### 7.3 完了判定（運用観点）

- O1 完了: 単勝運用がローリング soft monitor で安定していること
- O2 完了: `win/show/wide` が同一監査方式で運用できること
- O3 完了: 7券種が EV ゲート + DD 30% 条件で運用可能であること
- O5 完了: UI 主導で運用導線が閉じること

### 7.4 インシデント分類（運用標準）

- `I1`: 件数不足
- `I2`: 収益劣化
- `I3`: データ整合崩れ
- `I4`: 券種別評価未整備
- `I5`: UI 実行系障害（ジョブ失敗、タイムアウト）
- `I6`: 見送り異常（`NO_BET` 過多、理由偏在、連続見送り）

`I6` 追加判定:

1. 券種別理由分布が特定券種に偏在していること
2. `no_bet_warn_bet_types` / `no_bet_stop_bet_types` の高止まりが継続していること

### 7.5 リアルタイム推論トラブルシューティング

#### 7.5.1 推論が動作しない場合

1. `artifacts/models/stage1_model.joblib` の存在を確認する
2. Docker volume（`./artifacts:/app/artifacts:ro`）のマウント状態を確認する
3. API ログの「推論モデル未保存でスキップ」出力有無を確認する
4. DB 接続と特徴量生成ルートの正常性を確認する

#### 7.5.2 予測品質監査

1. `strategy_summary.strategy_name` の分布（`portfolio_opt_pipeline` / `portfolio_opt_realtime`）を確認する
2. リアルタイム由来の `BET/NO_BET` 比率を確認する
3. パイプライン予測との乖離が急増していないことを確認する

#### 7.5.3 UI 予測モード運用

- `long_horizon` は週次運用の既定モードとして扱う
- `single_race_opt` は単レース最適化専用とし、週次停止判定へ直接混入しない
- `single_race_opt` では `selector_mode`, `objective_score`, `gate_reasons` の監査出力を必須とする
- プリセットは `GET /api/predictions/single-race-options` を正本として取得する

#### 7.5.4 分前バケット・オッズ帯補正

1. `minute_bucket` は `applied_minutes_before` で判定する
2. runtime 補正プロファイルは `baseline.toml` を初期値として運用する
3. 週次 JSON の `runtime_correction_monitoring` を監査し、`late_ratio` とバケット偏りを確認する
4. 差分再評価時は `analysis:runtime-profile-replay` を実行する
