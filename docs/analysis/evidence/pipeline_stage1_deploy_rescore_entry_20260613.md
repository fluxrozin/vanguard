# DL-C1 — パイプライン Stage1 デプロイ再スコア起票

## 要点

- **この文書の目的**: UI リアルタイム推論と `predictions_meta.csv` の Stage1 勝率乖離を、**配置済みモデル一括再スコア**で縮小する設計を起票する。
- **読者が取る判断**: **DL-C1 完走**（2026-06-13）。週次 sim / 採用 Gate の Stage1 正本は **deploy 優先**（即時切替 · shadow 省略）。既存週は §18 バックフィル。
- **いま関係あること**: 版整合時でも L1≈0.07 が残る。版ずれ時は L1≈0.67 まで悪化する。**完全一致は目標にしない**（τ/t6 二系統は維持）。

| 項目          | 値                                                                               |
| ------------- | -------------------------------------------------------------------------------- |
| generated_at  | 2026-06-13                                                                       |
| status        | **`complete`** — **DL-C1 レーン完走**（2026-06-13）。PR-DLC-1〜5 · Gate 即時可決 |
| experiment_id | `pipeline_stage1_deploy_rescore`                                                 |
| lane_id       | **DL-C1**（DL-m4 特徴量 parity の後続 · パイプライン正本の再定義）               |
| 開発モード    | 本番 TOML / NAS 同期 **不要**。Shadow · 開発ホスト完結                           |

---

## 1. 背景

### 1.1 現状の乖離構造

| 経路         | Stage1 勝率の源                                                             | コード入口                   |
| ------------ | --------------------------------------------------------------------------- | ---------------------------- |
| UI（本番主） | `inference_engine.predict_race`                                             | `_build_realtime_candidates` |
| パイプライン | `predictions_meta_deploy.csv` の `pred_proba_deploy`（欠損時 `pred_proba`） | `_build_pipeline_candidates` |
| 乖離監査     | 上記2つの正規化勝率ベクトル L1                                              | `compute_source_divergence`  |

`pred_proba` は **walk-forward OOF**（`profitability_runner` → `build_meta_dataset` → `meta_model_runner`）由来である。UI は **デプロイ済み単一モデル + realtime 特徴量** である。構造差は設計上不可避だった。

### 1.2 実測（参照）

| 条件                   | mean L1 | 本命一致率 | 参照                                                                                     |
| ---------------------- | ------- | ---------- | ---------------------------------------------------------------------------------------- |
| 版整合（P0-A w22）     | ≈0.067  | 95%        | `prediction_source_divergence_20260601_p0a_w22.json`                                     |
| 版ずれ（L1-2 shadow）  | ≈0.667  | 32%        | `prediction_source_divergence_20260602_l1_2_w22.json`                                    |
| 単レース Stage1 max 差 | 0.0703  | —          | [`batch-vs-realtime-comparison-20260324.md`](./batch-vs-realtime-comparison-20260324.md) |

運用で潰せるのは **版ずれ**。残差 ≈0.07 は **OOF vs デプロイ + 特徴量経路差** が主因である。

### 1.3 設計上の非目標（変更しない）

1. **τ（実行時オッズ）と t6（週次固定）の二系統** — [`operations-guide.md`](../../guide/operations-guide.md) §5.0.0.4
2. **UI と週次 Gate の BET 完全一致** — 合議済み「ロジカル一貫性優先」
3. **Meta live をパイプライン経路に配線** — 本起票のスコープ外

---

## 2. 提案（C 案）— デプロイモデル一括再スコア

### 2.1 概要

週次 Meta パイプライン完了後（または P0 Stage1 デプロイ直後）、対象期間の全 `race_id` に対し **`inference_engine.predict_race` と同一コード**で Stage1 を再計算し、成果物 CSV に **`pred_proba_deploy`** 列として付与する。

パイプライン UI フォールバック経路は **`pred_proba_deploy` を優先**し、欠損時のみ従来 `pred_proba`（OOF）へフォールバックする。

### 2.2 なぜ OOF 列を残すか

| 用途                         | 推奨列                   | 理由                                                        |
| ---------------------------- | ------------------------ | ----------------------------------------------------------- |
| Meta R3 walk-forward 学習    | `pred_proba`（OOF）      | 時系列 fold 整合 · Meta 学習入力は deploy にしない          |
| パイプライン候補 · 乖離監査  | `pred_proba_deploy`      | live `predict_race` と同一モデル・同一校正経路              |
| 採用ゲート · 週次 sim Stage1 | `pred_proba_deploy` 優先 | **現行正本** · `VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1`（既定） |

OOF を即削除しない。**デュアル列**でリスクを分離する。

### 2.3 データフロー（現行）

```text
[既存] profitability_runner → predictions.csv (OOF)
         ↓
[既存] build_meta_dataset → meta_dataset.csv
         ↓
[既存] meta_model_runner → predictions_meta.csv
         │                    (pred_proba = OOF, pred_return = Meta WF)
         ↓
[新規] rescore_deployed_stage1 → predictions_meta_deploy.csv
         ↓
[変更] run-weekly-pipeline 内: deploy 再スコア → filter → 週次 sim（pred_proba effective = deploy 優先）
         ↓
[変更] _build_pipeline_candidates · live gate → pred_proba_deploy 優先
         ↓
[変更] audit_prediction_source_divergence → deploy 列 vs realtime
```

---

## 3. 実装スコープ

### Phase 0 — 設計固定（本起票） ✅ 2026-06-13 完走

| #   | タスク                                                             | Done 条件                   | 状態                                                                                                                                         |
| --- | ------------------------------------------------------------------ | --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| 0.1 | 本 evidence 合議（開発者 1 名以上）                                | status を `approved` に更新 | ✅ 本書 status · §12 合議記録                                                                                                                |
| 0.2 | `api-and-data-contract.md` §6.2 の「Meta 済み pred_proba」注記修正 | OOF / deploy 列の役割を明記 | ✅ §6.2 列契約表 · [`system-design.md`](../../spec/system-design.md) · [`future-work-track.md`](../../spec/future-work-track.md) §5.5.3 同期 |
| 0.3 | DL-m4 残差列リスト（discourse 列名等）を本計画 §6 にリンク         | 既知差分が表形式で参照可能  | ✅ 本書 §6.1                                                                                                                                 |

**Phase 0 凍結決定（Q-C1〜C4）**: 出力は **`predictions_meta_deploy.csv` 別ファイル** · deploy 欠損は **OOF フォールバック** · Q-C3（Gate OOF 維持）は **2026-06-13 Gate 合議で supersede**（§17–§18） · 再スコア対象は **入力 CSV 全 `race_id`**。

### Phase 1 — オフライン再スコア CLI ✅ 2026-06-13 完走

| #   | タスク                                                                | Done 条件                               | 状態                                                                                                 |
| --- | --------------------------------------------------------------------- | --------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| 1.1 | `scripts/rescore_predictions_meta_deployed_stage1.py` 新規            | `--input` + `--output` で deploy 列追加 | ✅ CLI + [`pipeline_deploy_rescore.py`](../../../src/vanguard/analysis/pipeline_deploy_rescore.py)   |
| 1.2 | 内部で `inference_engine.predict_race` を呼ぶ（ラッパー経由で DRY）   | 単体テスト: モック race_id 1 件で列追加 | ✅ [`test_pipeline_deploy_rescore.py`](../../../tests/unit/analysis/test_pipeline_deploy_rescore.py) |
| 1.3 | 失敗 race_id を `rescore_failures.json` に記録（failure_code 付き）   | 部分成功 CSV でも再開可能               | ✅ `--resume` + failures JSON                                                                        |
| 1.4 | `pyproject.toml` task 追加 `analysis:rescore-predictions-meta-deploy` | task 定義 + `--help` 動作               | ✅ `quality:backend` PASS · `--help` 確認済                                                          |

**CLI 必須引数（案）**

| 引数           | 意味                                                      |
| -------------- | --------------------------------------------------------- |
| `--input`      | 入力 `predictions_meta.csv`                               |
| `--output`     | 出力先（既定: `<input_dir>/predictions_meta_deploy.csv`） |
| `--models-dir` | `VANGUARD_MODELS_DIR` 上書き（任意）                      |
| `--max-races`  | スパイク用上限（任意）                                    |
| `--resume`     | 既存 deploy 列をスキップ（任意）                          |

### Phase 2 — パイプライン読取切替 ✅ 2026-06-13 完走

| #   | タスク                                                                                | Done 条件                                             | 状態                                                                                              |
| --- | ------------------------------------------------------------------------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| 2.1 | `_PIPELINE_REQUIRED_COLUMNS` を拡張（`pred_proba_deploy` 任意列）                     | 列無し時は従来 `pred_proba`                           | ✅ `read_pipeline_predictions_csv` · sibling merge                                                |
| 2.2 | `_build_pipeline_candidates` で deploy 列優先                                         | unit: deploy 列あり CSV で OOF と異なる確率が使われる | ✅ [`test_pipeline_deploy_proba_read.py`](../../../tests/unit/test_pipeline_deploy_proba_read.py) |
| 2.3 | `compute_source_divergence` / `audit_prediction_source_divergence` を deploy 列基準に | deploy 列あり時 L1 が OOF 基準より低下（スパイク）    | ✅ 共有 helper · audit は `--predictions-meta-path` から直接読込                                  |
| 2.4 | 環境変数 `VANGUARD_PIPELINE_USE_DEPLOY_PROBA=1`（既定 **1**）                         | ロールバック可能                                      | ✅ 既定 `1` · `0` で OOF に戻せる                                                                 |

### Phase 3 — P0 配線（本番再開時） ✅ 2026-06-13 完走

| #   | タスク                                                   | Done 条件                             | 状態                                                                                |
| --- | -------------------------------------------------------- | ------------------------------------- | ----------------------------------------------------------------------------------- |
| 3.1 | `scripts/ops/p0a_*.sh` · `run-weekly-pipeline` 内 deploy | P0 手順完走 · R4 内再スコア           | ✅ `lib/dlc1_p0_steps.sh` · w21 / L1 / w17 · R4 内 `_run_deploy_rescore_if_enabled` |
| 3.2 | `operations-guide.md` §3 / §5.2.2 手順更新               | コマンド表 · R4 内順序 · バックフィル | ✅ §3.1.1.2 Step 6 / 6.5 · §5.2.2                                                   |
| 3.3 | Gate / `mvp_weekly` 入力                                 | 週次 sim Stage1 = deploy 優先         | ✅ PR-DLC-5 完走 · `VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1`（§18）                      |

### Phase 4 — 受入・監査 ✅ 2026-06-13 スパイク PASS

| 指標                    | 目標（deploy 列 vs realtime） | スパイク実測（100 レース） | 現行警告（OOF vs realtime） |
| ----------------------- | ----------------------------- | -------------------------- | --------------------------- |
| `mean_l1_win_prob`      | **< 0.05**（100 レース）      | **0.016** ✅               | 0.624（警告）               |
| `top_horse_match_rate`  | **> 0.90**                    | **98%** ✅                 | 43%（警告）                 |
| `realtime_failure_rate` | < 0.10（変更なし）            | **0%** ✅                  | 0%                          |

**証跡**: [`pipeline_stage1_deploy_rescore_spike_100_20260613.md`](./pipeline_stage1_deploy_rescore_spike_100_20260613.md)

**一括実行**

```bash
uv run task ops:dlc1-deploy-spike-100
# または MAX_RACES=100 RESUME=1 bash scripts/ops/dlc1_deploy_spike_100.sh
```

---

## 4. 変更対象ファイル（実装済み）

| 領域        | ファイル / モジュール                                                                                                                                 |
| ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| 再スコア    | `scripts/rescore_predictions_meta_deployed_stage1.py` · `src/vanguard/analysis/pipeline_deploy_rescore.py`                                            |
| 読取 · API  | `src/vanguard/services/prediction_service.py`（`_load_pipeline_predictions` · `_build_pipeline_candidates` · `_pipeline_win_probabilities_by_horse`） |
| 週次 filter | `scripts/filter_predictions_by_week.py` · `apply_weekly_stage1_proba_to_dataframe`                                                                    |
| R4 配線     | `scripts/run_weekly_pipeline.py`（`_run_deploy_rescore_if_enabled` · `--refresh-weekly-stage1-only`）                                                 |
| P0 ops      | `scripts/ops/lib/dlc1_p0_steps.sh` · `p0a_*.sh` · `dlc1_refresh_weekly_stage1.sh` · task `ops:dlc1-refresh-weekly-stage1`                             |
| 監査        | `scripts/audit_prediction_source_divergence.py` · `dev_inspection_service.py`                                                                         |
| 設定        | `src/vanguard/config.py` · `pyproject.toml` task · `.env.example`                                                                                     |
| テスト      | `tests/unit/analysis/test_pipeline_deploy_rescore.py` · `tests/unit/test_pipeline_deploy_proba_read.py`                                               |
| 仕様 · 運用 | `docs/spec/api-and-data-contract.md` §6.2 · `docs/spec/system-design.md` · `docs/guide/operations-guide.md` §5.2.2                                    |

---

## 5. リスクと緩和

| リスク                        | 影響                 | 緩和                                               |
| ----------------------------- | -------------------- | -------------------------------------------------- |
| DB 全件推論の時間 · 負荷      | P0 手順延長          | `--max-races` スパイク · レース単位 resume         |
| deploy 列と OOF 列の混同      | 監査 · Meta 解釈ミス | 列名固定 · spec 表 · CSV ヘッダ docstring          |
| Meta 学習に deploy 列を誤投入 | R3 指標ドリフト      | Meta runner は **変更しない**（Phase 1–2）         |
| 特徴量 parity 未完了          | L1 目標未達          | DL-m4 残差と並行 · 目標未達でも OOF フォールバック |
| `predict_race` 失敗 race の穴 | パイプライン候補欠落 | deploy 欠損行は OOF にフォールバック               |

---

## 6. DL-m4 特徴量残差（Phase 0.3 正本）

DL-m4 対照表: [`realtime_batch_feature_defaults.py`](../../../src/vanguard/analysis/realtime_batch_feature_defaults.py) · 単体ガード: `tests/unit/test_realtime_batch_coalesce_defaults.py` · 突合証跡: [`batch-vs-realtime-comparison-20260324.md`](./batch-vs-realtime-comparison-20260324.md)。

### 6.1 既知の realtime ↔ batch 差分

| 種別               | 列 / 項目                                                                                                                                                                                | realtime 側                                            | batch 側                                        | 影響の目安                              | 対応方針（DL-C1）                                                         |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ | ----------------------------------------------- | --------------------------------------- | ------------------------------------------------------------------------- |
| **意図的差分**     | `horse_race_count`                                                                                                                                                                       | 欠損補完 **1**                                         | SQL `COALESCE` **0**                            | 小                                      | DL-m4 既知 divergence。変更時はテスト同時更新                             |
| **列名マッピング** | 談話評価（DB `kb_discourse_evaluation`）                                                                                                                                                 | `fetch_discourse_eval_single` → `discourse_evaluation` | `data_loader` SQL → `discourse_evaluation`      | 中（P0-4 で言及）                       | 学習時列名は `discourse_evaluation` に統一済み。realtime merge 経路を監視 |
| **欠損補完列**     | `horse_condition_show_rate` · `horse_condition_starts` · `horse_distance_show_rate` · `horse_distance_starts` · `horse_distance_win_rate` · `horse_turn_show_rate` · `horse_turn_starts` | 欠損時 **0.0 / 0**（`REALTIME_SUPPLEMENT_DEFAULTS`）   | 同上（`BATCH_SQL_COALESCE_DEFAULTS`）           | 中（P0-4: 7 列欠損で max 差 0.07 寄与） | 値は DL-m4 で一致。欠損 **発生条件** の差が残差の主因                     |
| **構造差**         | 特徴量パイプライン全体                                                                                                                                                                   | `realtime_features` · 1 レース SQL                     | `data_loader` バッチ · walk-forward fold モデル | 大（OOF vs デプロイ）                   | **DL-C1 `pred_proba_deploy`** で推論エンジン parity                       |
| **構造差**         | オッズ時点                                                                                                                                                                               | 実行 τ（UI）                                           | t6 / `odds_t30`（週次）                         | EV・BET 判定                            | **非スコープ**（設計上維持）                                              |

**DL-C1 Phase 4 目標**: deploy 列 vs リアルタイムの mean L1 **< 0.05**。上表の構造差（OOF）を除いた **デプロイ同士** の残差が監査対象である。

### 6.2 DL-m4 との役割分担

DL-m4（[`realtime_batch_feature_defaults.py`](../../../src/vanguard/analysis/realtime_batch_feature_defaults.py)）は **特徴量デフォルト parity** を担う。DL-C1 は **推論エンジン parity** を担う。

| レイヤ     | DL-m4               | DL-C1                                      |
| ---------- | ------------------- | ------------------------------------------ |
| 特徴量生成 | SQL ↔ realtime 補完 | 同一 `predict_race` 呼出                   |
| モデル     | 変更なし            | OOF → デプロイ単一                         |
| 期待 L1    | 0.07 → 0.03 程度    | 0.03 → **0.01 前後**（版整合 · DB 接続時） |

**並行可**。DL-C1 Phase 1 は DL-m4 完走を **ブロックしない**。

---

## 7. 非スコープ

- UI を `pipeline_first` に変更して CSV 一本化すること
- τ を t6 に戻すこと
- ~~`pred_proba`（OOF）の週次 Gate 正本化~~ — **2026-06-13 可決 · PR-DLC-5 完走**（§17–§18）
- Meta `pred_return` の live 化
- NAS 本番への自動デプロイ（本番再開合議まで）

---

## 8. 設計決定（Phase 0 凍結 · 2026-06-13）

| ID   | 決定                                                       | 状態                                                                                                                    |
| ---- | ---------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| Q-C1 | 出力は **別ファイル** `predictions_meta_deploy.csv`        | ✅ 凍結                                                                                                                 |
| Q-C2 | deploy 欠損時は **OOF フォールバック** + structlog warning | ✅ 凍結                                                                                                                 |
| Q-C3 | Gate / `mvp_weekly` Stage1 — Phase 0 は OOF 維持           | ✅ **2026-06-13 supersede** — deploy 優先（[minutes](./pipeline_stage1_deploy_gate_council_minutes_20260613.md) · §18） |
| Q-C4 | 再スコア対象は **入力 CSV 全 `race_id`**                   | ✅ 凍結                                                                                                                 |

---

## 9. PR 分割案

| PR       | 内容                                         | 依存                                                                                             |
| -------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| PR-DLC-1 | Phase 1 CLI + unit（deploy 列追加）          | Phase 0 ✅ · **2026-06-13 完走**                                                                 |
| PR-DLC-2 | pipeline 読取 · 監査 · feature flag          | PR-DLC-1 ✅ · **2026-06-13 完走**                                                                |
| PR-DLC-3 | integration スパイク + evidence 完走記録     | PR-DLC-2 ✅ · **2026-06-13 PASS**                                                                |
| PR-DLC-4 | P0 ops 配線 · operations-guide（任意）       | **2026-06-13 完走** · [ops evidence](./pipeline_stage1_deploy_rescore_ops_wiring_20260613.md)    |
| PR-DLC-5 | 週次 sim deploy 正本 · フラグ · バックフィル | **2026-06-13 完走** · [minutes](./pipeline_stage1_deploy_gate_council_minutes_20260613.md) · §18 |

---

## 10. 関連リンク

- 乖離監査手順: [`operations-guide.md`](../../guide/operations-guide.md) §5.2.2
- 二系統オッズ: [`odds-time-pipeline-design.md`](../../spec/odds-time-pipeline-design.md) §2.1
- API 契約: [`api-and-data-contract.md`](../../spec/api-and-data-contract.md) §6.2
- DL-m4 evidence: P2 PR-P2-5 / `realtime_batch_feature_defaults.py`
- 前回チャット整理: UI vs パイプライン乖離コード精査（2026-06-13）

---

## 11. ステータス更新ログ

| 日付       | 状態       | 備考                                                                                                                          |
| ---------- | ---------- | ----------------------------------------------------------------------------------------------------------------------------- |
| 2026-06-13 | `open`     | 起票のみ                                                                                                                      |
| 2026-06-13 | `approved` | **Phase 0 完走** — spec §6.2 · §6.1 残差表 · Q-C1–C4 凍結                                                                     |
| 2026-06-13 | `approved` | **Phase 1 完走** — CLI · unit · task · `quality:backend` PASS                                                                 |
| 2026-06-13 | `approved` | **Phase 2 完走** — deploy 読取 · 監査 · `VANGUARD_PIPELINE_USE_DEPLOY_PROBA`                                                  |
| 2026-06-13 | `complete` | **PR-DLC-3 PASS** — 100 レース L1=0.016 · 本命 98% · [spike evidence](./pipeline_stage1_deploy_rescore_spike_100_20260613.md) |
| 2026-06-13 | `complete` | **PR-DLC-4 完走** — P0 Step 6.5 監査 · R4 内 deploy · [ops evidence](./pipeline_stage1_deploy_rescore_ops_wiring_20260613.md) |
| 2026-06-13 | `approved` | **Gate 合議 可決** — PR-DLC-5 即時切替 · shadow 省略 · [minutes](./pipeline_stage1_deploy_gate_council_minutes_20260613.md)   |
| 2026-06-13 | `complete` | **PR-DLC-5 完走** — 週次 deploy 正本 · `VANGUARD_WEEKLY_USE_DEPLOY_PROBA` 既定 1                                              |

---

## 12. Phase 0 合議記録

| 項目         | 内容                                                                                                                                                                                          |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 日付         | 2026-06-13                                                                                                                                                                                    |
| 判定         | Phase 0 **GO** — Phase 1（PR-DLC-1）着手可                                                                                                                                                    |
| 合議者       | 開発担当（チャット起票承認 · Phase 0 タスク完走に伴う設計凍結）                                                                                                                               |
| 同期 spec    | [`api-and-data-contract.md`](../../spec/api-and-data-contract.md) §6.2 · [`system-design.md`](../../spec/system-design.md) · [`future-work-track.md`](../../spec/future-work-track.md) §5.5.3 |
| 次アクション | —（PR-DLC-1 完走 · §13）                                                                                                                                                                      |

---

## 13. Phase 1 完走記録

| 項目         | 内容                                                                                                                                                                                                                  |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 日付         | 2026-06-13                                                                                                                                                                                                            |
| 判定         | Phase 1 **完了** — PR-DLC-2（pipeline 読取切替）着手可                                                                                                                                                                |
| 成果物       | [`pipeline_deploy_rescore.py`](../../../src/vanguard/analysis/pipeline_deploy_rescore.py) · [`rescore_predictions_meta_deployed_stage1.py`](../../../scripts/rescore_predictions_meta_deployed_stage1.py) · unit 4 件 |
| 品質         | `uv run task quality:backend` PASS（2080 passed · 1 skipped）                                                                                                                                                         |
| 次アクション | —（PR-DLC-2 完走 · §14）                                                                                                                                                                                              |

---

## 14. Phase 2 完走記録

| 項目         | 内容                                                                                                     |
| ------------ | -------------------------------------------------------------------------------------------------------- |
| 日付         | 2026-06-13                                                                                               |
| 判定         | Phase 2 **完了** — PR-DLC-3（integration スパイク · DB 必須）着手可                                      |
| 成果物       | `read_pipeline_predictions_csv` · `pipeline_stage1_scores_for_race_rows` · audit deploy 基準 · unit 7 件 |
| 品質         | `uv run task quality:backend` PASS（2087 passed · 1 skipped）                                            |
| 次アクション | —（PR-DLC-3 完走 · §15）                                                                                 |

---

## 15. PR-DLC-3 スパイク記録

| 項目         | 内容                                                                                                             |
| ------------ | ---------------------------------------------------------------------------------------------------------------- |
| 日付         | 2026-06-13                                                                                                       |
| 判定         | Phase 4 受入 **PASS**                                                                                            |
| コマンド     | `uv run task ops:dlc1-deploy-spike-100`                                                                          |
| deploy L1    | **0.016**（目標 < 0.05）                                                                                         |
| 本命一致     | **98%**（目標 > 90%）                                                                                            |
| OOF 対照 L1  | 0.624（同一 100 レース · `--stage1-source oof`）                                                                 |
| 証跡         | [`pipeline_stage1_deploy_rescore_spike_100_20260613.md`](./pipeline_stage1_deploy_rescore_spike_100_20260613.md) |
| 次アクション | —（PR-DLC-4 完走）                                                                                               |

---

## 16. PR-DLC-4 ops 配線記録

| 項目   | 内容                                                                                                                     |
| ------ | ------------------------------------------------------------------------------------------------------------------------ |
| 日付   | 2026-06-13                                                                                                               |
| 判定   | **PR-DLC-4 ops 配線完了**（週次 deploy 正本は PR-DLC-5 · §18）                                                           |
| 成果物 | [`dlc1_p0_steps.sh`](../../../scripts/ops/lib/dlc1_p0_steps.sh) · p0a 3 本 · R4 内 deploy · `operations-guide` §3/§5.2.2 |
| 証跡   | [`pipeline_stage1_deploy_rescore_ops_wiring_20260613.md`](./pipeline_stage1_deploy_rescore_ops_wiring_20260613.md)       |
| 運用   | R4 内 deploy 再スコア · P0 Step 6.5 乖離監査のみ · `SKIP_DLC1=1` で監査省略                                              |

---

## 17. Gate 合議（Phase 5）

| 項目   | 内容                                                                                                                   |
| ------ | ---------------------------------------------------------------------------------------------------------------------- |
| 日付   | 2026-06-13                                                                                                             |
| 判定   | **可決** — shadow 省略 · **即時** 週次 Stage1 正本を deploy へ                                                         |
| パック | [`pipeline_stage1_deploy_gate_council_pack_20260613.md`](./pipeline_stage1_deploy_gate_council_pack_20260613.md)       |
| 議事録 | [`pipeline_stage1_deploy_gate_council_minutes_20260613.md`](./pipeline_stage1_deploy_gate_council_minutes_20260613.md) |
| 次     | —（PR-DLC-5 完走 · §18）                                                                                               |

---

## 18. PR-DLC-5 週次 deploy 正本記録

| 項目         | 内容                                                                                                                         |
| ------------ | ---------------------------------------------------------------------------------------------------------------------------- |
| 日付         | 2026-06-13                                                                                                                   |
| 判定         | **完了**                                                                                                                     |
| 成果物       | `apply_weekly_stage1_proba_to_dataframe` · `filter_predictions_by_week` · live gate · unit 追加                              |
| フラグ       | `VANGUARD_WEEKLY_USE_DEPLOY_PROBA=1`（既定）· `0` で OOF にロールバック                                                      |
| Meta 学習    | OOF `pred_proba` 維持（Q-G2）                                                                                                |
| 運用         | R4 内 deploy 再スコア · P0 Step 6.5 監査 · 欠損 race は OOF フォールバック · cutover 前週は `ops:dlc1-refresh-weekly-stage1` |
| バックフィル | `uv run task ops:dlc1-refresh-weekly-stage1` — 既存週 (既定 **2026w23**) を deploy 正本で再生成                              |
