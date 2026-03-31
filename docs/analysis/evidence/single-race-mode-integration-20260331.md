# 単体レース最適化モード統合記録（2026-03-31）

## 1. 目的

本記録は、`long_horizon`（長期運用モード）を主軸とした現行運用に対し、`single_race_opt`（単体レース最適化モード）を追加した経緯、設計方針、実装内容、未完タスクを一元管理するための正本である。  
運用時の実行手順は `docs/analysis/operations-guide.md`、直近の実装キューは `docs/analysis/next-actions.md` を正本とする。

## 2. 背景と意思決定

### 2.1 背景

既存実装は「全レースを継続運用し、長期で正の期待収益を狙う」設計であり、以下を重視していた。

- 生存性（`continue` / `shrink` / `stop`）
- 見送り判断（`NO_BET`）の運用監査
- 週次ゲートと rollback 連鎖監視

一方で、利用者要求として「単体レースでの期待利益最大化を独立モードとして扱いたい」という要件が追加された。

### 2.2 合意した方針

以下を設計原則として固定した。

1. **目的関数の分離**:
   - `long_horizon`: 生存性・継続性を優先する
   - `single_race_opt`: 当該レースの期待利益最大化を優先する
2. **予算制約の分離**:
   - `single_race_opt` の予算上限は `single_race_max_bet_per_race` を使用する
   - `max_bet_per_race` とは独立に扱う（共用しない）
3. **運用判定の分離**:
   - `single_race_opt` の結果は UI 上の単体判断に用いる
   - 週次停止判定（`mvp_weekly` / `progress.json`）へ直接混入しない
4. **UI での操作性担保**:
   - `single_race_opt` 選択時のみ詳細オプションを展開表示する
   - プリセット（保守 / 標準 / 攻め）を提供する
   - プリセット値はバックエンド API で供給可能とする

## 3. 実装トラック（PR 分割）

本変更は次の 3 段で実装した。

### 3.1 PR1: 契約拡張（API / モデル）

- `PredictRaceRequest` に `strategy_mode` を追加した
- `single_race_overrides`（単体モード専用上書き）を追加した
- `PredictionStrategySummary` に `strategy_mode` / `objective_name` / `objective_score` を追加した
- 単体モードプリセット応答モデルを追加した

主な変更:

- `src/vanguard/models/prediction.py`

### 3.2 PR2: バックエンド選抜ロジック

- `single_race_optimizer` を新設した
- モード別に選抜アルゴリズムを切り替える分岐を導入した
- `single_race_overrides` を `PortfolioParams` へ適用する処理を導入した
- 単体モードの見送り理由文言をモード専用で分離した
- `single_race` 予算解決を独立化した
- プリセット取得 API 用の算出処理を追加した

主な変更:

- `src/vanguard/analysis/single_race_optimizer.py`（新規）
- `src/vanguard/services/prediction_service.py`
- `src/vanguard/analysis/portfolio_simulator.py`
- `src/vanguard/api/routes/predictions.py`

### 3.3 PR3: Web UI 導線

- 予測モード切替 UI を導入した
- `single_race_opt` 選択時のみ詳細オプションを表示するようにした
- クライアント側バリデーションを追加した
- 保守 / 標準 / 攻めプリセットを追加した
- プリセットをバックエンド API から取得するようにした（失敗時はローカル既定値へフォールバック）

主な変更:

- `frontend/src/app/race/[raceId]/page.tsx`
- `frontend/src/lib/api-client.ts`
- `frontend/src/lib/types.ts`
- `frontend/src/lib/types.generated.ts`

## 4. 固定した仕様

### 4.1 モード別の目的

- `long_horizon`:
  - `objective_name=long_horizon_survivability`
  - 長期の生存性・継続運用を優先する
- `single_race_opt`:
  - `objective_name=single_race_ev_max`
  - `objective_score` は期待利益（円）を表す

### 4.2 単体モードの制約項目

`single_race_overrides` として次を指定可能とした。

- `max_bet_per_race`
- `max_tickets_total`
- `max_tickets_per_bet_type`
- `min_expected_return_index`
- `max_share_per_bet_type`
- `min_total_expected_profit_jpy`

### 4.3 予算独立ルール

単体モードは以下の順で予算を解決する。

1. API で受けた `single_race_overrides.max_bet_per_race`
2. `PortfolioParams.single_race_max_bet_per_race`

`PortfolioParams.max_bet_per_race` は参照しない。

## 5. 検証状況（2026-03-31 時点）

### 5.1 実施済み

- Backend:
  - モード別 API 契約のユニットテストを追加・更新済み
  - 単体モードプリセット取得エンドポイントのテストを追加済み
- Frontend:
  - 型生成と API クライアント更新を反映済み
  - `single_race_opt` オプション表示、プリセット反映、入力検証を実装済み
- Docs:
  - `webui-guide.md` と `operations-guide.md` に運用仕様を反映済み

### 5.2 運用上の意味

- 長期運用のガードレールを壊さずに、単体レースの最適化導線を追加できた
- UI 利用者はモードを切替えつつ、目的に応じた判断を同一画面で実行できる

## 6. 残タスク

### 6.1 高優先

1. **（完了）プリセット算出式の外部化**  
   `VANGUARD_SINGLE_RACE_PRESET_PROFILE`（TOML 文字列）で係数上書きを可能にした。

2. **（完了）単体モード評価ログの標準化**  
   `single_race_opt` 実行時に、制約値・目的値・採択件数・gate 状態を構造化ログ出力するようにした。

3. **継続: 単体モード専用再最適化の段階導入**  
   第1ラウンド証跡（`single-race-opt-deep-optimization-20260331.md`）を踏まえ、P2-7 Step2/Step5 を継続する。

### 6.2 中優先

1. **UI での説明テキスト強化**  
   モード差分（長期運用 vs 単体最適化）を画面内ヘルプとして常時参照可能にする。

2. **回帰テスト追加**  
   `single_race_opt` の境界値（最小予算、最大比率、最小期待利益）をケース拡張する。

## 7. 同期先

本記録更新時は、最低限以下を同期すること。

- `docs/analysis/roadmap.md`（方針・現在地）
- `docs/analysis/next-actions.md`（残タスクと着手順）
- `docs/analysis/operations-guide.md`（運用手順）
- `docs/architecture/webui-guide.md`（UI 導線）
