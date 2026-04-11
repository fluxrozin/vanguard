# P4-4 構造化コメント単列 ablation — `profitability_runner` 全本実走（2026-04-10）

## 必須 1 行（T4-5）

> **相関注意**: テキスト由来列の間に強い相関がある場合、単列 ablation は**相互作用を過小評価**しうる。段階 2 の結果を優先し、単列結果のみで本番採否しないこと。

## 実行条件

| 項目         | 値                                                                                                                      |
| ------------ | ----------------------------------------------------------------------------------------------------------------------- |
| コマンド     | `uv run python -m vanguard.analysis.profitability_runner --config <manifest の config_path>`（11 本順次。一括例は下記） |
| 設定正本     | `configs/backtest/generated_p44_sc_ablation/*.toml`・`manifest.csv`                                                     |
| 期間・戦略   | 各 TOML の `[period]`・`[strategy]`（**win のみ**・EV グリッド・`min_bets=150` 等は `[acceptance]`）                    |
| ホスト日時   | **2026-04-10**（JST ログタイムスタンプ。11 本合計 CPU 時間おおよそ **90〜95 分**）                                      |
| 成果物ルート | `artifacts/backtest/<run.name>/<YYYYMMDD-HHMMSS>/`（本表の Run 列）                                                     |

### 一括再実行例

```bash
cd /path/to/vanguard
for cfg in configs/backtest/generated_p44_sc_ablation/unified_opt_best_t67_fsd21_p44_drop_*.toml; do
  uv run python -m vanguard.analysis.profitability_runner --config "$cfg"
done
```

## `artifacts/models` への副作用

各ランは Walk-Forward 後に **canonical の `artifacts/models/stage1_*` を上書き**する。本番用 Stage1 を固定している場合は、実走後に **意図した Run の `.../<timestamp>/models/` を `artifacts/models/` へ戻す**か、`unified_opt_best_t67_fsd21_stage1_export.toml` 等で **再 export** すること（`operations-guide.md` §5.1.4・`feature-selection-protocol.md` §3.4）。

**本バッチの最終上書き**: `unified_opt_best_t67_fsd21_p44_drop_sc_temperament_concern` の Run（`20260410-175525`）に相当する。

## 結果サマリ（`report.md` Summary 転記）

| 落とした列 (`dropped_column`) | `best_roi` | `best_n_bets` | `best_max_drawdown` | `decision` | Run ディレクトリ（相対）                                                                         |
| ----------------------------- | ---------: | ------------: | ------------------- | ---------- | ------------------------------------------------------------------------------------------------ |
| `sc_confidence`               |      1.406 |           100 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_confidence/20260410-162228`           |
| `sc_prev_excuse`              |      1.274 |           117 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_prev_excuse/20260410-172733`          |
| `sc_prev_excuse_type_ord`     |      1.307 |           138 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_prev_excuse_type_ord/20260410-173639` |
| `sc_improvement`              |      1.324 |            98 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_improvement/20260410-171822`          |
| `sc_fit_mention_ord`          |      1.335 |           139 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_fit_mention_ord/20260410-165119`      |
| `sc_equipment_change`         |      1.247 |           150 | -0.1%               | **PASS**   | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_equipment_change/20260410-164226`     |
| `sc_temperament_concern`      |      1.406 |           109 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_temperament_concern/20260410-175525`  |
| `sc_rest_context_ord`         |      1.354 |           117 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_rest_context_ord/20260410-174602`     |
| `sc_gate_concern`             |      1.450 |           128 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_gate_concern/20260410-170043`         |
| `sc_health_concern`           |      1.221 |           106 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_health_concern/20260410-170935`       |
| `sc_body_mention_ord`         |      1.231 |           144 | -0.1%               | FAIL       | `artifacts/backtest/unified_opt_best_t67_fsd21_p44_drop_sc_body_mention_ord/20260410-163236`     |

- **解釈メモ**: FAIL の主因は **`min_bets` 未達**（`run_meta.json` の `reasons` と `report.md` の Decision Reasons が一致）。**PASS は `sc_equipment_change` を落とした設定のみ**であるが、本表は **win 単券・単一グリッド**に限定された受理判定であり、**8 券種本番・段階 2 未実施**のため、**列の本番却下をここだけで確定しない**こと（上記相関注意・`methodology-and-metrics.md` §5.3.4）。

## 関連（第2段まで）

- メタ\_runner まで揃えた比較: [`p44_sc_ablation_meta_proximate_20260411.md`](p44_sc_ablation_meta_proximate_20260411.md)（`uv run task analysis:p44-ablation-meta-chain`）。

## 改訂履歴

| 日付       | 内容                                        |
| ---------- | ------------------------------------------- |
| 2026-04-10 | 初版（11 本実走・集計表・モデル上書き注意） |
| 2026-04-11 | メタ鎖証跡への相互参照を追加                |
