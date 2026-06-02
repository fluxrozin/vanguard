# 候補標準 v3 チューニング証跡

Status: **完了**（2026-06-02）— `v3_defaults` は **トラック B 仮反映**（合議前）  
計画: [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md) §7

## 1. 実装

| 項目             | パス                                                                                                  |
| ---------------- | ----------------------------------------------------------------------------------------------------- |
| チューニング正本 | `src/vanguard/analysis/experimental_preset_candidate.py` (`CandidateTuningParams`, `v3_*_track_best`) |
| 試行実行・スコア | `src/vanguard/analysis/candidate_v3_tuning.py`（3 トラック格子・rebalance スコア）                    |
| EV 緩和          | `apply_ev_threshold_shift`（`ev_threshold_shift` 一括）                                               |
| CLI              | `scripts/tune_candidate_standard_v3.py`（`grid-tracks` 等）                                           |

## 2. 実行

```bash
uv run task analysis:tune-candidate-v3-baseline
uv run task analysis:tune-candidate-v3-grid-quick
uv run task analysis:tune-candidate-v3-optuna
uv run task analysis:tune-candidate-v3-optuna-2stage
uv run task analysis:tune-candidate-v3-grid-rebalance
uv run task analysis:tune-candidate-v3-grid-tracks
uv run task analysis:build-preset-experiment-comparison-v3
```

## 3. baseline（v2 vs v3 初期 @ 3,000 円・全 OOF）

| 名前                     | 平均点数 | 消化 | 6〜10 点率 |   ROI | Max DD | 購入レース |
| ------------------------ | -------: | ---: | ---------: | ----: | -----: | ---------: |
| v3_defaults（Optuna 前） |     5.04 | 0.50 |      40.2% | 0.988 |  -0.83 |        423 |
| v2_defaults              |     2.93 | 0.39 |       1.6% | 0.894 |  -1.61 |       1348 |

JSON: `artifacts/monitoring/candidate_v3_tune_baseline_20260602.json`

## 4. quick grid（slot × gate）

7 通りのうち最良は **v3_defaults（slot340/gate4）** と同点。格子内で v3 初期を維持。

JSON: `artifacts/monitoring/candidate_v3_tune_grid_quick_20260602.json`

## 5. Optuna（40 trials・TPE）

**best trial 15**（スコア 99.23）を `CandidateTuningParams.v3_defaults()` に反映した。

| パラメータ                               | 値          |
| ---------------------------------------- | ----------- |
| `ticket_slot_jpy`                        | **300**     |
| `min_tickets_gate`                       | **5**       |
| `objective_or_hit_weight`                | 480         |
| `objective_ticket_count_weight`          | 0.40        |
| `objective_concentration_penalty_weight` | 0.28        |
| `max_share_per_bet_type` / `_per_horse`  | 0.36 / 0.40 |
| `kelly_fraction`                         | 0.18        |
| `target_tickets_for_kelly`               | 8           |

**best 試行の構造・実現**:

| 指標       |        値 |
| ---------- | --------: |
| 平均点数   |  **6.04** |
| 予算消化   |      0.60 |
| 6〜10 点率 | **78.7%** |
| ROI        | **1.012** |
| Max DD     |     -0.71 |
| 購入レース |       216 |

JSON: `artifacts/monitoring/candidate_v3_tune_optuna_20260602.json`

## 6. 4 戦術 + v3（全 3,000 円・`v3_defaults` = トラック B）

JSON: `artifacts/monitoring/preset_experiment_comparison_v3_20260602.json`（2026-06-02 再 BT）

| プリセット  | 平均点数 |     消化 | 6〜10 点率 |       ROI |    Max DD | 購入レース |
| ----------- | -------: | -------: | ---------: | --------: | --------: | ---------: |
| **候補 v3** | **5.44** | **0.82** |  **56.4%** | **1.037** | **-0.72** |    **250** |
| 積極        |     1.29 |     0.48 |         0% |     0.914 |     -2.12 |       2456 |
| 標準        |     1.09 |     0.61 |         0% |     0.890 |     -1.34 |        975 |
| 分散        |     2.00 |     0.33 |         0% |     0.759 |     -5.04 |       2016 |
| 保守        |     1.00 |     0.23 |         0% |     0.838 |     -3.81 |       2938 |

Max DD は初期資本 10 万円ベースの**比率**（`-0.72` = ピーク比 -72%）。`methodology-and-metrics` の採用ゲート (-0.20/-0.30) とは定義が異なる。

## 7. 判定（§1.3 再評価・B 反映後）

| 区分                        | 判定                                                                 |
| --------------------------- | -------------------------------------------------------------------- |
| 構造（6〜10 点・消化 0.85） | 平均 **5.44 点**・消化 **0.82** — 点数帯はやや下、消化はほぼ達成     |
| 実現                        | ROI **1.037**・DD **-0.72** — **積極・標準より良好**（同一 3k 比較） |
| 購入レース数                | **250**（OOF 全レース比 ~6%）— gate5+or320 より増、v2 より絞られる   |
| 本番 `standard` 差し替え    | **条件付き継続** — 本番写像・プロファイル確定は合議後                |

## 8. 消化 0.85 寄せ（実装）

`scale_single_race_selected_stakes_to_util_target`（候補 v3 の `scale_stakes_to_util_target`）により、
Kelly・券種/馬シェアを選抜後のみ緩和し `budget_cap * 0.85` まで拡大する。

| 指標     | 寄せ前 |   寄せ後 |
| -------- | -----: | -------: |
| 予算消化 |   0.60 | **0.83** |
| ROI      |  1.012 |    1.010 |

JSON: `artifacts/monitoring/candidate_v3_tune_baseline_util85_20260602.json`

## 9. 2 段階 Optuna（広 80 + 狭 40・util 0.85 スコア）

スコアは `mean_budget_utilization < 0.72` を prune、消化 0.82 超で bonus。
各試行は `scale_stakes_to_util_target=True` で評価する。

| 段階 | 最良 trial | スコア |
| ---- | ---------: | -----: |
| 広   |         29 | 119.35 |
| 狭   |          2 | 116.66 |

**採用: 広探索 trial 29**（狭よりスコアが高いため `final_phase=wide`）。

| パラメータ                               | 旧 (trial 15) | **新**          |
| ---------------------------------------- | ------------- | --------------- |
| `ticket_slot_jpy`                        | 300           | **340**         |
| `objective_or_hit_weight`                | 480           | **360**         |
| `objective_ticket_count_weight`          | 0.40          | **0.42**        |
| `objective_concentration_penalty_weight` | 0.28          | **0.24**        |
| `max_share_per_bet_type` / `_per_horse`  | 0.36 / 0.40   | **0.38 / 0.42** |
| `kelly_fraction`                         | 0.18          | **0.20**        |

**best 試行の構造・実現（@3,000 円・全 OOF）**:

| 指標       |        値 |
| ---------- | --------: |
| 平均点数   |  **6.03** |
| 予算消化   | **0.825** |
| 6〜10 点率 | **78.2%** |
| ROI        | **1.012** |
| Max DD     |     -0.89 |
| 購入レース |       216 |

JSON: `artifacts/monitoring/candidate_v3_tune_optuna_2stage_util85_20260602.json`

歴史的メモ: 当時 `v3_defaults` は trial 29 に更新した（後に or320・B へ変更）。

## 10. rebalance 格子（購入率・DD・ROI）

`score_rebalance=True`（購入率ソフト目標 28%・ROI≥1.0・DD -0.8 超で追加ペナルティ）で
`gate×util×slot×min_horses` 48 通りを実行。

| 知見          | 内容                                                            |
| ------------- | --------------------------------------------------------------- |
| gate 4 以下   | 購入 **422+** だが ROI **<1.0**・DD **~-1.05**                  |
| gate 5 維持   | 購入を大きく増やすと ROI が落ちる（ゲート品質のトレードオフ）   |
| `or_hit` 調整 | gate=5 のまま **320〜300** で DD 浅化・ROI 維持・購入 **+1〜2** |

**中間採用: `objective_or_hit_weight=320`**（のち B 仮反映で置換）

| 指標       | trial 29 (360) | **or320** |
| ---------- | -------------- | --------- |
| 購入レース | 216            | **217**   |
| ROI        | 1.012          | **1.016** |
| Max DD     | -0.89          | **-0.84** |
| 平均点数   | 6.03           | 6.02      |

JSON: `artifacts/monitoring/candidate_v3_tune_grid_rebalance_20260602.json`

## 11. 3 トラック格子（2026-06-02）

`uv run task analysis:tune-candidate-v3-grid-tracks`（rebalance スコア・ROI≥1.0）

JSON: `artifacts/monitoring/candidate_v3_tune_three_tracks_20260602.json`

### A. or_hit 軸（gate=5 固定）

| 採用（スコア最良） | or_hit=260, util=0.82 |
| ------------------ | --------------------- |
| 購入レース         | 216                   |
| ROI / DD           | 1.018 / **-0.85**     |

→ 現行 or320 と同程度の購入数で DD やや改善。

### B. gate4 + 期待利益フロア

| 指標                | スコア最良 (p2000) | **購入最大化 (p800)** |
| ------------------- | ------------------ | --------------------- |
| 購入レース          | 44                 | **250**               |
| ROI                 | 1.31               | **1.037**             |
| Max DD              | **-0.30**          | **-0.72**             |
| min_profit / or_hit | 2000 / 360         | **800 / 480**         |

→ 購入を増やすなら **gate=4 + min_total_expected_profit=800** が実用点（ROI≥1・DD は現行より浅い）。

正本: `CandidateTuningParams.v3_gate4_strict_track_best()`

### C. 週次 EV オフセット（全券種一括 shift）

| 採用       | ev_shift=**-0.01**, util=0.82 |
| ---------- | ----------------------------- |
| 購入レース | **221**                       |
| ROI / DD   | 1.015 / **-0.83**             |

緩和を強める（-0.04）と購入 **229** だが DD **-0.88** に悪化。

正本: `CandidateTuningParams.v3_ev_offset_track_best()`（shift=-0.03 は購入 226・DD -0.86）

## 12. v3_defaults 仮反映（トラック B）

`CandidateTuningParams.v3_defaults()` = `v3_gate4_strict_track_best()`（合議前の仮設定）。

| パラメータ                      | 値   |
| ------------------------------- | ---- |
| `min_tickets_gate`              | 4    |
| `min_total_expected_profit_jpy` | 800  |
| `objective_or_hit_weight`       | 480  |
| `ticket_slot_jpy`               | 340  |
| `budget_util_target`            | 0.82 |
| `scale_stakes_to_util_target`   | true |
| `ev_threshold_shift`            | 0    |

代替プロファイル（コード正本・比較用）: `v3_or_hit_track_best()` / `v3_ev_offset_track_best()`

## 13. 標準 vs v3 長期比較（2 窓・全 OOF）

4 戦術混在ではなく **標準 + v3 のみ** の拡張 BT。

```bash
uv run task analysis:build-standard-v3-longterm-comparison
```

証跡: [`standard_v3_longterm_comparison_20260602.md`](./standard_v3_longterm_comparison_20260602.md)

| 観点            | 標準          | v3（B 仮）        |
| --------------- | ------------- | ----------------- |
| 購入レース / 率 | 975 / 23%     | 250 / 6%          |
| ROI / Max DD    | 0.890 / -1.34 | **1.037 / -0.72** |
| Sharpe          | -1.52         | **0.45**          |

窓別: 2023_2024 は標準 ROI 優位、2024_2025 は v3 が ROI・DD とも優位。

JSON: `artifacts/monitoring/standard_v3_longterm_comparison_20260602.json`

## 14. 次

- 本番写像（`get_single_race_option_presets` / API）の設計と合議
- プロファイル確定後の `v3_defaults` 正本化
- 6〜10 点率向上が必要なら gate4 周辺の追加格子または `gate_reasons` 集計
