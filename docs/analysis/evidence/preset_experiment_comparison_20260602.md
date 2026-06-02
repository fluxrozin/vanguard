# プリセット実験比較（4 戦術 + 候補標準 v1）証跡

Status: **完了**（2026-06-02）  
計画: [`candidate_standard_experiment_plan_20260602.md`](./candidate_standard_experiment_plan_20260602.md) · 手順: [`candidate_standard_experiment_runbook_20260602.md`](./candidate_standard_experiment_runbook_20260602.md)

| ラン                      | JSON                                                                         |
| ------------------------- | ---------------------------------------------------------------------------- |
| 各プリセット正本予算      | `artifacts/monitoring/preset_experiment_comparison_20260602.json`            |
| 全プリセット 3,000 円揃え | `artifacts/monitoring/preset_experiment_comparison_budget3000_20260602.json` |

手順: [`candidate_standard_experiment_runbook_20260602.md`](./candidate_standard_experiment_runbook_20260602.md)

## 1. 実行条件

- OOF 窓: `2023_2024` + `2024_2025`（`artifacts/baseline/oof_predictions_*.csv`）
- 決済: `preset_backtest_milp_settlement/settlement_supplement_*.csv`
- TOML: `artifacts/portfolio_opt/best_portfolio_config.toml`
- 候補: `candidate_standard_v1`（3,000 円・多点目的・scale_stakes）

## 2. サマリ（正本予算）

| プリセット  | 平均点数 | 予算消化 | 6〜10点率 |       ROI | 券的中率 |    Max DD | n_bets |  予算 |
| ----------- | -------: | -------: | --------: | --------: | -------: | --------: | -----: | ----: |
| 標準        |     1.22 |     0.63 |      0.0% |     0.836 |     5.1% |     -3.00 |  1,778 | 5,000 |
| 保守        |     1.00 |     0.23 |      0.0% |     0.838 |    16.1% |     -3.81 |  2,938 | 3,000 |
| 分散        |     2.00 |     0.32 |      0.0% |     0.767 |    12.6% | **-7.99** |  4,022 | 5,000 |
| 積極        |     1.20 |     0.43 |      0.0% | **0.920** |    10.4% |     -2.74 |  2,934 | 5,000 |
| **候補 v1** | **3.45** |     0.35 | **14.4%** |     0.904 |    13.5% | **-1.25** |  4,032 | 3,000 |

## 3. サマリ（全プリセット 3,000 円揃え）

| プリセット  | 平均点数 | 予算消化 | 6〜10点率 |       ROI |    Max DD |
| ----------- | -------: | -------: | --------: | --------: | --------: |
| 標準        |     1.09 |     0.61 |      0.0% |     0.890 |     -1.34 |
| 保守        |     1.00 |     0.23 |      0.0% |     0.838 |     -3.81 |
| 分散        |     2.00 |     0.33 |      0.0% |     0.759 |     -5.04 |
| 積極        |     1.29 |     0.48 |      0.0% |     0.914 |     -2.12 |
| **候補 v1** | **3.45** |     0.35 | **14.4%** | **0.904** | **-1.25** |

候補は予算正本が 3,000 円のため **正本予算ランと数値同一**。

## 4. 解釈

### 4.1 設計目標（6〜10 点・満額）への距離

- **平均 3.45 点** — 4 戦術中最多だが、**6〜10 点の中心には未達**
- **6〜10 点レースは 14.4%** のみ
- **予算消化 0.35** — 満額（~0.85）には遠い。Kelly 上限 300 円 + scale 後も投資が伸びきらない

→ v1 は「標準より明確に多点」だが、**置換候補としての構造 KPI は未達**。`ticket_count_weight` / `kelly_max` / `or_hit` の探索が次段。

### 4.2 実現（OOF 決済）

- **候補 v1**: ROI **0.904**、DD **-1.25**（5 プリセット中 DD 最小）
- **標準（5,000 円）**: ROI 0.836、DD -3.00、点数 1.22
- **積極**: ROI **0.920**（最高）だが点数 1.20・DD -2.74
- **分散**: 多点 2.00 だが ROI 0.767・**DD -7.99 で最悪**

→ 本 OOF では **候補は標準より ROI・DD とも改善**するが、**積極 ROI には僅差で劣る**。採用ゲート（DD -20% / 複合 -30%）は全プリセットで形式的には通過しうるが、**分散の DD は要監視**。

### 4.3 3,000 円に標準を揃えた場合

- 標準 ROI **0.836 → 0.890**、点数 **1.22 → 1.09**（予算を下げても ROI 改善は OOF 特有の可能性あり）
- 候補との **点数差 3.45 vs 1.09** は予算以外の目的・賭け金設計の差

## 5. 判定（暫定）

| 項目                       | 結果                                                   |
| -------------------------- | ------------------------------------------------------ |
| 4 戦術との比較実験         | **完了**                                               |
| 多点（平均）               | **候補が最良**（3.45）だが 6〜10 未達                  |
| 満額                       | **未達**（0.35）                                       |
| 標準置換の実現面           | **候補は有望**（ROI↑ DD↓）だが **v2 チューニング必須** |
| 即本番 `standard` 差し替え | **非推奨**（構造 KPI 未達）                            |

## 6. 次アクション

1. 候補 v2: `ticket_count_weight`↑、`kelly_max`↓（例 250）、`scale_stakes` 後の **min spend floor** 検討
2. `run_single_race_opt_experiments` + 固定 `unified_opt` predictions で候補重み Optuna
3. 6〜10 点率・消化率を **採用ゲートの参考指標** に追加するか product で合議

## 7. 再現

```bash
uv run python scripts/build_preset_experiment_comparison.py \
  --output-path artifacts/monitoring/preset_experiment_comparison_20260602.json

uv run python scripts/build_preset_experiment_comparison.py \
  --normalize-budget-jpy 3000 \
  --output-path artifacts/monitoring/preset_experiment_comparison_budget3000_20260602.json
```
