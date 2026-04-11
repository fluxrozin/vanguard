# Vanguard 分析マスターロードマップ（2026-03-31 更新）

> 移行中注記: 本書の統合先は `docs/guide/strategy-and-roadmap.md` である。最新の正本は統合先を参照すること。本書は履歴参照専用とし、更新は統合先のみで実施すること。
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

## 1. 文書の役割

本書は Vanguard の中長期計画の正本である。  
実行順と日次の作業キューは `docs/analysis/next-actions.md` を正本とし、本書は方針・完了定義・同期ルールを固定する。

関連文書の責務は以下とする。

- `docs/analysis/next-actions.md`: 直近タスク、着手順、完了チェック
- `docs/analysis/operations-guide.md`: 週次運用手順、停止条件、復旧手順
- `docs/spec/system-design.md`: モデル責務、境界、非機能要件
- `docs/spec/optimization-design.md`: 券種戦略と評価式

## 2. North Star

### 2.1 事業目標

DB に存在する事前入手可能情報のみを用い、長期で正の期待収益を持つ馬券購買を実現すること。

### 2.2 判定目標（同時成立）

1. 再現可能性: 実行時点で利用可能な情報のみを使用すること
2. 収益性: `roi_proxy_corrected >= 1.00`
3. 生存性: `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（7 券種ポートフォリオ）
4. 安定性: seed 差分・期間差分・券種差分で崩壊しないこと
5. 運用性: Web UI/CLI で週次運用を再現可能であること

### 2.3 凍結項目（スコープ外）

| 項目               | 方針                                     | 参照                                                                       |
| ------------------ | ---------------------------------------- | -------------------------------------------------------------------------- |
| 調教タイム系特徴量 | ETL 未整備のため対象外とする             | `docs/analysis/evidence/phase45/sire-pit-feature-exploration-20260318.md`  |
| 実ブローカ発注 API | 本リポジトリでは抑止判定までを責務とする | `docs/analysis/evidence/phase45/operation-guardrail-integration-report.md` |

## 3. 現在地（2026-03-31）

### 3.1 サマリ

- 第1段（Stage1）: 推論バンドル化と整合テストは完了している
- 第2段（メタ）: rollback 判定は 2 段階化され、`stop` 連鎖は緩和された。現状は `shrink` を含む継続運用監視フェーズである
- M3（7券種）: Phase 1〜3 と a4-compare を完了し、本番設定へ反映済みである
- M1: 8週ローリング hard gate は撤回済みであり、soft monitor 運用へ移行済みである

### 3.2 直近で確定した運用事実

1. 週次実行の fail-fast 強化:
   - `run_weekly_pipeline.py` は `data.input_path` に加え、`period.test_end` と `week_label` の整合を事前検証する
2. `2026w13` 再実行:
   - `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` で再実行し、対象週データ抽出を完走した
3. 週次判定の現況（2 段階 rollback 適用後）:
   - `2026w13` 再実行で `latest_rollback_status=warn`、`recommended_action=shrink`（scale=0.5）を確認した
   - `w01`〜`w12` の再評価では `w01`〜`w08` が `continue`、`w09`〜`w12` が `shrink` となり、`stop` 連鎖は解消した
   - 解除判定は `recommended_action != stop` の連続週確認で継続する
4. 30+ オッズ帯再調整（P3-3）:
   - 再キャリブレーションを実施したが、`30+` は母数不足のため `0.03` 据え置きとした
   - 証跡: `docs/analysis/evidence/phase45/slippage-30plus-recalibration-20260330.md`
   - **2026-04-11**: 主レーン w11–w14 の week_only 監査を統合し同旨で再判定、**トラック完了**（同証跡 §6）
5. 全カラム探索 第2波（P3-4）着手:
   - T67 主系で候補母集団の再棚卸を開始し、560 列中 219 列のショートリストを再生成した
   - 証跡: `docs/analysis/evidence/phase45/full-column-wave2-t67-20260331.md`

### 3.3 予測モード二系統化（2026-03-31 反映）

`long_horizon` を主軸に据えつつ、`single_race_opt` を追加した。目的関数・制約・運用判定の責務分離を完了している。

1. 方針:
   - `long_horizon`: 生存性・継続運用を優先する
   - `single_race_opt`: 単体レースの期待利益最大化を優先する
2. 予算独立:
   - `single_race_opt` の予算は `single_race_max_bet_per_race` を正本とし、`max_bet_per_race` とは共用しない
3. UI 方針:
   - `single_race_opt` 選択時のみ詳細オプションを表示する
   - `保守 / 標準 / 攻め` のプリセットを API 供給する
4. 追加反映（2026-03-31 深夜）:
   - プリセット算出係数を `VANGUARD_SINGLE_RACE_PRESET_PROFILE` で外部化した
   - `single_race_opt` 実行時の監査ログ（制約値・目的値・採択件数・gate）を標準化した
   - 比較実験と shadow 検証の成果物を作成した（`E-30`）
   - StepA〜StepE 候補の再スコアを完了し、段階導入候補を `E-30` へ反映した
5. 段階導入準備（2026-03-31）:
   - `run_weekly_pipeline.py` に `--single-race-selector-mode` を追加し、
     週次監査で導入モード（`greedy/milp`）を明示記録可能にした
   - `mvp_weekly/<week>.json` へ `single_race_opt_monitoring.selector_mode` を保存する
   - 詳細証跡を `E-31` として追加した
6. 詳細記録:
   - `docs/analysis/evidence/single-race-mode-integration-20260331.md`
   - `docs/analysis/evidence/single-race-opt-deep-optimization-20260331.md`
   - `docs/analysis/evidence/single-race-step5-rollout-prep-20260331.md`

## 4. 計画体系（M0〜M5）

> **歴史アーカイブ**: **2026-04-11** 時点の正本は `docs/guide/strategy-and-roadmap.md` と [`m1_m5_product_ops_milestone_closure_20260411.md`](../m1_m5_product_ops_milestone_closure_20260411.md) とする。以下は当時の転記であり、**M1〜M3・M5 はマイルストーン完了**後も週次 P0 で運用を継続する。

### M0 基線固定（完了）

- 目的: 時点整合・再現性・採用ゲートの基線を固定する
- DoD:
  1. 採用ゲート指標が文書間で一致している
  2. 週次運用成果物が再生成できる

### M1 単勝運用安定化（アーカイブ: マイルストーン完了・2026-04-11）

- 目的: 単勝系の運用安定化と過剰最適化抑制
- 現行方針:
  1. hard gate（8週ローリング全窓 pass）は撤回済みとする
  2. soft monitor（ローリング Sharpe / 平均 ROI）を正本運用とする
  3. seed 頑健性は STABLE 判定を採用基準とする
- DoD:
  1. seed 頑健性が STABLE であること
  2. `progress.json` にローリング安定性監視が出力されること
  3. 週次の停止理由が追跡可能であること

### M2 最低券種セット運用（アーカイブ: マイルストーン完了・2026-04-11）

- 目的: `win/show/wide` を同一監査方式で運用可能にする
- 状態:
  1. 券種別監査項目（no-bet 系、metrics_by_bet_type）は実装済み
  2. 見送り理由の券種別分解は実装済み
- DoD:
  1. 券種別共通指標が `run_meta` / 週次成果物に保存されること
  2. 同一週を再現実行できること

### M3 全 7 券種運用（アーカイブ: 8 券種へ拡張・マイルストーン完了・2026-04-11）

- 目的: 7券種（`win/show/wide/quinella/exacta/trio/trifecta`）を EV ベースで運用する（**正本は API 8 `BetType`＋枠連**。`strategy-and-roadmap.md` 参照）
- 状態:
  1. Phase 1〜3、a4-compare、設定昇格は完了済み
  2. 運用は `best_portfolio_config.toml` を正本とする
  3. 週次判定は `warn/shrink` を含む継続監視フェーズであり、`recommended_action != stop` の連続週確認が必要である
- DoD:
  1. 7券種で EV 計算と監査が継続出力されること
  2. ポートフォリオ全体 `max_drawdown >= -0.30` を維持すること
  3. 券種横断 ROI を soft monitor で週次監視できること

### M4 高分散券種研究（M3 に統合済み）

- 三連系研究トラックは M3 に統合済みとする
- 独立フェーズとしては運用しない

### M5 Web UI 完全運用化（アーカイブ: マイルストーン完了・2026-04-11）

- 目的: UI 主導で運用導線を閉じる
- 主要タスク:
  1. ジョブ状態、フォールバック、監査情報の UI 表示
  2. 予測再実行と履歴参照の UI 完結
  3. CLI/UI 手順の同値化
- DoD:
  1. UI から週次運用導線を再現できること
  2. 障害時に手順書どおり復旧できること

## 5. 優先度バックログ（P0〜P3）

本節は「分類」を示す。実施順・チェック更新は `next-actions.md` を正本とする。

### P0（最優先）

1. 新週到達後の週次再実行（`run-weekly-pipeline`）
2. `recommended_action` / `rollback_reason` / 券種別 no-bet の確認
3. 週次成果物更新の確認（`weekly_summary` / `progress.json`）

### P1（週次・監査）

1. 週次パイプライン再実行
2. 多週 shadow 監査
3. メタ再学習
4. 閾値/合議確認（集約レポート更新）

### P2（運用強化）

1. CatBoost アンサンブル推論バンドル設計（`P2-4`）
2. `single_race_opt` 専用予測モデル再最適化（`P2-7`）
3. 再開条件:
   - `rollback_*_streak` が `stop` 条件（3 週連続）へ再遷移しないこと
   - `recommended_action != stop` の連続週確認

### P3（研究）

1. 距離区分の精緻化（P3-2）
2. 30+ オッズ帯スリッページ再調整（P3-3、**2026-04-11 トラック完了**・`slippage-30plus-recalibration-20260330.md` §6）
3. 蒸留・単一モデル化（P3-5, 2026-03-31 時点で `teacher_aux_blend` 段階依存削減 + 週単位 `n_bets` 監査テンプレート統合まで完了）
4. アンサンブル有効 trial の推論バンドル（P3-6, 2026-03-31 完了）

## 6. 判定ゲート

### 6.1 共通ゲート

- `roi_proxy_corrected >= 1.00`
- `max_drawdown >= -0.20`（単券種）/ `>= -0.30`（7券種ポートフォリオ）
- `n_bets >= 150`（共通下限、券種別追加条件は別途定義）
- seed/期間差分で崩壊しないこと
- 見送り率が異常固定化しないこと

### 6.2 券種別ゲート（要約）

- `win`: 回転率と安定性を重視
- `show`: 下方耐性を重視
- `wide`: 共起リスクと点数制約を重視
- 連系券種: tail risk と集中リスクを重視

## 7. 運用 SLO と停止条件（要約）

具体閾値の正本は `docs/analysis/operations-guide.md` §7 とする。本節は要約のみを保持する。

1. 日次停止:
   - 日次損失率しきい値
   - 連敗しきい値
2. 補正係数ドリフト:
   - warn / stop の二段階判定
3. 週次停止:
   - 連続母数不足
   - DD 悪化
   - 見送り率連続超過
4. 復旧:
   - 自動解除禁止
   - 原因・是正・再実行結果の記録を必須とする

## 8. 成果物契約

常時更新対象は以下とする。

1. 設定: `configs/backtest/*.toml`
2. 実行メタ: `run_meta.json`, `progress.json`
3. 比較結果: `weekly_comparison.csv/.md`, `shadow_comparison/*.csv/.md`
4. 文書: `roadmap.md`, `operations-guide.md`, `system-design.md`, `next-actions.md`

## 9. 文書同期ルール

以下を変更した場合は関連文書を同時改訂すること。

1. 券種範囲
2. 評価指標
3. 停止条件
4. フェーズ判定

同時更新先:

- `docs/analysis/roadmap.md`（本書）
- `docs/analysis/next-actions.md`
- `docs/analysis/model-and-text-protocol.md`
- `docs/spec/optimization-design.md`
- `docs/analysis/operations-guide.md`
- `docs/spec/system-design.md`
- `docs/README.md`

## 10. 次担当への最短導線

1. `docs/analysis/next-actions.md` を開き、P0/P1 の未完項目から着手する
2. `docs/analysis/operations-guide.md` で実行コマンドと停止条件を確認する
3. 本書 `4`（M0〜M5）で中長期の位置づけを確認する
