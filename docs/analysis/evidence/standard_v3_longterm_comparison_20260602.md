# 現行標準 vs 候補 v3 長期 OOF 決済 BT 比較

Status: **完了**（2026-06-02）  
関連: [`candidate_v3_tune_20260602.md`](./candidate_v3_tune_20260602.md) · [`candidate_standard_experiment_runbook_20260602.md`](./candidate_standard_experiment_runbook_20260602.md)

## 1. 目的

4 戦術混在の比較（`preset_experiment_comparison_v3`）とは別に、**現行標準**と**候補 v3（`v3_defaults` = トラック B 仮）**だけを同一 OOF 上で長期決済 BT し、合算・窓別・月次・券種別など拡張指標を 1 枚の JSON に集約する。

## 2. 実装

| 項目           | パス                                                       |
| -------------- | ---------------------------------------------------------- |
| 集計・artifact | `src/vanguard/analysis/standard_v3_longterm_comparison.py` |
| CLI            | `scripts/build_standard_v3_longterm_comparison.py`         |
| taskipy        | `analysis:build-standard-v3-longterm-comparison`           |

## 3. 実行

```bash
uv run task analysis:build-standard-v3-longterm-comparison
```

| オプション               | 既定       | 説明               |
| ------------------------ | ---------- | ------------------ |
| `--normalize-budget-jpy` | 3000       | レース予算の正規化 |
| `--max-races-per-window` | 0          | 0 = 全レース       |
| `--write-md`             | 本ファイル | サマリ MD の上書き |
| `--no-md`                | —          | MD 出力を抑止      |

JSON: `artifacts/monitoring/standard_v3_longterm_comparison_20260602.json`

## 4. 比較定義（再現条件）

| 項目 | 内容                                                                                          |
| ---- | --------------------------------------------------------------------------------------------- |
| 生成 | `2026-06-02T13:00:03+00:00` · `standard_v3_longterm_v1`                                       |
| OOF  | `2023_2024` (2160 レース) + `2024_2025` (2038) = **4198**                                     |
| 予算 | **3000 円/レース**（全プリセット共通）                                                        |
| 標準 | 実験パイプライン `standard` · `enforce_tactic_gates=False` · selector **milp**                |
| v3   | `candidate_standard_v3` · gate4 + `min_total_expected_profit_jpy=800` + or480 · util **0.82** |

**注意**: 本番 MILP 経路（`build_preset_backtest_milp`）とは選抜・ゲートが異なる。採用判断は写像確定後に本番経路でも再検証すること。

Max DD は初期資本 10 万円比の**比率**（`methodology-and-metrics` の -0.20/-0.30 ゲートとは別スケール）。

## 5. 合算 KPI

| プリセット | 購入レース | 購入率 |       ROI |    的中率 |     Max DD | 平均点数 | 消化率 |    Sharpe |
| ---------- | ---------: | -----: | --------: | --------: | ---------: | -------: | -----: | --------: |
| 標準       |        975 |  0.232 |     0.890 |     0.054 |     -1.344 |     1.09 |  0.615 |    -1.518 |
| 候補 v3    |        250 |  0.060 | **1.037** | **0.126** | **-0.722** |     5.44 |  0.818 | **0.454** |

| 観点 | 所見                                                                                                |
| ---- | --------------------------------------------------------------------------------------------------- |
| 実現 | v3 は ROI・DD・Sharpe・的中率で優位。合算 `total_profit` は標準マイナス・v3 プラス（差分 +22 万円） |
| 購入 | v3 は購入率 **6%**（ゲート厳格化）。標準は **23%**                                                  |
| 構造 | v3 は 6〜10 点帯 **56%**・消化 **0.82**（§6 4 戦術比較と整合）                                      |

## 6. 窓別

### 2023_2024

| key                   | n_bet_races |       ROI |     Max DD | 購入率 |
| --------------------- | ----------: | --------: | ---------: | -----: |
| standard              |         559 | **1.067** |     -0.741 |  0.259 |
| candidate_standard_v3 |         131 |     0.905 | **-0.627** |  0.061 |

→ この窓のみ **標準の ROI が上**。v3 は DD が浅い。

### 2024_2025

| key                   | n_bet_races |       ROI |     Max DD | 購入率 |
| --------------------- | ----------: | --------: | ---------: | -----: |
| standard              |         416 |     0.652 | **-2.508** |  0.204 |
| candidate_standard_v3 |         119 | **1.184** | **-0.257** |  0.058 |

→ 後半窓で標準 DD が極端に悪化。v3 は ROI・DD とも良好。

## 7. v3 − standard 差分（主要）

| 指標          |    差分 |
| ------------- | ------: |
| roi           |  +0.147 |
| max_drawdown  |  +0.621 |
| purchase_rate |  -0.173 |
| n_bet_races   |    -725 |
| sharpe_ratio  |  +1.972 |
| total_profit  | +220880 |

- ROI 優位: **v3**
- DD 優位（大きい方が良）: **v3**

## 8. JSON 拡張フィールド

各 `presets[]` エントリに加え、以下を参照する。

| キー                                       | 内容                                           |
| ------------------------------------------ | ---------------------------------------------- |
| `monthly`                                  | 月次 ROI / DD / 連敗 / `monthly_positive_rate` |
| `by_bet_type`                              | 券種別 ROI・的中・シェア                       |
| `by_window`                                | 窓別（上記と同構造のネスト）                   |
| `comparison.delta_v3_minus_standard`       | 合算 KPI の差分                                |
| `profit_per_bet_race_jpy` · `sharpe_ratio` | レースあたり利益・日次 Sharpe                  |

## 9. 判定

| 区分                 | 判定                                                                |
| -------------------- | ------------------------------------------------------------------- |
| 長期 OOF（2 窓合算） | v3 は **実現・DD・Sharpe** で標準を上回る。購入は **約 1/4**        |
| 窓依存               | 2023_2024 は標準 ROI 優位。採用前に **期間ロバスト性** を合議で確認 |
| 本番差し替え         | **条件付き継続** — 写像・本番 MILP 経路の再 BT は未着手             |

## 10. 次

- [`candidate_v3_tune_20260602.md`](./candidate_v3_tune_20260602.md) §13 と同様、本番写像・プロファイル確定
- 購入率を上げる場合はトラック B の `min_total_expected_profit_jpy` 緩和またはトラック A/C の再評価
