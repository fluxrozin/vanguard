# 候補標準 v3 チューニング証跡

Status: **完了**（2026-06-02）  
計画: [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md) §7

## 1. 実装

| 項目             | パス                                                                               |
| ---------------- | ---------------------------------------------------------------------------------- |
| チューニング正本 | `src/vanguard/analysis/experimental_preset_candidate.py` (`CandidateTuningParams`) |
| 試行実行・スコア | `src/vanguard/analysis/candidate_v3_tuning.py`                                     |
| CLI              | `scripts/tune_candidate_standard_v3.py`                                            |

## 2. 実行

```bash
uv run task analysis:tune-candidate-v3-baseline
uv run task analysis:tune-candidate-v3-grid-quick
uv run task analysis:tune-candidate-v3-optuna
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

## 6. 4 戦術 + v3（全 3,000 円）

JSON: `artifacts/monitoring/preset_experiment_comparison_v3_20260602.json`

| プリセット  | 平均点数 | 消化 | 6〜10 点率 |       ROI |    Max DD |
| ----------- | -------: | ---: | ---------: | --------: | --------: |
| **候補 v3** | **6.04** | 0.60 |  **78.7%** | **1.012** | **-0.71** |
| 積極        |     1.29 | 0.48 |         0% |     0.914 |     -2.12 |
| 標準        |     1.09 | 0.61 |         0% |     0.890 |     -1.34 |
| 分散        |     2.00 | 0.33 |         0% |     0.759 |     -5.04 |
| 保守        |     1.00 | 0.23 |         0% |     0.838 |     -3.81 |

## 7. 判定（§1.3 再評価）

| 区分                        | 判定                                                           |
| --------------------------- | -------------------------------------------------------------- |
| 構造（6〜10 点・消化 0.85） | **平均点数は達成**（6.04）。消化 0.60 は **未達**（0.85 目標） |
| 実現                        | ROI・DD は **積極・標準より良好**（同一 3,000 円比較）         |
| 購入レース数                | v2 より **絞られる**（216 vs 1348）。ゲート・slot の影響       |
| 本番 `standard` 差し替え    | **条件付き継続** — 消化・購入率・本番写像を合議後              |

## 8. 次

- 消化 0.85 寄せ: `scale_stakes` 後の目標利用率フロア、または slot/Kelly の第 2 ラウンド
- `candidate_v3_tune` の best を `preset_experiment` 正本として固定済み — 変更時は §5 の JSON を再参照
