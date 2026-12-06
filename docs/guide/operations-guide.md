# 週次運用ガイド（統合版）

## 目次

- [1. 文書の目的](#1-文書の目的)
- [2. 適用範囲](#2-適用範囲)
- [3. 週次標準運用](#3-週次標準運用)
  - [3.1.1 新週 P0-A（全鎖・推奨）](#311-新週-p0-a全鎖推奨)
- [4. 判定と停止](#4-判定と停止)
- [5. リアルタイム推論運用](#5-リアルタイム推論運用)
- [6. 変更管理](#6-変更管理)
- [7. 運用履歴・テンプレート・障害対応](#7-運用履歴テンプレート障害対応)

---

## 1. 文書の目的

本書は週次運用、停止判定、復旧手順の**手順正本**である。実行優先順位と当週パラメータ（`week-label`・TOML パス・実施ログ）は `docs/guide/execution-backlog.md`、戦略方針は `docs/guide/strategy-and-roadmap.md` を参照すること。

### 1.1 適用前提（2026-06-21）

**本番運用あり** — **再開 2026-06-21** · [合議 minutes](../analysis/evidence/v43_pending_councils_batch_minutes_20260621.md) · 日付正本 [`development-posture.md`](development-posture.md) **§1.1**。

| 状態                 | 本書の扱い                                                                       |
| -------------------- | -------------------------------------------------------------------------------- |
| **現状（本番運用）** | §3 以降の週次手順は **必須ゲート**。P0-A 全鎖・層 A · Gate を **実行する**       |
| **開発のみに戻す時** | [`development-posture.md`](development-posture.md) §4 逆手順で §3 必須を解除する |

開発中の変更は **実装 → 品質サイクル → オフライン BT / holdout → 合議 → 本番 TOML** の順で昇格する。

**新週の P0-A** は本書 **§3.1.1（全鎖）** を先に読む（**必須**）。**§3.2** は R1〜R3 済み・`test_end` 整合済みのときの R4 単体である。

**運用ポリシー（ゲート · 本番運用時のみ）**:

1. **厳密運用（新週を本番レーンで進めるとき）**: **新週データが到達したら**、`run-weekly-pipeline` と `mvp_weekly/<week>.json` による確認（`execution-backlog.md` P0-A）を**必須**とする。
2. **開発スピード優先のデプロイ**: **週次監査なし**で本番相当環境へ載せることは、**CI/CD 上は許容される**（ワークフローに週次ステップはない）。最低限・リスクは `execution-backlog.md` **「開発スピード優先の本番デプロイ」**を参照する。

新週が未到達の週に、カレンダーだけを理由に同じ手順を繰り返すことは**義務としない**。データ到達後の週次運用は必須である。仕様検証・研究は **バックテスト・感度・walk-forward** を主とする。

## 2. 適用範囲

- 週次パイプライン実行（primary / shadow）
- 週次判定（`recommended_action` / `rollback_reason`）
- 停止時の復旧、再開判定、監査ログ管理
- リアルタイム推論の運用監査

## 3. 週次標準運用

### 3.1 事前入力（共通）

1. 対象週の `confirmed_odds` と `meta_dataset` が利用可能であること（**新週初回**は §3.1.1 の全鎖で生成する）
2. `run-config-path` と `week-label` の整合が取れていること
3. primary / shadow の設定ファイルを確定していること
4. 単体レース実験を連系まで決済付きで回す場合は、`analysis:export-settlement-payouts-supplement` で補助払戻 CSV を生成し `optimization-design.md` §6.3 に従うこと

**新週初回**の `period.test_end` 延長・確定オッズ strict export・Stage1 再実行の順序は **§3.1.1** を正本とする（`execution-backlog.md` P0-A / P0-B.1 は当週テンプレ）。

### 3.1.1 新週 P0-A（全鎖・推奨）

**適用**: ISO 週の DB 出走データ到達後、本番レーンをその週で初めて進めるとき。**R1→R4 の一連**を回す。

**禁止（2026w22 初回失敗の教訓）**:

- `WEEK_LABEL` / `TEST_END` **環境変数だけ**を新週に合わせ、下表 4 TOML の `[period].test_end` を更新しないまま全鎖を開始すること — `profitability_runner` と `run-weekly-pipeline` は **TOML 正本**を読む。Step 4 で `period.test_end が対象週を包含していない` となり、R1/R2 完了後に失敗しうる。
- 全鎖実行中に 4 TOML の `test_end` を前週値へ戻すこと。

#### 3.1.1.1 同期対象 TOML（4 ファイル）

| 用途         | パス                                                                                                                    |
| ------------ | ----------------------------------------------------------------------------------------------------------------------- |
| Stage1 c02   | `configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml` |
| Stage1 stepe | `configs/backtest/unified_opt_p24_stepe_catboost_blend_w098_w13.toml`                                                   |
| Meta primary | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`                                           |
| Meta shadow  | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`                                |

**整合条件**: 4 ファイルの `[period].test_end` は **同一日付**とし、対象 `week-label` の **ISO 週末日**（例: `2026w22` → `2026-05-31`）以上であること。`run_weekly_pipeline.py` が Step 4 入口で fail-fast 検証する（`system-design.md` §9.4 週次運用系）。

#### 3.1.1.2 手順（順序固定）

| #   | 段    | 内容                                                                                                                                |
| --- | ----- | ----------------------------------------------------------------------------------------------------------------------------------- |
| 1   | 到達  | DB に対象 ISO 週の出走行があること（`load_race_entries` または `forward_week_probe_latest.json` の `p0_ready`）                     |
| 2   | 整合  | **4 TOML** の `test_end` を週末日に延長（§3.1.1.1）。`grep test_end` で 4 行一致を確認してから R1 へ                                |
| 3   | R1    | c02 / stepe `profitability_runner`（Walk-Forward・`artifacts/models` 更新）                                                         |
| 4   | R0    | c02 `predictions.csv` に `--strict` で `full_confirmed_odds_p0a_<week>_test_end_<YYYYMMDD>.csv` を export                           |
| 5   | R2    | `build_meta_dataset` × 2（primary c02 / shadow stepe・同一 `confirmed_odds`）                                                       |
| 6   | R4    | `run-weekly-pipeline` + `check-weekly-operation-status`。**R4 内**で primary meta Run → **deploy 再スコア** → 週次 filter（§5.2.2） |
| 6.5 | DL-C1 | P0 ラッパー **R4 後**: 乖離監査（OOF + deploy 基準）。`SKIP_DLC1=1` で省略可。再スコア本体は R4 内で実行済み（`--resume` で冪等）   |
| 7   | R5    | 別ホスト `artifacts/models` 同期・API 再起動（§5.1.3）                                                                              |

詳細チェック項目は `execution-backlog.md` **P0-A**・当週テンプレ **P0-B.1** を参照する。

#### 3.1.1.3 推奨コマンド（全鎖ラッパー）

当週の `WEEK_LABEL`・ISO 日付レンジ・`TEST_END`（= 週末日）は **`execution-backlog.md` P0-B.1** のプレースホルダ表を正本とする。

```bash
# 例: 2026w26（ISO 2026-06-22〜06-28）。TEST_END は 4 TOML を先に 2026-06-28 へ延長したうえで実行すること。
WEEK_LABEL=2026w26 TEST_END=2026-06-28 WEEK_PROBE_START=2026-06-22 WEEK_PROBE_END=2026-06-28 \
  bash scripts/ops/p0a_w21_full_chain.sh 2>&1 | tee "logs/p0a_${WEEK_LABEL}_$(date +%Y%m%d).log"
```

**注意**: ラッパーの `TEST_END` は確定オッズ CSV のファイル名とログ表示に使う。**R1/R4 のカレンダー端は TOML の `[period].test_end`** である。環境変数のみ更新して TOML を忘れると Step 4 で失敗する。

R4 単体（§3.2）が必要なときは [`scripts/ops/p0a_w17_when_ready.sh`](../../scripts/ops/p0a_w17_when_ready.sh)（`CONFIRMED_ODDS` 要設定）を参照する。

### 3.2 週次パイプライン単体（R4 のみ）

**適用**: **R1〜R3 済み**かつ **§3.1.1.1 の 4 TOML `test_end` が対象週を包含**しているとき。新週初回は **§3.1.1 を先に完走**すること。

```bash
uv run task analysis:run-weekly-pipeline -- \
  --week-label "<YYYYwWW>" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_p0a_<YYYYwWW>_test_end_<YYYYMMDD>.csv" \
  --count-for-cg1
```

`--confirmed-odds-source` は **当週全鎖 Step 4 で生成した strict CSV** を指定する（前週パスのままにしない）。

### 3.3 shadow 複数週監査（推奨）

```bash
uv run task analysis:run-weekly-shadow-batch -- ...
```

- `shadow_comparison/runs/<run_id>/summary.md` を正本監査結果として保存すること
- **判定評価の標準週範囲は 2026w06〜w14** とする（バッチの週範囲省略時既定。§3.6 参照）
- 単週差分ではなく複数週差分で判定すること
- 必要時は `--run-weekly-summary --require-operation-approval --run-operation-healthcheck` を付与し、batch 実行でも承認・ヘルスチェックを強制すること
- コマンドの完全例（`--comparison-output-dir`、cross-year、ゲート込み）は **§3.6** を参照すること

### 3.4 実行後チェック

1. `mvp_weekly/<week>.json` が更新されること
2. `recommended_action` が `continue` または `shrink` を維持していること
3. `rollback_reason` が stop 系 (`*_streak`) へ再遷移していないこと
4. `no_bet_rate` と `n_bets` の急変を確認すること
5. **DL-C1（deploy 正本化後）**: primary 最新 Run 配下に `predictions_meta_deploy.csv` があること。`artifacts/monitoring/mvp_weekly/<week>_predictions_meta_week.csv` の `pred_proba` が deploy 由来であること（`VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1` 時 · §5.2.2）。**P0 完了前の週**は §5.2.2 バックフィル手順で更新する

### 3.5 WSL2 週次自動実行（正本）

本環境は WSL2 + ローカル/LAN データ依存であるため、週次自動実行の正本は開発機 cron とする。**`execution-backlog.md` の運用ポリシー**では、ゲート必須は**新週到達後**である。cron は「新週データが揃った週の実行を忘れない」ための補助であり、**未到達週の空実行を必須とはしない**（スケジュールはデータ到達に合わせて調整してよい）。

**重要**: `run_weekly_ops_wsl.sh` は **§3.2（R4 単体）** のみを実行する。**新週初回**は §3.1.1 の全鎖（R1→R4）を手動で完走し、4 TOML の `test_end` と strict 確定オッズを揃えてから cron を有効化すること。cron のみで新週を初めて回すと §7.1 と同型の `period.test_end` 失敗になりうる。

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

複数週 shadow 監査は開発機で定期実行または手動実行すること。複数週をまたぐ監査では **`--comparison-output-dir`** に実行 ID 用のサブディレクトリ（例: `shadow_comparison/runs/<実行ID>`）を指定し、既存週の CSV/MD と混在させないこと。

**判定評価の標準週範囲**は **2026 年次の ISO 週 06〜14**（9 週）とする。`run-weekly-shadow-batch` の **`--iso-year` / `--week-from` / `--week-to` を省略した場合の既定**が `--iso-year 2026 --week-from 6 --week-to 14` である。別レンジを使う場合は明示すること。

**先頭週が 06 である理由**: 現行長期メタの `predictions_meta.csv` は walk-forward の**テスト窓**に一致する行のみを出力し、**2026-02-07 以降**の `race_date` に限定されうる。それより前の ISO 週（例: **2026w04**）は週次フィルタで **0 件**となりバッチが停止する。メタ TOML や入力 CSV を変えたら、**`predictions_meta.csv` の `race_date` 最小値が属する ISO 週以上**を `--week-from` に選ぶこと。

#### 3.6.1 標準レンジ（既定 CLI、軽量監査）

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/<実行ID>"
```

明示する場合は次と同値である。

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --iso-year 2026 --week-from 6 --week-to 14 \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --confirmed-odds-source "artifacts/confirmed_odds/full_confirmed_odds_t67_run_20260407_test_end_20260405.csv" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/<実行ID>"
```

#### 3.6.1b 週ラベル明示（任意サブセット）

```bash
uv run task analysis:run-weekly-shadow-batch -- \
  --week-labels "2026w04,2026w05,2026w06" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/<実行ID>"
```

#### 3.6.2 長期（cross-year）の週ラベル生成例

ISO 年をまたぐ週を列挙する場合は、シェルでラベル文字列を生成して渡す。

```bash
WEEKS=$(uv run python -c "print(','.join([f'2025w{i:02d}' for i in range(34,53)] + [f'2026w{i:02d}' for i in range(6,15)]))")
uv run task analysis:run-weekly-shadow-batch -- \
  --week-labels "$WEEKS" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/<実行ID>"
```

上記は **`--run-weekly-summary` を付けない**ため、`progress.json` や承認ゲートは更新されない。週次フィルタ・補正・variant 間比較レポート（`summary.md` 等）のみを得る軽量監査である。

#### 3.6.3 運用ゲート込み（本番週次に近い挙動）

各週の primary 実行後に weekly summary・承認・ヘルスチェックまで実行する。`--require-operation-approval` 利用時は、`.env.weekly` 等で設定した **`VANGUARD_WEEKLY_APPROVAL_TOKEN`** が `--approval-token` と一致している必要がある。

**運用頻度の目安**: 平常の多週比較は **§3.6.2 の軽量監査**で足りる。本節は設定変更直後・新週初回・インシデント調査など **必要なときのみ** 用いる（`execution-backlog.md` P0-B.3）。

```bash
WEEKS=$(uv run python -c "print(','.join([f'2025w{i:02d}' for i in range(34,53)] + [f'2026w{i:02d}' for i in range(6,15)]))")
uv run task analysis:run-weekly-shadow-batch -- \
  --week-labels "$WEEKS" \
  --run-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml" \
  --shadow-config-path "configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml" \
  --comparison-output-dir "artifacts/monitoring/mvp_weekly/shadow_comparison/runs/<実行ID>" \
  --run-weekly-summary \
  --assert-operation-not-stopped \
  --require-operation-approval \
  --approval-actions "shrink,stop" \
  --approval-token "${VANGUARD_WEEKLY_APPROVAL_TOKEN}" \
  --run-operation-healthcheck
```

単年度かつ週ラベルを手書きする場合は、`--week-labels "2026w06,...,2026w14"` の形で **3.6.1 と同様に** `--run-weekly-summary` 以降を付与すればよい。

ヘルスチェック失敗のみバッチを止めたくない場合は **`--allow-healthcheck-failure`** を追加できる。監査正本の厳密性は下がるため、**`artifacts/monitoring/mvp_weekly/<週>_operation_healthcheck.json` を手動で精査すること**。

### 3.7 補正係数推定（estimate-correction）と NaN

週次パイプライン内の補正係数推定は `src/vanguard/analysis/correction_factor_estimator.py` が正本である。確定オッズは揃っていても、**その週の重複評価対象 BET の確定払戻合計が 0（例: 週内全外れ）**のとき、集計上 `roi = total_return / total_bet` が **0** となる。実装は **`confirmed_metrics.roi > 0` のときのみ** t30 と確定の比率（ポイント推定）を計算し、それ以外は **`correction_factor_point` を NaN** とする（0 除算や無意味な比率を避けるため）。日次比のブートストラップも **`roi_day_confirmed > 0` の日が無い**と **`ratio_days_used = 0`** となり、保守的係数・CI も NaN になりうる。

**運用上の解釈**: その週は「補正係数を数値として定義できない週」である。確定オッズ欠損とは別事象である。ダッシュボードや集計では **NaN / null を「補正対象外」**として扱い、前週係数の暗黙適用や 0 への丸めをしないこと（誤解釈の原因になる）。

#### 3.7.1 既定運用方針（合意デフォルト）

- **NaN 週**は上記どおり **補正対象外**とする。前週係数の自動繰越・係数を 0 として扱う集計は行わない。
- 表示上は **「補正不可」/ N/A** を推奨する（実装の有無は UI 次第である）。

バックテスト延長・多週監査の経緯と残タスクは `docs/guide/strategy-and-roadmap.md` の現在地節および `docs/guide/execution-backlog.md` を参照すること。

#### 3.7.2 `check-weekly-operation-status` の `overall_ok` と NaN 補正週

`mvp_weekly/<week>.json` に **`cf_drift_rate` が NaN**（補正係数が数値化できない週。§3.7 と同根）が載ると、`check_weekly_operation_status.py` の **`cf_drift_rate_not_exceeded`** は **`float('nan') <= threshold` が偽**となり、**`overall_ok=false` になりうる**。これはデータ欠損ではなく、**補正ドリフト率を定義できない週**の表れである。

- **`recommended_action` が `stop` でなく**（例: `shrink`）、**`rollback_reason` が stop 系に再遷移していない**なら、`execution-backlog.md` の P0 完了条件（運用継続ゲート）は満たしうる。**`overall_ok` は厳格な自動健全性の総合フラグ**であり、**P0 の「止まらないこと」と同義ではない**。
- 監査用 JSON は **`--output-json` と `--no-fail-on-check`** で必ず保存し、findings を人手で確認する（§3.6.3 の補足どおり）。
- **`n_bets_not_too_low`**: 当該週の `n_bets`（補正サマリ由来）が、直近週の中央値に対し **`--min-bets-ratio`（既定 0.5）** を下回ると偽になる。開催が週末に偏る ISO 週・**補正 NaN 週**と**同時に起きやすい**。`operation_recommendation` が **`shrink`** なら、**既にベットサイズ縮小の推奨**が載っているため、次週の P0-A とセットで解釈する。

### 3.8 P4-1 受入ゲート（T1-7・多モデル shadow）

**目的**: `docs/spec/future-work-track.md` §3 の **T1-7** として、P2-4 StepE と同系の週次判定（`recommended_action`・`n_bets` 急減・ドリフト等）を **既存の自動ヘルスチェック**に接続し、多モデル（例: **stepe** shadow）の昇格判断をテンプレ化する。

**正本（実装）**: `scripts/check_weekly_operation_status.py`（タスク: `uv run task analysis:check-weekly-operation-status`）。`mvp_weekly/progress.json` の **canonical 週エントリ**（`YYYYwWW`）を読み、対象週と直近 `--lookback-weeks`（既定 4）週を比較する。

**監査項目（findings の `check` 名）**:

| 項目                                                                             | 意味                                               | 既定閾値・備考                                                                               |
| -------------------------------------------------------------------------------- | -------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| `recommended_action_allowed`                                                     | `operation_recommendation.action` が許容集合に入る | `--allow-actions` 既定 `continue,shrink`（§3.4 と整合）                                      |
| `cf_drift_rate_not_exceeded` / `cf_drift_status_allowed`                         | 補正係数ドリフト                                   | 既定 0.12 / `ok,warn`                                                                        |
| `rollback_not_streak`                                                            | `rollback_reason` が `*_streak` で終わらない       | stop 連鎖の再発検知                                                                          |
| `n_bets_not_too_low`                                                             | 採択件数の週次急減                                 | 直近中央値比 **`--min-bets-ratio` 既定 0.5**（P3-6 の `mean_n_bets_ratio` 運用下限と同水準） |
| `no_bet_rate_not_worsened`                                                       | 見送り率の悪化                                     | 中央値比 `+0.10` まで許容                                                                    |
| `drift_psi_not_exceeded` / `drift_ece_not_exceeded` / `drift_brier_not_worsened` | 特徴・校正ドリフト監視                             | `drift_monitoring` 欠損時は該当検査をスキップ相当                                            |

**実行例**（単週スナップショットを JSON に残し、失敗しても終了コード 0 で取り込む。P0-B 運用と同型）:

```bash
uv run task analysis:check-weekly-operation-status -- \
  --progress-path "artifacts/monitoring/mvp_weekly/progress.json" \
  --week-label "2026w14" \
  --min-bets-ratio 0.5 \
  --output-json "artifacts/monitoring/mvp_weekly/status_snapshots/<タグ>_check_weekly_operation_status.json" \
  --no-fail-on-check
```

**多週の定性・比較**: §3.6 の `run-weekly-shadow-batch` と `shadow_comparison/runs/<実行ID>/summary.md` を併用する。ゲート込みで週次を進める場合は §3.6.3 の `--run-operation-healthcheck` を参照する。

**本番推論（T1-6）との関係**: 多モデル blend を **API 第1段に載せる**前は、`docs/guide/strategy-and-roadmap.md` トラック B および **§5.1.4**（B-2）に沿い、**`ranking_aux` オフ**の学習経路で `stage1_tree_ensemble.json` 等が出力されることを確認すること。

## 4. 判定と停止

### 4.1 共通判定ゲート

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（複合・8 `BetType`）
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
   - **ガードレール週次フラグ（2026-07-30〜）**: `mvp_weekly` の `guardrail_triggered` は **ISO 週ローカル**（`bets_detail` を当週に限定して再計算）を正本とする。全期間 walk-forward の `scenario_summary` 値は `guardrail_monitoring.full_period` に併記するのみ（汚染防止 — [A1](../analysis/evidence/guardrail_week_local_a1_20260730.md)）
4. **Doctrine auto-halt**（`src/vanguard/analysis/auto_halt.py`・Plan §5.7）— **監視専用**（2026-06-02 格下げ）:
   - **出力のみ**: `run_weekly_pipeline.py` が `*_auto_halt_precheck.json`（`monitoring_only: true`）と週次 JSON `doctrine_alignment.auto_halt_*` を記録。**`staking_mode` は上書きしない**。
   - **運用正本**: shrink / stop / continue は **`operation_recommendation`**（rollback 系・§4.2.1 項 1–3, 5–7）。auto-halt の `should_halt=true` は **参考信号**（P13 ダッシュボード・合議材料）。
   - **非適用**: v2 ライブ予測 API — 下記 §4.2.2。
   - トリガ定義（参考）: 連敗 20 · `rolling_roi(window=50) < 0.85` · `rolling_drawdown(window=100) < -0.25` → halt 相当信号 · `weekly_roi < 0.7` → warn 信号。
   - **Vol.VI 付録 B 短窓 3 種**は **Gate 2 まで見送り** — [trigger_diff](../analysis/evidence/doctrine_integration_P7_trigger_diff_20260525.md)
5. 見送り率:
   - `no_bet_rate >= 0.20` が 2 週連続で `warn`
   - `no_bet_rate >= 0.35` が 2 週連続で `stop`
   - `consecutive_no_bet_races >= 12` で当週 `warn`
   - 券種別 `no_bet_rate_by_bet_type[bet_type]` も同閾値で `warn/stop` 判定する
6. 運用母集団:
   - rollback 連続判定は `week_label` 接尾辞なしの primary 週のみを対象とする
   - `-fast-r*` 等の shadow 系は監査専用として分離する
7. Phase2 開始条件（転記）:
   - 直近 8 週 `max_drawdown >= -0.05` を満たすこと

#### 4.2.2 auto-halt とライブ予測の境界（2026-06-02 · **設計意図: ライブ非配線**）

**設計判断（2026-06-02 確定）**: `resolve_staking_mode_with_auto_halt` は **週次シミュレーション専用**とする。v2 PRO ライブ推論（`prediction_service.py`）へ **配線しない**のは意図的である。理由: (1) ライブ賭け金は UI・運用者判断が正本、(2) 週次 shrink/stop（`operation_recommendation`）との二重制御を避ける、(3) auto-halt は P13 合議・四半期レビュー向けの**参考信号**に限定する。総合レビュー R-repo_head-003 は **doc 明記でクローズ**（コード配線 PR は不要）。

| 経路                       | auto-halt                                                | 人間が従う正本                                                          |
| -------------------------- | -------------------------------------------------------- | ----------------------------------------------------------------------- |
| 週次 `run-weekly-pipeline` | **監視 JSON のみ**（シミュレーション設定は TOML どおり） | `mvp_weekly/<week>.json` の `operation_recommendation`                  |
| v2 PRO ライブ予測 API      | **非適用（意図的）**                                     | 週次 JSON と [`webui-guide.md`](../spec/webui-guide.md) §9.4 の手動判断 |

週次で `operation_recommendation.action=shrink` 等が出た場合、運用者は **PRO 設定 UI または賭け金判断**で従う。auto-halt の halt 信号は **自動で賭けを止めない**。PRO ダッシュボードの「停止シグナル(監視)」も同様に参考表示のみである（[`webui-guide.md`](../spec/webui-guide.md) §9.12）。

#### 4.2.3 P7 shrink 乗数（guardrail_multiplier · 2026-06-09 開発実装）

**開発レーンで `guardrail_multiplier` を実装した。** 乗数の意味は経路ごとに分ける（2026-08-14 · 自己ラッチ防止）。

| 項目               | 規則                                                                                                                                          |
| ------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| 正本コード         | `src/vanguard/analysis/guardrail_multiplier.py` · `PortfolioParams.guardrail_multiplier`                                                      |
| 週次・見送り率監査 | **前週 stop/shrink を賭け金に載せない** — `build_weekly_portfolio_health_audit_context`。`race_decision` / `no_bet_rate` は TOML 戦略の健康度 |
| 週次・監視記録     | `*_auto_halt_precheck.json` の `portfolio_health_audit.monitoring_would_apply_multiplier` に「掛けたら何倍か」だけ残す                        |
| ライブ配線         | 週次乗数は **AUD-30 で削除済み** — 手動 `temporary_bet_size_scale` のみ（§4.2.3a）                                                            |
| 本番 TOML          | **自動反映しない**                                                                                                                            |
| 禁止（自己ラッチ） | 前週 `action=stop` → 監査シミュレーションを 0 円 → 見送り 100% → 再 stop、の循環                                                              |

証跡: [`dev_lane_impl_batch_20260609.md`](../analysis/evidence/dev_lane_impl_batch_20260609.md) · [`weekly_portfolio_health_audit_latch_prevention_20260814.md`](../analysis/evidence/weekly_portfolio_health_audit_latch_prevention_20260814.md)。

#### 4.2.3a 本番ライブへの週次ガードレール適用（AUD-30 · 2026-06-20 削除完了）

**要点**: 週次の「買わないで」信号は **監視のみ** である。本番の買い金額には **週次信号を掛けない**。

| 項目               | 規則                                                                                                                                 |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| 週次信号           | `operation_recommendation` · `auto_halt` は **ダッシュボード・週次 JSON の監視のみ**（`build_weekly_guardrail_monitoring_snapshot`） |
| 本番賭け金への適用 | **削除済み** — `apply_live_portfolio_guardrail` · `VANGUARD_LIVE_GUARDRAIL_ENABLED` は **AUD-30 Phase 1 で廃止**                     |
| 設定 UI の一時調整 | `temporary_bet_size_scale` は **`0` でも** runtime override として適用される（`apply_runtime_bet_size_override` · 手動縮小）         |
| 正本コード         | `prediction_service._load_portfolio_params()` → `apply_runtime_bet_size_override` のみ                                               |

証跡: [`aud30_live_guardrail_removal_closure_20260620.md`](../analysis/evidence/aud30_live_guardrail_removal_closure_20260620.md) · Phase 2 rollback 記録 — **§4.2.3b**（G-PC-6 可決 2026-06-21）。

#### 4.2.3b 週次 rollback 自動実行の記録（AUD-30 Phase 2.3 · 2026-06-21）

`run_weekly_pipeline` が `--auto-rollback-config-path` 指定で rollback 変種を実行した週は、**同一 evidence 1 枚**に次を記録する。

| 項目        | 正本                                                         |
| ----------- | ------------------------------------------------------------ |
| primary 週  | `week_label`（例: `2026w24`）                                |
| rollback 週 | `{week_label}-rollback-auto`                                 |
| run_meta    | primary / rollback の `run_meta.json` パス                   |
| 週次 JSON   | `artifacts/monitoring/mvp_weekly/<week>.json` と rollback 側 |
| トリガ      | `operation_recommendation.action` · `rollback_reason`        |

**起票先**: `docs/analysis/evidence/weekly_rollback_auto_<yyyymmdd>.md`（月 1 回以上 · rollback 実行週は必須）。

**Done**: evidence に primary vs rollback の ROI · n_bets · recommended_action を表で残す。本番 TOML 自動差替は **禁止**。

**M-S4（破産確率モンテカルロ）**: 週次 `mvp_weekly/<week>.json` の `ruin_probability_monitoring` と `*_auto_halt_precheck.json` の `ruin_probability_mc` は、上記と同様 **監視・合議用の参考信号**である。`ruin_risk_level: halt` や `ruin_probability_mc_high` は **自動停止機構ではない**（fac6a75 レビュー対応 · [`review_fac6a75_residual_design_notes_20260604.md`](../analysis/evidence/review_fac6a75_residual_design_notes_20260604.md)）。

#### 4.2.4 live 主レーン自動防衛の一覧（M-20 · 2026-06-12）

v2 PRO ライブ推論で **機械的に賭け金・経路を縮小/停止**する層を 1 表に固定する。

| 層                     | 役割                                                                      | 既定                    | 環境変数 / 正本                                 |
| ---------------------- | ------------------------------------------------------------------------- | ----------------------- | ----------------------------------------------- |
| 週次 shrink 乗数       | 監視 would-apply のみ（見送り率監査の賭け金には載せない · 2026-08-14）    | 監視 JSON 依存          | §4.2.3 · `guardrail_multiplier.py`              |
| ライブ週次ガードレール | §4.2.3a — 本番賭け金への週次適用                                          | **削除済み**（AUD-30）  | §4.2.3a · 監視のみ                              |
| 手動賭け金 override    | `temporary_bet_size_scale` のみ `_compute_bet_amount` / MILP 後処理へ配線 | 有効（M-14）            | `apply_runtime_bet_size_override`               |
| MILP 安全柵            | `staking_mode=halt` · `kelly_max_bet_per_ticket` · 乗数半減               | 有効（M-13）            | `milp_selector.py`                              |
| fallback サーキット    | ML 失敗→パイプライン CSV フォールバックの連発で NO_BET                    | **ON**（2026-06-12）    | `VANGUARD_FALLBACK_CIRCUIT_ENABLED`（未設定=1） |
| 予算上限               | レース/日次/券種 cap                                                      | TOML + runtime override | `PortfolioParams`                               |
| auto-halt 直接停止     | ライブ `staking_mode` 上書き                                              | **OFF（意図的）**       | §4.2.2                                          |

fallback サーキットが開いたときは `FALLBACK_CIRCUIT_OPEN` で NO_BET となる。手動点検完了まで `_fallback_circuit_open` をリセットすること（`invalidate_cache()` または API 再起動）。

#### 4.2.5 層 A adoption gate と CI の役割分担（R-reach-001 · 2026-06-20）

週次 Doctrine 層 A チェックは、本番運用中も **手動 task** とする。GHA CI には組み込まない。

| チェック                             | CI（GHA）                                           | 手動 / NAS 定期                                     |
| ------------------------------------ | --------------------------------------------------- | --------------------------------------------------- |
| T2-8 L2a 収益ゲート                  | ✅ `uv run task t2-8-l2a-gate-check-ci`             | —                                                   |
| 層 A `adoption_gate_pass`（forward） | ❌ 未組込（意図的）                                 | `uv run task analysis:check-doctrine-gate1-forward` |
| Layer1 純粋 TOML 契約                | ✅ `uv run task ci:walk-forward-toml-layer1-policy` | —                                                   |

層 A forward チェックは **本番採用の合議用**である。週次パイプライン完走後に手動実行し、結果を evidence に残す。L2a のみ CI で自動ゲートするのは **予算固定 fixture** の回帰検知に限定するためである。

**R-arch-001 解消（2026-06-20）**: §4.2.2 の「live auto_halt 非配線」は維持する。**AUD-30（2026-06-20）** により週次 shrink 乗数のライブ配線は削除済みである。本番予測は `apply_runtime_bet_size_override`（手動 `temporary_bet_size_scale` のみ）と §4.2.4 の MILP 安全柵 · fallback が正本である。

### 4.3 復旧条件

- 自動解除は行わないこと
- 原因、是正、再実行結果を記録したうえで再開判定すること
- 再開時は `check-weekly-operation-status` の結果を保存すること
- **auto-halt 監視信号**（`should_halt=true`）は四半期合議の参考とする。実際の停止・縮小は **`operation_recommendation`** に従う（Plan §5.7.2 の「staking_mode 復帰」は rollback 停止解除手順を指す）

#### 4.3.1 bankroll 更新ルール（¼ Kelly 本番移行時・Plan §5.1.4）

| 項目       | 規則                                                                            |
| ---------- | ------------------------------------------------------------------------------- |
| 更新粒度   | 月初（毎月初週、前月確定 P&L を反映）                                           |
| 増えた場合 | 前月末純資金 > `kelly_bankroll` のとき、差分の **50%** を反映                   |
| 減った場合 | 前月末純資金 < `kelly_bankroll` のとき、差分の **100%** を反映                  |
| 下限       | `kelly_bankroll < 初期 × 0.5` で `staking_mode = fixed` へフォールバック＋ halt |
| 記録       | `artifacts/monitoring/bankroll_log.jsonl` に月次更新ログ                        |

**合議確定（Plan §10 #3・2026-05-25）**: 上記規則を bankroll 正本とする。絶対上限 2.0× のハードキャップは四半期合議で再検討する。

```bash
uv run task analysis:update-kelly-bankroll -- --month-label YYYY-MM --month-end-net-worth <円> --dry-run
```

`--write-toml` で `configs/portfolio/budget_profile_5000_180000.toml` の `kelly_bankroll` を更新する。手順詳細は `doctrine-integration-runbook.md` §1.6。

#### 4.3.2 Zone share anchor（観測期・Plan §10 #2）

Gate 1〜2（`zone_filter_enabled=False`）の間は、`doctrine_alignment.zone_share_within_anchor` が `false` でも **Gate 不通過理由にしない**。週次 JSON で記録し、四半期合議で anchor 調整を検討する。

| パラメータ              | 合議確定値（2026-05-25）              |
| ----------------------- | ------------------------------------- |
| Zone 境界（rank_ratio） | A≤0.25, B≤0.60, C>0.60（`zone.py`）   |
| zone_share_min/max      | A:0.10–0.40, B:0.30–0.70, C:0.00–0.20 |
| `theta_high` / `gamma`  | P3 着手まで据置（0.10 / 2.0）         |
| `DOCTRINE_BOUNDS`       | `portfolio_optimizer.py` 正本         |

**四半期調整手順（Gate 2 前ミニ合議 2026-05-25 確定）**:

1. `uv run task analysis:summarize-doctrine-zone-share` で walk-forward 集計 JSON を更新する
2. 標準レンジ（w06–w14 prod）で anchor 内週数を確認する（2026-05-25 時点: 9 週中 6 週内）
3. 三者合議で ±0.05 単位の調整要否を決める。**単独週の边际超過（例: B=0.704）だけでは調整しない**
4. 決議は `docs/analysis/evidence/doctrine_integration_P2_anchor_review_<yyyymmdd>.md` に起票する
5. Gate 1〜2 観測期は anchor 外れを Gate 不通過理由にしない（警報のみ）

**2026-05-25 決議**: anchor **現行維持** — [anchor 再合議 evidence](../analysis/evidence/doctrine_integration_P2_anchor_review_20260525.md)

#### 4.3.5 BetTypeSpec staging / 本番投入（Plan §5.1.6 · C#25）

**正本**: [`optimization-design.md`](../spec/optimization-design.md) §10.8.2–§10.8.3 · Plan §5.1.6 · **案 C 採用** — [議事録](../analysis/evidence/doctrine_integration_s10_25_bet_type_spec_option_c_council_minutes_20260602.md)

| 段階       | 手順                                                                                      | 完了条件                                                                                                                                                                    |
| ---------- | ----------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1. 実装    | `bet_type_spec.py` + `_compute_bet_amount(bet_type=...)` 配線                             | 単体テスト PASS                                                                                                                                                             |
| 2. 層 B    | 層 B+ replay（フラグ ON vs OFF 比較）                                                     | ROI ±5% · DD 非悪化 — evidence 起票                                                                                                                                         |
| 3. staging | `SPEC=1` + `BUDGET_NEUTRAL=1` — 新規 env / 再 ON 時 **推奨**（必須期間は Prod GO で終了） | `app:verify-bet-type-spec-staging` PASS · [合議 2026-06-12](../analysis/evidence/p0_b2_b3_council_decisions_20260612.md)                                                    |
| 4. prod GO | 三者合議 + NAS 反映                                                                       | [evidence](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md) **C25-GO-1 完了**（2026-06-02 · verify PASS）· C25-GO-2 forward **2026-06-08 完走** |

**案 C（予算中立化）**: `VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1`（**SPEC=1 必須**）— レース合計を OFF 水準に再スケール。設計正本 [option C evidence](../analysis/evidence/doctrine_integration_bet_type_spec_option_c_budget_neutral_20260602.md) · §10.8.2.6。

```bash
# 層 B replay（案 C）
env -u DB_HOST -u DB_PORT -u DB_NAME -u DB_USER -u DB_PASSWORD \
  VANGUARD_BET_TYPE_SPEC=1 VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1 \
  uv run task analysis:bet-type-spec-layer-b -- \
  --output-dir artifacts/portfolio_sim_shadow/bet_type_spec_layer_b_neutral_20260602
```

**案 C 有効化（Docker）**:

| 環境     | 手順                                                                                                                                                                            |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NAS 本番 | `.env` に `SPEC=1` · `BUDGET_NEUTRAL=1` → `docker compose up -d --build api`（[prod GO evidence](../analysis/evidence/doctrine_integration_bet_type_spec_prod_go_20260602.md)） |
| WSL dev  | `docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build api`（`dev.yml` が api に 1/1）                                                                   |

```bash
# コンテナ内検証（イメージ再ビルド後 · Dockerfile.api に同梱）
docker compose exec api uv run python scripts/verify_bet_type_spec_staging.py --require-enabled
# または
uv run task app:verify-bet-type-spec-staging
```

#### 3.1.2 戦術 v3 Operator 本番試用（2026-06-08）

管理者のみが利用する Operator UI（`/` · `/race/[id]`）で **戦術プリセット v3** を試用する手順。Phase Q 正式 GO ではなく **AUD-26 観察** の位置づけ。

| 段階                | 手順                                                                                      | 完了条件                                                     |
| ------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| 1. 開発ホスト smoke | `uv run task ops:tactic-v3-operator-prod-activation`                                      | exit 0 · バックエンド 4 Delta v3 PASS（UI ボタン数とは独立） |
| 2. NAS 反映         | `git pull` → `bash scripts/deploy/deploy-vanguard.sh "${PROJECT_PATH}"`                   | `/health` 200                                                |
| 3. NAS smoke        | `docker compose exec api uv run python scripts/smoke_tactic_preset_v3_staging.py`         | exit 0                                                       |
| 4. 目視             | 管理者ログイン → `/race/[id]` で **U4 本線 3 択**（標準 / 利益最大 / 別券種）各で予測実行 | 各 snapshot `tactic_profile_version=v3`                      |
| 5. 戦術別 KPI（影） | `uv run task ops:aud26-tactic-weekly-kpi`                                                 | JSON 出力 · 週次メモへ転記                                   |

正本: [`tactic_preset_v3_operator_prod_activation_20260608.md`](../analysis/evidence/tactic_preset_v3_operator_prod_activation_20260608.md) · backlog **AUD-26** · KPI 手順 [`aud26_tactic_weekly_kpi_procedure_20260815.md`](../analysis/evidence/aud26_tactic_weekly_kpi_procedure_20260815.md) · 直近週次 [`tactic_preset_v3_operator_observation_20260819_weekly.md`](../analysis/evidence/tactic_preset_v3_operator_observation_20260819_weekly.md)。

**禁止**: prod 週次 TOML 差替 · Phase Q 封印窓を採用根拠にした正式 GO 宣言 · `/pro/*` 復活。

未ビルド時はホストで `env VANGUARD_BET_TYPE_SPEC=1 VANGUARD_BET_TYPE_SPEC_BUDGET_NEUTRAL=1 uv run task app:verify-bet-type-spec-staging`。

**ロールバック**: `VANGUARD_BET_TYPE_SPEC=0` または env 削除 — Kelly のみに即復帰。`kelly_fraction` / prod TOML は変更しない。

**Gate 1（層 A）**: **不要** — C#25 は層 B で検証する。

#### 4.3.3 Doctrine Integration Gate 中止規約（Plan §10 #9）

| 項目        | 規則                                                                                        |
| ----------- | ------------------------------------------------------------------------------------------- |
| 判定者      | 各 Gate ごとに運用・モデル・思想の三者合議                                                  |
| 中止検討    | **3 Gate 連続不通過**で 16 週ロードマップ全体の中止を検討する                               |
| 証跡        | 不通過 Gate ごとに `docs/analysis/evidence/doctrine_integration_gate<N>_fail_<yyyymmdd>.md` |
| 層 B replay | 過去週リハーサルの PASS/FAIL は Gate 代替にならない（Plan §4.7）                            |

合議議事録: `docs/analysis/evidence/doctrine_integration_s10_council_minutes_20260525.md`

#### 4.3.4 auto-halt 監視信号と復帰手順（Plan §5.7.2 · 2026-06-02 監視専用化）

auto-halt の `should_halt=true` は **監視信号** である。実際の停止・縮小は **`operation_recommendation`**（rollback）に従う。監視信号が続く場合の復帰検討は **四半期合議（運用・モデル・思想の三者）** で行う。

| 手順        | 内容                                                                                            |
| ----------- | ----------------------------------------------------------------------------------------------- |
| 1. 記録     | 発火週の `*_auto_halt_precheck.json`（`monitoring_only: true`）と週次レポートを保存する         |
| 2. 原因分析 | 発火トリガと当週 ROI・DD・連敗を突合。`operation_recommendation` との乖離があれば両方を記録する |
| 3. 是正     | モデル drift・補正係数・Portfolio 設定のいずれかを特定し、是正案を文書化する                    |
| 4. 合議     | 三者合議で「復帰可 / 継続停止 / 縮小運用」のいずれかを決議する                                  |
| 5. 復帰実行 | 合議可決時のみ TOML または運用判断で反映する（`operation_recommendation` を正本とする）         |
| 6. 証跡     | 決議と実行を `docs/analysis/evidence/doctrine_integration_P7_recovery_<yyyymmdd>.md` に起票する |

**warn（`weekly_roi_below_0_7`）**: 購入継続可。週次レポートで監視し、2 週連続 warn で合議を招集する。

**bankroll 下限連動**: `kelly_bankroll < 初期 × 0.5` の場合は §4.3.1 に従い `staking_mode = fixed` へフォールバックし、bankroll 復帰と合議復帰を同時に記録する。

層 B 確認 evidence: [P7 auto-halt rehearsal](../analysis/evidence/doctrine_integration_P7_auto_halt_rehearsal_20260525.md)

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

### 5.0 予測正本ポリシー（採用ゲートと UI の二層正本）

「予測の正本」は **用途ごとに1つ** とし、混同を避ける。いずれも API 応答の **`strategy_summary.strategy_name`** で実際の予測種別（ユーザー向けラベルは `prediction-source-labels.ts`）を追跡する。

| 用途                     | 正本                                                                       | 備考                                                                                                                |
| ------------------------ | -------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **採用ゲート・週次監査** | 週次パイプライン成果物（`predictions_meta.csv`・`mvp_weekly/<week>.json`） | forward 正式判定・Gate 通過の根拠。`operations-guide.md` §3                                                         |
| **PRO 当日の星と判断**   | `POST /api/races/{race_id}/predict` の応答（`strategy_summary` 一式）      | ユーザーはその場の分析信頼度・勝負度の星で判断する。`webui-guide.md` §3.2.1                                         |
| **フォールバック**       | 正本ではない（劣化モード）                                                 | `fallback_used=true` または `portfolio_opt_fallback` / `portfolio_opt_pipeline`（意図しない経路）時は UI で明示する |

#### 5.0.0.1 環境変数 `VANGUARD_UI_PREDICTION_MODE`

| 値                                         | 用途                                                                  | 設定先                                                             |
| ------------------------------------------ | --------------------------------------------------------------------- | ------------------------------------------------------------------ |
| **`realtime_first`**（**既定・PRO 本番**） | リアルタイム ML（Stage1→Meta live 可）→ パイプライン CSV → オッズ近似 | 本番 `.env` / `docker-compose.yml` api サービス                    |
| **`pipeline_first`**                       | パイプライン CSV を優先                                               | **モデル未配置の dev/staging のみ**検討。本番 PRO では原則使わない |

本番 compose では `VANGUARD_UI_PREDICTION_MODE=realtime_first` を **明示**すること（§5.4.3・`.env.example` 参照）。

#### 5.0.0.2 乖離監査（週次ルーティン）

Stage1/Meta 更新後および新週 P0 完了後に、§5.2.2 の **`analysis:audit-prediction-source-divergence`** を実行し、リアルタイム経路とパイプライン CSV の乖離を記録する。**P0 全鎖ラッパー**（`p0a_w21_full_chain.sh` · `p0a_l1_w23_when_ready.sh` 等）は R4 **後**に Step 6.5 で **乖離監査**を自動実行する（deploy 再スコア本体は **R4 内** · §5.2.2）。閾値超過時は R1〜R3 の版ずれ（Stage1 更新後 Meta 未追従等）を疑う。

**Gate 入力**: `mvp_weekly` / 採用ゲートの Stage1 正本は **`pred_proba_deploy` 優先 + OOF フォールバック**（`VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1` 既定 · PR-DLC-5）。`0` で従来 OOF のみ。**Meta 学習・`build_meta_dataset` 入力は OOF `pred_proba` 維持**（deploy 列は週次 sim / API パイプライン候補 / live gate 用）。**正本起票**: [`pipeline_stage1_deploy_rescore_entry_20260613.md`](../analysis/evidence/pipeline_stage1_deploy_rescore_entry_20260613.md)。

#### 5.0.0.3 本番 API デプロイ前チェックリスト（認証・ドキュメント）

本番 compose（NAS 等）へ `docker compose up` / API 再デプロイする**前**に、`.env` で次を確認する。

| 項目             | 環境変数                             | 本番要件                     | 未設定・誤設定時の挙動                                      |
| ---------------- | ------------------------------------ | ---------------------------- | ----------------------------------------------------------- |
| 内部認証 secret  | `VANGUARD_INTERNAL_AUTH_SECRET`      | **必須**（長ランダム文字列） | 全 `/api/*` が **503 `AUTH_NOT_CONFIGURED`**（fail-closed） |
| API ドキュメント | `VANGUARD_API_DOCS_ENABLED`          | **`0`（無効）** を推奨       | `1`（既定）のとき `/docs`・`/redoc`・`/openapi.json` が公開 |
| DL-C1 API 候補   | `VANGUARD_PIPELINE_USE_DEPLOY_PROBA` | **`1`（既定）**              | `0` でパイプライン候補 Stage1 が OOF に戻る（§5.2.2）       |
| DL-C1 週次 Gate  | `VANGUARD_WEEKLY_USE_DEPLOY_PROBA`   | **`1`（既定）**              | `0` で週次 sim / live gate が OOF のみ（ロールバック用）    |

確認例（デプロイ先ホスト）:

```bash
grep -E '^(VANGUARD_INTERNAL_AUTH_SECRET|VANGUARD_API_DOCS_ENABLED)=' .env
curl -s -o /dev/null -w '%{http_code}\n' "http://127.0.0.1:${VANGUARD_UI_PORT:-8000}/health"
# docs 無効時: /docs は 404
curl -s -o /dev/null -w '%{http_code}\n' "http://127.0.0.1:${VANGUARD_UI_PORT:-8000}/docs"
```

`VANGUARD_AUTH_BYPASS=1` は**本番禁止**である（開発のみ）。正本は `.env.example` §内部認証。

OAuth 関連（Phase 5 以降）:

| 項目               | 環境変数                                   | 本番要件                                |
| ------------------ | ------------------------------------------ | --------------------------------------- |
| Google OAuth       | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google Console に本番 redirect URI 登録 |
| Auth.js セッション | `AUTH_SECRET`, `AUTH_URL`                  | `AUTH_URL=https://keiba-lab.com`        |
| bootstrap admin    | `VANGUARD_BOOTSTRAP_ADMIN_EMAIL`           | 初回 deploy 時 admin 0 名なら seed      |

切替手順・ロールバック・本番 smoke は **§5.9** を参照する。

#### 5.0.0.4 週次（学習 t6）と本番 UI（実行 τ）の二系統

**正本**: [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md) §2.1・§7.1。合議（2026-05-31）: 本番は **観測統一（C）→ 市場レイヤ τ 明示（D）** を採用。週次 P0・バックテストの **t6 / `odds_t30` 正本は当面維持**する。

| 系統                   | オッズ正本                                               | 用途                                                                              |
| ---------------------- | -------------------------------------------------------- | --------------------------------------------------------------------------------- |
| **週次・バックテスト** | `odds_anomaly.snapshots.t6` / `odds_t30`                 | P0、`continue`、採用 TOML、Stage1 学習データ                                      |
| **本番 UI 予測**       | 実行時の pre-race 観測（実 τ・`applied_minutes_before`） | オペ画面・EV・購入・`entry_snapshot`（C 完了後は内部 `OddsObservation` で一本化） |

**運用ルール**:

1. **P0 を止めない** — C/D の本番配線と週次パイプラインは並走する。新週 P0 は従来どおり t6 前提で実行する。
2. **乖離は既知の残差** — 本番で 15 分前に予測した run と、週次 walk-forward の t6 行は **同一 BET を再現しない**（合議: ロジカル一貫性優先）。`analysis:audit-prediction-source-divergence` および週次メモに τ 差を記録する。
3. **D 本番化** — 段階 2–3 は **2026-06-01 完了**（開発ホスト）。ゲート: `runtime-profile-replay`（w19–w21）・分単位集計（[`otp_d3_tau_phase_d_20260601.md`](../analysis/evidence/otp_d3_tau_phase_d_20260601.md)）。**既知の残差（§7.1）** は同証跡および [`weekly_memo_otp_d3_known_residuals_20260601.md`](../../artifacts/monitoring/mvp_weekly/weekly_memo_otp_d3_known_residuals_20260601.md) を週次メモに追記する。
4. **表示の正本** — 履歴再現は `entry_snapshot` + `applied_minutes_before`（`api-and-data-contract.md` §4.7.1–4.7.2）。`computed_minutes_before` は「いつ押したか」の補助であり、参照オッズの τ ではない。
5. **P0 / Doctrine データ待ち** — `uv run task analysis:probe-doctrine-forward-weeks` → `artifacts/monitoring/doctrine_layer_a/forward_week_probe_latest.json`。**2026-09-25 現在**: P0-A は **2026w38 まで完走** · 次 **2026w39**（週末データ待ち）。

#### 5.0.0.4.1 OTP-D3 デプロイチェック（2026-06-01）

| 手順                            | 開発ホスト                          | 別ホスト本番                                                                                |
| ------------------------------- | ----------------------------------- | ------------------------------------------------------------------------------------------- |
| `meta_model.joblib` 等 `meta_*` | `artifacts/models/` 配置済          | §5.1.3 に従い同期                                                                           |
| API キャッシュ破棄              | `docker compose restart api` 実施済 | 同左                                                                                        |
| Meta live smoke                 | `_load_engine()` OK・65 特徴        | 予測 1 件で `strategy_summary` 確認推奨                                                     |
| 週次 P0                         | **2026w30 完走**（2026-07-29）      | [`results-history.md`](../history/results-history.md) §6.53 · 次は **2026w31**（DB 到達後） |

詳細: [`otp_ops_recommended_sequence_20260601.md`](../analysis/evidence/otp_ops_recommended_sequence_20260601.md)。

#### 5.0.0.4.2 OTP-E 軌道特徴 R&D（2026-06-01）

**正本**: [`odds-time-pipeline-design.md`](../spec/odds-time-pipeline-design.md) §5.3・§7.2。**本番配線は No-Go**（Sprint 3 まで完了）。

| 用途                | コマンド                                                                                  |
| ------------------- | ----------------------------------------------------------------------------------------- |
| 単レースプローブ    | `uv run task analysis:otp-e-trajectory-probe -- <race_id> [--tau-minutes 29]`             |
| w19–21 IC バッチ    | `uv run task analysis:otp-e-trajectory-ic-w19-w21`                                        |
| Sprint 3 一括       | `uv run task analysis:otp-e-trajectory-sprint3`（holdout 無し: `--regenerate-join`）      |
| τ replay（Post-D3） | `uv run task analysis:runtime-profile-replay`（成果物は `execution-backlog.md` 証跡索引） |

証跡: Sprint 1–3 は `docs/analysis/evidence/otp_e_trajectory_sprint{1,2_ic_w19_w21,3_w19_w21}_20260601.md`。機械可読 JSON は `artifacts/monitoring/otp_e/trajectory_sprint{2_ic_w19_w21,3_w19_w21}.json`。

### 5.0.1 全スタック再学習チェックリスト（R0〜R5・P4-3 / T3-1）

**正本**: 本節。中長期トラックの背景・タスク ID は `docs/spec/future-work-track.md` §5 を参照する。

モデルや `test_end` を更新するとき、**漏れと手戻り**を減らすための順序である。**週次のみ更新**する場合は R4 からでよい。R1〜R3 で Stage1 / メタ CSV を変えたあと、週次・デプロイまで一気に繋げる。

#### 5.0.1.1 フロー（Mermaid）

```mermaid
flowchart TD
  R0[R0 前提固定] --> R1[R1 Stage1]
  R1 --> R2[R2 build_meta_dataset]
  R2 --> R3[R3 meta_model_runner]
  R3 --> R4[R4 run_weekly_pipeline]
  R4 --> R5[R5 デプロイ・キャッシュ破棄]
```

#### 5.0.1.2 段別チェックリスト

| 段     | 内容                                                                                                                                                        | 主成果物                                                   | リーク・整合注意                                                                                                                                                                                 |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **R0** | 前提: §3.1.1.1 の **4 TOML** で `[period].test_end` を同一日付（対象 `week-label` の週末日以上）に固定。`predictions.csv` キー・確定オッズ CSV の版を揃える | 採用 TOML 4 本・`full_confirmed_odds_p0a_*.csv`            | `grep test_end` で 4 ファイル一致を確認してから R1。`export-confirmed-odds-for-predictions --strict`（`execution-backlog.md` P0-A と整合）。**環境変数 `TEST_END` のみの更新は R0 を満たさない** |
| **R1** | Stage1: `uv run python -m vanguard.analysis.profitability_runner --config <採用TOML>`（Walk-Forward・TE は fold 内のみ）                                    | Run 内 `predictions.csv`、`artifacts/models` の `stage1_*` | オッズスナップショットは TOML 正本（例: t6）。B-1/B-2 の違いは `strategy-and-roadmap.md` トラック B・§5.1.4                                                                                      |
| **R2** | メタ入力: `build_meta_dataset`（R1 の `predictions.csv`・同一 `ModelConfig` 相当・`--confirmed-odds-source`）                                               | メタ CSV、`confirmed_missing=0`                            | R1 の `predictions` と**同一キー集合**                                                                                                                                                           |
| **R3** | メタ学習: `uv run task analysis:meta-model-run -- --config <meta TOML>`（必要なら optimizer）                                                               | `run_meta.json`、`predictions_meta.csv`                    | `[data] input_path` が R2 出力と一致                                                                                                                                                             |
| **R4** | 週次: `uv run task analysis:run-weekly-pipeline -- …`（**内訳**: meta-model-run → **deploy 再スコア** → filter → 補正 → portfolio 監査 · §5.2.2）           | `mvp_weekly/<week>.json` 等                                | primary / shadow の `run-config-path` を明示。**週次 sim の Stage1 は deploy 優先**（`VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1`）                                                                      |
| **R5** | デプロイ: `VANGUARD_MODELS_DIR` へ `stage1_*` および **`meta_*`** 同期・**API 再起動**またはキャッシュ破棄                                                  | 稼働確認（§5.1.3 項 5）                                    | コンテナは `docker compose restart api`                                                                                                                                                          |

**注（Decision 監査用 CSV）**: メタ鎖 (R2) と**独立**に、R1 の `predictions.csv` から Decision v0 行列を `scripts/build_decision_dataset.py`（任意で `--join-odds-snapshot`）へ渡せる。列仕様・発走前分の監査列は `src/vanguard/analysis/decision_contract.py`（`minutes_before_snapshot` はスナップ採用行のみ値、未結合・`predictions.odds` フォールバック行は NaN）。学習スタブ `analysis:train-decision-stub` は既定で `race_id` 単位ホールドアウト（`--split-mode stratified_row` で行層化に切替）。背景は `docs/spec/layer1-decision-layer-spec.md` §2–§3 と `docs/analysis/evidence/layer1_decision_data_contract_outline_20260423.md`。

**P4-4 段階 2（固定 3 組）**: **`min_bets=150` を維持**し Stage1 ゲートを再現するときの TOML 正本は **`configs/backtest/p44_stage2_high_n_cell/`** とする（`methodology-and-metrics.md` §5.3.2・§5.3.4、証跡 [`p44_stage2_baseline_portfolio_20260411.md`](../analysis/evidence/p44_stage2_baseline_portfolio_20260411.md)）。

#### 5.0.1.3 単一ラッパー `analysis:retrain-stack` の要否（T3-2・決定）

**当面追加しない。** 理由は次のとおりである。

1. **失敗時の再開単位が段ごと**であり、途中まで成功した R のみ再実行する運用が多い。単一スクリプトに隠すとログと正本パスの追跡が逆に難しくなる。
2. R1 は**長時間・DB 負荷**が大きく、R2/R3 と**引数セットが異なる**（`--skip-r1` 等を足すと CLI が肥大化しやすい）。
3. 既存の **`uv run task`** エントリ（`meta-model-run`・`run-weekly-pipeline` 等）と **`execution-backlog.md` P0-B.1**（当週パラメータ）および **`operations-guide.md` §3.1.1**（手順正本）で十分手がかりがある。

**将来**ラッパーを設ける場合の**引数設計案**（実装は未着手）:

| 案の引数                            | 用途                                                                                |
| ----------------------------------- | ----------------------------------------------------------------------------------- |
| `--config-stage1` / `--config-meta` | 各段の TOML 正本                                                                    |
| `--predictions-path`                | R2 の明示入力（省略時は R1 出力を対話または規約パスで解決）                         |
| `--skip-r1` … `--skip-r5`           | 再開用。指定段**のみ**実行し、前段の成果物パスをログ先頭に出す（T3-3 と併せて設計） |
| `--dry-run`                         | 実行せずコマンド列のみ表示                                                          |

#### 5.0.1.4 成果物トレースと版管理（T3-4）

**目的**: `run_meta.json`・Git・採用 TOML・Run ディレクトリを、ログとファイルの両方から 1 本の線で辿れるようにする。

1. **ログ（T3-3 と併用）**: 再学習の各段で、起動直後に structlog で **`phase`（R1/R2/R3/R4）** と **絶対パス**を出す。
   - **R1**: `profitability_runner` の `run()` — `config_path`, `output_root`, `run_dir`, `predictions.csv`
   - **R2**: `build_meta_dataset` の `main()` — `predictions_path`, `output_path`, `config_path`, `confirmed_odds_source`
   - **R3**: `meta_model_runner` の `run()` — `config_path`, `output_root`, `meta_input_csv`, `run_dir`, `predictions_meta.csv`, `run_meta.json`
   - **R4**: `run_weekly_pipeline.py` の `main()` — `week_label`, `run_config_path`, `shadow_config_paths`, `confirmed_odds_source`（または `db_fetch`）, `portfolio_config_path`
2. **Run ディレクトリ規約**: Stage1 は `artifacts/backtest/<run.name>/<YYYYmmdd-HHMMSS>/`、メタは `artifacts/meta_model/<run.name>/<YYYYmmdd-HHMMSS>/` を既定とする（実際の親は TOML の `output_root` または CLI で上書きされうる。**ログの `run_dir` を正**とする）。
3. **`run_meta.json`**: メタ Run 直下に保存する。`data_version` 等のメタデータは既存スキーマに従い、**採用したメタ TOML のパス**は運用メモまたはコミットメッセージに残す（必要なら Run ディレクトリ隣に `config_snapshot.toml` を手動コピーする運用でもよい）。
4. **Git**: 成果物そのものは `.gitignore` 対象が多い。**再現に必要な最小**として、採用 **TOML のパス**と **実行日時**と **Run ディレクトリ**（ログ行）を `execution-backlog.md` または `docs/analysis/evidence/` の 1 枚に記録する。

**T3-3（冪等性・ログ規約）** は上記 R1〜R4 の **先頭ログ**に反映済みである。途中失敗時はログ先頭のパスから入力を特定し、`--skip-*` や段別再実行で再開する（将来 `analysis:retrain-stack` を設ける場合も同じキーを継承する）。

### 5.1 モデルアーティファクト管理

- `VANGUARD_MODELS_DIR` を正しく設定すること（既定は `artifacts/models`。Docker ではホストの `artifacts` をボリュームマウントし、API コンテナの参照先と実ファイルを一致させる）
- モデル更新時は UI/API の同時監査を実施すること
- ファイル一覧・実装挙動の正本は `docs/spec/system-design.md` §9.3 とする

#### 5.1.1 `VANGUARD_MODELS_DIR` に置くファイル一覧（運用チェック用）

第1段（馬単位 ML、`inference_engine`）:

| ファイル                                   | 備考                                                                                                                                          |
| ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `stage1_model.joblib`                      | 無いとリアルタイム ML は動かない                                                                                                              |
| `stage1_feature_columns.json`              | 学習時と同一の特徴量列名リスト（空だと推論が破綻しやすい）                                                                                    |
| `stage1_calibrator.joblib`                 | 無い／`none` なら未校正の `pred_proba` を使用                                                                                                 |
| `stage1_calibrator_eval_lomo_platt.joblib` | 任意。**`VANGUARD_STAGE1_CALIBRATION_LAYER=shadow_dual`** 時は必須（無いと wf_default にフォールバック）                                      |
| `stage1_te_maps.joblib`                    | 無いと TE 特徴は全体平均埋めに近い挙動                                                                                                        |
| `stage1_ranker.joblib`                     | 任意。`stage1_ranking_aux.json` と **両方**あるときのみ補助ブレンド有効                                                                       |
| `stage1_ranking_aux.json`                  | 同上                                                                                                                                          |
| `stage1_tree_ensemble.json`                | 任意。**`ranking_aux` オフ**かつ学習が **ツリー blend** のとき `save_model_artifacts` が出力（`schema_version`・`w_lgb` / `w_cat` / `w_xgb`） |
| `stage1_catboost_model.joblib`             | 任意。上記 JSON で `w_cat>0` のとき必須（無いと推論は警告のうえ LGBM のみ）                                                                   |
| `stage1_xgboost_model.joblib`              | 任意。上記 JSON で `w_xgb>0` のとき必須（同上）                                                                                               |

第2段 Meta live（`meta_inference_engine`・R3 完了時に `persist_meta_deployment_artifacts` が出力）:

| ファイル                        | 備考                                            |
| ------------------------------- | ----------------------------------------------- |
| `meta_model.joblib`             | 無いと Meta live はスキップされ Stage1 のみ使用 |
| `meta_feature_columns.json`     | 学習時特徴量列名リスト（必須）                  |
| `meta_feature_fill_values.json` | 欠損列の補完値（必須）                          |
| `meta_deployment_meta.json`     | run 名・schema 版（監査用）                     |
| `meta_embedding_pca.joblib`     | 任意。テキスト embedding PCA 有効時             |

券種校正（複勝型券種の確率・オッズ近似、`load_calibrators`）:

| ファイル                          | 備考                                                                   |
| --------------------------------- | ---------------------------------------------------------------------- |
| `show_prob_calibrator.joblib`     | **無いと券種校正バンドル全体がロードされない**（フォールバック式のみ） |
| `quinella_prob_calibrator.joblib` | 任意                                                                   |
| `exacta_prob_calibrator.joblib`   | 任意                                                                   |
| `trio_prob_calibrator.joblib`     | 任意                                                                   |
| `trifecta_prob_calibrator.joblib` | 任意                                                                   |
| `show_odds_calibrator.joblib`     | 任意                                                                   |
| `quinella_odds_calibrator.joblib` | 任意                                                                   |
| `exacta_odds_calibrator.joblib`   | 任意                                                                   |
| `trio_odds_calibrator.joblib`     | 任意                                                                   |
| `trifecta_odds_calibrator.joblib` | 任意                                                                   |
| `wide_cooccurrence.json`          | 任意（校正がロードされた場合のみ意味を持つ。無いときは既定係数）       |

なお `*.joblib` は `.gitignore` 対象であり、リポジトリclone 直後には存在しない。デプロイ時は別途成果物を配置すること。

#### 5.1.2 更新の必要性

- **第1段 `stage1_*`**: 時系列データの分布変化に伴い、精度が劣化しうる。採用ゲート（ROI 代理指標・DD・件数等）と週次監査に基づき、再学習・差し替えのタイミングを判断する
- **券種校正・`wide_cooccurrence.json`**: オッズ帯や共起構造のずれに追随するなら、同様に再フィットの対象になりうる。無い場合でも API はフォールバックで応答するが、`portfolio_simulator` やパイプライン由来結果との整合は弱まる

#### 5.1.3 更新手順（標準）

1. **第1段の再生成**: 採用している backtest 設定で `profitability_runner` を完走し、`artifacts/models` に `stage1_*` を書き出す。設定ファイル先頭のコメント例:  
   `uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/<採用TOML>.toml`  
   本番同等の ranking 補助ブレンドを再現する場合は `docs/guide/strategy-and-roadmap.md` のトラック B（B-1/B-2）および `docs/analysis/evidence/archive/phase-d-alignment.md` を参照する
2. **券種校正の更新**: 週次パイプライン（`uv run task analysis:run-weekly-pipeline`）等で校正を再学習し、`artifacts/models` へ出力する運用とする（詳細はパイプライン実装および既存の週次手順に従う）
3. **デプロイ先への反映**: コンテナが参照する `VANGUARD_MODELS_DIR` に、上記成果物をコピーまたはマウントで同期する
4. **キャッシュの破棄**: API プロセスは `inference_engine` が Stage1 モデルと校正をメモリキャッシュする。**Meta live** は `meta_inference_engine.invalidate_cache()` も同様である。**ファイル差し替えのみでは古い重みが残りうる**。いずれかを実施する
   - API コンテナを再起動する（例: `docker compose restart api`）
   - もしくは `inference_engine.invalidate_cache()` および `meta_inference_engine.invalidate_cache()` を呼ぶ
5. **監査**: 予測 1 件以上で `strategy_summary.strategy_name` が意図どおり `portfolio_opt_realtime` になり得ること、パイプライン CSV との大きな乖離が無いことを確認する（§5.2・§7.5）

#### 5.1.4 B-1（近似）から B-2（本番同等）への移行手順（T67・A0）

**目的**: `unified_opt_best_t67_fsd21_stage1_export.toml`（**ranking 補助オフ**）で `artifacts/models` を更新している状態（トラック **B-1**）から、採用正本 `unified_opt_best_t67_fsd21.toml`（**`ranking_aux_mode=blend`**）と**同じ第1段**を API が使う状態（**B-2**）へ移す。**第2段（メタ）まで数値的に揃える**場合は手順 2 まで必須とする。

| 順  | 作業                                         | コマンド・確認                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| --- | -------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Stage1 本番同等の完走**                    | `uv run python -m vanguard.analysis.profitability_runner --config configs/backtest/unified_opt_best_t67_fsd21.toml`                                                                                                                                                                                                                                                                                                                                                                      |
| 1a  | **成果物確認**                               | 完走後、`artifacts/models/` に **`stage1_model.joblib`**・**`stage1_calibrator.joblib`**・**`stage1_te_maps.joblib`**・**`stage1_feature_columns.json`** に加え、**`stage1_ranker.joblib`** と **`stage1_ranking_aux.json`** が**両方**存在すること（`inference_engine` は両方あるときのみ補助ブレンドを有効化する）。Run 内の **`…/<タイムスタンプ>/predictions.csv` パス**をメモする。                                                                                                 |
| 2   | **（推奨）メタ入力と第2段を第1段に合わせる** | 手順 1 の `predictions.csv` を入力に **`build_meta_dataset`**（`strategy-and-roadmap.md` トラック A-2 の例: `--config unified_opt_best_t67_fsd21.toml`・確定オッズ `--confirmed-odds-source` 等）。続けて **`uv run python -m vanguard.analysis.meta_model_runner --config <主レーン meta TOML>`**（例: `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`）。**省略すると** API 第1段は B-2 だが**メタは旧 `predictions` 由来のまま**となり、第1段と第2段の前提が再びずれる。 |
| 3   | **キャッシュ破棄**                           | `docker compose restart api`（本リポジトリの `docker-compose.yml`）または `inference_engine.invalidate_cache()`（§5.1.3 項 4）                                                                                                                                                                                                                                                                                                                                                           |
| 4   | **監査**                                     | §5.1.3 項 5（予測 1 件）。任意: API ログで補助ブレンド有効化の有無を確認する。                                                                                                                                                                                                                                                                                                                                                                                                           |
| 5   | **証跡**                                     | `docs/analysis/evidence/` に 1 枚、または `docs/history/results-history.md` に日付・Run パス・「B-2 移行」を 1 行記録する。                                                                                                                                                                                                                                                                                                                                                              |

**早く終わらせるコツ**:

- 手順 1 のみ実行すれば **API の第1段は最短で B-2**になるが、**手順 2 を飛ばすとメタ・週次パイプラインとの前提が旧 B-1 / 旧 `predictions` のまま**残る。整合まで一気に行うなら **同一セッションで 1→2→3** と続ける。
- 手順 1 は DB 負荷と Walk-Forward のため**長時間**になりうる。実行前に `period.test_end` と確定オッズ正本が現行運用と一致していることを確認する（`execution-backlog.md` P0-A）。

**参照**: `strategy-and-roadmap.md` トラック B（B-1 / B-2）、§5.4.2、§5.4.3。

**R0〜R5 全体**: **§5.0** を参照する（P4-3 / T3-1 で `operations-guide.md` に昇格済み）。単一 `analysis:retrain-stack` は**当面追加しない**（§5.0.3）。

#### 5.1.3.1 CAL-LIVE-1 shadow_dual 有効化（2026-07-09 合議）

**目的**: 本番 ML 出力は WF Isotonic のまま、**eval_lomo_platt** 候補スコアを shadow 記録する（採用券ロジックは変更しない）。

| 順  | 作業                                                      | コマンド・確認                                                               |
| --- | --------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 1   | eval_lomo 成果物を `artifacts/models/` に配置             | `stage1_calibrator_eval_lomo_platt.joblib`（materialize 済みなら sync のみ） |
| 2   | `.env` に `VANGUARD_STAGE1_CALIBRATION_LAYER=shadow_dual` | `.env.example` §Stage1 校正レイヤ 参照                                       |
| 3   | 投入前検証                                                | `uv run task app:verify-cal-live-1-shadow-dual -- --require-shadow-dual`     |
| 4   | API 再起動（キャッシュ破棄）                              | `docker compose restart api`                                                 |
| 5   | ログ確認                                                  | `推論エンジンをロード` の `calibration_layer=shadow_dual`                    |

**ロールバック**: `VANGUARD_STAGE1_CALIBRATION_LAYER=wf_default` またはキー削除 → 手順 4 再実行。

**禁止**: 本番 TOML の自動差替。`eval_lomo_platt` 本番切替は **Q-CAL-LIVE-2b 可決済**（[activation](../analysis/evidence/stage1_live_calibration_eval_lomo_prod_activation_20260730.md) · [設計](../analysis/evidence/f3_a4_ticket_rebuild_prod_path_design_20260730.md)）。閾値のみ緩和は否決維持。

#### 5.1.3.2 CAL-LIVE eval_lomo 本番切替（2026-07-30 合議可決）

**目的**: active 校正を `eval_lomo_platt` にし、買い目も同じ勝率から再計算する。

| 順  | 作業             | 確認                                                                   |
| --- | ---------------- | ---------------------------------------------------------------------- |
| 1   | eval_lomo 成果物 | `stage1_calibrator_eval_lomo_platt.joblib`                             |
| 2   | `.env`           | `VANGUARD_STAGE1_CALIBRATION_LAYER=eval_lomo_platt`                    |
| 3   | 投入前検証       | `uv run task app:verify-cal-live-1-shadow-dual`（engine が eval_lomo） |
| 4   | API 再起動       | `docker compose restart api`（開発ホスト / **NAS 本番それぞれ**）      |
| 5   | ログ             | `calibration_layer=eval_lomo_platt`                                    |

**ロールバック**: `wf_default` または `shadow_dual` → 手順 4。TOML は触らない。

正本: [`stage1_live_calibration_eval_lomo_prod_activation_20260730.md`](../analysis/evidence/stage1_live_calibration_eval_lomo_prod_activation_20260730.md)  
1 開催観察: [`eval_lomo_prod_one_meet_observation_20260816.md`](../analysis/evidence/eval_lomo_prod_one_meet_observation_20260816.md)（2026-08-16 · ロールバックなし）

### 5.2 予測品質の監査

> **過渡期タブー記録（2026-05-25 追記）**: `single_race_opt` は `docs/history/plans/doctrine-integration/doctrine-integration-plan.md` v2.3（P17 Stage 4 リリース）で **廃止**が確定した。§5.2.0 を起こし、Plan §5.17.0 で整理した過渡期タブー 4 件と本期間中の採用ゲート評価補正方針を記録する。`single_race_opt_monitoring` 関連の監査値（本節 1〜2 番）はリリース完了まで運用するが、Plan §5.17 ロードマップに従って段階的に新統計に置き換える。

#### 5.2.0 `single_race_opt_monitoring` 過渡期タブー記録（P17 Stage 0a〜Stage 4）

`single_race_opt_monitoring` は v2.3 改訂以降 **過渡期のみ**運用する。新統計（PRO mode）の起点設定までの間、本節の補正方針に従って採用ゲート評価を行う。

##### 5.2.0.1 過渡期タブー 4 件（Plan §5.17.0 の要約）

| #   | タブー                                                                                                                                | 該当箇所                                                                        | 解消時点                                                                                                     |
| --- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| T-1 | **統計の混入**: `single_race_opt_monitoring` は `artifacts/monitoring/mvp_weekly/<week>.json` の ROI / DD / n_bets 集計に混入し続ける | `src/vanguard/services/prediction_service.py`・`scripts/run_weekly_pipeline.py` | P17 Stage 4 リリース時点で `artifacts/legacy_single_race/<yyyymmdd>/` にスナップショット保存（読み取り専用） |
| T-2 | **器の分離なし**: 本格モード（`long_horizon`）と単レース運用が同一の予算・MILP・採用ゲートに統合されている                            | `PortfolioParams.single_race_*`・MILP 制約                                      | P17 Stage 2 で PRO / PLAY 2 vessel に再構成                                                                  |
| T-3 | **モード宣言なし**: API リクエスト時点でユーザが「本気か遊びか」を意図表明する仕組みがない                                            | `POST /api/races/{race_id}/predict` の `mode` パラメータ                        | P17 Stage 2 でセッション意図宣言 UI / API を導入                                                             |
| T-4 | **数値開示の越境**: `realtime_ml_diagnostics` 等で内部数値が UI に漏れる経路が残る                                                    | `docs/spec/api-and-data-contract.md` §5.6                                       | P17 Stage 2 で Operator UX Doctrine v3.0 に統合                                                              |

##### 5.2.0.2 採用ゲート評価への補正方針（Gate 1〜3 適用）

`docs/guide/execution-backlog.md` の T2-8 系採用ゲート / `mvp_weekly` 採用判定で `single_race_opt_monitoring` が混入している週については、以下の補正方針を適用する。

1. **混入の事実を必ず証跡に明示**する。`docs/analysis/evidence/` に該当週の評価メモを書く際、「`single_race_opt_monitoring` 混入週」と冒頭に記録する。
2. **`n_bets` 過小化検出**: `validate-single-race-shadow-guardrails` の `--min-n-bets-ratio` を **`0.5` 据え置き**（§5.2.1 既定）とし、shadow guardrail 違反を無視しない。ただし、shadow が落ちた週でも `single_race_opt_monitoring` 起因か否かを `selector_mode` で峻別する。
3. **採用ゲート PASS 判定**: 採用ゲートの主指標（ROI / DD / 採用率）は **`long_horizon` 単独**で評価する。`single_race_opt` 混入分は判定対象外として明示記録する。PASS 判定文書（`docs/analysis/evidence/<gate>_adoption_<date>.md`）に「`single_race_opt` 混入分を除外した値」を明記する。
4. **Stage 4 リリース時点での統計リセット**: P17 Stage 4 リリース直後に新統計が立ち上がるため、リセット前の `mvp_weekly` 系成果物は `artifacts/legacy_single_race/<yyyymmdd>/` にスナップショット保存し、forward 観察は **新 PRO mode 起点**でゼロから再開する（Plan §5.17.6.3 統計連続性方針）。
5. **採用ゲート再評価**: P17 Stage 5 観察以降、`n_bets >= 150` を満たした時点で改めて新統計の採用ゲート判定を行う。Stage 5 観察 1 週では足りない場合、次クォーター四半期合議に持ち越す（README 「アーカイブ条件」参照）。

##### 5.2.0.3 P17 Stage 4 以降の Web UI 運用

**2026-05-27 確定**（[運用方針証跡](../analysis/evidence/doctrine_integration_P17_legacy_ui_ops_policy_20260527.md)）。

1. **本番の入口は `/` 根**（`/races` · `/race/[id]` 等）とする。旧 **`/pro/*`** ブックマークは 301 で追従する。旧 `/play/*` は `/` へ 301（2026-06-04）。
2. **旧 UI** は **`/legacy`**（必要時のみ・長期運用モード）。`single_race_opt` 系 REST は **410** — 単体最適化 UI は使わない。
3. **旧統計** は `artifacts/legacy_single_race/20260527/` を参照する（`mvp_weekly` の Stage 4 時点スナップショット）。
4. **レガシー UI のソース削除**は Stage 5 観察とアクセスログ確認後に別 PR で判断する（即時削除しない）。
5. 手動確認・削除 GO 条件は運用方針証跡 §4–§5 を正本とする。

##### 5.2.0.4 観察期間と参照先

- 過渡期: P17 Stage 0a 開始（2026-05-25）〜 Stage 4 リリース完了
- 観察開始: Stage 4 リリース直後（新 PRO mode 起点）
- 採用ゲート再評価: 新 PRO mode で `n_bets >= 150` 達成時点（Stage 5 観察 1 週で足りないため次クォーター持ち越し前提）
- 関連文書: `docs/history/plans/doctrine-integration/doctrine-integration-plan.md` §5.17・`docs/spec/webui-guide.md` §1.1

**監査チェックリスト**:

1. `long_horizon` と `single_race_opt` の監査値を分離記録すること
2. `single_race_opt_monitoring.selector_mode` を週次 JSON で確認すること（過渡期のみ・§5.2.0.2 補正方針に従う）
3. `dynamic_blend_monitoring` の選定可否と重みを監査すること

#### 5.2.2 予測ソース乖離監査（`audit-prediction-source-divergence`）

リアルタイム ML（＋ Meta live 可）とパイプライン CSV の **勝率ベクトル・Top 馬番** の一致度を週次またはモデル更新後に記録する。

##### deploy 再スコア（DL-C1 · R4 内 + P0 Step 6.5 監査）

**正本起票**: [`pipeline_stage1_deploy_rescore_entry_20260613.md`](../analysis/evidence/pipeline_stage1_deploy_rescore_entry_20260613.md) · 合議: [`pipeline_stage1_deploy_gate_council_minutes_20260613.md`](../analysis/evidence/pipeline_stage1_deploy_gate_council_minutes_20260613.md)

**実行順（primary）**:

1. **`run-weekly-pipeline` 内** — `meta-model-run` 直後、週次 filter **前**に `predictions_meta_deploy.csv`（列 `pred_proba_deploy`）を生成する。`filter-weekly-predictions` は sibling deploy をマージし、`VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1` 時 **`pred_proba` を deploy 優先で上書き**する。
2. **P0 ラッパー Step 6.5（R4 後）** — 乖離監査（OOF + deploy 基準）。`dlc1_run_post_meta_steps` / `dlc1_run_divergence_audit_only`。**再スコアは `--resume` で冪等**（R4 内ですでに実行済み）。

本番推論と同一の `inference_engine.predict_race` を一括呼び出す。**Meta 学習・R2 `build_meta_dataset` は OOF 列のまま**（deploy 列は投入しない）。

```bash
# 単体（手動・再開）
uv run task analysis:rescore-predictions-meta-deploy -- \
  --input artifacts/meta_model/<run>/<ts>/predictions_meta.csv \
  --output artifacts/meta_model/<run>/<ts>/predictions_meta_deploy.csv \
  --resume

# P0 全鎖（R4 内 deploy + Step 6.5 監査）
bash scripts/ops/p0a_w21_full_chain.sh   # SKIP_DLC1=1 で DL-C1 省略
bash scripts/ops/p0a_l1_w23_when_ready.sh
# 検証用スパイク（100 レース）
uv run task ops:dlc1-deploy-spike-100
```

| 環境変数                             | 意味                                                                              |
| ------------------------------------ | --------------------------------------------------------------------------------- |
| `SKIP_DLC1=1`                        | P0 ラッパーで deploy 再スコア/監査をスキップ                                      |
| `DLC1_RESCORE_MAX_RACES`             | 再スコア上限（未設定=全 `race_id` · スパイク時は `100` 等）                       |
| `DLC1_AUDIT_MAX_RACES`               | 監査上限（既定 **100**）                                                          |
| `VANGUARD_PIPELINE_USE_DEPLOY_PROBA` | `1`（既定）で API パイプライン候補に deploy 列を使用。`0` で OOF に戻す           |
| `VANGUARD_WEEKLY_USE_DEPLOY_PROBA`   | `1`（既定）で週次 sim / live gate の Stage1 に deploy 列を使用。`0` で OOF に戻す |

##### 乖離監査 CLI

**deploy 基準**（Phase 4 閾値 · 推奨）:

```bash
uv run task analysis:audit-prediction-source-divergence -- \
  --predictions-meta-path artifacts/meta_model/<run>/<ts>/predictions_meta_deploy.csv \
  --max-races 100 \
  --stage1-source deploy \
  --warn-l1 0.05 \
  --warn-top-match-rate 0.90 \
  --output-path artifacts/monitoring/prediction_source_divergence_<week>_<date>_deploy.json
```

**OOF 基準**（版ずれ検知 · 従来）:

```bash
uv run task analysis:audit-prediction-source-divergence -- \
  --predictions-meta-path artifacts/meta_model/<run>/<ts>/predictions_meta.csv \
  --max-races 100 \
  --stage1-source oof \
  --output-path artifacts/monitoring/prediction_source_divergence_<week>_<date>_oof.json
```

| 指標                    | deploy 警告（Phase 4） | OOF 警告（従来） | 意味                               |
| ----------------------- | ---------------------- | ---------------- | ---------------------------------- |
| `mean_l1_win_prob`      | > **0.05**             | > 0.15           | レース内勝率ベクトルの L1 距離平均 |
| `top_horse_match_rate`  | < **0.90**             | < 0.70           | 最高勝率馬番の一致率               |
| `realtime_failure_rate` | > 0.10                 | > 0.10           | リアルタイム推論失敗率             |

deploy 警告超過時は特徴量 parity（DL-m4）または `predict_race` 失敗 race を確認する。OOF 警告は §5.0.0.2 に従い R1〜R3 再整合を検討する。成果物は `docs/analysis/evidence/` に 1 枚リンクする（例: [`pipeline_stage1_deploy_rescore_spike_100_20260613.md`](../analysis/evidence/pipeline_stage1_deploy_rescore_spike_100_20260613.md)）。

**既存週のバックフィル**（deploy 正本化 **前**に P0 済みの週 · cutover 週）:

```bash
# 既定: 2026w23 · L1 primary meta Run
uv run task ops:dlc1-refresh-weekly-stage1

# 週・Run を明示（L1 例）
WEEK_LABEL=2026w23 \
RUN_META_PATH=artifacts/meta_model/meta_model_layer1_pure_l1_1_i2_production_w23_20260602/20260608-152750/run_meta.json \
RUN_CONFIG_PATH=configs/backtest/meta_model_layer1_pure_l1_1_i2_production_w23_20260602.toml \
CONFIRMED_ODDS=artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w23_test_end_20260607.csv \
  uv run task ops:dlc1-refresh-weekly-stage1

# CLI 直叩き（ops ラッパーと同等）
uv run task analysis:run-weekly-pipeline -- \
  --week-label 2026w23 \
  --refresh-weekly-stage1-only \
  --run-meta-path artifacts/meta_model/.../run_meta.json \
  --run-config-path configs/backtest/meta_model_layer1_pure_l1_1_i2_production_w23_20260602.toml \
  --confirmed-odds-source artifacts/confirmed_odds/full_confirmed_odds_p0a_2026w23_test_end_20260607.csv \
  --count-for-cg1 \
  --skip-comparison-report
```

`mvp_weekly/<week>.json` · `progress.json` の **当該週エントリのみ** deploy 適用後の数値に更新される。**cutover 前後の週を直接比較しない**（`progress.json` 過去行は改変しない）。全 race 再スコアのため **時間がかかる**（`DLC1_RESCORE_MAX_RACES` で上限可 · 本番週は未設定推奨）。

**ロールバック**: NAS `.env` で `VANGUARD_WEEKLY_USE_DEPLOY_PROBA=0`（必要なら `VANGUARD_PIPELINE_USE_DEPLOY_PROBA=0`）→ API 再起動。週次成果物はバックフィル前の OOF 系のまま残る場合がある（再バックフィル不要 · フラグのみ戻す運用可）。

#### 5.2.1 Step5: `single_race_opt` shadow guardrail（`validate-single-race-shadow-guardrails`）

`long_horizon` 側への副作用（`n_bets`・`stop` 週・`no_bet_rate` 等）を、**同一 `week-label` の週次パイプライン**で得た primary / shadow の `progress` 同士で突き合わせる。

- **正本**: `docs/guide/execution-backlog.md` **P2-7.1（採用ライン）**、`docs/analysis/evidence/archive/next-actions.md` §P3-5 Step5-4 のコマンド例
- **CLI 既定**: `scripts/validate_single_race_shadow_guardrails.py` の **`--min-n-bets-ratio` は `0.5`**（P3-6 の運用下限と整合）。厳格な実験線は `0.8` 等を明示する
- **複数週**: `--min-weekly-n-bets-ratio 0.5 --max-low-n-bets-ratio-weeks 2` を付与する（週単位の過小化検出）
- **導入週（例: `milp`）**: `--require-dynamic-blend-monitoring`・`--dynamic-monitoring-from-week`・`--expected-selector-mode` をテンプレに従い付与する
- **ゲートとしてブロック**するときは **`--no-fail-on-check` を付けない**。累積 JSON の任意突合やオフライン記録のみのときは `--no-fail-on-check` で JSON を残す

### 5.3 分前バケット・オッズ帯補正

- runtime 補正プロファイルの適用有無を記録すること
- `runtime_minute_bucket` の偏り、`late_ratio`、`computed/applied` 乖離を確認すること

### 5.4 推論関連リソース一覧（API 全体）

`POST /api/races/{race_id}/predict` は **リアルタイム ML** と **パイプライン CSV** を環境変数に応じて試行する（`docs/spec/api-and-data-contract.md` §6.2）。本節は **両経路にまたがる成果物と設定** を一覧し、§5.1 とあわせて運用の正本とする。

#### 5.4.1 リソース一覧

| 区分               | 参照先                                                                                                                                                                                                                                                                                                                                                                                                       | 役割                                                                                                                                                                                                                                       |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 第1段・券種校正    | `VANGUARD_MODELS_DIR`（§5.1.1）                                                                                                                                                                                                                                                                                                                                                                              | リアルタイム ML の `stage1_*`・**Meta live** の `meta_*` と `load_calibrators` 用ファイル                                                                                                                                                  |
| パイプライン予測   | 既定: `VANGUARD_PIPELINE_PREDICTIONS_META_RUN_NAME`（主レーン `[run].name` と一致）配下の `predictions_meta.csv` の **mtime 最新**。同一 Run の **`predictions_meta_deploy.csv`**（列 `pred_proba_deploy`）は **R4 内** / `analysis:rescore-predictions-meta-deploy` / `ops:dlc1-refresh-weekly-stage1` で生成（P0 Step 6.5 は乖離監査のみ）。任意で `VANGUARD_PIPELINE_PREDICTIONS_PATH` によりファイル固定 | 第2段メタ由来のレース別予測（`portfolio_opt_pipeline`）。**API 候補**は `VANGUARD_PIPELINE_USE_DEPLOY_PROBA=1`（既定）時 deploy 列。**週次 sim / Gate** は `VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1`（既定）時 deploy 優先 + OOF フォールバック |
| 購入戦略パラメータ | `artifacts/portfolio_opt/best_portfolio_config.toml` または `VANGUARD_PORTFOLIO_CONFIG_PATH`                                                                                                                                                                                                                                                                                                                 | `PortfolioParams`（閾値・Kelly・券種別挙動等）。モデルと独立に更新されうるため、変更時は回帰確認すること                                                                                                                                   |

**Phase T U 本番昇格**: `uv run task analysis:run-phase-t-u-production-promotion --promote` は採用ゲート合格後のみ `best_portfolio_config.toml` を上書きする。gate 確認は evidence JSON の `checks.adoption_gate_pass` と `adoption_gate_late_window_summary.json` を参照する。
| 週次オプション | `run_weekly_pipeline` の引数（例: `--dynamic-blend-report-path`） | 動的ブレンド選定 JSON 等。利用時は当該週の成果物パスを記録すること |
| DB 接続・特徴量 | アプリ設定（`.env` / `BaseSettings`） | リアルタイム特徴量生成の前提 |

#### 5.4.2 現行採用 TOML（参照用）

主レーン・コマンド例を変えたときは **本表と §3 の例を同時に更新**すること。

| 用途                                              | パス（リポジトリ相対）                                                                                                                                                                                                                                                                                                                                                   |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Stage1（P4-4 **c02** 採用・本番推論バンドル）     | `configs/backtest/p44_stage2_high_n_cell/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003.toml`（証跡: `docs/analysis/evidence/p44_c02_adoption_section34_20260411.md` §E）                                                                                                                                                                      |
| 週次 primary（§3.2 の例）                         | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`（**`[data] input_path` は c02 メタ CSV**・同上 §E）                                                                                                                                                                                                                                        |
| 週次 shadow（§3.2・§3.6 の例）                    | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13.toml`（**2026-04-11** 再学習 Run 例: `artifacts/meta_model/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_stepe_w098_w13/20260411-123511/predictions_meta.csv`。手順: [`p44_c02_adoption_section34_20260411.md`](../analysis/evidence/p44_c02_adoption_section34_20260411.md) §H） |
| 第2段メタの主系ファイル名（期間素）               | `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1.toml`（`docs/spec/system-design.md` §9.2 と一致）                                                                                                                                                                                                                                                    |
| 第1段推論バンドル近似書き出し（ranking 補助オフ） | `configs/backtest/unified_opt_best_t67_fsd21_stage1_export.toml`（`docs/guide/strategy-and-roadmap.md` トラック B-1）                                                                                                                                                                                                                                                    |
| B-1 → B-2 移行（手順の正本）                      | **§5.1.4**                                                                                                                                                                                                                                                                                                                                                               |

第1段の本番同等ブレンドや CatBoost アンサンブルとの関係は `docs/guide/strategy-and-roadmap.md` トラック B と `docs/analysis/evidence/archive/phase-d-alignment.md` を参照すること。

#### 5.4.3 一式更新の必要性

- **第1段を差し替えた場合**: メタ入力（OOF・予測列）との整合が崩れうる。`build_meta_dataset` の再実行、メタ設定の `input_path` 確認、`analysis:meta-model-run` 等による第2段の再学習・`predictions_meta.csv` の更新を **セットで検討**すること（手順の要素は `docs/guide/strategy-and-roadmap.md` トラック A および `docs/guide/execution-backlog.md`）
- **第2段・CSV を更新した場合**: `VANGUARD_PIPELINE_PREDICTIONS_PATH` を固定しているならそのパス、自動解決なら `VANGUARD_PIPELINE_PREDICTIONS_META_RUN_NAME` 配下の最新 Run が意図どおりであることを確認すること
- **券種校正・ポートフォリオ TOML**: §5.1.2 に加え、戦略変更時は `best_portfolio_config.toml` を明示的に見直すこと
- **T2-8 L2a（券別収益ゲート・CI）**: `best_portfolio_config.toml`・予算プロファイル・P44 入力を変えて `portfolio_bets` を作り直したら、`docs/guide/execution-backlog.md` の **T2-8v2** 手順に従い証跡 [`p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md`](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) **§5.1.2** を更新し、`tests/fixtures/t2_8_l2a/p44_t2_8v2_l1l2_aligned_20260426_budget5k_portfolio_bets.csv.gz` を差し替えたうえで **`uv run task t2-8-l2a-gate-check-ci`** を通すこと（PR 時の回帰と合わせる）。**T2-8f 四週目安の中間確認**（P44 再実走なし）: **`uv run task t2-8-l2a-periodic-smoke`**（`execution-backlog.md` T2-8v2「次回再評価」）
- **MILP 券別円（任意）**: 生`w` 若しくは `max_bet_per_race`（予算プロファイル）を**変える前**に、券別 `type_cap = int(max_bet * w_b)` の目安を `uv run task t2-8-milp-type-caps` で確認する。**`0 < type_cap < 100` 円**の正の重み券は、MILP の 100 円単位のもと**当該券種のみ**では**正の採択**が**できない**（[`p42` §9.4.2](../analysis/evidence/p42_t2_8_v2_primary_bet_type_selection_l1_l2_20260426.md) 。合議外の**再現用**診断であり、CI ゲートを置き換えないこと）

#### 5.4.4 更新手順（参照の束ね）

1. §5.1.3（`VANGUARD_MODELS_DIR` の差し替えとキャッシュ破棄）
2. メタデータセット再構築（`build_meta_dataset`）→ 第2段実行（`uv run task analysis:meta-model-run -- --config <TOML>` 等。コマンド正本は `docs/guide/execution-backlog.md`）
3. 週次パイプライン（§3）で校正・監査 JSON を更新する運用
4. API 再起動または `invalidate_cache()`（§5.1.3）

### 5.5 race_type 5 分類の本番投入（Doctrine P6）

1. `race_type_filter_enabled=False` 既定のまま Shadow 4 週で SKIP 件数・採用ゲートを確認
2. 本番反映は Gate 2 合議後。`race_type_skip_set={"SKIP"}` で障害・地方を hard filter
3. 参戦/監視/除外の三段スコープは週次 `triage_breakdown` で監視（§5.6）
4. Layer1 は SKIP レースも学習データに含める（Tenet ii）

### 5.6 三段トリアージ・NO_BET 透明化（Doctrine P12）

週次 JSON に以下を必須とする（実装: P12 merge GO 済み・本番週次待ち）。

| ブロック           | 内容                                                            |
| ------------------ | --------------------------------------------------------------- |
| `no_bet_breakdown` | EV 不足 / MILP 不可 / decision_score 不足 / race_type SKIP 内訳 |
| `triage_breakdown` | 参戦圏・監視圏・除外圏レース数                                  |

NO_BET 比率が想定より高い場合は四半期合議（個人判断で閾値緩和禁止）。Shadow で「買っていたら」追跡可。

### 5.7 影響プレビュー UX 規律（Vol.VI §04 / P17）

**3 種ミューテーション**（パラメータ変更・入出金・一時調整）はすべて:

1. `POST /api/portfolio/mutation/preview` で必須 3 項目（1 レース上限変化・4 週 stake 再計算・採用ゲート関係）を表示
2. `preview_hash` 付き `POST /api/portfolio/mutation/commit` のみ許可（省略 commit は 422）
3. 一時調整は **期限必須**（永続化不可）

UI 正本: [`webui-guide.md`](../spec/webui-guide.md) §9.3–§9.5。API 正本: [`api-and-data-contract.md`](../spec/api-and-data-contract.md) §6.3。

### 5.8 思想ロールバック手順（Doctrine Plan §9）

**開始条件**（いずれか系統）: α=0.20 でも ROI 不改善・Zone Brier 劣化・SHAP 四半期逆転・8 週採用ゲート未達・DD 4 視点で 2 項目以上同時発火・P17 統計汚染（旧 PLAY 混入等 · 最重大）。

**5 ステップ**: (1) `docs/analysis/evidence/doctrine_rollback_<topic>_<yyyymmdd>.md` 起票 (2) 三者合議 (3) α 段階降下 (4) 思想素材改訂記録 (5) 4/8/12 週事後検証。

**撤回不可**: Tenet ii/iii 方針・Layer1 純粋・四段論法順序・比喩定数化禁止（Plan §9.3）。

### 5.9 マルチユーザー本番切替（Phase 5 — CF Access 廃止）

**正本**: [`multi-user-auto-predict-plan.md`](../history/plans/multi-user-auto-predict/multi-user-auto-predict-plan.md) Phase 5 / [`multi-user-auto-predict-design.md`](../history/plans/multi-user-auto-predict/multi-user-auto-predict-design.md) §10.4。

**目的**: Cloudflare Access を削除し、Google OAuth（Auth.js）に認証を一本化する。Tunnel（`cloudflared`）は維持する。

**ロール**: ログイン権限は **`admin` / `member` の 2 種類のみ**（[`system-design.md`](../spec/system-design.md) §7.4.1）。週次 CLI・開発作業は管理者が担う。

#### 5.9.1 切替前チェックリスト

| #   | 項目                                                 | 確認方法                                                                    |
| --- | ---------------------------------------------------- | --------------------------------------------------------------------------- |
| 1   | 全 active user が dev/staging で Google ログイン成功 | 各 user で `/` 到達                                                         |
| 2   | `VANGUARD_INTERNAL_AUTH_SECRET` 設定済               | §5.0.0.3                                                                    |
| 3   | OAuth 4 変数 + `AUTH_URL` 設定済                     | `grep GOOGLE_\|^AUTH_ .env`                                                 |
| 4   | Google Console redirect URI                          | `https://keiba-lab.com/api/auth/callback/google`                            |
| 5   | bootstrap admin 存在                                 | `users` で admin `active` ≥ 1                                               |
| 6   | 自動予測スケジューラ                                 | `VANGUARD_AUTO_PREDICT_ENABLED=1`、api ログに「自動予測スケジューラを開始」 |
| 7   | ローカル smoke                                       | `uv run task app:smoke-multi-user-cutover`                                  |

#### 5.9.2 切替手順（本番）

1. **NAS で compose 再デプロイ**（OAuth 環境変数を `.env` に反映済みであること）

   ```bash
   docker compose pull   # 必要時
   docker compose up -d --build api frontend
   ```

2. **NAS ローカル smoke**

   ```bash
   docker compose exec api uv run python scripts/smoke_multi_user_cutover.py --api-base http://127.0.0.1:8000
   ```

   （本番イメージに taskipy は含まれないため `python scripts/...` を正とする。）

3. **全 active user でブラウザ確認** — `https://keiba-lab.com` → Google ログイン → `/`（CF Access 画面が出ないこと）

4. **Cloudflare One → Access → Application 削除**（`keiba-lab.com` 向け Application）

5. **外部から再確認**
   - 未認証 `curl -s -o /dev/null -w '%{http_code}\n' https://keiba-lab.com/api/races/dates` → **401**（302 Access ログイン HTML ではない）
   - 未認証ブラウザで `/` → `/login` リダイレクト

6. **証跡記録** — [`multi_user_auto_predict_phase5_cutover_20260529.md`](../analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md) の Gate 5 チェックリストを更新

#### 5.9.3 Gate 5 受入（本番 GO）

**2026-06-08 判定: GO** — 認証・管理・予算・自動予測実走は PASS。[証跡](../analysis/evidence/multi_user_auto_predict_phase5_cutover_20260529.md) · [AUD-5 クローズ](../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md)

- [x] `https://keiba-lab.com` — Google ログインのみ（CF Access 画面なし）
- [x] 未認証 API → 401
- [x] active user 全員が `/` 到達
- [x] `/admin` が admin のみ（user CRUD 含む）
- [x] 自動予測: 稼働日に 1 レース以上 success、または t6 未到着 retry ログ確認 — **2026-06-08** [aud5 closure](../analysis/evidence/multi_user_auto_predict_aud5_closure_20260608.md)
- [x] `export_app_data.py --target auto-predict-runs` が CSV を出力可能（compose 内）

#### 5.9.4 ロールバック（OAuth 障害時）

**開始条件**: 全 active user が Google ログイン不可、または `/api/*` が 503 `AUTH_NOT_CONFIGURED` のまま復旧不能。

1. **Cloudflare One で Access Application を再有効化**（切替前のポリシーを復元）
2. **原因切り分け**: `GOOGLE_CLIENT_*` / `AUTH_SECRET` / `AUTH_URL` / `VANGUARD_INTERNAL_AUTH_SECRET` / Google Console redirect URI
3. **修正後に Access を再度削除**（§5.9.2 手順 3 から再実行）
4. **証跡**: `docs/analysis/evidence/multi_user_auto_predict_rollback_<yyyymmdd>.md` を起票

**注意**: ロールバック中は二重ログイン（Access + OAuth）が一時的に発生しうる。復旧後は Access を速やかに削除すること。

#### 5.9.5 自動予測・export（切替後運用）

| 操作                     | コマンド                                                              |
| ------------------------ | --------------------------------------------------------------------- |
| スモーク（API）          | `uv run task app:smoke-multi-user-cutover`                            |
| app-db 基盤検証          | `uv run task app:verify-app-db`（§5.10）                              |
| auto_predict 履歴 export | `uv run task app:export-auto-predict-runs`（ホストは `15433` URL 要） |
| api ログ確認             | `docker compose logs --tail=200 api \| grep -E '自動予測\|t6 オッズ'` |

### 5.10 app-db 基盤検証（Phase 0 Gate 0）

**正本**: [`multi-user-auto-predict-plan.md`](../history/plans/multi-user-auto-predict/multi-user-auto-predict-plan.md) Phase 0 / Gate 0。

**目的**: `vanguard_app`（compose `app-db`）の接続・マイグレーション・export・JVStable 分離を一括確認する。

#### 5.10.1 起動

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d app-db api --wait
```

api 起動時に `run_app_db_migrations()` と bootstrap seed が lifespan で実行される。

#### 5.10.2 検証コマンド

**WSL / ホスト**（`docker-compose.dev.yml` で `127.0.0.1:15433` 公開時）:

```bash
# .env の VANGUARD_APP_DB_PASSWORD を使用
VANGUARD_APP_DATABASE_URL="postgresql://${VANGUARD_APP_DB_USER:-vanguard_app}:${VANGUARD_APP_DB_PASSWORD}@127.0.0.1:15433/vanguard_app" \
  uv run task app:verify-app-db
```

**NAS / compose 内**:

```bash
docker compose exec api uv run python scripts/verify_app_db.py
```

#### 5.10.3 Gate 0 受入

**2026-05-29 判定: PASS** — [証跡](../analysis/evidence/multi_user_auto_predict_app_db_gate0_20260529.md)

- [x] `VANGUARD_APP_DATABASE_URL` が設定されている
- [x] Alembic head = `001_initial_schema`
- [x] 必須テーブル 5 件存在（`users` 等）
- [x] JVStable（`DB_*`）と host/dbname が一致しない
- [x] `export_users` / `export_auto_predict_runs` が成功

### 5.11 promoted L1 OOF バックアップ（再生成前必須）

**背景**: COMBO round 4↔5 乖離調査（2026-06-20）で **凍結 OOF 消失**が主因と判明した。`run_phase_t_t5_ext_a_feature_ablation.py --mode full` 等の **再生成前**に必ずバックアップすること。

**対象**:

| キー              | パス                                                                                     |
| ----------------- | ---------------------------------------------------------------------------------------- |
| t5 校正源         | `artifacts/baseline_phase_t/t5_ft_pure_ext_a_positive_residual_v2a_top2_calibrated_v2c/` |
| t6 materialize 先 | `artifacts/baseline_phase_t/t6_ext_a_positive_residual_v2a_top2_calibrated_v2c/`         |

**コマンド**:

```bash
uv run task analysis:backup-promoted-l1-oof -- --reason pre_regeneration
```

**出力**: `artifacts/backups/promoted_l1_oof/<UTCタイムスタンプ>/` + `manifest.json`（行数 · sha256）。

**月次 COMBO 観測**: **施行日は毎月第1月曜**（正本 [`execution-backlog.md`](../guide/execution-backlog.md)「月次保守スケジュール」）。判定正本は **firm_bounded_dual_track**（積極 preset · ±5pp）— [B1 closure](../analysis/evidence/priority_b_combo_observation_axis_closure_20260621.md)。BT 再実行前:

```bash
uv run task analysis:run-combo87106-observation -- --round N --backup-oof-first
```

または `uv run task analysis:backup-promoted-l1-oof -- --reason pre_combo_monthly_observation`

## 6. 変更管理

以下を変更した場合は、関連正本を同時更新すること。

1. 判定指標、停止条件、復旧条件
2. 実行コマンド、設定ファイル、監査成果物
3. 予測モード別監査項目
4. 推論関連リソース（§5.4）または現行採用 TOML（§5.4.2）

同時更新先:

- `docs/guide/execution-backlog.md`
- `docs/guide/strategy-and-roadmap.md`
- `docs/spec/system-design.md`
- `docs/spec/api-and-data-contract.md`
- `docs/spec/webui-guide.md`（認証・OAuth・Tunnel）
- `docs/history/plans/multi-user-auto-predict/multi-user-auto-predict-plan.md` / `multi-user-auto-predict-design.md`（マルチユーザー関連変更時）
- `docs/README.md`

## 7. 運用履歴・テンプレート・障害対応

O1〜O5 運用履歴、週次記録テンプレート、完了判定（マイルストーン記録含む）、インシデント分類、リアルタイム推論トラブルシューティング（推論動作確認・予測品質監査・UI 予測モード・分前バケット補正）は [`archived-logs.md`](../history/archived-logs.md) に移動した。

### 7.1 週次パイプライン: `period.test_end` 不一致

| 項目     | 内容                                                                                                                                                                                                 |
| -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **症状** | Step 4（`run-weekly-pipeline`）入口で `ValueError: run config の period.test_end が対象週を包含していない`                                                                                           |
| **原因** | §3.1.1.1 の **4 TOML** の `[period].test_end` が対象 `week-label` の週末日未満。または `TEST_END` 環境変数だけ更新し TOML を未同期（2026-06-01 **2026w22** 初回 P0-A で R1/R2 完走後に Step 4 失敗） |
| **対処** | 4 TOML を **同一の週末日**へ延長 → **R1 から全鎖を再実行**。R4 単体の再実行だけでは不十分（predictions / メタ CSV が旧 `test_end` のまま）                                                           |
| **予防** | §3.1.1.2 項 2（R1 前の 4 TOML 一致確認）。手順正本は §3.1.1                                                                                                                                          |
| **証跡** | `logs/p0a_<week>_*.log` の Step 行・`mvp_weekly/<week>.json`（完走時）                                                                                                                               |
