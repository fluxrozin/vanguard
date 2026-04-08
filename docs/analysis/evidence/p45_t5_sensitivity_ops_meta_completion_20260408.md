# P4-5: seed/期間感度・メタ件数ゲート・週次運用監査の完了記録 (2026-04-08)

## 1. 目的

`p45_t5_acceptance_criteria.md` §5 の 4 項目について、**再現可能な手順と証跡**を揃えた。数値感度（seed/期間）は DB 付きで profitability を再実行した結果が必要なため、**インフラ（CLI・スクリプト・集約）**と**実ランの有無**を分けて記す。

## 2. seed スイープ・期間感度

| 項目   | 内容                                                                                                                                                                         |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLI    | `profitability_runner` に `--seed`, `--train-start`, `--train-end`, `--test-start`, `--test-end`, `--run-name-suffix` を追加。`run_meta.json` に `seed` と `period` を出力。 |
| バッチ | `uv run task analysis:p45-baseline-sensitivity`（`scripts/p45_run_baseline_sensitivity.py`）。既定 seed **12 本**（`_DEFAULT_SEEDS`）+ `test_end` を ±28d / +14d。           |
| 集約   | `uv run task analysis:p45-aggregate-sensitivity` → `artifacts/p45_runs/p45_baseline_sensitivity_summary.csv`。受理目安は受理基準書 §5.1（標準偏差・レンジ）。                |

### 2.1 実行順序 (2026-04-08 実施)

1. 先行 1 本: `seed=43`・`--run-name-suffix p45sens_seed43`（手動。以降バッチと合わせて集約に含める）。
2. 既定 seed スイープ: `p45_run_baseline_sensitivity.py --skip-period`（`--seeds` 省略時は `_DEFAULT_SEEDS` の 12 本。2026-04-08 実施分は従来の 5+1 本のみ）。
3. 期間感度 2 本: `p45_run_baseline_sensitivity.py --skip-seeds`（`test_end` を −28 日 / +14 日）。
4. 集約: `uv run task analysis:p45-aggregate-sensitivity`。

### 2.2 数値サマリ (集約 8 行)

正本は `artifacts/p45_runs/p45_baseline_sensitivity_summary.csv` の `return_multiple_confirmed_div7_synth` 列。

| run_name サフィックス  | 確定合成倍率 (概略) | n_bets (ベスト行) |
| ---------------------- | ------------------: | ----------------: |
| seed42                 |               1.154 |               173 |
| seed43                 |               1.224 |                91 |
| seed1337               |               1.230 |               143 |
| seed2025               |               1.190 |               113 |
| seed7                  |               1.408 |               104 |
| seed99                 |               1.224 |               128 |
| te_m28 (test_end 短縮) |               1.154 |               173 |
| te_p14 (test_end 延長) |               1.154 |               173 |

- **全 8 行**の標本標準偏差 ≈ **0.084**、最大最小差 ≈ **0.253**。受理基準の「std < 0.02 または range < 0.05」は**満たさない**。
- **seed のみ 6 本**（上表 seed 行）でも std ≈ **0.088**、range 同 **0.253**。`seed7` が上側に外れ、シナリオ選択（`ev_threshold` / `slippage` / 件数）が他 seed とずれている。
- **te_m28 / te_p14** は本データでは **seed42 と同一のベストシナリオ**（173 件・倍率同一）となっており、`test_end` の±変更がこの指標では分岐しなかった（確定オッズ合成の比較対象 BET が実質同型だったと解釈できる）。

### 2.3 解釈メモ

受理目安は**研究トラックの暫定**である。seed 追加・閾値固定・感度集合から期間行を分離した別集約など、採否判断側で手を入れる余地がある。現状の数値だけでは「seed 安定として合格」とは言えない。

### 2.4 既定 12 本 seed の再実行 (2026-04-08 後半)

`p45_run_baseline_sensitivity.py --skip-period` のみ（`_DEFAULT_SEEDS` 12 本）を約 1.9 時間で完了し、`p45-aggregate-sensitivity` を再実行した。

- 集約 CSV は **15 行**: 上記 12 本 + 先行の `seed43` + 期間感度 `te_m28` / `te_p14`（いずれも従前どおり `artifacts/backtest/` に残存するため列挙に含まれる）。
- **15 行全体**: 標本標準偏差 ≈ **0.086**、最大最小差 ≈ **0.278**。暫定目安 (std < 0.02 または range < 0.05) は**未充足**。
- **`_DEFAULT_SEEDS` の 12 本のみ**でも std ≈ **0.088**、range **0.278**（`seed314` が上側、`seed42` が下側に寄与）。

### 2.5 シナリオ固定 seed（2026-04-08 一括再実行・集約済み）

探索グリッドをやめ **ev/slippage を 1 点**に固定した seed 感度（`p45_t5_acceptance_criteria.md` §6）。

- **バッチ**: `p45_run_baseline_sensitivity.py --skip-period --fixed-scenario-from-latest-canonical-run`（12 本・所要約 2 時間）。
- **canonical**: `unified_opt_best_t67_fsd21/20260407-194420` の `scenario_summary` 最良行 → **ev_threshold=0.38**, **slippage_rate=0.01**。
- **集約**: `uv run task analysis:p45-aggregate-sensitivity-fs` → 正本 `artifacts/p45_runs/p45_baseline_sensitivity_fs_summary.csv`。
- **`run_meta.json`** の `strategy_scenario_grid` に `ev_thresholds` / `odds_slippage_rates` が 1 点ずつ記録される。

|  seed | return_mult 確定合成 | n_bets |
| ----: | -------------------: | -----: |
|     7 |                1.218 |    157 |
|    11 |                1.052 |    154 |
|    21 |                1.086 |    192 |
|   314 |                1.088 |    173 |
|    42 |                1.154 |    173 |
|    99 |                1.134 |    175 |
|   777 |                1.163 |    180 |
|  1337 |                1.165 |    161 |
|  2024 |                1.149 |    153 |
|  2025 |                1.076 |    174 |
| 12345 |                1.137 |    167 |
| 65535 |                1.186 |    156 |

（小数は CSV を四捨五入転記。）

- **12 行の標本標準偏差** ≈ **0.049**、**最大最小差** ≈ **0.166**。探索込み 12 本（§2.4）の std ≈ 0.088 と比べ**小さい**（同一 ev/slippage 前提の seed ばらつきとして解釈する）。
- 初版目安（std < 0.02 **または** range < 0.05）は**未充足**。**運用判断用ゲート**（`p45_t5_acceptance_criteria.md` §5.1: シナリオ固定のみ、std < 0.06 または range < 0.20）では **2026-04-08 本バッチは充足**する。

### 2.6 別窓試行（事前登録 tem28・2026-04-08 実施）

`p45_t5_fs_preregister_tem28_20260409.md` に従い、`--seed-test-end-shift-days -28`（上書き `test_end` = **2026-03-08**）で FS 12 本を実行し、`p45-aggregate-sensitivity-fs-tem28` を集約した。

- **標本標準偏差** ≈ **0.049**、**最大最小差** ≈ **0.166**（ログ上はベース FS §2.5 と同一）。**運用判断用ゲートは充足**。
- **解釈**: 確定合成は既定の `--confirmed-odds-csv` で突合するため、本指標はベース窓と**数値上一致**しうる（学習は窓依存で変化）。**窓揃え**の手順・再集約結果は `p45_t5_confirmed_odds_window_alignment.md`（2026-04-08 追試で std/range は変化せず）。

## 3. メタ主レーンとの件数ゲート・feature_control

| 項目     | 内容                                                                                                                                                                                                                                                                                                                      |
| -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コマンド | `uv run task analysis:p45-meta-main-lane-gate`                                                                                                                                                                                                                                                                            |
| 出力     | `artifacts/p45_runs/p45_meta_main_lane_gate.csv`, `p45_meta_main_lane_gate.json`                                                                                                                                                                                                                                          |
| 閾値     | `meta_model_t67_fsd21_aligned_burdon_lane_reopt_v1_w13.toml` の `[operations].phase2_unlock_min_bets`（既定 150）                                                                                                                                                                                                         |
| 結果概要 | 現行 `t5_meta_roi_summary.csv` の `meta_n_bets` は 2〜11 のため **`eligible_main_lane_roi_compare` は全行 false**。主レーン ROI 同定には不適格であることを記録済み。Step 3 の `--base-meta-toml` が主レーン TOML と同一ファイルである限り `feature_control` は一致（JSON の `feature_control_same_as_reference: true`）。 |

## 4. 週次運用監査

| 項目           | 内容                                                                                                                                                                                     |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| コマンド       | `uv run task analysis:p45-weekly-ops-audit-snapshot`                                                                                                                                     |
| 出力           | `docs/analysis/evidence/p45_weekly_ops_audit_snapshot.json`（`check_weekly_operation_status` の `--no-fail-on-check` で証跡優先）                                                        |
| 記録時点の要点 | `week_label`, `recommended_action`, `rollback_reason`, `no_bet_rate`, `n_bets`, `findings` を保存。当時点で `overall_ok` が false でも P4-5 の「監査スナップショット取得」要件は満たす。 |

## 5. テスト

- `tests/unit/test_profitability_cli_overrides.py`: CLI 上書き（seed・期間・サフィックス）の単体テスト。

## 6. 別窓試行の事前登録（継続）

- **test_end −28 日・FS 12 本**: `docs/analysis/evidence/p45_t5_fs_preregister_tem28_20260409.md`（**実施済み**・数値は **§2.6**）

## 7. 参照

- `docs/analysis/evidence/p45_t5_acceptance_criteria.md`（§5.1 運用判断用ゲート・§5.2 事前登録プロトコル）
- `docs/spec/feature-selection-protocol.md` §11

## 8. 改訂履歴

| 日付       | 内容                                                                                                                               |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| 2026-04-08 | 初版（手順・メタゲート・週次スナップショット）                                                                                     |
| 2026-04-08 | §2.1〜2.3: seed/期間 backtest を順次実行し集約 CSV・数値解釈を追記                                                                 |
| 2026-04-08 | 既定 seed を 5 本から 12 本に拡張（`p45_run_baseline_sensitivity.py` の `_DEFAULT_SEEDS`）                                         |
| 2026-04-08 | 既定 12 本の seed スイープを実行し集約を更新（§2.4）                                                                               |
| 2026-04-08 | シナリオ固定 seed 手順を実装（§2.5・受理基準 §6）                                                                                  |
| 2026-04-08 | シナリオ固定 12 本を一括再実行し `p45_baseline_sensitivity_fs_summary.csv` を集約（§2.5 数値）                                     |
| 2026-04-08 | §2.5: 受理基準 §5.1 の運用判断用ゲート充足を追記                                                                                   |
| 2026-04-09 | §6・§7: 別窓事前登録 `p45_t5_fs_preregister_tem28_20260409.md` を参照。`--seed-test-end-shift-days` 追加に伴い §2.6 は実施後に追記 |
| 2026-04-08 | §2.6: tem28 FS 12 本を実行・`p45_baseline_sensitivity_fs_tem28_summary.csv` を集約                                                 |
