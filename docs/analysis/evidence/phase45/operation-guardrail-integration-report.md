# E-16 フェーズ4.5 運用ガード実装接続監査（2026-03-09）

> 証跡区分: 実装反映監査  
> 正本参照: `docs/analysis/roadmap.md`

## 1. 目的

`T4.5-03 Trial #63` を運用前チェックへ接続するため、文書で固定した運用SLO/停止条件を設定ファイルおよび実行ロジックへ反映し、監査可能な出力として残すことを目的とする。

## 2. 反映対象

### 2.1 正本ドキュメント

- `docs/analysis/roadmap.md`
- `docs/analysis/model-and-text-protocol.md`
- `docs/architecture/betting-optimization-design.md`
- `docs/README.md`

### 2.2 設定ファイル

- `configs/backtest/meta_model_optimizer_t503_proxy_long_2023_2025_v2.toml`
- `configs/backtest/meta_model_t503_proxy_long_best63_seed7.toml`
- `configs/backtest/meta_model_t503_proxy_long_best63_seed21.toml`
- `configs/backtest/meta_model_t503_proxy_long_best63_seed42.toml`
- `configs/backtest/meta_model_t503_proxy_long_best63_seed84.toml`
- `configs/backtest/meta_model_t503_proxy_long_best63_seed168.toml`

### 2.3 実装ファイル

- `src/vanguard/analysis/meta_model_optimizer.py`
- `src/vanguard/analysis/meta_model_runner.py`

## 3. 実装内容

### 3.1 閾値の設定反映

以下を初期固定値として設定ファイルへ反映した。

- 補正係数ドリフト: `warn=0.08`, `stop=0.12`, `warn_consecutive_limit=2`
- 日次停止: `daily_stop_loss_rate=-0.03`, `daily_stop_consecutive_losses=6`
- Phase2 開放条件（実装当時の記録）: `window_weeks=8`, `min_roi_proxy_corrected=1.03`, `max_drawdown=-0.05`, `min_bets=250` → **現正本は `operations-guide.md` §7（`min_bets=150`）**
- 停止解除: `manual_resume_required=true`

### 3.2 最適化ロジック接続

`meta_model_optimizer.py` にて以下を実装した。

1. `AcceptanceConfig` で運用SLO閾値を読込可能にした。
2. `evaluate_meta_scenario()` 呼び出しへ日次停止閾値を接続した。
3. `phase2_unlock_ready` を trial 属性として保存した。
4. `summary.json` へ `acceptance_thresholds` を保存した。

### 3.3 執行判定ロジック接続

`meta_model_runner.py` にて以下を実装した。

1. `OperationsConfig` を追加し、`[operations]` を読込可能にした。
2. `evaluate_meta_scenario()` に日次停止（損失率/連敗）を実装し、発火後は当日後続レースの新規ベットを抑止する処理を追加した。
3. 結果型へ `guardrail_blocked_races`、`guardrail_triggered`、`guardrail_reasons`、`manual_resume_required` を追加した。
4. `run_meta.json` / `report.md` に運用ガード結果を出力するよう更新した。

## 4. 監査出力

運用ガードの監査は `run_meta.json` の以下で実施できる。

- `operations`
- `operation_checks.daily_stop_triggered`
- `operation_checks.losing_streak_triggered`
- `operation_checks.guardrail_triggered`
- `operation_checks.guardrail_reasons`
- `operation_checks.guardrail_blocked_races`
- `operation_checks.manual_resume_required`

## 5. 検証結果

以下の品質チェックを実行し、通過した。

- `uv run ruff check src/vanguard/analysis/meta_model_runner.py src/vanguard/analysis/meta_model_optimizer.py src/vanguard/analysis/correction_factor_estimator.py`
- `uv run ruff format --check src/vanguard/analysis/meta_model_runner.py src/vanguard/analysis/meta_model_optimizer.py src/vanguard/analysis/correction_factor_estimator.py`
- `uv run ty check src/vanguard/analysis/meta_model_runner.py src/vanguard/analysis/meta_model_optimizer.py src/vanguard/analysis/correction_factor_estimator.py`
- `uv run task docs:lint`
- `uv run task docs:format:check`

## 6. 判定

- `Go`（実装反映完了）:
  - 運用前チェックの閾値が設定と実装へ接続され、停止判定が監査可能な形式で出力される。
- 既知制約:
  - 本リポジトリには実ブローカ発注APIが未実装であるため、停止判定は執行判定レイヤーでの抑止までを完了範囲とする。
  - **発注 API は凍結**（`roadmap.md` §2.3）。実ブローカ接続時は `run_meta.json` の停止フラグを参照して発注ジョブ起動を抑止すること。
