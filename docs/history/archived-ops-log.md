# 運用履歴・テンプレート・障害対応アーカイブ

本書は [`operations-guide.md`](../guide/operations-guide.md) §7「運用履歴・テンプレート・障害対応（転記統合）」から分離したアーカイブである。現行の運用手順は元の正本 §3〜§6 を参照すること。

---

## 7. 運用履歴・テンプレート・障害対応（転記統合）

### 7.1 O1〜O5 運用履歴（要約）

- **O1（M1 単勝運用安定化）**
  - 8週ローリング制約運用を導入し、soft monitor 前提で継続監査する
  - Trial 67 を主系として採用し、5 seed で `STABLE` を確認済みである
  - 主要成果物: `artifacts/unified_opt/summary.json`, `artifacts/robustness/unified_opt_best_t67_fsd21_*/seed_summary.json`
- **O2（M2 最低券種セット導入）**
  - `win/show/wide` の同一監査方式を確立し、券種別監査を週次比較へ組み込んだ
- **O3（M3 券種拡張）**
  - まず **7 券種**（`win/show/wide/quinella/exacta/trio/trifecta`）へ拡張し運用した
  - API の `BetType` には **枠連** `frame_quinella` を含む。本番 `best_portfolio_config.toml` では **2026-04-11** に **`w_frame_quinella > 0`** を反映した（詳細は `api-and-data-contract.md` §5.3）。限定リリース時の枠連枚数は **`VANGUARD_LIMITED_RELEASE_MAX_FRAME_QUINELLA_TICKETS`**（**既定 1**）で上書き可能である
  - `best_portfolio_config.toml` を本番反映し、DD 許容を `-0.30` 基準で運用する
  - `recommended_action != stop` 連続週を条件に **P4-1（多モデルアンサンブル）**の着手可否を判定する（旧 P2-4 の週次比較ログは `execution-backlog.md` を参照）
- **O4（M4 高分散券種研究）**
  - M3 に統合済みであり、独立トラックとしては運用しない
- **O5（M5 UI 完全運用化）**
  - ジョブ状態、フォールバック、監査情報の UI 表示と再実行導線を運用対象とする
  - **2026-04-11**: O1〜O3・O5 の**マイルストーン完了**を [`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) に記録した（週次パイプラインは CLI 正本、UI は `/monitoring` で閲覧・コマンド接続）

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
- O3 完了: **8 `BetType`（枠連含む）**が EV ゲート + DD 30% 条件で運用可能であること（M3 当時の 7 券種拡張に続き枠連を本番配分へ統合）
- O5 完了: UI 主導で運用導線が閉じること

#### 7.3.1 マイルストーン完了の記録（2026-04-11）

O1・O2・O3・O5 の**受入条件を満たした状態**をプロダクト計画上のマイルストーン完了とみなす記録を、[`m1_m5_product_ops_milestone_closure_20260411.md`](../analysis/evidence/m1_m5_product_ops_milestone_closure_20260411.md) に置いた。以降の週次監査・新週パイプライン・`recommended_action` 確認は **完了しない** — `execution-backlog.md` の P0 / P1 に従う。

**P4-3 T3-5**（券種・指標・停止条件・ポートフォリオ等に触れる変更時の spec 同期）は、ワンショット完了型ではない。`future-work-track.md` §5.3 および `m6_followup_closure_20260410.md` §3 を正本とする。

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
5. 予測 API レスポンス（または Web UI の予測結果カード）の **`realtime_ml_diagnostics`** を参照する。`attempted=true` かつ `success=false` のとき、`failure_code` / `failure_message` にモデル未配置・特徴量失敗・推論失敗などの区分が載る（フィールド定義は `docs/spec/api-and-data-contract.md` §5.6）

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
