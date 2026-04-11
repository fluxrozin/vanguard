# P4-4 段階 2（組み合わせ）・A0 fair baseline メタ・8 券種ポートフォリオ プロキシ（2026-04-10〜11）

`methodology-and-metrics.md` §5.3.2 の **段階 2** と、段階 1b の **単列 fair_compare メタ鎖**に **A0 ベースライン（`--include-baseline`）** を同条件で 1 本足した結果、および **`predictions.csv` を入力とする 8 券種 `portfolio_simulator` プロキシ**（baseline・単列代表・**段階 2 の 3 組み合わせ**＝計 5 条件）を 1 枚に集約する。

## 必須 1 行（T4-5）

> **相関注意**: テキスト由来列の間に強い相関がある場合、単列 ablation は**相互作用を過小評価**しうる。段階 2 の結果を優先し、単列結果のみで本番採否しないこと。

## 正本ポリシー（Stage1・`min_bets=150`）

- **`min_bets` 閾値は 150 のまま緩和しない**。
- 固定 3 組（`c01` / `c02` / `c03`）について、**Stage1 ゲート（§3.1 系）の PASS を再現する `profitability_runner` 用 TOML 正本**は **`configs/backtest/p44_stage2_high_n_cell/`** の 3 本（`ev=0.30`・スリッページ **3%** の 1x1）とする。運用・spec 上の索引は `methodology-and-metrics.md` **§5.3.2**（段階 2 補足）・**§5.3.4** 項 5。
- 下記 §1 表のフルグリッド Run は **探索記録**として残す（`selection_score` 最大セルが件数不足で FAIL）。**「3 組とも Stage1 で不可」という意味ではない**（§1.5）。

## 1. 段階 2（固定 3 組・枚数上限）

- **ジェネレータ**: `uv run task analysis:generate-p44-stage2-combination-configs`（実体: `scripts/generate_p44_stage2_combination_configs.py`）。
- **manifest 正本**: `configs/backtest/generated_p44_sc_ablation_stage2/manifest.csv`（`*.toml` は `.gitignore` 想定で、manifest から再生成可能）。

| combo_id                  | 同時に落とす列（`structured_comment_keep_features` から除外）   | Stage1 Run（`run_meta.json`）                                                                                    | `decision` / `reasons`（§3.1 系） |
| ------------------------- | --------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- | --------------------------------- |
| `c01_equipment_rest`      | `sc_equipment_change`, `sc_rest_context_ord`                    | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest/20260410-205910/run_meta.json`      | FAIL — 件数不足: 111 < 150        |
| `c02_prev_excuse_pair`    | `sc_prev_excuse`, `sc_prev_excuse_type_ord`                     | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair/20260410-211235/run_meta.json`    | FAIL — 件数不足: 106 < 150        |
| `c03_equipment_rest_gate` | `sc_equipment_change`, `sc_rest_context_ord`, `sc_gate_concern` | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate/20260410-212208/run_meta.json` | FAIL — 件数不足: 101 < 150        |

- **運用上の注意**: 各 `profitability_runner` 完走後、**`artifacts/models` の canonical Stage1 が最終ランで上書き**されうる。本番整合が必要なら、採用確定 Run の `models` を復元し API を再起動する（`operations-guide.md` O3 等）。

### 1.1 Stage1 感度: `[strategy].ev_thresholds` の下端拡張（0.26, 0.28 追加）

**仮説**: 段階 2 の FAIL が **グリッド最下端が高すぎて件数が足りない**だけなら、`ev_thresholds` に低い閾値を足すと `min_bets` が改善しうる。

**変更（1 次元のみ）**: ベースは各 `c01` / `c02` / `c03` と同一。`ev_thresholds` を `[0.30, …, 0.40]`（6 点）から **`[0.26, 0.28, 0.30, …, 0.40]`（8 点）** に変更した TOML を `configs/backtest/p44_stage2_ev_threshold_low_extend/*_ev_lo2.toml` に置いた。

**実行**: `uv run python -m vanguard.analysis.profitability_runner --config <path> --output-root artifacts/backtest`（DB 要）。

| Run（`run_meta.json`）                                                                                   | `decision` | `reasons`（抜粋）       |
| -------------------------------------------------------------------------------------------------------- | ---------- | ----------------------- |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_ev_lo2/20260410-234329/run_meta.json`      | FAIL       | 件数不足: **111** < 150 |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev_lo2/20260410-235317/run_meta.json`    | FAIL       | 件数不足: **106** < 150 |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_ev_lo2/20260411-000353/run_meta.json` | FAIL       | 件数不足: **101** < 150 |

**結論**: **件数は元の段階 2 本番グリッド（§1 表）と同一**である。よって、少なくとも **「最良シナリオ」選択が weighted スコアで行われる現行ロジックでは**、下端 2 点を足しただけでは **受理シナリオが低 EV 側に移らず**、`min_bets` 不足は解消しない。**§1.2 / §1.3** で `min_odds` とスリッページ列を触っても件数は不変であったため、さらに件数を稼ぐには **閾値帯の強制・加重選択の変更・`min_bets` またはゲート設計の見直し**等が必要である。

**設定の `load_config`**: `tests/unit/test_p45_profitability_toml_load.py` の `test_p44_stage2_ev_lo2_profitability_toml_loads` で検証する。

### 1.2 Stage1 感度: `[strategy].min_odds` のみ 2.9776 → 2.50

**仮説**: オッズ下限が厳しく、取引候補が足りず `min_bets` に届かないなら、`min_odds` を下げると件数が増えうる。

**変更（1 次元のみ）**: ベースは各 `c01` / `c02` / `c03` と同一（`ev_thresholds` は **6 点のまま**）。`min_odds` のみ **2.50** に変更した TOML を `configs/backtest/p44_stage2_min_odds_sensitivity/*_min_odds_250.toml` に置いた。

**実行**: `uv run python -m vanguard.analysis.profitability_runner --config <path> --output-root artifacts/backtest`（DB 要）。

| Run（`run_meta.json`）                                                                                         | `decision` | `reasons`（抜粋）       |
| -------------------------------------------------------------------------------------------------------------- | ---------- | ----------------------- |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_min_odds_250/20260411-001919/run_meta.json`      | FAIL       | 件数不足: **111** < 150 |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_min_odds_250/20260411-002958/run_meta.json`    | FAIL       | 件数不足: **106** < 150 |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_min_odds_250/20260411-004017/run_meta.json` | FAIL       | 件数不足: **101** < 150 |

**結論**: **件数は §1 表・§1.1 と再び同一**である。現行の最良シナリオ選択下では **`min_odds` を 2.50 まで下げても受理セルは変わらない**（少なくとも本 3 組み合わせ・本グリッドではオッズ下限が件数のボトルネックではない）。

**設定の `load_config`**: `test_p44_stage2_min_odds_250_profitability_toml_loads` で検証する。

### 1.3 Stage1 感度: `odds_slippage_rates` に **0.04** を追加（5 点 → 6 点）

**仮説**: スリッページ列が粗いと、最良シナリオの探索が特定の率に固定され、件数評価に影響しうる。

**変更（1 次元のみ）**: ベースは各 `c01` / `c02` / `c03` と同一。`odds_slippage_rates` を **`[0.0, 0.01, 0.02, 0.03, 0.05]`** から **`[0.0, 0.01, 0.02, 0.03, 0.04, 0.05]`** に変更した TOML を `configs/backtest/p44_stage2_slippage_extend/*_slip004.toml` に置いた。

**実行**: `uv run python -m vanguard.analysis.profitability_runner --config <path> --output-root artifacts/backtest`（DB 要）。

| Run（`run_meta.json`）                                                                                    | `decision` | `reasons`（抜粋）       |
| --------------------------------------------------------------------------------------------------------- | ---------- | ----------------------- |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_slip004/20260411-005432/run_meta.json`      | FAIL       | 件数不足: **111** < 150 |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_slip004/20260411-010456/run_meta.json`    | FAIL       | 件数不足: **106** < 150 |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_slip004/20260411-011540/run_meta.json` | FAIL       | 件数不足: **101** < 150 |

**結論**: **件数は §1 表および §1.1〜§1.2 と再び同一**である。受理シナリオは **3% と 5% の間に 4% を足しただけでは移らない**（現行の加重選択では、当該グリッド上の最良セルが従来と同じ `(ev, slippage)` に留まる）。

**設定の `load_config`**: `test_p44_stage2_slip004_profitability_toml_loads` で検証する。

### 1.4 Stage1 探索: `min_bets` 緩和と `best_selection_*` の件数寄せ

**目的**: §1〜§1.3 で **受理シナリオの `(ev, slippage)` が不変**だったことに対し、(A) **ゲート閾値**と (B) **最良シナリオの加重**のどちらがボトルネックに効くかを切り分ける。**本番の `min_bets=150` とは切り離した探索**である。

**TOML**: `configs/backtest/p44_stage2_gate_explore/`（いずれも段階 2 の c01 / c02 / c03 と同一のモデル・戦略グリッド）。

#### 1.4.1 `min_bets` のみ **100**（他は本番相当）

| Run（`run_meta.json`）                                                                                       | `decision` | `reasons` |
| ------------------------------------------------------------------------------------------------------------ | ---------- | --------- |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_minbets100/20260411-013250/run_meta.json`      | **PASS**   | （空）    |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_minbets100/20260411-015138/run_meta.json`    | **PASS**   | （空）    |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_minbets100/20260411-023050/run_meta.json` | **PASS**   | （空）    |

**解釈**: 段階 2 の 3 本について、§1 の **FAIL は `min_bets` 閾値が主因**であり、同じ最良シナリオでも **ROI / DD / 3% スリッページ系の他条件は PASS ラインを満たしている**。本番採否に `min_bets` をどう置くかは `methodology-and-metrics.md` §3.1・運用ゲートに委ねる。

#### 1.4.2 `best_selection_roi/drawdown/bets` を **0.60 / 0.20 / 0.20**（`min_bets` は 150 のまま）

| Run（`run_meta.json`）                                                                                        | `decision` | `reasons`（抜粋）       |
| ------------------------------------------------------------------------------------------------------------- | ---------- | ----------------------- |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_sel_bets020/20260411-025721/run_meta.json`      | FAIL       | 件数不足: **111** < 150 |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_sel_bets020/20260411-033903/run_meta.json`    | FAIL       | 件数不足: **106** < 150 |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_sel_bets020/20260411-035137/run_meta.json` | FAIL       | 件数不足: **101** < 150 |

**解釈**: **件数寄りの加重（bets=0.20）でも選ばれるシナリオは §1 と同一**である。グリッド上で「より多く賭けるセル」がスコアで上回るほどにはなっておらず、**件数を増やすには閾値・グリッド・強制シナリオ等の別手段**が必要である。

**設定の `load_config`**: `test_p44_stage2_gate_explore_profitability_toml_loads`（当ディレクトリ 6 本）で検証する。

### 1.5 件数を増やす「別設定」の探し方（メカニズム・具体例）

#### なぜフルグリッドで FAIL しうるか

`profitability_runner` は **全 `(ev_threshold, odds_slippage_rate, bet_type)` セル**を評価したうえで、**`selection_score` が最大の 1 セルだけ**を「最良」として `report` / ゲート判定に使う（実装: `profitability_runner.py` の `run` 内ループと `_judge_acceptance`）。  
そのため **別セルは `min_bets`・ROI を満たしていても**、スコアが負けると **最良セルだけが件数不足**で全体 FAIL になる。

#### 既存 Run から候補セルを掘る（再学習不要の下見）

完走済み Run の **`scenario_summary.csv`** を用いる。

```bash
uv run python -c "
import pandas as pd
df = pd.read_csv('artifacts/backtest/<run_dir>/scenario_summary.csv')
ok = df[(df['n_bets'] >= 150) & (df['roi'] >= 1.03)]
print(ok.sort_values('n_bets', ascending=False).head(15))
"
```

`min_roi` / `max_drawdown` / `min_roi_under_slippage_3pct` 用の **3% スリッページ行**が `scenario_df` に存在する必要があるため、**1x1 グリッドにする場合は `odds_slippage_rates` に 0.03 を含める**（含めないと `roi_slippage_3pct` が 0 のままになり 3% 系ゲートで FAIL しうる）。

#### ノブ一覧（件数増の方向）

| 手段                                         | 効き方                                          | 本プロジェクトでの位置づけ                                                                                                                    |
| -------------------------------------------- | ----------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| **(ev, slippage) を下げる / 緩いセルに固定** | `ev_adj > threshold` の候補が増える             | **§1.5 の推奨**。`scenario_summary` で「ゲート可＆件数大」を選び **1x1 または CLI `--single-ev-threshold` + `--single-slippage-rate`** で固定 |
| **`max_bets_per_race` を 1→2**               | 同一レースで複数頭が閾値超えなら件数が増えうる  | 現行は 1。モデル・リスク方針とセットで検討                                                                                                    |
| **`min_odds` 低下 / `max_odds` 拡大**        | 候補母集団が変わる                              | §1.2 では件数は不変だったが、別モデルでは有効な場合あり                                                                                       |
| **`min_bets` 閾値の緩和**                    | ゲートのみ緩む（件数そのものは変わらない）      | §1.4.1 の探索用                                                                                                                               |
| **`best_selection_*_weight` の極端化**       | 理論上は高件数セルに寄りうるが、§1.4.2 では不変 | ROI 優位セルが強すぎると動かない                                                                                                              |

#### 実装例: 1x1 セル `(ev=0.30, slippage=0.03)`（`configs/backtest/p44_stage2_high_n_cell/`）

段階 2 の **既存フルグリッド Run** の `scenario_summary` に基づき、**同一モデル・同一期間**で `ev_thresholds = [0.30]`、`odds_slippage_rates = [0.03]` のみとした TOML を 3 本置き、`profitability_runner` を再実行した。

| Run（`report.md` 抜粋）                                                                            | `decision` | `best_n_bets` |
| -------------------------------------------------------------------------------------------------- | ---------- | ------------- |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest_ev030_slip003/20260411-051139/`      | **PASS**   | **240**       |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair_ev030_slip003/20260411-052200/`    | **PASS**   | **236**       |
| `.../unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate_ev030_slip003/20260411-053210/` | **PASS**   | **225**       |

**注意**: これは **「高 ROI の (0.40, 5%) を選ばず、件数とゲートのバランスが取れたセルを明示的に採用する」**設定である。本番採否は `methodology-and-metrics.md` §3.1・§5.3.4 およびポートフォリオ・メタ側の評価とセットで判断すること。

**設定の `load_config`**: `test_p44_stage2_high_n_cell_profitability_toml_loads`（3 本）で検証する。

## 2. メタ鎖（`fair_compare`）— 単列 11 本 + baseline + 段階 2 3 本

- **コマンド例**:

```bash
uv run python scripts/p44_run_ablation_meta_chain.py \
  --manifest configs/backtest/generated_p44_sc_ablation_stage2/manifest.csv \
  --include-baseline \
  --fair-compare
```

- **`--include-baseline`**: `unified_opt_best_t67_fsd21` の **最新タイムスタンプ**の `predictions.csv` を入力に `build_meta_dataset` → `meta_model_runner` を**先に**実行する。当時の実環境では `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194420/predictions.csv` が選ばれた（ディレクトリ名のソートで「最新」判定。**194411 ではない**点に注意）。
- **比較上の注意**: `fair_compare=true` の Run は週次推奨オフ等の条件が揃うが、**従来の A0 メタ Run（`fair_compare=false`）とは数値を直接比較しない**（単列・段階 2 間の相対比較用）。詳細は [`p44_sc_ablation_meta_proximate_20260411.md`](p44_sc_ablation_meta_proximate_20260411.md)。

### 2.1 `fair_compare=true` の `run_meta.json` 要約（`artifacts/meta_model/p44_sc_ablation_chain/`）

| run_name（短縮表示）                                | `n_features` | `mean_mae` | `mean_pr_auc` | `best_roi_proxy_corrected` |
| --------------------------------------------------- | -----------: | ---------: | ------------: | -------------------------: |
| `meta_p44_baseline_unified_opt_best_t67_fsd21_fair` |           58 |   0.562292 |      0.291369 |                   0.618182 |
| `..._p44_drop_sc_body_mention_ord`                  |           60 |   0.562351 |      0.291782 |                   0.566667 |
| `..._p44_drop_sc_confidence`                        |           60 |   0.562332 |      0.298548 |                   0.523077 |
| `..._p44_drop_sc_equipment_change`                  |           60 |   0.562473 |      0.292587 |                   0.693333 |
| `..._p44_drop_sc_fit_mention_ord`                   |           60 |   0.562112 |      0.296607 |                   0.566667 |
| `..._p44_drop_sc_gate_concern`                      |           60 |   0.562362 |      0.291939 |                   0.523077 |
| `..._p44_drop_sc_health_concern`                    |           60 |   0.562648 |      0.289391 |                   0.523077 |
| `..._p44_drop_sc_improvement`                       |           60 |   0.562584 |      0.290726 |                   0.453333 |
| `..._p44_drop_sc_prev_excuse`                       |           60 |   0.562327 |      0.294362 |                   0.600000 |
| `..._p44_drop_sc_prev_excuse_type_ord`              |           60 |   0.562265 |      0.294874 |                   0.400000 |
| `..._p44_drop_sc_rest_context_ord`                  |           60 |   0.562547 |      0.289692 |                   0.650000 |
| `..._p44_drop_sc_temperament_concern`               |           60 |   0.562168 |      0.297450 |                   0.523077 |
| `..._p44_stage2_c01_equipment_rest_fair`            |           60 |   0.562396 |      0.293714 |                   0.485714 |
| `..._p44_stage2_c02_prev_excuse_pair_fair`          |           60 |   0.562351 |      0.293747 |                   0.755556 |
| `..._p44_stage2_c03_equipment_rest_gate_fair`       |           60 |   0.562130 |      0.298535 |                   0.618182 |

個別のタイムスタンプ付きパスは `meta_p44_*/*/run_meta.json` を参照する（例: baseline は `.../meta_p44_baseline_unified_opt_best_t67_fsd21_fair/20260410-214014/`）。

## 3. 8 券種ポートフォリオ プロキシ（`predictions.csv` 入力）

- **タスク**: `uv run task analysis:p44-portfolio-from-predictions`（実体: `scripts/run_p44_portfolio_from_predictions.py`）。
- **設定**: `artifacts/portfolio_opt/best_portfolio_config.toml` と `artifacts/models` の券種校正を利用。`race_date` は **`--split-date`（既定 `2025-08-01`）** で early / late（`p44_early` / `p44_late`）に分割し、`portfolio_simulator.simulate_windows` を実行する。
- **5 条件**（同一スクリプト・§3.1 は **`--split-date` 既定 `2025-08-01`**）:

| ラベル           | 入力 `predictions.csv`                                                                                             | 出力ルート `portfolio_out/`                                       |
| ---------------- | ------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------- |
| `baseline`       | `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194420/predictions.csv`                                    | `artifacts/portfolio_opt/p44_proxy/baseline/portfolio_out/`       |
| `drop_equipment` | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_equipment_change/20260410-164226/predictions.csv`       | `artifacts/portfolio_opt/p44_proxy/drop_equipment/portfolio_out/` |
| `stage2_c01`     | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c01_equipment_rest/20260410-205910/predictions.csv`      | `artifacts/portfolio_opt/p44_proxy/stage2_c01/portfolio_out/`     |
| `stage2_c02`     | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c02_prev_excuse_pair/20260410-211235/predictions.csv`    | `artifacts/portfolio_opt/p44_proxy/stage2_c02/portfolio_out/`     |
| `stage2_c03`     | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_stage2_c03_equipment_rest_gate/20260410-212208/predictions.csv` | `artifacts/portfolio_opt/p44_proxy/stage2_c03/portfolio_out/`     |

### 3.1 `portfolio_metrics.csv` 要約（既定 `--split-date=2025-08-01`）

| 条件           | 窓          | `roi_slippage_3pct` | `sharpe_ratio` | `total_profit` | `skip_rate` |
| -------------- | ----------- | ------------------: | -------------: | -------------: | ----------: |
| baseline       | `p44_late`  |               1.383 |          6.106 |          45531 |       0.656 |
| baseline       | `p44_early` |               1.299 |          6.521 |         174590 |       0.472 |
| drop_equipment | `p44_late`  |               1.399 |          6.023 |          46520 |       0.660 |
| drop_equipment | `p44_early` |               1.269 |          5.465 |         155325 |       0.475 |
| stage2_c01     | `p44_late`  |               1.255 |          4.221 |          31004 |       0.656 |
| stage2_c01     | `p44_early` |               1.293 |          6.050 |         171468 |       0.472 |
| stage2_c02     | `p44_late`  |               1.266 |          4.539 |          32371 |       0.652 |
| stage2_c02     | `p44_early` |               1.290 |          6.085 |         169869 |       0.472 |
| stage2_c03     | `p44_late`  |               1.217 |          3.577 |          25397 |       0.653 |
| stage2_c03     | `p44_early` |               1.252 |          5.256 |         145359 |       0.472 |

※ `total_profit` / `turnover` はスクリプト既定のベット単位に依存する。**週次パイプライン全体や P0-A ゲートは含まない**プロキシである。

### 3.2 分割感度（`--split-date=2025-04-01`）

**目的**: §3.1 の early/late 境界を前倒しし、**late に 2025-04-01〜test_end の長いレンジ**を載せたときも、段階 2 の相対劣化が再現するかを見る。

- **コマンド**: §3.1 と同一の 5 本の `predictions.csv` に対し、`--split-date 2025-04-01` を指定。
- **出力ルート**: `artifacts/portfolio_opt/p44_proxy_split20250401/<ラベル>/portfolio_out/`（各 `p44_portfolio_proxy_meta.json` に `n_rows_early` / `n_rows_late` を記録）。
- **baseline の行数例**（同一 CSV）: `n_rows_early=80517`, `n_rows_late=47961`（`race_date < 2025-04-01` を early とする）。

| 条件           | 窓          | `roi_slippage_3pct` | `sharpe_ratio` | `total_profit` | `skip_rate` |
| -------------- | ----------- | ------------------: | -------------: | -------------: | ----------: |
| baseline       | `p44_late`  |               1.337 |          5.736 |          62669 |       0.641 |
| baseline       | `p44_early` |               1.304 |          6.786 |         157452 |       0.445 |
| drop_equipment | `p44_late`  |               1.341 |          5.573 |          62111 |       0.645 |
| drop_equipment | `p44_early` |               1.273 |          5.623 |         139733 |       0.448 |
| stage2_c01     | `p44_late`  |               1.266 |          4.580 |          49887 |       0.643 |
| stage2_c01     | `p44_early` |               1.294 |          6.181 |         152585 |       0.443 |
| stage2_c02     | `p44_late`  |               1.309 |          5.027 |          58348 |       0.638 |
| stage2_c02     | `p44_early` |               1.278 |          6.098 |         143892 |       0.445 |
| stage2_c03     | `p44_late`  |               1.196 |          3.357 |          36116 |       0.637 |
| stage2_c03     | `p44_early` |               1.264 |          5.630 |         134640 |       0.446 |

**読み方**: **絶対値は §3.1 と窓定義が異なるため直比較しない**。**`p44_late` において段階 2 の 3 本が baseline より `roi_slippage_3pct`・`sharpe_ratio` で低い**という相対関係は維持される（悪化の大きさは引き続き **c03 が最大**）。`drop_equipment` は本分割では late の ROI が baseline に近い一方、`sharpe_ratio` はやや低い。

## 4. 本番 baseline との Stage1 比較（載せ替え前）

**目的**: 現行本番近似の Stage1（`unified_opt_best_t67_fsd21.toml`・`structured_comment_ablation = "sc_only"`・**フル戦略グリッド**）と、**正本ポリシー**の `p44_stage2_high_n_cell`（列組み合わせごとに `custom` keep・**1x1** `ev=0.30` / **slippage=3%**）を、**同一 `[period]`・`min_bets=150`** のもとで並べる。

### 4.1 比較上の注意（必読）

- **戦略セルが一致しない**: baseline は `report` 上の最良が **`ev=0.38`・スリッページ 1%**（`selection_score` によりグリッドから選択）。`high_n_cell` は **意図的に `0.30` / 3% に固定**している。よって **`best_roi` や `best_sharpe_ratio` の数値は「モデル差」と「閾値・スリッページ差」が混ざる**。
- **モデル差**: `high_n_cell` は段階 2 の **列落とし**（`structured_comment_keep_features`）を含む。baseline は **`sc_only` 全列**。
- **下表の解釈**: 「ゲートに通ったか・同じセルで何枚賭けたか」を並べる。**本番にそのまま載せ替える場合**は、週次・推奨ロジック側の **EV 閾値・スリッページ前提**も `0.30` / 3% 相当へ揃える必要が出うる（別途合議）。

### 4.2 Stage1 サマリ（`profitability_runner`・各 `report.md` Summary 由来）

| 条件                  | TOML / Run                                                                                                            | `[model]` テキスト列                            | 戦略グリッド | `decision` | 最良 `ev` / slip | `best_roi` | `roi_slippage_3pct` | `best_n_bets` | `best_max_drawdown` | `best_sharpe_ratio` |
| --------------------- | --------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- | ------------ | ---------- | ---------------- | ---------: | ------------------: | ------------: | ------------------- | ------------------: |
| **本番近似 baseline** | `configs/backtest/unified_opt_best_t67_fsd21.toml` → `artifacts/backtest/unified_opt_best_t67_fsd21/20260407-194411/` | `sc_only`                                       | フル（6×5）  | PASS       | 0.38 / 1%        |      1.165 |               1.150 |           173 | −0.1%               |               1.749 |
| **c01** `high_n_cell` | `.../p44_stage2_high_n_cell/..._c01_..._ev030_slip003.toml` → `.../20260411-051139/`                                  | `custom`（装備・休み明け 2 列除外）             | 1x1          | PASS       | 0.30 / 3%        |      1.100 |               1.100 |           240 | −0.2%               |               1.181 |
| **c02** `high_n_cell` | `..._c02_...` → `.../20260411-052200/`                                                                                | `custom`（前走言い訳 2 列除外）                 | 1x1          | PASS       | 0.30 / 3%        |      1.135 |               1.135 |           236 | −0.2%               |               1.599 |
| **c03** `high_n_cell` | `..._c03_...` → `.../20260411-053210/`                                                                                | `custom`（装備・休み明け・ゲート懸念 3 列除外） | 1x1          | PASS       | 0.30 / 3%        |      1.063 |               1.063 |           225 | −0.2%               |               0.741 |

### 4.3 Walk-Forward 校正 logloss（各 Run の `fold_summary.csv`・全 fold 平均）

`logloss_calibrated` を fold 単位で算術平均した（fold 数はいずれも 15）。

| 条件              | `mean_logloss_calibrated`（15 folds） |
| ----------------- | ------------------------------------: |
| baseline          |                              0.205851 |
| c01 `high_n_cell` |                              0.205915 |
| c02 `high_n_cell` |                              0.205909 |
| c03 `high_n_cell` |                              0.205840 |

**読み方**: **予測品質（logloss）はいずれもベースラインと同桁で、差は極小**である。載せ替え判断は **列削減の運用メリット**と、§4.1 のとおり **戦略セル（閾値・スリッページ）を本番でどう揃えるか**、および §3 の **ポートフォリオ プロキシ上の相対劣化（特に c03）**を併せて検討する。

### 4.4 候補の整理（数値のみ・合議用メモ）

- **採用進行（2026-04-11）**: **c02** を本番差し替え候補として **`feature-selection-protocol.md` §3.4 A〜D** まで進めた記録は [`p44_c02_adoption_section34_20260411.md`](p44_c02_adoption_section34_20260411.md)・`results-history.md` **§6.7**。
- **ROI・夏普を重視しつつ列を減らす**: **c02**（`best_roi` 1.135・`best_sharpe_ratio` 1.599）が **c01 / c03 の中間的**に見える。
- **c03**: Stage1 ではゲート **PASS** だが **`best_sharpe_ratio` が低く**、§3 のポートフォリオ プロキシでも **baseline からの乖離が大きい**記録がある。本番優先度は下げて検証を続ける選択肢あり。
- **baseline 維持**: 現行の **高 ROI・高夏普・`sc_only`** を優先するなら、**載せ替えない**線も整合する（列削減は別トラックで継続）。

## 5. 所見（短文）

- **本番載せ替え前の数値並べ**: **§4**（baseline vs `high_n_cell`・戦略セル差の注意・logloss・候補メモ）。**c02 採用の §3.4 進行（メタ鎖 A〜D）**は [`p44_c02_adoption_section34_20260411.md`](p44_c02_adoption_section34_20260411.md)・`results-history.md` **§6.7**。
- Stage1 の **§3.1 系ゲート**では、**ジェネレータのフルグリッド**では 3 組み合わせはいずれも **FAIL（min_bets）** である一方、**`min_bets=150` 維持の正本 TOML（`p44_stage2_high_n_cell`）**では 3 本とも **PASS**（「正本ポリシー」）。**メタ鎖（fair）**では `mean_pr_auc` や `best_roi_proxy_corrected` に差が出る。採否は **§5.3.4・運用ゲート**に委ね、本証跡は再現パスと数値の固定に留める。
- **§1.1**: `ev_thresholds` を下端で拡張しても **選ばれたシナリオの件数は変わらず**、FAIL の主因が「グリッドに 0.26/0.28 が無いこと」だけではないことを示す。
- **§1.2**: `min_odds` を 2.50 に下げても **件数は同一**であり、ボトルネックがオッズ下限だけでもないことを示す。
- **§1.3**: `odds_slippage_rates` に 0.04 を足しても **件数は同一**であり、スリッページ列の解像度不足だけが原因ではないことを示す。
- **§1.4**: **`min_bets=100` にすると 3 本とも PASS**（他ゲートは満たす）一方、**`best_selection` を件数寄りにしても選ばれるセルは変わらず FAIL** である。段階 2 の Stage1 表現上のブロッカーは **閾値 150 の `min_bets`** に集約され、加重だけではシナリオが動かない。
- **§1.5**: フルグリッドでは **スコア最大セルが (0.40, 5%) で件数不足**だが、`scenario_summary` 上は **(0.30, 3%) 付近に件数 200 台かつゲート可のセルが存在**する。**1x1 でそのセルに固定**すれば 3 本とも **PASS・`best_n_bets` 225〜240** となる（`p44_stage2_high_n_cell/`）。
- ポートフォリオ プロキシでは **段階 2 の 3 組み合わせすべてで `p44_late` において `roi_slippage_3pct` と `sharpe_ratio` が baseline より劣化**する（劣化の大きさは **c03 ≥ c01 ≳ c02** の順に見える）。**`p44_early`** ではいずれも baseline に近いが、**c03 は `sharpe_ratio` がやや低い**。解釈には窓依存とオッズ・MILP 条件の固定を併記する。
- **`--split-date` を `2025-04-01` に変えた感度（§3.2）**でも、late における **段階 2 対 baseline の劣化パターンは同方向**である。境界の取り方だけで符号が反転する状況にはなっていない。

## 改訂履歴

| 日付       | 内容                                                                                                                                                                                                                  |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-11 | 初版（段階 2・baseline メタ・ポートフォリオ 3 条件の集約）                                                                                                                                                            |
| 2026-04-11 | 段階 2 **c02 / c03** の `analysis:p44-portfolio-from-predictions` を追加し 5 条件比較に拡張                                                                                                                           |
| 2026-04-11 | ポートフォリオ **`--split-date=2025-04-01` 感度**（`p44_proxy_split20250401/`）と §3.2・所見追記                                                                                                                      |
| 2026-04-11 | §1.1: `ev_thresholds` 8 点化（`*_ev_lo2.toml`）の `profitability_runner` 再実行・`load_config` テスト追加                                                                                                             |
| 2026-04-11 | §1.2: `min_odds=2.50`（`*_min_odds_250.toml`）の再実行・`load_config` テスト追加                                                                                                                                      |
| 2026-04-11 | §1.3: `odds_slippage_rates` に 0.04 追加（`*_slip004.toml`）の再実行・`load_config` テスト追加                                                                                                                        |
| 2026-04-11 | §1.4: `p44_stage2_gate_explore/`（`min_bets=100`・`best_selection` 件数寄り）の再実行・`load_config` テスト追加                                                                                                       |
| 2026-04-11 | §1.5: 件数増の考え方・`p44_stage2_high_n_cell/`（1x1 ev=0.30 slip=0.03）3 本 PASS の記録・`load_config` テスト追加                                                                                                    |
| 2026-04-11 | **`min_bets=150` 維持下の Stage1 正本**を `p44_stage2_high_n_cell/` に固定し、`methodology-and-metrics.md` §5.3.2・§5.3.4・バックログ・`future-work-track`・`operations-guide` に反映。「正本ポリシー」節・所見の整合 |
| 2026-04-11 | **§4**: 本番 `unified_opt_best_t67_fsd21` と `p44_stage2_high_n_cell`（c01〜c03）の Stage1 比較表・logloss 平均・載せ替え前の注意。所見を §5 に繰り下げ                                                               |
| 2026-04-11 | **c02 採用進行**: `p44_c02_adoption_section34_20260411.md`・メタ鎖・所見索引                                                                                                                                          |
