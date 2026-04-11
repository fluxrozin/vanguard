# M6 フォロー項目の手続完了（2026-04-10）

本メモは、P4 トラック完了後に残っていた **形式的な未整理**（T5-8・週次比率セレクタ・T3-5・P4-4 単列設定の CI 担保）を一箇所に集約した証跡である。数値実験の新規着手は含まない。

---

## 1. T5-8（メタ主レーン件数ゲート）

- **位置づけ**: `p45_t5_task_queue_20260409.md` §3.3 のとおり、**M3（Step 4）ではメタ主レーン ROI 同定を必須としない**。P4-5 トラック完了条件からも除外する（`future-work-track.md` §7.3）。
- **手順の固定**: `uv run task analysis:p45-meta-main-lane-gate` が `artifacts/p45_runs/p45_meta_main_lane_gate.json` および `.csv` を更新する。**2026-04-10** 時点のスナップショット例: `reference_meta_toml` = `configs/backtest/meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml`、`n_eligible=0`、`min_meta_n_bets_gate=150`、`feature_control_match=True`。
- **今後**: 件数がゲートを満たした週が現れたあとの解釈・採否は **任意研究**（メタ入力拡張・`[operations]`・`p45_chain` 外評価等）として別途合議する。

---

## 2. 週次アンサンブル比率セレクタ（P4-1 スコープ外）

- **状態**: **本イテレーションでは実装・運用に載せない**（`future-work-track.md` §3.0a・`p41_p4_1_track_closure_20260411.md`）。オフラインでの `[model]` 比率探索と `check_weekly_operation_status` 系ゲートは正本どおり維持する。
- **再開時**: 新バックログ項目または M6 第二イテレーションで、T1-7 との整合を前提に設計する。

---

## 3. T3-5（正本同期の継続義務）— チェック索引

ワンショット完了型ではない。**以下のいずれかに触れる変更**のたびに、関連文書を同時更新すること（`strategy-and-roadmap.md` の正本同期ルール・`future-work-track.md` §5.3）。

| 観点               | 主な同時更新先（例）                                                     |
| ------------------ | ------------------------------------------------------------------------ |
| 券種範囲           | `api-and-data-contract.md`、`optimization-design.md`、`system-design.md` |
| 評価指標           | `methodology-and-metrics.md`、`future-work-track.md`（採否が変わる場合） |
| 停止条件           | `strategy-and-roadmap.md`、`execution-backlog.md`、`operations-guide.md` |
| フェーズ判定       | 上記に加え `docs/README.md`                                              |
| 再学習パイプライン | `operations-guide.md` §5.0、`optimization-design.md`                     |

直近キューは引き続き `execution-backlog.md` の P0〜P3 を正とする。

---

## 4. P4-4 単列 ablation TOML（設定検証・実走）

- **全単列の `profitability_runner` 実走**は DB 負荷のある継続実験であり、トラック完了条件から切り離す（`future-work-track.md` §6.3）。
- **CI で担保する範囲**: `configs/backtest/generated_p44_sc_ablation/unified_opt_best_t67_fsd21_p44_drop_*.toml`（**11 本**）および `manifest.csv` との本数一致を、`tests/unit/test_p45_profitability_toml_load.py` の `load_config` 検証でカバーする（2026-04-10 追加）。
- **2026-04-10 全本実走**: 数値サマリ・Run パス・`artifacts/models` 上書き注意は [`p44_sc_ablation_profitability_full_run_20260410.md`](p44_sc_ablation_profitability_full_run_20260410.md) を参照する。
- **2026-04-10 メタ鎖（本番近似）**: `uv run task analysis:p44-ablation-meta-chain -- --fair-compare` の結果は [`p44_sc_ablation_meta_proximate_20260411.md`](p44_sc_ablation_meta_proximate_20260411.md) を参照する。
